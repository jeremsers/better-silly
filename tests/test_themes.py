"""THEME-05 — thèmes externes : `GET /config/themes` valide les paquets de `data/themes/` et ignore les invalides."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.themes import ThemePackageSchema

AUBE = {
    "id": "aube",
    "label": "Aube",
    "description": "Lever de soleil pastel.",
    "layoutMode": "feed",
    "accentPreview": ["#1b1420", "#2a2030", "#ff9e64"],
    "tokens": {
        "--bg-canvas": ["#fff7f0", "#1b1420"],
        "--accent-primary": ["#c2410c", "#ff9e64"],
        "--font-narrative": "'Georgia', serif",
        "--border-accent": "color-mix(in oklch, var(--accent-primary) 50%, transparent)",
    },
}


def write(directory: Path, name: str, payload: object | str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    text = payload if isinstance(payload, str) else json.dumps(payload)
    (directory / name).write_text(text, encoding="utf-8")


def test_custom_theme_endpoint_validates_and_ignores_malformed(config_env: Path, caplog) -> None:
    themes_dir = config_env.parent / "themes"
    with TestClient(create_app(env_file=config_env)) as client:
        # Dossier absent : aucun thème externe, aucune erreur.
        assert client.get("/config/themes").json() == {"themes": [], "rejected": []}

        write(themes_dir, "10_aube.json", AUBE)
        write(themes_dir, "20_vn_cobalt.json", {**AUBE, "id": "cobalt-vn", "label": "Cobalt VN", "layoutMode": "vn",
                                                "tokens": {"--stage-height": "50vh"}})
        write(themes_dir, "30_cassé.json", "{ not json")
        write(themes_dir, "40_preview.json", {**AUBE, "id": "fade", "accentPreview": ["red", "#000000", "#ffffff"]})
        write(themes_dir, "50_reserved.json", {**AUBE, "id": "classic"})
        write(themes_dir, "60_injection.json", {**AUBE, "id": "pirate",
                                                "tokens": {"--bg-canvas": "red; } body { display: none"}})
        write(themes_dir, "70_url.json", {**AUBE, "id": "traceur", "tokens": {"--bg-canvas": "url(https://x.test/p.png)"}})
        write(themes_dir, "80_duplicate.json", {**AUBE, "label": "Aube bis"})
        write(themes_dir, "90_token_name.json", {**AUBE, "id": "nom", "tokens": {"color": "#fff"}})
        write(themes_dir, "95_extra.json", {**AUBE, "id": "extra", "script": "alert(1)"})
        (themes_dir / "notes.txt").write_text("ignoré", encoding="utf-8")

        with caplog.at_level(logging.WARNING, logger="orchestrator.themes"):
            body = client.get("/config/themes").json()

        assert [t["id"] for t in body["themes"]] == ["aube", "cobalt-vn"]
        aube = body["themes"][0]
        assert aube["tokens"] == {
            "--bg-canvas": "light-dark(#fff7f0, #1b1420)",  # paire [clair, sombre] compilée
            "--accent-primary": "light-dark(#c2410c, #ff9e64)",
            "--font-narrative": "'Georgia', serif",
            "--border-accent": "color-mix(in oklch, var(--accent-primary) 50%, transparent)",
        }
        assert aube["layoutMode"] == "feed" and aube["accentPreview"] == ["#1b1420", "#2a2030", "#ff9e64"]
        assert body["themes"][1]["layoutMode"] == "vn"

        rejected = {r["file"]: r["reason"] for r in body["rejected"]}
        assert set(rejected) == {"30_cassé.json", "40_preview.json", "50_reserved.json", "60_injection.json",
                                 "70_url.json", "80_duplicate.json", "90_token_name.json", "95_extra.json"}
        assert "reserved" in rejected["50_reserved.json"]
        assert "forbidden" in rejected["60_injection.json"] and "forbidden" in rejected["70_url.json"]
        assert "duplicate" in rejected["80_duplicate.json"]
        assert "invalid token name" in rejected["90_token_name.json"]
        assert len([r for r in caplog.records if "external theme" in r.getMessage()]) == 8  # rejets journalisés


def test_theme_package_schema_round_trip() -> None:
    package = ThemePackageSchema.model_validate(AUBE)
    assert package.public()["tokens"]["--bg-canvas"] == "light-dark(#fff7f0, #1b1420)"
    assert ThemePackageSchema.model_validate({**AUBE, "tokens": {"--x": ["  #fff ", "#000"]}}).compiled_tokens() == {
        "--x": "light-dark(#fff, #000)"}
