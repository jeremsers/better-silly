"""Moteur TTS local CPU (MM-02) — Kokoro-82M ONNX, `CPUExecutionProvider` exclusivement (0 Mo VRAM).

- Une voix par entité : `invariants.voice` si défini, sinon attribution déterministe et unique dans la session ;
  la narration a sa propre voix.
- Texte nettoyé avant synthèse (balises, Markdown, JSON résiduel, guillemets typographiques).
- Cache WAV par segment, adressé par l'empreinte (texte nettoyé, voix, vitesse, langue).
"""

from __future__ import annotations

import hashlib
import io
import re
import threading
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from backend.models.dag import Entity
from backend.memory.witnesses import resolve_speaker_name

CPU_ONLY_PROVIDERS = ["CPUExecutionProvider"]

# Voix attribuées automatiquement aux PNJ (distinctes de la voix du narrateur), dans cet ordre.
CHARACTER_VOICE_POOL = (
    "am_michael", "af_bella", "bm_george", "bf_emma", "am_adam", "af_nicole", "bm_lewis", "af_sarah",
    "am_eric", "bf_isabella", "am_liam", "af_sky",
)

_TAGS = re.compile(r"<[^>]{1,40}>|\[ROLE:[^\]]*\]|\[[A-Z_]{3,}\]")
_JSON_RESIDUE = re.compile(r'\{[^{}]*"(?:type|text|char)"[^{}]*\}?')
_MARKDOWN = re.compile(r"[*_#`~|]+")
_SPACES = re.compile(r"\s+")
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([.,;:!?)])")
_QUOTES = re.compile(r"[\"«»“”„]")


def clean_for_tts(text: str) -> str:
    """Nettoyage préventif : balises scéniques, rôles, JSON résiduel, Markdown, ponctuation typographique."""
    text = _JSON_RESIDUE.sub(" ", text)
    text = _TAGS.sub(" ", text)
    text = _MARKDOWN.sub(" ", text)
    text = _QUOTES.sub(" ", text)  # les guillemets ne se prononcent pas ; évite les guillemets orphelins
    for typographic, plain in (("’", "'"), ("…", "..."), ("—", ", "), ("–", ", "), (" ", " "), (" ", " ")):
        text = text.replace(typographic, plain)
    text = "".join(ch for ch in text if ch.isprintable())
    text = _SPACE_BEFORE_PUNCT.sub(lambda m: m.group(1), _SPACES.sub(" ", text))
    return text.strip(" ,'")


class SpeechSynthesizer(Protocol):
    providers: list[str]
    sample_rate: int

    def voices(self) -> list[str]: ...

    def render(self, text: str, voice: str, speed: float, lang: str) -> np.ndarray: ...


class KokoroSynthesizer:
    """Kokoro-82M via ONNX Runtime ; la session est créée ici pour imposer le CPU."""

    sample_rate = 24_000

    def __init__(self, model_path: Path | str, voices_path: Path | str, threads: int = 0):
        import onnxruntime as ort
        from kokoro_onnx import Kokoro

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        session = ort.InferenceSession(str(model_path), sess_options=options, providers=CPU_ONLY_PROVIDERS)
        if session.get_providers() != CPU_ONLY_PROVIDERS:
            raise RuntimeError(f"TTS must run CPU-only, got providers {session.get_providers()}")
        self._kokoro = Kokoro.from_session(session, str(voices_path))
        self.providers = session.get_providers()
        self._lock = threading.Lock()  # une inférence à la fois sur la session partagée

    def voices(self) -> list[str]:
        return list(self._kokoro.get_voices())

    def render(self, text: str, voice: str, speed: float, lang: str) -> np.ndarray:
        with self._lock:
            samples, rate = self._kokoro.create(text, voice=voice, speed=speed, lang=lang)
        if rate != self.sample_rate:
            raise RuntimeError(f"unexpected sample rate {rate}")
        return samples


@dataclass(frozen=True)
class VoiceAssignment:
    voice: str
    speed: float = 1.0
    source: str = "auto"  # explicit | auto | narrator


