"""Moteur BGM adaptatif (BGM-01, spec § 5.5) — résolution sémantique 100 % CPU de la musique d'ambiance.

Deux bibliothèques fusionnées, la session étant prioritaire à score égal :
- **globale** : `{ASSETS_DIR}/bgm/global/index.json`, fichiers servis par `GET /assets/bgm/{file}` ;
- **de session** : `{ASSETS_DIR}/{session_id}/bgm/index.json`, alimentée par la forge musicale et servie par
  `GET /assets/files/{session_id}/bgm/{file}`.

Score : `0,75 × cos(requête, piste) + 0,25 × alignement(tension, tension_range)`. Requête :
`"{scene.cue} — ambiance {calm|tense|climax}"`. Les embeddings bge-m3 (instance ONNX CPU partagée avec le RAG,
0 Mo de VRAM) sont mis en cache par piste et invalidés quand un manifeste change. Sous `BGM_MIN_SIMILARITY` : aucune
piste (silence) — étalonnage bge-m3 : correspondances pertinentes 0,58–0,75, textes sans rapport 0,45–0,58, le
seuil écarte les bibliothèques hors sujet, le classement fait le reste. Sans scène : silence. Hystérésis : la piste courante est gardée tant que la scène et le palier de tension n'ont pas changé
et qu'elle reste à moins de `BGM_HYSTERESIS` de la meilleure candidate.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

logger = logging.getLogger("orchestrator.bgm")

AUDIO_SUFFIXES = {".ogg", ".wav", ".mp3", ".flac"}
GLOBAL_DIR = Path("bgm") / "global"
SESSION_SUBDIR = "bgm"
MANIFEST = "index.json"
SIMILARITY_WEIGHT = 0.75
TENSION_WEIGHT = 0.25
TIERS = (("calm", 0.35), ("tense", 0.70), ("climax", 1.01))
FILE_PATTERN = re.compile(r"^[\w.\- ]{1,120}$")


def tension_tier(score: float) -> str:
    for name, upper in TIERS:
        if score < upper:
            return name
    return "climax"


def tension_alignment(score: float, tension_range: tuple[float, float]) -> float:
    """1 dans la plage de tension de la piste, décroissance linéaire jusqu'à 0 à 0,5 de distance."""
    low, high = tension_range
    distance = 0.0 if low <= score <= high else min(abs(score - low), abs(score - high))
    return max(0.0, 1.0 - distance / 0.5)


class BgmTrackMetadata(BaseModel):
    """Entrée d'un manifeste `index.json` (bibliothèque globale ou de session)."""

    model_config = ConfigDict(extra="ignore")

    track_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_\-]{0,79}$")
    title: str = Field(min_length=1, max_length=120)
    file: str
    tags: str = Field(default="", max_length=600)
    tension_range: tuple[float, float] = (0.0, 1.0)
    duration_s: float | None = Field(default=None, ge=0)
    loopable: bool = True
    source: str = "library"
    seed: int | None = None
    job_id: str | None = None

    @field_validator("file")
    @classmethod
    def _plain_file(cls, value: str) -> str:
        if not FILE_PATTERN.match(value) or Path(value).suffix.lower() not in AUDIO_SUFFIXES or ".." in value:
            raise ValueError(f"invalid audio file name {value!r}")
        return value

    @field_validator("tension_range")
    @classmethod
    def _ordered(cls, value: tuple[float, float]) -> tuple[float, float]:
        low, high = value
        if not (0.0 <= low <= high <= 1.0):
            raise ValueError("tension_range must satisfy 0 <= low <= high <= 1")
        return value


@dataclass(frozen=True)
class Track:
    meta: BgmTrackMetadata
    scope: str  # "session" | "global"
    path: Path
    url: str

    @property
    def text(self) -> str:
        return f"{self.meta.title}. {self.meta.tags}"

    def public(self) -> dict[str, Any]:
        return {**self.meta.model_dump(mode="json"), "scope": self.scope, "url": self.url}


