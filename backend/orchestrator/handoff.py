"""Protocole Hand-off SOTA (MOD-A2, §6.3) — Prompt-Package autonome & import validé du contrat 4.

Export : instructions littéraires orientées émergence + contexte de session + JSON Schema strict (Pydantic),
à copier-coller dans un agent SOTA externe (web ou API). Import : la réponse, souvent bavarde et encadrée de
balises Markdown, est nettoyée, isolée, validée, puis convertie en définition d'entité du Module A.
"""

from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from backend.models.dag import AGENDA_ID_PATTERN, EntityCreate, HiddenAgenda, find_list_paths

SCHEMA_VERSION = "1.6"
_FENCE = re.compile(r"```[\w-]*\s*\n(.*?)```", re.DOTALL)


# --------------------------------------------------------------------------- #
# Contrat 4 (§7.4) — Entity Package
# --------------------------------------------------------------------------- #
class PackageInvariants(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    core_traits: list[str] = Field(default_factory=list, description="Traits profonds, stables.")
    speech_register: str | None = Field(default=None, description="Registre syntaxique et lexical autorisé.")
    red_lines: list[str] = Field(default_factory=list, description="Lignes rouges éthiques ou comportementales.")
    cognitive_biases: list[str] = Field(default_factory=list, description="Biais cognitifs structurels.")
    internal_fractures: list[str] = Field(default_factory=list,
                                          description="Contradictions internes génératrices d'émergence.")


class PackageAgenda(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=AGENDA_ID_PATTERN)
    objective: str = Field(min_length=1)
    target: str | None = None
    progress: float = Field(default=0.0, ge=0.0, le=1.0)
    trigger_threshold: float = Field(ge=0.0, le=1.0)


class StageAssets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sprite_manifest_id: str | None = None


class EntityPackage(BaseModel):
    """Contrat 4 : fiche d'entité échangée avec un agent SOTA externe."""

    model_config = ConfigDict(extra="forbid", title="EntityPackage")

    schema_version: Literal["1.6"]
    invariants: PackageInvariants
    mutable_state: dict[str, Any] = Field(default_factory=dict,
                                          description="Variables mutables de départ : dictionnaires uniquement.")
    hidden_agendas: list[PackageAgenda] = Field(default_factory=list)
    stage_assets: StageAssets = Field(default_factory=StageAssets)

    @field_validator("mutable_state")
    @classmethod
    def _dicts_only(cls, value: dict[str, Any]) -> dict[str, Any]:
        arrays = find_list_paths(value, "mutable_state")
        if arrays:
            raise ValueError(f"mutable collections must be key-value dicts, never arrays: {', '.join(arrays)}")
        return value

    @field_validator("hidden_agendas")
    @classmethod
    def _unique_ids(cls, agendas: list[PackageAgenda]) -> list[PackageAgenda]:
        ids = [a.id for a in agendas]
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            raise ValueError(f"duplicate agenda ids: {', '.join(duplicates)}")
        return agendas

    def to_entity(self) -> EntityCreate:
        """Liste d'agendas du contrat -> dictionnaire indexé par id (invariant : aucun tableau mutable)."""
        invariants = self.invariants.model_dump(exclude={"name"}, exclude_none=True)
        return EntityCreate(
            name=self.invariants.name,
            invariants={k: v for k, v in invariants.items() if v != []},
            initial_state=self.mutable_state,
            initial_agendas={a.id: HiddenAgenda(objective=a.objective, target=a.target, progress=a.progress,
                                                threshold=a.trigger_threshold) for a in self.hidden_agendas},
            sprite_manifest=self.stage_assets.model_dump() if self.stage_assets.sprite_manifest_id else None,
        )


def entity_package_schema() -> dict[str, Any]:
    return EntityPackage.model_json_schema()


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
EMERGENCE_GUIDELINES = """\
- Donne au personnage au moins une **fracture interne** (deux loyautés, valeurs ou peurs incompatibles).
- Ancre des **biais cognitifs** précis qui déformeront sa lecture des actions du joueur.
- Définis 1 à 3 **agendas cachés** avec un seuil de déclenchement réaliste : ils doivent pouvoir progresser
  silencieusement, tour après tour, sans jamais être annoncés au joueur.
- Prévois des **variantes de gravité** : comment ses réactions s'aggravent si ses agendas sont contrariés.
- Évite les clichés : chaque trait doit pouvoir produire un comportement surprenant mais cohérent."""


def build_entity_prompt_package(seed: str, session_title: str, existing: list[dict[str, Any]],
                                world_state: dict[str, Any] | None = None) -> str:
    schema = json.dumps(entity_package_schema(), ensure_ascii=False, indent=2)
    cast = "\n".join(f"- {e['name']} — invariants : {json.dumps(e['invariants'], ensure_ascii=False, sort_keys=True)}"
                     for e in existing) or "- (aucune entité pour l'instant)"
    world = (f"\n## État actuel du monde (nœud actif)\n```json\n"
             f"{json.dumps(world_state, ensure_ascii=False, sort_keys=True, indent=2)}\n```\n") if world_state else ""
    return f"""# Prompt-Package — Forge d'entité (Module A · contrat {SCHEMA_VERSION})

Tu es un forgeur de personnages pour un moteur narratif à agents. Crée **une** entité (PNJ) à partir de la
graine ci-dessous, conçue pour l'émergence de comportements imprévus mais cohérents.

## Graine
{seed.strip()}

## Contexte de la session « {session_title} »
Distribution existante (à ne pas dupliquer, mais à mettre en tension) :
{cast}
{world}
## Consignes d'écriture orientées émergence
{EMERGENCE_GUIDELINES}

## Format de réponse (strict)
Réponds avec **un unique objet JSON** conforme au JSON Schema ci-dessous, sans commentaire. Contraintes :
`schema_version` vaut `"{SCHEMA_VERSION}"` ; `mutable_state` ne contient **que des dictionnaires** (jamais de
tableaux) ; les jauges (`progress`, `trigger_threshold`) sont comprises entre 0.0 et 1.0.

```json
{schema}
```
"""


# --------------------------------------------------------------------------- #
# Import
# --------------------------------------------------------------------------- #
class HandoffImportError(Exception):
    def __init__(self, code: str, message: str, errors: list[dict[str, str]] | None = None):
        super().__init__(message)
        self.code, self.message, self.errors = code, message, errors or []

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "errors": self.errors}


