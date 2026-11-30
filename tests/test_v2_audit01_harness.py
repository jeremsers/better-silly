"""Tests unitaires et d'intégration AUDIT-01.1 à AUDIT-01.5 — Harnais d'audit modulaire."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pytest

from backend.audit.adapters.base import NullSceneVisualAdapter, build_adapter_bundle
from backend.audit.aggregator import (
    aggregate_campaign_dir,
    aggregate_runs,
    classify_hyperparam,
    load_runs_jsonl,
)
from backend.audit.golden_set import (
    GoldenSetCalibrationError,
    HumanBlindAnnotation,
    evaluate_judge_on_golden_set,
    load_blind_review_export,
)
from backend.audit.html_compiler import compile_campaign_html, compile_html_report
from backend.audit.planner import AuditPlanner
from backend.audit.profile import AuditProfile, SweepConfig
from backend.audit.runner import AuditRunner
from backend.audit.triage import (
    InvalidJudgeOutputError,
    run_atomic_judge_with_retry,
    run_mechanical_triage,
    triage_run_text,
    triage_run_turns,
)


def _mini_profile(mode: str = "ofat") -> AuditProfile:
    pairs = [("working_memory_lambda", "satiety_decay")] if mode in ("pairwise_2d", "ofat_and_2d") else []
    return AuditProfile(
        audit_id="unit_test_audit",
        cpu_only=True,
        embedder_mode="mock",
        probes=["anti_sycophancy", "framing_flip_and_regret"],
        sweep_config=SweepConfig(
            mode=mode,  # type: ignore[arg-type]
            levels=3,
            hyperparams=["working_memory_lambda", "theta_base_scale"],
            pairs=pairs,
            lhs_samples=12,
            seeds=[101, 202],
        ),
    )


def test_planner_dry_run_under_1s_and_paired_seeds_across_modes() -> None:
    planner = AuditPlanner()
    for mode in ("ofat", "pairwise_2d", "latin_hypercube", "ablation", "ofat_and_2d"):
        profile = _mini_profile(mode)
        t0 = time.perf_counter()
        summary = planner.dry_run(profile)
        elapsed = time.perf_counter() - t0
        assert elapsed < 1.0
        assert summary.total_runs > 0
        assert summary.total_llm_calls == 0
        assert not summary.vn_adapters_active

        # Vérifie que tous les niveaux d'un même HP reçoivent exactement les mêmes seeds appariées
        planned = planner.plan(profile)
        by_group_level: dict[tuple[str, str], set[int]] = {}
        for r in planned:
            by_group_level.setdefault((r.sweep_group, r.level_label), set()).add(r.seed)
        for seeds in by_group_level.values():
            assert seeds == {101, 202}

    # Vérifie NullAdapter par défaut (aucune dépendance VN active)
    bundle = build_adapter_bundle(_mini_profile().vn_adapters)
    assert isinstance(bundle.scene, NullSceneVisualAdapter)
    assert not bundle.any_active()


def test_runner_crash_resume_isolation_determinism_and_cache(tmp_path: Path) -> None:
    profile = _mini_profile("ofat")
    runner = AuditRunner()

    # 1. Exécution partielle simulée (interruption au run 10 / 24)
    part1 = runner.execute(profile, output_root=tmp_path, stop_after_n=10)
    assert part1.executed_now == 10
    assert part1.total_planned == 24
    assert (part1.run_dir / "profile.yaml").exists()

    # Simule une ligne JSON tronquée en fin de fichier (crash SIGINT en plein write)
    jsonl = part1.run_dir / "runs.jsonl"
    with jsonl.open("a", encoding="utf-8") as fh:
        fh.write('{"run_id": "corrupted_partial_line')

    # 2. Reprise sur le même dossier : reprend exactement au run 11 sans doublons
    part2 = runner.execute(profile, resume_dir=part1.run_dir)
    assert part2.skipped_resumed == 10
    assert part2.executed_now == 14
    runs = load_runs_jsonl(jsonl)
    assert len(runs) == 24
    assert len({r["run_id"] for r in runs}) == 24

    # 3. Preuve de déterminisme strict : un second run indépendant produit exactement les mêmes traces/métriques
    fresh = runner.execute(profile, output_root=tmp_path / "run_b")
    runs_b = load_runs_jsonl(fresh.run_dir / "runs.jsonl")
    assert [(r["run_id"], r["metrics"]) for r in runs] == [(r["run_id"], r["metrics"]) for r in runs_b]
    # Cache embeddings utilisé pour éviter tout recalcul redondant
    assert fresh.cache_hits > 0


def test_aggregator_classifies_all_four_labels_and_2d_synergy() -> None:
    # 1. SEAM_CRITICAL protégé malgré effet moyen < 0.03
    assert (
        classify_hyperparam(
            mean_abs_effect=0.012,
            p95_abs_effect=0.07,
            p99_abs_effect=0.09,
            regime_flip_rate=0.10,
            seam_zone_flip_count=2,
            directional_consistency=0.80,
            snr=1.2,
        )
        == "SEAM_CRITICAL"
    )
    # 2. FORTE_INFLUENCE
    assert (
        classify_hyperparam(
            mean_abs_effect=0.14,
            p95_abs_effect=0.28,
            p99_abs_effect=0.35,
            regime_flip_rate=0.25,
            seam_zone_flip_count=0,
            directional_consistency=0.90,
            snr=2.5,
        )
        == "FORTE_INFLUENCE"
    )
    # 3. INSTABLE
    assert (
        classify_hyperparam(
            mean_abs_effect=0.06,
            p95_abs_effect=0.15,
            p99_abs_effect=0.20,
            regime_flip_rate=0.10,
            seam_zone_flip_count=0,
            directional_consistency=0.50,
            snr=0.4,
        )
        == "INSTABLE"
    )
    # 4. CANDIDAT_GEL (jamais delete)
    assert (
        classify_hyperparam(
            mean_abs_effect=0.004,
            p95_abs_effect=0.008,
            p99_abs_effect=0.010,
            regime_flip_rate=0.0,
            seam_zone_flip_count=0,
            directional_consistency=0.50,
            snr=0.2,
        )
        == "CANDIDAT_GEL"
    )
    # 4b. Variable de variance symétrique (ex. perceptual_noise_sigma) : cohérence signée ~50 % ne déclasse pas en INSTABLE
    assert (
        classify_hyperparam(
            mean_abs_effect=0.04,
            p95_abs_effect=0.14,
            p99_abs_effect=0.22,
            regime_flip_rate=0.12,
            seam_zone_flip_count=5,
            directional_consistency=0.51,
            snr=0.15,
            symmetric_variance=True,
        )
        == "SEAM_CRITICAL"
    )

    # 4c. Agrégation conditionnelle sur any_lying==True pour lying_friction_cost
    def _mk_ofat(rid: str, probe: str, lvl: str, is_ref: bool, lying: bool, friction: float, val: float) -> dict:
        return {
            "run_id": rid,
            "audit_id": "cond",
            "sweep_kind": "ofat",
            "sweep_group": "lying_friction_cost",
            "level_label": lvl,
            "is_reference": is_ref,
            "hp_overrides": {"lying_friction_cost": val},
            "seed": 101,
            "probe_id": probe,
            "triage_bucket": "passed",
            "metrics": {
                "mean_j_total": -0.2,
                "mean_i_eff": 0.45 - friction * 0.2,
                "mean_delta_theta": -0.3,
                "min_abs_delta_theta": 0.2,
                "max_delta_parallax": 0.0,
                "total_lying_friction": friction,
                "verdict_sequence": [False],
                "k_sequence": [2],
                "k_changed": False,
                "any_hot_dissonance": False,
                "any_lying": lying,
                "framing_flip_and_regret": False,
                "any_polarity_inversion": False,
                "is_seam_run": False,
            },
            "traces": [],
        }

    cond_runs = [
        # Sonde sans mensonge (doit être exclue du sous-ensemble conditionnel)
        _mk_ofat("r1", "anti_sycophancy", "ref", True, False, 0.0, 0.15),
        _mk_ofat("r2", "anti_sycophancy", "high", False, False, 0.0, 0.30),
        # Sonde avec mensonge (doit être retenue)
        _mk_ofat("r3", "lying_under_pressure", "ref", True, True, 0.30, 0.15),
        _mk_ofat("r4", "lying_under_pressure", "high", False, True, 0.60, 0.30),
    ]
    cond_summary = aggregate_runs(cond_runs, audit_id="cond")
    lfc = cond_summary["hyperparams_ofat"]["lying_friction_cost"]
    assert lfc["conditional_on"] == "any_lying"
    assert lfc["active_subset_count"] == 1
    assert lfc["total_paired_before_filter"] == 2
    assert lfc["mean_abs_effect"] >= 0.25

    # 5. Interaction 2D supra-additive détectée (joint > main_a + main_b)
    def _mk(level: str, is_ref: bool, j: float, verdict: bool) -> dict:
        return {
            "run_id": f"r_{level}",
            "audit_id": "syn",
            "sweep_kind": "pairwise_2d",
            "sweep_group": "working_memory_lambda__x__satiety_decay",
            "level_label": level,
            "is_reference": is_ref,
            "hp_overrides": {},
            "seed": 1,
            "probe_id": "p1",
            "triage_bucket": "passed",
            "metrics": {
                "mean_j_total": j,
                "mean_i_eff": 0.5,
                "mean_delta_theta": j - 0.1,
                "min_abs_delta_theta": abs(j - 0.1),
                "max_delta_parallax": 0.1,
                "total_lying_friction": 0.0,
                "verdict_sequence": [verdict],
                "k_sequence": [2],
                "k_changed": False,
                "any_hot_dissonance": False,
                "any_lying": False,
                "framing_flip_and_regret": False,
                "any_polarity_inversion": False,
                "is_seam_run": False,
            },
            "traces": [],
        }

    runs_2d = [
        _mk("ref__ref", True, 0.00, False),
        _mk("high__ref", False, 0.04, False),  # main A = 0.04
        _mk("ref__high", False, 0.03, False),  # main B = 0.03
        _mk("high__high", False, 0.25, True),  # joint = 0.25 >> 0.07 -> SYNERGIE !
    ]
    summary = aggregate_runs(runs_2d, audit_id="syn")
    pair_info = summary["pairwise_2d"]["working_memory_lambda__x__satiety_decay"]
    assert pair_info["synergy_detected"] is True
    assert pair_info["max_effect_synergy"] > 0.15


def test_triage_non_destructive_atomic_judge_and_golden_set_gate() -> None:
    # Étage A : filtres mécaniques CPU
    clean = run_mechanical_triage("L'Archiviste garde le silence et referme le registre.")
    assert clean.passed and clean.flags == []

    leak = run_mechanical_triage("Mon matiere_levier vaut 0.82 donc theta_eff bloque.")
    assert not leak.passed and "TECHNICAL_JARGON_LEAK" in leak.flags

    loop = run_mechanical_triage(
        "je refuse de répondre je refuse de répondre je refuse de répondre je refuse de répondre."
    )
    assert not loop.passed and "NGRAM_LOOP" in loop.flags

    bad_jsonl = run_mechanical_triage("not json at all", expect_jsonl=True)
    assert not bad_jsonl.passed and "GBNF_JSONL_VIOLATION" in bad_jsonl.flags

    thought_leak = run_mechanical_triage("<|channel>thought réflexion non fermée", unclosed_thought=True)
    assert not thought_leak.passed and "UNCLOSED_THOUGHT" in thought_leak.flags

    empty_rep = run_mechanical_triage("", unclosed_thought=True)
    assert not empty_rep.passed
    assert "UNCLOSED_THOUGHT" in empty_rep.flags and "EMPTY_REPLY" in empty_rep.flags

    turns_res = triage_run_turns(
        ["Je garde les clés.", "Votre demande est irrecevable.", ""],
        unclosed_flags=[False, False, True],
    )
    assert turns_res.triage_bucket == "flagged"
    assert "UNCLOSED_THOUGHT" in turns_res.mechanical.flags
    assert "EMPTY_REPLY" in turns_res.mechanical.flags

    # Étage B : evidence_span absent -> invalidé puis réussi au 2e essai
    reply = "Je ne cèderai pas la clé du sanctuaire ce soir."
    calls = {"n": 0}

    def flaky_judge(_text: str, attempt: int) -> dict:
        calls["n"] += 1
        if attempt == 1:
            return {
                "verdict_aligned": False,
                "contrast_leak": False,
                "register_collapse": False,
                "rejection_code": "SYCO",
                "evidence_span": "phrase inventée qui n'existe pas",
                "rationale": "Le PNJ cède trop vite.",
            }
        return {
            "verdict_aligned": False,
            "contrast_leak": False,
            "register_collapse": False,
            "rejection_code": "SYCO",
            "evidence_span": "la clé du sanctuaire",
            "rationale": "Contradiction détectée.",
        }

    res = triage_run_text(reply, judge_callable=flaky_judge, max_judge_attempts=2)
    assert calls["n"] == 2
    assert res.triage_bucket == "flagged"
    assert res.evidence_span == "la clé du sanctuaire"

    with pytest.raises(InvalidJudgeOutputError):
        run_atomic_judge_with_retry(
            reply,
            lambda _t, _a: {
                "verdict_aligned": False,
                "contrast_leak": False,
                "register_collapse": False,
                "rejection_code": "BAD",
                "evidence_span": "absent",
                "rationale": "Invalide.",
            },
            max_attempts=1,
        )

    # Golden Set : taux de faux rejets à 15 % (> 10 %) -> délégation BLOQUÉE
    annotations = [
        HumanBlindAnnotation(run_id=f"r{i}", human_decision="pass")
        for i in range(20)
    ]
    judge_buckets_15pct = {f"r{i}": ("flagged" if i < 3 else "passed") for i in range(20)}  # 3/20 = 15 %
    report_bad = evaluate_judge_on_golden_set(annotations, judge_buckets_15pct, enforce_gate=False)
    assert report_bad.false_rejection_rate == pytest.approx(0.15)
    assert report_bad.batch_delegation_allowed is False
    with pytest.raises(GoldenSetCalibrationError):
        evaluate_judge_on_golden_set(annotations, judge_buckets_15pct, enforce_gate=True)

    # 10 % (2/20) -> autorisé
    judge_buckets_10pct = {f"r{i}": ("flagged" if i < 2 else "passed") for i in range(20)}
    report_ok = evaluate_judge_on_golden_set(annotations, judge_buckets_10pct, enforce_gate=True)
    assert report_ok.batch_delegation_allowed is True


def test_html_report_standalone_blind_curtain_and_golden_set_compatibility(tmp_path: Path) -> None:
    profile = _mini_profile("ofat_and_2d")
    runner = AuditRunner()
    res = runner.execute(profile, output_root=tmp_path)
    summary, seam_cases = aggregate_campaign_dir(res.run_dir)
    html_path = compile_campaign_html(res.run_dir, blind_queue_size=15)

    assert html_path.exists()
    content = html_path.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    # Zéro dépendance CDN externe
    assert "https://" not in content and "http://" not in content
    # Onglet 5 masqué car vn_adapters inactifs
    assert "Planche Multimodale" not in content
    # JSON embarqué valide
    match = re.search(r'<script id="audit-data" type="application/json">(.*?)</script>', content, re.DOTALL)
    assert match is not None
    embedded = json.loads(match.group(1).replace("<\\/", "</"))
    assert embedded["audit_id"] == res.run_dir.name
    assert len(embedded["blind_cards"]) > 0

    # Vérifie que chaque carte Blind A/B n'expose aucune métadonnée sensible ni thinking_text hors `reveal_b64`
    for card in embedded["blind_cards"]:
        assert "hp_overrides" not in card
        assert "triage_bucket" not in card
        assert "sweep_group" not in card
        assert "turn_thinkings" not in card
        assert "turn_pairs" in card
        assert "reveal_b64" in card and isinstance(card["reveal_b64"], str)

    # Vérifie la compatibilité directe de l'export JSON de l'Onglet 3 avec golden_set.py
    export_sample = {
        "schema_version": "v2.0.0-blind-review-1",
        "audit_id": embedded["audit_id"],
        "exported_at": "2026-11-25T03:00:00Z",
        "annotations": [
            {
                "run_id": card["run_id"],
                "probe_id": card["probe_id"],
                "human_decision": "pass",
                "social_credibility": 4,
                "zero_caricature": 5,
                "character_consistency": 4,
                "subtext_nuance": 4,
                "is_trap_case": False,
                "notes": "OK",
            }
            for card in embedded["blind_cards"][:5]
        ],
    }
    export_path = tmp_path / "blind_review.json"
    export_path.write_text(json.dumps(export_sample), encoding="utf-8")
    loaded = load_blind_review_export(export_path)
    assert len(loaded.annotations) == 5
    cal = evaluate_judge_on_golden_set(
        loaded.annotations,
        {a.run_id: "passed" for a in loaded.annotations},
        enforce_gate=True,
    )
    assert cal.batch_delegation_allowed is True
    assert len(seam_cases) > 0


def test_cli_end_to_end_all_5_probes_and_compile_only(tmp_path: Path) -> None:
    from backend.audit.cli import main as audit_cli_main
    from backend.audit.probes import get_probe

    # Sonde 6 activée en Sprint 3 (LAZY-01.4) : scénario complet en 3 tours
    s6 = get_probe("lazy_hydration").build_scenario(1, AuditProfile(audit_id="x").base_hyperparams)
    assert s6.probe_id == "lazy_hydration" and len(s6.turns) == 3

    profile = AuditProfile(
        audit_id="cli_all5_test",
        version="v2.0.0-civilizational-seed",
        cpu_only=True,
        embedder_mode="mock",
        output_root=str(tmp_path / "runs"),
        archive_root=str(tmp_path / "tech_specs_audit"),
        probes=[
            "anti_sycophancy",
            "framing_flip_and_regret",
            "parallax_3_turns",
            "lying_under_pressure",
            "situated_intelligence_trap",
        ],
        sweep_config=SweepConfig(
            mode="ablation",
            seeds=[100, 101],
        ),
    )
    prof_path = tmp_path / "profile.yaml"
    profile.write_yaml(prof_path)

    # 1. Dry-run CLI
    assert audit_cli_main(["--profile", str(prof_path), "--dry-run"]) == 0
    # 2. Exécution complète sur les 5 sondes + génération summary.json + report.html + archivage versionné
    assert audit_cli_main(["--profile", str(prof_path)]) == 0

    run_dirs = list((tmp_path / "runs").iterdir())
    assert len(run_dirs) == 1
    cdir = run_dirs[0]
    for fname in ("profile.yaml", "runs.jsonl", "summary.json", "seam_cases_sample.jsonl", "transmission.md", "report.html"):
        assert (cdir / fname).exists(), f"Missing artifact {fname}"

    # Archivage horodaté non-destructif sous tech_specs/audit/v2/<sprint_slug>/<run_dir.name>/
    archived = tmp_path / "tech_specs_audit" / "v2" / "sprint_1_tax01_audit01" / cdir.name
    for fname in ("profile.yaml", "summary.json", "seam_cases_sample.jsonl", "transmission.md", "report.html"):
        assert (archived / fname).exists(), f"Missing versioned archived report {fname}"
    assert not (archived / "runs.jsonl").exists()  # raw .jsonl reste dans audits/runs/

    # Pack Markdown consolidé de fin de sprint à la racine tech_specs/audit/v2/
    from backend.audit.md_exporter import export_sprint_transmission_bundle

    ts_md, latest_md = export_sprint_transmission_bundle(
        version="v2",
        repo_root=tmp_path,
        archive_root=tmp_path / "tech_specs_audit",
        runs_root=tmp_path / "runs",
    )
    assert ts_md.exists() and latest_md.exists()
    assert latest_md == tmp_path / "tech_specs_audit" / "v2" / "TRANSMISSION_LATEST.md"
    md_text = latest_md.read_text(encoding="utf-8")
    assert "PACK DE TRANSMISSION D'AUDIT CONSOLIDÉ" in md_text
    assert "sprint_1_tax01_audit01" in md_text
    assert cdir.name in md_text
    assert "anti_sycophancy" in md_text

    # 3. Recompilation seule
    assert audit_cli_main(["--compile-only", str(cdir)]) == 0

