"""Directeur de Tension (MOD-E1, Module C) — détection de stagnation et consigne de rythme du tour suivant.

Algorithme déterministe (tours sans changement de scène, ampleur des changements d'état) ; quand la scène
stagne et que `module_c_pacing` est routé, le LLM (Slot 1, même préfixe Blocs 1-4, dernier tour au Bloc 7)
formule la consigne. Sinon, ou en cas d'échec, une consigne algorithmique est retenue.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError

from backend.config import ConfigManager
from backend.models.contracts import ModuleRequest, extract_json_object
from backend.orchestrator.prompt_builder import PromptBuilder, PromptPrefix, Role
from backend.router.provider_router import ProviderRouter

PACING_MODULE = "module_c_pacing"
MAGNITUDE_WINDOW = 3
STAGNATION_THRESHOLD = 0.6
NPC_INITIATIVE_THRESHOLD = 0.85

ALGORITHMIC_DIRECTIVE = (
    "La scène stagne : introduis une rupture (événement extérieur, arrivée d'un tiers, changement d'ambiance) "
    "ou fais progresser ouvertement l'agenda caché le plus avancé d'un PNJ."
)


class PacingVerdict(BaseModel):
    stagnation: bool
    npc_initiative: bool = False
    directive: str | None = None


@dataclass
class PacingMetrics:
    turns_since_scene_change: int
    recent_magnitudes: list[int] = field(default_factory=list)
    stagnation_score: float = 0.0
    stagnating: bool = False
    # Intensité dramatique (0 → 1) : ampleur des changements d'état récents, le dernier tour pesant davantage.
    # Pilote le palier musical du moteur BGM (M7 : calm < 0,35 ≤ tense < 0,70 ≤ climax).
    tension_score: float = 0.0

    def as_directives(self) -> list[str]:
        return [
            f"Métriques de rythme — tours sans changement de scène : {self.turns_since_scene_change}",
            f"Métriques de rythme — changements d'état récents : {self.recent_magnitudes}",
            f"Métriques de rythme — score de stagnation : {self.stagnation_score:.2f}",
        ]


class PacingController:
    def __init__(self, router: ProviderRouter, builder: PromptBuilder, config: ConfigManager,
                 stagnation_turns: int = 3):
        self._router = router
        self._builder = builder
        self._config = config
        self._stagnation_turns = stagnation_turns

    @property
    def enabled(self) -> bool:
        return self._config.routing_matrix.is_enabled(PACING_MODULE)

    def measure(self, previous: dict[str, Any], scene_changed: bool, magnitude: int) -> PacingMetrics:
        turns = 0 if scene_changed else int(previous.get("turns_since_scene_change", 0)) + 1
        magnitudes = [*previous.get("recent_magnitudes", []), magnitude][-MAGNITUDE_WINDOW:]
        # 60 % : immobilité du lieu ; 40 % : faiblesse des changements d'état récents.
        immobility = min(turns / self._stagnation_turns, 1.0)
        calm = 1.0 - min((sum(magnitudes) / len(magnitudes)) / 3.0, 1.0)
        score = round(0.6 * immobility + 0.4 * calm, 3)
        tension = round(min(1.0, 0.6 * (1.0 - calm) + 0.4 * min(magnitude / 4.0, 1.0)), 3)
        return PacingMetrics(turns, magnitudes, score, score >= STAGNATION_THRESHOLD, tension)

    async def plan(self, prefix: PromptPrefix, turn_input: str | None, candidate: str,
                   metrics: PacingMetrics) -> dict[str, Any]:
        plan: dict[str, Any] = {"metrics": asdict(metrics), "directive": None, "npc_initiative": False,
                                "source": "algorithm"}
        if not self.enabled:  # C-Pacing désactivé (MVP-01) : métriques suivies, aucune consigne injectée
            return plan | {"source": "disabled"}
        if not metrics.stagnating:
            return plan
        plan.update(directive=ALGORITHMIC_DIRECTIVE, npc_initiative=metrics.stagnation_score >= NPC_INITIATIVE_THRESHOLD)
        prompt = await self._builder.assemble(prefix, Role.PACING, turn_input, candidate_output=candidate,
                                              directives=metrics.as_directives())
        envelope = await self._router.dispatch(PACING_MODULE, ModuleRequest(
            prompt=prompt.prompt, output_format="json", max_tokens=200,
        ))
        plan["llm"] = {"provider_profile": envelope.provider_profile, "latency_ms": envelope.latency_ms,
                       "status": envelope.status}
        if envelope.status == "error":
            plan["llm"]["error"] = envelope.data.get("error")
            return plan
        try:
            verdict = PacingVerdict.model_validate(extract_json_object(envelope.data["text"]))
        except (ValueError, ValidationError) as exc:
            plan["llm"]["error"] = {"code": "INVALID_PACING_VERDICT", "message": str(exc)[:300]}
            return plan
        plan.update(source="llm", npc_initiative=verdict.npc_initiative,
                    directive=verdict.directive if verdict.stagnation else None)
        return plan
