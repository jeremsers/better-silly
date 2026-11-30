"""CIV-01.1 — Passe 1 : Cristallisation Macroscopique en 1 Phrase + `seed`.

Transforme une phrase fondatrice unique (ex. « L'Empire contre le Royaume des Saints ») et un
`seed` entier en une topologie macro-civilisationnelle strictement validée :
- 2 Entités Macro opposées (`pole_a`, `pole_b`),
- 4 à 6 Factions / Guildes rattachées (chacune avec son `FactionEducationProfile` modulant I_0),
- Grille territoriale 4×4 (16 lieux nommés uniques : Pôle A, Marche Frontière, Pôle B),
- Tenseurs `WorldProbabilityTensor` par pôle et modificateurs locaux `delta_p_zone` normalisés.

Budget LLM : 1 seul appel Slot 0 + GBNF si un connecteur LLM est fourni ; repli procédural CPU
strictement déterministe (0 Mo VRAM, 0 appel LLM) pour les campagnes d'audit et le mode hors-ligne.
"""

from __future__ import annotations

import json
import random
import re
from collections.abc import Awaitable, Callable
from typing import Any

from apps.rpg_engine.civilization.models import (
    FactionSpec,
    MacroGenesisResult,
    MacroPole,
    PoleId,
    TerritoryCell,
    ZoneBand,
)
from packages.schemas.cognitive import SimulationHyperparams
from packages.schemas.taxonomy import ALIGNMENT_GRID, NARRATIVE_GRID, SOCIAL_GRID
from packages.cognitive_core.world_tensor import FactionEducationProfile, WorldProbabilityTensor

# Grammaire GBNF stricte pour le 1er appel LLM Slot 0 (Passe 1)
MACRO_GENESIS_GBNF = r'''
root ::= "{" ws "\"pole_a\"" ws ":" ws pole "," ws "\"pole_b\"" ws ":" ws pole "," ws "\"factions\"" ws ":" ws faction-list "," ws "\"territories\"" ws ":" ws territory-list ws "}"
pole ::= "{" ws "\"name\"" ws ":" ws string "," ws "\"ethos\"" ws ":" ws string "," ws "\"doctrine\"" ws ":" ws string "," ws "\"architecture_motif\"" ws ":" ws string ws "}"
faction ::= "{" ws "\"name\"" ws ":" ws string "," ws "\"pole_id\"" ws ":" ws ("\"pole_a\"" | "\"pole_b\"") "," ws "\"archetype\"" ws ":" ws string "," ws "\"i0_mean\"" ws ":" ws number ws "}"
faction-list ::= "[" ws faction ("," ws faction){3,5} ws "]"
territory ::= "{" ws "\"name\"" ws ":" ws string "," ws "\"row\"" ws ":" ws [0-3] "," ws "\"col\"" ws ":" ws [0-3] "," ws "\"biome\"" ws ":" ws string "," ws "\"architecture_style\"" ws ":" ws string ws "}"
territory-list ::= "[" ws territory ("," ws territory){15,15} ws "]"
string ::= "\"" [^"\\\n]{2,120} "\""
number ::= "0." [0-9]{1,3}
ws ::= [ \t\n\r]*
'''.strip()

_SPLIT_RE = re.compile(r"\b(?:contre|vs\.?|versus|face\s+à|opposé\s+à|opposée\s+à|devant)\b", re.IGNORECASE)

_POLE_A_THEMES = (
    ("Citadelle de Fer", "ordre administratif et maîtrise matérielle", "préserver les archives, les lois et la hiérarchie"),
    ("Bastion de l'Édit", "discipline institutionnelle et contrôle des routes", "maintenir l'unité par le droit et les sceaux"),
    ("Hégémonie du Compas", "pragmatisme marchand et contrats scellés", "convertir la tension en levier commercial"),
)

_POLE_B_THEMES = (
    ("Conclave des Cendres", "foi militante et rupture doctrinale", "renverser les édits figés au nom de la révélation"),
    ("Ligue des Marches Libres", "insoumission fraternelle et autonomie locale", "briser les monopoles et redistribuer les ressources"),
    ("Sanctuaire du Voile", "mysticisme secret et serments invisibles", "protéger les savoirs anciens contre toute mainmise"),
)

