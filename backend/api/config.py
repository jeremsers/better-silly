"""Panneau de contrôle modulaire global (MVP-01) — `GET/PATCH /config/modules`.

Interrupteurs à chaud des modules optionnels (B-Sublimator, C-Pacing, D-Critic, E-World Updater, F-TTS,
F-Visuals) et bascule du profil de routage (Local Slot / Cloud API / Manuel) sans redémarrage. Les surcharges
sont persistées dans `MODULE_CONTROLS_PATH` (hors de la matrice versionnée) et survivent au hot-reload de
`routing_matrix.json`. Tous modules optionnels coupés = « mode pur » : tour narratif direct, DAG inchangé.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from backend.config import (
    MODULE_CATALOG,
    OPTIONAL_MODULES,
    CloudApiProfile,
    ConfigManager,
    ModuleControl,
    ModuleControlError,
    available_modes,
    profile_mode,
)
from backend.router.provider_router import ProviderRouter, breaker_key
from backend.themes import load_theme_packages

router = APIRouter(tags=["config"])


class ModulesPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    modules: dict[str, ModuleControl] = Field(default_factory=dict)
    reset: bool = False  # efface toutes les surcharges avant d'appliquer `modules`


def _profile(profile: Any, manager: ConfigManager) -> dict[str, Any] | None:
    if profile is None:
        return None
    data = profile.model_dump(mode="json") | {"profile_id": profile.profile_id, "mode": profile_mode(profile)}
    if isinstance(profile, CloudApiProfile):
        data["api_key_configured"] = manager.settings.api_key_for(profile.provider) is not None
    return data


def describe_modules(request: Request) -> dict[str, Any]:
    manager: ConfigManager = request.app.state.config
    llm_router: ProviderRouter = request.app.state.router
    snapshot = manager.snapshot
    breakers = llm_router.breakers.state()
    catalog_order = {module_id: index for index, module_id in enumerate(MODULE_CATALOG)}
    modules = []
    for module_id in sorted(snapshot.routing_matrix.modules, key=lambda m: (catalog_order.get(m, 99), m)):
        route = snapshot.routing_matrix.modules[module_id]
        base = snapshot.file_matrix.modules.get(module_id, route)
        spec = MODULE_CATALOG.get(module_id)
        entry: dict[str, Any] = {
            "module_id": module_id,
            "label": spec.label if spec else module_id,
            "optional": bool(spec and spec.optional),
            "enabled": route.enabled,
            "mode": profile_mode(route.primary),
            "available_modes": available_modes(module_id, base),
            "primary": _profile(route.primary, manager),
            "fallback": _profile(route.fallback, manager),
            "overridden": module_id in snapshot.controls.modules,
            "breaker": breakers.get(breaker_key(route.primary)),
        }
        if module_id == "module_f_tts":
            entry["runtime"] = {"engine_loaded": request.app.state.tts is not None}
        modules.append(entry)
    present = [m for m in OPTIONAL_MODULES if m in snapshot.routing_matrix.modules]
    return {
        "config_version": snapshot.version,
        "pure_mode": bool(present) and not any(snapshot.routing_matrix.is_enabled(m) for m in present),
        "modules": modules,
        "breakers": breakers,
        "cloud_defaults": {"provider": manager.settings.cloud_default_provider,
                           "model": manager.settings.cloud_default_model},
    }


@router.get("/config/modules")
def get_modules(request: Request) -> dict[str, Any]:
    return describe_modules(request)


@router.patch("/config/modules")
def patch_modules(payload: ModulesPatch, request: Request) -> dict[str, Any]:
    manager: ConfigManager = request.app.state.config
    try:
        manager.patch_modules(payload.modules, reset=payload.reset)
    except ModuleControlError as exc:
        raise HTTPException(exc.status_code, detail={"code": exc.code, "message": exc.message}) from exc
    return describe_modules(request)


@router.post("/config/breakers/reset")
def reset_breakers(request: Request) -> dict[str, Any]:
    """Réarme tous les disjoncteurs (ex. llama-server relancé à la main)."""
    request.app.state.router.breakers.reset()
    return describe_modules(request)


@router.get("/config/themes")
def list_external_themes(request: Request) -> dict[str, Any]:
    """Thèmes externes (THEME-05) : paquets valides de `THEMES_DIR`, rejets journalisés et listés."""
    themes, rejected = load_theme_packages(request.app.state.config.settings.themes_dir)
    return {"themes": themes, "rejected": rejected}
