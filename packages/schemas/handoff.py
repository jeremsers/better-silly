"""Schémas versionnés de handoff et de dossier unifié `output/` (`v2.1.0`)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SprintOutputMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sprint_slug: str
    sprint_number: str
    output_dir: str
    consolidated_file: str
    synced_latest_file: str | None = None
    campaigns_count: int = 0
    invariants: list[str] = Field(
        default_factory=lambda: ["0 Mo VRAM CPU", "CRN deterministe", "SCHEMA_VERSION == 4 (P53)"]
    )