_FACTION_TEMPLATES: tuple[tuple[PoleId, str, str, float, float, list[float], list[float]], ...] = (
    ("pole_a", "Ordre du Sceau", "gardiens juristes et archivistes", 0.66, 0.14, [1.5, 1.0, 0.5], [1.4, 1.1, 0.6]),
    ("pole_a", "Guilde des Quais", "négociants et courtiers maritimes", 0.56, 0.16, [0.8, 1.6, 0.7], [0.9, 1.5, 0.7]),
    ("pole_a", "Garnison de Fer", "officiers de frontière et prévôts", 0.48, 0.15, [1.3, 1.1, 0.7], [1.5, 0.9, 0.6]),
    ("pole_b", "Confrérie des Veilleurs", "prédicateurs et gardiens des reliques", 0.60, 0.16, [1.2, 0.8, 1.3], [1.0, 0.9, 1.4]),
    ("pole_b", "Francs-Passeurs", "contrebandiers et éclaireurs des marches", 0.52, 0.18, [0.5, 1.4, 1.5], [0.6, 1.3, 1.4]),
    ("pole_b", "Cercle des Hérétiques", "érudits dissidents et réformateurs", 0.70, 0.14, [0.6, 1.1, 1.6], [0.7, 1.0, 1.6]),
)

_TERRITORY_PREFIXES_A = ("Citadelle", "Port", "Bastion", "Chancellerie", "Greniers", "Fonderies")
_TERRITORY_PREFIXES_MID = ("Marche", "Gué", "Col", "Carrefour", "Pont", "Val", "Bourg", "Tour")
_TERRITORY_PREFIXES_B = ("Sanctuaire", "Cloître", "Mont", "Catacombes", "Refuge", "Autel")
_TERRITORY_SUFFIXES = (
    "de Brume", "du Sceau", "des Cendres", "de Fer", "d'Obsidienne", "des Quais",
    "du Serment", "de Pierre", "des Épines", "de l'Aube", "des Veilleurs", "du Sel",
    "de Verre", "des Remparts", "du Voile", "des Forges",
)
_BIOMES = ("côte brumeuse", "plateau rocheux", "vallée fluviale", "colline fortifiée", "marais salant", "forêt sombre")
_ARCH_A = ("remparts de basalte et beffrois administratifs", "entrepôts de pierre grise et grues de fer")
_ARCH_MID = ("fortins frontaliers rapiécés et halles marchandes", "ponts de pierre usés et auberges de passage")
_ARCH_B = ("cloîtres sculptés et flèches de calcaire blanc", "sanctuaires troglodytes et lanternes votives")


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", text.lower())
    return cleaned.strip("_")[:40] or "zone"


def _normalize3(vec: list[float]) -> list[float]:
    total = sum(max(0.05, float(v)) for v in vec)
    vals = [round(max(0.05, float(v)) / total, 4) for v in vec]
    # Ajuste le dernier élément pour garantir somme exacte = 1.0
    vals[-1] = round(1.0 - sum(vals[:-1]), 4)
    return vals


def _extract_pole_names(founding_phrase: str, rng: random.Random) -> tuple[str, str]:
    phrase = founding_phrase.strip().rstrip(".!?")
    parts = [p.strip(" «»\"'") for p in _SPLIT_RE.split(phrase, maxsplit=1) if p.strip()]
    if len(parts) == 2 and len(parts[0]) >= 3 and len(parts[1]) >= 3:
        return parts[0][:80], parts[1][:80]
    a_def = rng.choice(_POLE_A_THEMES)[0]
    b_def = rng.choice(_POLE_B_THEMES)[0]
    if len(phrase) >= 4:
        return f"{a_def} ({phrase[:36]})", b_def
    return a_def, b_def


def _row_dict(grid_rows: tuple, row_idx: int, weights: list[float]) -> dict[str, float]:
    norm = _normalize3(weights)
    return {grid_rows[row_idx][c].coord_id: norm[c] for c in range(3)}


def _align_dict(row_weights: list[list[float]]) -> dict[str, float]:
    flat: dict[str, float] = {}
    for r in range(3):
        for c in range(3):
            flat[ALIGNMENT_GRID[r][c].coord_id] = max(0.02, float(row_weights[r][c]))
    total = sum(flat.values())
    return {k: round(v / total, 4) for k, v in flat.items()}


