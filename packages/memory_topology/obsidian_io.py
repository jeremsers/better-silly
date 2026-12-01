"""Entrées/Sorties Markdown Obsidian partagées (`packages/memory_topology/obsidian_io.py`) — EXO-01.1.

Parse et sérialise des notes Obsidian (frontmatter YAML + titre H1 + corps + `[[wikilinks]]`)
de manière déterministe, idempotente et sans aucune dépendance applicative (`0 Mo` VRAM).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from packages.schemas.exocortex import ObsidianNote

_FRONTMATTER_RE = re.compile(r"^---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", re.DOTALL)
_H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")


def extract_wikilinks(text: str) -> list[str]:
    """Extrait la liste dédoublonnée et ordonnée des cibles `[[wikilink]]`."""
    seen: set[str] = set()
    ordered: list[str] = []
    for match in _WIKILINK_RE.finditer(text or ""):
        target = match.group(1).strip()
        if target and target not in seen:
            seen.add(target)
            ordered.append(target)
    return ordered


def _as_str_list(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    if isinstance(raw, str):
        return [p.strip() for p in raw.split(",") if p.strip()]
    return [str(raw).strip()]


def parse_obsidian_markdown(raw_text: str, *, fallback_id: str = "note", source_path: str = "") -> ObsidianNote:
    """Parse une note Markdown Obsidian en `ObsidianNote` validé Pydantic."""
    meta: dict[str, Any] = {}
    body_section = raw_text.lstrip("\ufeff")

    fm_match = _FRONTMATTER_RE.match(body_section)
    if fm_match:
        loaded = yaml.safe_load(fm_match.group(1))
        if isinstance(loaded, dict):
            meta = loaded
        body_section = body_section[fm_match.end() :]

    title = str(meta.get("title") or "").strip()
    h1_match = _H1_RE.search(body_section)
    if h1_match:
        if not title:
            title = h1_match.group(1).strip()
        # Retire la ligne H1 en tête pour isoler le corps analytique
        start, end = h1_match.span()
        if start == 0 or not body_section[:start].strip():
            body_section = body_section[end:].lstrip("\r\n")

    note_id = str(meta.get("id") or meta.get("note_id") or fallback_id).strip() or fallback_id
    if not title:
        title = note_id.replace("_", " ").replace("-", " ").strip()

    body = body_section.strip()
    wikilinks = extract_wikilinks(body)
    return ObsidianNote(
        note_id=note_id,
        title=title,
        topic=str(meta.get("semantic_topic") or meta.get("topic") or "general").strip() or "general",
        tags=_as_str_list(meta.get("tags")),
        body=body,
        wikilinks=wikilinks,
        source_path=source_path,
        created_at=str(meta.get("created_at") or "").strip(),
        updated_at=str(meta.get("updated_at") or "").strip(),
        summary=str(meta.get("summary_1_line") or meta.get("summary") or "").strip(),
    )


def render_obsidian_markdown(note: ObsidianNote) -> str:
    """Sérialise un `ObsidianNote` en Markdown Obsidian (frontmatter YAML + H1 + corps)."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    fm = {
        "id": note.note_id,
        "title": note.title,
        "topic": note.topic,
        "tags": list(note.tags),
        "summary": note.summary,
        "created_at": note.created_at or now_iso,
        "updated_at": note.updated_at or now_iso,
    }
    yaml_str = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
    body = note.body.strip()
    return f"---\n{yaml_str}\n---\n\n# {note.title}\n\n{body}\n"


def read_obsidian_note(path: Path | str) -> ObsidianNote:
    """Lit une note `.md` sur disque."""
    p = Path(path)
    return parse_obsidian_markdown(
        p.read_text(encoding="utf-8-sig"),
        fallback_id=p.stem,
        source_path=p.as_posix(),
    )


def write_obsidian_note(path: Path | str, note: ObsidianNote) -> Path:
    """Écrit une note `.md` de façon atomique sur disque."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(render_obsidian_markdown(note), encoding="utf-8")
    tmp.replace(p)
    return p


def load_vault_notes(vault_dir: Path | str) -> list[ObsidianNote]:
    """Charge toutes les notes `.md` d'un coffre Obsidian (tri déterministe par chemin)."""
    root = Path(vault_dir)
    if not root.exists():
        return []
    notes: list[ObsidianNote] = []
    for md_path in sorted(root.rglob("*.md")):
        if any(part.startswith(".") or part.startswith("_") for part in md_path.relative_to(root).parts):
            continue
        notes.append(read_obsidian_note(md_path))
    return notes
