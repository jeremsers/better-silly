"""Collecteur de télémétrie locale Exocortex (append-only JSONL sous `data/exocortex/`) — EXO-01.1."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TelemetryEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    source: str = Field(min_length=1)
    event_kind: str = Field(min_length=1)
    topic: str = "general"
    payload: dict[str, Any] = Field(default_factory=dict)


class LocalTelemetryCollector:
    """Journalise la télémétrie locale dans `data/exocortex/telemetry.jsonl` sans fuite externe."""

    def __init__(self, log_path: Path | str) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, event: TelemetryEvent) -> None:
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(event.model_dump_json() + "\n")

    def read_recent(self, limit: int = 50) -> list[TelemetryEvent]:
        if not self.log_path.exists():
            return []
        lines = [line.strip() for line in self.log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        out: list[TelemetryEvent] = []
        for raw in lines[-limit:]:
            out.append(TelemetryEvent.model_validate(json.loads(raw)))
        return out
