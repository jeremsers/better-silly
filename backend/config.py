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
    rag_top_k: int = Field(default=5, ge=0)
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


ProviderProfile = Annotated[
    Union[LocalLlamaServerProfile, CloudApiProfile, LocalCpuOnnxProfile, SotaManualExportProfile],
    Field(discriminator="type"),
]


class ModuleRoute(_Profile):
    primary: ProviderProfile
    fallback: ProviderProfile | None = None


class RoutingMatrixConfig(_Profile):
    modules: dict[str, ModuleRoute]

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


@dataclass(frozen=True)
class ConfigSnapshot:
    settings: Settings
    routing_matrix: RoutingMatrixConfig
    version: str  # sha256 court du contenu de la matrice
    loaded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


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
        return ConfigSnapshot(settings=settings, routing_matrix=matrix, version=version)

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


def _mtime(path: Path) -> int | None:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return None
