"""CORE-03 — Bus de Routage Modulaire & Fallback."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from pathlib import Path

import httpx
import pytest

from backend.config import ConfigManager
from backend.connectors.cloud_openai import JSONL_DIRECTIVE, CloudOpenAIConnector
from backend.connectors.llama_cpp import LlamaCppConnector
from backend.models.contracts import ModuleEnvelope, ModuleRequest
from backend.router.provider_router import ProviderRouter

Handler = Callable[[httpx.Request], Awaitable[httpx.Response]]

GRAMMAR = 'root ::= "{" ws "}"\nws ::= [ \\t\\n]*\n'


def llama_ok(content: str = "ok", predicted: int = 12, evaluated: int = 340) -> Handler:
    async def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        return httpx.Response(200, json={
            "content": content, "tokens_predicted": predicted, "tokens_evaluated": evaluated,
            "stopped_eos": True, "id_slot": body.get("id_slot", 0),
        })
    return handler


def cloud_ok(content: str = "cloud", completion: int = 7, prompt: int = 90) -> Handler:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={
            "id": "gen-1", "model": json.loads(request.content)["model"],
            "choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": prompt, "completion_tokens": completion},
        })
    return handler


def status(code: int, text: str = "boom") -> Handler:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(code, text=text)
    return handler


def timeout() -> Handler:
    async def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("read timed out", request=request)
    return handler


class FakeProviders:
    """Transport simulé : route par hôte et capture chaque requête."""

    def __init__(self, llama: Handler | None = None, cloud: Handler | None = None):
        self.llama = llama or llama_ok()
        self.cloud = cloud or cloud_ok()
        self.requests: list[httpx.Request] = []

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return await (self.llama if request.url.host == "llama.test" else self.cloud)(request)

    def bodies(self, host: str) -> list[dict]:
        return [json.loads(r.content) for r in self.requests if r.url.host == host]


@pytest.fixture
def grammars(config_env: Path) -> Path:
    path = config_env.parent / "grammars"
    path.mkdir(exist_ok=True)
    (path / "json_merge_patch.gbnf").write_text(GRAMMAR, encoding="utf-8")
    (path / "critic_verdict.gbnf").write_text(GRAMMAR, encoding="utf-8")
    return path


def make_router(config_env: Path, fake: FakeProviders, matrix: dict | None = None) -> ProviderRouter:
    if matrix is not None:
        (config_env.parent / "routing_matrix.json").write_text(json.dumps(matrix), encoding="utf-8")
    manager = ConfigManager(env_file=config_env)
    client = httpx.AsyncClient(transport=httpx.MockTransport(fake))
    settings = lambda: manager.settings  # noqa: E731
    return ProviderRouter(manager, LlamaCppConnector(client, settings), CloudOpenAIConnector(client, settings))


REQ = ModuleRequest(prompt="[BLOC 1]...[ROLE: WORLD_UPDATER]\nPatch:")


async def test_router_local_slot_and_gbnf(config_env: Path, grammars: Path) -> None:
    fake = FakeProviders(llama=llama_ok('{"state_merge_patch": {}}'))
    router = make_router(config_env, fake)

    envelope = await router.dispatch("module_e_world_updater", REQ)

    assert envelope.status == "success"
    assert envelope.provider_profile == "local_llama_server_slot_1"
    assert envelope.data["text"] == '{"state_merge_patch": {}}'
    request = fake.requests[0]
    assert str(request.url) == "http://llama.test:8080/completion"
    body = fake.bodies("llama.test")[0]
    assert body["id_slot"] == 1                     # Slot 1 asynchrone (Sidecar)
    assert body["grammar"] == GRAMMAR               # grammaire GBNF transmise telle quelle
    assert body["cache_prompt"] is True             # Prefix Cache
    assert body["temperature"] == 0.0
    assert body["prompt"] == REQ.prompt

    # Narrateur : Slot 0, contraint par la grammaire JSONL narrative (MM-01).
    (grammars / "narrative_jsonl.gbnf").write_text(GRAMMAR, encoding="utf-8")
    await router.dispatch("module_c_narrator", REQ)
    narrator = fake.bodies("llama.test")[1]
    assert narrator["id_slot"] == 0 and narrator["grammar"] == GRAMMAR and narrator["temperature"] == 0.85


async def test_router_omits_id_slot_when_slot_is_null(config_env: Path) -> None:
    fake = FakeProviders()
    matrix = {"modules": {"module_c_narrator": {"primary": {"type": "local_llama_server", "slot": None}}}}
    envelope = await make_router(config_env, fake, matrix).dispatch("module_c_narrator", REQ)
    assert envelope.provider_profile == "local_llama_server_dynamic"
    assert "id_slot" not in fake.bodies("llama.test")[0]


async def test_router_automatic_fallback_on_timeout(config_env: Path) -> None:
    fake = FakeProviders(llama=timeout(), cloud=cloud_ok("Réponse Cloud"))
    router = make_router(config_env, fake)

    envelope = await router.dispatch("module_c_narrator", REQ)

    assert envelope.status == "success"
    assert envelope.fallback_used is True
    assert envelope.provider_profile == "cloud_api_openrouter"
    assert envelope.data["text"] == "Réponse Cloud"
    assert [a.provider_profile for a in envelope.attempts] == ["local_llama_server_slot_0", "cloud_api_openrouter"]
    assert envelope.attempts[0].error["code"] == "TIMEOUT"
    cloud_request = next(r for r in fake.requests if r.url.host == "openrouter.ai")
    assert str(cloud_request.url) == "https://openrouter.ai/api/v1/chat/completions"
    assert cloud_request.headers["Authorization"] == "Bearer sk-test-openrouter"
    assert json.loads(cloud_request.content)["model"] == "anthropic/claude-3-5-sonnet"


CLOUD_FIRST = {
    "modules": {
        "module_c_narrator": {
            "primary": {"type": "cloud_api", "provider": "openrouter", "model": "m"},
            "fallback": {"type": "local_llama_server", "slot": 0, "gbnf_grammar": "critic_verdict.gbnf"},
        }
    }
}


@pytest.mark.parametrize("failure, code", [(status(500), "HTTP_5XX"), (status(429), "RATE_LIMITED")])
async def test_router_fallback_on_cloud_5xx_and_429(config_env: Path, grammars: Path, failure: Handler,
                                                    code: str) -> None:
    fake = FakeProviders(cloud=failure, llama=llama_ok("local"))
    envelope = await make_router(config_env, fake, CLOUD_FIRST).dispatch("module_c_narrator", REQ)
    assert envelope.status == "success" and envelope.fallback_used
    assert envelope.provider_profile == "local_llama_server_slot_0"
    assert envelope.attempts[0].error["code"] == code


async def test_router_fallback_on_invalid_gbnf(config_env: Path, grammars: Path) -> None:
    matrix = {
        "modules": {
            "module_d_critic": {
                "primary": {"type": "local_llama_server", "slot": 0, "gbnf_grammar": "missing.gbnf"},
                "fallback": {"type": "cloud_api", "provider": "openrouter", "model": "m"},
            },
            "module_e_world_updater": {
                "primary": {"type": "local_llama_server", "slot": 1, "gbnf_grammar": "json_merge_patch.gbnf"},
                "fallback": {"type": "cloud_api", "provider": "openrouter", "model": "m"},
            },
        }
    }
    # 1) Grammaire introuvable localement : aucune requête llama-server n'est émise.
    fake = FakeProviders()
    envelope = await make_router(config_env, fake, matrix).dispatch("module_d_critic", REQ)
    assert envelope.fallback_used and envelope.attempts[0].error["code"] == "INVALID_GRAMMAR"
    assert fake.bodies("llama.test") == []
    # 2) Grammaire rejetée par llama-server (HTTP 400).
    fake = FakeProviders(llama=status(400, '{"error": "failed to parse grammar"}'))
    envelope = await make_router(config_env, fake, matrix).dispatch("module_e_world_updater", REQ)
    assert envelope.fallback_used and envelope.attempts[0].error["code"] == "INVALID_GRAMMAR"
    assert envelope.provider_profile == "cloud_api_openrouter"


async def test_router_null_fallback_returns_error_envelope(config_env: Path, grammars: Path) -> None:
    fake = FakeProviders(llama=status(503, "loading model"))
    envelope = await make_router(config_env, fake).dispatch("module_d_critic", REQ)
    assert envelope.status == "error"
    assert envelope.fallback_used is False
    assert envelope.provider_profile == "local_llama_server_slot_0"
    assert envelope.data["error"]["code"] == "HTTP_5XX"
    assert envelope.data["error"]["status_code"] == 503
    assert envelope.data["fallback_available"] is False
    assert len(envelope.attempts) == 1


async def test_router_unknown_and_non_llm_modules(config_env: Path) -> None:
    router = make_router(config_env, FakeProviders())
    unknown = await router.dispatch("module_z_ghost", REQ)
    assert unknown.status == "error" and unknown.data["error"]["code"] == "UNKNOWN_MODULE"
    tts = await router.dispatch("module_f_tts", REQ)  # local_cpu_onnx : pas un provider LLM
    assert tts.status == "error" and tts.data["error"]["code"] == "UNSUPPORTED_PROVIDER"
    assert len(tts.attempts) == 2


async def test_envelope_metrics_capture(config_env: Path, grammars: Path) -> None:
    async def slow_llama(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.04)  # marge : sous Windows, la granularité d'horloge peut réveiller ~1 ms trop tôt
        return await llama_ok('{"pass": true, "violations": [], "fix_directive": null}', 85, 1200)(request)

    router = make_router(config_env, FakeProviders(llama=slow_llama))
    envelope = await router.dispatch("module_d_critic", {"prompt": "audit", "output_format": "json"})

    assert isinstance(envelope, ModuleEnvelope)
    assert envelope.latency_ms >= 30
    assert envelope.tokens_used == 85          # tokens générés (contrat 1)
    assert envelope.tokens_prompt == 1200
    assert envelope.attempts[0].latency_ms >= 30
    assert envelope.data["finish_reason"] == "stop"
    dumped = envelope.model_dump()
    assert {"module_id", "provider_profile", "status", "latency_ms", "tokens_used", "data"} <= dumped.keys()
    assert dumped["module_id"] == "module_d_critic"
    assert dumped["provider_profile"] == "local_llama_server_slot_0"

    # Les métriques Cloud sont normalisées de la même façon.
    cloud = make_router(config_env, FakeProviders(cloud=cloud_ok(completion=33, prompt=410)), CLOUD_FIRST)
    cloud_env = await cloud.dispatch("module_c_narrator", REQ)
    assert (cloud_env.tokens_used, cloud_env.tokens_prompt) == (33, 410)


async def test_cloud_injects_jsonl_directive_at_tail(config_env: Path) -> None:
    fake = FakeProviders()
    router = make_router(config_env, fake, CLOUD_FIRST)

    await router.dispatch("module_c_narrator", ModuleRequest(prompt="[ROLE: NARRATOR]\nInput", output_format="jsonl"))
    await router.dispatch("module_c_narrator", ModuleRequest(prompt="[ROLE: NARRATOR]\nInput"))

    jsonl_body, text_body = fake.bodies("openrouter.ai")
    user_jsonl = jsonl_body["messages"][-1]["content"]
    assert user_jsonl.endswith(JSONL_DIRECTIVE)
    assert user_jsonl.startswith("[ROLE: NARRATOR]\nInput")
    assert text_body["messages"][-1]["content"] == "[ROLE: NARRATOR]\nInput"
    assert "grammar" not in jsonl_body


async def test_cloud_missing_api_key_falls_back(config_env: Path, grammars: Path,
                                                monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    matrix = json.loads(json.dumps(CLOUD_FIRST))
    matrix["modules"]["module_c_narrator"]["primary"]["provider"] = "openai"  # aucune clé OPENAI_API_KEY
    fake = FakeProviders()
    envelope = await make_router(config_env, fake, matrix).dispatch("module_c_narrator", REQ)
    assert envelope.fallback_used and envelope.attempts[0].error["code"] == "MISSING_API_KEY"
    assert [r.url.host for r in fake.requests] == ["llama.test"]  # aucune requête Cloud sans clé


async def test_llama_chat_template_fetched_once_and_cached(config_env: Path) -> None:
    """Template de chat : une seule requête /apply-template, préfixe constant (Prefix Cache préservé)."""
    calls: list[str] = []

    async def server(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        body = json.loads(request.content)
        if request.url.path == "/apply-template":
            assert body["chat_template_kwargs"] == {"enable_thinking": False}
            sentinel = body["messages"][0]["content"]
            return httpx.Response(200, json={"prompt": f"<|turn>user\n{sentinel}<turn|>\n<|turn>model\n"})
        return httpx.Response(200, json={"content": "ok", "stop_type": "eos", "tokens_predicted": 2})

    config_env.write_text(config_env.read_text(encoding="utf-8").replace("LLAMA_CHAT_TEMPLATE=false",
                                                                          "LLAMA_CHAT_TEMPLATE=true"), encoding="utf-8")
    router = make_router(config_env, FakeProviders(llama=server))
    first = await router.dispatch("module_b_sublimator", ModuleRequest(prompt="[BLOC 1] A"))
    await router.dispatch("module_b_sublimator", ModuleRequest(prompt="[BLOC 1] B"))
    assert calls == ["/apply-template", "/completion", "/completion"]
    assert first.data["finish_reason"] == "stop"  # format `stop_type` des versions récentes


async def test_llama_chat_template_falls_back_to_raw_prompt(config_env: Path) -> None:
    prompts: list[str] = []

    async def legacy(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/apply-template":
            return httpx.Response(404, text="not found")
        prompts.append(json.loads(request.content)["prompt"])
        return httpx.Response(200, json={"content": "ok", "stop_type": "limit"})

    config_env.write_text(config_env.read_text(encoding="utf-8").replace("LLAMA_CHAT_TEMPLATE=false",
                                                                          "LLAMA_CHAT_TEMPLATE=true"), encoding="utf-8")
    envelope = await make_router(config_env, FakeProviders(llama=legacy)).dispatch(
        "module_b_sublimator", ModuleRequest(prompt="brut"))
    assert prompts == ["brut"] and envelope.data["finish_reason"] == "length"
