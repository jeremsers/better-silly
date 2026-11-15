"""Connecteur llama-server (`POST /completion`) : slot fixe, grammaire GBNF et Prefix Cache.

Template de chat : le prompt assemblé (Blocs 1→7) est encadré par le template du modèle chargé, obtenu
une seule fois via `POST /apply-template` (sentinelle) puis appliqué localement. Le préfixe du template
étant constant, le Prefix Cache des Blocs 1-4 est préservé.
"""

from __future__ import annotations

import re
import time
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing
from pathlib import Path

import httpx

from backend.config import LocalLlamaServerProfile, Settings
from backend.connectors.base import CompletionResult, ConnectorError, StreamChunk, post_json, stream_sse_json
from backend.models.contracts import ModuleRequest

_ROOT_RULE = re.compile(r"^\s*root\s*::=", re.MULTILINE)
_SENTINEL = "<<<ORCHESTRATOR_PROMPT>>>"
TEMPLATE_RETRY_S = 30.0


class LlamaCppConnector:
    def __init__(self, client: httpx.AsyncClient, settings: Callable[[], Settings]):
        self._client = client
        self._settings = settings  # lu à chaque appel : suit le hot-reload de .env
        self._grammar_cache: dict[Path, tuple[int, str]] = {}
        self._template: tuple[str, str] | None = None  # (préfixe, suffixe) du template de chat
        self._template_retry_at = 0.0

    def load_grammar(self, name: str) -> str:
        path = self._settings().grammars_dir / name
        try:
            mtime = path.stat().st_mtime_ns
        except OSError as exc:
            raise ConnectorError("INVALID_GRAMMAR", f"GBNF grammar not found: {path}") from exc
        cached = self._grammar_cache.get(path)
        if cached and cached[0] == mtime:
            return cached[1]
        text = path.read_text(encoding="utf-8")
        if not _ROOT_RULE.search(text):
            raise ConnectorError("INVALID_GRAMMAR", f"GBNF grammar {name} has no 'root ::=' rule")
        self._grammar_cache[path] = (mtime, text)
        return text

    # ---------------------------------------------------------- template de chat
    def reset_template(self) -> None:
        """À appeler après une relance de llama-server (le modèle, donc le template, peut avoir changé)."""
        self._template = None
        self._template_retry_at = 0.0

    async def wrap_prompt(self, prompt: str) -> str:
        """Encadre le prompt par le template de chat du modèle ; prompt brut si l'endpoint est indisponible."""
        settings = self._settings()
        if not settings.llama_chat_template:
            return prompt
        if self._template is None and time.monotonic() >= self._template_retry_at:
            try:
                data = await post_json(
                    self._client, f"{settings.llama_server_url.rstrip('/')}/apply-template",
                    {"messages": [{"role": "user", "content": _SENTINEL}],
                     "chat_template_kwargs": {"enable_thinking": settings.llama_enable_thinking}},
                    settings.http_timeout_s,
                )
                prefix, found, suffix = str(data.get("prompt", "")).partition(_SENTINEL)
                if not found:
                    raise ConnectorError("BAD_RESPONSE", "apply-template did not echo the sentinel")
                self._template = (prefix, suffix)
            except ConnectorError:
                self._template_retry_at = time.monotonic() + TEMPLATE_RETRY_S
        if self._template is None:
            return prompt
        prefix, suffix = self._template
        return f"{prefix}{prompt}{suffix}"

    @staticmethod
    def raw_prompt(request: ModuleRequest) -> str:
        return f"{request.system}\n\n{request.prompt}" if request.system else request.prompt

    # -------------------------------------------------------------------- appels
    def build_body(self, profile: LocalLlamaServerProfile, request: ModuleRequest, prompt: str | None = None) -> dict:
        """`prompt` : prompt déjà encadré par le template ; à défaut, prompt brut (system + prompt)."""
        body: dict = {
            "prompt": prompt if prompt is not None else self.raw_prompt(request),
            "temperature": request.temperature if request.temperature is not None else profile.temperature,
            "cache_prompt": True,  # réutilise le KV cache des Blocs 1 à 4 (Prefix Cache)
            "stream": False,
        }
        # slot None (profil) ou dynamic_slot (Multi-Roll) => id_slot omis : répartition par llama-server
        if profile.slot is not None and not request.dynamic_slot:
            body["id_slot"] = profile.slot
        if profile.gbnf_grammar:
            body["grammar"] = self.load_grammar(profile.gbnf_grammar)
        n_predict = request.max_tokens or profile.max_tokens
        if n_predict:
            body["n_predict"] = n_predict
        if request.stop:
            body["stop"] = request.stop
        return body

    async def complete(self, profile: LocalLlamaServerProfile, request: ModuleRequest) -> CompletionResult:
        settings = self._settings()
        body = self.build_body(profile, request, await self.wrap_prompt(self.raw_prompt(request)))
        data = await post_json(
            self._client, f"{settings.llama_server_url.rstrip('/')}/completion", body, settings.http_timeout_s
        )
        if not isinstance(data.get("content"), str):
            raise ConnectorError("BAD_RESPONSE", "llama-server response has no 'content' field")
        return CompletionResult(
            text=data["content"],
            tokens_prompt=int(data.get("tokens_evaluated") or 0),
            tokens_completion=int(data.get("tokens_predicted") or 0),
            finish_reason=_finish_reason(data),
            raw={"id_slot": data.get("id_slot"), "timings": data.get("timings")},
        )

    async def stream(self, profile: LocalLlamaServerProfile, request: ModuleRequest) -> AsyncIterator[StreamChunk]:
        settings = self._settings()
        body = self.build_body(profile, request, await self.wrap_prompt(self.raw_prompt(request))) | {"stream": True}
        url = f"{settings.llama_server_url.rstrip('/')}/completion"
        # aclosing : fermer ce générateur ferme la requête HTTP, donc stoppe la génération du slot.
        async with aclosing(stream_sse_json(self._client, url, body, settings.http_timeout_s)) as events:
            async for data in events:
                if data.get("content"):
                    yield StreamChunk(text=data["content"])
                if data.get("stop"):
                    yield StreamChunk(
                        done=True,
                        tokens_prompt=int(data.get("tokens_evaluated") or 0),
                        tokens_completion=int(data.get("tokens_predicted") or 0),
                        finish_reason=_finish_reason(data),
                    )
                    return

    async def tokenize(self, text: str) -> int:
        """Décompte exact via `POST /tokenize` du modèle chargé (sans tokens spéciaux)."""
        settings = self._settings()
        data = await post_json(
            self._client, f"{settings.llama_server_url.rstrip('/')}/tokenize",
            {"content": text, "add_special": False}, settings.http_timeout_s,
        )
        return len(data.get("tokens") or [])


def _finish_reason(data: dict) -> str | None:
    """`stop_type` (llama-server récent : limit | eos | word) ou anciens booléens `stopped_*`."""
    stop_type = data.get("stop_type")
    if stop_type == "limit" or data.get("stopped_limit"):
        return "length"
    if stop_type in ("eos", "word") or data.get("stopped_eos") or data.get("stopped_word"):
        return "stop"
    return None
