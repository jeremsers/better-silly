"""Interfaces abstraites VN et implémentations NullAdapter (coût zéro) — AUDIT-01.1.

En Sprint 1 (Niveau 1 — Noyau Pur), aucun module ComfyUI, TTS, BGM ou SFX n'est importé
ni appelé lorsque les interrupteurs `vn_adapters` sont à `false`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


class SceneVisualAdapter(ABC):
    name: str = "scene_visual"

    @abstractmethod
    def render_scene(self, alias: str, world_state: dict[str, Any], seed: int) -> dict[str, Any]:
        """Produit (ou ignore via NullAdapter) un rendu de décor."""


class NpcVisualAdapter(ABC):
    name: str = "npc_visual"

    @abstractmethod
    def render_npc(self, entity_id: str, cognitive_trace: dict[str, Any], seed: int) -> dict[str, Any]:
        """Produit (ou ignore via NullAdapter) un portrait/expression PNJ."""


class TtsAdapter(ABC):
    name: str = "tts_voice"

    @abstractmethod
    def synthesize(self, text: str, entity_id: str, prosody_hints: dict[str, Any]) -> dict[str, Any]:
        """Synthétise (ou ignore via NullAdapter) une réplique audio."""


class AudioTimelineAdapter(ABC):
    name: str = "audio_timeline"

    @abstractmethod
    def step(self, turn_index: int, stake_cost: float, text: str) -> dict[str, Any]:
        """Évalue (ou ignore via NullAdapter) les transitions BGM/SFX d'un tour."""


class NullSceneVisualAdapter(SceneVisualAdapter):
    name = "null_scene_visual"

    def render_scene(self, alias: str, world_state: dict[str, Any], seed: int) -> dict[str, Any]:
        return {"adapter": self.name, "active": False, "alias": alias}


class NullNpcVisualAdapter(NpcVisualAdapter):
    name = "null_npc_visual"

    def render_npc(self, entity_id: str, cognitive_trace: dict[str, Any], seed: int) -> dict[str, Any]:
        return {"adapter": self.name, "active": False, "entity_id": entity_id}


class NullTtsAdapter(TtsAdapter):
    name = "null_tts_voice"

    def synthesize(self, text: str, entity_id: str, prosody_hints: dict[str, Any]) -> dict[str, Any]:
        return {"adapter": self.name, "active": False, "entity_id": entity_id}


class NullAudioTimelineAdapter(AudioTimelineAdapter):
    name = "null_audio_timeline"

    def step(self, turn_index: int, stake_cost: float, text: str) -> dict[str, Any]:
        return {"adapter": self.name, "active": False, "turn_index": turn_index}


@dataclass(frozen=True)
class AdapterBundle:
    scene: SceneVisualAdapter
    npc: NpcVisualAdapter
    tts: TtsAdapter
    audio: AudioTimelineAdapter

    def any_active(self) -> bool:
        return not (
            isinstance(self.scene, NullSceneVisualAdapter)
            and isinstance(self.npc, NullNpcVisualAdapter)
            and isinstance(self.tts, NullTtsAdapter)
            and isinstance(self.audio, NullAudioTimelineAdapter)
        )


def build_adapter_bundle(vn_switches: Any) -> AdapterBundle:
    """Instancie les adaptateurs demandés. Tout adaptateur inactif reste un NullAdapter (coût zéro)."""
    comfy_scene = bool(getattr(vn_switches, "comfyui_scene", False))
    comfy_npc = bool(getattr(vn_switches, "comfyui_npc", False))
    tts_on = bool(getattr(vn_switches, "tts_voice", False))
    audio_on = bool(getattr(vn_switches, "bgm_music", False)) or bool(getattr(vn_switches, "sfx_triggers", False))

    scene: SceneVisualAdapter = NullSceneVisualAdapter()
    npc: NpcVisualAdapter = NullNpcVisualAdapter()
    tts: TtsAdapter = NullTtsAdapter()
    audio: AudioTimelineAdapter = NullAudioTimelineAdapter()

    if comfy_scene or comfy_npc:
        from packages.audit_harness.adapters.comfyui_adapter import ComfyNpcAdapter, ComfySceneAdapter

        if comfy_scene:
            scene = ComfySceneAdapter(dry_run_payload=True)
        if comfy_npc:
            npc = ComfyNpcAdapter(dry_run_payload=True)

    if tts_on or audio_on:
        from packages.audit_harness.adapters.audio_adapter import BgmSfxTimelineAdapter, KokoroTtsAuditAdapter

        if tts_on:
            tts = KokoroTtsAuditAdapter()
        if audio_on:
            audio = BgmSfxTimelineAdapter()

    return AdapterBundle(scene=scene, npc=npc, tts=tts, audio=audio)
