"""Point d'entrée CLI d'audit RPG (enregistre `civ_simulation` puis délègue à `packages.audit_harness.cli`)."""

from __future__ import annotations

import sys

from apps.rpg_engine.audit_executors import register_rpg_audit_executors
from packages.audit_harness.cli import archive_campaign_reports, build_parser, main as _harness_main


def main(argv: list[str] | None = None) -> int:
    register_rpg_audit_executors()
    return _harness_main(argv)


__all__ = ["archive_campaign_reports", "build_parser", "main"]


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
