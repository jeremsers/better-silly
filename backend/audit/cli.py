"""Shim de compatibilité vers `apps.rpg_engine.audit_cli` (monorepo v2.1.0 — source unique de vérité)."""

from __future__ import annotations

from apps.rpg_engine.audit_cli import *  # noqa: F401, F403

import sys

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
