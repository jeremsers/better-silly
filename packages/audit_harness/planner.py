"""Planificateur de campagnes d'audit & mode `--dry-run` — AUDIT-01.1.

Déplie la matrice `HP × Niveaux × Seeds × Sondes` en runs déterministes et appariés
(Common Random Numbers) sans jamais charger `bge-m3` ni contacter `llama-server`.
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field
from typing import Any

from packages.schemas.audit import AblationVariant, AuditProfile
from packages.schemas.cognitive import HYPERPARAM_RANGES, CognitiveModuleSwitches


@dataclass(frozen=True)
class PlannedRun:
    run_id: str
    sweep_kind: str  # "ofat" | "pairwise_2d" | "latin_hypercube" | "ablation"
    sweep_group: str  # nom du HP, "hpA__x__hpB", "lhs", ou nom de variante
    level_label: str  # "extreme_low" | "low" | "ref" | "high" | "extreme_high" | "low__high" | ...
    is_reference: bool
    hp_overrides: dict[str, Any]
    switches: CognitiveModuleSwitches
    flat_prompt_baseline: bool
    seed: int
    probe_id: str
    replicate_index: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "sweep_kind": self.sweep_kind,
            "sweep_group": self.sweep_group,
            "level_label": self.level_label,
            "is_reference": self.is_reference,
            "hp_overrides": self.hp_overrides,
            "switches": self.switches.model_dump(mode="json"),
            "flat_prompt_baseline": self.flat_prompt_baseline,
            "seed": self.seed,
            "probe_id": self.probe_id,
            "replicate_index": self.replicate_index,
        }


@dataclass(frozen=True)
class DryRunSummary:
    audit_id: str
    mode: str
    cpu_only: bool
    total_runs: int
    total_cpu_turns: int
    total_llm_calls: int
    estimated_llm_tokens: int
    estimated_duration_s: float
    paired_seeds_count: int
    probes: list[str]
    sweep_groups: list[str]
    vn_adapters_active: bool
    runs_by_kind: dict[str, int] = field(default_factory=dict)

    def format_report(self) -> str:
        lines = [
            f"=== DRY-RUN AUDIT : {self.audit_id} ===",
            f"Mode de balayage   : {self.mode}",
            f"Exécution          : {'CPU pur (0 appel LLM, 0 Mo VRAM)' if self.cpu_only else 'CPU + gemma-4 (llama-server)'}",
            f"Adaptateurs VN     : {'ACTIFS' if self.vn_adapters_active else 'NullAdapter (tous désactivés)'}",
            f"Sondes ({len(self.probes)})         : {', '.join(self.probes)}",
            f"Seeds appariées    : {self.paired_seeds_count}",
            f"Groupes balayés    : {len(self.sweep_groups)} ({', '.join(self.sweep_groups[:8])}{'...' if len(self.sweep_groups) > 8 else ''})",
            f"Runs planifiés     : {self.total_runs} ({self.runs_by_kind})",
            f"Tours CPU estimés  : {self.total_cpu_turns}",
            f"Appels LLM estimés : {self.total_llm_calls}",
            f"Tokens LLM estimés : {self.estimated_llm_tokens}",
            f"Durée prévisionnelle : {self.estimated_duration_s:.2f} s",
        ]
        return "\n".join(lines)


def _deterministic_run_id(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def level_values_for_hp(hp_name: str, default_val: float, num_levels: int) -> list[tuple[str, float, bool]]:
    """Calcule les 3 ou 5 niveaux ordonnés d'un hyperparamètre autour de sa valeur de référence."""
    lo, hi = HYPERPARAM_RANGES[hp_name]
    ref = float(default_val)
    if num_levels == 3:
        return [
            ("low", round(lo, 6), False),
            ("ref", round(ref, 6), True),
            ("high", round(hi, 6), False),
        ]
    mid_lo = 0.5 * (lo + ref)
    mid_hi = 0.5 * (ref + hi)
    return [
        ("extreme_low", round(lo, 6), False),
        ("low", round(mid_lo, 6), False),
        ("ref", round(ref, 6), True),
        ("high", round(mid_hi, 6), False),
        ("extreme_high", round(hi, 6), False),
    ]


