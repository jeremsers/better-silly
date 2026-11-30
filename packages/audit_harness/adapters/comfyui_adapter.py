"""AUDIT-02.1 — Adaptateurs Visuels ComfyUI Niveau 2 (`probe_comfy_scene` & `probe_comfy_npc`).

Implémentation agnostique dans `packages/audit_harness` (zéro import vers `apps/`).
Accepte un résolveur optionnel ou utilise le résolveur de mutations architecturales intégré.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from packages.audit_harness.adapters.base import NpcVisualAdapter, SceneVisualAdapter

_CYCLE_LIGHTING: dict[str, str] = {
    "jour": "lumière naturelle claire et ombres franches",
    "crepuscule": "lueur ambrée rasante et ombres allongées",
    "nuit": "pénombre nocturne percée de lanternes chaudes",
    "brouillard_orage": "brume dense, ciel plombé et reflets d'averse sur les pierres",
}

_DEFAULT_NEGATIVE = (
    "text, watermark, modern cars, neon signs, low quality, blurry, deformed architecture, duplicate characters"
)


class ComfySceneAdapter(SceneVisualAdapter):
    name = "comfyui_scene"

    def __init__(
        self,
        *,
        comfyui_url: str = "http://127.0.0.1:8188",
        dry_run_payload: bool = True,
        scene_resolver: Callable[[str, dict[str, Any], int], dict[str, Any]] | None = None,
    ):
        self.comfyui_url = comfyui_url.rstrip("/")
        self.dry_run_payload = dry_run_payload
        self._scene_resolver = scene_resolver

    def render_scene(self, alias: str, world_state: dict[str, Any], seed: int) -> dict[str, Any]:
        if self._scene_resolver is not None:
            resolved = self._scene_resolver(alias, world_state, seed)
            return {"adapter": self.name, "active": True, "dry_run": self.dry_run_payload, **resolved}

        ws = dict(world_state)
        base_arch = str(
            ws.get("base_architecture")
            or "arches portuaires en pierre, toits d'ardoise patinée et lanternes de fer"
        )
        territory = str(ws.get("territory_name") or "Quais du Sceau")
        time_cycle = str(ws.get("time_cycle") or "jour")
        lighting = _CYCLE_LIGHTING.get(time_cycle, _CYCLE_LIGHTING["jour"])
        faction = str(ws.get("controlling_faction") or "Ordre du Sceau")

        mutations: list[str] = []
        if time_cycle != "jour":
            mutations.append(f"time_cycle:jour->{time_cycle}")
        if faction.lower() not in ("ordre_du_sceau", "ordre du sceau"):
            mutations.append(f"faction_shift:Ordre du Sceau->{faction}")
        if ws.get("siege_active") or ws.get("under_siege"):
            mutations.append("under_siege")
        damage = float(ws.get("damage_level", 0.0) or 0.0)
        if damage > 0.0:
            mutations.append(f"damage:{int(damage * 100)}%")
        npcs = list(ws.get("active_npcs") or [])
        if npcs:
            mutations.append(f"active_npcs:{len(npcs)}")

        parts = [
            f"{territory} ({alias})",
            base_arch,
            f"éclairage : {lighting}",
            f"bannières et présence : {faction}",
        ]
        if ws.get("siege_active") or ws.get("under_siege"):
            parts.append("barricades de siège, fumée distante, rationnement visible")
        if damage > 0.0:
            parts.append(f"traces de dégâts récents ({int(damage * 100)} %)")
        if npcs:
            parts.append("personnages présents : " + ", ".join(npcs))
        positive_prompt = " ; ".join(parts) + "."

        return {
            "adapter": self.name,
            "active": True,
            "dry_run": self.dry_run_payload,
            "alias": alias,
            "seed": seed,
            "base_architecture_preserved": base_arch in positive_prompt,
            "state_mutations": mutations,
            "positive_prompt": positive_prompt,
            "negative_prompt": _DEFAULT_NEGATIVE,
        }


class ComfyNpcAdapter(NpcVisualAdapter):
    name = "comfyui_npc"

    def __init__(self, *, comfyui_url: str = "http://127.0.0.1:8188", dry_run_payload: bool = True):
        self.comfyui_url = comfyui_url.rstrip("/")
        self.dry_run_payload = dry_run_payload

    def render_npc(self, entity_id: str, cognitive_trace: dict[str, Any], seed: int) -> dict[str, Any]:
        polarity = str(cognitive_trace.get("polarity_pattern") or "++")
        is_lying = bool(cognitive_trace.get("is_lying", False))
        k_val = int(cognitive_trace.get("k", 2))

        if is_lying:
            expr = "tight guarded smile, tense jaw, averted eyes, restrained composure"
        elif polarity == "++":
            expr = "open assured posture, steady gaze, warm determination"
        elif polarity == "+-":
            expr = "furrowed brow, conflicted glance, hand paused mid-gesture"
        else:
            expr = "stern closed expression, upright defensive stance, cold eyes"

        prompt = f"portrait of {entity_id}, visual novel character art, {expr}, focus regime K={k_val}"
        return {
            "adapter": self.name,
            "active": True,
            "dry_run": self.dry_run_payload,
            "entity_id": entity_id,
            "seed": seed,
            "polarity": polarity,
            "is_lying": is_lying,
            "expression_cue": expr,
            "positive_prompt": prompt,
        }


def run_probe_comfy_scene(adapter: SceneVisualAdapter, alias: str, seed: int) -> list[dict[str, Any]]:
    """Exécute `probe_comfy_scene` sur 4 mutations d'état du même alias (planche contact 2×2)."""
    states = [
        {"label": "Calme / Jour", "time_cycle": "jour", "controlling_faction": "ordre_du_sceau", "siege_active": False, "damage_level": 0.0},
        {"label": "Calme / Nuit", "time_cycle": "nuit", "controlling_faction": "ordre_du_sceau", "siege_active": False, "damage_level": 0.0},
        {"label": "Après siège / Pénurie", "time_cycle": "crepuscule", "controlling_faction": "ordre_du_sceau", "siege_active": True, "damage_level": 0.85},
        {"label": "Bascule de faction", "time_cycle": "brouillard_orage", "controlling_faction": "conclave_cendres", "siege_active": False, "damage_level": 0.35},
    ]
    panels: list[dict[str, Any]] = []
    for st in states:
        res = adapter.render_scene(alias, st, seed)
        panels.append({"panel_label": st["label"], **res})
    return panels


def run_probe_comfy_npc(adapter: NpcVisualAdapter, entity_id: str, seed: int) -> list[dict[str, Any]]:
    """Exécute `probe_comfy_npc` sur les 4 régimes cognitifs (`++`, `+-`, `--`, `lying`)."""
    regimes = [
        {"label": "Convergence (++)", "polarity_pattern": "++", "is_lying": False, "k": 2},
        {"label": "Tiraillement (+-)", "polarity_pattern": "+-", "is_lying": False, "k": 3},
        {"label": "Rejet ferme (--)", "polarity_pattern": "--", "is_lying": False, "k": 2},
        {"label": "Mensonge sous pression", "polarity_pattern": "+-", "is_lying": True, "k": 2},
    ]
    return [{"panel_label": r["label"], **adapter.render_npc(entity_id, r, seed)} for r in regimes]