def _build_pole_tensor(pole_id: PoleId, pole_name: str, rng: random.Random) -> WorldProbabilityTensor:
    j = lambda: rng.uniform(-0.05, 0.05)
    if pole_id == "pole_a":
        # Pôle A : ancrage institutionnel / matériel / ordre
        return WorldProbabilityTensor(
            world_name=pole_name,
            narrative={
                0: _row_dict(NARRATIVE_GRID, 0, [0.46 + j(), 0.36 + j(), 0.18 + j()]),
                1: _row_dict(NARRATIVE_GRID, 1, [0.48 + j(), 0.34 + j(), 0.18 + j()]),
                2: _row_dict(NARRATIVE_GRID, 2, [0.46 + j(), 0.34 + j(), 0.20 + j()]),
            },
            social={
                0: _row_dict(SOCIAL_GRID, 0, [0.45 + j(), 0.37 + j(), 0.18 + j()]),
                1: _row_dict(SOCIAL_GRID, 1, [0.44 + j(), 0.38 + j(), 0.18 + j()]),
                2: _row_dict(SOCIAL_GRID, 2, [0.42 + j(), 0.36 + j(), 0.22 + j()]),
            },
            alignment=_align_dict([
                [0.36 + j(), 0.44 + j(), 0.20 + j()],
                [0.30 + j(), 0.48 + j(), 0.22 + j()],
                [0.24 + j(), 0.44 + j(), 0.32 + j()],
            ]),
        )
    # Pôle B : contre-pouvoir / rupture / résonance / révélation
    return WorldProbabilityTensor(
        world_name=pole_name,
        narrative={
            0: _row_dict(NARRATIVE_GRID, 0, [0.24 + j(), 0.36 + j(), 0.40 + j()]),
            1: _row_dict(NARRATIVE_GRID, 1, [0.26 + j(), 0.34 + j(), 0.40 + j()]),
            2: _row_dict(NARRATIVE_GRID, 2, [0.26 + j(), 0.34 + j(), 0.40 + j()]),
        },
        social={
            0: _row_dict(SOCIAL_GRID, 0, [0.24 + j(), 0.38 + j(), 0.38 + j()]),
            1: _row_dict(SOCIAL_GRID, 1, [0.28 + j(), 0.36 + j(), 0.36 + j()]),
            2: _row_dict(SOCIAL_GRID, 2, [0.24 + j(), 0.36 + j(), 0.40 + j()]),
        },
        alignment=_align_dict([
            [0.42 + j(), 0.36 + j(), 0.22 + j()],
            [0.34 + j(), 0.38 + j(), 0.28 + j()],
            [0.32 + j(), 0.34 + j(), 0.34 + j()],
        ]),
    )


