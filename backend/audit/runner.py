"""Shim de compatibilité vers `packages.audit_harness.runner` (monorepo v2.1.0 — source unique de vérité)."""

from __future__ import annotations

from apps.rpg_engine.audit_executors import register_rpg_audit_executors
register_rpg_audit_executors()

from packages.audit_harness.runner import *  # noqa: F401, F403
