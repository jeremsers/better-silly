"""Point d'entrée CLI d'audit monorepo (enregistre `rpg_engine` et `exocortex` sans couplage inter-apps)."""

from __future__ import annotations

import sys

from apps.exocortex.audit_executors import register_exocortex_audit_executors
from apps.rpg_engine.audit_executors import register_rpg_audit_executors
from packages.audit_harness.cli import *  # noqa: F401,F403
from packages.audit_harness.cli import main as _harness_main


def main(argv: list[str] | None = None) -> int:
    register_rpg_audit_executors()
    register_exocortex_audit_executors()
    return _harness_main(argv)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
