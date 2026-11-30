"""Shim de compatibilité vers `packages.audit_harness.md_exporter` (monorepo v2.1.0 — source unique de vérité)."""

from __future__ import annotations

from packages.audit_harness.md_exporter import *  # noqa: F401, F403

import sys

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
