"""Audio TTS (MM-02) — synthèse par nœud, contrôlée côté serveur par le verdict du Critic.

- `POST /audio/nodes/{id}/synthesize` renvoie le plan (voix, textes, URLs) et ne synthétise que le premier
  segment : la lecture démarre sans attendre la synthèse de toute la narration.
- `GET /audio/nodes/{id}/segments/{i}.wav` synthétise à la demande (cache WAV) ; le lecteur précharge le suivant.
Un nœud dont le TTS a été retenu (`tts_withheld`, rejet du Critic) est refusé en 409 sur les deux routes.
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from backend.config import ConfigManager
from backend.database import Database
from backend.models.dag import Node
from backend.multimodal.tts_engine import TtsEngine, VoiceMapper

router = APIRouter(tags=["audio"])

_KEY = re.compile(r"^[0-9a-f]{32}$")
_DIALOGUE_LINE = re.compile(r"^(?P<char>[^:«»\n]{1,48}) : « (?P<text>.+) »$")
_render_locks: dict[str, asyncio.Lock] = {}  # un même segment n'est jamais rendu deux fois en parallèle


TTS_MODULE = "module_f_tts"


def tts_policy(node: Node) -> str:
    """`released` | `withheld` — miroir serveur du signal émis pendant le tour (MOD-D1)."""
    critic = node.xray_metadata.get("critic") or {}
    if critic.get("tts") == "withheld":
        return "withheld"
    audits = critic.get("audits") or []
    if "multi_roll" in node.xray_metadata and audits and audits[-1].get("status") == "fail":
        return "withheld"  # variante de Multi-Roll rejetée par son audit unique
    return "released"


def narration_segments(node: Node) -> list[dict[str, Any]]:
    """Segments de la version validée (événements du tour), sinon reconstitués depuis `assistant_output`."""
    events = node.xray_metadata.get("events") or []
    segments = [dict(e["data"]) for e in events if e.get("event") == "text_chunk"]
    if segments:
        return segments
    for line in filter(None, (l.strip() for l in node.assistant_output.split("\n"))):
        match = _DIALOGUE_LINE.match(line)
        segments.append({"kind": "dialogue", "char": match["char"], "text": match["text"]} if match
                        else {"kind": "narration", "text": line})
    return segments


@dataclass(frozen=True)
class PlannedSegment:
    index: int
    segment: dict[str, Any]
    key: str
    text: str
    voice: str
    speed: float
    voice_source: str


def _engine(request: Request) -> TtsEngine:
    engine: TtsEngine | None = request.app.state.tts
    if not request.app.state.config.routing_matrix.is_enabled(TTS_MODULE):
        raise HTTPException(503, detail={"code": "TTS_DISABLED", "message": "module_f_tts is switched off"})
    if engine is None:
        raise HTTPException(503, detail={"code": "TTS_UNAVAILABLE", "message": "TTS engine not loaded (Kokoro model)"})
    return engine


def _plan(request: Request, node_id: str) -> tuple[TtsEngine, Node, list[PlannedSegment], VoiceMapper]:
    engine = _engine(request)
    db: Database = request.app.state.db
    config: ConfigManager = request.app.state.config
    node = db.get_node(node_id)
    if tts_policy(node) == "withheld":
        raise HTTPException(409, detail={"code": "TTS_WITHHELD",
                                         "message": "speech synthesis was withheld by the Critic for this node"})
    mapper = VoiceMapper(db.list_entities(node.session_id, include_deleted=True), config.settings.tts_narrator_voice,
                         set(engine.synthesizer.voices()))
    planned = []
    for index, segment in enumerate(narration_segments(node)):
        assignment = mapper.for_segment(segment)
        plan = engine.plan(str(segment.get("text", "")), assignment.voice, assignment.speed)
        if plan:
            planned.append(PlannedSegment(index, segment, plan[0], plan[1], assignment.voice, assignment.speed,
                                          assignment.source))
    return engine, node, planned, mapper


async def _render(engine: TtsEngine, item: PlannedSegment):
    lock = _render_locks.setdefault(item.key, asyncio.Lock())
    async with lock:  # inférence CPU hors de la boucle d'événements
        return await asyncio.to_thread(engine.render, item.key, item.text, item.voice, item.speed)


@router.get("/audio/voices")
def list_voices(request: Request) -> dict[str, Any]:
    engine = _engine(request)
    settings = request.app.state.config.settings
    return {"voices": engine.synthesizer.voices(), "narrator_voice": settings.tts_narrator_voice,
            "lang": engine.lang, "providers": engine.synthesizer.providers}


@router.post("/audio/nodes/{node_id}/synthesize")
async def synthesize_node(node_id: str, request: Request) -> dict[str, Any]:
    engine, node, planned, mapper = _plan(request, node_id)
    first = await _render(engine, planned[0]) if planned else None
    segments = []
    for position, item in enumerate(planned):
        rendered = first if position == 0 else None
        segments.append({
            "index": item.index, "kind": item.segment.get("kind", "narration"), "char": item.segment.get("char"),
            "emotion": item.segment.get("emotion"), "voice": item.voice, "voice_source": item.voice_source,
            "text": item.text, "url": f"/audio/nodes/{node.node_id}/segments/{item.index}.wav",
            "duration_s": round(rendered.duration_s, 3) if rendered else None,
            "cached": rendered.cached if rendered else engine.is_cached(item.key),
        })
    return {"node_id": node_id, "voices": mapper.table(), "segments": segments}


@router.get("/audio/nodes/{node_id}/segments/{index}.wav")
async def segment_audio(node_id: str, index: int, request: Request) -> FileResponse:
    engine, _, planned, _ = _plan(request, node_id)
    item = next((p for p in planned if p.index == index), None)
    if item is None:
        raise HTTPException(404, detail={"code": "SEGMENT_NOT_FOUND", "message": f"no spoken segment {index}"})
    rendered = await _render(engine, item)
    return FileResponse(engine.cache_path(rendered.key), media_type="audio/wav")


@router.get("/audio/cache/{key}.wav")
def cached_audio(key: str, request: Request) -> FileResponse:
    if not _KEY.match(key):
        raise HTTPException(400, detail={"code": "BAD_KEY", "message": "invalid audio key"})
    path = _engine(request).cache_path(key)
    if not path.is_file():
        raise HTTPException(404, detail={"code": "AUDIO_NOT_FOUND", "message": "audio segment not in cache"})
    return FileResponse(path, media_type="audio/wav")