class BgmEngine:
    def __init__(self, assets_dir: Path | Callable[[], Path], embedder: Any | None,
                 settings: Callable[[], Any] | None = None):
        self._assets_dir = assets_dir
        self.embedder = embedder
        self._settings = settings
        self._manifests: dict[Path, tuple[int, list[Track]]] = {}
        self._vectors: dict[str, np.ndarray] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ catalogue
    @property
    def assets_dir(self) -> Path:
        return self._assets_dir() if callable(self._assets_dir) else self._assets_dir

    @property
    def global_dir(self) -> Path:
        return self.assets_dir / GLOBAL_DIR

    def session_dir(self, session_id: str) -> Path:
        return self.assets_dir / session_id / SESSION_SUBDIR

    def _setting(self, name: str, default: float) -> float:
        settings = self._settings() if self._settings else None
        return float(getattr(settings, name, default)) if settings is not None else default

    def _load(self, directory: Path, scope: str, session_id: str | None) -> list[Track]:
        manifest = directory / MANIFEST
        try:
            mtime = manifest.stat().st_mtime_ns
        except OSError:
            return []
        cached = self._manifests.get(manifest)
        if cached and cached[0] == mtime:
            return cached[1]
        tracks: list[Track] = []
        try:
            raw = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            logger.warning("bgm manifest %s ignored: %s", manifest, exc)
            raw = {}
        entries = raw.get("tracks", []) if isinstance(raw, dict) else raw if isinstance(raw, list) else []
        seen: set[str] = set()
        for entry in entries:
            try:
                meta = BgmTrackMetadata.model_validate(entry)
            except ValidationError as exc:
                logger.warning("bgm track ignored in %s: %s", manifest, exc.errors()[0]["msg"])
                continue
            path = directory / meta.file
            if meta.track_id in seen or not path.is_file():
                logger.warning("bgm track %s ignored in %s: duplicate id or missing file", meta.track_id, manifest)
                continue
            seen.add(meta.track_id)
            version = int(path.stat().st_mtime)
            url = (f"/assets/bgm/{meta.file}?v={version}" if scope == "global"
                   else f"/assets/files/{session_id}/{SESSION_SUBDIR}/{meta.file}?v={version}")
            tracks.append(Track(meta, scope, path, url))
        self._manifests[manifest] = (mtime, tracks)
        return tracks

    def catalog(self, session_id: str | None) -> list[Track]:
        """Pistes de session puis pistes globales (identifiant de session prioritaire en cas de doublon)."""
        with self._lock:
            session = self._load(self.session_dir(session_id), "session", session_id) if session_id else []
            ids = {t.meta.track_id for t in session}
            return session + [t for t in self._load(self.global_dir, "global", None) if t.meta.track_id not in ids]

    # --------------------------------------------------------------- embeddings
    def _embed(self, texts: list[str]) -> np.ndarray:
        vectors = np.asarray(self.embedder.embed(texts), dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.where(norms == 0, 1.0, norms)

    def _track_vectors(self, tracks: list[Track]) -> np.ndarray:
        keys = [f"{t.scope}:{t.path}:{hashlib.sha1(t.text.encode()).hexdigest()}" for t in tracks]
        missing = [(k, t.text) for k, t in zip(keys, tracks) if k not in self._vectors]
        if missing:
            for (key, _), vector in zip(missing, self._embed([text for _, text in missing])):
                self._vectors[key] = vector
        return np.stack([self._vectors[k] for k in keys])

    # ----------------------------------------------------------------- résolution
    def resolve_bgm(self, session_id: str | None, scene_cue: str | None, tension_score: float,
                    previous: dict[str, Any] | None = None, scene_changed: bool = False) -> dict[str, Any] | None:
        """Piste recommandée, ou None (bge-m3 indisponible, bibliothèque vide, aucune piste au-dessus du seuil)."""
        if self.embedder is None or not (scene_cue or "").strip():
            return None  # pas de bge-m3, ou pas encore de scène : silence
        tracks = self.catalog(session_id)
        if not tracks:
            return None
        tension = float(min(max(tension_score, 0.0), 1.0))
        tier = tension_tier(tension)
        query = f"{(scene_cue or '').strip()} — ambiance {tier}".strip(" —")
        similarity = self._track_vectors(tracks) @ self._embed([query])[0]
        minimum = self._setting("bgm_min_similarity", 0.50)
        scored = [(SIMILARITY_WEIGHT * float(sim) + TENSION_WEIGHT * tension_alignment(tension, t.meta.tension_range),
                   float(sim), t) for sim, t in zip(similarity, tracks) if sim >= minimum]
        if not scored:
            return None
        # Meilleur score ; à score égal, la piste de session l'emporte (ordre du catalogue).
        best = max(scored, key=lambda item: (round(item[0], 6), item[2].scope == "session"))
        reason = "initial" if not previous else "scene_change" if scene_changed else (
            "tension_tier" if previous.get("tier") != tier else "best_match")
        if previous and not scene_changed and previous.get("tier") == tier:
            current = next((item for item in scored if item[2].meta.track_id == previous.get("track_id")), None)
            if current and best[0] - current[0] < self._setting("bgm_hysteresis", 0.08):
                best, reason = current, "hysteresis"
        score, sim, track = best
        return {"track_id": track.meta.track_id, "title": track.meta.title, "url": track.url, "scope": track.scope,
                "match_score": round(score, 4), "similarity": round(sim, 4), "tension_score": round(tension, 3),
                "tier": tier, "scene_cue": scene_cue, "reason": reason, "loop": True}

    def resolve_for_state(self, session_id: str, metadata: dict[str, Any],
                          previous: dict[str, Any] | None = None, scene_changed: bool = False) -> dict[str, Any] | None:
        """Résolution à partir des métadonnées d'un état (scène + métriques du Directeur de Tension)."""
        scene = (metadata.get("scene") or {}).get("cue")
        tension = ((metadata.get("pacing") or {}).get("metrics") or {}).get("tension_score", 0.0)
        return self.resolve_bgm(session_id, scene, tension, previous, scene_changed)

    def register_session_track(self, session_id: str, entry: dict[str, Any]) -> BgmTrackMetadata:
        """Ajoute (ou remplace) une piste dans l'index de session — écriture atomique, réindexation immédiate."""
        meta = BgmTrackMetadata.model_validate(entry)
        directory = self.session_dir(session_id)
        directory.mkdir(parents=True, exist_ok=True)
        manifest = directory / MANIFEST
        with self._lock:
            try:
                current = json.loads(manifest.read_text(encoding="utf-8")).get("tracks", [])
            except (OSError, ValueError, AttributeError):
                current = []
            tracks = [t for t in current if isinstance(t, dict) and t.get("track_id") != meta.track_id]
            tracks.append(meta.model_dump(mode="json", exclude_none=True))
            tmp = manifest.with_suffix(".json.tmp")
            tmp.write_text(json.dumps({"tracks": tracks}, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(manifest)
            self._manifests.pop(manifest, None)
        return meta
