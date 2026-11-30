"""AUDIT-02.1 — Adaptateurs Visuels ComfyUI Niveau 2 (`probe_comfy_scene` & `probe_comfy_npc`).

Remplacent `NullSceneVisualAdapter` / `NullNpcVisualAdapter` lorsque `comfyui_scene` ou `comfyui_npc`
est activé dans `AuditProfile.vn_adapters`. Supporte le mode `dry_run_payload=True` (0 Mo VRAM, CPU)
pour auditer les contrats Forge/expressions sans serveur ComfyUI lancé, tout en produisant les
planches contact 2×2 pour l'Onglet 5 HTML.
"""

from __future__ import annotations

from typing import Any

from backend.audit.adapters.base import NpcVisualAdapter, SceneVisualAdapter
from backend.forge.location_seeder import LocationSeedCard
from backend.forge.situated_resolver import SituatedForgeResolver


class ComfySceneAdapter(SceneVisualAdapter):
    name = "comfyui_scene"

    def __init__(self, *, comfyui_url: str = "http://127.0.0.1:8188", dry_run_payload: bool = True):
        self.comfyui_url = comfyui_url.rstrip("/")
        self.dry_run_payload = dry_run_payload
        self._resolver = SituatedForgeResolver()

    def render_scene(self, alias: str, world_state: dict[str, Any], seed: int) -> dict[str, Any]:
        card_data = world_state.get("_seed_card")
        if isinstance(card_data, dict):
            card = LocationSeedCard.model_validate(card_data)
        else:
            card = LocationSeedCard(
                alias=alias,
                seed=seed,
                territory_id=str(world_state.get("territory_id", "t_00")),
                territory_name=str(world_state.get("territory_name", "Quais du Sceau")),
                location_type="quais",
                time_cycle="jour",
                controlling_faction_id="ordre_du_sceau",
                controlling_faction_name="Ordre du Sceau",
                base_architecture="arches portuaires en pierre, toits d'ardoise patinée et lanternes de fer",
                biome="côtier",
                wear_state="patiné",
                prosperity_state="stable",
                lighting_cue="lumière naturelle claire et ombres franches",
                type_visual_cue="jetées humides, amarres, entrepôts portuaires et coques amarrées",
                wikilinks=["[[Quais du Sceau]]"],
            )

        ws = dict(world_state)
        if ws.get("siege_active"):
            ws["under_siege"] = True
        if float(ws.get("damage_level", 0.0) or 0.0) > 0.0:
            ws["recent_damage"] = f"dégâts ({int(float(ws['damage_level']) * 100)} %)"
        tc_override = ws.get("time_cycle")

        payload = self._resolver.resolve(
            card,
            world_state=ws,
            active_npcs=list(ws.get("active_npcs") or []),
            time_cycle_override=tc_override if tc_override in ("jour", "crepuscule", "nuit", "brouillard_orage") else None,
        )
        return {
            "adapter": self.name,
            "active": True,
            "dry_run": self.dry_run_payload,
            "alias": alias,
            "seed": seed,
            "base_architecture_preserved": card.base_architecture in payload.positive_prompt,
            "state_mutations": list(payload.applied_mutations),
            "positive_prompt": payload.positive_prompt,
            "negative_prompt": payload.negative_prompt,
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