class VoiceMapper:
    """Voix par personnage : explicite (`invariants.voice`) ou attribution unique et stable dans la session."""

    def __init__(self, entities: list[Entity], narrator_voice: str, available: set[str] | None = None):
        self._narrator = narrator_voice
        self._ids = {entity.id: entity.name for entity in entities}  # CLN-01 : locuteur désigné par identifiant
        self._by_name: dict[str, VoiceAssignment] = {}
        taken = {narrator_voice}
        explicit: list[tuple[Entity, VoiceAssignment]] = []
        automatic: list[Entity] = []
        for entity in entities:  # ordre de création : attribution stable d'un appel à l'autre
            spec = entity.invariants.get("voice")
            voice = spec.get("id") if isinstance(spec, dict) else spec
            if isinstance(voice, str) and (available is None or voice in available):
                speed = float(spec.get("speed", 1.0)) if isinstance(spec, dict) else 1.0
                explicit.append((entity, VoiceAssignment(voice, speed, "explicit")))
                taken.add(voice)
            else:
                automatic.append(entity)
        pool = [v for v in CHARACTER_VOICE_POOL if v not in taken and (available is None or v in available)]
        for index, entity in enumerate(automatic):
            explicit.append((entity, VoiceAssignment(pool[index % len(pool)] if pool else narrator_voice)))
        for entity, assignment in explicit:
            for key in (entity.name, entity.id):
                self._by_name[key.casefold()] = assignment

    def for_segment(self, segment: dict[str, Any]) -> VoiceAssignment:
        char = segment.get("char")
        if segment.get("kind") == "dialogue" and isinstance(char, str):
            assignment = self._by_name.get(resolve_speaker_name(char, self._ids).casefold())
            if assignment:
                return assignment
        return VoiceAssignment(self._narrator, 1.0, "narrator")

    def table(self) -> dict[str, str]:
        return {name: a.voice for name, a in self._by_name.items()}


@dataclass(frozen=True)
class SynthesizedSegment:
    key: str
    voice: str
    text: str
    duration_s: float
    cached: bool


class TtsEngine:
    def __init__(self, synthesizer: SpeechSynthesizer, cache_dir: Path | str, lang: str = "fr-fr"):
        self.synthesizer = synthesizer
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lang = lang

    def cache_path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.wav"

    def plan(self, text: str, voice: str, speed: float = 1.0) -> tuple[str, str] | None:
        """(clé de cache, texte nettoyé) sans synthèse ; None si le texte nettoyé est vide (rien à dire)."""
        cleaned = clean_for_tts(text)
        if not cleaned:
            return None
        return hashlib.sha256(f"{voice}|{speed:.2f}|{self.lang}|{cleaned}".encode("utf-8")).hexdigest()[:32], cleaned

    def is_cached(self, key: str) -> bool:
        return self.cache_path(key).is_file()

    def render(self, key: str, cleaned: str, voice: str, speed: float = 1.0) -> SynthesizedSegment:
        path = self.cache_path(key)
        if path.is_file():
            return SynthesizedSegment(key, voice, cleaned, _wav_duration(path), cached=True)
        samples = self.synthesizer.render(cleaned, voice, speed, self.lang)
        tmp = path.with_suffix(f".{threading.get_ident()}.tmp")
        tmp.write_bytes(to_wav(samples, self.synthesizer.sample_rate))
        tmp.replace(path)  # écriture atomique : jamais de WAV partiel servi
        return SynthesizedSegment(key, voice, cleaned, len(samples) / self.synthesizer.sample_rate, cached=False)

    def synthesize(self, text: str, voice: str, speed: float = 1.0) -> SynthesizedSegment | None:
        """Plan + rendu (WAV mis en cache) ; None si le texte nettoyé est vide."""
        planned = self.plan(text, voice, speed)
        return self.render(planned[0], planned[1], voice, speed) if planned else None


def to_wav(samples: np.ndarray, sample_rate: int) -> bytes:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())
    return buffer.getvalue()


def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / wav.getframerate()
