"""Connecteur Cloud compatible OpenAI (`/chat/completions`) : OpenAI, OpenRouter, Anthropic, Gemini.

Sans GBNF native côté Cloud, le format structuré est imposé par une directive stricte
injectée en toute fin de prompt (Dynamic-Tail).
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import aclosing

import httpx

from backend.config import CloudApiProfile, Settings
from backend.connectors.base import CompletionResult, ConnectorError, StreamChunk, post_json, stream_sse_json
from backend.models.contracts import ModuleRequest

PROVIDER_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "anthropic": "https://api.anthropic.com/v1",  # couche de compatibilité OpenAI
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
}

JSONL_DIRECTIVE = (
    "[FORMAT STRICT — JSONL BRUT] Réponds UNIQUEMENT par des lignes JSONL : exactement un objet JSON "
    "complet par ligne, chaque ligne terminée par un saut de ligne. Aucun texte hors JSON, aucune balise "
    "Markdown (jamais de ```), aucun commentaire. Schéma de ligne : "
    '{"type": "stage"|"narration"|"dialogue", "char": "...", "emotion": "...", "outfit": "...", '
    '"pos": "...", "text": "..."}'
)

JSON_DIRECTIVE = (
    "[FORMAT STRICT — JSON BRUT] Réponds UNIQUEMENT par un unique objet JSON valide. Aucun texte avant ou "
    "après, aucune balise Markdown (jamais de ```), aucun commentaire."
)

_DIRECTIVES = {"jsonl": JSONL_DIRECTIVE, "json": JSON_DIRECTIVE}

# Providers acceptant `stream_options.include_usage` (métriques de tokens en fin de stream).
_USAGE_IN_STREAM = {"openai", "openrouter"}


class CloudOpenAIConnector:
    def __init__(self, client: httpx.AsyncClient, settings: Callable[[], Settings]):
        self._client = client
        self._settings = settings

    @staticmethod
    def build_messages(request: ModuleRequest) -> list[dict[str, str]]:
        prompt = request.prompt
        directive = _DIRECTIVES.get(request.output_format)
        if directive:
            prompt = f"{prompt.rstrip()}\n\n{directive}"
        messages = [{"role": "system", "content": request.system}] if request.system else []
        messages.append({"role": "user", "content": prompt})
        return messages

    def _prepare(self, profile: CloudApiProfile, request: ModuleRequest) -> tuple[str, dict, dict[str, str]]:
        api_key = self._settings().api_key_for(profile.provider)
        if not api_key:
            raise ConnectorError("MISSING_API_KEY", f"no API key configured for provider '{profile.provider}'")
        body: dict = {
            "model": profile.model,
            "messages": self.build_messages(request),
            "temperature": request.temperature if request.temperature is not None else profile.temperature,
        }
        max_tokens = request.max_tokens or profile.max_tokens
        if max_tokens:
            body["max_tokens"] = max_tokens
        if request.stop:
            body["stop"] = request.stop
        base_url = (profile.base_url or PROVIDER_BASE_URLS[profile.provider]).rstrip("/")
        return f"{base_url}/chat/completions", body, {"Authorization": f"Bearer {api_key}"}

    async def stream(self, profile: CloudApiProfile, request: ModuleRequest) -> AsyncIterator[StreamChunk]:
        url, body, headers = self._prepare(profile, request)
        body["stream"] = True
        if profile.provider in _USAGE_IN_STREAM:
            body["stream_options"] = {"include_usage": True}
        final = StreamChunk(done=True)
        source = stream_sse_json(self._client, url, body, self._settings().http_timeout_s, headers)
        async with aclosing(source) as events:  # fermeture => requête HTTP annulée
            async for data in events:
                for choice in data.get("choices") or []:
                    delta = (choice.get("delta") or {}).get("content")
                    if delta:
                        yield StreamChunk(text=delta)
                    if choice.get("finish_reason"):
                        final.finish_reason = choice["finish_reason"]
                usage = data.get("usage") or {}
                if usage:
                    final.tokens_prompt = int(usage.get("prompt_tokens") or 0)
                    final.tokens_completion = int(usage.get("completion_tokens") or 0)
        yield final

    async def complete(self, profile: CloudApiProfile, request: ModuleRequest) -> CompletionResult:
        url, body, headers = self._prepare(profile, request)
        data = await post_json(self._client, url, body, self._settings().http_timeout_s, headers=headers)
        try:
            choice = data["choices"][0]
            text = choice["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise ConnectorError("BAD_RESPONSE", "cloud response has no choices[0].message.content") from exc
        usage = data.get("usage") or {}
        return CompletionResult(
            text=text,
            tokens_prompt=int(usage.get("prompt_tokens") or 0),
            tokens_completion=int(usage.get("completion_tokens") or 0),
            finish_reason=choice.get("finish_reason"),
            raw={"model": data.get("model"), "id": data.get("id")},
        )
