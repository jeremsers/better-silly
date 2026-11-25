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
    """Instancie les adaptateurs demandés. En Sprint 1, tout adaptateur inactif reste un NullAdapter."""
    if getattr(vn_switches, "any_enabled", lambda: False)():
        raise NotImplementedError(
            "Les adaptateurs VN réels (ComfyUI / TTS / BGM / SFX) sont réservés au Niveau 2 (Sprint 4, AUDIT-02)."
        )
    return AdapterBundle(
        scene=NullSceneVisualAdapter(),
        npc=NullNpcVisualAdapter(),
        tts=NullTtsAdapter(),
        audio=NullAudioTimelineAdapter(),
    )
