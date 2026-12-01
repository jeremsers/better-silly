"""Collecteur Obsidian incrémental + adaptateur `watchdog` optionnel — EXO-01.1.

S'appuie uniquement sur `packages/memory_topology` (`obsidian_io`, `sqlite_graph`, `lancedb_store`).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from packages.memory_topology.lancedb_store import LanceNoteStore
from packages.memory_topology.obsidian_io import load_vault_notes
from packages.memory_topology.sqlite_graph import SQLiteKnowledgeGraph
from packages.schemas.exocortex import KnowledgeEdge, ObsidianNote


@dataclass(frozen=True)
class VaultSyncReport:
    scanned_count: int
    indexed_count: int
    edges_added: int
    changed_note_ids: list[str] = field(default_factory=list)


class ObsidianVaultCollector:
    """Scanne un coffre Obsidian, détecte les notes modifiées par empreinte SHA-256 et synchronise Graphe + LanceDB."""

    def __init__(
        self,
        vault_dir: Path | str,
        *,
        graph: SQLiteKnowledgeGraph | None = None,
        store: LanceNoteStore | None = None,
    ) -> None:
        self.vault_dir = Path(vault_dir)
        self.graph = graph
        self.store = store
        self._fingerprints: dict[str, str] = {}

    @staticmethod
    def _fingerprint(note: ObsidianNote) -> str:
        raw = f"{note.note_id}|{note.title}|{note.summary}|{note.body}|{','.join(note.wikilinks)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def sync_once(self) -> VaultSyncReport:
        """Passe incrémentale CPU (`0 Mo` VRAM) synchronisant le coffre vers SQLite + LanceDB."""
        notes = load_vault_notes(self.vault_dir)
        changed: list[ObsidianNote] = []
        for note in notes:
            fp = self._fingerprint(note)
            if self._fingerprints.get(note.note_id) != fp:
                self._fingerprints[note.note_id] = fp
                changed.append(note)

        edges_added = 0
        if changed:
            if self.store is not None:
                self.store.upsert_notes(changed)
            if self.graph is not None:
                id_by_title = {n.title.lower(): n.note_id for n in notes}
                known_ids = {n.note_id for n in notes}
                for note in changed:
                    self.graph.upsert_node(
                        note.note_id,
                        note.title,
                        topic=note.topic,
                        summary=note.summary,
                    )
                    for target_raw in note.wikilinks:
                        target_id = target_raw if target_raw in known_ids else id_by_title.get(target_raw.lower(), target_raw)
                        if target_id and target_id != note.note_id:
                            self.graph.add_edge(
                                KnowledgeEdge(
                                    source_id=note.note_id,
                                    target_id=target_id,
                                    edge_type="prolonge",
                                    weight=0.8,
                                    rationale="wikilink Obsidian",
                                )
                            )
                            edges_added += 1

        return VaultSyncReport(
            scanned_count=len(notes),
            indexed_count=len(changed),
            edges_added=edges_added,
            changed_note_ids=[n.note_id for n in changed],
        )

    def build_watchdog_observer(self, on_sync: Callable[[VaultSyncReport], None] | None = None):
        """Construit un observer `watchdog` si le paquet est installé (démarrage à la demande)."""
        from watchdog.events import FileSystemEventHandler  # type: ignore[import-untyped]
        from watchdog.observers import Observer  # type: ignore[import-untyped]

        collector = self

        class _MdHandler(FileSystemEventHandler):
            def on_any_event(self, event):  # type: ignore[no-untyped-def]
                if not getattr(event, "is_directory", False) and str(getattr(event, "src_path", "")).endswith(".md"):
                    report = collector.sync_once()
                    if on_sync is not None:
                        on_sync(report)

        observer = Observer()
        observer.schedule(_MdHandler(), str(self.vault_dir), recursive=True)
        return observer
