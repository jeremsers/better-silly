"""Config Manager (CORE-01).

Charge et valide `.env` (Settings) et `config/routing_matrix.json` (RoutingMatrixConfig),
avec rechargement à chaud atomique : en cas d'échec, la configuration précédente reste active.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("orchestrator.config")

# llama-server est lancé avec --parallel 2 : seuls les slots 0 et 1 existent.
LLAMA_SERVER_PARALLEL_SLOTS = 2


# --------------------------------------------------------------------------- #
# Variables d'environnement (.env)
# --------------------------------------------------------------------------- #
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    log_level: str = "INFO"
    routing_matrix_path: Path = Path("config/routing_matrix.json")
    # Intervalle de surveillance (mtime) pour le hot-reload automatique ; 0 = désactivé.
    config_watch_interval_s: float = Field(default=2.0, ge=0.0)
    database_path: Path = Path("data/orchestrator.sqlite")
    lancedb_path: Path = Path("data/lancedb")
    grammars_dir: Path = Path("grammars")
    bge_m3_model_dir: Path = Path("models/bge-m3-onnx")
    llama_server_url: str = "http://127.0.0.1:8080"
    llama_chat_template: bool = True  # encadre le prompt par le template de chat du modèle (/apply-template)
    llama_enable_thinking: bool = False  # mode « réflexion » des modèles qui le proposent (Gemma 4…)
    http_timeout_s: float = Field(default=60.0, gt=0.0)
    # Budget de contexte (--ctx-size 24576 / --parallel 2 = 12 288 tokens par slot)
    context_tokens_per_slot: int = Field(default=12_288, gt=0)
    generation_reserve_tokens: int = Field(default=1_024, gt=0)  # sortie du Narrateur
    tail_reserve_tokens: int = Field(default=1_536, gt=0)  # Blocs 5-7, candidate_output compris
    history_max_turns: int = Field(default=24, gt=0)
    rag_top_k: int = Field(default=3, ge=0)  # M8 : Bloc 3 plafonné à 3 souvenirs (Hop 0 + Hop 1)
    critic_max_retries: int = Field(default=2, ge=0)
    sidecar_timeout_s: float = Field(default=120.0, gt=0.0)
    # TTS local CPU (MM-02) — Kokoro-82M ONNX
    tts_model_path: Path = Path("models/tts/kokoro-v1.0.onnx")
    tts_voices_path: Path = Path("models/tts/voices-v1.0.bin")
    tts_cache_dir: Path = Path("data/tts_cache")
    tts_lang: str = "fr-fr"
    tts_narrator_voice: str = "ff_siwis"
    tts_threads: int = Field(default=0, ge=0)  # threads ONNX (0 = choix d'onnxruntime)
    # Cycle de vie de llama-server (MM-04) : commande de (re)lancement après un « Pause & Forge »
    llama_server_exe: Path | None = None  # ex. tools/llama.cpp/b12032/llama-server.exe ; None => pas de relance
    llama_model_path: Path | None = None  # GGUF chargé au (re)lancement
    llama_server_autostart: bool = False  # le backend lance (et possède) llama-server au démarrage
    llama_swa_full: bool = False  # --swa-full : réutilisation totale du cache de préfixe (SWA), ≈ +0,8 Gio de VRAM
    llama_server_extra_args: str = ""  # arguments supplémentaires, séparés par des espaces
    llama_server_log: Path = Path("data/llama_server.log")
    llama_ready_timeout_s: float = Field(default=180.0, gt=0.0)  # chargement du modèle + /health 200
    # Asset Factory (MM-04) — ComfyUI headless
    comfyui_url: str = "http://127.0.0.1:8188"
    comfyui_checkpoint: str = "animagine-xl-3.1.safetensors"
    comfyui_timeout_s: float = Field(default=600.0, gt=0.0)  # durée maximale d'une forge complète
    assets_dir: Path = Path("data/assets")
    forge_vram_threshold_gb: float = Field(default=2.0, gt=0.0)  # Gio (1024³) ; plancher bureau Windows 1,15–1,50 Gio
    forge_vram_timeout_s: float = Field(default=3.0, gt=0.0)
    forge_gpu_index: int = Field(default=0, ge=0)
    # Panneau de contrôle modulaire (MVP-01) : bascules à chaud persistées hors de la matrice versionnée
    module_controls_path: Path = Path("data/module_controls.json")
    # Thèmes externes (THEME-05) : paquets JSON validés, servis par GET /config/themes
    themes_dir: Path = Path("data/themes")
    # Moteur BGM adaptatif (M7) : seuil de similarité cosinus, hystérésis, attente du Sidecar pour `bgm_cue`
    bgm_min_similarity: float = Field(default=0.50, ge=-1.0, le=1.0)
    bgm_hysteresis: float = Field(default=0.08, ge=0.0, le=1.0)
    bgm_cue_wait_s: float = Field(default=20.0, ge=0.0)
    # EXT-01 (M9) : bruitages ponctuels — banque locale, seuil de résolution, anti-spam par bruitage
    sfx_dir: Path = Path("data/audio/sfx")
    sfx_min_score: float = Field(default=0.55, ge=0.0, le=1.0)
    sfx_cooldown_s: float = Field(default=3.0, ge=0.0)
    comfyui_audio_checkpoint: str = ""  # vide : détection automatique (ACE-Step / Stable Audio) via /object_info
    cloud_default_provider: Literal["openai", "openrouter", "anthropic", "gemini"] = "openrouter"
    cloud_default_model: str = "anthropic/claude-3-5-sonnet"
    # Disjoncteur par profil : après un échec de connexion, le profil est sauté pendant ce délai
    router_breaker_cooldown_s: float = Field(default=15.0, ge=0.0)
    openai_api_key: SecretStr | None = None
    openrouter_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None

    @field_validator("openai_api_key", "openrouter_api_key", "anthropic_api_key", "gemini_api_key", mode="before")
    @classmethod
    def _empty_key_is_none(cls, value: Any) -> Any:
        return None if value == "" else value

    def api_key_for(self, provider: str) -> str | None:
        secret = getattr(self, f"{provider}_api_key", None)
        return secret.get_secret_value() if secret else None


# --------------------------------------------------------------------------- #
# Matrice de routage (routing_matrix.json)
# --------------------------------------------------------------------------- #
class _Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class LocalLlamaServerProfile(_Profile):
    type: Literal["local_llama_server"]
    # None => id_slot omis : llama-server répartit dynamiquement (Multi-Roll, DAG-03).
    slot: int | None = Field(default=None, ge=0, lt=LLAMA_SERVER_PARALLEL_SLOTS)
    temperature: float = Field(default=0.8, ge=0.0, le=2.0)
    gbnf_grammar: str | None = None
    max_tokens: int | None = Field(default=None, gt=0)

    @property
    def profile_id(self) -> str:
        return f"local_llama_server_slot_{self.slot}" if self.slot is not None else "local_llama_server_dynamic"


class CloudApiProfile(_Profile):
    type: Literal["cloud_api"]
    provider: Literal["openai", "openrouter", "anthropic", "gemini"]
    model: str = Field(min_length=1)
    temperature: float = Field(default=0.8, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, gt=0)
    base_url: str | None = None

    @property
    def profile_id(self) -> str:
        return f"cloud_api_{self.provider}"


class LocalCpuOnnxProfile(_Profile):
    type: Literal["local_cpu_onnx"]
    engine: str = Field(min_length=1)

    @property
    def profile_id(self) -> str:
        return f"local_cpu_onnx_{self.engine}"


class SotaManualExportProfile(_Profile):
    type: Literal["sota_manual_export"]
    provider: str = Field(min_length=1)

    @property
    def profile_id(self) -> str:
        return f"sota_manual_export_{self.provider}"


class LocalComfyuiProfile(_Profile):
    """Générateur d'assets visuels (Asset Factory, MM-04) : jamais routé par le bus LLM."""

    type: Literal["local_comfyui"]
    checkpoint: str | None = None

    @property
    def profile_id(self) -> str:
        return "local_comfyui"


