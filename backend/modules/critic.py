"""Critic / Auditeur (MOD-D1, Module D) — audit synchrone du brouillon du Narrateur, Slot 0.

Grille : sycophancy / out-of-character, godmoding, cohérence physique avec le World State effectif,
respect des agendas cachés. Verdict contraint par `grammars/critic_verdict.gbnf` (contrat 2). Le Critic
réutilise le préfixe Blocs 1-4 du Narrateur (Prefix Cache) ; le brouillon n'entre qu'au Bloc 7.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import ValidationError

from backend.config import ConfigManager
from backend.models.contracts import CriticVerdict, ModuleRequest, extract_json_object
from backend.orchestrator.prompt_builder import PromptBuilder, PromptPrefix, Role
from backend.router.provider_router import ProviderRouter

CRITIC_MODULE = "module_d_critic"
CRITIC_MAX_TOKENS = 512  # pire cas borné par critic_verdict.gbnf (5 × 200 + 400 caractères)
VIOLATION_CATEGORIES = ("Sycophancy", "OOC", "Godmoding", "Coherence", "Agenda")

AuditStatus = Literal["pass", "fail", "unavailable", "invalid_verdict"]


@dataclass
class CriticAudit:
    status: AuditStatus
    verdict: CriticVerdict | None
    record: dict[str, Any] = field(default_factory=dict)  # trace X-Ray complète de la tentative

    @property
    def blocking(self) -> bool:
        """Seul un rejet explicite bloque : un Critic indisponible ne doit pas figer le récit."""
        return self.status == "fail"


class Critic:
    def __init__(self, router: ProviderRouter, builder: PromptBuilder, config: ConfigManager):
        self._router = router
        self._builder = builder
        self._config = config

    @property
    def enabled(self) -> bool:
        return self._config.routing_matrix.is_enabled(CRITIC_MODULE)

    async def audit(self, prefix: PromptPrefix, turn_input: str | None, candidate: str, attempt: int) -> CriticAudit:
        prompt = await self._builder.assemble(prefix, Role.CRITIC, turn_input, candidate_output=candidate)
        envelope = await self._router.dispatch(CRITIC_MODULE, ModuleRequest(
            prompt=prompt.prompt, output_format="json", max_tokens=CRITIC_MAX_TOKENS,
        ))
        record: dict[str, Any] = {
            "attempt": attempt, "provider_profile": envelope.provider_profile, "latency_ms": envelope.latency_ms,
            "tokens_used": envelope.tokens_used, "prompt_tokens": prompt.total_tokens,
        }
        if envelope.status == "error":
            record.update(status="unavailable", error=envelope.data.get("error"))
            return CriticAudit("unavailable", None, record)
        try:
            verdict = CriticVerdict.model_validate(extract_json_object(envelope.data["text"]))
        except (ValueError, ValidationError) as exc:
            record.update(status="invalid_verdict",
                          error={"message": str(exc)[:300], "raw": envelope.data["text"][:500]})
            return CriticAudit("invalid_verdict", None, record)
        status: AuditStatus = "pass" if verdict.passed else "fail"
        record.update(status=status, verdict=verdict.to_contract())
        return CriticAudit(status, verdict, record)

    @staticmethod
    def fix_directive(verdict: CriticVerdict, attempt: int) -> str:
        fix = verdict.fix_directive or "; ".join(verdict.violations) or "Corrige les incohérences relevées."
        return f"Correction requise par le Critic (tentative {attempt + 1}) : {fix}"
