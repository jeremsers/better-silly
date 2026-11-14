"""Décompte de tokens : exact via llama-server (`/tokenize`), heuristique en secours."""

from __future__ import annotations

import hashlib
import math
from collections import OrderedDict
from dataclasses import dataclass
from typing import Protocol

from backend.connectors.base import ConnectorError
from backend.connectors.llama_cpp import LlamaCppConnector


@dataclass(frozen=True)
class TokenCount:
    tokens: int
    exact: bool


class TokenCounter(Protocol):
    async def count(self, text: str) -> TokenCount: ...


class HeuristicTokenCounter:
    """~4 octets UTF-8 par token (BPE usuels sur texte français) — estimation, jamais `exact`."""

    async def count(self, text: str) -> TokenCount:
        return TokenCount(math.ceil(len(text.encode("utf-8")) / 4), exact=False)


class LlamaServerTokenCounter:
    """Tokenizer du modèle chargé. Résultats exacts mis en cache (les tours historiques sont immuables)."""

    def __init__(self, connector: LlamaCppConnector, cache_size: int = 4096):
        self._connector = connector
        self._fallback = HeuristicTokenCounter()
        self._cache: OrderedDict[str, int] = OrderedDict()
        self._cache_size = cache_size

    async def count(self, text: str) -> TokenCount:
        if not text:
            return TokenCount(0, exact=True)
        key = hashlib.blake2b(text.encode("utf-8"), digest_size=16).hexdigest()
        if key in self._cache:
            self._cache.move_to_end(key)
            return TokenCount(self._cache[key], exact=True)
        try:
            tokens = await self._connector.tokenize(text)
        except ConnectorError:
            return await self._fallback.count(text)
        self._cache[key] = tokens
        if len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return TokenCount(tokens, exact=True)
