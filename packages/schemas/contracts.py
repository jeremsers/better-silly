"""Contrats d'interface modulaires (§7.4) — enveloppes extensibles échangées sur le bus de routage."""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from packages.schemas.dag import find_list_paths

OutputFormat = Literal["text", "json", "jsonl"]


class ModuleRequest(BaseModel):
    """Payload envoyé à `ProviderRouter.dispatch`. `prompt` est le prompt assemblé (Blocs 1→7)."""

    model_config = ConfigDict(extra="forbid")

    prompt: str
    system: str | None = None
    # Format attendu : sous GBNF local il est garanti par la grammaire ; en Cloud une directive est injectée.
    output_format: OutputFormat = "text"
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)  # surcharge du profil
    max_tokens: int | None = Field(default=None, gt=0)
    # v2.0.0 (TAX-01.5) : budget de réflexion System 1 (0) / System 2 (32..256) piloté par I_eff.
    thinking_budget: int | None = Field(default=None, ge=0, le=2048)
    stop: list[str] | None = None
    # Multi-Roll (DAG-03) : omet id_slot pour laisser llama-server répartir les requêtes sur ses slots.
    dynamic_slot: bool = False
    # v2.1 Sprint 4 (STEER-01.1) : payload de contrôle sub-linguistique optionnel (`None` = NullSteerer, 0 champ injecté).
    steering_payload: dict[str, Any] | None = None


class CriticVerdict(BaseModel):
    """Contrat 2 (§7.4)."""

    model_config = ConfigDict(populate_by_name=True)

    passed: bool = Field(alias="pass")
    violations: list[str] = Field(default_factory=list)
    fix_directive: str | None = None

    def to_contract(self) -> dict[str, Any]:
        return self.model_dump(by_alias=True)


class AgendaDelta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agenda_id: str = Field(min_length=1)
    progress_delta: float = Field(ge=-1.0, le=1.0)


AXES = ("raison", "empathie", "audace", "detour")  # UI-01 (M9) : axes invariants du mode « Flemme »
CHOICE_LABEL_MAX = 40
CHOICE_TEXT_MAX = 140


class SuggestedChoice(BaseModel):
    """Choix « Low-Input » : un axe, une étiquette de 2 à 4 mots, une réplique / action à la 1re personne."""

    model_config = ConfigDict(extra="forbid")

    axis: Literal["raison", "empathie", "audace", "detour"]
    label: str = Field(min_length=1, max_length=CHOICE_LABEL_MAX)
    text: str = Field(min_length=1, max_length=CHOICE_TEXT_MAX)


def _clip(text: Any, limit: int) -> str:
    value = " ".join(str(text or "").split())
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def clean_choices(raw: Any) -> list[dict[str, str]]:
    """Choix tolérants (fournisseur sans GBNF) : axes connus seulement, un par axe (le premier prévaut), textes
    bornés, au plus 4 — un choix mal formé est écarté sans invalider la mise à jour du monde."""
    cleaned: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        axis = str(item.get("axis", "")).strip().lower().replace("é", "e")
        label, text = _clip(item.get("label"), CHOICE_LABEL_MAX), _clip(item.get("text"), CHOICE_TEXT_MAX)
        if axis in AXES and axis not in seen and label and text:
            seen.add(axis)
            cleaned.append({"axis": axis, "label": label, "text": text})
    return cleaned[: len(AXES)]


