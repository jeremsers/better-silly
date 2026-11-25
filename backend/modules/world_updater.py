"""World State Updater (MOD-E1, Module E) — JSON Merge Patch RFC 7396 sur l'état T-1, Slot 1.

Le patch est contraint par `grammars/json_merge_patch.gbnf` (aucun tableau possible) puis revalidé par
Pydantic (`WorldUpdate`) : un provider de secours sans GBNF ne peut pas réintroduire de tableau mutable.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from backend.models.contracts import ModuleEnvelope, ModuleRequest, WorldUpdate, extract_json_object
from backend.orchestrator.merge_patch import apply_merge_patch
from backend.orchestrator.prompt_builder import AssembledPrompt, PromptBuilder, PromptPrefix, Role
from backend.router.provider_router import ProviderRouter

WORLD_UPDATER_MODULE = "module_e_world_updater"
UPDATER_MAX_TOKENS = 1280  # M9 : + 4 choix « Low-Input » (≈ 250 tokens)


class WorldUpdateError(Exception):
    def __init__(self, code: str, message: str, envelope: ModuleEnvelope | None = None, details: Any = None):
        super().__init__(message)
        self.code, self.message, self.envelope, self.details = code, message, envelope, details

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "details": self.details}


@dataclass
class AppliedUpdate:
    world_state: dict[str, Any]
    npc_agendas: dict[str, Any]
    overrides_released: list[list[str]] = field(default_factory=list)
    agendas: list[dict[str, Any]] = field(default_factory=list)
    magnitude: int = 0  # nombre de feuilles modifiées par le patch


def leaf_paths(patch: dict[str, Any]) -> list[list[str]]:
    """Chemins des feuilles d'un patch (valeur non-objet, `null` compris) — itératif."""
    paths: list[list[str]] = []
    stack: list[tuple[list[str], Any]] = [([], patch)]
    while stack:
        path, value = stack.pop()
        if isinstance(value, dict) and value:
            stack.extend(([*path, key], child) for key, child in value.items())
        elif path:
            paths.append(path)
    return sorted(paths)


def _release_override(overrides: dict[str, Any], path: list[str]) -> bool:
    """Supprime `path` de entities_overrides (et les dictionnaires devenus vides). Vrai si une surcharge existait."""
    trail: list[tuple[dict[str, Any], str]] = []
    node: Any = overrides
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return False
        trail.append((node, key))
        node = node[key]
    parent, key = trail.pop()
    del parent[key]
    while trail and not parent:
        parent, key = trail.pop()
        del parent[key]
    return True


def _resolve_agenda(agendas: dict[str, Any], agenda_id: str) -> list[tuple[str, dict[str, Any]]]:
    """Agendas visés par un delta. Tolère les identifiants qualifiés par l'entité (`<entity_id>:<agenda_id>`,
    `.` ou `/`) que produit un LLM réel en lisant la structure des agendas au Bloc 2."""
    candidates = [(None, agenda_id)]
    for separator in (":", ".", "/"):
        scope, found, local = agenda_id.rpartition(separator)
        if found and scope and local:
            candidates.append((scope, local))
    for scope, local in candidates:
        matches = [(entity_id, entity_agendas[local]) for entity_id, entity_agendas in agendas.items()
                   if (scope is None or entity_id == scope) and isinstance(entity_agendas, dict)
                   and isinstance(entity_agendas.get(local), dict)]
        if matches:
            return matches
    return []


def _apply_agenda_deltas(npc_agendas: dict[str, Any], update: WorldUpdate) -> tuple[dict[str, Any], list[dict]]:
    agendas = copy.deepcopy(npc_agendas)
    report: list[dict[str, Any]] = []
    for delta in update.agenda_deltas:
        matches = _resolve_agenda(agendas, delta.agenda_id)
        if not matches:
            report.append({"agenda_id": delta.agenda_id, "status": "unknown_agenda", "delta": delta.progress_delta})
            continue
        for entity_id, agenda in matches:
            before = float(agenda.get("progress", 0.0))
            after = round(min(max(before + delta.progress_delta, 0.0), 1.0), 4)
            agenda["progress"] = after
            threshold = agenda.get("threshold", agenda.get("trigger_threshold"))
            entry = {"agenda_id": delta.agenda_id, "entity_id": entity_id, "before": before, "after": after}
            if isinstance(threshold, (int, float)):
                agenda["triggered"] = after >= threshold
                entry["triggered"] = agenda["triggered"]
            report.append(entry)
    return agendas, report


def apply_world_update(world_state: dict[str, Any], npc_agendas: dict[str, Any], update: WorldUpdate) -> AppliedUpdate:
    """Fusion RFC 7396 sur T-1 ; les surcharges X-Ray touchées par le patch sont libérées (le récit reprend la main)."""
    patch = update.state_merge_patch
    new_world = apply_merge_patch(world_state, patch)
    overrides = copy.deepcopy(world_state.get("entities_overrides", {}))
    released = [path[1:] for path in leaf_paths(patch)
                if path and path[0] == "entities" and len(path) > 1 and _release_override(overrides, path[1:])]
    new_world["entities_overrides"] = overrides
    agendas, report = _apply_agenda_deltas(npc_agendas, update)
    return AppliedUpdate(new_world, agendas, released, report, magnitude=len(leaf_paths(patch)))


class WorldStateUpdater:
    def __init__(self, router: ProviderRouter, builder: PromptBuilder):
        self._router = router
        self._builder = builder

    async def propose(self, prefix: PromptPrefix, turn_input: str | None, candidate: str,
                      current_scene: str | None = None) -> tuple[WorldUpdate, ModuleEnvelope, AssembledPrompt]:
        """Préfixe Blocs 1-4 partagé avec le tour ; le texte validé n'entre qu'au Bloc 7 (candidate_output).

        Le décor courant est rappelé en directive (Bloc 5) : sans décor établi, le premier lieu identifiable doit
        ouvrir la scène (sinon une session qui commence sur place n'aurait jamais ni décor ni musique).
        """
        prompt = await self._builder.assemble(prefix, Role.WORLD_UPDATER, turn_input, candidate_output=candidate,
                                              directives=[scene_directive(current_scene)])
        envelope = await self._router.dispatch(WORLD_UPDATER_MODULE, ModuleRequest(
            prompt=prompt.prompt, output_format="json", max_tokens=UPDATER_MAX_TOKENS,
        ))
        if envelope.status == "error":
            error = envelope.data.get("error") or {}
            raise WorldUpdateError(error.get("code", "PROVIDER_ERROR"), error.get("message", "world updater failed"),
                                   envelope)
        try:
            update = WorldUpdate.model_validate(extract_json_object(envelope.data["text"]))
        except ValidationError as exc:
            details = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors(include_url=False)]
            raise WorldUpdateError("INVALID_PATCH", "world update failed schema validation", envelope, details) from exc
        except ValueError as exc:
            raise WorldUpdateError("INVALID_PATCH", str(exc), envelope, envelope.data["text"][:500]) from exc
        return update, envelope, prompt


def scene_directive(current_scene: str | None) -> str:
    """Rappel du décor courant pour le World Updater (scene_changed / new_scene_cue)."""
    if current_scene and current_scene.strip():
        return (f"Décor courant : « {current_scene.strip()} ». scene_changed seulement si l'action quitte ce lieu "
                "(new_scene_cue = nouveau libellé court).")
    return ("Aucun décor n'est encore établi : si le tour se déroule dans un lieu identifiable, pose "
            "scene_changed = true et new_scene_cue = libellé court de ce lieu (lieu, moment).")
