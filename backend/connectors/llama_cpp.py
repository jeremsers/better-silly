"""Connecteur llama-server (`POST /completion`) : slot fixe, grammaire GBNF et Prefix Cache."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import httpx

from backend.config import LocalLlamaServerProfile, Settings
from backend.connectors.base import CompletionResult, ConnectorError, post_json
from backend.models.contracts import ModuleRequest

_ROOT_RULE = re.compile(r"^\s*root\s*::=", re.MULTILINE)


class LlamaCppConnector:
    def __init__(self, client: httpx.AsyncClient, settings: Callable[[], Settings]):
        self._client = client
        self._settings = settings  # lu à chaque appel : suit le hot-reload de .env
        self._grammar_cache: dict[Path, tuple[int, str]] = {}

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

    def build_body(self, profile: LocalLlamaServerProfile, request: ModuleRequest) -> dict:
        prompt = f"{request.system}\n\n{request.prompt}" if request.system else request.prompt
        body: dict = {
            "prompt": prompt,
            "temperature": request.temperature if request.temperature is not None else profile.temperature,
            "cache_prompt": True,  # réutilise le KV cache des Blocs 1 à 4 (Prefix Cache)
            "stream": False,
        }
        if profile.slot is not None:  # slot None => répartition dynamique par llama-server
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
        body = self.build_body(profile, request)
        data = await post_json(
            self._client, f"{settings.llama_server_url.rstrip('/')}/completion", body, settings.http_timeout_s
        )
        if not isinstance(data.get("content"), str):
            raise ConnectorError("BAD_RESPONSE", "llama-server response has no 'content' field")
        if data.get("stopped_limit"):
            finish = "length"
        elif data.get("stopped_eos") or data.get("stopped_word"):
            finish = "stop"
        else:
            finish = None
        return CompletionResult(
            text=data["content"],
            tokens_prompt=int(data.get("tokens_evaluated") or 0),
            tokens_completion=int(data.get("tokens_predicted") or 0),
            finish_reason=finish,
            raw={"id_slot": data.get("id_slot"), "timings": data.get("timings")},
        )
