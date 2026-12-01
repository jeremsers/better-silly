"""Connecteur llama-server (`POST /completion`) : slot fixe, grammaire GBNF et Prefix Cache.

Template de chat : le prompt assemblé (Blocs 1→7) est encadré par le template du modèle chargé, obtenu
une seule fois via `POST /apply-template` (sentinelle) puis appliqué localement. Le préfixe du template
étant constant, le Prefix Cache des Blocs 1-4 est préservé.
"""

from __future__ import annotations

import re
import time
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing
from pathlib import Path

import httpx

from typing import Any
from packages.schemas.runtime import LlamaRuntimeProfile, LlamaRuntimeSettings
from packages.llm_runtime.base import CompletionResult, ConnectorError, StreamChunk, post_json, stream_sse_json
from packages.llm_runtime.steering import SteeringPayload
from packages.schemas.contracts import ModuleRequest

_ROOT_RULE = re.compile(r"^\s*root\s*::=", re.MULTILINE)
_SENTINEL = "<<<ORCHESTRATOR_PROMPT>>>"
TEMPLATE_RETRY_S = 30.0

# Canaux de réflexion Gemma 4 (`<|channel>thought ... <channel|>`) et DeepSeek/Qwen (`<think> ... </think>`)
_GEMMA_THOUGHT_CLOSED_RE = re.compile(r"<\|channel>thought\b(.*?)<channel\|>", re.DOTALL | re.IGNORECASE)
_THINK_CLOSED_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)
_OPEN_THOUGHT_RE = re.compile(r"(<\|channel>thought\b|<think>)", re.IGNORECASE)


def extract_thought_channel(text: str) -> tuple[str, str, bool]:
    """Sépare strictement le canal de réflexion du texte parlé final.

    Retourne `(reply_text, thinking_text, unclosed_thought)`.
    """
    if not text:
        return "", "", False

    thoughts: list[str] = []
    remaining = text

    def _collect(match: re.Match[str]) -> str:
        thoughts.append(match.group(1).strip())
        return ""

    remaining = _GEMMA_THOUGHT_CLOSED_RE.sub(_collect, remaining)
    remaining = _THINK_CLOSED_RE.sub(_collect, remaining)

    unclosed = False
    open_match = _OPEN_THOUGHT_RE.search(remaining)
    if open_match is not None:
        unclosed = True
        dangling = remaining[open_match.end() :].strip()
        if dangling:
            thoughts.append(dangling)
        remaining = remaining[: open_match.start()]

    clean_reply = remaining.strip()
    thinking_text = "\n\n".join(t for t in thoughts if t).strip()
    return clean_reply, thinking_text, unclosed


