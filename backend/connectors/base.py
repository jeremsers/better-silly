"""Primitives communes aux connecteurs LLM."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx


class ConnectorError(Exception):
    """Échec d'un provider. Toute ConnectorError déclenche la bascule vers le fallback."""

    def __init__(self, code: str, message: str, status_code: int | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "status_code": self.status_code}


@dataclass
class CompletionResult:
    text: str
    tokens_prompt: int = 0
    tokens_completion: int = 0
    finish_reason: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


async def post_json(client: httpx.AsyncClient, url: str, body: dict[str, Any], timeout_s: float,
                    headers: dict[str, str] | None = None) -> dict[str, Any]:
    """POST JSON avec traduction homogène des erreurs transport/HTTP en ConnectorError."""
    try:
        response = await client.post(url, json=body, headers=headers, timeout=timeout_s)
    except httpx.TimeoutException as exc:
        raise ConnectorError("TIMEOUT", f"timeout after {timeout_s}s calling {url}") from exc
    except httpx.TransportError as exc:
        raise ConnectorError("UNAVAILABLE", f"transport error calling {url}: {exc}") from exc

    if response.status_code == 429:
        raise ConnectorError("RATE_LIMITED", response.text[:500], 429)
    if response.status_code >= 500:
        raise ConnectorError("HTTP_5XX", response.text[:500], response.status_code)
    if response.status_code >= 400:
        code = "INVALID_GRAMMAR" if "grammar" in response.text.lower() else "HTTP_4XX"
        raise ConnectorError(code, response.text[:500], response.status_code)
    try:
        return response.json()
    except ValueError as exc:
        raise ConnectorError("BAD_RESPONSE", f"non-JSON response from {url}") from exc
