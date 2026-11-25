"""Tenseur de probabilité du monde (P_world) et modificateurs territoriaux — TAX-01.2.

Stocke les distributions normalisées par ligne des 3 grilles 3×3, les modificateurs
locaux par zone/territoire (Delta P_zone) et les profils de formation/éducation par
faction qui modulent la capacité structurelle initiale I_0 sans couplage artificiel
avec les cases analytiques de la grille.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.cognitive.taxonomy import ALIGNMENT_GRID, NARRATIVE_GRID, SOCIAL_GRID, GridName, coords_in_grid, coords_in_row


def _normalize_weights(values: dict[str, float]) -> dict[str, float]:
    cleaned = {k: max(0.0, float(v)) for k, v in values.items()}
    total = sum(cleaned.values())
    if total <= 0.0:
        n = len(cleaned)
        return {k: 1.0 / n for k in cleaned}
    return {k: v / total for k, v in cleaned.items()}


def _uniform_row_distributions(grid: GridName) -> dict[int, dict[str, float]]:
    if grid == "alignment":
        specs = coords_in_grid("alignment")
        return {0: {s.coord_id: 1.0 / len(specs) for s in specs}}
    return {
        row: {s.coord_id: 1.0 / 3.0 for s in coords_in_row(grid, row)}
        for row in (0, 1, 2)
    }


class FactionEducationProfile(BaseModel):
    """Profil culturel/éducatif d'une faction modulant la distribution initiale de I_0."""

    model_config = ConfigDict(extra="forbid")

    mean: float = Field(default=0.52, ge=0.05, le=0.95)
    std: float = Field(default=0.14, ge=0.01, le=0.35)
    min_val: float = Field(default=0.12, ge=0.0, le=0.90)
    max_val: float = Field(default=0.94, ge=0.10, le=1.0)

    @model_validator(mode="after")
    def _check_bounds(self) -> FactionEducationProfile:
        if self.min_val >= self.max_val:
            raise ValueError(f"min_val ({self.min_val}) must be < max_val ({self.max_val})")
        return self


class WorldProbabilityTensor(BaseModel):
    """Distribution de probabilité mondiale P_world + modificateurs territoriaux Delta P_zone."""

    model_config = ConfigDict(extra="forbid")

    world_name: str = "Monde Neutre"
    narrative: dict[int, dict[str, float]] = Field(
        default_factory=lambda: _uniform_row_distributions("narrative")
    )
    social: dict[int, dict[str, float]] = Field(
        default_factory=lambda: _uniform_row_distributions("social")
    )
    alignment: dict[str, float] = Field(
        default_factory=lambda: {s.coord_id: 1.0 / 9.0 for s in coords_in_grid("alignment")}
    )
    zone_modifiers: dict[str, dict[str, float]] = Field(default_factory=dict)
    faction_profiles: dict[str, FactionEducationProfile] = Field(
        default_factory=lambda: {
            "neutre": FactionEducationProfile(mean=0.52, std=0.14),
            "ordre_du_sceau": FactionEducationProfile(mean=0.72, std=0.10),
            "milice_frontiere": FactionEducationProfile(mean=0.32, std=0.12),
            "guilde_marchande": FactionEducationProfile(mean=0.60, std=0.12),
        }
    )

    @model_validator(mode="after")
    def _normalize_all(self) -> WorldProbabilityTensor:
        for grid_name, grid_def in (("narrative", NARRATIVE_GRID), ("social", SOCIAL_GRID)):
            rows_map = getattr(self, grid_name)
            normalized_rows: dict[int, dict[str, float]] = {}
            for row_idx in (0, 1, 2):
                expected = [spec.coord_id for spec in grid_def[row_idx]]
                raw = rows_map.get(row_idx, {})
                filled = {cid: float(raw.get(cid, 1.0 / len(expected))) for cid in expected}
                normalized_rows[row_idx] = _normalize_weights(filled)
            setattr(self, grid_name, normalized_rows)

        align_expected = [spec.coord_id for row in ALIGNMENT_GRID for spec in row]
        align_filled = {cid: float(self.alignment.get(cid, 1.0 / 9.0)) for cid in align_expected}
        self.alignment = _normalize_weights(align_filled)
        return self

    def row_distribution(self, grid: GridName, row: int = 0, zone: str | None = None) -> dict[str, float]:
        """Retourne la distribution normalisée d'une ligne (ou de la grille d'alignement) avec Delta P_zone."""
        if grid == "alignment":
            base = dict(self.alignment)
        elif grid == "narrative":
            base = dict(self.narrative[row])
        elif grid == "social":
            base = dict(self.social[row])
        else:
            raise ValueError(f"Unknown grid: {grid}")

        if zone and zone in self.zone_modifiers:
            mods = self.zone_modifiers[zone]
            for cid in list(base):
                if cid in mods:
                    # Modificateur additif borné, ou multiplicatif si positif > 1 via convention additive douce
                    base[cid] = max(0.0, base[cid] + float(mods[cid]))
        return _normalize_weights(base)

    def faction_education(self, faction: str) -> FactionEducationProfile:
        return self.faction_profiles.get(faction, FactionEducationProfile())

    @classmethod
    def biased_conservative(cls, conserve_weight: float = 0.90) -> WorldProbabilityTensor:
        """Tenseur de test fortement biaisé vers la colonne 0 (Conserver)."""
        other = (1.0 - conserve_weight) / 2.0
        narrative = {
            row_idx: {
                NARRATIVE_GRID[row_idx][0].coord_id: conserve_weight,
                NARRATIVE_GRID[row_idx][1].coord_id: other,
                NARRATIVE_GRID[row_idx][2].coord_id: other,
            }
            for row_idx in (0, 1, 2)
        }
        return cls(world_name="Zone Conservatrice", narrative=narrative)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