class LlamaCppConnector:
    def __init__(self, client: httpx.AsyncClient, settings: Callable[[], Settings]):
        self._client = client
        self._settings = settings  # lu à chaque appel : suit le hot-reload de .env
        self._grammar_cache: dict[Path, tuple[int, str]] = {}
        # Cache du template de chat indexé par `enable_thinking` (préserve le Prefix Cache System 1 / System 2).
        self._templates: dict[bool, tuple[str, str]] = {}
        self._template_retry_at: dict[bool, float] = {}

    def load_grammar(self, name: str) -> str:
        path = self._settings().grammars_dir / name
        try:
            mtime = path.stat().st_mtime_ns
        except OSError as exc:
            raise ConnectorError("INVALID_GRAMMAR", f"GBNF grammar not found: {path}") from exc
        cached = self._grammar_cache.get(path)
        if cached and cached[0] == mtime:
            return cached[1]
        text = path.read_text(encoding="utf-8")
        if not _ROOT_RULE.search(text):
            raise ConnectorError("INVALID_GRAMMAR", f"GBNF grammar {name} has no 'root ::=' rule")
        self._grammar_cache[path] = (mtime, text)
        return text

    # ---------------------------------------------------------- template de chat
    def reset_template(self) -> None:
        """À appeler après une relance de llama-server (le modèle, donc le template, peut avoir changé)."""
        self._templates.clear()
        self._template_retry_at.clear()

    async def wrap_prompt(self, prompt: str, *, enable_thinking: bool | None = None) -> str:
        """Encadre le prompt par le template de chat du modèle ; prompt brut si l'endpoint est indisponible."""
        settings = self._settings()
        if not settings.llama_chat_template:
            return prompt
        thinking_flag = settings.llama_enable_thinking if enable_thinking is None else enable_thinking
        retry_at = self._template_retry_at.get(thinking_flag, 0.0)
        if thinking_flag not in self._templates and time.monotonic() >= retry_at:
            try:
                data = await post_json(
                    self._client, f"{settings.llama_server_url.rstrip('/')}/apply-template",
                    {"messages": [{"role": "user", "content": _SENTINEL}],
                     "chat_template_kwargs": {"enable_thinking": thinking_flag}},
                    settings.http_timeout_s,
                )
                prefix, found, suffix = str(data.get("prompt", "")).partition(_SENTINEL)
                if not found:
                    raise ConnectorError("BAD_RESPONSE", "apply-template did not echo the sentinel")
                self._templates[thinking_flag] = (prefix, suffix)
            except ConnectorError:
                self._template_retry_at[thinking_flag] = time.monotonic() + TEMPLATE_RETRY_S
        template = self._templates.get(thinking_flag)
        if template is None:
            return prompt
        prefix, suffix = template
        return f"{prefix}{prompt}{suffix}"

    @staticmethod
    def raw_prompt(request: ModuleRequest) -> str:
        return f"{request.system}\n\n{request.prompt}" if request.system else request.prompt

    # -------------------------------------------------------------------- appels
    def build_body(self, profile: Any, request: ModuleRequest, prompt: str | None = None) -> dict:
        """`prompt` : prompt déjà encadré par le template ; à défaut, prompt brut (system + prompt)."""
        temperature = request.temperature if request.temperature is not None else profile.temperature
        # v2.0.0 (TAX-01.5 / DoD #4) : en régime cognitif piloté (thinking_budget défini), température <= 0.85
        # pour préserver la syntaxe française et l'intégrité des grammaires GBNF.
        if request.thinking_budget is not None:
            temperature = min(temperature, 0.85)
        body: dict = {
            "prompt": prompt if prompt is not None else self.raw_prompt(request),
            "temperature": temperature,
            "cache_prompt": True,  # réutilise le KV cache des Blocs 1 à 4 (Prefix Cache)
            "stream": False,
        }
        # slot None (profil) ou dynamic_slot (Multi-Roll) => id_slot omis : répartition par llama-server
        if profile.slot is not None and not request.dynamic_slot:
            body["id_slot"] = profile.slot
        grammar_ref = getattr(profile, "gbnf_grammar", None) or getattr(profile, "grammar", None)
        if grammar_ref:
            body["grammar"] = self.load_grammar(grammar_ref)
        n_predict = request.max_tokens or profile.max_tokens
        if n_predict:
            # Budget additif : le budget de réflexion ne cannibalise jamais la réponse parlée.
            if request.thinking_budget is not None:
                body["n_predict"] = n_predict + request.thinking_budget
            else:
                body["n_predict"] = n_predict
        if request.thinking_budget is not None:
            body["reasoning_budget"] = request.thinking_budget
        if request.stop:
            body["stop"] = request.stop
        if request.steering_payload is not None:
            # Validation stricte du budget L1 (rejet déterministe si sum(|alpha_i|) > alpha_budget)
            validated = SteeringPayload.model_validate(request.steering_payload)
            if validated.alpha_budget > 0.0:
                # Garde-fou température strict (<= 0.85) et préservation intégrale de la grammaire GBNF
                body["temperature"] = min(float(body["temperature"]), 0.85)
                if validated.mode == "control_vector" and validated.active_gains():
                    body["control_vectors"] = validated.to_llama_server_entries()
                    if validated.layer_range is not None:
                        body["control_vector_layer_range"] = list(validated.layer_range)
        return body

    def build_chat_body(self, profile: Any, request: ModuleRequest) -> dict:
        """Construit le payload `POST /v1/chat/completions` qui applique réellement `reasoning_budget`
        et sépare `message.reasoning_content` / `message.content` dans llama-server (b12032+)."""
        temperature = request.temperature if request.temperature is not None else profile.temperature
        if request.thinking_budget is not None:
            temperature = min(temperature, 0.85)
        messages: list[dict[str, str]] = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.append({"role": "user", "content": request.prompt})

        reply_budget = request.max_tokens or profile.max_tokens or 320
        thinking_budget = int(request.thinking_budget or 0)
        body: dict = {
            "messages": messages,
            "temperature": temperature,
            "max_tokens": reply_budget + thinking_budget,
            "cache_prompt": True,
            "stream": False,
            # `llama-server` b12032 applique `reasoning_budget_tokens` / `thinking_budget_tokens`
            # par requête sur `/v1/chat/completions` (`reasoning_budget` seul y est ignoré).
            "reasoning_budget_tokens": thinking_budget,
            "thinking_budget_tokens": thinking_budget,
            "reasoning_budget": thinking_budget,
            "chat_template_kwargs": {"enable_thinking": thinking_budget > 0},
        }
        if thinking_budget > 0:
            body["reasoning_budget_message"] = (
                "\nFin de la réflexion. Donne maintenant uniquement ta réplique finale en français."
            )
        if profile.slot is not None and not request.dynamic_slot:
            body["id_slot"] = profile.slot
        grammar_ref = getattr(profile, "gbnf_grammar", None) or getattr(profile, "grammar", None)
        if grammar_ref:
            body["grammar"] = self.load_grammar(grammar_ref)
        if request.stop:
            body["stop"] = request.stop
        if request.steering_payload is not None:
            # Validation stricte du budget L1 (rejet déterministe si sum(|alpha_i|) > alpha_budget)
            validated = SteeringPayload.model_validate(request.steering_payload)
            if validated.alpha_budget > 0.0:
                # Garde-fou température strict (<= 0.85) et préservation intégrale de la grammaire GBNF
                body["temperature"] = min(float(body["temperature"]), 0.85)
                if validated.mode == "control_vector" and validated.active_gains():
                    body["control_vectors"] = validated.to_llama_server_entries()
                    if validated.layer_range is not None:
                        body["control_vector_layer_range"] = list(validated.layer_range)
        return body

    async def complete_chat(self, profile: Any, request: ModuleRequest) -> CompletionResult:
        """Appel `/v1/chat/completions` avec enforcement réel de `reasoning_budget` et séparation thinking/reply."""
        settings = self._settings()
        body = self.build_chat_body(profile, request)
        data = await post_json(
            self._client, f"{settings.llama_server_url.rstrip('/')}/v1/chat/completions", body, settings.http_timeout_s
        )
        choices = data.get("choices") or []
        if not choices or not isinstance(choices[0], dict):
            raise ConnectorError("BAD_RESPONSE", "llama-server chat response has no choices")
        choice = choices[0]
        msg = choice.get("message") or {}
        raw_content = str(msg.get("content") or "")
        server_reasoning = str(msg.get("reasoning_content") or "").strip()
        finish = choice.get("finish_reason")

        # Défense en profondeur : extrait toute balise <|channel>thought ou <think> résiduelle dans content.
        clean_reply, extracted_thought, unclosed = extract_thought_channel(raw_content)
        combined_thinking = "\n\n".join(p for p in (server_reasoning, extracted_thought) if p).strip()

        # Si le modèle a consommé tout max_tokens dans la réflexion sans émettre de réponse parlée
        if (request.thinking_budget or 0) > 0 and not clean_reply and combined_thinking:
            unclosed = True

        usage = data.get("usage") or {}
        return CompletionResult(
            text=clean_reply,
            thinking_text=combined_thinking,
            unclosed_thought=unclosed,
            tokens_prompt=int(usage.get("prompt_tokens") or 0),
            tokens_completion=int(usage.get("completion_tokens") or 0),
            finish_reason=str(finish) if finish is not None else None,
            raw={"id_slot": data.get("id_slot"), "timings": data.get("timings"), "endpoint": "/v1/chat/completions"},
        )

    async def complete(self, profile: Any, request: ModuleRequest) -> CompletionResult:
        # En régime cognitif piloté (thinking_budget défini), passe par `/v1/chat/completions` pour que
        # llama-server coupe réellement `<|channel>thought` au budget demandé et sépare `reasoning_content`.
        if request.thinking_budget is not None:
            return await self.complete_chat(profile, request)

        settings = self._settings()
        wrapped = await self.wrap_prompt(self.raw_prompt(request))
        body = self.build_body(profile, request, wrapped)
        data = await post_json(
            self._client, f"{settings.llama_server_url.rstrip('/')}/completion", body, settings.http_timeout_s
        )
        if not isinstance(data.get("content"), str):
            raise ConnectorError("BAD_RESPONSE", "llama-server response has no 'content' field")
        clean_reply, thinking_text, unclosed = extract_thought_channel(data["content"])
        return CompletionResult(
            text=clean_reply,
            thinking_text=thinking_text,
            unclosed_thought=unclosed,
            tokens_prompt=int(data.get("tokens_evaluated") or 0),
            tokens_completion=int(data.get("tokens_predicted") or 0),
            finish_reason=_finish_reason(data),
            raw={"id_slot": data.get("id_slot"), "timings": data.get("timings")},
        )

    async def stream(self, profile: Any, request: ModuleRequest) -> AsyncIterator[StreamChunk]:
        settings = self._settings()
        enable_thinking = (request.thinking_budget > 0) if request.thinking_budget is not None else None
        wrapped = await self.wrap_prompt(self.raw_prompt(request), enable_thinking=enable_thinking)
        body = self.build_body(profile, request, wrapped) | {"stream": True}
        url = f"{settings.llama_server_url.rstrip('/')}/completion"
        # aclosing : fermer ce générateur ferme la requête HTTP, donc stoppe la génération du slot.
        async with aclosing(stream_sse_json(self._client, url, body, settings.http_timeout_s)) as events:
            async for data in events:
                if data.get("content"):
                    yield StreamChunk(text=data["content"])
                if data.get("stop"):
                    yield StreamChunk(
                        done=True,
                        tokens_prompt=int(data.get("tokens_evaluated") or 0),
                        tokens_completion=int(data.get("tokens_predicted") or 0),
                        finish_reason=_finish_reason(data),
                    )
                    return

    async def tokenize(self, text: str) -> int:
        """Décompte exact via `POST /tokenize` du modèle chargé (sans tokens spéciaux)."""
        settings = self._settings()
        data = await post_json(
            self._client, f"{settings.llama_server_url.rstrip('/')}/tokenize",
            {"content": text, "add_special": False}, settings.http_timeout_s,
        )
        return len(data.get("tokens") or [])


def _finish_reason(data: dict) -> str | None:
    """`stop_type` (llama-server récent : limit | eos | word) ou anciens booléens `stopped_*`."""
    stop_type = data.get("stop_type")
    if stop_type == "limit" or data.get("stopped_limit"):
        return "length"
    if stop_type in ("eos", "word") or data.get("stopped_eos") or data.get("stopped_word"):
        return "stop"
    return None
