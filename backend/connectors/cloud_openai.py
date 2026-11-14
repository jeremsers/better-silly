"""Connecteur Cloud compatible OpenAI (`/chat/completions`) : OpenAI, OpenRouter, Anthropic, Gemini.

Sans GBNF native côté Cloud, le format structuré est imposé par une directive stricte
injectée en toute fin de prompt (Dynamic-Tail).
"""

from __future__ import annotations

from collections.abc import Callable

import httpx

from backend.config import CloudApiProfile, Settings
from backend.connectors.base import CompletionResult, ConnectorError, post_json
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

    async def complete(self, profile: CloudApiProfile, request: ModuleRequest) -> CompletionResult:
        settings = self._settings()
        api_key = settings.api_key_for(profile.provider)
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
        data = await post_json(
            self._client, f"{base_url}/chat/completions", body, settings.http_timeout_s,
            headers={"Authorization": f"Bearer {api_key}"},
        )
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
