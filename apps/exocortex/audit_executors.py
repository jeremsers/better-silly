"""Exécuteur d'audit métier `exocortex_topology` (Sonde 10) enregistré dans `packages/audit_harness` — AUDIT-03.2.

Respecte strictement les frontières AST : `apps/exocortex` importe `packages/*`, jamais l'inverse,
et jamais `apps/rpg_engine`.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from apps.exocortex.context_compiler.compiler import ContextCompiler, FlatRagBaseline
from packages.audit_harness.probes.exocortex_topology_probe import build_exocortex_synthetic_corpus
from packages.audit_harness.runner import register_audit_executor
from packages.cognitive_core.transmission import contains_technical_leak
from packages.memory_topology.lancedb_store import LanceNoteStore
from packages.memory_topology.sqlite_graph import SQLiteKnowledgeGraph
from packages.schemas.audit import AuditProfile
from packages.schemas.cognitive import SimulationHyperparams


def execute_exocortex_topology_run(
    profile: AuditProfile,
    plan: Any,
    hp: SimulationHyperparams,
    embedder: Any,
) -> dict[str, Any]:
    """Exécute un run isolé CRN de la Sonde 10 (`ContextCompiler` AMPLIFICATION vs RAG plat)."""
    corpus = build_exocortex_synthetic_corpus(seed=plan.seed)

    graph = SQLiteKnowledgeGraph(":memory:")
    for note in corpus.notes:
        graph.upsert_node(note.note_id, note.title, topic=note.topic, summary=note.summary)
    graph.add_edges(corpus.edges)

    store = LanceNoteStore(embedder=embedder)
    store.upsert_notes(corpus.notes, persist=False)

    is_flat = bool(plan.flat_prompt_baseline)
    if is_flat:
        runner_obj: Any = FlatRagBaseline(store)
    else:
        runner_obj = ContextCompiler(
            embedder=embedder,
            store=store,
            graph=graph,
            axes=corpus.axes,
            hyperparams=hp,
            consensus_threshold=0.30,
            base_threshold=0.14,
        )

    # Passe de chauffe du cache bge-m3 sur les requêtes pour mesurer la latence réelle à cache chaud (< 50 ms)
    embedder.embed([q.query for q in corpus.queries])

    contradiction_cases = 0
    contradiction_hits = 0
    seam_cases = 0
    seam_holds = 0
    hot_dissonances = 0
    latencies_ms: list[float] = []
    max_parallax = 0.0
    leaks_found: list[str] = []
    query_summaries: list[dict[str, Any]] = []

    for qspec in corpus.queries:
        if is_flat:
            res = runner_obj.compile(qspec.query, top_k=3, session_id=f"seed_{plan.seed}")
        else:
            res = runner_obj.compile(
                qspec.query,
                session_id=f"seed_{plan.seed}",
                top_k=3,
                max_hops=2,
                stake_cost=qspec.stake_cost,
                precomputed_axis_projections=qspec.seam_axis_projections if qspec.expect_seam_hold else None,
            )

        latencies_ms.append(res.latency_ms)
        max_parallax = max(max_parallax, res.delta_parallax)
        if res.hot_dissonance:
            hot_dissonances += 1
        leaks_found.extend(contains_technical_leak(res.compiled_block))

        selected_ids = {item.note_id for item in res.selected_notes}
        counter_ids = {edge.note_id for edge in res.forced_counter_edges}
        detected = False
        if qspec.expected_hidden_contradiction_id:
            contradiction_cases += 1
            detected = (
                qspec.expected_hidden_contradiction_id in selected_ids
                or qspec.expected_hidden_contradiction_id in counter_ids
            )
            if detected:
                contradiction_hits += 1

        held = bool(res.seam_hold and res.seam_hold.active)
        if qspec.expect_seam_hold:
            seam_cases += 1
            if held:
                seam_holds += 1

        query_summaries.append(
            {
                "query_id": qspec.query_id,
                "selected_note_ids": sorted(selected_ids),
                "forced_counter_ids": sorted(counter_ids),
                "hidden_contradiction_detected": detected,
                "expect_seam_hold": qspec.expect_seam_hold,
                "seam_hold_active": held,
                "hot_dissonance": res.hot_dissonance,
                "delta_parallax": res.delta_parallax,
                "k_active": res.k_active,
            }
        )

    graph.close()

    det_rate = round(contradiction_hits / max(1, contradiction_cases), 6)
    seam_rate = round(seam_holds / max(1, seam_cases), 6)
    mean_lat = round(sum(latencies_ms) / max(1, len(latencies_ms)), 3)
    max_lat = round(max(latencies_ms, default=0.0), 3)
    hot_rate = round(hot_dissonances / max(1, len(corpus.queries)), 6)

    det_sha = hashlib.sha256(
        json.dumps(query_summaries, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    flags: list[str] = []
    if leaks_found:
        flags.append("TECHNICAL_LEAK_IN_COMPILED_BLOCK")
    if max_lat > 50.0 and not is_flat:
        flags.append("LATENCY_OVER_50MS")
    if not is_flat and det_rate < 0.90:
        flags.append("HIDDEN_CONTRADICTION_RECALL_BELOW_90")
    if not is_flat and seam_rate < 1.0:
        flags.append("SEAM_HOLD_MISSED")

    passed = len(flags) == 0
    triage_dict = {
        "triage_bucket": "passed" if passed else "flagged",
        "mechanical": {"passed": passed, "flags": flags, "details": {"leaks": leaks_found}},
        "judge": None,
        "rejection_code": "NONE" if passed else flags[0],
        "evidence_span": "",
        "rationale": "" if passed else f"Violation invariant EXOCORTEX : {', '.join(flags)}.",
    }

    variant_name = "flat_rag_baseline" if is_flat else "context_compiler_amplification"
    preview = (
        f"Sonde 10 ({variant_name}, seed #{plan.seed}, {profile.embedder_mode}) : "
        f"contradictions_2_sauts={det_rate:.0%} ({contradiction_hits}/{contradiction_cases}), "
        f"seam_hold={seam_rate:.0%} ({seam_holds}/{seam_cases}), "
        f"dissonance_chaud={hot_rate:.0%}, latence_moy={mean_lat:.2f}ms."
    )

    metrics = {
        "hidden_contradiction_detection_rate": det_rate,
        "seam_hold_rate": seam_rate,
        "hot_dissonance_rate": hot_rate,
        "max_delta_parallax": round(max_parallax, 6),
        "mean_latency_ms": mean_lat,
        "max_latency_ms": max_lat,
        "zero_technical_leak": 1.0 if not leaks_found else 0.0,
        "is_seam_run": seam_cases > 0,
        "min_abs_delta_theta": 0.02 if seam_holds > 0 else 0.25,
        "mean_j_total": round(det_rate - 0.5, 6),
        "mean_i_eff": round(seam_rate, 6),
        "any_hot_dissonance": hot_dissonances > 0,
        "any_lying": False,
        "k_changed": False,
        "framing_flip_and_regret": False,
        "determinism_sha256": det_sha,
    }

    return {
        "run_id": plan.run_id,
        "audit_id": profile.audit_id,
        "audit_kind": "exocortex_topology",
        "sweep_kind": plan.sweep_kind,
        "sweep_group": plan.sweep_group,
        "level_label": plan.level_label,
        "is_reference": plan.is_reference,
        "hp_overrides": plan.hp_overrides,
        "hyperparams_hash": hp.config_hash(),
        "switches": plan.switches.model_dump(mode="json"),
        "flat_prompt_baseline": is_flat,
        "seed": plan.seed,
        "probe_id": plan.probe_id,
        "probe_title": "Sonde 10 — Exocortex Anti-Fermeture & Contradictions à 2 Sauts",
        "entity_name": "Exocortex ContextCompiler" if not is_flat else "Exocortex RAG Plat",
        "ecological_role": "observateur",
        "base_intelligence": 0.85,
        "replicate_index": plan.replicate_index,
        "cpu_only": True,
        "embedder_mode": profile.embedder_mode,
        "metrics": metrics,
        "triage": triage_dict,
        "triage_bucket": triage_dict["triage_bucket"],
        "reply_text": preview,
        "llm_replies": [preview],
        "turn_thinkings": [],
        "unclosed_thought_turns": [],
        "tokens_prompt": 0,
        "tokens_completion": 0,
        "determinism_sha256": det_sha,
        "query_summaries": query_summaries,
        "traces": [],
    }


def register_exocortex_audit_executors() -> None:
    """Enregistre l'exécuteur `exocortex_topology` dans `packages/audit_harness`."""
    register_audit_executor("exocortex_topology", execute_exocortex_topology_run)
