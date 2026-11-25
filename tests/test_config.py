"""CORE-01 — Setup FastAPI & Config Manager."""

from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import __version__
from backend.config import (
    CloudApiProfile,
    ConfigError,
    ConfigManager,
    LocalCpuOnnxProfile,
    LocalLlamaServerProfile,
    SotaManualExportProfile,
)
from backend.main import create_app

from .conftest import REPO_ROUTING_MATRIX


def _matrix_path(env_file: Path) -> Path:
    return env_file.parent / "routing_matrix.json"


def _bump_mtime(path: Path) -> None:
    stat = path.stat()
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))


def test_config_load_valid(config_env: Path) -> None:
    # La matrice livrée dans le dépôt (spec §7.5) est valide telle quelle.
    manager = ConfigManager(env_file=config_env)
    modules = manager.routing_matrix.modules
    assert set(modules) == {
        "module_a_forge",
        "module_b_sublimator",
        "module_c_narrator",
        "module_c_pacing",  # Directeur de Tension (extension MOD-E1)
        "module_d_critic",
        "module_e_world_updater",
        "module_f_tts",
        "module_f_visuals",  # Asset Factory ComfyUI (interrupteur F-Visuals, MVP-01)
        "module_f_bgm",  # Moteur BGM adaptatif (M7)
        "module_f_sfx",  # Moteur SFX réactif (M9)
    }
    assert isinstance(modules["module_a_forge"].primary, SotaManualExportProfile)
    updater = modules["module_e_world_updater"].primary
    assert isinstance(updater, LocalLlamaServerProfile)
    assert (updater.slot, updater.temperature, updater.gbnf_grammar) == (1, 0.0, "json_merge_patch.gbnf")
    assert updater.profile_id == "local_llama_server_slot_1"
    narrator = modules["module_c_narrator"]
    assert isinstance(narrator.fallback, CloudApiProfile) and narrator.fallback.provider == "openrouter"
    assert modules["module_d_critic"].fallback is None
    assert isinstance(modules["module_f_tts"].fallback, LocalCpuOnnxProfile)
    # Variables .env chargées et typées
    assert manager.settings.llama_server_url == "http://llama.test:8080"
    assert manager.settings.api_key_for("openrouter") == "sk-test-openrouter"
    assert manager.settings.api_key_for("openai") is None
    assert len(manager.version) == 12

    with TestClient(create_app(env_file=config_env)) as client:
        response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == __version__
    assert body["config_version"] == manager.version
    assert "module_c_narrator" in body["modules"]


def test_config_hot_reload(config_env: Path) -> None:
    matrix_path = _matrix_path(config_env)
    with TestClient(create_app(env_file=config_env)) as client:
        manager: ConfigManager = client.app.state.config
        before = manager.version
        assert manager.routing_matrix.modules["module_c_narrator"].primary.temperature == 0.85

        data = json.loads(matrix_path.read_text(encoding="utf-8"))
        data["modules"]["module_c_narrator"]["primary"]["temperature"] = 0.65
        data["modules"]["module_g_summarizer"] = {
            "primary": {"type": "local_llama_server", "slot": 1, "temperature": 0.2},
            "fallback": None,
        }
        matrix_path.write_text(json.dumps(data), encoding="utf-8")

        wall_start = time.perf_counter()
        response = client.post("/config/reload")
        wall_ms = (time.perf_counter() - wall_start) * 1000

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["status"] == "reloaded"
        assert body["changed"] is True
        assert body["previous_version"] == before
        assert body["config_version"] != before
        assert body["reload_ms"] < 50, f"reload took {body['reload_ms']} ms (cible < 50 ms)"
        assert wall_ms < 500  # aller-retour HTTP complet, garde-fou large
        # Pris en compte sans redémarrage serveur
        assert manager.routing_matrix.modules["module_c_narrator"].primary.temperature == 0.65
        assert "module_g_summarizer" in client.get("/health").json()["modules"]


def test_config_watcher_detects_file_change(config_env: Path) -> None:
    manager = ConfigManager(env_file=config_env)
    assert manager.reload_if_changed() is None  # aucun changement
    config_env.write_text(config_env.read_text(encoding="utf-8") + "LOG_LEVEL=DEBUG\n", encoding="utf-8")
    _bump_mtime(config_env)
    result = manager.reload_if_changed()
    assert result is not None
    assert manager.settings.log_level == "DEBUG"  # .env rechargé à chaud


def test_config_invalid_json_fallback(config_env: Path, caplog: pytest.LogCaptureFixture) -> None:
    matrix_path = _matrix_path(config_env)
    with TestClient(create_app(env_file=config_env)) as client:
        manager: ConfigManager = client.app.state.config
        version_before = manager.version
        matrix_before = manager.routing_matrix

        matrix_path.write_text('{"modules": {"module_c_narrator": {"primary": ', encoding="utf-8")
        with caplog.at_level(logging.ERROR, logger="orchestrator.config"):
            response = client.post("/config/reload")

        assert response.status_code == 400
        body = response.json()
        assert body["status"] == "error"
        assert body["error"]["code"] == "CONFIG_INVALID_JSON"
        assert body["error"]["path"] == str(matrix_path)
        assert body["active_config_version"] == version_before
        # Configuration précédente conservée, serveur toujours opérationnel
        assert manager.version == version_before
        assert manager.routing_matrix is matrix_before
        assert client.get("/health").status_code == 200
        assert any("CONFIG_INVALID_JSON" in rec.getMessage() for rec in caplog.records)

        # Une fois le fichier réparé, le reload repasse.
        matrix_path.write_text(REPO_ROUTING_MATRIX.read_text(encoding="utf-8"), encoding="utf-8")
        assert client.post("/config/reload").status_code == 200


def test_config_missing_file_fallback(config_env: Path) -> None:
    with TestClient(create_app(env_file=config_env)) as client:
        version_before = client.app.state.config.version
        _matrix_path(config_env).unlink()
        response = client.post("/config/reload")
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "CONFIG_FILE_NOT_FOUND"
        assert client.app.state.config.version == version_before


def test_config_schema_invalid_fallback(config_env: Path) -> None:
    matrix_path = _matrix_path(config_env)
    with TestClient(create_app(env_file=config_env)) as client:
        version_before = client.app.state.config.version
        data = json.loads(matrix_path.read_text(encoding="utf-8"))
        data["modules"]["module_d_critic"]["primary"]["slot"] = 2  # --parallel 2 => slots 0..1
        matrix_path.write_text(json.dumps(data), encoding="utf-8")
        response = client.post("/config/reload")
        assert response.status_code == 400
        error = response.json()["error"]
        assert error["code"] == "CONFIG_SCHEMA_INVALID"
        assert any("slot" in detail["loc"] for detail in error["details"])
        assert client.app.state.config.version == version_before


def test_config_startup_fails_fast_on_invalid_matrix(config_env: Path) -> None:
    _matrix_path(config_env).write_text("not json", encoding="utf-8")
    with pytest.raises(ConfigError) as excinfo:
        ConfigManager(env_file=config_env)
    assert excinfo.value.code == "CONFIG_INVALID_JSON"
