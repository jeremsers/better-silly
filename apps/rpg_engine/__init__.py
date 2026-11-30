"""apps/rpg_engine — Application Better-Silly (TAX-01, CIV-01, LAZY-01, SFX-01, UI-02)."""

from apps.rpg_engine.app import RPG_DATA_DIR, create_rpg_app, default_rpg_data_paths
from apps.rpg_engine.audit_executors import register_rpg_audit_executors

__all__ = [
    "RPG_DATA_DIR",
    "create_rpg_app",
    "default_rpg_data_paths",
    "register_rpg_audit_executors",
]
