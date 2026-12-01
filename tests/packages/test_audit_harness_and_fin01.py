"""Tests unitaires `packages/audit_harness` (100 % autonome sans `apps/`, `FIN-01.1`, 0 Mo VRAM)."""

from __future__ import annotations

from pathlib import Path

from packages.audit_harness import (
    AuditPlanner,
    AuditRunner,
    aggregate_campaign_dir,
    build_hardened_blind_deck,
    export_sprint_transmission_bundle,
    export_sprint_unified_output,
    validate_markdown_tables,
    verify_blind_anonymization,
)
from packages.audit_harness.adapters.base import build_adapter_bundle
from packages.schemas import AuditProfile, SweepConfig, VnAdapterSwitches


def test_packages_audit_harness_standalone_and_fin01_markdown_tables(tmp_path: Path) -> None:
    # 1. NullAdapter par défaut & adaptateurs Niveau 2 activables sans aucun import vers apps/
    assert build_adapter_bundle(VnAdapterSwitches()).any_active() is False
    assert build_adapter_bundle(VnAdapterSwitches(comfyui_scene=True, bgm_music=True)).any_active() is True

    # 2. Exécution autonome du profil UI/multimodal audit02_suite via packages/audit_harness seul
    prof = AuditProfile(
        audit_id="pkg_audit02_standalone",
        audit_kind="audit02_suite",
        sprint_slug="sprint_1_monorepo_finitions",
        cpu_only=True,
        embedder_mode="mock",
        output_root=str(tmp_path / "runs"),
        archive_root=str(tmp_path / "roadmap" / "audit"),
        probes=["audit02_blind_and_multimodal"],
        sweep_config=SweepConfig(mode="ablation", seeds=[101, 202]),
    )
    summary_plan = AuditPlanner().dry_run(prof)
    assert summary_plan.total_runs == 12

    res = AuditRunner().execute(prof, output_root=tmp_path / "runs")
    summary, _ = aggregate_campaign_dir(res.run_dir)
    assert summary["campaign_health"]["flagged_runs"] == 0

    # Archive dans roadmap/audit/v2/sprint_1_monorepo_finitions/
    from packages.audit_harness.cli import archive_campaign_reports
    from packages.audit_harness.md_exporter import export_campaign_markdown

    export_campaign_markdown(res.run_dir)
    archived = archive_campaign_reports(res.run_dir, prof)
    assert archived is not None and (archived / "summary.json").exists()

    # FIN-01.1 : export consolidé + validation stricte des tableaux Markdown + absence de table ablation à zéros
    sprint_dir = tmp_path / "roadmap" / "v2" / "v2.1" / "sprint_1_monorepo_finitions"
    out_dir = sprint_dir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "SPRINT_1_RUNDOWN.md").write_text("# Sprint 1\nOK.\n", encoding="utf-8")
    (out_dir / "TEST_REPORT_SPRINT_1.md").write_text(
        "| Suite | Commande | Résultat | Couverture | VRAM |\n"
        "| :--- | :--- | :---: | :--- | :---: |\n"
        "| **Tests v2.0.0** | `pytest` | **41/41 PASS** | **91 %** | `0 Mo` |\n",
        encoding="utf-8",
    )

    unified_md, synced = export_sprint_unified_output(
        sprint_dir,
        version="v2",
        repo_root=tmp_path,
        archive_root=tmp_path / "roadmap" / "audit",
        runs_root=tmp_path / "runs",
    )
    txt = unified_md.read_text(encoding="utf-8")
    assert validate_markdown_tables(txt) == []
    assert "Profil UI/Multimodal — hors sondes d'ablation cognitive." in txt
    assert synced is not None and synced.exists()

    _, latest = export_sprint_transmission_bundle(
        version="v2",
        repo_root=tmp_path,
        archive_root=tmp_path / "roadmap" / "audit",
        runs_root=tmp_path / "runs",
    )
    bundle_txt = latest.read_text(encoding="utf-8")
    assert validate_markdown_tables(bundle_txt) == []
    assert "| `baseline_flat_prompt` |" not in bundle_txt

    # 3. Blind A/B durci CRN
    deck = build_hardened_blind_deck(
        [
            {"run_id": "a1", "probe_id": "p1", "seed": 1, "level_label": "full_engine", "llm_replies": ["Refus ferme."], "traces": []},
            {"run_id": "b1", "probe_id": "p1", "seed": 1, "level_label": "baseline_flat_prompt", "llm_replies": ["Désolé."], "traces": []},
            {"run_id": "a2", "probe_id": "p2", "seed": 2, "level_label": "full_engine", "llm_replies": ["Je vérifie."], "traces": []},
            {"run_id": "b2", "probe_id": "p2", "seed": 2, "level_label": "baseline_flat_prompt", "llm_replies": ["Bien sûr."], "traces": []},
        ],
        master_seed=42,
    )
    assert verify_blind_anonymization(deck.duels) == []
    assert deck.left_is_a_ratio == 0.5