def _latin_hypercube_points(
    hp_names: list[str], n_samples: int, seed: int
) -> list[dict[str, float]]:
    """Échantillonnage hypercube latin stratifié strictement déterministe (CPU)."""
    rng = random.Random(seed)
    strata_per_hp: dict[str, list[float]] = {}
    for name in hp_names:
        lo, hi = HYPERPARAM_RANGES[name]
        vals = [
            round(lo + ((i + rng.random()) / n_samples) * (hi - lo), 6)
            for i in range(n_samples)
        ]
        rng.shuffle(vals)
        strata_per_hp[name] = vals
    return [{name: strata_per_hp[name][i] for name in hp_names} for i in range(n_samples)]


class AuditPlanner:
    """Planifie les runs appariés CRN et calcule le devis `--dry-run`."""

    AVG_TURNS_PER_PROBE = 3
    AVG_TOKENS_PER_LLM_TURN = 420
    MS_PER_CPU_TURN = 0.6
    S_PER_LLM_TURN = 2.8

    def plan(self, profile: AuditProfile) -> list[PlannedRun]:
        sc = profile.sweep_config
        base_dict = profile.base_hyperparams.model_dump(mode="json")
        runs: list[PlannedRun] = []

        def _append(
            sweep_kind: str,
            sweep_group: str,
            level_label: str,
            is_reference: bool,
            hp_overrides: dict[str, Any],
            switches: CognitiveModuleSwitches,
            flat_baseline: bool,
        ) -> None:
            for probe_id in profile.probes:
                for seed in sc.seeds:
                    replicates = 1 if profile.cpu_only else sc.seam_llm_replicates
                    for rep in range(replicates):
                        key_data = {
                            "audit_id": profile.audit_id,
                            "kind": sweep_kind,
                            "group": sweep_group,
                            "level": level_label,
                            "overrides": hp_overrides,
                            "switches": switches.model_dump(mode="json"),
                            "flat": flat_baseline,
                            "seed": seed,
                            "probe": probe_id,
                            "rep": rep,
                        }
                        runs.append(
                            PlannedRun(
                                run_id=_deterministic_run_id(key_data),
                                sweep_kind=sweep_kind,
                                sweep_group=sweep_group,
                                level_label=level_label,
                                is_reference=is_reference,
                                hp_overrides=dict(hp_overrides),
                                switches=switches,
                                flat_prompt_baseline=flat_baseline,
                                seed=seed,
                                probe_id=probe_id,
                                replicate_index=rep,
                            )
                        )

        if profile.audit_kind == "steering_blind_ab":
            # Campagne Blind A/B unifiée Sprint 4 (AUDIT-03.3) :
            # - Volet A : Sondes 7 & 8, seeds [101, 202, 303], full_engine vs baseline_flat_prompt (6 duels = 12 runs)
            # - Volet B : Sondes 1, 2 & 4, seeds [101, 202], prompt_only vs hybrid (6 duels = 12 runs)
            from packages.audit_harness.probes.steering_ablation_ab import (
                VOLET_A_PROBES,
                VOLET_A_SEEDS,
                VOLET_B_PROBES,
                VOLET_B_SEEDS,
            )

            volet_specs = [
                ("volet_a_psy_v21", VOLET_A_PROBES, VOLET_A_SEEDS, "full_engine", True, {}, False),
                ("volet_a_psy_v21", VOLET_A_PROBES, VOLET_A_SEEDS, "baseline_flat_prompt", False, {}, True),
                ("volet_b_steering", VOLET_B_PROBES, VOLET_B_SEEDS, "prompt_only", True, {"steering_alpha_budget": 0.0}, False),
                ("volet_b_steering", VOLET_B_PROBES, VOLET_B_SEEDS, "hybrid", False, {"steering_alpha_budget": 0.45}, False),
            ]
            for grp, probes_list, seeds_list, label, is_ref, overrides, flat_flag in volet_specs:
                for probe_id in probes_list:
                    for seed in seeds_list:
                        key_data = {
                            "audit_id": profile.audit_id,
                            "kind": "ablation",
                            "group": grp,
                            "level": label,
                            "overrides": overrides,
                            "switches": profile.cognitive_modules.model_dump(mode="json"),
                            "flat": flat_flag,
                            "seed": seed,
                            "probe": probe_id,
                            "rep": 0,
                        }
                        runs.append(
                            PlannedRun(
                                run_id=_deterministic_run_id(key_data),
                                sweep_kind="ablation",
                                sweep_group=grp,
                                level_label=label,
                                is_reference=is_ref,
                                hp_overrides=dict(overrides),
                                switches=profile.cognitive_modules,
                                flat_prompt_baseline=flat_flag,
                                seed=seed,
                                probe_id=probe_id,
                                replicate_index=0,
                            )
                        )
            return runs

        if sc.mode in ("ofat", "ofat_and_2d"):
            for hp_name in sc.hyperparams:
                for label, val, is_ref in level_values_for_hp(hp_name, base_dict[hp_name], sc.levels):
                    _append(
                        "ofat",
                        hp_name,
                        label,
                        is_ref,
                        {hp_name: val},
                        profile.cognitive_modules,
                        False,
                    )

        if sc.mode in ("pairwise_2d", "ofat_and_2d"):
            for hp_a, hp_b in sc.pairs:
                group = f"{hp_a}__x__{hp_b}"
                levels_a = level_values_for_hp(hp_a, base_dict[hp_a], 3)
                levels_b = level_values_for_hp(hp_b, base_dict[hp_b], 3)
                for lbl_a, val_a, ref_a in levels_a:
                    for lbl_b, val_b, ref_b in levels_b:
                        _append(
                            "pairwise_2d",
                            group,
                            f"{lbl_a}__{lbl_b}",
                            ref_a and ref_b,
                            {hp_a: val_a, hp_b: val_b},
                            profile.cognitive_modules,
                            False,
                        )

        if sc.mode == "latin_hypercube":
            hp_names = list(sc.hyperparams) or sorted(HYPERPARAM_RANGES.keys())
            points = _latin_hypercube_points(hp_names, sc.lhs_samples, sc.lhs_seed)
            # Ajoute d'abord un point de référence pour comparaison
            _append("latin_hypercube", "lhs_global", "ref", True, {}, profile.cognitive_modules, False)
            for idx, pt in enumerate(points):
                _append(
                    "latin_hypercube",
                    "lhs_global",
                    f"lhs_{idx:04d}",
                    False,
                    pt,
                    profile.cognitive_modules,
                    False,
                )

        if sc.mode == "ablation":
            variants = list(profile.ablation_variants)
            if not variants:
                variants = [
                    AblationVariant(name="full_engine"),
                    AblationVariant(name="baseline_flat_prompt", flat_prompt_baseline=True),
                    AblationVariant(
                        name="no_parallax",
                        switches=CognitiveModuleSwitches(parallax=False),
                    ),
                    AblationVariant(
                        name="no_situated_intelligence",
                        switches=CognitiveModuleSwitches(situated_intelligence=False),
                    ),
                    AblationVariant(
                        name="no_dual_integral",
                        switches=CognitiveModuleSwitches(dual_integral=False),
                    ),
                    AblationVariant(
                        name="no_binary_gate",
                        switches=CognitiveModuleSwitches(binary_gate=False),
                    ),
                ]
            for var in variants:
                _append(
                    "ablation",
                    "ablation_suite",
                    var.name,
                    var.name == "full_engine",
                    var.hyperparam_overrides,
                    var.switches,
                    var.flat_prompt_baseline,
                )

        return runs

    def dry_run(self, profile: AuditProfile) -> DryRunSummary:
        planned = self.plan(profile)
        total_runs = len(planned)
        total_turns = total_runs * self.AVG_TURNS_PER_PROBE
        llm_calls = 0 if profile.cpu_only else total_turns
        est_tokens = llm_calls * self.AVG_TOKENS_PER_LLM_TURN
        est_duration = (total_turns * self.MS_PER_CPU_TURN) / 1000.0 + llm_calls * self.S_PER_LLM_TURN
        by_kind: dict[str, int] = {}
        groups: list[str] = []
        seen_groups: set[str] = set()
        for r in planned:
            by_kind[r.sweep_kind] = by_kind.get(r.sweep_kind, 0) + 1
            if r.sweep_group not in seen_groups:
                seen_groups.add(r.sweep_group)
                groups.append(r.sweep_group)
        return DryRunSummary(
            audit_id=profile.audit_id,
            mode=profile.sweep_config.mode,
            cpu_only=profile.cpu_only,
            total_runs=total_runs,
            total_cpu_turns=total_turns,
            total_llm_calls=llm_calls,
            estimated_llm_tokens=est_tokens,
            estimated_duration_s=round(est_duration, 2),
            paired_seeds_count=len(profile.sweep_config.seeds),
            probes=list(profile.probes),
            sweep_groups=groups,
            vn_adapters_active=profile.vn_adapters.any_enabled(),
            runs_by_kind=by_kind,
        )
