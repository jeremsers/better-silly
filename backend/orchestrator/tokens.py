"""Décompte de tokens : exact via llama-server (`/tokenize`), heuristique en secours."""

from __future__ import annotations

import hashlib
import math
import time
from collections import OrderedDict
from collections.abc import Callable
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
    """Tokenizer du modèle chargé. Résultats exacts mis en cache (les tours historiques sont immuables).

    Disjoncteur : après un échec, l'heuristique est utilisée directement pendant `cooldown_s` secondes.
    Sans lui, chaque bloc et chaque tour d'historique repaierait le délai d'une connexion refusée
    (~2 s sous Windows) quand llama-server est arrêté.
    """

    def __init__(self, connector: LlamaCppConnector, cache_size: int = 4096, cooldown_s: float = 30.0,
                 clock: Callable[[], float] = time.monotonic):
        self._connector = connector
        self._fallback = HeuristicTokenCounter()
        self._cache: OrderedDict[str, int] = OrderedDict()
        self._cache_size = cache_size
        self._cooldown_s = cooldown_s
        self._clock = clock
        self._down_until = 0.0

    @property
    def available(self) -> bool:
        return self._clock() >= self._down_until

    async def count(self, text: str) -> TokenCount:
        if not text:
            return TokenCount(0, exact=True)
        key = hashlib.blake2b(text.encode("utf-8"), digest_size=16).hexdigest()
        if key in self._cache:
            self._cache.move_to_end(key)
            return TokenCount(self._cache[key], exact=True)
        if not self.available:
            return await self._fallback.count(text)
        try:
            tokens = await self._connector.tokenize(text)
        except ConnectorError:
            self._down_until = self._clock() + self._cooldown_s
            return await self._fallback.count(text)
        self._cache[key] = tokens
        if len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return TokenCount(tokens, exact=True)
