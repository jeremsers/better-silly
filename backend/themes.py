"""Thèmes externes (THEME-05, spec § 5.4) — paquets JSON déposés dans `THEMES_DIR` (`data/themes/*.json`).

Chaque paquet est validé par `ThemePackageSchema` ; un fichier illisible, invalide, en collision d'identifiant ou
porteur d'une valeur CSS dangereuse est ignoré et journalisé, sans affecter les autres. Les tokens acceptent une
valeur CSS directe ou une paire `[clair, sombre]`, compilée en `light-dark(clair, sombre)` : un thème externe hérite
donc de la bascule clair / sombre sans fichier supplémentaire.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

logger = logging.getLogger("orchestrator.themes")

BUILTIN_THEME_IDS = frozenset({"classic", "jrpg-vn"})
MAX_FILES = 50
MAX_FILE_BYTES = 64 * 1024
MAX_TOKENS = 120
TOKEN_NAME = re.compile(r"^--[a-z][a-z0-9-]{0,47}$")
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
# Valeur CSS d'un token : une seule déclaration, sans sortie de bloc, ni ressource distante, ni échappement.
FORBIDDEN_VALUE = re.compile(r"[;{}<>\\@`]|url\s*\(|expression\s*\(|javascript:|/\*|\*/", re.IGNORECASE)


def _check_value(value: str) -> str:
    value = value.strip()
    if not value or len(value) > 300:
        raise ValueError("token value must be 1-300 characters")
    if FORBIDDEN_VALUE.search(value):
        raise ValueError(f"forbidden characters in token value: {value[:60]!r}")
    return value


class ThemePackageSchema(BaseModel):
    """Paquet de thème externe (JSON). Clés en camelCase, identiques au registre frontend."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,39}$")
    label: str = Field(min_length=1, max_length=60)
    description: str = Field(default="", max_length=200)
    layoutMode: Literal["feed", "vn"] = "feed"
    accentPreview: tuple[str, str, str]
    tokens: dict[str, str | tuple[str, str]] = Field(min_length=1)

    @field_validator("id")
    @classmethod
    def _not_builtin(cls, value: str) -> str:
        if value in BUILTIN_THEME_IDS:
            raise ValueError(f"'{value}' is reserved by a built-in theme")
        return value

    @field_validator("accentPreview")
    @classmethod
    def _hex_preview(cls, value: tuple[str, str, str]) -> tuple[str, str, str]:
        if not all(HEX_COLOR.match(c) for c in value):
            raise ValueError("accentPreview expects three #rrggbb colors")
        return value

    @field_validator("tokens")
    @classmethod
    def _safe_tokens(cls, tokens: dict[str, str | tuple[str, str]]) -> dict[str, str | tuple[str, str]]:
        if len(tokens) > MAX_TOKENS:
            raise ValueError(f"at most {MAX_TOKENS} tokens")
        for name, value in tokens.items():
            if not TOKEN_NAME.match(name):
                raise ValueError(f"invalid token name {name!r} (expected --kebab-case)")
            for part in (value if isinstance(value, tuple) else (value,)):
                _check_value(part)
        return tokens

    def compiled_tokens(self) -> dict[str, str]:
        """Paires `[clair, sombre]` compilées en `light-dark()` ; valeurs directes conservées."""
        return {name: f"light-dark({value[0].strip()}, {value[1].strip()})" if isinstance(value, tuple)
                else value.strip() for name, value in self.tokens.items()}

    def public(self) -> dict[str, Any]:
        return {"id": self.id, "label": self.label, "description": self.description, "layoutMode": self.layoutMode,
                "accentPreview": list(self.accentPreview), "tokens": self.compiled_tokens()}


def load_theme_packages(directory: Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """(thèmes valides, rejets). Dossier absent ou vide : aucun thème, aucune erreur."""
    if not directory.is_dir():
        return [], []
    themes: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    seen: set[str] = set()

    def reject(path: Path, reason: str) -> None:
        logger.warning("external theme %s ignored: %s", path.name, reason)
        rejected.append({"file": path.name, "reason": reason})

    for path in sorted(directory.glob("*.json"))[:MAX_FILES]:
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                reject(path, f"file larger than {MAX_FILE_BYTES} bytes")
                continue
            package = ThemePackageSchema.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError, ValueError) as exc:  # JSON invalide ou ValidationError
            reason = exc.errors()[0]["msg"] if isinstance(exc, ValidationError) else str(exc)
            reject(path, reason[:300])
            continue
        if package.id in seen:
            reject(path, f"duplicate theme id '{package.id}'")
            continue
        seen.add(package.id)
        themes.append(package.public())
    return themes, rejected
