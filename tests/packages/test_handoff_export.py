"""Tests unitaires EXO-01.3 — Handoff universel `audits/LATEST_HANDOFF.md` (<= 150 Ko) & `RUN_WORKSPACE.bat`."""

from __future__ import annotations

import json
from pathlib import Path

from packages.audit_harness.md_exporter import (
    UNIVERSAL_HANDOFF_MAX_BYTES,
    export_universal_handoff,
    validate_markdown_tables,
)


def _write_mock_campaign(base: Path, slug: str, name: str, audit_kind: str, extra: dict | None = None) -> None:
    cdir = base / slug / name
    cdir.mkdir(parents=True, exist_ok=True)
    (cdir / "profile.yaml").write_text(
        f"audit_id: {name}\nversion: v2.1.0-unified-cognition\naudit_kind: {audit_kind}\nembedder_mode: bge_m3\ncpu_only: true\n",
        encoding="utf-8",
    )
    summary = {
        "audit_id": name,
        "audit_kind": audit_kind,
        "determinism_sha256": "abc123def4567890",
        "campaign_health": {
            "total_runs": 16,
            "passed_runs": 16,
            "flagged_runs": 0,
            "mechanical_flag_rate": 0.0,
            "seam_runs": 8,
            "seam_run_rate": 0.5,
            "unique_seeds": [101, 202],
            "probes": ["exocortex_topology_probe" if audit_kind == "exocortex_topology" else "update_delta_shock"],
            "label_counts": {},
            "lhs_runs": 0,
        },
        "hyperparams_ofat": {},
        "pairwise_2d": {},
        "ablations": {},
        "probe_health": {},
        "numeric_anomalies": [],
    }
    if extra:
        summary.update(extra)
    (cdir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


def test_universal_handoff_export_covers_both_apps_under_150kb_and_zero_table_violations(tmp_path: Path) -> None:
    """`export_universal_handoff` couvre `rpg_engine` et `exocortex`, reste <= 150 Ko et passe `validate_markdown_tables`."""
    arch_v2 = tmp_path / "roadmap" / "audit" / "v2"
    _write_mock_campaign(
        arch_v2,
        "sprint_2_bivalence_psychologie",
        "20261201_v21_sprint2_psy_audit_bge_m3",
        "cognitive_probes",
    )
    _write_mock_campaign(
        arch_v2,
        "sprint_3_exocortex_compiler",
        "20261201_v21_sprint3_exocortex_audit_bge_m3",
        "exocortex_topology",
        extra={
            "exocortex_macro_health": {
                "context_compiler": {
                    "runs": 8,
                    "hidden_contradiction_detection_rate": 1.0,
                    "seam_hold_rate": 1.0,
                    "hot_dissonance_rate": 1.0,
                    "mean_latency_ms": 1.2,
                    "max_latency_ms": 3.4,
                    "zero_technical_leak_rate": 1.0,
                },
                "flat_rag_baseline": {
                    "runs": 8,
                    "hidden_contradiction_detection_rate": 0.0,
                    "seam_hold_rate": 0.0,
                    "hot_dissonance_rate": 0.0,
                    "mean_latency_ms": 0.5,
                    "max_latency_ms": 1.0,
                    "zero_technical_leak_rate": 1.0,
                },
                "contradiction_recall_gain": 1.0,
                "reference_sha256": "abc123def4567890",
            }
        },
    )

    out_path = export_universal_handoff(
        repo_root=tmp_path,
        version="v2",
        archive_root="roadmap/audit",
        runs_root="audits/runs",
    )
    assert out_path == (tmp_path / "audits" / "LATEST_HANDOFF.md").resolve()
    assert out_path.exists()
    raw = out_path.read_text(encoding="utf-8")
    assert len(raw.encode("utf-8")) <= UNIVERSAL_HANDOFF_MAX_BYTES
    assert "rpg_engine" in raw
    assert "exocortex" in raw
    assert "ContextCompiler" in raw
    assert validate_markdown_tables(raw) == []

    # Vérifie la troncature sécurisée lorsque max_bytes est très contraint
    tiny_out = export_universal_handoff(
        repo_root=tmp_path,
        output_path=tmp_path / "audits" / "TINY_HANDOFF.md",
        version="v2",
        archive_root="roadmap/audit",
        runs_root="audits/runs",
        max_bytes=1024,
    )
    assert len(tiny_out.read_bytes()) <= 1024


def test_run_workspace_bat_and_ps1_bom_present() -> None:
    """Vérifie la présence de `RUN_WORKSPACE.bat` et l'encodage UTF-8 BOM de `scripts/run_v2.ps1`."""
    bat = Path("RUN_WORKSPACE.bat")
    assert bat.exists()
    text = bat.read_text(encoding="utf-8")
    assert "audit-v21-s3" in text
    assert "handoff" in text
    assert "exocortex" in text
    assert Path("scripts/run_v2.ps1").read_bytes().startswith(b"\xef\xbb\xbf")
