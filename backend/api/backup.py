"""Gestionnaire de sauvegardes & export de campagne (MVP-02).

- `GET /sessions/{id}/export` : archive `.zip` portable (manifeste versionné + SQLite isolé + souvenirs LanceDB +
  assets) ; 409 tant qu'un Sidecar écrit un état de la session.
- `POST /sessions/import` (corps `application/zip`) : validation complète avant extraction (400 archive corrompue
  ou altérée, 422 schéma / format incompatible), réallocation de tous les UUID, titre suffixé si homonyme.
"""

from __future__ import annotations

import asyncio
import re
import unicodedata
from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response

from backend.database import Database
from backend.memory import memory_store
from backend.orchestrator.campaign import CampaignError, build_archive, import_archive, read_archive

router = APIRouter(tags=["backup"])

MAX_IMPORT_BYTES = 2 * 1024**3


def _memory_table(request: Request) -> Any | None:
    """Table LanceDB partagée avec le RAG si chargé (même vue), sinon ouverte sans embedder."""
    memory = request.app.state.memory
    if memory is not None:
        return memory.table
    try:
        return memory_store.open_table(request.app.state.config.settings.lancedb_path)
    except Exception:  # noqa: BLE001 — LanceDB indisponible : export sans souvenirs, import refusé s'il en contient
        return None


def _error(exc: CampaignError) -> HTTPException:
    return HTTPException(exc.status_code, detail={"code": exc.code, "message": exc.message})


def _filename(title: str) -> str:
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^A-Za-z0-9]+", "_", ascii_title).strip("_")[:60] or "campagne"
    return f"{slug}_{date.today().isoformat()}.zip"


@router.get("/sessions/{session_id}/export")
async def export_session(session_id: str, request: Request) -> Response:
    db: Database = request.app.state.db
    session = db.get_session(session_id)  # 404 si inconnue
    settings = request.app.state.config.settings
    try:
        data = await asyncio.to_thread(build_archive, db, _memory_table(request), settings.assets_dir, session_id)
    except CampaignError as exc:
        raise _error(exc) from exc
    return Response(data, media_type="application/zip", headers={
        "Content-Disposition": f'attachment; filename="{_filename(session.title)}"',
    })


@router.post("/sessions/import", status_code=201)
async def import_session(request: Request) -> dict[str, Any]:
    length = request.headers.get("content-length")
    if length is not None and length.isdigit() and int(length) > MAX_IMPORT_BYTES:
        raise HTTPException(413, detail={"code": "ARCHIVE_TOO_LARGE", "message": "archive exceeds the import limit"})
    data = await request.body()
    if not data:
        raise HTTPException(400, detail={"code": "EMPTY_ARCHIVE", "message": "send the .zip archive as request body"})
    db: Database = request.app.state.db
    settings = request.app.state.config.settings
    try:
        archive = await asyncio.to_thread(read_archive, data)
        result = await asyncio.to_thread(import_archive, db, _memory_table(request), settings.assets_dir, archive)
    except CampaignError as exc:
        raise _error(exc) from exc
    session = db.get_session(result.session_id)
    return {
        "session": session.model_dump(mode="json"),
        "renamed_from": result.renamed_from,
        "source_session_id": archive.manifest.session.id,
        "source_app_version": archive.manifest.app_version,
        "counts": result.counts,
        "id_map": result.mapping,  # ancien UUID -> nouveau (session, nœuds, entités, méta-pins)
    }
