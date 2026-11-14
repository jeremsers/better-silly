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
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import aclosing
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from backend.config import ConfigManager
from backend.database import Database
from backend.models.contracts import CriticVerdict, ModuleEnvelope, ModuleRequest, extract_json_object
from backend.models.dag import NodeCreate, NodeType
from backend.multimodal.tag_parser import LineBufferedJsonlParser, ParsedEvent, render_plain_text
from backend.orchestrator.prompt_builder import AssembledPrompt, PromptBuilder, PromptPrefix, Role
from backend.router.provider_router import ProviderRouter, StreamDelta, StreamResult

logger = logging.getLogger("orchestrator.turns")

NARRATOR_MODULE = "module_c_narrator"
CRITIC_MODULE = "module_d_critic"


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

    def _persist(self, request: TurnRequest, session_id: str, outcome: dict[str, Any]) -> SseEvent:
        attempts: list[_Attempt] = outcome["attempts"]
        final = attempts[-1]
        warnings = []
        if final.verdict is not None and not final.verdict.passed:
            warnings.append("CRITIC_MAX_RETRIES_EXCEEDED: dernière version retenue malgré le rejet du Critic")
        xray = {
            "prompt": final.prompt.to_xray(),
            "narrator": {
                "provider_profile": final.envelope.provider_profile, "latency_ms": final.envelope.latency_ms,
                "ttft_ms": final.envelope.data.get("ttft_ms"), "tokens_used": final.envelope.tokens_used,
                "tokens_prompt": final.envelope.tokens_prompt, "fallback_used": final.envelope.fallback_used,
                "attempts": [a.model_dump() for a in final.envelope.attempts],
                "malformed_lines": final.envelope.data.get("malformed_lines", []),
            },
            "critic": {"enabled": outcome["critic_enabled"], "audits": [a.audit for a in attempts if a.audit]},
            "drafts_rejected": [
                {"attempt": a.index, "text": a.text, "violations": a.verdict.violations,
                 "fix_directive": a.verdict.fix_directive}
                for a in attempts[:-1] if a.verdict is not None
            ],
            "events": [{"event": e.event, "data": e.data} for e in final.events],
            "sidecar": {"mode": "carry_over", "reason": "Module E (MOD-E1, M3) non implémenté : état T-1 reporté"},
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


def _error(code: str, message: str, **extra: Any) -> SseEvent:
    return SseEvent("error", {"code": code, "message": message, **extra})
