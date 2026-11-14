"""Contrats d'interface modulaires (§7.4) — enveloppes extensibles échangées sur le bus de routage."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

OutputFormat = Literal["text", "json", "jsonl"]


class ModuleRequest(BaseModel):
    """Payload envoyé à `ProviderRouter.dispatch`. `prompt` est le prompt assemblé (Blocs 1→7)."""

    model_config = ConfigDict(extra="forbid")

    prompt: str
    system: str | None = None
    # Format attendu : sous GBNF local il est garanti par la grammaire ; en Cloud une directive est injectée.
    output_format: OutputFormat = "text"
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)  # surcharge du profil
    max_tokens: int | None = Field(default=None, gt=0)
    stop: list[str] | None = None


class AttemptLog(BaseModel):
    provider_profile: str
    status: Literal["success", "error"]
    latency_ms: int
    error: dict[str, Any] | None = None


class ModuleEnvelope(BaseModel):
    """Contrat 1 (§7.4). Champs au-delà du contrat de base : extensions (fallback, tentatives, tokens prompt)."""

    model_config = ConfigDict(extra="allow")

    module_id: str
    provider_profile: str
    status: Literal["success", "error"]
    latency_ms: int
    tokens_used: int  # tokens générés (completion)
    data: dict[str, Any]
    tokens_prompt: int = 0
    fallback_used: bool = False
    attempts: list[AttemptLog] = Field(default_factory=list)
