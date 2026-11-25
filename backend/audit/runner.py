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
