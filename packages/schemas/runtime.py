"""Contrats légers de configuration runtime LLM (sans dépendance applicative)."""

from __future__ import annotations

from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field


class LlamaRuntimeProfile(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: str = "local_llama_server"
    slot: int | None = 0
    grammar: str | None = None
    temperature: float = 0.80
    max_tokens: int = 320
    top_p: float = 0.9
    top_k: int = 40
    repeat_penalty: float = 1.1


class LlamaRuntimeSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")

    llama_server_url: str = "http://127.0.0.1:8080"
    llama_chat_template: bool = True
    llama_enable_thinking: bool = True
    grammars_dir: Path = Path("grammars")
    http_timeout_s: float = Field(default=60.0, gt=0.0)
