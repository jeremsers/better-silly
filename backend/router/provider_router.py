"""Bus de routage modulaire (CORE-03) : primaire → fallback, sortie toujours enveloppée.

Disjoncteur par profil (MVP-01) : un échec de *connexion* (serveur arrêté) ouvre le disjoncteur de son
endpoint pendant `router_breaker_cooldown_s` ; les appels suivants sautent ce profil immédiatement (tentative
`CIRCUIT_OPEN`, 0 ms) au lieu de repayer le délai de connexion refusée (~2 s sous Windows). À l'échéance, un
seul appel d'essai est autorisé (semi-ouvert) : succès => fermé, échec => rouvert.

Deux modes :
- `dispatch()` : réponse complète, bascule sur toute erreur du primaire ;
- `stream_dispatch()` : flux de `StreamDelta` terminé par un unique `StreamResult`. La bascule n'est
  possible que tant qu'aucun fragment n'a été émis vers l'aval ; une coupure en cours de flux produit
  une enveloppe `error` (`data.interrupted = True`, `data.partial_text`).
"""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing
from dataclasses import dataclass
from typing import Any

from backend.config import CloudApiProfile, ConfigManager, LocalLlamaServerProfile
from backend.connectors.base import CompletionResult, ConnectorError, StreamChunk
from backend.connectors.cloud_openai import CloudOpenAIConnector
from backend.connectors.llama_cpp import LlamaCppConnector
from backend.models.contracts import AttemptLog, ModuleEnvelope, ModuleRequest

logger = logging.getLogger("orchestrator.router")


def _elapsed_ms(start: float) -> int:
    return round((time.perf_counter() - start) * 1000)


def breaker_key(profile: Any) -> str:
    """Endpoint physique d'un profil : les deux slots locaux partagent le même llama-server."""
    if isinstance(profile, LocalLlamaServerProfile):
        return "local_llama_server"
    return profile.profile_id


@dataclass
class _Breaker:
    opened_at: float
    failures: int
    last_error: dict[str, Any]
    probing: bool = False


class CircuitBreakers:
    """Disjoncteurs légers par endpoint (horloge monotone injectable pour les tests)."""

    def __init__(self, cooldown_s: Callable[[], float], clock: Callable[[], float] = time.monotonic):
        self._cooldown_s = cooldown_s
        self._clock = clock
        self._open: dict[str, _Breaker] = {}

    def allow(self, key: str) -> bool:
        breaker = self._open.get(key)
        if breaker is None:
            return True
        if breaker.probing or self._clock() - breaker.opened_at < self._cooldown_s():
            return False
        breaker.probing = True  # semi-ouvert : un seul appel d'essai
        return True

    def success(self, key: str) -> None:
        if self._open.pop(key, None) is not None:
            logger.info("circuit breaker closed for %s", key)

    def failure(self, key: str, exc: ConnectorError) -> None:
        if not exc.connect_failure:
            # Le serveur répond (erreur applicative) : l'endpoint est joignable.
            self._open.pop(key, None)
            return
        previous = self._open.get(key)
        failures = previous.failures + 1 if previous else 1
        self._open[key] = _Breaker(self._clock(), failures, exc.to_dict())
        logger.warning("circuit breaker open for %s (%d connection failure(s))", key, failures)

    def release_probe(self, key: str) -> None:
        """Appel d'essai abandonné sans verdict (client déconnecté) : un autre appel pourra sonder."""
        breaker = self._open.get(key)
        if breaker is not None:
            breaker.probing = False

    def reset(self, key: str | None = None) -> None:
        if key is None:
            self._open.clear()
        else:
            self._open.pop(key, None)

    def state(self) -> dict[str, dict[str, Any]]:
        cooldown = self._cooldown_s()
        now = self._clock()
        return {key: {"state": "half_open" if b.probing or now - b.opened_at >= cooldown else "open",
                      "failures": b.failures, "retry_in_s": round(max(0.0, cooldown - (now - b.opened_at)), 2),
                      "last_error": b.last_error}
                for key, b in self._open.items()}


@dataclass(frozen=True)
class StreamDelta:
    text: str


@dataclass(frozen=True)
class StreamResult:
    envelope: ModuleEnvelope


