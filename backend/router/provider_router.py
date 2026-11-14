"""Bus de routage modulaire (CORE-03) : primaire → fallback, sortie toujours enveloppée."""

from __future__ import annotations

import logging
import time
from typing import Any

from backend.config import CloudApiProfile, ConfigManager, LocalLlamaServerProfile
from backend.connectors.base import CompletionResult, ConnectorError
from backend.connectors.cloud_openai import CloudOpenAIConnector
from backend.connectors.llama_cpp import LlamaCppConnector
from backend.models.contracts import AttemptLog, ModuleEnvelope, ModuleRequest

logger = logging.getLogger("orchestrator.router")


def _elapsed_ms(start: float) -> int:
    return round((time.perf_counter() - start) * 1000)


class ProviderRouter:
    def __init__(self, config: ConfigManager, llama: LlamaCppConnector, cloud: CloudOpenAIConnector):
        self._config = config
        self._llama = llama
        self._cloud = cloud

    async def _call(self, profile: Any, request: ModuleRequest) -> CompletionResult:
        if isinstance(profile, LocalLlamaServerProfile):
            return await self._llama.complete(profile, request)
        if isinstance(profile, CloudApiProfile):
            return await self._cloud.complete(profile, request)
        raise ConnectorError(
            "UNSUPPORTED_PROVIDER", f"profile type '{profile.type}' is not dispatchable through the LLM router"
        )

    async def dispatch(self, module_id: str, payload: ModuleRequest | dict[str, Any]) -> ModuleEnvelope:
        start = time.perf_counter()
        request = payload if isinstance(payload, ModuleRequest) else ModuleRequest.model_validate(payload)
        # Snapshot de la matrice au moment de l'appel : un hot-reload concurrent n'affecte pas ce dispatch.
        route = self._config.routing_matrix.modules.get(module_id)
        if route is None:
            error = {"code": "UNKNOWN_MODULE", "message": f"module '{module_id}' is not in the routing matrix"}
            return ModuleEnvelope(
                module_id=module_id, provider_profile="none", status="error",
                latency_ms=_elapsed_ms(start), tokens_used=0, data={"error": error},
            )

        profiles = [route.primary] + ([route.fallback] if route.fallback is not None else [])
        attempts: list[AttemptLog] = []
        for index, profile in enumerate(profiles):
            attempt_start = time.perf_counter()
            try:
                result = await self._call(profile, request)
            except ConnectorError as exc:
                attempts.append(AttemptLog(
                    provider_profile=profile.profile_id, status="error",
                    latency_ms=_elapsed_ms(attempt_start), error=exc.to_dict(),
                ))
                logger.warning("module %s: provider %s failed [%s] %s", module_id, profile.profile_id,
                               exc.code, exc.message)
                continue
            attempts.append(AttemptLog(
                provider_profile=profile.profile_id, status="success", latency_ms=_elapsed_ms(attempt_start),
            ))
            if index > 0:
                logger.info("module %s: served by fallback %s", module_id, profile.profile_id)
            return ModuleEnvelope(
                module_id=module_id,
                provider_profile=profile.profile_id,
                status="success",
                latency_ms=_elapsed_ms(start),
                tokens_used=result.tokens_completion,
                tokens_prompt=result.tokens_prompt,
                data={"text": result.text, "finish_reason": result.finish_reason, "provider_meta": result.raw},
                fallback_used=index > 0,
                attempts=attempts,
            )

        last = attempts[-1]
        return ModuleEnvelope(
            module_id=module_id,
            provider_profile=last.provider_profile,
            status="error",
            latency_ms=_elapsed_ms(start),
            tokens_used=0,
            data={"error": last.error, "fallback_available": route.fallback is not None},
            fallback_used=len(attempts) > 1,
            attempts=attempts,
        )