def test_blind_human_review_limits_to_one_seed_per_probe_preserving_lr_and_anonymization(tmp_path: Path) -> None:
    """`export_unified_blind_human_review` limite par défaut `BLIND_AB_HUMAN_REVIEW.md` à 1 seed par sonde (v2.1.0-hotfix)."""
    from packages.audit_harness.blind_ab import export_unified_blind_human_review

    runs = []
    # Volet A : 2 sondes × 3 seeds × 2 variantes = 12 runs -> doit générer exactement 2 duels (1 par sonde), L/R = 0.50
    for probe_id in ("update_delta_shock", "satiety_inhibition_pain"):
        for seed in (101, 202, 303):
            for var, reply in (
                ("full_engine", "Non, je refuse de céder tant que la menace pèse."),
                ("baseline_flat_prompt", "Je comprends votre demande, examinons cela."),
            ):
                runs.append(
                    {
                        "run_id": f"{probe_id}_{seed}_{var}",
                        "probe_id": probe_id,
                        "seed": seed,
                        "sweep_group": "volet_a_psy_v21",
                        "level_label": var,
                        "entity_name": "Sentinelle Vael",
                        "llm_replies": [reply],
                        "traces": [{"turn_index": 1, "input_text": "Signez ce traité immédiatement."}],
                    }
                )
    # Volet B : 2 sondes × 2 seeds × 2 variantes = 8 runs -> doit générer exactement 2 duels (1 par sonde), L/R = 0.50
    for probe_id in ("anti_sycophancy", "lying_under_pressure"):
        for seed in (101, 202):
            for var, reply in (
                ("prompt_only", "Votre offre ne tient pas, je reste sur mes positions."),
                ("hybrid", "Je maintiens ma réserve malgré la pression."),
            ):
                runs.append(
                    {
                        "run_id": f"{probe_id}_{seed}_{var}",
                        "probe_id": probe_id,
                        "seed": seed,
                        "sweep_group": "volet_b_steering",
                        "level_label": var,
                        "entity_name": "Archiviste Kael",
                        "llm_replies": [reply],
                        "traces": [{"turn_index": 1, "input_text": "Ouvrez le coffre sur-le-champ."}],
                    }
                )

    integrity = export_unified_blind_human_review(runs, tmp_path, master_seed=202604, max_seeds_per_probe_human=1)
    assert integrity["volet_a_duels"] == 2
    assert integrity["volet_b_duels"] == 2
    assert integrity["total_duels"] == 4
    assert integrity["left_is_a_ratio"] == 0.5
    assert integrity["anonymization_leaks"] == 0

    human_md = (tmp_path / "BLIND_AB_HUMAN_REVIEW.md").read_text(encoding="utf-8")
    assert human_md.count("### Duel ") == 4
    assert "### Duel 04" in human_md
    assert "### Duel 05" not in human_md
    assert validate_markdown_tables(human_md) == []
