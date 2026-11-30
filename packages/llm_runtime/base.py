"""Primitives communes aux connecteurs LLM."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

import httpx


class ConnectorError(Exception):
    """Échec d'un provider. Toute ConnectorError déclenche la bascule vers le fallback."""

    def __init__(self, code: str, message: str, status_code: int | None = None, connect_failure: bool = False):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        # Échec d'établissement de connexion (serveur arrêté) : arme le disjoncteur du routeur (MVP-01).
        self.connect_failure = connect_failure

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "status_code": self.status_code}


@dataclass
class CompletionResult:
    text: str
    tokens_prompt: int = 0
    tokens_completion: int = 0
    finish_reason: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)
    thinking_text: str = ""
    unclosed_thought: bool = False


@dataclass
class StreamChunk:
    """Fragment de stream. Le dernier fragment (`done=True`) porte les métriques finales."""

    text: str = ""
    done: bool = False
    tokens_prompt: int = 0
    tokens_completion: int = 0
    finish_reason: str | None = None


def raise_for_status(status_code: int, body: str) -> None:
    if status_code == 429:
        raise ConnectorError("RATE_LIMITED", body[:500], 429)
    if status_code >= 500:
        raise ConnectorError("HTTP_5XX", body[:500], status_code)
    if status_code >= 400:
        code = "INVALID_GRAMMAR" if "grammar" in body.lower() else "HTTP_4XX"
        raise ConnectorError(code, body[:500], status_code)


async def post_json(client: httpx.AsyncClient, url: str, body: dict[str, Any], timeout_s: float,
                    headers: dict[str, str] | None = None) -> dict[str, Any]:
    """POST JSON avec traduction homogène des erreurs transport/HTTP en ConnectorError."""
    try:
        response = await client.post(url, json=body, headers=headers, timeout=timeout_s)
    except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
        raise ConnectorError("UNAVAILABLE", f"cannot connect to {url}: {exc}", connect_failure=True) from exc
    except httpx.TimeoutException as exc:
        raise ConnectorError("TIMEOUT", f"timeout after {timeout_s}s calling {url}") from exc
    except httpx.TransportError as exc:
        raise ConnectorError("UNAVAILABLE", f"transport error calling {url}: {exc}") from exc
    raise_for_status(response.status_code, response.text)
    try:
        return response.json()
    except ValueError as exc:
        raise ConnectorError("BAD_RESPONSE", f"non-JSON response from {url}") from exc


async def stream_sse_json(client: httpx.AsyncClient, url: str, body: dict[str, Any], timeout_s: float,
                          headers: dict[str, str] | None = None) -> AsyncIterator[dict[str, Any]]:
    """POST en streaming SSE ; produit chaque payload `data: {...}` décodé (s'arrête sur `[DONE]`).

    Fermer le générateur ferme la connexion HTTP, ce qui interrompt la génération côté serveur.
    """
    try:
        async with client.stream("POST", url, json=body, headers=headers, timeout=timeout_s) as response:
            if response.status_code >= 400:
                raise_for_status(response.status_code, (await response.aread()).decode("utf-8", "replace"))
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    return
                try:
                    yield json.loads(payload)
                except ValueError as exc:
                    raise ConnectorError("BAD_RESPONSE", f"malformed SSE payload from {url}") from exc
    except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
        raise ConnectorError("UNAVAILABLE", f"cannot connect to {url}: {exc}", connect_failure=True) from exc
    except httpx.TimeoutException as exc:
        raise ConnectorError("TIMEOUT", f"timeout after {timeout_s}s streaming {url}") from exc
    except httpx.TransportError as exc:
        raise ConnectorError("UNAVAILABLE", f"transport error streaming {url}: {exc}") from exc
