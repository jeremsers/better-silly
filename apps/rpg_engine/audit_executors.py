"""Enregistrement des exécuteurs d'audit métier RPG (`civ_simulation`) dans `packages.audit_harness`."""

from __future__ import annotations

import time
from typing import Any

from packages.audit_harness.planner import PlannedRun
from packages.audit_harness.runner import register_audit_executor
from packages.schemas.audit import AuditProfile
from packages.schemas.cognitive import SimulationHyperparams


def execute_civ_simulation_run(
    profile: AuditProfile,
    plan: PlannedRun,
    hp: SimulationHyperparams,
    _embedder: Any | None = None,
) -> dict[str, Any]:
    """Exécute un run isolé de simulation civilisationnelle `CIV-01` (100 % CPU, 0 Mo VRAM)."""
    from apps.rpg_engine.civilization.chronicle_extractor import ChronicleExtractor
    from apps.rpg_engine.civilization.macro_genesis import MacroGenesisGenerator
    from apps.rpg_engine.civilization.silent_simulator import SilentCivilizationSimulator

    phrases = profile.civ_founding_phrases or ["L'Empire du Sceau contre le Conclave des Cendres"]
    p_idx = profile.probes.index(plan.probe_id) if plan.probe_id in profile.probes else 0
    phrase = phrases[p_idx % len(phrases)]

    macro = MacroGenesisGenerator().generate_cpu(phrase, plan.seed, hp=hp)
    sim = SilentCivilizationSimulator().simulate(
        macro,
        hp=hp,
        population_size=profile.civ_population_size,
        seed=plan.seed,
    )
    chronicles = ChronicleExtractor().extract(macro, sim, hp=hp, max_chronicles=6)

    m = dict(sim.metrics)
    # Marqueurs de couture macroscopique : bascule d'alignement ou densité de jalons proche des bornes
    is_seam = (
        m["alignment_flip_count"] > 0
        or m["milestone_density"] <= 0.15
        or m["milestone_density"] >= 0.85
        or m["mean_grid_entropy"] < 0.65
    )
    m["is_seam_run"] = is_seam
    m["min_abs_delta_theta"] = round(max(0.0, 0.5 - m["epistemic_bifurcation_rate"]), 6)

    # Triage mécanique écologique (zéro effondrement)
    flags: list[str] = []
    if m["mean_grid_entropy"] < 0.35:
        flags.append("ECOLOGICAL_COLLAPSE_ENTROPY")
    if m["role_entropy"] < 0.25:
        flags.append("ECOLOGICAL_COLLAPSE_ROLES")
    passed = len(flags) == 0
    triage_dict = {
        "triage_bucket": "passed" if passed else "flagged",
        "mechanical": {"passed": passed, "flags": flags, "details": {}},
        "judge": None,
        "rejection_code": "NONE" if passed else flags[0],
        "evidence_span": "",
        "rationale": "" if passed else f"Effondrement écologique détecté : {', '.join(flags)}.",
    }

    top_lineages = sorted(
        sim.lineage_records,
        key=lambda l: (-l.generations_spanned, -len(l.notable_scars), l.lineage_id),
    )[:3]
    preview = (
        f"CIV-01 seed #{plan.seed} ({phrase[:48]}) : "
        f"entropie={m['mean_grid_entropy']:.2f}, drift_w={m['mean_weight_drift']:.3f}, "
        f"jalons={m['milestone_count']}/{m['total_events']}, "
        f"bifurcations={m['epistemic_bifurcation_count']}, flips_align={m['alignment_flip_count']}."
    )

    return {
        "run_id": plan.run_id,
        "audit_id": profile.audit_id,
        "audit_kind": "civ_simulation",
        "sweep_kind": plan.sweep_kind,
        "sweep_group": plan.sweep_group,
        "level_label": plan.level_label,
        "is_reference": plan.is_reference,
        "hp_overrides": plan.hp_overrides,
        "hyperparams_hash": hp.config_hash(),
        "switches": plan.switches.model_dump(mode="json"),
        "flat_prompt_baseline": False,
        "seed": plan.seed,
        "probe_id": plan.probe_id,
        "probe_title": f"CIV-01 — {phrase[:60]}",
        "entity_name": f"{macro.poles[0].name} vs {macro.poles[1].name}",
        "ecological_role": "civilization",
        "base_intelligence": 0.5,
        "replicate_index": plan.replicate_index,
        "cpu_only": True,
        "embedder_mode": profile.embedder_mode,
        "determinism_sha256": sim.determinism_sha256,
        "metrics": m,
        "generation_snapshots": [s.model_dump(mode="json") for s in sim.generation_snapshots],
        "sample_chronicles": [
            {
                "title": c.title,
                "delta_magnitude": c.delta_magnitude,
                "divergence_gap": c.divergence_gap,
                "pole_a": c.pole_a_interpretation,
                "pole_b": c.pole_b_interpretation,
            }
            for c in chronicles[:3]
        ],
        "sample_lineages": [
            {
                "surname": l.surname,
                "faction_id": l.faction_id,
                "generations_spanned": l.generations_spanned,
                "notable_scars": l.notable_scars[:2],
            }
            for l in top_lineages
        ],
        "triage": triage_dict,
        "triage_bucket": triage_dict["triage_bucket"],
        "reply_text": preview,
        "llm_replies": [preview],
        "turn_thinkings": [],
        "unclosed_thought_turns": [],
        "tokens_prompt": 0,
        "tokens_completion": 0,
        "traces": [],
    }



def register_rpg_audit_executors() -> None:
    """Enregistre l'exécuteur `civ_simulation` sans introduire de dépendance packages -> apps."""
    register_audit_executor("civ_simulation", execute_civ_simulation_run)