class MacroGenesisGenerator:
    """Passe 1 (`CIV-01.1`) : produit un `MacroGenesisResult` déterministe depuis 1 phrase + `seed`."""

    def generate_cpu(
        self,
        founding_phrase: str,
        seed: int,
        *,
        hp: SimulationHyperparams | None = None,
        num_factions: int = 6,
    ) -> MacroGenesisResult:
        """Cristallisation 100 % CPU déterministe (0 Mo VRAM, 0 appel LLM)."""
        rng = random.Random(seed * 10007 + sum(ord(c) for c in founding_phrase))
        hp_obj = hp or SimulationHyperparams()

        pole_a_name, pole_b_name = _extract_pole_names(founding_phrase, rng)
        theme_a = _POLE_A_THEMES[seed % len(_POLE_A_THEMES)]
        theme_b = _POLE_B_THEMES[(seed // 3) % len(_POLE_B_THEMES)]

        pole_a = MacroPole(
            pole_id="pole_a",
            name=pole_a_name,
            ethos=theme_a[1],
            doctrine=theme_a[2],
            architecture_motif=_ARCH_A[seed % len(_ARCH_A)],
            tensor=_build_pole_tensor("pole_a", pole_a_name, rng),
        )
        pole_b = MacroPole(
            pole_id="pole_b",
            name=pole_b_name,
            ethos=theme_b[1],
            doctrine=theme_b[2],
            architecture_motif=_ARCH_B[seed % len(_ARCH_B)],
            tensor=_build_pole_tensor("pole_b", pole_b_name, rng),
        )

        n_fac = max(4, min(6, int(num_factions)))
        chosen_templates = list(_FACTION_TEMPLATES[:n_fac])
        # Assure l'équilibre entre pole_a et pole_b si n_fac == 4
        if n_fac == 4:
            chosen_templates = [
                _FACTION_TEMPLATES[0],
                _FACTION_TEMPLATES[1],
                _FACTION_TEMPLATES[3],
                _FACTION_TEMPLATES[4],
            ]

        factions: list[FactionSpec] = []
        for idx, (pid, fname, arch, i0_mean, i0_std, n_bias, s_bias) in enumerate(chosen_templates):
            fid = f"{_slugify(fname)}_{idx + 1}"
            i0_m = round(max(0.25, min(0.85, i0_mean + rng.uniform(-0.04, 0.04))), 4)
            factions.append(
                FactionSpec(
                    faction_id=fid,
                    name=fname,
                    pole_id=pid,
                    archetype=arch,
                    education_profile=FactionEducationProfile(
                        mean=i0_m,
                        std=i0_std,
                    ),
                    narrative_bias=n_bias,
                    social_bias=s_bias,
                )
            )

        pole_a_factions = [f for f in factions if f.pole_id == "pole_a"]
        pole_b_factions = [f for f in factions if f.pole_id == "pole_b"]

        suffix_pool = list(_TERRITORY_SUFFIXES)
        rng.shuffle(suffix_pool)

        territories: list[TerritoryCell] = []
        used_names: set[str] = set()
        cell_idx = 0
        for row in range(4):
            for col in range(4):
                if col == 0:
                    band: ZoneBand = "pole_a"
                    ctrl_pole: PoleId = "pole_a"
                    ctrl_fac = pole_a_factions[(row + cell_idx) % len(pole_a_factions)]
                    pref = _TERRITORY_PREFIXES_A[(row + seed) % len(_TERRITORY_PREFIXES_A)]
                    arch_style = _ARCH_A[row % len(_ARCH_A)]
                    tension = round(rng.uniform(0.18, 0.42), 4)
                    prosperity = round(rng.uniform(0.55, 0.85), 4)
                    delta_p = {
                        "narrative": _normalize3([0.48 + rng.uniform(-0.05, 0.05), 0.34, 0.18]),
                        "social": _normalize3([0.46, 0.36 + rng.uniform(-0.05, 0.05), 0.18]),
                        "alignment": _normalize3([0.40, 0.42, 0.18]),
                    }
                elif col == 3:
                    band = "pole_b"
                    ctrl_pole = "pole_b"
                    ctrl_fac = pole_b_factions[(row + cell_idx) % len(pole_b_factions)]
                    pref = _TERRITORY_PREFIXES_B[(row + seed) % len(_TERRITORY_PREFIXES_B)]
                    arch_style = _ARCH_B[row % len(_ARCH_B)]
                    tension = round(rng.uniform(0.22, 0.48), 4)
                    prosperity = round(rng.uniform(0.42, 0.76), 4)
                    delta_p = {
                        "narrative": _normalize3([0.22, 0.36 + rng.uniform(-0.05, 0.05), 0.42]),
                        "social": _normalize3([0.24, 0.36, 0.40 + rng.uniform(-0.05, 0.05)]),
                        "alignment": _normalize3([0.36, 0.36, 0.28]),
                    }
                else:
                    band = "borderland"
                    ctrl_pole = "pole_a" if (col == 1 and (row + seed) % 3 != 0) else "pole_b"
                    pool = pole_a_factions if ctrl_pole == "pole_a" else pole_b_factions
                    ctrl_fac = pool[(row + col) % len(pool)]
                    pref = _TERRITORY_PREFIXES_MID[(row * 2 + col + seed) % len(_TERRITORY_PREFIXES_MID)]
                    arch_style = _ARCH_MID[(row + col) % len(_ARCH_MID)]
                    tension = round(rng.uniform(0.52, 0.86), 4)
                    prosperity = round(rng.uniform(0.28, 0.65), 4)
                    delta_p = {
                        "narrative": _normalize3([0.30, 0.40 + rng.uniform(-0.04, 0.04), 0.30]),
                        "social": _normalize3([0.30, 0.42, 0.28 + rng.uniform(-0.04, 0.04)]),
                        "alignment": _normalize3([0.30, 0.40, 0.30]),
                    }

                suffix = suffix_pool[cell_idx % len(suffix_pool)]
                cand_name = f"{pref} {suffix}"
                if cand_name.lower() in used_names:
                    cand_name = f"{pref} {suffix} ({row + 1}-{col + 1})"
                used_names.add(cand_name.lower())

                territories.append(
                    TerritoryCell(
                        territory_id=f"t_{row}_{col}_{_slugify(cand_name)[:18]}",
                        name=cand_name,
                        row=row,
                        col=col,
                        zone_band=band,
                        controlling_pole=ctrl_pole,
                        controlling_faction_id=ctrl_fac.faction_id,
                        delta_p_zone=delta_p,
                        tension=tension,
                        prosperity=prosperity,
                        architecture_style=arch_style,
                        biome=_BIOMES[(row * 4 + col + seed) % len(_BIOMES)],
                    )
                )
                cell_idx += 1

        return MacroGenesisResult(
            seed=seed,
            founding_phrase=founding_phrase.strip(),
            hyperparams_hash=hp_obj.config_hash(),
            poles=[pole_a, pole_b],
            factions=factions,
            territories=territories,
            llm_calls_used=0,
        )

    async def generate_with_llm(
        self,
        founding_phrase: str,
        seed: int,
        llm_callable: Callable[[str, str], Awaitable[str]],
        *,
        hp: SimulationHyperparams | None = None,
    ) -> MacroGenesisResult:
        """Passe 1 avec exactement 1 appel LLM Slot 0 + GBNF, validé et enrichi en tenseurs normalisés."""
        base = self.generate_cpu(founding_phrase, seed, hp=hp)
        prompt = (
            f"Phrase fondatrice : {founding_phrase}\n"
            f"Graine : {seed}\n"
            "Génère en JSON strict 2 pôles (pole_a, pole_b), 4 à 6 factions et 16 territoires (grille 4x4)."
        )
        raw_json = await llm_callable(prompt, MACRO_GENESIS_GBNF)
        parsed: dict[str, Any] = json.loads(raw_json)

        poles = [
            base.poles[0].model_copy(
                update={
                    "name": str(parsed["pole_a"]["name"])[:120],
                    "ethos": str(parsed["pole_a"]["ethos"])[:200],
                    "doctrine": str(parsed["pole_a"]["doctrine"])[:240],
                    "architecture_motif": str(parsed["pole_a"].get("architecture_motif", base.poles[0].architecture_motif))[:160],
                }
            ),
            base.poles[1].model_copy(
                update={
                    "name": str(parsed["pole_b"]["name"])[:120],
                    "ethos": str(parsed["pole_b"]["ethos"])[:200],
                    "doctrine": str(parsed["pole_b"]["doctrine"])[:240],
                    "architecture_motif": str(parsed["pole_b"].get("architecture_motif", base.poles[1].architecture_motif))[:160],
                }
            ),
        ]

        raw_factions = parsed.get("factions") or []
        factions: list[FactionSpec] = []
        if 4 <= len(raw_factions) <= 6:
            for idx, rf in enumerate(raw_factions):
                pid: PoleId = "pole_a" if rf.get("pole_id") == "pole_a" else "pole_b"
                fname = str(rf["name"])[:120]
                fid = f"{_slugify(fname)}_{idx + 1}"
                i0_m = float(rf.get("i0_mean", 0.55))
                i0_m = round(max(0.20, min(0.85, i0_m)), 4)
                factions.append(
                    FactionSpec(
                        faction_id=fid,
                        name=fname,
                        pole_id=pid,
                        archetype=str(rf.get("archetype", "faction régionale"))[:120],
                        education_profile=FactionEducationProfile(mean=i0_m, std=0.15),
                        narrative_bias=base.factions[idx % len(base.factions)].narrative_bias,
                        social_bias=base.factions[idx % len(base.factions)].social_bias,
                    )
                )
        else:
            factions = list(base.factions)

        pa_facs = [f for f in factions if f.pole_id == "pole_a"] or factions[:2]
        pb_facs = [f for f in factions if f.pole_id == "pole_b"] or factions[2:]

        raw_terrs = parsed.get("territories") or []
        by_coord = {(int(t["row"]), int(t["col"])): t for t in raw_terrs if isinstance(t, dict) and "row" in t and "col" in t}
        territories: list[TerritoryCell] = []
        used_names: set[str] = set()
        for idx, base_t in enumerate(base.territories):
            rt = by_coord.get((base_t.row, base_t.col))
            tname = str(rt["name"])[:120] if rt and rt.get("name") else base_t.name
            if tname.lower() in used_names:
                tname = f"{tname} ({base_t.row + 1}-{base_t.col + 1})"
            used_names.add(tname.lower())
            pool = pa_facs if base_t.controlling_pole == "pole_a" else pb_facs
            ctrl_fac = pool[idx % len(pool)]
            territories.append(
                base_t.model_copy(
                    update={
                        "territory_id": f"t_{base_t.row}_{base_t.col}_{_slugify(tname)[:18]}",
                        "name": tname,
                        "controlling_faction_id": ctrl_fac.faction_id,
                        "biome": str(rt.get("biome", base_t.biome))[:80] if rt else base_t.biome,
                        "architecture_style": str(rt.get("architecture_style", base_t.architecture_style))[:160]
                        if rt
                        else base_t.architecture_style,
                    }
                )
            )

        return MacroGenesisResult(
            seed=seed,
            founding_phrase=founding_phrase.strip(),
            hyperparams_hash=base.hyperparams_hash,
            poles=poles,
            factions=factions,
            territories=territories,
            llm_calls_used=1,
        )
