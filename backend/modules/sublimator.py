"""Sublimateur de Prompt (MOD-B1, Module B) — saisie télégraphique => prose littéraire, sans changer l'intention.

Slot 0, même préfixe (Blocs 1-4) que le tour du Narrateur qui suivra : la sublimation réchauffe le Prefix
Cache au lieu de le polluer. La saisie brute n'entre qu'au Bloc 7. Une garde déterministe vérifie que les
termes porteurs de l'intention se retrouvent dans la prose (avertissement UI, jamais bloquant).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from backend.config import ConfigManager
from backend.models.contracts import ModuleRequest
from backend.orchestrator.prompt_builder import PromptBuilder, Role
from backend.router.provider_router import ProviderRouter

SUBLIMATOR_MODULE = "module_b_sublimator"
SUBLIMATOR_MAX_TOKENS = 400
INTENT_MIN_COVERAGE = 0.6
STEM = 5  # racine comparée : « menace », « menaçant » et « menaces » partagent « menac »

STOPWORDS = frozenset("""
avec dans pour mais sans sous vers chez entre après avant pendant depuis comme alors aussi bien très plus moins
tout toute tous toutes cette ceux celle celui elle elles nous vous leur leurs mais donc puis quand quoi dont
être avoir fait faire suis sont était lui son ses sur une des les aux est que qui pas par ton tes mon mes
""".split())


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def intent_terms(text: str) -> list[str]:
    """Racines des mots porteurs de sens (≥ 4 lettres, hors mots-outils), dans l'ordre d'apparition."""
    seen: dict[str, None] = {}
    for word in re.findall(r"[a-z]+", _fold(text)):
        if len(word) >= 4 and word not in STOPWORDS:
            seen.setdefault(word[:STEM], None)
    return list(seen)


def intent_coverage(raw: str, sublimated: str) -> tuple[float, list[str]]:
    """Part des termes porteurs de la saisie brute retrouvés dans la prose ; termes manquants."""
    terms = intent_terms(raw)
    if not terms:
        return 1.0, []
    prose = set(intent_terms(sublimated))
    missing = [t for t in terms if t not in prose]
    return round(1 - len(missing) / len(terms), 3), missing


def clean_prose(text: str) -> str:
    """Retire les artefacts usuels : balises de code, guillemets englobants, préambule « Voici… : »."""
    text = re.sub(r"^```[\w-]*\s*|\s*```$", "", text.strip())
    text = re.sub(r"^(voici|version sublimée|prose)[^:\n]{0,60}:\s*", "", text, flags=re.IGNORECASE)
    pairs = {'"': '"', "«": "»", "“": "”"}
    if len(text) > 1 and text[0] in pairs and text.endswith(pairs[text[0]]):
        text = text[1:-1]
    return text.strip()


@dataclass
class Sublimation:
    enabled: bool
    raw_input: str
    sublimated_text: str | None = None
    intent_coverage: float | None = None
    missing_terms: list[str] = field(default_factory=list)
    intent_warning: bool = False
    metrics: dict[str, Any] = field(default_factory=dict)
    error: dict[str, Any] | None = None


class Sublimator:
    def __init__(self, router: ProviderRouter, builder: PromptBuilder, config: ConfigManager):
        self._router = router
        self._builder = builder
        self._config = config

    @property
    def enabled(self) -> bool:
        return self._config.routing_matrix.is_enabled(SUBLIMATOR_MODULE)

    async def sublimate(self, parent_node_id: str, raw_input: str) -> Sublimation:
        if not self.enabled:  # module désactivé : contournement, la saisie brute alimente le prompt
            return Sublimation(enabled=False, raw_input=raw_input)
        # Même préfixe que le tour qui suivra (requête RAG = saisie brute) ; saisie brute au Bloc 7 uniquement.
        prefix = await self._builder.build_prefix(parent_node_id, raw_input)
        prompt = await self._builder.assemble(prefix, Role.SUBLIMATOR, raw_input)
        envelope = await self._router.dispatch(SUBLIMATOR_MODULE, ModuleRequest(
            prompt=prompt.prompt, output_format="text", max_tokens=SUBLIMATOR_MAX_TOKENS,
        ))
        metrics = {"provider_profile": envelope.provider_profile, "latency_ms": envelope.latency_ms,
                   "tokens_used": envelope.tokens_used, "prompt_tokens": prompt.total_tokens}
        if envelope.status == "error":
            return Sublimation(enabled=True, raw_input=raw_input, metrics=metrics, error=envelope.data.get("error"))
        prose = clean_prose(envelope.data["text"])
        if not prose:
            return Sublimation(enabled=True, raw_input=raw_input, metrics=metrics,
                               error={"code": "EMPTY_RESPONSE", "message": "sublimator returned no prose"})
        coverage, missing = intent_coverage(raw_input, prose)
        return Sublimation(enabled=True, raw_input=raw_input, sublimated_text=prose, intent_coverage=coverage,
                           missing_terms=missing, intent_warning=coverage < INTENT_MIN_COVERAGE, metrics=metrics)
