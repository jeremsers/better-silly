"""Bus de routage modulaire (CORE-03) : primaire → fallback, sortie toujours enveloppée.

Deux modes :
- `dispatch()` : réponse complète, bascule sur toute erreur du primaire ;
- `stream_dispatch()` : flux de `StreamDelta` terminé par un unique `StreamResult`. La bascule n'est
  possible que tant qu'aucun fragment n'a été émis vers l'aval ; une coupure en cours de flux produit
  une enveloppe `error` (`data.interrupted = True`, `data.partial_text`).
"""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator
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


@dataclass(frozen=True)
class StreamDelta:
    text: str


@dataclass(frozen=True)
class StreamResult:
    envelope: ModuleEnvelope


class ProviderRouter:
    def __init__(self, config: ConfigManager, llama: LlamaCppConnector, cloud: CloudOpenAIConnector):
        self._config = config
        self._llama = llama
        self._cloud = cloud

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

        attempts: list[AttemptLog] = []
        for index, profile in enumerate(profiles):
            attempt_start = time.perf_counter()
            try:
                result = await self._call(profile, request)
            except ConnectorError as exc:
                attempts.append(self._log_failure(module_id, profile, exc, attempt_start))
                continue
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

        attempts: list[AttemptLog] = []
        for index, profile in enumerate(profiles):
            attempt_start = time.perf_counter()
            parts: list[str] = []
            final = StreamChunk(done=True)
            ttft_ms: int | None = None
            try:
                async with aclosing(self._stream_call(profile, request)) as chunks:
                    async for chunk in chunks:
                        if chunk.text:
                            if ttft_ms is None:
                                ttft_ms = _elapsed_ms(start)
                            parts.append(chunk.text)
                            yield StreamDelta(chunk.text)
                        if chunk.done:
                            final = chunk
            except ConnectorError as exc:
                attempts.append(self._log_failure(module_id, profile, exc, attempt_start))
                if parts:  # du texte est déjà parti vers l'aval : bascule impossible
                    yield StreamResult(self._error_envelope(
                        module_id, start, attempts, route.fallback is not None,
                        interrupted=True, partial_text="".join(parts),
                    ))
                    return
                continue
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