ProviderProfile = Annotated[
    Union[LocalLlamaServerProfile, CloudApiProfile, LocalCpuOnnxProfile, SotaManualExportProfile,
          LocalComfyuiProfile],
    Field(discriminator="type"),
]


class ModuleRoute(_Profile):
    primary: ProviderProfile
    fallback: ProviderProfile | None = None
    enabled: bool = True  # MVP-01 : un module désactivé est contourné, jamais appelé


class RoutingMatrixConfig(_Profile):
    modules: dict[str, ModuleRoute]

    def is_enabled(self, module_id: str) -> bool:
        """Un module est actif s'il est déclaré dans la matrice et non désactivé (panneau de contrôle)."""
        route = self.modules.get(module_id)
        return route is not None and route.enabled

    @field_validator("modules")
    @classmethod
    def _non_empty(cls, modules: dict[str, ModuleRoute]) -> dict[str, ModuleRoute]:
        if not modules:
            raise ValueError("routing matrix must declare at least one module")
        return modules


# --------------------------------------------------------------------------- #
# Config Manager
# --------------------------------------------------------------------------- #
class ConfigError(Exception):
    def __init__(self, code: str, message: str, path: Path | None = None, details: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path
        self.details = details

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "path": str(self.path) if self.path else None,
            "details": self.details,
        }


