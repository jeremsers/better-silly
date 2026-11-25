"""Forgeur d'entités interne (EXT-02) — co-création assistée d'un scénario à partir d'un pitch, sans export SOTA.

    pitch ─► Passe 1 : Architecte (module_a_forge, slot 0, grammaire `entity_forge.gbnf`)
          ─► Passe 2 : Critic de forge (Pydantic : Contrat 4, aucun tableau mutable, ≥ 1 agenda par PNJ, nombre de
                       PNJ, noms uniques, clés normalisées)
          ─► échec : 1 réparation (`max_retries = 1`) — les erreurs exactes sont renvoyées à l'Architecte

Le pack validé se convertit en `EntityCreate` (Contrat 4 inchangé) : `appearance` et `traits` vont dans les
invariants, `initial_state` (sans tableau, RFC 7396) dans l'état initial, `hidden_agendas` dans les agendas cachés.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from backend.models.contracts import ForgePackage, ForgeRequest, ModuleRequest, extract_json_object
from backend.models.dag import EntityCreate, HiddenAgenda, find_list_paths
from backend.router.provider_router import ProviderRouter

FORGE_MODULE = "module_a_forge"
FORGE_MAX_TOKENS = 2048
MAX_REPAIRS = 1
ARCHITECT_TAG = "[ROLE: FORGE_ARCHITECT]"


class ForgeError(Exception):
    def __init__(self, code: str, message: str, errors: list[dict[str, str]] | None = None,
                 attempts: list[dict[str, Any]] | None = None):
        super().__init__(message)
        self.code, self.message, self.errors, self.attempts = code, message, errors or [], attempts or []


@dataclass
class ForgeResult:
    package: ForgePackage
    entities: list[EntityCreate]
    attempts: list[dict[str, Any]] = field(default_factory=list)


def normalize_key(key: str) -> str:
    """Clé d'état normalisée : minuscules, sans accents, `_` pour tout séparateur (ex. « Humeur actuelle »)."""
    folded = unicodedata.normalize("NFKD", str(key)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", folded).strip("_")[:64] or "cle"


def _normalize_keys(value: Any) -> Any:
    if isinstance(value, dict):
        return {normalize_key(k): _normalize_keys(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalize_keys(v) for v in value]
    return value


def _normalize(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalisation déterministe avant validation : clés d'état et identifiants d'agenda."""
    data = dict(raw)
    if isinstance(data.get("world_state"), dict):
        data["world_state"] = _normalize_keys(data["world_state"])
    entities = data.get("entities")
    if isinstance(entities, list):
        normalized = []
        for npc in entities:
            if not isinstance(npc, dict):
                normalized.append(npc)
                continue
            npc = dict(npc)
            if isinstance(npc.get("initial_state"), dict):
                npc["initial_state"] = _normalize_keys(npc["initial_state"])
            if isinstance(npc.get("hidden_agendas"), list):
                npc["hidden_agendas"] = [{**a, "id": normalize_key(a.get("id") or a.get("objective") or "agenda")}
                                         if isinstance(a, dict) else a for a in npc["hidden_agendas"]]
            normalized.append(npc)
        data["entities"] = normalized
    return data


def criticize(raw: dict[str, Any], num_npcs: int | None = None) -> tuple[ForgePackage | None, list[dict[str, str]]]:
    """Critic de forge : pack valide, ou liste d'erreurs `{key, message}` à clé exacte (pour la réparation et l'UI)."""
    data = _normalize(raw)
    errors: list[dict[str, str]] = []
    for scope in ("world_state",):
        for path in find_list_paths(data.get(scope) or {}, scope):
            errors.append({"key": path, "message": "tableau interdit : les collections mutables sont des dictionnaires "
                                                   "clé-valeur (RFC 7396)"})
    for index, npc in enumerate(data.get("entities") or []):
        if isinstance(npc, dict) and isinstance(npc.get("initial_state"), dict):
            for path in find_list_paths(npc["initial_state"], f"entities.{index}.initial_state"):
                errors.append({"key": path, "message": "tableau interdit dans initial_state (RFC 7396)"})
    try:
        package = ForgePackage.model_validate(data)
    except ValidationError as exc:
        errors += [{"key": ".".join(str(p) for p in e["loc"]), "message": e["msg"]}
                   for e in exc.errors(include_url=False)]
        return None, errors
    if num_npcs is not None and len(package.entities) != num_npcs:
        errors.append({"key": "entities", "message": f"{num_npcs} PNJ attendus, {len(package.entities)} reçus"})
    names = [npc.name.strip().casefold() for npc in package.entities]
    for name in {n for n in names if names.count(n) > 1}:
        errors.append({"key": "entities.name", "message": f"nom en double : {name}"})
    for index, npc in enumerate(package.entities):
        ids = [a.id for a in npc.hidden_agendas]
        if len(set(ids)) != len(ids):
            errors.append({"key": f"entities.{index}.hidden_agendas", "message": "identifiants d'agenda en double"})
    if errors:
        return None, errors
    return package, []


def to_entity_creates(package: ForgePackage) -> list[EntityCreate]:
    """Contrat 4 (création d'entité MOD-A1) : aucune modification de son schéma."""
    entities = []
    for npc in package.entities:
        invariants: dict[str, Any] = {}
        if npc.appearance.strip():
            invariants["appearance"] = npc.appearance.strip()
        if npc.traits:
            invariants["core_traits"] = [t.strip() for t in npc.traits if t.strip()]
        entities.append(EntityCreate(
            name=npc.name.strip(), invariants=invariants, initial_state=npc.initial_state,
            initial_agendas={a.id: HiddenAgenda(objective=a.objective, threshold=a.threshold)
                             for a in npc.hidden_agendas},
        ))
    return entities


def architect_prompt(request: ForgeRequest, existing: list[str], world: dict[str, Any] | None) -> str:
    known = ", ".join(existing) if existing else "(aucune)"
    return (
        "Tu es l'Architecte du Forgeur d'entités d'un moteur de jeu de rôle narratif. À partir du pitch, conçois un "
        "monde de départ, des PNJ crédibles et une accroche narrative.\n"
        f"Pitch : {request.pitch.strip()}\n"
        f"Ton : {request.tone.strip() or 'libre'}\n"
        f"Nombre de PNJ : exactement {request.num_npcs}\n"
        f"Entités déjà présentes (ne pas les dupliquer) : {known}\n"
        f"World State actuel : {json.dumps(world or {}, ensure_ascii=False, sort_keys=True)}\n\n"
        "Réponds par un unique objet JSON : {\"world_state\": {…}, \"entities\": [{\"name\": str, \"appearance\": "
        "str, \"traits\": [str], \"initial_state\": {…}, \"hidden_agendas\": [{\"id\": str, \"objective\": str, "
        "\"threshold\": 0.0-1.0}]}], \"opening_scene\": str}. Règles : `world_state` et `initial_state` sont des "
        "dictionnaires clé-valeur (jamais de tableaux : un inventaire s'écrit {\"torche\": {\"qty\": 1}}) ; clés en "
        "snake_case sans accents ; chaque PNJ a 2 à 4 traits contrastés et au moins un agenda caché (identifiant "
        "snake_case, objectif concret, seuil d'activation) ; `opening_scene` est une accroche de 2 à 4 phrases au "
        "présent.\n"
        f"{ARCHITECT_TAG}"
    )


def repair_prompt(base: str, previous: str, errors: list[dict[str, str]]) -> str:
    listed = "\n".join(f"- {e['key']} : {e['message']}" for e in errors)
    return (f"{base}\n\nTa réponse précédente a été rejetée par le Critic de forge :\n{listed}\n"
            f"Réponse rejetée :\n{previous[:3000]}\n\nCorrige exactement ces points et renvoie l'objet JSON complet.\n"
            f"{ARCHITECT_TAG}")


class EntityForger:
    def __init__(self, router: ProviderRouter, max_retries: int = MAX_REPAIRS):
        self._router = router
        self.max_retries = max_retries

    async def forge(self, request: ForgeRequest, existing: list[str] | None = None,
                    world: dict[str, Any] | None = None) -> ForgeResult:
        if request.package is not None:  # pack édité dans l'UI : seul le Critic de forge s'applique
            package, errors = criticize(request.package)
            if package is None:
                raise ForgeError("FORGE_INVALID", "edited package failed validation", errors,
                                 [{"pass": "critic", "status": "rejected", "errors": errors}])
            return ForgeResult(package, to_entity_creates(package), [{"pass": "critic", "status": "accepted"}])
        if not request.pitch.strip():
            raise ForgeError("PITCH_REQUIRED", "a pitch is required to forge entities")

        base = architect_prompt(request, existing or [], world)
        prompt, attempts = base, []
        for attempt in range(self.max_retries + 1):
            stage = "architect" if attempt == 0 else "repair"
            envelope = await self._router.dispatch(FORGE_MODULE, ModuleRequest(
                prompt=prompt, output_format="json", max_tokens=FORGE_MAX_TOKENS))
            if envelope.status == "error":
                error = envelope.data.get("error") or {}
                attempts.append({"pass": stage, "status": "provider_error", "error": error,
                                 "provider_profile": envelope.provider_profile})
                raise ForgeError(error.get("code", "PROVIDER_ERROR"), error.get("message", "forge provider failed"),
                                 attempts=attempts)
            text = envelope.data["text"]
            try:
                raw = extract_json_object(text)
            except ValueError as exc:
                package, errors = None, [{"key": "$", "message": f"JSON illisible : {exc}"}]
            else:
                package, errors = criticize(raw, request.num_npcs)
            attempts.append({"pass": stage, "status": "accepted" if package else "rejected", "errors": errors,
                             "provider_profile": envelope.provider_profile, "latency_ms": envelope.latency_ms,
                             "tokens_used": envelope.tokens_used})
            if package is not None:
                return ForgeResult(package, to_entity_creates(package), attempts)
            prompt = repair_prompt(base, text, errors)
        raise ForgeError("FORGE_INVALID", "forged package failed validation after repair", attempts[-1]["errors"],
                         attempts)
