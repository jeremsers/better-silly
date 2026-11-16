"""Export / import de campagne (MVP-02) — archive `.zip` portable et auto-vérifiée.

Contenu de l'archive :
- `manifest.json` : format versionné, version du schéma SQLite (`PRAGMA user_version`), métadonnées de session,
  décomptes et empreintes SHA-256 de chaque fichier ;
- `session.sqlite` : base isolée (même DDL, triggers et user_version) ne contenant que la session ;
- `memories.arrow` : souvenirs LanceDB `episodic_memories` de la session (vecteurs bge-m3 compris, Arrow IPC) ;
- `assets/...` : répertoire d'assets multimédias de la session (`{ASSETS_DIR}/{session_id}/`).

L'import valide intégralement l'archive (structure, chemins, empreintes, schéma, invariants du DAG) avant toute
écriture, puis réalloue tous les UUID de la session (session, nœuds, entités, méta-pins, souvenirs) par substitution
exacte — y compris dans les JSON (états, X-Ray, manifestes de sprites) et les chemins d'assets. L'archive est donc
réimportable à volonté sans conflit ; une session homonyme existante entraîne un titre suffixé.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import tempfile
import uuid
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Literal

import pyarrow as pa
import pyarrow.feather as feather
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend import __version__
from backend.database import (
    SCHEMA_VERSION,
    Database,
    SnapshotError,
    read_snapshot_db,
    validate_snapshot,
    write_snapshot_db,
)
from backend.memory import memory_store
from backend.memory.memory_store import EMBEDDING_DIM, SCHEMA as MEMORY_SCHEMA

FORMAT = "better-silly-campaign"
FORMAT_VERSION = 1
MANIFEST = "manifest.json"
SQLITE_FILE = "session.sqlite"
MEMORIES_FILE = "memories.arrow"
ASSETS_PREFIX = "assets/"
MAX_FILES = 10_000
MAX_UNCOMPRESSED_BYTES = 4 * 1024**3
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


class CampaignError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 422):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class FileEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(ge=0)


class ManifestSession(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    root_node_id: str
    created_at: str | None = None


class ManifestCounts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entities: int = Field(ge=0)
    nodes: int = Field(ge=1)
    node_states: int = Field(ge=0)
    meta_pins: int = Field(ge=0)
    memories: int = Field(ge=0)
    assets: int = Field(ge=0)


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["better-silly-campaign"]
    format_version: int = Field(ge=1)
    app_version: str
    schema_version: int = Field(ge=1)
    exported_at: str
    session: ManifestSession
    counts: ManifestCounts
    embedding: dict[str, Any]
    files: dict[str, FileEntry]


@dataclass
class CampaignArchive:
    manifest: Manifest
    snapshot: dict[str, list[dict[str, Any]]]
    memories: pa.Table
    assets: dict[str, bytes] = field(default_factory=dict)  # chemin relatif au dossier de session -> octets


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
def session_assets(assets_dir: Path, session_id: str) -> dict[str, Path]:
    root = assets_dir / session_id
    if not root.is_dir():
        return {}
    return {path.relative_to(root).as_posix(): path for path in sorted(root.rglob("*"))
            if path.is_file() and not path.name.endswith(".tmp")}


def build_archive(db: Database, memory_table: Any | None, assets_dir: Path, session_id: str) -> bytes:
    snapshot = db.export_session_rows(session_id)
    pending = [n["node_id"] for n in snapshot["nodes"] if n["sidecar_status"] == "pending"]
    if pending:
        raise CampaignError("SIDECAR_PENDING", "a sidecar is still writing node state: export once it has committed",
                            409)
    validate_snapshot(snapshot)
    memories = (memory_store.export_session_rows(memory_table, session_id) if memory_table is not None
                else MEMORY_SCHEMA.empty_table())
    files: dict[str, bytes] = {}
    with tempfile.TemporaryDirectory(prefix="campaign_export_") as tmp:
        sqlite_path = Path(tmp) / SQLITE_FILE
        write_snapshot_db(sqlite_path, snapshot)
        files[SQLITE_FILE] = sqlite_path.read_bytes()
    sink = io.BytesIO()
    feather.write_feather(memories, sink, compression="uncompressed")
    files[MEMORIES_FILE] = sink.getvalue()
    assets = session_assets(assets_dir, session_id)
    for relative, path in assets.items():
        files[ASSETS_PREFIX + relative] = path.read_bytes()

    session = snapshot["sessions"][0]
    manifest = Manifest(
        format=FORMAT, format_version=FORMAT_VERSION, app_version=__version__, schema_version=SCHEMA_VERSION,
        exported_at=_now(),
        session=ManifestSession(id=session["id"], title=session["title"], root_node_id=session["root_node_id"],
                                created_at=session["created_at"]),
        counts=ManifestCounts(entities=len(snapshot["entities"]), nodes=len(snapshot["nodes"]),
                              node_states=len(snapshot["node_states"]), meta_pins=len(snapshot["meta_pins"]),
                              memories=memories.num_rows, assets=len(assets)),
        embedding={"model": "bge-m3", "dim": EMBEDDING_DIM},
        files={name: FileEntry(sha256=_sha256(data), bytes=len(data)) for name, data in files.items()},
    )
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(MANIFEST, manifest.model_dump_json(indent=2))
        for name, data in files.items():
            archive.writestr(name, data)
    return out.getvalue()


# --------------------------------------------------------------------------- #
# Lecture & validation (aucune écriture)
# --------------------------------------------------------------------------- #
def _safe_name(name: str) -> bool:
    path = PurePosixPath(name)
    return (bool(name) and "\\" not in name and ":" not in name and not path.is_absolute()
            and ".." not in path.parts and name == path.as_posix())


def read_archive(data: bytes) -> CampaignArchive:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise CampaignError("ARCHIVE_CORRUPT", "not a valid zip archive", 400) from exc
    with archive:
        infos = [i for i in archive.infolist() if not i.is_dir()]
        if len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_UNCOMPRESSED_BYTES:
            raise CampaignError("ARCHIVE_TOO_LARGE", "archive exceeds the import limits", 413)
        names = [i.filename for i in infos]
        unsafe = [n for n in names if not _safe_name(n)]
        if unsafe:
            raise CampaignError("UNSAFE_PATH", f"unsafe path in archive: {unsafe[0]!r}", 400)
        if len(set(names)) != len(names):
            raise CampaignError("ARCHIVE_TAMPERED", "duplicate entries in archive", 400)
        if MANIFEST not in names:
            raise CampaignError("MANIFEST_MISSING", "manifest.json is missing", 400)
        try:
            contents = {name: archive.read(name) for name in names}
        except (zipfile.BadZipFile, OSError, EOFError) as exc:  # CRC invalide, flux tronqué
            raise CampaignError("ARCHIVE_CORRUPT", f"corrupted archive entry: {exc}", 400) from exc

    try:
        raw_manifest = json.loads(contents.pop(MANIFEST))
    except (ValueError, UnicodeDecodeError) as exc:
        raise CampaignError("MANIFEST_INVALID", "manifest.json is not valid JSON", 422) from exc
    if isinstance(raw_manifest, dict):
        if raw_manifest.get("format") != FORMAT:
            raise CampaignError("UNSUPPORTED_FORMAT", f"not a {FORMAT} archive", 422)
        if isinstance(raw_manifest.get("format_version"), int) and raw_manifest["format_version"] > FORMAT_VERSION:
            raise CampaignError("UNSUPPORTED_FORMAT",
                                f"archive format v{raw_manifest['format_version']} is newer than v{FORMAT_VERSION}", 422)
        if isinstance(raw_manifest.get("schema_version"), int) and raw_manifest["schema_version"] > SCHEMA_VERSION:
            raise CampaignError("SCHEMA_INCOMPATIBLE", f"SQLite schema v{raw_manifest['schema_version']} is newer "
                                f"than this engine (v{SCHEMA_VERSION})", 422)
    try:
        manifest = Manifest.model_validate(raw_manifest)
    except ValidationError as exc:
        raise CampaignError("MANIFEST_INVALID", f"manifest.json failed validation: {exc.errors()[0]['msg']}",
                            422) from exc
    if manifest.embedding.get("dim") != EMBEDDING_DIM:
        raise CampaignError("EMBEDDING_INCOMPATIBLE", f"memories use dim {manifest.embedding.get('dim')}, "
                            f"expected {EMBEDDING_DIM}", 422)

    # Intégrité : ni fichier ajouté, ni fichier manquant, empreintes exactes.
    listed, present = set(manifest.files), set(contents)
    if present - listed:
        raise CampaignError("ARCHIVE_TAMPERED", f"unlisted file in archive: {sorted(present - listed)[0]}", 400)
    if listed - present:
        raise CampaignError("ARCHIVE_INCOMPLETE", f"missing file: {sorted(listed - present)[0]}", 400)
    for name, entry in manifest.files.items():
        if len(contents[name]) != entry.bytes or _sha256(contents[name]) != entry.sha256:
            raise CampaignError("CHECKSUM_MISMATCH", f"checksum mismatch for {name}", 400)
    for required in (SQLITE_FILE, MEMORIES_FILE):
        if required not in contents:
            raise CampaignError("ARCHIVE_INCOMPLETE", f"missing file: {required}", 400)

    with tempfile.TemporaryDirectory(prefix="campaign_import_") as tmp:
        path = Path(tmp) / SQLITE_FILE
        path.write_bytes(contents.pop(SQLITE_FILE))
        try:
            version, snapshot = read_snapshot_db(path)
        except SnapshotError as exc:
            raise CampaignError("ARCHIVE_CORRUPT", str(exc), 400) from exc
    if version > SCHEMA_VERSION or version != manifest.schema_version:
        raise CampaignError("SCHEMA_INCOMPATIBLE", f"SQLite export is schema v{version}, manifest says "
                            f"v{manifest.schema_version} (engine v{SCHEMA_VERSION})", 422)
    try:
        validate_snapshot(snapshot)
    except SnapshotError as exc:
        raise CampaignError("ARCHIVE_INCONSISTENT", str(exc), 422) from exc
    session = snapshot["sessions"][0]
    counts = manifest.counts
    if (session["id"], session["root_node_id"]) != (manifest.session.id, manifest.session.root_node_id) or [
        len(snapshot[t]) for t in ("entities", "nodes", "node_states", "meta_pins")
    ] != [counts.entities, counts.nodes, counts.node_states, counts.meta_pins]:
        raise CampaignError("ARCHIVE_INCONSISTENT", "manifest does not match the SQLite export", 422)

    try:
        memories = feather.read_table(io.BytesIO(contents.pop(MEMORIES_FILE)))
        memories = memory_store.upgrade_rows(memories)  # archives < v1.3 : colonnes M8 par défaut
    except (pa.ArrowException, KeyError, ValueError) as exc:
        raise CampaignError("ARCHIVE_CORRUPT", f"unreadable memories snapshot: {exc}", 400) from exc
    node_ids = {n["node_id"] for n in snapshot["nodes"]}
    if memories.num_rows != counts.memories or set(memories.column("session_id").to_pylist()) - {session["id"]} \
            or set(memories.column("node_id").to_pylist()) - node_ids:
        raise CampaignError("ARCHIVE_INCONSISTENT", "memories do not belong to the exported session", 422)

    assets = {name[len(ASSETS_PREFIX):]: data for name, data in contents.items() if name.startswith(ASSETS_PREFIX)}
    if len(assets) != len(contents) or len(assets) != counts.assets:
        raise CampaignError("ARCHIVE_INCONSISTENT", "unexpected files outside assets/", 422)
    return CampaignArchive(manifest, snapshot, memories, assets)


# --------------------------------------------------------------------------- #
# Réallocation des identifiants & import
# --------------------------------------------------------------------------- #
def id_mapping(archive: CampaignArchive) -> dict[str, str]:
    snapshot = archive.snapshot
    old = [snapshot["sessions"][0]["id"], *(n["node_id"] for n in snapshot["nodes"]),
           *(e["id"] for e in snapshot["entities"]), *(p["id"] for p in snapshot["meta_pins"])]
    return {old_id: str(uuid.uuid4()) for old_id in old}


def remap_text(text: str, mapping: dict[str, str]) -> str:
    return UUID_RE.sub(lambda m: mapping.get(m.group(0), m.group(0)), text)


def remap_snapshot(snapshot: dict[str, list[dict[str, Any]]], mapping: dict[str, str]) -> dict[str, list[dict[str, Any]]]:
    """Substitution exacte des UUID de la session dans toutes les colonnes texte (ids et JSON)."""
    return {table: [{k: remap_text(v, mapping) if isinstance(v, str) else v for k, v in row.items()} for row in rows]
            for table, rows in snapshot.items()}


def unique_title(title: str, existing: set[str]) -> str:
    if title not in existing:
        return title
    index = 2
    while f"{title} (import {index})" in existing:
        index += 1
    return f"{title} (import {index})"


@dataclass
class ImportResult:
    session_id: str
    title: str
    renamed_from: str | None
    mapping: dict[str, str]
    counts: dict[str, int]


def import_archive(db: Database, memory_table: Any | None, assets_dir: Path, archive: CampaignArchive) -> ImportResult:
    """Écritures : assets (dossier neuf) -> souvenirs LanceDB -> transaction SQLite ; annulation complète en cas d'échec."""
    mapping = id_mapping(archive)
    snapshot = remap_snapshot(archive.snapshot, mapping)
    session = snapshot["sessions"][0]
    original_title = session["title"]
    session["title"] = unique_title(original_title, db.session_titles())
    new_session_id = session["id"]

    memories = archive.memories
    if memories.num_rows:
        memories = memories.set_column(memories.schema.get_field_index("memory_id"), "memory_id",
                                       pa.array([str(uuid.uuid4()) for _ in range(memories.num_rows)], pa.string()))
        for column in ("session_id", "node_id"):
            values = [mapping.get(v, v) for v in memories.column(column).to_pylist()]
            memories = memories.set_column(memories.schema.get_field_index(column), column, pa.array(values, pa.string()))
        # M8 : nœuds de consolidation (liste JSON) réalloués comme les autres identifiants.
        consolidated = [json.dumps(sorted(mapping.get(n, n) for n in memory_store.superseders(v)))
                        for v in memories.column("superseded_by_json").to_pylist()]
        memories = memories.set_column(memories.schema.get_field_index("superseded_by_json"), "superseded_by_json",
                                       pa.array(consolidated, pa.string()))
    if memories.num_rows and memory_table is None:
        raise CampaignError("MEMORY_UNAVAILABLE", "the archive holds RAG memories but LanceDB is unavailable", 503)

    target = assets_dir / new_session_id
    written_assets = 0
    try:
        for relative, data in archive.assets.items():
            path = target / remap_text(relative, mapping)
            path.parent.mkdir(parents=True, exist_ok=True)
            if relative.endswith(".json"):  # index des décors : URL contenant les identifiants
                data = remap_text(data.decode("utf-8"), mapping).encode("utf-8")
            path.write_bytes(data)
            written_assets += 1
        if memories.num_rows:
            memory_store.import_rows(memory_table, memories)
        try:
            db.import_session_rows(snapshot)
        except SnapshotError as exc:
            raise CampaignError("ARCHIVE_INCONSISTENT", str(exc), 422) from exc
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        if memories.num_rows and memory_table is not None:
            memory_store.delete_session_rows(memory_table, new_session_id)
        raise
    return ImportResult(
        session_id=new_session_id, title=session["title"],
        renamed_from=original_title if session["title"] != original_title else None, mapping=mapping,
        counts={"entities": len(snapshot["entities"]), "nodes": len(snapshot["nodes"]),
                "node_states": len(snapshot["node_states"]), "meta_pins": len(snapshot["meta_pins"]),
                "memories": memories.num_rows, "assets": written_assets},
    )
