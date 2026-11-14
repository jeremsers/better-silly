"""Pipeline d'exécution d'un tour narratif (ORCH-02).

Narrateur (stream optimiste) ─► LineBufferedJsonlParser ─► événements SSE typés
                             └► Critic (Slot 0) ─► ré-inférence corrective si `pass == false`
                                                   (≤ critic_max_retries ; brouillons archivés en X-Ray)

Rien n'est persisté avant la fin du tour : déconnexion du client, erreur provider ou réponse vide
=> aucun nœud écrit. La persistance (nœud + état) est une transaction unique.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import aclosing
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend.config import CloudApiProfile, ConfigManager
from backend.database import Database
from backend.models.contracts import CriticVerdict, ModuleEnvelope, ModuleRequest, extract_json_object
from backend.models.dag import NodeCreate, NodeType
from backend.multimodal.tag_parser import LineBufferedJsonlParser, ParsedEvent, render_plain_text
from backend.orchestrator.prompt_builder import AssembledPrompt, PromptBuilder, PromptPrefix, Role
from backend.router.provider_router import ProviderRouter, StreamDelta, StreamResult

logger = logging.getLogger("orchestrator.turns")

NARRATOR_MODULE = "module_c_narrator"
CRITIC_MODULE = "module_d_critic"

# Multi-Roll : M=2 en local (--parallel 2), M=3 sur connecteur Cloud.
DEFAULT_ROLLS_LOCAL = 2
DEFAULT_ROLLS_CLOUD = 3
MAX_ROLLS = 6


class TurnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parent_node_id: str
    user_input: str | None = None  # None => initiative PNJ
    user_sublimated_text: str | None = None  # Module B (M3)
    branch_label: str | None = None


@dataclass(frozen=True)
class SseEvent:
    event: str
    data: dict[str, Any]


@dataclass
class _Attempt:
    index: int
    prompt: AssembledPrompt
    events: list[ParsedEvent]
    text: str
    envelope: ModuleEnvelope
    audit: dict[str, Any] | None = None
    verdict: CriticVerdict | None = None


class MultiRollRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parent_node_id: str
    user_input: str | None = None  # None => M initiatives PNJ alternatives
    m: int | None = Field(default=None, ge=2, le=MAX_ROLLS)
    branch_label: str | None = None


class TurnInProgressError(Exception):
    pass


class MultiRollFailedError(Exception):
    def __init__(self, failures: list[dict[str, Any]]):
        super().__init__(f"all {len(failures)} rolls failed")
        self.failures = failures


class TurnLocks:
    """Verrou applicatif par session : un seul tour actif à la fois."""

    def __init__(self) -> None:
        self._locks: dict[str, asyncio.Lock] = {}

    def get(self, session_id: str) -> asyncio.Lock:
        return self._locks.setdefault(session_id, asyncio.Lock())


class TurnPipeline:
    def __init__(self, db: Database, router: ProviderRouter, builder: PromptBuilder, config: ConfigManager,
                 locks: TurnLocks):
        self._db = db
        self._router = router
        self._builder = builder
        self._config = config
        self.locks = locks

    async def run(self, request: TurnRequest,
                  is_disconnected: Callable[[], Awaitable[bool]] | None = None) -> AsyncIterator[SseEvent]:
        parent = self._db.get_node(request.parent_node_id)
        lock = self.locks.get(parent.session_id)
        if lock.locked():
            yield _error("TURN_IN_PROGRESS", "a turn is already running for this session")
            return
        async with lock, aclosing(self._run_locked(request, parent.session_id)) as events:
            async for event in events:
                if event.event == "_persist":
                    if is_disconnected is not None and await is_disconnected():
                        logger.info("client disconnected before commit: turn discarded")
                        return
                    yield self._persist(request, parent.session_id, event.data)
                else:
                    yield event

    async def _run_locked(self, request: TurnRequest, session_id: str) -> AsyncIterator[SseEvent]:
        settings = self._config.settings
        node_type = NodeType.NPC_INITIATIVE if request.user_input is None else NodeType.TURN
        turn_input = request.user_sublimated_text or request.user_input
        critic_enabled = CRITIC_MODULE in self._config.routing_matrix.modules
        prefix = await self._builder.build_prefix(request.parent_node_id, turn_input)
        yield SseEvent("turn_started", {
            "parent_node_id": request.parent_node_id, "node_type": node_type.value,
            "critic_enabled": critic_enabled, "max_retries": settings.critic_max_retries,
        })

        directives: list[str] = []
        attempts: list[_Attempt] = []
        for index in range(settings.critic_max_retries + 1):
            prompt = await self._builder.assemble(prefix, Role.NARRATOR, turn_input, directives=directives)
            parser = LineBufferedJsonlParser()
            events: list[ParsedEvent] = []
            envelope: ModuleEnvelope | None = None
            stream = self._router.stream_dispatch(NARRATOR_MODULE, ModuleRequest(
                prompt=prompt.prompt, output_format="jsonl", max_tokens=settings.generation_reserve_tokens,
            ))
            async with aclosing(stream) as items:  # déconnexion => génération amont interrompue
                async for item in items:
                    if isinstance(item, StreamDelta):
                        for parsed in parser.feed(item.text):
                            events.append(parsed)
                            yield SseEvent(parsed.event, {**parsed.data, "attempt": index})
                    elif isinstance(item, StreamResult):
                        envelope = item.envelope
            for parsed in parser.flush():
                events.append(parsed)
                yield SseEvent(parsed.event, {**parsed.data, "attempt": index})

            assert envelope is not None
            if envelope.status == "error":
                yield _error("NARRATOR_FAILED", "narrator provider failed", envelope=envelope.model_dump())
                return
            text = render_plain_text(events)
            if not text.strip():
                yield _error("EMPTY_RESPONSE", "narrator returned no narrative text")
                return

            attempt = _Attempt(index, prompt, events, text, envelope)
            attempts.append(attempt)
            if parser.malformed:
                attempt.envelope.data["malformed_lines"] = parser.malformed
            if not critic_enabled:
                break
            attempt.verdict, attempt.audit = await self._audit(prefix, turn_input, text, index)
            yield SseEvent("critic_verdict", {"attempt": index, "status": attempt.audit["status"],
                                              **(attempt.verdict.to_contract() if attempt.verdict else {})})
            if attempt.verdict is None or attempt.verdict.passed or index == settings.critic_max_retries:
                break
            fix = attempt.verdict.fix_directive or "; ".join(attempt.verdict.violations)
            directives = [f"Correction requise par le Critic (tentative {index + 1}) : {fix}"]
            yield SseEvent("correction_applied", {
                "attempt": index + 1, "violations": attempt.verdict.violations,
                "fix_directive": attempt.verdict.fix_directive,
                "notice": "Correction de cohérence appliquée",
            })

        yield SseEvent("_persist", {"attempts": attempts, "node_type": node_type, "critic_enabled": critic_enabled})

    async def _audit(self, prefix: PromptPrefix, turn_input: str | None, candidate: str,
                     index: int) -> tuple[CriticVerdict | None, dict[str, Any]]:
        prompt = await self._builder.assemble(prefix, Role.CRITIC, turn_input, candidate_output=candidate)
        envelope = await self._router.dispatch(CRITIC_MODULE, ModuleRequest(
            prompt=prompt.prompt, output_format="json", max_tokens=256, temperature=None,
        ))
        audit: dict[str, Any] = {
            "attempt": index, "provider_profile": envelope.provider_profile, "latency_ms": envelope.latency_ms,
            "tokens_used": envelope.tokens_used, "prompt_tokens": prompt.total_tokens,
        }
        if envelope.status == "error":
            audit.update(status="unavailable", error=envelope.data.get("error"))
            return None, audit
        try:
            verdict = CriticVerdict.model_validate(extract_json_object(envelope.data["text"]))
        except (ValueError, ValidationError) as exc:
            audit.update(status="invalid_verdict", error={"message": str(exc)[:300], "raw": envelope.data["text"][:500]})
            return None, audit
        audit.update(status="pass" if verdict.passed else "fail", verdict=verdict.to_contract())
        return verdict, audit

    async def multi_roll(self, request: MultiRollRequest) -> dict[str, Any]:
        """M générations parallèles depuis le même état source (DAG-03).

        Même prompt pour tous les rolls (Prefix Cache maximal), températures distinctes, `id_slot` omis :
        llama-server répartit les requêtes sur ses slots. Les rolls en échec sont écartés (M-1 nœuds valides).
        """
        parent = self._db.get_node(request.parent_node_id)
        lock = self.locks.get(parent.session_id)
        if lock.locked():
            raise TurnInProgressError("a turn or multi-roll is already running for this session")
        async with lock:
            route = self._config.routing_matrix.modules[NARRATOR_MODULE]
            is_cloud = isinstance(route.primary, CloudApiProfile)
            m = request.m or (DEFAULT_ROLLS_CLOUD if is_cloud else DEFAULT_ROLLS_LOCAL)
            temperatures = roll_temperatures(getattr(route.primary, "temperature", 0.8), m)
            node_type = NodeType.NPC_INITIATIVE if request.user_input is None else NodeType.TURN
            prefix = await self._builder.build_prefix(request.parent_node_id, request.user_input)
            prompt = await self._builder.assemble(prefix, Role.NARRATOR, request.user_input)
            critic_enabled = CRITIC_MODULE in self._config.routing_matrix.modules
            outcomes = await asyncio.gather(*(
                self._roll(index, prompt, prefix, request.user_input, temperature, critic_enabled)
                for index, temperature in enumerate(temperatures)
            ))
            rolls = [o for o in outcomes if isinstance(o, _Attempt)]
            failures = [o for o in outcomes if isinstance(o, dict)]
            if not rolls:
                raise MultiRollFailedError(failures)

            group_id = str(uuid.uuid4())
            parent_state = self._db.get_node_state(request.parent_node_id)
            assert parent_state is not None
            nodes = []
            for roll in rolls:
                xray = {
                    **_narrator_xray(roll),
                    "critic": {"enabled": critic_enabled, "audits": [roll.audit] if roll.audit else []},
                    "multi_roll": {"group_id": group_id, "index": roll.index, "m": m,
                                   "temperature": temperatures[roll.index], "dispatch": "dynamic_slot"},
                    "warnings": [],
                }
                node, _ = self._db.create_node_with_state(
                    NodeCreate(session_id=parent.session_id, parent_id=request.parent_node_id, node_type=node_type,
                               branch_label=request.branch_label, user_raw_input=request.user_input,
                               assistant_output=roll.text, xray_metadata=xray),
                    parent_state.world_state, parent_state.npc_agendas,
                )
                nodes.append({
                    "node": node.model_dump(mode="json", exclude={"xray_metadata"}),
                    "index": roll.index, "temperature": temperatures[roll.index],
                    "critic": roll.audit,
                })
            return {"group_id": group_id, "m": m, "dispatch": {"id_slot": None, "temperatures": temperatures},
                    "nodes": nodes, "failures": failures}

    async def _roll(self, index: int, prompt: AssembledPrompt, prefix: PromptPrefix, user_input: str | None,
                    temperature: float, critic_enabled: bool) -> _Attempt | dict[str, Any]:
        envelope = await self._router.dispatch(NARRATOR_MODULE, ModuleRequest(
            prompt=prompt.prompt, output_format="jsonl", temperature=temperature,
            max_tokens=self._config.settings.generation_reserve_tokens, dynamic_slot=True,
        ))
        failure = {"index": index, "temperature": temperature}
        if envelope.status == "error":
            return failure | {"error": envelope.data.get("error")}
        parser = LineBufferedJsonlParser()
        events = parser.feed(envelope.data["text"]) + parser.flush()
        text = render_plain_text(events)
        if not text.strip():
            return failure | {"error": {"code": "EMPTY_RESPONSE", "message": "narrator returned no narrative text"}}
        if parser.malformed:
            envelope.data["malformed_lines"] = parser.malformed
        roll = _Attempt(index, prompt, events, text, envelope)
        if critic_enabled:  # audit unique (pas de ré-inférence en Multi-Roll : le joueur choisit)
            roll.verdict, roll.audit = await self._audit(prefix, user_input, text, index)
        return roll

    def _persist(self, request: TurnRequest, session_id: str, outcome: dict[str, Any]) -> SseEvent:
        attempts: list[_Attempt] = outcome["attempts"]
        final = attempts[-1]
        warnings = []
        if final.verdict is not None and not final.verdict.passed:
            warnings.append("CRITIC_MAX_RETRIES_EXCEEDED: dernière version retenue malgré le rejet du Critic")
        xray = {
            **_narrator_xray(final),
            "critic": {"enabled": outcome["critic_enabled"], "audits": [a.audit for a in attempts if a.audit]},
            "drafts_rejected": [
                {"attempt": a.index, "text": a.text, "violations": a.verdict.violations,
                 "fix_directive": a.verdict.fix_directive}
                for a in attempts[:-1] if a.verdict is not None
            ],
            "warnings": warnings,
        }
        parent_state = self._db.get_node_state(request.parent_node_id)
        assert parent_state is not None
        node, _ = self._db.create_node_with_state(
            NodeCreate(
                session_id=session_id, parent_id=request.parent_node_id, node_type=outcome["node_type"],
                branch_label=request.branch_label, user_raw_input=request.user_input,
                user_sublimated_text=request.user_sublimated_text, assistant_output=final.text, xray_metadata=xray,
            ),
            parent_state.world_state, parent_state.npc_agendas,
        )
        return SseEvent("turn_committed", {"node": node.model_dump(mode="json", exclude={"xray_metadata"}),
                                           "warnings": warnings})


CARRY_OVER = {"mode": "carry_over", "reason": "Module E (MOD-E1, M3) non implémenté : état T-1 reporté"}


def _narrator_xray(attempt: _Attempt) -> dict[str, Any]:
    envelope = attempt.envelope
    return {
        "prompt": attempt.prompt.to_xray(),
        "narrator": {
            "provider_profile": envelope.provider_profile, "latency_ms": envelope.latency_ms,
            "ttft_ms": envelope.data.get("ttft_ms"), "tokens_used": envelope.tokens_used,
            "tokens_prompt": envelope.tokens_prompt, "fallback_used": envelope.fallback_used,
            "attempts": [a.model_dump() for a in envelope.attempts],
            "malformed_lines": envelope.data.get("malformed_lines", []),
        },
        "events": [{"event": e.event, "data": e.data} for e in attempt.events],
        "sidecar": CARRY_OVER,
    }


def roll_temperatures(base: float, m: int) -> list[float]:
    """Températures distinctes autour de la valeur du profil : base, +0.2, -0.2, +0.4, -0.4…"""
    temps: list[float] = []
    offset = 0
    while len(temps) < m:
        for candidate in ((base,) if offset == 0 else (base + offset * 0.2, base - offset * 0.2)):
            value = round(min(max(candidate, 0.0), 2.0), 3)
            if value not in temps and len(temps) < m:
                temps.append(value)
        offset += 1
        if offset > 20:  # base aux bornes : on complète par pas réguliers
            temps += [round(0.1 * i, 3) for i in range(21) if round(0.1 * i, 3) not in temps][: m - len(temps)]
    return temps


def _error(code: str, message: str, **extra: Any) -> SseEvent:
    return SseEvent("error", {"code": code, "message": message, **extra})