class WorldUpdate(BaseModel):
    """Contrat 3 (§7.4), étendu de `episodic_summary` / `importance` pour l'indexation RAG (MOD-E1)."""

    model_config = ConfigDict(extra="forbid")

    state_merge_patch: dict[str, Any]
    agenda_deltas: list[AgendaDelta] = Field(default_factory=list)  # deltas éphémères, pas d'état mutable
    scene_changed: bool = False
    new_scene_cue: str | None = None
    episodic_summary: str | None = None
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    # M8 (COG-01) — cloisonnement épistémique, optionnels (rétrocompatibles) :
    # personnages présents et témoins directs du tour ("*" = événement public)…
    witnesses: list[str] = Field(default_factory=list)
    # … et projection colorée de chaque PNJ présent (une phrase), retenue seulement si importance >= 0.65.
    perspective_notes: dict[str, str] = Field(default_factory=dict)
    # UI-01 (M9) : 4 choix « Low-Input », un par axe (raison, empathie, audace, détour) — optionnels, nettoyés.
    suggested_choices: list[SuggestedChoice] = Field(default_factory=list)

    @field_validator("suggested_choices", mode="before")
    @classmethod
    def _clean_choices(cls, raw: Any) -> list[dict[str, str]]:
        return clean_choices(raw)

    @field_validator("witnesses")
    @classmethod
    def _strip_witnesses(cls, names: list[str]) -> list[str]:
        return [name.strip() for name in names if name.strip()]

    @field_validator("perspective_notes")
    @classmethod
    def _strip_notes(cls, notes: dict[str, str]) -> dict[str, str]:
        return {name.strip(): note.strip() for name, note in notes.items() if name.strip() and note.strip()}

    @field_validator("state_merge_patch")
    @classmethod
    def _dicts_only(cls, patch: dict[str, Any]) -> dict[str, Any]:
        arrays = find_list_paths(patch, "state_merge_patch")
        if arrays:
            raise ValueError(
                f"mutable collections must be key-value dicts, never arrays (RFC 7396): {', '.join(arrays)}"
            )
        if "entities_overrides" in patch:
            raise ValueError("entities_overrides is reserved to manual X-Ray edits")
        return patch


def extract_json_object(text: str) -> dict[str, Any]:
    """Premier objet JSON du texte, en ignorant fences Markdown et texte autour (sorties Cloud sans GBNF)."""
    decoder = json.JSONDecoder()
    start = text.find("{")
    while start != -1:
        try:
            value, _ = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
            continue
        if isinstance(value, dict):
            return value
        start = text.find("{", start + 1)
    raise ValueError("no JSON object found in text")


class AttemptLog(BaseModel):
    provider_profile: str
    status: Literal["success", "error"]
    latency_ms: int
    error: dict[str, Any] | None = None


class ModuleEnvelope(BaseModel):
    """Contrat 1 (§7.4). Champs au-delà du contrat de base : extensions (fallback, tentatives, tokens prompt)."""

    model_config = ConfigDict(extra="allow")

    module_id: str
    provider_profile: str
    status: Literal["success", "error"]
    latency_ms: int
    tokens_used: int  # tokens générés (completion)
    data: dict[str, Any]
    tokens_prompt: int = 0
    fallback_used: bool = False
    attempts: list[AttemptLog] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Forge d'entités interne (EXT-02, M9) — sortie de l'Architecte validée par le Critic de forge
# --------------------------------------------------------------------------- #
FORGE_TONES_MAX = 80


class ForgeRequest(BaseModel):
    """Pitch → pack d'entités. `package` fourni : pas d'appel LLM, le pack (édité dans l'UI) est revalidé puis appliqué."""

    model_config = ConfigDict(extra="forbid")

    session_id: str | None = None
    pitch: str = Field(default="", max_length=2000)
    num_npcs: int = Field(default=2, ge=1, le=5)
    tone: str = Field(default="", max_length=FORGE_TONES_MAX)
    apply_immediately: bool = False
    node_id: str | None = None  # nœud d'introduction (défaut : racine de la session)
    package: dict[str, Any] | None = None


class ForgedAgenda(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64)
    objective: str = Field(min_length=1, max_length=400)
    threshold: float = Field(default=0.8, ge=0.0, le=1.0)


class ForgedNpc(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    appearance: str = Field(default="", max_length=600)
    traits: list[str] = Field(default_factory=list, max_length=8)
    initial_state: dict[str, Any] = Field(default_factory=dict)
    hidden_agendas: list[ForgedAgenda] = Field(min_length=1, max_length=5)


class ForgePackage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    world_state: dict[str, Any] = Field(default_factory=dict)
    entities: list[ForgedNpc] = Field(min_length=1, max_length=5)
    opening_scene: str = Field(default="", max_length=1500)
