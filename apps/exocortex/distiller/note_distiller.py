"""Distillateur Exocortex mutualisant le `LlamaCppConnector` unique de `packages/llm_runtime` — EXO-01.1.

Supporte :
- Mode LLM partagé (`distill_with_llm`) via `packages.llm_runtime.LlamaCppConnector`
  (même budget additif `thinking_budget` et même split `<|channel>thought` / `reply_text` que `rpg_engine`).
- Mode CPU déterministe hors-ligne (`distill_offline`, `0 Mo` VRAM) pour tests et pipelines CPU.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from packages.llm_runtime.llama_cpp import LlamaCppConnector
from packages.memory_topology.obsidian_io import extract_wikilinks
from packages.schemas.contracts import ModuleRequest
from packages.schemas.exocortex import EdgeType, KnowledgeEdge, ObsidianNote
from packages.schemas.runtime import LlamaRuntimeProfile

_NEGATION_MARKERS = ("contredit", "incompatible", "bloqué", "bloque", "réfute", "interdit", "annule")
_DEPEND_MARKERS = ("dépend de", "depend de", "requiert", "nécessite", "prérequis")


@dataclass(frozen=True)
class DistilledArtifact:
    note: ObsidianNote
    edges: list[KnowledgeEdge] = field(default_factory=list)
    thinking_text: str = ""
    used_llm: bool = False


class NoteDistiller:
    """Distille du texte brut en `ObsidianNote` + `KnowledgeEdge`s via le runtime partagé."""

    def __init__(
        self,
        connector: LlamaCppConnector | None = None,
        profile: LlamaRuntimeProfile | None = None,
    ) -> None:
        self.connector = connector
        self.profile = profile or LlamaRuntimeProfile(
            type="local_llama_server",
            slot=0,
            temperature=0.35,
            max_tokens=320,
        )

    def distill_offline(
        self,
        *,
        note_id: str,
        title: str,
        raw_text: str,
        topic: str = "general",
        tags: list[str] | None = None,
    ) -> DistilledArtifact:
        """Distillation purement CPU (`0 Mo` VRAM) extrayant résumé, wikilinks et arêtes typées."""
        clean_body = raw_text.strip()
        first_sentence = re.split(r"(?<=[.!?])\s+", clean_body)[0][:180] if clean_body else title
        wikilinks = extract_wikilinks(clean_body)

        note = ObsidianNote(
            note_id=note_id,
            title=title,
            topic=topic,
            tags=list(tags or []),
            body=clean_body,
            wikilinks=wikilinks,
            summary=first_sentence,
        )

        edges: list[KnowledgeEdge] = []
        lowered = clean_body.lower()
        for target in wikilinks:
            etype: EdgeType = "prolonge"
            if any(tok in lowered for tok in _NEGATION_MARKERS):
                etype = "contredit" if "blo" not in lowered else "bloque"
            elif any(tok in lowered for tok in _DEPEND_MARKERS):
                etype = "depend_de"
            edges.append(
                KnowledgeEdge(
                    source_id=note_id,
                    target_id=target,
                    edge_type=etype,
                    weight=1.0,
                    rationale=f"Distillation CPU ({etype})",
                )
            )
        return DistilledArtifact(note=note, edges=edges, thinking_text="", used_llm=False)

    async def distill_with_llm(
        self,
        *,
        note_id: str,
        title: str,
        raw_text: str,
        topic: str = "general",
        thinking_budget: int = 96,
    ) -> DistilledArtifact:
        """Distille via `packages.llm_runtime.LlamaCppConnector` (budget additif + split `thought`)."""
        if self.connector is None:
            return self.distill_offline(note_id=note_id, title=title, raw_text=raw_text, topic=topic)

        req = ModuleRequest(
            system=(
                "Tu es le distillateur de l'Exocortex. Résume la note en JSON strict "
                '{"summary": "...", "tags": ["..."], "edges": [{"target_id": "...", "edge_type": "contredit|depend_de|prolonge|bloque"}]}.'
            ),
            prompt=f"Titre : {title}\nSujet : {topic}\nContenu :\n{raw_text}",
            temperature=min(0.85, self.profile.temperature),
            max_tokens=self.profile.max_tokens,
            thinking_budget=thinking_budget,
        )
        res = await self.connector.complete(self.profile, req)
        base = self.distill_offline(note_id=note_id, title=title, raw_text=raw_text, topic=topic)
        try:
            parsed = json.loads(res.text)
            summary = str(parsed.get("summary") or base.note.summary).strip()
            tags = [str(t).strip() for t in parsed.get("tags", []) if str(t).strip()]
            edges = list(base.edges)
            for item in parsed.get("edges", []):
                et = item.get("edge_type")
                tid = str(item.get("target_id") or "").strip()
                if tid and et in ("contredit", "depend_de", "prolonge", "bloque"):
                    edges.append(KnowledgeEdge(source_id=note_id, target_id=tid, edge_type=et, rationale="Distillation LLM"))
            note = base.note.model_copy(update={"summary": summary, "tags": tags or base.note.tags})
            return DistilledArtifact(note=note, edges=edges, thinking_text=res.thinking_text, used_llm=True)
        except Exception:
            return DistilledArtifact(
                note=base.note,
                edges=base.edges,
                thinking_text=res.thinking_text,
                used_llm=True,
            )