# --------------------------------------------------------------------------- #
# Panneau de contrôle modulaire (MVP-01) : surcouche de bascules à chaud
# --------------------------------------------------------------------------- #
RoutingMode = Literal["local", "cloud", "manual"]
ROUTING_MODES: tuple[str, ...] = ("local", "cloud", "manual")


@dataclass(frozen=True)
class ModuleSpec:
    module_id: str
    label: str
    optional: bool  # interrupteur marche/arrêt (le Narrateur et le Forgeur ne se coupent pas)
    llm: bool  # routable Local Slot / Cloud API
    slot: int | None = None  # profil local synthétisé si la matrice n'en déclare pas
    grammar: str | None = None


MODULE_CATALOG: dict[str, ModuleSpec] = {spec.module_id: spec for spec in (
    ModuleSpec("module_a_forge", "A — Forgeur d'entités", optional=False, llm=True, slot=0),
    ModuleSpec("module_b_sublimator", "B — Sublimateur", optional=True, llm=True, slot=0),
    ModuleSpec("module_c_narrator", "C — Narrateur", optional=False, llm=True, slot=0,
               grammar="narrative_jsonl.gbnf"),
    ModuleSpec("module_c_pacing", "C — Directeur de Tension", optional=True, llm=True, slot=1,
               grammar="pacing_directive.gbnf"),
    ModuleSpec("module_d_critic", "D — Critic", optional=True, llm=True, slot=0, grammar="critic_verdict.gbnf"),
    ModuleSpec("module_e_world_updater", "E — World Updater", optional=True, llm=True, slot=1,
               grammar="json_merge_patch.gbnf"),
    ModuleSpec("module_f_tts", "F — TTS", optional=True, llm=False),
    ModuleSpec("module_f_visuals", "F — Visuals", optional=True, llm=False),
    ModuleSpec("module_f_bgm", "F — BGM", optional=True, llm=False),
    ModuleSpec("module_f_sfx", "F — SFX", optional=True, llm=False),
)}
OPTIONAL_MODULES: tuple[str, ...] = tuple(m for m, spec in MODULE_CATALOG.items() if spec.optional)


