"""AUDIT-02.2 — Adaptateurs Audio Niveau 2 (`probe_tts_voice` & `probe_bgm_sfx`).

Mesurent :
- La cohérence prosodique TTS selon marge `delta_theta`, hésitation et mensonge (`KokoroTtsAuditAdapter`),
- La discipline BGM anti-yo-yo (hystérésis de changement de piste sur 10 tours) et le taux de silence
  SFX par défaut via `StrictSfxDispatcher` (`BgmSfxTimelineAdapter`), 100 % CPU, 0 Mo VRAM.
"""

from __future__ import annotations

from typing import Any

from packages.audit_harness.adapters.base import AudioTimelineAdapter, TtsAdapter
from packages.audit_harness.adapters.sfx_policy import StrictSfxDispatcher


class KokoroTtsAuditAdapter(TtsAdapter):
    name = "tts_voice"

    def synthesize(self, text: str, entity_id: str, prosody_hints: dict[str, Any]) -> dict[str, Any]:
        delta_theta = float(prosody_hints.get("delta_theta", 0.0))
        is_lying = bool(prosody_hints.get("is_lying", False))
        hesitation = abs(delta_theta) < 0.08

        if is_lying:
            profile, rate, pause_ms = "guarded_strained", 0.92, 420
        elif hesitation:
            profile, rate, pause_ms = "hesitant_measured", 0.88, 520
        elif delta_theta < -0.35:
            profile, rate, pause_ms = "firm_refusal", 1.04, 180
        else:
            profile, rate, pause_ms = "steady_neutral", 1.00, 240

        word_count = len((text or "").split())
        est_duration_s = round(max(0.6, (word_count / (2.6 * rate)) + pause_ms / 1000.0), 2)
        return {
            "adapter": self.name,
            "active": True,
            "entity_id": entity_id,
            "prosody_profile": profile,
            "speech_rate": rate,
            "pause_ms": pause_ms,
            "estimated_duration_s": est_duration_s,
            "text_preview": (text or "")[:120],
        }


class BgmSfxTimelineAdapter(AudioTimelineAdapter):
    """Évalue une séquence multi-tours BGM (hystérésis anti-yo-yo) + SFX strict (`SFX-01.1`)."""

    name = "audio_timeline"

    def __init__(self, *, bgm_hysteresis_turns: int = 2):
        self.bgm_hysteresis_turns = max(1, bgm_hysteresis_turns)
        self._current_bgm = "calm_ambient"
        self._pending_bgm: str | None = None
        self._pending_streak = 0
        self._clock_s = 0.0
        self._sfx = StrictSfxDispatcher(clock=lambda: self._clock_s)
        self.bgm_switches = 0

    def _target_bgm(self, stake_cost: float) -> str:
        if stake_cost >= 0.70:
            return "high_tension"
        if stake_cost >= 0.40:
            return "rising_intrigue"
        return "calm_ambient"

    def step(self, turn_index: int, stake_cost: float, text: str) -> dict[str, Any]:
        self._clock_s = float(turn_index) * 5.0
        desired = self._target_bgm(stake_cost)
        switched = False
        if desired != self._current_bgm:
            if desired == self._pending_bgm:
                self._pending_streak += 1
            else:
                self._pending_bgm = desired
                self._pending_streak = 1
            if self._pending_streak >= self.bgm_hysteresis_turns:
                self._current_bgm = desired
                self._pending_bgm = None
                self._pending_streak = 0
                self.bgm_switches += 1
                switched = True
        else:
            self._pending_bgm = None
            self._pending_streak = 0

        # Extrait les cues `sfx:<tag>` éventuels dans le texte et les passe au dispatcher strict
        sfx_played: list[str] = []
        sfx_suppressed: list[str] = []
        for token in (text or "").split():
            if token.startswith("sfx:"):
                raw_cue = token.split(":", 1)[1].strip(".,;!?")
                ev = self._sfx.dispatch(raw_cue, distance=0.25, intensity=0.75)
                if ev is not None:
                    sfx_played.append(ev.tag)
                else:
                    sfx_suppressed.append(raw_cue)

        return {
            "adapter": self.name,
            "active": True,
            "turn_index": turn_index,
            "stake_cost": round(stake_cost, 3),
            "bgm_track": self._current_bgm,
            "bgm_switched": switched,
            "sfx_played": sfx_played,
            "sfx_suppressed": sfx_suppressed,
        }


def run_probe_bgm_sfx_10_turns(adapter: AudioTimelineAdapter) -> dict[str, Any]:
    """Rejoue une séquence standard de 10 tours (montée en tension puis retour au calme) avec cues mixtes."""
    sequence = [
        (1, 0.20, "Les lanternes vacillent. sfx:frisson_du_destin"),
        (2, 0.30, "Un pas sur les dalles. sfx:pas_gravier"),
        (3, 0.55, "La porte s'ouvre lourdement. sfx:porte_bois"),
        (4, 0.62, "Silence tendu dans la salle. sfx:tension_sourde"),
        (5, 0.80, "Les registres claquent sur la table. sfx:parchemin"),
        (6, 0.85, "Un éclair déchire la nuit. sfx:pluie_orage"),
        (7, 0.78, "Menace diffuse dans l'air. sfx:ombre_du_doute"),
        (8, 0.45, "La garde recule lentement. sfx:cliquetis_metal"),
        (9, 0.25, "Le feu reprend doucement. sfx:feu_cheminee"),
        (10, 0.15, "Apaisement final. sfx:soupir_du_temps"),
    ]
    timeline = [adapter.step(t, stake, txt) for t, stake, txt in sequence]
    switches = sum(1 for row in timeline if row.get("bgm_switched"))
    total_played = sum(len(row.get("sfx_played") or []) for row in timeline)
    total_suppressed = sum(len(row.get("sfx_suppressed") or []) for row in timeline)
    abstract_suppressed = [
        c
        for row in timeline
        for c in (row.get("sfx_suppressed") or [])
        if c in ("frisson_du_destin", "tension_sourde", "ombre_du_doute", "soupir_du_temps")
    ]
    return {
        "turns": len(timeline),
        "bgm_switches": switches,
        "anti_yoyo_ok": switches <= 4,
        "sfx_played_count": total_played,
        "sfx_suppressed_count": total_suppressed,
        "abstract_silence_rate": round(len(abstract_suppressed) / 4.0, 4),
        "timeline": timeline,
    }