class ProviderRouter:
    def __init__(self, config: ConfigManager, llama: LlamaCppConnector, cloud: CloudOpenAIConnector,
                 clock: Callable[[], float] = time.monotonic):
        self._config = config
        self._llama = llama
        self._cloud = cloud
        self.breakers = CircuitBreakers(lambda: config.settings.router_breaker_cooldown_s, clock)

    def _skip_open(self, module_id: str, profile: Any) -> AttemptLog | None:
        """Tentative fictive (0 ms) si le disjoncteur de l'endpoint est ouvert, sinon None."""
        key = breaker_key(profile)
        if self.breakers.allow(key):
            return None
        logger.info("module %s: provider %s skipped (circuit open)", module_id, profile.profile_id)
        return AttemptLog(provider_profile=profile.profile_id, status="error", latency_ms=0, error={
            "code": "CIRCUIT_OPEN", "message": f"{key} unreachable recently; skipped until the cooldown expires",
            "status_code": None,
        })

    # ---------------------------------------------------------------- appels
    async def _call(self, profile: Any, request: ModuleRequest) -> CompletionResult:
        if isinstance(profile, LocalLlamaServerProfile):
            return await self._llama.complete(profile, request)
        if isinstance(profile, CloudApiProfile):
            return await self._cloud.complete(profile, request)
        raise _unsupported(profile)

    async def _stream_call(self, profile: Any, request: ModuleRequest) -> AsyncIterator[StreamChunk]:
        if isinstance(profile, LocalLlamaServerProfile):
            source = self._llama.stream(profile, request)
        elif isinstance(profile, CloudApiProfile):
            source = self._cloud.stream(profile, request)
        else:
            raise _unsupported(profile)
        async with aclosing(source) as chunks:
            async for chunk in chunks:
                yield chunk

    def _resolve(self, module_id: str, payload: ModuleRequest | dict[str, Any]):
        request = payload if isinstance(payload, ModuleRequest) else ModuleRequest.model_validate(payload)
        # Snapshot de la matrice au moment de l'appel : un hot-reload concurrent n'affecte pas ce dispatch.
        route = self._config.routing_matrix.modules.get(module_id)
        profiles = [] if route is None else [route.primary] + ([route.fallback] if route.fallback else [])
        return request, route, profiles

    @staticmethod
    def _disabled_module(module_id: str, start: float) -> ModuleEnvelope:
        error = {"code": "MODULE_DISABLED", "message": f"module '{module_id}' is disabled (control panel)"}
        return ModuleEnvelope(module_id=module_id, provider_profile="none", status="error",
                              latency_ms=_elapsed_ms(start), tokens_used=0, data={"error": error})

    # -------------------------------------------------------------- enveloppes
    @staticmethod
    def _unknown_module(module_id: str, start: float) -> ModuleEnvelope:
        error = {"code": "UNKNOWN_MODULE", "message": f"module '{module_id}' is not in the routing matrix"}
        return ModuleEnvelope(module_id=module_id, provider_profile="none", status="error",
                              latency_ms=_elapsed_ms(start), tokens_used=0, data={"error": error})

    @staticmethod
    def _error_envelope(module_id: str, start: float, attempts: list[AttemptLog], has_fallback: bool,
                        **extra_data: Any) -> ModuleEnvelope:
        last = attempts[-1]
        return ModuleEnvelope(
            module_id=module_id, provider_profile=last.provider_profile, status="error",
            latency_ms=_elapsed_ms(start), tokens_used=0,
            data={"error": last.error, "fallback_available": has_fallback, **extra_data},
            fallback_used=len(attempts) > 1, attempts=attempts,
        )

    @staticmethod
    def _log_failure(module_id: str, profile: Any, exc: ConnectorError, attempt_start: float) -> AttemptLog:
        logger.warning("module %s: provider %s failed [%s] %s", module_id, profile.profile_id, exc.code, exc.message)
        return AttemptLog(provider_profile=profile.profile_id, status="error",
                          latency_ms=_elapsed_ms(attempt_start), error=exc.to_dict())

    # ---------------------------------------------------------------- dispatch
    async def dispatch(self, module_id: str, payload: ModuleRequest | dict[str, Any]) -> ModuleEnvelope:
        start = time.perf_counter()
        request, route, profiles = self._resolve(module_id, payload)
        if route is None:
            return self._unknown_module(module_id, start)
        if not route.enabled:
            return self._disabled_module(module_id, start)

        attempts: list[AttemptLog] = []
        for index, profile in enumerate(profiles):
            skipped = self._skip_open(module_id, profile)
            if skipped is not None:
                attempts.append(skipped)
                continue
            attempt_start = time.perf_counter()
            key = breaker_key(profile)
            try:
                result = await self._call(profile, request)
            except ConnectorError as exc:
                self.breakers.failure(key, exc)
                attempts.append(self._log_failure(module_id, profile, exc, attempt_start))
                continue
            except BaseException:
                self.breakers.release_probe(key)
                raise
            self.breakers.success(key)
            attempts.append(AttemptLog(provider_profile=profile.profile_id, status="success",
                                       latency_ms=_elapsed_ms(attempt_start)))
            if index > 0:
                logger.info("module %s: served by fallback %s", module_id, profile.profile_id)
            return ModuleEnvelope(
                module_id=module_id, provider_profile=profile.profile_id, status="success",
                latency_ms=_elapsed_ms(start), tokens_used=result.tokens_completion,
                tokens_prompt=result.tokens_prompt,
                data={"text": result.text, "finish_reason": result.finish_reason, "provider_meta": result.raw},
                fallback_used=index > 0, attempts=attempts,
            )
        return self._error_envelope(module_id, start, attempts, route.fallback is not None)

    async def stream_dispatch(
        self, module_id: str, payload: ModuleRequest | dict[str, Any]
    ) -> AsyncIterator[StreamDelta | StreamResult]:
        start = time.perf_counter()
        request, route, profiles = self._resolve(module_id, payload)
        if route is None:
            yield StreamResult(self._unknown_module(module_id, start))
            return
        if not route.enabled:
            yield StreamResult(self._disabled_module(module_id, start))
            return

        attempts: list[AttemptLog] = []
        for index, profile in enumerate(profiles):
            skipped = self._skip_open(module_id, profile)
            if skipped is not None:
                attempts.append(skipped)
                continue
            attempt_start = time.perf_counter()
            key = breaker_key(profile)
            parts: list[str] = []
            final = StreamChunk(done=True)
            ttft_ms: int | None = None
            try:
                async with aclosing(self._stream_call(profile, request)) as chunks:
                    async for chunk in chunks:
                        if not parts and (chunk.text or chunk.done):
                            self.breakers.success(key)  # premier octet reçu : l'endpoint répond
                        if chunk.text:
                            if ttft_ms is None:
                                ttft_ms = _elapsed_ms(start)
                            parts.append(chunk.text)
                            yield StreamDelta(chunk.text)
                        if chunk.done:
                            final = chunk
            except ConnectorError as exc:
                self.breakers.failure(key, exc)
                attempts.append(self._log_failure(module_id, profile, exc, attempt_start))
                if parts:  # du texte est déjà parti vers l'aval : bascule impossible
                    yield StreamResult(self._error_envelope(
                        module_id, start, attempts, route.fallback is not None,
                        interrupted=True, partial_text="".join(parts),
                    ))
                    return
                continue
            except BaseException:
                self.breakers.release_probe(key)  # flux abandonné (déconnexion) : pas de verdict
                raise
            attempts.append(AttemptLog(provider_profile=profile.profile_id, status="success",
                                       latency_ms=_elapsed_ms(attempt_start)))
            yield StreamResult(ModuleEnvelope(
                module_id=module_id, provider_profile=profile.profile_id, status="success",
                latency_ms=_elapsed_ms(start), tokens_used=final.tokens_completion,
                tokens_prompt=final.tokens_prompt,
                data={"text": "".join(parts), "finish_reason": final.finish_reason, "ttft_ms": ttft_ms},
                fallback_used=index > 0, attempts=attempts,
            ))
            return
        yield StreamResult(self._error_envelope(module_id, start, attempts, route.fallback is not None))


def _unsupported(profile: Any) -> ConnectorError:
    return ConnectorError(
        "UNSUPPORTED_PROVIDER", f"profile type '{profile.type}' is not dispatchable through the LLM router"
    )
