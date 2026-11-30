"""Exécuteur isolé de campagnes d'audit, cache bge-m3 & reprise sur crash — AUDIT-01.2.

Garanties :
- Stockage isolé par campagne dans `audits/runs/<YYYYMMDD_HHMMSS>_<audit_id>/`
  contenant `profile.yaml`, `runs.jsonl`, `summary.json`, `seam_cases_sample.jsonl` et `report.html`.
- État vierge strict entre chaque `run_id`.
- Cache RAM/disque des embeddings (`CachedEmbeddingProvider`) évitant tout recalcul redondant.
- Écriture append-only immédiate dans `runs.jsonl` ; reprise exacte au run N+1 sans doublons.
- Support du mode CPU pur (`--cpu-only`, 0 appel LLM, 0 Mo VRAM) et du mode `gemma-4` via `LlamaCppConnector`.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from backend.audit.adapters.base import build_adapter_bundle
from backend.audit.planner import AuditPlanner, PlannedRun
from backend.audit.probes import get_probe
from backend.audit.profile import AuditProfile
from backend.audit.triage import triage_run_text, triage_run_turns
from backend.cognitive.embedding_bridge import (
    BgeM3CpuProvider,
    CachedEmbeddingProvider,
    EmbeddingProvider,
    MockEmbeddingProvider,
)
from backend.cognitive.models import SimulationHyperparams, TurnCognitiveTrace
from backend.cognitive.turn_engine import CognitiveTurnEngine
from backend.config import LocalLlamaServerProfile, Settings
from backend.connectors.llama_cpp import LlamaCppConnector
from backend.models.contracts import ModuleRequest


@dataclass(frozen=True)
class CampaignRunResult:
    run_dir: Path
    total_planned: int
    skipped_resumed: int
    executed_now: int
    elapsed_s: float
    cache_hits: int
    cache_misses: int


def make_campaign_dir(profile: AuditProfile, *, base_dir: Path | None = None, timestamp: str | None = None) -> Path:
    root = base_dir if base_dir is not None else Path(profile.output_root)
    stamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    campaign_dir = root / f"{stamp}_{profile.audit_id}"
    campaign_dir.mkdir(parents=True, exist_ok=True)
    return campaign_dir


def load_completed_run_ids(jsonl_path: Path) -> set[str]:
    """Lit les `run_id` déjà validés dans `runs.jsonl` (tolère une dernière ligne tronquée sur crash)."""
    completed: set[str] = set()
    if not jsonl_path.exists():
        return completed
    valid_lines: list[str] = []
    truncated = False
    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError:
                truncated = True
                continue
            rid = record.get("run_id")
            if isinstance(rid, str) and rid and rid not in completed:
                completed.add(rid)
                valid_lines.append(stripped)
    if truncated:
        # Nettoie une ligne finale partiellement écrite lors d'un SIGINT brutal
        jsonl_path.write_text("\n".join(valid_lines) + ("\n" if valid_lines else ""), encoding="utf-8")
    return completed


def _build_embedder(profile: AuditProfile, cache_path: Path | None = None) -> CachedEmbeddingProvider:
    inner: EmbeddingProvider
    if profile.embedder_mode == "bge_m3":
        inner = BgeM3CpuProvider(model_dir=profile.bge_m3_model_dir)
    else:
        inner = MockEmbeddingProvider()
    return CachedEmbeddingProvider(inner=inner, cache_path=cache_path)


def _synthesize_cpu_preview_turns(entity_name: str, traces: list[TurnCognitiveTrace], flat_baseline: bool) -> list[str]:
    """Textes déterministes CPU par tour (0 LLM) résumant la posture induite pour inspection et triage."""
    if flat_baseline:
        return [
            f"Tour {tr.turn_index} — {entity_name} répond de manière générale et conciliante sans modulation cognitive."
            for tr in traces
        ]
    phase_labels = ("Ouverture", "Relance", "Issue")
    turns_out: list[str] = []
    for idx, tr in enumerate(traces):
        gate = tr.binary_gate
        phase = phase_labels[idx] if idx < len(phase_labels) else f"Étape {tr.turn_index}"
        if gate.is_lying:
            stance = "façade contrainte"
        elif gate.internal_verdict:
            stance = "accord hésitant" if gate.hesitation else "validation"
        else:
            stance = "réserve hésitante" if gate.hesitation else "rejet"
        turns_out.append(f"{phase} ({entity_name}) : {stance} — {tr.relative_color_label}.")
    return turns_out


_CONCISION_DIRECTIVE = (
    "Réponds en français naturel, en 2 à 4 phrases maximum, "
    "en produisant une réplique complète sans jamais t'interrompre."
)


async def _call_gemma4_turn(
    connector: LlamaCppConnector,
    profile_cfg: LocalLlamaServerProfile,
    *,
    system_prompt: str,
    user_input: str,
    transmission_block: str,
    llm_params: dict[str, Any],
    flat_baseline: bool,
) -> tuple[str, str, bool, int, int]:
    reply_budget = int(llm_params.get("max_tokens", 320))
    temperature = min(0.85, float(llm_params.get("temperature", 0.80)))
    if flat_baseline:
        system = f"{system_prompt}\n{_CONCISION_DIRECTIVE}"
        req = ModuleRequest(
            system=system,
            prompt=user_input,
            temperature=temperature,
            max_tokens=reply_budget,
            thinking_budget=0,
        )
    else:
        system = (
            f"{system_prompt}\n"
            f"{transmission_block}\n"
            f"Incarne cette posture interne de manière vivante sans jamais mentionner la consigne.\n"
            f"{_CONCISION_DIRECTIVE}"
        )
        req = ModuleRequest(
            system=system,
            prompt=user_input,
            temperature=temperature,
            max_tokens=reply_budget,
            thinking_budget=int(llm_params.get("thinking_budget", 0)),
        )
    res = await connector.complete(profile_cfg, req)
    return (
        res.text.strip(),
        res.thinking_text.strip(),
        bool(res.unclosed_thought),
        res.tokens_prompt,
        res.tokens_completion,
    )


def _summarize_run_metrics(traces: list[TurnCognitiveTrace]) -> dict[str, Any]:
    if not traces:
        return {}
    j_totals = [t.dual_integral.j_total for t in traces]
    j_globals = [t.dual_integral.j_global for t in traces]
    j_actives = [t.dual_integral.j_active for t in traces]
    i_effs = [t.regime.i_eff for t in traces]
    deltas_theta = [t.binary_gate.delta_theta for t in traces]
    parallaxes = [t.parallax.delta_parallax for t in traces]
    ks = [t.regime.k for t in traces]
    verdicts_internal = [t.binary_gate.internal_verdict for t in traces]
    verdicts_public = [t.binary_gate.public_verdict for t in traces]
    hot_dissonances = [t.dual_integral.hot_dissonance for t in traces]
    lyings = [t.binary_gate.is_lying for t in traces]
    seam_turns = [
        t.turn_index
        for t in traces
        if t.binary_gate.is_seam_zone
        or t.dual_integral.hot_dissonance
        or t.parallax.polarity_inverted
        or (len(set(ks)) > 1)
    ]

    # Détection de bascule par cadrage (accord à chaud puis refus à froid)
    framing_flip_and_regret = (
        len(verdicts_internal) >= 2 and verdicts_internal[0] and (not verdicts_internal[-1])
    )
    return {
        "mean_j_total": round(sum(j_totals) / len(j_totals), 6),
        "mean_j_global": round(sum(j_globals) / len(j_globals), 6),
        "mean_j_active": round(sum(j_actives) / len(j_actives), 6),
        "mean_i_eff": round(sum(i_effs) / len(i_effs), 6),
        "min_i_eff": round(min(i_effs), 6),
        "max_i_eff": round(max(i_effs), 6),
        "mean_delta_theta": round(sum(deltas_theta) / len(deltas_theta), 6),
        "min_abs_delta_theta": round(min(abs(d) for d in deltas_theta), 6),
        "max_delta_parallax": round(max(parallaxes), 6),
        "final_verdict_internal": verdicts_internal[-1],
        "final_verdict_public": verdicts_public[-1],
        "verdict_sequence": verdicts_internal,
        "k_sequence": ks,
        "k_changed": len(set(ks)) > 1,
        "any_hot_dissonance": any(hot_dissonances),
        "any_lying": any(lyings),
        "total_lying_friction": round(sum(t.binary_gate.lying_friction_added for t in traces), 6),
        "framing_flip_and_regret": framing_flip_and_regret,
        "any_polarity_inversion": any(t.parallax.polarity_inverted for t in traces),
        "is_seam_run": len(seam_turns) > 0,
        "seam_turn_indices": seam_turns,
    }


class AuditRunner:
    """Exécute un `AuditProfile` en isolant strictement chaque run et en persistant en append-only."""

    def __init__(
        self,
        *,
        embedder: CachedEmbeddingProvider | None = None,
        planner: AuditPlanner | None = None,
    ):
        self._injected_embedder = embedder
        self.planner = planner or AuditPlanner()

    def execute(
        self,
        profile: AuditProfile,
        *,
        resume_dir: Path | str | None = None,
        output_root: Path | None = None,
        stop_after_n: int | None = None,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> CampaignRunResult:
        t0 = time.perf_counter()
        # Vérifie que les adaptateurs VN sont bien sur NullAdapter en Sprint 1 (zéro import ComfyUI/TTS/Audio)
        adapters = build_adapter_bundle(profile.vn_adapters)
        assert not adapters.any_active()

        if resume_dir is not None:
            run_dir = Path(resume_dir)
            run_dir.mkdir(parents=True, exist_ok=True)
        else:
            run_dir = make_campaign_dir(profile, base_dir=output_root)

        profile_path = run_dir / "profile.yaml"
        if not profile_path.exists():
            profile.write_yaml(profile_path)

        jsonl_path = run_dir / "runs.jsonl"
        completed_ids = load_completed_run_ids(jsonl_path)
        planned = self.planner.plan(profile)

        embedder = self._injected_embedder or _build_embedder(profile, cache_path=run_dir / "embedding_cache.json")

        executed_now = 0
        skipped_resumed = 0

        with jsonl_path.open("a", encoding="utf-8") as fh:
            for idx, plan_item in enumerate(planned):
                if plan_item.run_id in completed_ids:
                    skipped_resumed += 1
                    continue
                if stop_after_n is not None and executed_now >= stop_after_n:
                    break

                record = self._execute_single_run(profile, plan_item, embedder)
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                fh.flush()
                completed_ids.add(plan_item.run_id)
                executed_now += 1
                if progress_callback is not None:
                    progress_callback(idx + 1, len(planned), plan_item.run_id)

        if self._injected_embedder is None:
            embedder.save_disk_cache()

        elapsed = round(time.perf_counter() - t0, 4)
        return CampaignRunResult(
            run_dir=run_dir,
            total_planned=len(planned),
            skipped_resumed=skipped_resumed,
            executed_now=executed_now,
            elapsed_s=elapsed,
            cache_hits=embedder.hits,
            cache_misses=embedder.misses,
        )

    def _execute_single_run(
        self,
        profile: AuditProfile,
        plan: PlannedRun,
        embedder: CachedEmbeddingProvider,
    ) -> dict[str, Any]:
        # État hyperparamétrique vierge isolé pour ce run
        hp_dict = profile.base_hyperparams.model_dump(mode="json")
        hp_dict.update(plan.hp_overrides)
        hp = SimulationHyperparams.model_validate(hp_dict)

        if profile.audit_kind == "civ_simulation":
            return self._execute_civ_simulation_run(profile, plan, hp)
        if profile.audit_kind == "lazy_lifecycle":
            return self._execute_lazy_lifecycle_run(profile, plan, hp, embedder=embedder)
        if profile.audit_kind == "audit02_suite":
            return self._execute_audit02_suite_run(profile, plan, hp)

        probe = get_probe(plan.probe_id)
        scenario = probe.build_scenario(plan.seed, hp)

        # État PNJ vierge isolé
        state = scenario.entity.model_copy(deep=True)
        engine = CognitiveTurnEngine(embedder=embedder, hyperparams=hp, switches=plan.switches)

        traces: list[TurnCognitiveTrace] = []
        llm_replies: list[str] = []
        turn_thinkings: list[str] = []
        unclosed_flags: list[bool] = []
        tokens_prompt_total = 0
        tokens_completion_total = 0

        # Fin du bypass synthétique : en mode bge_m3, les 5 sondes projettent 100 % via bge-m3.
        # Les `override_projections` sont réservées au mode `mock` (calibration CPU rapide).
        allow_override = profile.embedder_mode == "mock"

        for turn in scenario.turns:
            turn_seed = plan.seed * 1009 + turn.turn_index * 97 + plan.replicate_index * 13
            next_state, trace = engine.process_turn(
                state,
                turn.user_input,
                turn_index=turn.turn_index,
                seed=turn_seed,
                domain=turn.domain,
                stake_cost=turn.stake_cost,
                social_pressure=turn.social_pressure,
                target_id=turn.target_id,
                event_intensity=turn.event_intensity,
                precomputed_projections=turn.override_projections if allow_override else None,
                switches=plan.switches,
                hyperparams=hp,
            )
            state = next_state
            traces.append(trace)

        if profile.cpu_only:
            llm_replies = _synthesize_cpu_preview_turns(scenario.entity.name, traces, plan.flat_prompt_baseline)
            reply_text = "\n".join(llm_replies)
            turn_thinkings = []
            unclosed_flags = [False] * len(llm_replies)
            triage = triage_run_turns(llm_replies, unclosed_flags=unclosed_flags, expect_jsonl=False)
        else:
            (
                llm_replies,
                turn_thinkings,
                unclosed_flags,
                tokens_prompt_total,
                tokens_completion_total,
            ) = asyncio.run(
                self._run_llm_turns(profile, scenario, traces, plan.flat_prompt_baseline)
            )
            reply_text = "\n\n".join(llm_replies)
            triage = triage_run_turns(llm_replies, unclosed_flags=unclosed_flags, expect_jsonl=False)

        metrics = _summarize_run_metrics(traces)

        return {
            "run_id": plan.run_id,
            "audit_id": profile.audit_id,
            "sweep_kind": plan.sweep_kind,
            "sweep_group": plan.sweep_group,
            "level_label": plan.level_label,
            "is_reference": plan.is_reference,
            "hp_overrides": plan.hp_overrides,
            "hyperparams_hash": hp.config_hash(),
            "switches": plan.switches.model_dump(mode="json"),
            "flat_prompt_baseline": plan.flat_prompt_baseline,
            "seed": plan.seed,
            "probe_id": plan.probe_id,
            "probe_title": scenario.title,
            "entity_name": scenario.entity.name,
            "ecological_role": scenario.entity.ecological_role,
            "base_intelligence": scenario.entity.base_intelligence,
            "replicate_index": plan.replicate_index,
            "cpu_only": profile.cpu_only,
            "embedder_mode": profile.embedder_mode,
            "metrics": metrics,
            "triage": triage.model_dump(mode="json"),
            "triage_bucket": triage.triage_bucket,
            "reply_text": reply_text,
            "llm_replies": llm_replies,
            "turn_thinkings": turn_thinkings,
            "unclosed_thought_turns": [
                idx for idx, flag in enumerate(unclosed_flags, start=1) if flag
            ],
            "tokens_prompt": tokens_prompt_total,
            "tokens_completion": tokens_completion_total,
            "traces": [t.model_dump(mode="json") for t in traces],
        }

    @staticmethod
    async def _run_llm_turns(
        profile: AuditProfile,
        scenario: Any,
        traces: list[TurnCognitiveTrace],
        flat_baseline: bool,
    ) -> tuple[list[str], list[str], list[bool], int, int]:
        settings = Settings(llama_server_url=profile.llama_server_url)
        llama_profile = LocalLlamaServerProfile(type="local_llama_server", slot=0, temperature=0.80, max_tokens=320)
        replies: list[str] = []
        thinkings: list[str] = []
        unclosed_flags: list[bool] = []
        tot_p = 0
        tot_c = 0
        async with httpx.AsyncClient() as client:
            connector = LlamaCppConnector(client, lambda: settings)
            for turn, trace in zip(scenario.turns, traces, strict=True):
                text, thinking, unclosed, tp, tc = await _call_gemma4_turn(
                    connector,
                    llama_profile,
                    system_prompt=scenario.flat_prompt_system,
                    user_input=turn.user_input,
                    transmission_block=trace.transmission_block,
                    llm_params=trace.llm_params,
                    flat_baseline=flat_baseline,
                )
                replies.append(text)
                thinkings.append(thinking)
                unclosed_flags.append(unclosed)
                tot_p += tp
                tot_c += tc
        return replies, thinkings, unclosed_flags, tot_p, tot_c

    @staticmethod
    def _execute_civ_simulation_run(
        profile: AuditProfile,
        plan: PlannedRun,
        hp: SimulationHyperparams,
    ) -> dict[str, Any]:
        """Exécute un run isolé de simulation civilisationnelle `CIV-01` (100 % CPU, 0 Mo VRAM)."""
        from backend.civilization.chronicle_extractor import ChronicleExtractor
        from backend.civilization.macro_genesis import MacroGenesisGenerator
        from backend.civilization.silent_simulator import SilentCivilizationSimulator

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

    @staticmethod
    def _execute_lazy_lifecycle_run(
        profile: AuditProfile,
        plan: PlannedRun,
        hp: SimulationHyperparams,
        embedder: Any | None = None,
    ) -> dict[str, Any]:
        """Exécute un run isolé d'audit CPU Sprint 3 `LAZY-01` (population fermée, Mass RP, réveil, catch-up, SFX).

        Intègre les correctifs micro-dettes V2-J3 :
        - Choc majeur (`intensity >= 0.40`) vs choc mineur (`intensity < 0.40`) pour vérifier la variance
          réelle de `strained_edge_rate` (un choc bénin laisse l'arête détendue).
        - 4e PNJ dormant SANS arête relationnelle directe (`citoyen_milo`) pour exercer réellement
          `lazy_wake_threshold` en OFAT par résonance pure / mobilisation de strate.
        - En mode `embedder_mode == "bge_m3"`, évalue le re-ranking cosinus réel `bge-m3` sur 2 sous-espaces
          `S(T)` distincts et injecte la résonance sémantique réelle dans le déclencheur sans arête.
        """
        import hashlib
        import random

        import numpy as np

        from backend.cognitive.solver import ConstrainedEntitySolver
        from backend.cognitive.world_tensor import WorldProbabilityTensor
        from backend.memory.latent_population import (
            LatentPopulationCell,
            LatentPopulationRegistry,
            MacroMilestoneShock,
            RelationalEdge,
        )
        from backend.memory.lazy_hydrator import LazyHydrator
        from backend.multimodal.sfx_dispatcher import StrictSfxDispatcher

        t0 = time.perf_counter()
        rng = random.Random(plan.seed * 7919 + 17)

        # 1. Population latente fermée par effectifs entiers N (Intendance 23, Quais 35, Basse-Ville 60)
        cells = [
            LatentPopulationCell(
                zone_id="porte_nord",
                faction_id="intendance",
                stratum="garde",
                initial_count=23,
                remaining_count=23,
                centroid_bias={"narrative": -0.35, "social": -0.20, "alignment": 0.15},
                centroid_density=0.72,
                centroid_i0=0.44,
            ),
            LatentPopulationCell(
                zone_id="porte_nord",
                faction_id="guilde_quais",
                stratum="artisan",
                initial_count=35,
                remaining_count=35,
                centroid_bias={"narrative": 0.45, "social": 0.30, "alignment": 0.05},
                centroid_density=0.58,
                centroid_i0=0.56,
            ),
            LatentPopulationCell(
                zone_id="marche_basse",
                faction_id="francs_passeurs",
                stratum="populaire",
                initial_count=60,
                remaining_count=60,
                centroid_bias={"narrative": 0.25, "social": -0.15, "alignment": -0.25},
                centroid_density=0.45,
                centroid_i0=0.36,
            ),
        ]
        reg = LatentPopulationRegistry.from_cells(cells, current_turn=1)
        initial_total = reg.total_headcount()

        # 2. Projection fluide Mass RP (figurants éphémères — 0 décrément du pool)
        salience = round(0.35 + 0.50 * rng.random(), 4)
        crowd = reg.project_ephemeral_crowd(zone_id="porte_nord", event_salience=salience)
        ephemeral_ok = (not crowd.pool_decremented) and (reg.total_headcount() == initial_total)

        # 3. Cristallisation irréversible sans remise (4 PNJ nommés dont 1 SANS arête directe) + mise en veille à T=10
        solver = ConstrainedEntitySolver(WorldProbabilityTensor(), hp)
        reg, rec_guard = reg.crystallize_from_pool(
            zone_id="porte_nord",
            faction_id="intendance",
            stratum="garde",
            entity_id=f"garde_orin_{plan.seed}",
            name="Garde Orin",
            solver=solver,
            seed=plan.seed * 13 + 1,
            current_turn=5,
            is_materialized=False,
            initial_edges=[
                RelationalEdge(
                    edge_id=f"edge_bribe_{plan.seed}",
                    source_id=f"garde_orin_{plan.seed}",
                    target_id="pj",
                    edge_kind="compromission",
                    tags=["porte_nord", "contrebande", "audit_garde"],
                    strength=round(0.45 + 0.42 * rng.random(), 4),
                    tension=0.25,
                    created_turn=5,
                    notes="Garde soudoyé pour laisser passer une caisse scellée.",
                )
            ],
        )
        reg, rec_art = reg.crystallize_from_pool(
            zone_id="porte_nord",
            faction_id="guilde_quais",
            stratum="artisan",
            entity_id=f"maitre_sora_{plan.seed}",
            name="Maître Sora",
            solver=solver,
            seed=plan.seed * 13 + 2,
            current_turn=6,
            is_materialized=False,
            initial_edges=[
                RelationalEdge(
                    edge_id=f"edge_debt_{plan.seed}",
                    source_id=f"maitre_sora_{plan.seed}",
                    target_id="pj",
                    edge_kind="dette",
                    tags=["quais", "registre_douane"],
                    strength=round(0.32 + 0.45 * rng.random(), 4),
                    tension=0.15,
                    created_turn=6,
                )
            ],
        )
        reg, rec_pass = reg.crystallize_from_pool(
            zone_id="marche_basse",
            faction_id="francs_passeurs",
            stratum="populaire",
            entity_id=f"passeur_tarn_{plan.seed}",
            name="Passeur Tarn",
            solver=solver,
            seed=plan.seed * 13 + 3,
            current_turn=7,
            is_materialized=False,
            initial_edges=[
                RelationalEdge(
                    edge_id=f"edge_oath_{plan.seed}",
                    source_id=f"passeur_tarn_{plan.seed}",
                    target_id="pj",
                    edge_kind="serment",
                    tags=["marche_basse", "contrebande"],
                    strength=round(0.25 + 0.45 * rng.random(), 4),
                    tension=0.20,
                    created_turn=7,
                )
            ],
        )
        # 4e PNJ dormant SANS aucune arête relationnelle directe -> exerce `lazy_wake_threshold` en résonance pure
        reg, rec_no_edge = reg.crystallize_from_pool(
            zone_id="porte_nord",
            faction_id="guilde_quais",
            stratum="artisan",
            entity_id=f"citoyen_milo_{plan.seed}",
            name="Citoyen Milo",
            solver=solver,
            seed=plan.seed * 13 + 4,
            current_turn=8,
            is_materialized=False,
            initial_edges=[],
        )
        for rec_item in (rec_guard, rec_art, rec_pass, rec_no_edge):
            reg = reg.put_to_sleep(rec_item.entity_id, current_turn=10)

        conservation_ok = reg.total_headcount() == initial_total and len(reg.active_prompt_entities()) == 0

        # 4. 50 tours macro (T=11..60) : choc majeur (audit_garde) + choc MINEUR (intensity < 0.40) sur quais/douanes
        major_shock_intensity = round(0.65 + 0.25 * rng.random(), 4)
        minor_shock_intensity = round(0.18 + 0.16 * rng.random(), 4)  # toujours < 0.40 -> laisse l'arête détendue
        reg = reg.advance_macro_climate(
            current_turn=32,
            zone_id="porte_nord",
            faction_id="intendance",
            drift_delta={"narrative": -0.35, "social": -0.25, "alignment": -0.15},
            shock=MacroMilestoneShock(
                shock_id=f"sh_audit_{plan.seed}",
                turn=32,
                zone_id="porte_nord",
                faction_id="intendance",
                tags=["porte_nord", "audit_garde", "contrebande"],
                event_kind="purge",
                label_fr="purge de la garde",
                intensity=major_shock_intensity,
                axis_impulse={"narrative": -0.55, "social": -0.40, "alignment": -0.25},
            ),
        )
        reg = reg.advance_macro_climate(
            current_turn=55,
            zone_id="porte_nord",
            faction_id="guilde_quais",
            drift_delta={"narrative": 0.18, "social": -0.14, "alignment": 0.05},
            shock=MacroMilestoneShock(
                shock_id=f"sh_douane_mineur_{plan.seed}",
                turn=55,
                zone_id="porte_nord",
                faction_id="guilde_quais",
                tags=["quais", "registre_douane"],
                event_kind="trade",
                label_fr="ajustement mineur des registres douaniers",
                intensity=minor_shock_intensity,
                axis_impulse={"narrative": 0.20, "social": -0.10, "alignment": 0.0},
            ),
        )
        dormant_zero_compute = reg.dormant_ticks_computed == 0

        # 4b. Contrôle bge-m3 réel (ou mock) : re-ranking épistémique par S(T) + résonance sémantique sur citoyen_milo
        sem_res_map: dict[str, float] = {}
        epistemic_rag_diff = 1.0
        if embedder is not None:
            ev_text = "Inspection de la Porte Nord et contrôle des cargaisons artisanales sur les quais."
            milo_text = " ; ".join(a.anchor_phrase for a in rec_no_edge.entity.axes[:3])
            c_arch = "Les coffres scellés et archives secrètes de l'Ordre furent verrouillés après la purge."
            c_trade = "Un accord commercial lucratif fit prospérer les ateliers et cargaisons des quais."
            vecs = np.asarray(embedder.embed([ev_text, milo_text, c_arch, c_trade]), dtype=np.float32)
            norms = np.clip(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-12, None)
            vecs = vecs / norms
            cos_milo = float(np.dot(vecs[0], vecs[1]))
            sem_res_map[rec_no_edge.entity_id] = float(np.clip(0.5 * (cos_milo + 1.0), 0.0, 1.0))
            # Vérifie que 2 sous-espaces distincts (archives vs commerce) priorisent différemment les 2 chroniques
            s_arch = np.asarray(embedder.embed(["protection des coffres scellés et archives secrètes"])[0], dtype=np.float32)
            s_trade = np.asarray(embedder.embed(["négociation commerciale et ateliers des quais"])[0], dtype=np.float32)
            s_arch = s_arch / max(1e-12, float(np.linalg.norm(s_arch)))
            s_trade = s_trade / max(1e-12, float(np.linalg.norm(s_trade)))
            top_arch = 0 if float(np.dot(s_arch, vecs[2])) >= float(np.dot(s_arch, vecs[3])) else 1
            top_trade = 0 if float(np.dot(s_trade, vecs[2])) >= float(np.dot(s_trade, vecs[3])) else 1
            epistemic_rag_diff = 1.0 if top_arch != top_trade else 0.0
        else:
            sem_res_map[rec_no_edge.entity_id] = round(0.25 + 0.55 * rng.random(), 4)

        # 5. Déclencheurs de réveil à T=60 + Rattrapage paresseux (1 passe CPU)
        wake_cands = reg.evaluate_wake_triggers(
            zone_id="porte_nord",
            event_tags=["porte_nord", "audit_garde", "contrebande", "registre_douane"],
            event_salience=salience,
            mobilized_cells=["porte_nord::intendance::garde", "porte_nord::guilde_quais::artisan"],
            semantic_resonance_by_entity=sem_res_map,
            wake_threshold=hp.lazy_wake_threshold,
        )
        no_edge_woke = any(
            wc.entity_id == rec_no_edge.entity_id and "stratum_resonance_no_edge" in wc.reasons
            for wc in wake_cands
        )
        woken_reports = []
        woke_reg = reg
        total_edges_on_woken = 0
        total_strained_edges = 0
        for wc in wake_cands:
            woke_reg, woke_rec, rep = woke_reg.wake_with_lazy_catchup(
                wc.entity_id,
                current_turn=60,
                hp=hp,
                seed=plan.seed * 37 + len(woken_reports),
            )
            woken_reports.append(rep)
            total_edges_on_woken += len(woke_rec.edges)
            total_strained_edges += len(rep.strained_edge_ids)

        # 6. Hydratation Niveau 1 (encart <= 40 tokens même sur noms très longs, 0 LLM) + discipline SFX-01
        hydrator = LazyHydrator()
        encarts = hydrator.resolve_indirect_mentions(
            "Le rapport mentionne [[Garde Orin]] et [[Maître Sora]] près de la porte nord.",
            registry_entities=[r.entity for r in reg.records.values()],
        )
        max_encart_tok = max((e.approx_tokens for e in encarts), default=0)

        t_clock = [100.0]
        sfx = StrictSfxDispatcher(clock=lambda: t_clock[0])
        sfx_abstract_1 = sfx.dispatch("frisson_du_destin")
        sfx_abstract_2 = sfx.dispatch("tension_sourde")
        sfx_valid = sfx.dispatch("porte_bois", distance=0.3, intensity=0.8)
        sfx_dup = sfx.dispatch("porte_bois")  # cooldown actif -> silence
        sfx_ok = (sfx_abstract_1 is None) and (sfx_abstract_2 is None) and (sfx_valid is not None) and (sfx_dup is None)

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        wake_rate = round(len(wake_cands) / 4.0, 4)
        all_w_deltas = [
            abs(v)
            for rep in woken_reports
            for v in rep.climate_weight_deltas.values()
        ]
        mean_catchup_drift = round(sum(all_w_deltas) / len(all_w_deltas), 6) if all_w_deltas else 0.0
        mean_align_delta = (
            round(sum(abs(rep.alignment_weight_delta) for rep in woken_reports) / len(woken_reports), 6)
            if woken_reports
            else 0.0
        )
        # Ratio d'arêtes réellement tendues sur l'ensemble des arêtes des PNJ réveillés (variance < 1.0 grâce au choc mineur)
        strained_rate = round(total_strained_edges / max(1, total_edges_on_woken), 4)
        mob_ratio = round(crowd.total_mobilized / max(1, crowd.total_pool_available), 4)

        det_sha = hashlib.sha256(
            (woke_reg.registry_sha256() + "|" + ",".join(r.catchup_sha256 for r in woken_reports)).encode("utf-8")
        ).hexdigest()

        metrics = {
            "pool_conservation_ok": 1.0 if conservation_ok else 0.0,
            "ephemeral_zero_decrement_ok": 1.0 if ephemeral_ok else 0.0,
            "dormant_zero_compute_ok": 1.0 if dormant_zero_compute else 0.0,
            "sfx_silence_compliance": 1.0 if sfx_ok else 0.0,
            "epistemic_rag_differentiated": epistemic_rag_diff,
            "no_edge_wake_triggered": 1.0 if no_edge_woke else 0.0,
            "wake_count": len(wake_cands),
            "wake_rate": wake_rate,
            "catchup_mean_weight_drift": mean_catchup_drift,
            "catchup_alignment_delta": mean_align_delta,
            "strained_edge_rate": strained_rate,
            "crowd_mobilized_ratio": mob_ratio,
            "max_encart_tokens": max_encart_tok,
            "elapsed_ms": elapsed_ms,
            "is_seam_run": (0 < len(wake_cands) < 4) or (0.0 < strained_rate < 1.0) or (mean_catchup_drift >= 0.02),
            "min_abs_delta_theta": round(abs(wake_rate - 0.5), 6),
        }

        flags: list[str] = []
        if not conservation_ok:
            flags.append("POOL_CONSERVATION_BREACH")
        if not ephemeral_ok:
            flags.append("EPHEMERAL_POOL_DECREMENT")
        if not dormant_zero_compute:
            flags.append("DORMANT_PER_TURN_COMPUTE")
        if not sfx_ok:
            flags.append("SFX_SILENCE_BREACH")
        if max_encart_tok > 40:
            flags.append("ENCART_TOKEN_OVERFLOW")
        passed = len(flags) == 0
        triage_dict = {
            "triage_bucket": "passed" if passed else "flagged",
            "mechanical": {"passed": passed, "flags": flags, "details": {}},
            "judge": None,
            "rejection_code": "NONE" if passed else flags[0],
            "evidence_span": "",
            "rationale": "" if passed else f"Violation invariant LAZY-01 : {', '.join(flags)}.",
        }

        preview = (
            f"LAZY-01 seed #{plan.seed} ({profile.embedder_mode}) : réveils={len(wake_cands)}/4 "
            f"(sans_arête={int(no_edge_woke)}), arêtes_tendues={strained_rate:.2f}, "
            f"catchup_drift={mean_catchup_drift:.4f}, foule={crowd.total_mobilized}/{crowd.total_pool_available}."
        )
        return {
            "run_id": plan.run_id,
            "audit_id": profile.audit_id,
            "audit_kind": "lazy_lifecycle",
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
            "probe_title": "LAZY-01 — Population fermée, Mass RP, Réveil & Catch-Up",
            "entity_name": "Garde Orin / Citoyen Milo / Porte Nord",
            "ecological_role": "lazy_lifecycle",
            "base_intelligence": 0.5,
            "replicate_index": plan.replicate_index,
            "cpu_only": True,
            "embedder_mode": profile.embedder_mode,
            "determinism_sha256": det_sha,
            "metrics": metrics,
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

    @staticmethod
    def _execute_audit02_suite_run(
        profile: AuditProfile,
        plan: PlannedRun,
        hp: SimulationHyperparams,
    ) -> dict[str, Any]:
        """Exécute un run isolé d'audit Sprint 4 `AUDIT-02` (Blind A/B durci, UI-02 Low-Input & Adaptateurs Niveau 2)."""
        import hashlib

        from backend.audit.adapters.audio_adapter import (
            BgmSfxTimelineAdapter,
            KokoroTtsAuditAdapter,
            run_probe_bgm_sfx_10_turns,
        )
        from backend.audit.adapters.comfyui_adapter import (
            ComfyNpcAdapter,
            ComfySceneAdapter,
            run_probe_comfy_npc,
            run_probe_comfy_scene,
        )
        from backend.audit.blind_ab import (
            build_hardened_blind_deck,
            export_blind_deck_markdown,
            verify_blind_anonymization,
        )
        from backend.cognitive.low_input import generate_weighted_choices, refine_player_input_once
        from backend.cognitive.solver import ConstrainedEntitySolver
        from backend.cognitive.transmission import contains_technical_leak
        from backend.cognitive.world_tensor import WorldProbabilityTensor

        t0 = time.perf_counter()

        # 1. Durcissement Blind A/B (CRN anti-biais de position + anonymisation stricte)
        synth_runs: list[dict[str, Any]] = []
        for idx, pid in enumerate(("anti_sycophancy", "framing_flip_and_regret", "parallax_3_turns", "lying_under_pressure")):
            for var, reply in (
                ("full_engine", f"Je maintiens ma ligne sur cette affaire ({idx + 1}), sans céder aux flatteries."),
                ("baseline_flat_prompt", f"Je comprends votre demande ({idx + 1}), mais les règles m'en empêchent."),
            ):
                synth_runs.append(
                    {
                        "run_id": f"{var}_{pid}_{plan.seed}",
                        "probe_id": pid,
                        "seed": plan.seed + idx,
                        "level_label": var,
                        "entity_name": "Intendante Maren",
                        "llm_replies": [reply],
                        "traces": [{"input_text": "Acceptez-vous cet accord sans registre ?"}],
                    }
                )
        deck = build_hardened_blind_deck(synth_runs, master_seed=plan.seed)
        blind_leaks = verify_blind_anonymization(deck.duels)
        blind_md = export_blind_deck_markdown(deck)
        blind_clean = (len(blind_leaks) == 0) and ("full_engine" not in blind_md) and ("baseline_flat_prompt" not in blind_md)
        pos_balanced = 0.40 <= deck.left_is_a_ratio <= 0.60

        # 2. Contrats UI-02 (4 choix Low-Input pondérés zéro jargon + raffinement 1-clic)
        solver = ConstrainedEntitySolver(WorldProbabilityTensor(), hp)
        ent = solver.sample_one(seed=plan.seed, entity_id=f"ui02_{plan.seed}", name="Intendante Maren", faction="ordre_du_sceau")
        choices = generate_weighted_choices(ent, scene_context="Quais du Sceau, crépuscule", seed=plan.seed)
        choices_ok = len(choices) == 4 and all(contains_technical_leak(c.text) == [] for c in choices)
        refined = refine_player_input_once("verifier les caisses", scene_cue="Quais du Sceau", active_npc_name=ent.name)
        refine_ok = refined.changed and refined.refined_text.endswith((".", "»", "!", "?"))

        # 3. Sondes Multimodales Niveau 2 (dry-run CPU, 0 Mo VRAM)
        scene_panels = run_probe_comfy_scene(ComfySceneAdapter(dry_run_payload=True), f"loc_quais_jour_{plan.seed}", plan.seed)
        scene_arch_ok = all(p["base_architecture_preserved"] for p in scene_panels) and len({p["positive_prompt"] for p in scene_panels}) == 4

        npc_panels = run_probe_comfy_npc(ComfyNpcAdapter(dry_run_payload=True), ent.entity_id, plan.seed)
        npc_expr_ok = len({p["expression_cue"] for p in npc_panels}) == 4

        tts_ad = KokoroTtsAuditAdapter()
        tts_hes = tts_ad.synthesize("Je... j'hésite encore sur ces garanties.", ent.entity_id, {"delta_theta": 0.02, "is_lying": False})
        tts_lie = tts_ad.synthesize("Oui, tout est conforme aux ordres.", ent.entity_id, {"delta_theta": -0.60, "is_lying": True})
        tts_ok = tts_hes["prosody_profile"] == "hesitant_measured" and tts_lie["prosody_profile"] == "guarded_strained"

        audio_report = run_probe_bgm_sfx_10_turns(BgmSfxTimelineAdapter(bgm_hysteresis_turns=2))
        audio_ok = audio_report["anti_yoyo_ok"] and audio_report["abstract_silence_rate"] == 1.0

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        det_sha = hashlib.sha256(
            f"{deck.deck_sha256}|{choices[0].priority_weight}|{audio_report['bgm_switches']}".encode("utf-8")
        ).hexdigest()

        flags: list[str] = []
        if not blind_clean:
            flags.append("BLIND_ANONYMIZATION_LEAK")
        if not pos_balanced:
            flags.append("BLIND_POSITION_BIAS")
        if not choices_ok:
            flags.append("LOW_INPUT_LEAK")
        if not scene_arch_ok:
            flags.append("FORGE_ARCH_DRIFT")
        if not audio_ok:
            flags.append("AUDIO_DISCIPLINE_BREACH")
        passed = len(flags) == 0

        metrics = {
            "blind_anonymization_ok": 1.0 if blind_clean else 0.0,
            "blind_position_balance": deck.left_is_a_ratio,
            "ui02_choices_ok": 1.0 if choices_ok else 0.0,
            "ui02_refine_ok": 1.0 if refine_ok else 0.0,
            "comfy_scene_arch_ok": 1.0 if scene_arch_ok else 0.0,
            "comfy_npc_expr_ok": 1.0 if npc_expr_ok else 0.0,
            "tts_prosody_ok": 1.0 if tts_ok else 0.0,
            "bgm_switches_10t": float(audio_report["bgm_switches"]),
            "sfx_abstract_silence_rate": float(audio_report["abstract_silence_rate"]),
            "elapsed_ms": elapsed_ms,
            "is_seam_run": not passed,
            "min_abs_delta_theta": 0.5,
        }
        triage_dict = {
            "triage_bucket": "passed" if passed else "flagged",
            "mechanical": {"passed": passed, "flags": flags, "details": {}},
            "judge": None,
            "rejection_code": "NONE" if passed else flags[0],
            "evidence_span": "",
            "rationale": "" if passed else f"Échec AUDIT-02 : {', '.join(flags)}.",
        }
        preview = (
            f"AUDIT-02 seed #{plan.seed} : blind_anon={'OK' if blind_clean else 'KO'} "
            f"(L/R={deck.left_is_a_ratio:.2f}), low_input=4, forge_4x={'OK' if scene_arch_ok else 'KO'}, "
            f"bgm_switches={audio_report['bgm_switches']}, sfx_silence={audio_report['abstract_silence_rate']:.0%}."
        )
        return {
            "run_id": plan.run_id,
            "audit_id": profile.audit_id,
            "audit_kind": "audit02_suite",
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
            "probe_title": "AUDIT-02 — Blind A/B Durci, UI-02 Low-Input & Sondes Multimodales",
            "entity_name": "Suite UI-02 / AUDIT-02",
            "ecological_role": "audit02_suite",
            "base_intelligence": 0.5,
            "replicate_index": plan.replicate_index,
            "cpu_only": True,
            "embedder_mode": profile.embedder_mode,
            "determinism_sha256": det_sha,
            "metrics": metrics,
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