def _json_candidates(text: str) -> list[str]:
    """Blocs délimités par des balises Markdown d'abord, puis le texte brut (réponse bavarde sans balise)."""
    return [block for block in _FENCE.findall(text)] + [text]


def _first_object(text: str) -> dict[str, Any] | None:
    decoder = json.JSONDecoder()
    for candidate in _json_candidates(text):
        start = candidate.find("{")
        while start != -1:
            try:
                value, _ = decoder.raw_decode(candidate, start)
            except json.JSONDecodeError:
                start = candidate.find("{", start + 1)
                continue
            if isinstance(value, dict):
                return value
            start = candidate.find("{", start + 1)
    return None


def parse_entity_package(response_text: str) -> EntityPackage:
    """Isole le JSON d'une réponse SOTA et le valide ; erreurs détaillées par clé exacte."""
    data = _first_object(response_text)
    if data is None:
        raise HandoffImportError("NO_JSON_FOUND", "no JSON object found in the response")
    try:
        return EntityPackage.model_validate(data)
    except ValidationError as exc:
        errors = [{"key": ".".join(str(part) for part in e["loc"]) or "(racine)", "message": e["msg"]}
                  for e in exc.errors(include_url=False)]
        raise HandoffImportError("HANDOFF_INVALID", f"{len(errors)} invalid field(s): "
                                 + ", ".join(e["key"] for e in errors), errors) from exc
