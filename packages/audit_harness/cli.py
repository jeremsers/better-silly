"""Interface en ligne de commande du banc d'audit modulaire — AUDIT-01.

Usage :
  python -m backend.audit.cli --profile audits/profiles/sprint1_cpu_calibration.yaml --dry-run
  python -m backend.audit.cli --profile audits/profiles/sprint1_cpu_calibration.yaml
  python -m backend.audit.cli --profile audits/profiles/sprint1_cpu_calibration.yaml --resume-dir audits/runs/<dir>
  python -m backend.audit.cli --compile-only audits/runs/<dir>
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from packages.audit_harness.aggregator import aggregate_campaign_dir, load_runs_jsonl
from packages.audit_harness.blind_ab import export_unified_blind_human_review
from packages.audit_harness.html_compiler import compile_campaign_html
from packages.audit_harness.md_exporter import export_campaign_markdown
from packages.audit_harness.planner import AuditPlanner
from packages.schemas.audit import AuditProfile
from packages.audit_harness.runner import AuditRunner

ARCHIVE_ARTIFACTS = (
    "profile.yaml",
    "summary.json",
    "seam_cases_sample.jsonl",
    "pytest_summary.txt",
    "transmission.md",
    "report.html",
    "BLIND_AB_HUMAN_REVIEW.md",
    "blind_ab_sealed_key.json",
)


def archive_campaign_reports(run_dir: Path, profile: AuditProfile) -> Path | None:
    """Archive de manière NON-DESTRUCTIVE les livrables compacts sous
    `roadmap/audit/<gen>/<sprint_slug>/<run_dir.name>/` (ex. `roadmap/audit/v2/sprint_2_civ01/...`).

    L'horodatage `YYYYMMDD_HHMMSS_<audit_id>` (plus suffixe embedder si `bge_m3` en CPU pur)
    garantit qu'aucun rapport d'audit précédent n'est jamais écrasé.
    """
    if not profile.archive_root:
        return None
    folder_name = run_dir.name
    if profile.cpu_only and profile.embedder_mode != "mock" and not folder_name.endswith(f"_{profile.embedder_mode}"):
        folder_name = f"{folder_name}_{profile.embedder_mode}"
    dest = (
        Path(profile.archive_root)
        / profile.resolved_archive_generation()
        / profile.resolved_sprint_slug()
        / folder_name
    )
    dest.mkdir(parents=True, exist_ok=True)
    for name in ARCHIVE_ARTIFACTS:
        src = run_dir / name
        if src.exists():
            shutil.copy2(src, dest / name)
    return dest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m backend.audit.cli",
        description="Banc d'audit scientifique modulaire v2.0.0 (CPU pur ou gemma-4).",
    )
    parser.add_argument("--profile", type=str, help="Chemin du profil YAML/JSON d'audit.")
    parser.add_argument("--dry-run", action="store_true", help="Estime les runs/appels/durée sans exécuter (< 1 s).")
    parser.add_argument("--cpu-only", action="store_true", help="Force l'exécution CPU pure (0 appel LLM, 0 Mo VRAM).")
    parser.add_argument("--llm", action="store_true", help="Active les appels gemma-4 (llama-server).")
    parser.add_argument("--embedder", choices=("mock", "bge_m3"), help="Surcharge le provider d'embeddings CPU.")
    parser.add_argument("--resume-dir", type=str, help="Dossier de campagne existant à reprendre au run N+1.")
    parser.add_argument("--output-root", type=str, help="Dossier racine des campagnes (défaut: audits/runs).")
    parser.add_argument(
        "--no-archive",
        action="store_true",
        help="Désactive la copie dans roadmap/audit/<gen>/<sprint_slug>/.",
    )
    parser.add_argument("--compile-only", type=str, help="Re-agrège summary.json et régénère report.html sur un dossier.")
    parser.add_argument("--blind-queue-size", type=int, default=30, help="Nombre de cas dans l'Onglet 3 Blind A/B.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.compile_only:
        cdir = Path(args.compile_only)
        summary, seam_cases = aggregate_campaign_dir(cdir)
        report_path = compile_campaign_html(cdir, blind_queue_size=args.blind_queue_size)
        md_path = export_campaign_markdown(cdir)
        print(f"Agrégation terminée : {cdir / 'summary.json'} ({summary['campaign_health']['total_runs']} runs)")
        print(f"Coutures extraites  : {cdir / 'seam_cases_sample.jsonl'} ({len(seam_cases)} cas)")
        print(f"Transmission MD     : {md_path}")
        print(f"Rapport HTML généré : {report_path}")
        return 0

    if not args.profile:
        parser.error("--profile est requis (ou utilisez --compile-only <dossier>).")

    profile = AuditProfile.from_file(args.profile)
    updates: dict[str, object] = {}
    if args.cpu_only:
        updates["cpu_only"] = True
    if args.llm:
        updates["cpu_only"] = False
    if args.embedder:
        updates["embedder_mode"] = args.embedder
    if args.output_root:
        updates["output_root"] = args.output_root
    if updates:
        profile = profile.model_copy(update=updates)

    planner = AuditPlanner()
    if args.dry_run:
        summary = planner.dry_run(profile)
        print(summary.format_report())
        return 0

    runner = AuditRunner(planner=planner)
    result = runner.execute(
        profile,
        resume_dir=args.resume_dir,
        output_root=Path(profile.output_root),
    )
    summary, seam_cases = aggregate_campaign_dir(result.run_dir)
    if profile.audit_kind == "steering_blind_ab":
        raw_runs = load_runs_jsonl(result.run_dir / "runs.jsonl")
        blind_integrity = export_unified_blind_human_review(raw_runs, result.run_dir)
        summary["blind_human_review_pending"] = True
        summary["blind_deck_integrity"] = blind_integrity
        (result.run_dir / "summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    report_path = compile_campaign_html(result.run_dir, blind_queue_size=args.blind_queue_size)
    md_path = export_campaign_markdown(result.run_dir)
    archived_dir = None if args.no_archive else archive_campaign_reports(result.run_dir, profile)

    print(f"Campagne terminée : {result.run_dir}")
    print(
        f"Runs exécutés : {result.executed_now} (repris/ignorés : {result.skipped_resumed}, "
        f"total planifié : {result.total_planned}) en {result.elapsed_s:.2f} s"
    )
    print(f"Cache embeddings : hits={result.cache_hits}, misses={result.cache_misses}")
    print(f"Diagnostics OFAT : {summary['campaign_health'].get('label_counts', {})}")
    print(f"Artefacts :")
    print(f"  - {result.run_dir / 'profile.yaml'}")
    print(f"  - {result.run_dir / 'runs.jsonl'}")
    print(f"  - {result.run_dir / 'summary.json'}")
    print(f"  - {result.run_dir / 'seam_cases_sample.jsonl'} ({len(seam_cases)} cas)")
    print(f"  - {md_path}")
    print(f"  - {report_path}")
    if archived_dir is not None:
        print(f"Archive versionnée : {archived_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
