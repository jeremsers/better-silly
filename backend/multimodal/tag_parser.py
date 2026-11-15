"""LineBufferedJsonlParser — intercalé entre le stream brut du LLM et le flux SSE.

Le texte n'est émis qu'à la complétion d'une ligne (`\\n`) : aucune accolade ni clé JSON brute
n'atteint l'UI. Chaque ligne JSONL devient un événement typé :

    {"type": "narration"|"dialogue", …}  -> text_chunk
    {"type": "stage", …}                 -> stage_cue
    {"type": "sfx", …}                   -> sfx_cue

Sous llama-server, le flux est contraint par `grammars/narrative_jsonl.gbnf` (MM-01). Robustesse pour les
providers Cloud sans GBNF : démarcations Markdown (```jsonl, ```json, ```) ignorées, y compris collées au JSON
sur la même ligne ; fins de ligne 

 ; plusieurs objets sur une même ligne découpés ; prose hors JSON émise
telle quelle ; JSON tronqué récupéré via son champ `text` (sinon ignoré et journalisé, jamais émis brut).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

_LEADING_FENCE = re.compile(r"^```[\w-]*")
_TRAILING_FENCE = re.compile(r"```\s*$")

EVENT_TYPES = ("stage_cue", "text_chunk", "sfx_cue")
_TEXT_FIELD = re.compile(r'"text"\s*:\s*"((?:[^"\\]|\\.)*)"?')
_DECODER = json.JSONDecoder()

TEXT_KINDS = {"narration", "dialogue"}


@dataclass(frozen=True)
class ParsedEvent:
    event: str  # stage_cue | text_chunk | sfx_cue
    data: dict[str, Any]


@dataclass
class LineBufferedJsonlParser:
    _buffer: str = ""
    malformed: list[str] = field(default_factory=list)
    # Repères scéniques identiques à l'état courant du personnage : sans effet, donc filtrés
    # (un LLM réel peut boucler sur des lignes stage répétées jusqu'au plafond de la grammaire).
    redundant_stage: int = 0
    _last_stage: dict[str, dict[str, Any]] = field(default_factory=dict)

    def feed(self, chunk: str) -> list[ParsedEvent]:
        self._buffer += chunk
        *lines, self._buffer = self._buffer.split("\n")
        return [event for line in lines for event in self._parse_line(line)]

    def flush(self) -> list[ParsedEvent]:
        """Fin de stream : traite la dernière ligne, éventuellement sans `\\n` final."""
        line, self._buffer = self._buffer, ""
        return self._parse_line(line)

    # ------------------------------------------------------------------ interne
    def _parse_line(self, line: str) -> list[ParsedEvent]:
        stripped = _TRAILING_FENCE.sub("", _LEADING_FENCE.sub("", line.strip())).strip()
        if not stripped:  # ligne vide ou démarcation Markdown seule
            return []
        if not stripped.startswith("{"):
            return [ParsedEvent("text_chunk", {"kind": "narration", "text": stripped})]
        events, position = [], 0
        while position < len(stripped):
            try:
                obj, end = _DECODER.raw_decode(stripped, position)
            except json.JSONDecodeError:
                events.extend(self._salvage(stripped[position:]))
                break
            if isinstance(obj, dict):
                event = self._to_event(obj)
                if event is not None:
                    events.append(event)
            position = end
            while position < len(stripped) and stripped[position] in " \t,":
                position += 1
        return events

    def _to_event(self, obj: dict[str, Any]) -> ParsedEvent | None:
        kind = obj.get("type")
        if kind == "stage":
            data = _pick(obj, "char", "emotion", "outfit", "pos", "action")
            key = str(data.get("char", ""))
            if self._last_stage.get(key) == data:
                self.redundant_stage += 1
                return None
            self._last_stage[key] = data
            return ParsedEvent("stage_cue", data)
        if kind == "sfx":
            if not isinstance(obj.get("cue"), str):
                self.malformed.append(json.dumps(obj, ensure_ascii=False))
                return None
            return ParsedEvent("sfx_cue", {"cue": obj["cue"], "vol": _volume(obj.get("vol"))})
        text = obj.get("text")
        if isinstance(text, str) and text.strip():
            data = _pick(obj, "char", "emotion")
            data.update(kind=kind if kind in TEXT_KINDS else "narration", text=text.strip())
            return ParsedEvent("text_chunk", data)
        self.malformed.append(json.dumps(obj, ensure_ascii=False))
        return None

    def _salvage(self, fragment: str) -> list[ParsedEvent]:
        """JSON tronqué / mal formé : on réintroduit uniquement le texte lisible."""
        self.malformed.append(fragment)
        match = _TEXT_FIELD.search(fragment)
        if not match:
            return []
        try:
            text = json.loads(f'"{match.group(1)}"')
        except json.JSONDecodeError:
            text = match.group(1).replace('\\"', '"')
        return [ParsedEvent("text_chunk", {"kind": "narration", "text": text.strip()})] if text.strip() else []


def _pick(obj: dict[str, Any], *keys: str) -> dict[str, Any]:
    return {k: obj[k] for k in keys if isinstance(obj.get(k), (str, int, float)) and obj.get(k) != ""}


def _volume(value: Any) -> float:
    try:
        return min(max(float(value), 0.0), 1.0)
    except (TypeError, ValueError):
        return 1.0


def render_plain_text(events: list[ParsedEvent]) -> str:
    """Texte lisible persisté dans `nodes.assistant_output` (historique, extraits, TTS)."""
    lines = []
    for event in events:
        if event.event != "text_chunk":
            continue
        data = event.data
        if data.get("kind") == "dialogue" and data.get("char"):
            lines.append(f"{data['char']} : « {data['text']} »")
        else:
            lines.append(data["text"])
    return "\n".join(lines)
