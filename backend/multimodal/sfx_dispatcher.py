"""SFX-01.1 — Dispatcher Audio / SFX à Vocabulaire Physique Fermé & Silence par Défaut (0 Mo VRAM).

Corrige l'effet « bruit random » :
1. Liste blanche fermée de tags physiques courts (`sfx_manifest.json` : `porte_bois`, `pas_gravier`,
   `impact_sec`, `cliquetis_metal`, `pluie_orage`, `parchemin`, `verre_tinte`, `feu_cheminee`).
2. Règle stricte du silence par défaut : tout cue poétique, abstrait ou hors liste blanche
   (ex. `"frisson_du_destin"`, `"tension_sourde"`) renvoie `None` et est journalisé dans `suppressed_log`
   (`sfx_suppressed`) pour audit sans jamais faire de mapping approximatif.
3. Séparation Déclenchement / Nuance : `distance` et `intensity` modulent uniquement `gain` et
   `lowpass_hz` côté lecteur, couplés à un cooldown par tag et global anti-mitraillage.
4. Vérification explicite d'existence des fichiers audio de la liste blanche (`verify_assets`).
"""

from __future__ import annotations

import json
import re
import time
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_DEFAULT_MANIFEST_PATH = Path(__file__).with_name("sfx_manifest.json")


def _norm_tag(raw: str) -> str:
    decomposed = unicodedata.normalize("NFKD", (raw or "").strip().lower())
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9_]+", "_", ascii_only).strip("_")


@dataclass(frozen=True)
class SfxWhitelistEntry:
    tag: str
    label: str
    category: str
    filename: str
    procedural_preset: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class SfxDispatchEvent:
    tag: str
    label: str
    filename: str
    procedural_preset: str
    gain: float
    lowpass_hz: int
    distance: float
    intensity: float


@dataclass(frozen=True)
class SfxSuppressedRecord:
    raw_cue: str
    normalized_cue: str
    reason: str
    timestamp: float


class StrictSfxDispatcher:
    """Dispatcher SFX strict à liste blanche fermée, silence par défaut et anti-mitraillage."""

    def __init__(
        self,
        manifest_path: Path | str | None = None,
        *,
        assets_dir: Path | str | None = None,
        require_verified_files: bool = False,
        tag_cooldown_s: float | None = None,
        global_cooldown_s: float | None = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.manifest_path = Path(manifest_path) if manifest_path else _DEFAULT_MANIFEST_PATH
        self.assets_dir = Path(assets_dir) if assets_dir else None
        self.require_verified_files = require_verified_files
        self._clock = clock

        raw = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        self.tag_cooldown_s = float(
            raw.get("default_tag_cooldown_s", 4.0) if tag_cooldown_s is None else tag_cooldown_s
        )
        self.global_cooldown_s = float(
            raw.get("default_global_cooldown_s", 1.2) if global_cooldown_s is None else global_cooldown_s
        )

        self._entries_by_tag: dict[str, SfxWhitelistEntry] = {}
        self._lookup: dict[str, SfxWhitelistEntry] = {}
        for item in raw.get("entries", []):
            entry = SfxWhitelistEntry(
                tag=_norm_tag(str(item["tag"])),
                label=str(item["label"]),
                category=str(item.get("category", "")),
                filename=str(item["filename"]),
                procedural_preset=str(item.get("procedural_preset") or item["tag"]),
                aliases=tuple(_norm_tag(str(a)) for a in item.get("aliases", []) if str(a).strip()),
            )
            self._entries_by_tag[entry.tag] = entry
            self._lookup[entry.tag] = entry
            for alias in entry.aliases:
                self._lookup.setdefault(alias, entry)

        self._last_tag_ts: dict[str, float] = {}
        self._last_global_ts: float | None = None
        self.suppressed_log: list[SfxSuppressedRecord] = []

    @property
    def whitelist_tags(self) -> list[str]:
        return sorted(self._entries_by_tag.keys())

    def verify_assets(self, assets_dir: Path | str | None = None) -> dict[str, bool]:
        """Vérifie au démarrage que chaque tag de la liste blanche pointe vers un fichier existant."""
        base = Path(assets_dir) if assets_dir is not None else self.assets_dir
        if base is None:
            return {tag: False for tag in self.whitelist_tags}
        return {tag: (base / entry.filename).is_file() for tag, entry in sorted(self._entries_by_tag.items())}

    def missing_assets(self, assets_dir: Path | str | None = None) -> list[str]:
        return [tag for tag, ok in self.verify_assets(assets_dir).items() if not ok]

    def dispatch(
        self,
        raw_cue: str,
        *,
        distance: float = 0.2,
        intensity: float = 0.7,
    ) -> SfxDispatchEvent | None:
        """Résout un tag physique exact ou renvoie `None` (silence par défaut + journal `sfx_suppressed`)."""
        now = float(self._clock())
        norm = _norm_tag(raw_cue)
        entry = self._lookup.get(norm)
        if entry is None:
            self.suppressed_log.append(
                SfxSuppressedRecord(
                    raw_cue=raw_cue,
                    normalized_cue=norm,
                    reason="not_in_physical_whitelist",
                    timestamp=now,
                )
            )
            return None

        if self.require_verified_files:
            if self.assets_dir is None or not (self.assets_dir / entry.filename).is_file():
                self.suppressed_log.append(
                    SfxSuppressedRecord(
                        raw_cue=raw_cue,
                        normalized_cue=norm,
                        reason="missing_verified_audio_file",
                        timestamp=now,
                    )
                )
                return None

        # Cooldown par tag
        prev_tag = self._last_tag_ts.get(entry.tag)
        if prev_tag is not None and (now - prev_tag) < self.tag_cooldown_s:
            self.suppressed_log.append(
                SfxSuppressedRecord(
                    raw_cue=raw_cue,
                    normalized_cue=entry.tag,
                    reason="tag_cooldown_active",
                    timestamp=now,
                )
            )
            return None

        # Cooldown global anti-mitraillage
        if self._last_global_ts is not None and (now - self._last_global_ts) < self.global_cooldown_s:
            self.suppressed_log.append(
                SfxSuppressedRecord(
                    raw_cue=raw_cue,
                    normalized_cue=entry.tag,
                    reason="global_cooldown_active",
                    timestamp=now,
                )
            )
            return None

        dist = max(0.0, min(1.0, float(distance)))
        inten = max(0.05, min(1.0, float(intensity)))
        # Nuance séparée : distance atténue gain et abaisse la fréquence de coupure passe-bas
        gain = round(max(0.05, min(1.0, inten * (1.0 - 0.65 * dist))), 4)
        lowpass_hz = int(round(16000 - 13500 * dist))

        self._last_tag_ts[entry.tag] = now
        self._last_global_ts = now
        return SfxDispatchEvent(
            tag=entry.tag,
            label=entry.label,
            filename=entry.filename,
            procedural_preset=entry.procedural_preset,
            gain=gain,
            lowpass_hz=lowpass_hz,
            distance=round(dist, 3),
            intensity=round(inten, 3),
        )

    def audit_summary(self) -> dict[str, Any]:
        return {
            "whitelist_count": len(self._entries_by_tag),
            "sfx_suppressed_count": len(self.suppressed_log),
            "suppressed_reasons": {
                r: sum(1 for x in self.suppressed_log if x.reason == r)
                for r in sorted({x.reason for x in self.suppressed_log})
            },
        }
