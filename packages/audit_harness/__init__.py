"""packages/audit_harness — Banc d'audit CRN modulaire, triage, Blind A/B & export Markdown (0 Mo VRAM CPU)."""

from packages.audit_harness.aggregator import aggregate_campaign_dir, aggregate_runs, classify_hyperparam, load_runs_jsonl
from packages.audit_harness.blind_ab import (
    BlindDuelCard,
    BlindReviewDeck,
    BlindVote,
    build_hardened_blind_deck,
    export_blind_deck_markdown,
    score_blind_votes,
    verify_blind_anonymization,
)
from packages.audit_harness.html_compiler import compile_campaign_html, compile_html_report
from packages.audit_harness.md_exporter import (
    export_campaign_markdown,
    export_sprint_transmission_bundle,
    export_sprint_unified_output,
    validate_markdown_tables,
)
from packages.audit_harness.planner import AuditPlanner, PlannedRun
from packages.audit_harness.runner import AuditRunner, CampaignRunResult, register_audit_executor

__all__ = [
    "AuditPlanner",
    "AuditRunner",
    "BlindDuelCard",
    "BlindReviewDeck",
    "BlindVote",
    "CampaignRunResult",
    "PlannedRun",
    "aggregate_campaign_dir",
    "aggregate_runs",
    "build_hardened_blind_deck",
    "classify_hyperparam",
    "compile_campaign_html",
    "compile_html_report",
    "export_blind_deck_markdown",
    "export_campaign_markdown",
    "export_sprint_transmission_bundle",
    "export_sprint_unified_output",
    "load_runs_jsonl",
    "register_audit_executor",
    "score_blind_votes",
    "validate_markdown_tables",
    "verify_blind_anonymization",
]
