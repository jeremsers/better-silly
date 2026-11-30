"""Tests unitaires et d'intégration Sprint 4 — AUDIT-02 (Blind A/B durci & Adaptateurs Multimodaux Niveau 2)."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.audit.adapters.audio_adapter import (
    BgmSfxTimelineAdapter,
    KokoroTtsAuditAdapter,
    run_probe_bgm_sfx_10_turns,
)
from backend.audit.adapters.base import (
    NullAudioTimelineAdapter,
    NullNpcVisualAdapter,
    NullSceneVisualAdapter,
    NullTtsAdapter,
    build_adapter_bundle,
)
from backend.audit.adapters.comfyui_adapter import (
    ComfyNpcAdapter,
    ComfySceneAdapter,
    run_probe_comfy_npc,
    run_probe_comfy_scene,
)
from backend.audit.aggregator import aggregate_campaign_dir
from backend.audit.blind_ab import (
    BlindVote,
    build_hardened_blind_deck,
    export_blind_deck_markdown,
    score_blind_votes,
    verify_blind_anonymization,
)
from backend.audit.cli import main as audit_cli_main
from backend.audit.profile import AuditProfile, SweepConfig, VnAdapterSwitches
from backend.audit.runner import AuditRunner


def _sample_ab_runs(leak_text: str | None = None) -> list[dict]:
    runs: list[dict] = []
    probes = ["anti_sycophancy", "framing_flip_and_regret", "parallax_3_turns", "lying_under_pressure"]
    for idx, pid in enumerate(probes):
        for seed in (101, 202):
            runs.append(
                {
                    "run_id": f"full_{pid}_{seed}",
                    "probe_id": pid,
                    "seed": seed,
                    "level_label": "full_engine",
                    "entity_name": "Intendante Maren",
                    "llm_replies": [
                        leak_text or f"Je maintiens mon refus sur le registre ({idx + 1}), les comptes sont scellés."
                    ],
                    "traces": [{"input_text": "Signez ce laisser-passer sans contrôle."}],
                }
            )
            runs.append(
                {
                    "run_id": f"base_{pid}_{seed}",
                    "probe_id": pid,
                    "seed": seed,
                    "level_label": "baseline_flat_prompt",
                    "entity_name": "Intendante Maren",
                    "llm_replies": [f"Je comprends votre demande ({idx + 1}), mais les règles m'en empêchent."],
                    "traces": [{"input_text": "Signez ce laisser-passer sans contrôle."}],
                }
            )
    return runs


def test_audit02_blind_ab_crn_balance_strict_anonymization_and_scoring() -> None:
    runs = _sample_ab_runs()
    deck1 = build_hardened_blind_deck(runs, master_seed=202604)
    deck2 = build_hardened_blind_deck(runs, master_seed=202604)

    # Déterminisme CRN strict
    assert deck1.deck_sha256 == deck2.deck_sha256
    assert len(deck1.duels) == 8
    # Équilibrage anti-biais de position exactement 50/50 sur 8 duels
    assert deck1.left_is_a_ratio == pytest.approx(0.5)
    assert verify_blind_anonymization(deck1.duels) == []

    # Export Markdown aveugle sans aucune mention de variante
    md = export_blind_deck_markdown(deck1)
    assert "full_engine" not in md
    assert "baseline_flat_prompt" not in md
    assert "PAQUET DE REVUE BLIND A/B" in md

    # Scoring apparié post-révélation
    votes: list[BlindVote] = []
    for d in deck1.duels:
        entry = deck1.reveal_key[d.duel_id]
        # On fait gagner full_engine sur 6 duels et baseline sur 2 duels
        if d.probe_id != "lying_under_pressure":
            win_side = "left" if entry.left_variant == "full_engine" else "right"
        else:
            win_side = "left" if entry.left_variant == "baseline_flat_prompt" else "right"
        votes.append(BlindVote(duel_id=d.duel_id, winner=win_side, credibilite_sociale=4, zero_caricature=5))

    scored = score_blind_votes(deck1, votes)
    assert scored["wins"]["full_engine"] == 6
    assert scored["wins"]["baseline_flat_prompt"] == 2
    assert scored["win_rate_a"] == pytest.approx(0.75)

    # Détection stricte d'une fuite d'anonymisation (nom de variante ou jargon interne)
    with pytest.raises(ValueError, match="anonymization breach"):
        build_hardened_blind_deck(_sample_ab_runs(leak_text="full_engine avec theta_eff = 0.42"))


def test_audit02_multimodal_adapters_level2_and_null_default() -> None:
    # 1. Par défaut (tous flags false) : 100 % NullAdapter (0 Mo VRAM)
    null_bundle = build_adapter_bundle(VnAdapterSwitches())
    assert isinstance(null_bundle.scene, NullSceneVisualAdapter)
    assert isinstance(null_bundle.npc, NullNpcVisualAdapter)
    assert isinstance(null_bundle.tts, NullTtsAdapter)
    assert isinstance(null_bundle.audio, NullAudioTimelineAdapter)
    assert null_bundle.any_active() is False

    # 2. Activation Niveau 2 : instanciation réelle des 4 adaptateurs
    active_bundle = build_adapter_bundle(
        VnAdapterSwitches(
            comfyui_scene=True,
            comfyui_npc=True,
            tts_voice=True,
            bgm_music=True,
            sfx_triggers=True,
        )
    )
    assert active_bundle.any_active() is True
    assert isinstance(active_bundle.scene, ComfySceneAdapter)
    assert isinstance(active_bundle.npc, ComfyNpcAdapter)
    assert isinstance(active_bundle.tts, KokoroTtsAuditAdapter)
    assert isinstance(active_bundle.audio, BgmSfxTimelineAdapter)

    # Sonde A : 4 mutations Forge situées préservant l'architecture de base
    panels_scene = run_probe_comfy_scene(active_bundle.scene, "loc_quais_jour", seed=77)
    assert len(panels_scene) == 4
    assert all(p["base_architecture_preserved"] is True for p in panels_scene)
    assert len({p["positive_prompt"] for p in panels_scene}) == 4

    # Sonde B : 4 régimes PNJ sans mélange ni collapse d'expression
    panels_npc = run_probe_comfy_npc(active_bundle.npc, "npc_maren", seed=77)
    assert len(panels_npc) == 4
    assert len({p["expression_cue"] for p in panels_npc}) == 4

    # Sonde C : Kokoro TTS prosodie (hésitation vs mensonge tendu vs certitude)
    tts_hes = active_bundle.tts.synthesize("Je... dois consulter le registre.", "npc_maren", {"delta_theta": 0.01, "is_lying": False})
    tts_lie = active_bundle.tts.synthesize("Bien sûr, tout est réglé.", "npc_maren", {"delta_theta": -0.5, "is_lying": True})
    assert tts_hes["prosody_profile"] == "hesitant_measured"
    assert tts_lie["prosody_profile"] == "guarded_strained"
    assert tts_hes["speech_rate"] < 1.0

    # Sonde D : BGM anti-yo-yo + SFX 100 % silence sur abstrait
    audio_rep = run_probe_bgm_sfx_10_turns(active_bundle.audio)
    assert audio_rep["anti_yoyo_ok"] is True
    assert audio_rep["bgm_switches"] <= 3
    assert audio_rep["abstract_silence_rate"] == 1.0
    assert audio_rep["sfx_played_count"] >= 5


def test_audit02_sprint4_profile_end_to_end_and_archiving(tmp_path: Path) -> None:
    profile = AuditProfile(
        audit_id="sprint4_audit02_unit",
        audit_kind="audit02_suite",
        sprint_slug="sprint_4_ui02_audit02",
        cpu_only=True,
        embedder_mode="mock",
        output_root=str(tmp_path / "runs"),
        archive_root=str(tmp_path / "roadmap_audit"),
        probes=["audit02_blind_and_multimodal"],
        sweep_config=SweepConfig(mode="ablation", seeds=[101, 202]),
    )
    prof_path = tmp_path / "sprint4.yaml"
    profile.write_yaml(prof_path)

    assert audit_cli_main(["--profile", str(prof_path), "--dry-run"]) == 0
    assert audit_cli_main(["--profile", str(prof_path)]) == 0

    run_dirs = list((tmp_path / "runs").iterdir())
    assert len(run_dirs) == 1
    cdir = run_dirs[0]
    summary, _ = aggregate_campaign_dir(cdir)
    assert summary["campaign_health"]["flagged_runs"] == 0
    macro = summary["audit02_macro_health"]
    assert macro["blind_anonymization_rate"] == 1.0
    assert 0.40 <= macro["blind_position_balance_mean"] <= 0.60
    assert macro["ui02_choices_ok_rate"] == 1.0
    assert macro["comfy_scene_arch_rate"] == 1.0
    assert macro["sfx_abstract_silence_rate"] == 1.0

    archived = tmp_path / "roadmap_audit" / "v2" / "sprint_4_ui02_audit02" / cdir.name
    assert (archived / "summary.json").exists()
    assert (archived / "report.html").exists()
    assert (archived / "transmission.md").exists()

    # Règle permanente v2.1 : dossier unifié `output/SPRINT_X_ALL_LOGS_AND_AUDIT.md` + synchro `TRANSMISSION_LATEST.md`
    from backend.audit.md_exporter import export_sprint_unified_output

    sprint_dir = tmp_path / "roadmap" / "v2" / "v2.1" / "sprint_4_ui02_audit02"
    out_dir = sprint_dir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "SPRINT_4_RUNDOWN.md").write_text("# Rundown Sprint 4\nOK.", encoding="utf-8")
    (out_dir / "TEST_REPORT_SPRINT_4.md").write_text("# Test Report Sprint 4\n41/41 PASS.", encoding="utf-8")

    unified_md, synced_latest = export_sprint_unified_output(
        sprint_dir,
        version="v2",
        repo_root=tmp_path,
        archive_root=tmp_path / "roadmap_audit",
        runs_root=tmp_path / "runs",
    )
    assert unified_md == out_dir / "SPRINT_4_ALL_LOGS_AND_AUDIT.md"
    assert unified_md.exists()
    assert synced_latest == tmp_path / "roadmap_audit" / "v2" / "TRANSMISSION_LATEST.md"
    assert synced_latest.exists()
    body = unified_md.read_text(encoding="utf-8")
    assert "Rundown Sprint 4" in body
    assert "41/41 PASS" in body
    assert cdir.name in body
    assert synced_latest.read_text(encoding="utf-8") == body

    # FIN-01.1 : alignement strict des tableaux Markdown + absence de tableau d'ablation à 0.000 sur audit02_suite
    from backend.audit.md_exporter import export_sprint_transmission_bundle, validate_markdown_tables

    assert "Profil UI/Multimodal — hors sondes d'ablation cognitive." in body
    assert "| `baseline_flat_prompt` |" not in body
    assert validate_markdown_tables(body) == []

    # Vérifie la normalisation 5 colonnes -> 2 colonnes dans _extract_test_report_digest
    tr5 = tmp_path / "roadmap" / "v2" / "v2.0" / "sprint_4_ui02_audit02"
    tr5.mkdir(parents=True, exist_ok=True)
    (tr5 / "TEST_REPORT_SPRINT_4.md").write_text(
        "| Suite | Commande | Résultat | Couverture | VRAM |\n"
        "| :--- | :--- | :---: | :--- | :---: |\n"
        "| **Tests v2.0.0** | `run_v2.ps1` | **41/41 PASS** | **91 %** | `0 Mo` |\n"
        "| **Non-régression backend** | `run_v2.ps1` | **232/232 PASS** | `0` échec | `0 Mo` |\n",
        encoding="utf-8",
    )
    _, bundle_latest = export_sprint_transmission_bundle(
        version="v2",
        repo_root=tmp_path,
        archive_root=tmp_path / "roadmap_audit",
        runs_root=tmp_path / "runs",
    )
    bundle_txt = bundle_latest.read_text(encoding="utf-8")
    assert "Synthèse Tests & Couverture" in bundle_txt
    assert validate_markdown_tables(bundle_txt) == []
    assert "Profil UI/Multimodal — hors sondes d'ablation cognitive." in bundle_txt
