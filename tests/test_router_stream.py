"""Extension CORE-03 — streaming asynchrone (`stream_dispatch`) pour le pipeline SSE."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import aclosing
from pathlib import Path

import httpx

from backend.router.provider_router import StreamDelta, StreamResult

from .test_router import CLOUD_FIRST, REQ, FakeProviders, make_router, status


def sse(*payloads: dict | str) -> bytes:
    return b"".join(
        f"data: {p if isinstance(p, str) else json.dumps(p)}\n\n".encode() for p in payloads
    )


def llama_stream(*pieces: str, predicted: int = 5, evaluated: int = 120):
    async def handler(request: httpx.Request) -> httpx.Response:
        frames = [{"content": p, "stop": False} for p in pieces]
        frames.append({"content": "", "stop": True, "tokens_predicted": predicted,
                       "tokens_evaluated": evaluated, "stopped_eos": True})
        return httpx.Response(200, content=sse(*frames), headers={"content-type": "text/event-stream"})
    return handler


def cloud_stream(*pieces: str):
    async def handler(request: httpx.Request) -> httpx.Response:
        frames: list[dict | str] = [{"choices": [{"delta": {"content": p}, "finish_reason": None}]} for p in pieces]
        frames.append({"choices": [{"delta": {}, "finish_reason": "stop"}]})
        frames.append({"choices": [], "usage": {"prompt_tokens": 50, "completion_tokens": len(pieces)}})
        frames.append("[DONE]")
        return httpx.Response(200, content=sse(*frames), headers={"content-type": "text/event-stream"})
    return handler


async def collect(stream: AsyncIterator) -> tuple[list[str], StreamResult]:
    deltas, result = [], None
    async for event in stream:
        if isinstance(event, StreamDelta):
            deltas.append(event.text)
        else:
            assert result is None, "un seul StreamResult attendu"
            result = event
    assert result is not None
    return deltas, result


async def test_stream_local_yields_deltas_then_envelope(config_env: Path) -> None:
    fake = FakeProviders(llama=llama_stream('{"type": "narration", ', '"text": "Il pleut."}\n'))
    deltas, result = await collect(make_router(config_env, fake).stream_dispatch("module_c_narrator", REQ))

    assert deltas == ['{"type": "narration", ', '"text": "Il pleut."}\n']
    env = result.envelope
    assert env.status == "success" and env.provider_profile == "local_llama_server_slot_0"
    assert env.data["text"] == "".join(deltas)
    assert (env.tokens_used, env.tokens_prompt) == (5, 120)
    assert env.data["finish_reason"] == "stop" and env.data["ttft_ms"] is not None
    body = fake.bodies("llama.test")[0]
    assert body["stream"] is True and body["id_slot"] == 0 and body["cache_prompt"] is True


async def test_stream_falls_back_before_first_chunk(config_env: Path) -> None:
    fake = FakeProviders(llama=status(503, "loading model"), cloud=cloud_stream("Bon", "jour"))
    deltas, result = await collect(make_router(config_env, fake).stream_dispatch("module_c_narrator", REQ))

    assert deltas == ["Bon", "jour"]
    env = result.envelope
    assert env.status == "success" and env.fallback_used
    assert env.provider_profile == "cloud_api_openrouter"
    assert (env.tokens_used, env.tokens_prompt) == (2, 50)
    assert env.attempts[0].error["code"] == "HTTP_5XX"
    cloud_body = fake.bodies("openrouter.ai")[0]
    assert cloud_body["stream"] is True and cloud_body["stream_options"] == {"include_usage": True}


async def test_stream_interruption_midway_does_not_fall_back(config_env: Path) -> None:
    async def broken(request: httpx.Request) -> httpx.Response:
        async def body() -> AsyncIterator[bytes]:
            yield sse({"content": "Julien ", "stop": False})
            raise httpx.ReadTimeout("stalled", request=request)
        return httpx.Response(200, content=body(), headers={"content-type": "text/event-stream"})

    fake = FakeProviders(llama=broken, cloud=cloud_stream("ne doit pas servir"))
    deltas, result = await collect(make_router(config_env, fake).stream_dispatch("module_c_narrator", REQ))

    assert deltas == ["Julien "]
    env = result.envelope
    assert env.status == "error"
    assert env.data["interrupted"] is True and env.data["partial_text"] == "Julien "
    assert env.data["error"]["code"] == "TIMEOUT"
    assert fake.bodies("openrouter.ai") == []  # aucune bascule après émission


class EndlessSse(httpx.AsyncByteStream):
    """Flux SSE infini dont la fermeture (côté client) est observable."""

    def __init__(self) -> None:
        self.closed = False

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for i in range(10_000):
            yield sse({"content": f"t{i} ", "stop": False})

    async def aclose(self) -> None:
        self.closed = True


async def test_stream_consumer_close_releases_upstream(config_env: Path) -> None:
    upstream = EndlessSse()

    async def endless(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=upstream, headers={"content-type": "text/event-stream"})

    router = make_router(config_env, FakeProviders(llama=endless))
    async with aclosing(router.stream_dispatch("module_c_narrator", REQ)) as stream:
        async for event in stream:
            assert isinstance(event, StreamDelta)
            break  # le client se déconnecte
    assert upstream.closed  # la réponse amont est fermée => génération interrompue côté llama-server


async def test_stream_null_fallback_error_envelope(config_env: Path) -> None:
    fake = FakeProviders(llama=status(500))
    matrix = {"modules": {"module_c_narrator": {"primary": {"type": "local_llama_server", "slot": 0}}}}
    deltas, result = await collect(make_router(config_env, fake, matrix).stream_dispatch("module_c_narrator", REQ))
    assert deltas == [] and result.envelope.status == "error"
    assert result.envelope.data["error"]["code"] == "HTTP_5XX"


async def test_stream_cloud_primary_injects_jsonl_directive(config_env: Path) -> None:
    from backend.connectors.cloud_openai import JSONL_DIRECTIVE
    from backend.models.contracts import ModuleRequest

    fake = FakeProviders(cloud=cloud_stream('{"type":"narration","text":"x"}\n'))
    router = make_router(config_env, fake, CLOUD_FIRST)
    await collect(router.stream_dispatch("module_c_narrator", ModuleRequest(prompt="P", output_format="jsonl")))
    assert fake.bodies("openrouter.ai")[0]["messages"][-1]["content"].endswith(JSONL_DIRECTIVE)