class CloudChoice(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: Literal["openai", "openrouter", "anthropic", "gemini"]
    model: str = Field(min_length=1, max_length=200)


class ModuleControl(BaseModel):
    """Surcharge d'un module : `None` = valeur de la matrice versionnée."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool | None = None
    mode: RoutingMode | None = None
    cloud: CloudChoice | None = None  # provider/modèle Cloud explicite (implique `mode = "cloud"`)


class ModuleControls(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = 1
    modules: dict[str, ModuleControl] = Field(default_factory=dict)


class ModuleControlError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 422):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def profile_mode(profile: Any) -> str:
    if isinstance(profile, CloudApiProfile):
        return "cloud"
    if isinstance(profile, SotaManualExportProfile):
        return "manual"
    return "local"


def _dispatchable(profile: Any) -> bool:
    return isinstance(profile, (LocalLlamaServerProfile, CloudApiProfile))


def available_modes(module_id: str, route: ModuleRoute) -> list[str]:
    """Local / Cloud pour tout module LLM ; Manuel si la matrice déclare un export SOTA manuel."""
    profiles = [p for p in (route.primary, route.fallback) if p is not None]
    modes = {profile_mode(p) for p in profiles}
    spec = MODULE_CATALOG.get(module_id)
    if (spec is not None and spec.llm) or any(_dispatchable(p) for p in profiles):
        modes |= {"local", "cloud"}
    return [mode for mode in ROUTING_MODES if mode in modes]


def _temperature(route: ModuleRoute) -> float:
    for profile in (route.primary, route.fallback):
        if profile is not None and hasattr(profile, "temperature"):
            return profile.temperature
    return 0.8


def _profile_for(module_id: str, route: ModuleRoute, mode: str, cloud: CloudChoice | None,
                 settings: Settings) -> Any:
    candidates = [p for p in (route.primary, route.fallback) if p is not None]
    if mode == "cloud" and cloud is not None:
        base = next((p for p in candidates if isinstance(p, CloudApiProfile)), None)
        return CloudApiProfile(type="cloud_api", provider=cloud.provider, model=cloud.model,
                               temperature=_temperature(route), max_tokens=base.max_tokens if base else None,
                               base_url=base.base_url if base and base.provider == cloud.provider else None)
    for profile in candidates:
        if profile_mode(profile) == mode:
            return profile
    spec = MODULE_CATALOG.get(module_id)
    if mode == "local":
        return LocalLlamaServerProfile(type="local_llama_server", slot=spec.slot if spec else 0,
                                       temperature=_temperature(route), gbnf_grammar=spec.grammar if spec else None)
    if mode == "cloud":
        return CloudApiProfile(type="cloud_api", provider=settings.cloud_default_provider,
                               model=settings.cloud_default_model, temperature=_temperature(route))
    raise ModuleControlError("MODE_NOT_AVAILABLE", f"mode '{mode}' is not available for {module_id}")


def apply_control(module_id: str, route: ModuleRoute, control: ModuleControl, settings: Settings) -> ModuleRoute:
    """Route effective : le profil choisi passe en primaire, l'ancien primaire devient le fallback (bascule)."""
    update: dict[str, Any] = {}
    if control.enabled is not None:
        update["enabled"] = control.enabled
    if control.mode is not None or control.cloud is not None:
        mode = control.mode or "cloud"
        if mode not in available_modes(module_id, route):
            raise ModuleControlError("MODE_NOT_AVAILABLE", f"mode '{mode}' is not available for {module_id}")
        if mode != profile_mode(route.primary) or control.cloud is not None:
            primary = _profile_for(module_id, route, mode, control.cloud, settings)
            fallback = next((p for p in (route.primary, route.fallback)
                             if p is not None and _dispatchable(p) and profile_mode(p) != profile_mode(primary)),
                            None)
            update.update(primary=primary, fallback=fallback)
    return route.model_copy(update=update) if update else route


def apply_controls(matrix: RoutingMatrixConfig, controls: ModuleControls, settings: Settings) -> RoutingMatrixConfig:
    """Matrice effective. Une surcharge devenue invalide (matrice modifiée à chaud) est ignorée, pas fatale."""
    modules = dict(matrix.modules)
    for module_id, control in controls.modules.items():
        route = modules.get(module_id)
        if route is None:
            continue
        try:
            modules[module_id] = apply_control(module_id, route, control, settings)
        except ModuleControlError as exc:
            logger.warning("module control ignored for %s: %s", module_id, exc.message)
    return RoutingMatrixConfig(modules=modules)


def _controls_digest(controls: ModuleControls) -> str:
    raw = json.dumps(controls.model_dump(mode="json", exclude_none=True), sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()[:6]


@dataclass(frozen=True)
class ConfigSnapshot:
    settings: Settings
    routing_matrix: RoutingMatrixConfig  # matrice effective (surcouche du panneau de contrôle appliquée)
    version: str  # sha256 court de la matrice versionnée (+ empreinte des surcharges éventuelles)
    loaded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    base_matrix: RoutingMatrixConfig | None = None  # matrice telle que lue sur disque
    controls: ModuleControls = field(default_factory=ModuleControls)

    @property
    def file_matrix(self) -> RoutingMatrixConfig:
        return self.base_matrix or self.routing_matrix


@dataclass(frozen=True)
class ReloadResult:
    previous_version: str
    version: str
    reload_ms: float

    @property
    def changed(self) -> bool:
        return self.previous_version != self.version


def load_routing_matrix(path: Path) -> tuple[RoutingMatrixConfig, str]:
    try:
        raw = path.read_bytes()
    except FileNotFoundError as exc:
        raise ConfigError("CONFIG_FILE_NOT_FOUND", f"routing matrix not found: {path}", path) from exc
    except OSError as exc:
        raise ConfigError("CONFIG_FILE_UNREADABLE", f"cannot read routing matrix: {exc}", path) from exc
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ConfigError("CONFIG_INVALID_JSON", f"malformed JSON in routing matrix: {exc}", path) from exc
    try:
        matrix = RoutingMatrixConfig.model_validate(data)
    except ValidationError as exc:
        details = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors(include_url=False)]
        raise ConfigError("CONFIG_SCHEMA_INVALID", "routing matrix failed schema validation", path, details) from exc
    return matrix, hashlib.sha256(raw).hexdigest()[:12]


class ConfigManager:
    """Détient le snapshot de configuration actif ; le remplace atomiquement au reload."""

    def __init__(self, env_file: Path | str | None = ".env", settings_overrides: dict[str, Any] | None = None):
        self._env_file = Path(env_file) if env_file else None
        self._overrides = settings_overrides or {}
        self._lock = threading.Lock()
        self._watched_mtimes: dict[Path, int | None] = {}
        self._controls: ModuleControls | None = None  # surcharges du panneau de contrôle (MVP-01)
        # Au démarrage, une configuration invalide est fatale (fail-fast).
        self._snapshot = self._build_snapshot()
        self._remember_mtimes()

    @property
    def snapshot(self) -> ConfigSnapshot:
        return self._snapshot

    @property
    def settings(self) -> Settings:
        return self._snapshot.settings

    @property
    def routing_matrix(self) -> RoutingMatrixConfig:
        return self._snapshot.routing_matrix

    @property
    def version(self) -> str:
        return self._snapshot.version

    def _load_settings(self) -> Settings:
        try:
            return Settings(_env_file=self._env_file, **self._overrides)
        except ValidationError as exc:
            details = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors(include_url=False)]
            raise ConfigError("ENV_INVALID", "invalid environment settings", self._env_file, details) from exc

    def _build_snapshot(self) -> ConfigSnapshot:
        settings = self._load_settings()
        matrix, version = load_routing_matrix(settings.routing_matrix_path)
        if self._controls is None:
            self._controls = _load_controls(settings.module_controls_path)
        return _snapshot(settings, matrix, version, self._controls)

    # ------------------------------------------------- panneau de contrôle (MVP-01)
    @property
    def controls(self) -> ModuleControls:
        return self._snapshot.controls

    def patch_modules(self, patch: dict[str, ModuleControl], reset: bool = False) -> ConfigSnapshot:
        """Bascule à chaud : valide, persiste puis remplace atomiquement la matrice effective."""
        with self._lock:
            current = self._snapshot
            base = current.file_matrix
            merged = {} if reset else {k: v.model_copy() for k, v in current.controls.modules.items()}
            for module_id, change in patch.items():
                route = base.modules.get(module_id)
                if route is None:
                    raise ModuleControlError("UNKNOWN_MODULE", f"module '{module_id}' is not in the routing matrix",
                                             404)
                spec = MODULE_CATALOG.get(module_id)
                if change.enabled is False and not (spec and spec.optional):
                    raise ModuleControlError("MODULE_NOT_TOGGLEABLE", f"{module_id} cannot be disabled")
                if change.mode not in (None, "cloud") and change.cloud is not None:
                    raise ModuleControlError("CLOUD_CHOICE_REQUIRES_CLOUD_MODE",
                                             "'cloud' can only be set together with mode 'cloud'")
                values = (merged[module_id].model_dump(exclude_none=True) if module_id in merged else {}) \
                    | change.model_dump(exclude_unset=True)
                if values.get("cloud") is not None and values.get("mode") is None:
                    values["mode"] = "cloud"
                if values.get("mode") not in (None, "cloud"):
                    values.pop("cloud", None)  # retour en local/manuel : le choix Cloud est oublié
                control = ModuleControl.model_validate(values)
                apply_control(module_id, route, control, current.settings)  # lève MODE_NOT_AVAILABLE
                if control.mode == profile_mode(route.primary) and control.cloud is None:
                    control.mode = None  # identique à la matrice versionnée : pas de surcharge
                if control.enabled is not None and control.enabled == route.enabled:
                    control.enabled = None
                if control.model_dump(exclude_none=True):
                    merged[module_id] = control
                else:
                    merged.pop(module_id, None)
            controls = ModuleControls(modules=merged)
            _save_controls(current.settings.module_controls_path, controls)
            self._controls = controls
            self._snapshot = _snapshot(current.settings, base, current.version.split("+")[0], controls)
        logger.info("module controls updated: %s", controls.model_dump(mode="json", exclude_none=True))
        return self._snapshot

    def _watched_files(self) -> list[Path]:
        files = [self.settings.routing_matrix_path]
        if self._env_file:
            files.append(self._env_file)
        return files

    def _remember_mtimes(self) -> None:
        self._watched_mtimes = {path: _mtime(path) for path in self._watched_files()}

    def reload(self) -> ReloadResult:
        """Recharge `.env` + matrice. Lève ConfigError en conservant le snapshot précédent."""
        start = time.perf_counter()
        with self._lock:
            previous = self._snapshot
            try:
                candidate = self._build_snapshot()
            except ConfigError as exc:
                logger.error(
                    "Config reload failed [%s] %s — keeping previous config version %s",
                    exc.code, exc.message, previous.version,
                )
                raise
            finally:
                # Mémorise les mtimes même en échec pour éviter de reboucler sur un fichier cassé.
                self._remember_mtimes()
            self._snapshot = candidate
        reload_ms = (time.perf_counter() - start) * 1000
        logger.info("Config reloaded: %s -> %s in %.2f ms", previous.version, candidate.version, reload_ms)
        return ReloadResult(previous_version=previous.version, version=candidate.version, reload_ms=reload_ms)

    def reload_if_changed(self) -> ReloadResult | None:
        """Hot-reload passif : recharge si un fichier surveillé a changé (mtime)."""
        if all(_mtime(path) == mtime for path, mtime in self._watched_mtimes.items()):
            return None
        return self.reload()


def _snapshot(settings: Settings, matrix: RoutingMatrixConfig, version: str,
              controls: ModuleControls) -> ConfigSnapshot:
    if not controls.modules:
        return ConfigSnapshot(settings=settings, routing_matrix=matrix, version=version, base_matrix=matrix,
                              controls=controls)
    return ConfigSnapshot(settings=settings, routing_matrix=apply_controls(matrix, controls, settings),
                          version=f"{version}+{_controls_digest(controls)}", base_matrix=matrix, controls=controls)


def _load_controls(path: Path) -> ModuleControls:
    """Surcharges persistées ; un fichier illisible est ignoré (journalisé), jamais fatal."""
    try:
        return ModuleControls.model_validate_json(path.read_bytes())
    except FileNotFoundError:
        return ModuleControls()
    except (OSError, ValueError) as exc:
        logger.error("module controls %s ignored: %s", path, exc)
        return ModuleControls()


def _save_controls(path: Path, controls: ModuleControls) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(controls.model_dump(mode="json", exclude_none=True), ensure_ascii=False, indent=2),
                   encoding="utf-8")
    tmp.replace(path)


def _mtime(path: Path) -> int | None:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return None
