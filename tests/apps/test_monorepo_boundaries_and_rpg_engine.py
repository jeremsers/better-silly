"""Tests `MONO-01.2` — Garde-fou AST `scripts/check_boundaries.py` & application `apps/rpg_engine` (0 Mo VRAM)."""

from __future__ import annotations

from pathlib import Path

from apps.rpg_engine import RPG_DATA_DIR, default_rpg_data_paths, register_rpg_audit_executors
from apps.rpg_engine.civilization.macro_genesis import MacroGenesisGenerator
from apps.rpg_engine.civilization.silent_simulator import SilentCivilizationSimulator
from backend.database import SCHEMA_VERSION
from packages.audit_harness.runner import get_registered_audit_executor
from packages.schemas import SimulationHyperparams
from scripts.check_boundaries import check_monorepo_boundaries


def test_monorepo_boundaries_pass_on_real_repository() -> None:
    violations = check_monorepo_boundaries(Path("."))
    assert violations == [], f"Boundary violations found: {[v.format() for v in violations]}"


def test_monorepo_boundaries_immediately_fail_on_forbidden_imports(tmp_path: Path) -> None:
    # 1. packages/ -> apps/ interdit
    bad_pkg = tmp_path / "packages" / "cognitive_core" / "illegal.py"
    bad_pkg.parent.mkdir(parents=True)
    bad_pkg.write_text("from apps.rpg_engine.civilization import models\n", encoding="utf-8")

    # 2. apps/exocortex <-> apps/rpg_engine interdit
    bad_app1 = tmp_path / "apps" / "rpg_engine" / "cross.py"
    bad_app1.parent.mkdir(parents=True)
    bad_app1.write_text("import apps.exocortex.distiller\n", encoding="utf-8")

    bad_app2 = tmp_path / "apps" / "exocortex" / "cross.py"
    bad_app2.parent.mkdir(parents=True)
    bad_app2.write_text("from apps.rpg_engine.forge import location_seeder\n", encoding="utf-8")

    # 3. packages/schemas -> packages/cognitive_core interdit (sens inverse de la flèche)
    bad_schema = tmp_path / "packages" / "schemas" / "reverse.py"
    bad_schema.parent.mkdir(parents=True)
    bad_schema.write_text("from packages.cognitive_core import solver\n", encoding="utf-8")

    violations = check_monorepo_boundaries(tmp_path)
    rules = {v.rule for v in violations}
    assert "NO_PACKAGES_TO_APPS" in rules
    assert "NO_CROSS_APP_IMPORT(rpg_engine->exocortex)" in rules
    assert "NO_CROSS_APP_IMPORT(exocortex->rpg_engine)" in rules
    assert "DISALLOWED_PACKAGE_DEP(schemas->cognitive_core)" in rules


def test_apps_rpg_engine_data_isolation_schema_v4_and_civ_executor() -> None:
    assert SCHEMA_VERSION == 4
    assert RPG_DATA_DIR == Path("data/rpg")
    paths = default_rpg_data_paths()
    assert paths["database_path"] == Path("data/rpg/orchestrator.sqlite")
    assert paths["lancedb_path"] == Path("data/rpg/lancedb")

    register_rpg_audit_executors()
    assert get_registered_audit_executor("civ_simulation") is not None

    hp = SimulationHyperparams()
    macro = MacroGenesisGenerator().generate_cpu("L'Empire contre le Conclave", seed=42, hp=hp)
    sim = SilentCivilizationSimulator().simulate(macro, hp=hp, population_size=24, seed=42)
    assert sim.metrics["mean_grid_entropy"] >= 0.55
