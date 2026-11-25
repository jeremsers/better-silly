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
from contextlib import aclosing, asynccontextmanager
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.config import CloudApiProfile, ConfigManager
from backend.database import Database
from backend.memory.witnesses import resolve_speaker_name
from backend.modules.choices import node_choices
from backend.models.contracts import CriticVerdict, ModuleEnvelope, ModuleRequest
from backend.modules.critic import Critic
from backend.modules.sublimator import SUBLIMATOR_MODULE
from backend.models.dag import Node, NodeCreate, NodeState, NodeType
from backend.multimodal.tag_parser import LineBufferedJsonlParser, ParsedEvent, render_plain_text
from backend.orchestrator.prompt_builder import AssembledPrompt, PromptBuilder, PromptPrefix, Role
from backend.router.provider_router import ProviderRouter, StreamDelta, StreamResult

logger = logging.getLogger("orchestrator.turns")

NARRATOR_MODULE = "module_c_narrator"
BGM_MODULE = "module_f_bgm"
SFX_MODULE = "module_f_sfx"
BGM_FADE_MS = 2500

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
    def __init__(self, message: str, owner: str = "turn"):
        super().__init__(message)
        self.owner = owner


class MultiRollFailedError(Exception):
    def __init__(self, failures: list[dict[str, Any]]):
        super().__init__(f"all {len(failures)} rolls failed")
        self.failures = failures


class TurnLocks:
    """Verrou applicatif par session : un seul tour, Multi-Roll ou Sidecar actif à la fois (MOD-E1)."""

    def __init__(self) -> None:
        self._locks: dict[str, asyncio.Lock] = {}
        self._owners: dict[str, str] = {}

    def get(self, session_id: str) -> asyncio.Lock:
        return self._locks.setdefault(session_id, asyncio.Lock())

    def busy(self, session_id: str) -> str | None:
        """Propriétaire courant du verrou (`turn`, `multi_roll`, `sidecar`), ou None s'il est libre."""
        return self._owners.get(session_id, "turn") if self.get(session_id).locked() else None

    def busy_sessions(self) -> dict[str, str]:
        """Toutes les sessions occupées et leur propriétaire (garde globale du Pause & Forge)."""
        return {sid: self._owners.get(sid, "turn") for sid, lock in self._locks.items() if lock.locked()}

    @asynccontextmanager
    async def hold(self, session_id: str, owner: str) -> AsyncIterator[None]:
        async with self.get(session_id):
            self._owners[session_id] = owner
            try:
                yield
            finally:
                self._owners.pop(session_id, None)


class TurnPipeline:
    def __init__(self, db: Database, router: ProviderRouter, builder: PromptBuilder, config: ConfigManager,
                 locks: TurnLocks, sidecar: Any | None = None, sfx: Any | None = None):
        self._db = db
        self._router = router
        self._builder = builder
        self._config = config
        self.locks = locks
        self.sidecar = sidecar  # SidecarRunner (MOD-E1) ; None => état T-1 reporté immédiatement
        self.sfx = sfx  # SfxEngine (EXT-01) ; None => indications sonores non résolues
        self._critic = Critic(router, builder, config)  # MOD-D1

    def persist_narrative_node(self, payload: NodeCreate, parent_state: NodeState) -> Node:
        """Nœud narratif écrit immédiatement ; son état est calculé en arrière-plan par le Sidecar.

        Sans Sidecar utile (Modules E et C-Pacing coupés, mode pur MVP-01) : nœud et état T-1 reporté
        (scène comprise) dans la même transaction, `committed` d'emblée — Fork et Multi-Roll restent libres.
        """
        if self.sidecar is None or not self.sidecar.needed:
            metadata = {**CARRY_OVER, **carried_scene(parent_state.sidecar_metadata)}
            if self.sidecar is not None:  # BGM seul actif : résolution immédiate sur la scène reportée
                metadata.update(self.sidecar.resolve_bgm(payload.session_id, {**parent_state.sidecar_metadata,
                                                                              **metadata},
                                                         parent_state.sidecar_metadata, False))
            node, _ = self._db.create_node_with_state(payload, parent_state.world_state, parent_state.npc_agendas,
                                                      metadata)
            return node
        node = self._db.create_node(payload)  # sidecar_status = 'pending'
        self.sidecar.schedule(node.node_id)
        return node

    def sfx_event(self, parsed: ParsedEvent, session_id: str, attempt: int) -> SseEvent | None:
        """EXT-01 : `sfx_cue` résolu sur CPU en bruitage jouable (`sfx`), si le module F-SFX est actif."""
        if parsed.event != "sfx_cue" or self.sfx is None or not self._config.routing_matrix.is_enabled(SFX_MODULE):
            return None
        try:
            match = self.sfx.resolve_cue(str(parsed.data.get("cue", "")), session_id)
        except Exception as exc:  # noqa: BLE001 — un bruitage ne doit jamais interrompre le récit
            logger.warning("sfx resolution failed: %s", exc)
            return None
        if match is None:
            return None
        return SseEvent("sfx", {**match.public(), "cue": parsed.data.get("cue"), "vol": parsed.data.get("vol", 1.0),
                                "attempt": attempt})

    def speaker_names(self, session_id: str) -> dict[str, str]:
        """Identifiant -> nom des entités de la session (supprimées comprises) pour `resolve_speaker_name`."""
        return {e.id: e.name for e in self._db.list_entities(session_id, include_deleted=True)}

    def pacing_directives(self, parent_node_id: str) -> list[str]:
        """Consigne du Directeur de Tension calculée par le Sidecar de T-1, injectée au Bloc 5."""
        state = self._db.get_node_state(parent_node_id)
        directive = (state.sidecar_metadata.get("pacing") or {}).get("directive") if state else None
        return [f"Directeur de Tension : {directive}"] if directive else []

    async def run(self, request: TurnRequest,
                  is_disconnected: Callable[[], Awaitable[bool]] | None = None) -> AsyncIterator[SseEvent]:
        parent = self._db.get_node(request.parent_node_id)
        busy = self.locks.busy(parent.session_id)
        if busy:
            yield _error(busy_code(busy), f"session busy ({busy})")
            return
        if request.user_sublimated_text is not None and (request.user_input is None
                                                         or not self._config.routing_matrix.is_enabled(SUBLIMATOR_MODULE)):
            # Module B désactivé (ou initiative PNJ) : user_sublimated_text reste nul, la saisie brute fait foi.
            request = request.model_copy(update={"user_sublimated_text": None})
        locked_run = aclosing(self._run_locked(request, parent.session_id))
        committed: str | None = None
        async with self.locks.hold(parent.session_id, "turn"), locked_run as events:
            async for event in events:
                if event.event == "_persist":
                    if is_disconnected is not None and await is_disconnected():
                        logger.info("client disconnected before commit: turn discarded")
                        return
                    persisted = self._persist(request, parent.session_id, event.data)
                    committed = persisted.data["node"]["node_id"]
                    yield persisted
                else:
                    yield event
        # Verrou libéré : le Sidecar peut écrire l'état ; la musique suit (scène, palier de tension) — M7.
        if committed is not None:
            cue = await self._bgm_cue(committed, request.parent_node_id)
            if cue is not None:
                yield SseEvent("bgm_cue", cue)
            choices = self._choices_event(committed)
            if choices is not None:
                yield SseEvent("choices", choices)

    def _choices_event(self, node_id: str) -> dict[str, Any] | None:
        """UI-01 : 4 choix « Low-Input » s'ils sont déjà connus en fin de flux (pas de Sidecar, ou Sidecar terminé —
        par exemple pendant l'attente bornée de `bgm_cue`). Sinon le client les lit au commit (`GET /nodes/{id}`) :
        le flux ne retient jamais le joueur pour eux."""
        task = self.sidecar.task_for(node_id) if self.sidecar is not None else None
        if task is not None and not task.done():
            return None
        choices = node_choices(self._db, node_id)
        return {**choices, "node_id": node_id} if choices else None

    async def _bgm_cue(self, node_id: str, parent_id: str) -> dict[str, Any] | None:
        """`bgm_cue` si la piste recommandée du nœud diffère de celle du parent (attente bornée du Sidecar)."""
        engine = getattr(self.sidecar, "bgm", None)
        if not self._config.routing_matrix.is_enabled(BGM_MODULE) or engine is None or engine.embedder is None:
            return None  # module coupé ou résolution impossible (bge-m3 absent) : le flux se ferme aussitôt
        task = self.sidecar.task_for(node_id)
        if task is not None:
            try:
                await asyncio.wait_for(asyncio.shield(task), timeout=self._config.settings.bgm_cue_wait_s)
            except TimeoutError:
                logger.info("bgm_cue skipped: sidecar still running for node %s", node_id)
                return None
            except Exception:  # noqa: BLE001 — Sidecar en échec : l'état T-1 est cloné, pas de nouvelle musique
                return None
        state, parent = self._db.get_node_state(node_id), self._db.get_node_state(parent_id)
        bgm = state.sidecar_metadata.get("bgm") if state else None
        previous = (parent.sidecar_metadata.get("bgm") or {}) if parent else {}
        if not bgm or bgm.get("track_id") == previous.get("track_id"):
            return None
        return {"track_id": bgm["track_id"], "title": bgm["title"], "url": bgm["url"], "loop": True,
                "fade_ms": BGM_FADE_MS, "tension_score": bgm.get("tension_score"),
                "match_score": bgm.get("match_score"), "reason": bgm.get("reason"), "node_id": node_id}

    async def _run_locked(self, request: TurnRequest, session_id: str) -> AsyncIterator[SseEvent]:
        settings = self._config.settings
        node_type = NodeType.NPC_INITIATIVE if request.user_input is None else NodeType.TURN
        turn_input = request.user_sublimated_text or request.user_input
        critic_enabled = self._critic.enabled
        prefix = await self._builder.build_prefix(request.parent_node_id, turn_input)
        speakers = self.speaker_names(session_id)
        yield SseEvent("turn_started", {
            "parent_node_id": request.parent_node_id, "node_type": node_type.value,
            "critic_enabled": critic_enabled, "max_retries": settings.critic_max_retries,
        })

        pacing = self.pacing_directives(request.parent_node_id)
        directives: list[str] = list(pacing)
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
                        for parsed in resolve_speakers(parser.feed(item.text), speakers):
                            events.append(parsed)
                            yield SseEvent(parsed.event, {**parsed.data, "attempt": index})
                            sfx = self.sfx_event(parsed, session_id, index)
                            if sfx is not None:
                                yield sfx
                    elif isinstance(item, StreamResult):
                        envelope = item.envelope
            for parsed in resolve_speakers(parser.flush(), speakers):
                events.append(parsed)
                yield SseEvent(parsed.event, {**parsed.data, "attempt": index})
                sfx = self.sfx_event(parsed, session_id, index)
                if sfx is not None:
                    yield sfx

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
                yield _tts_release(attempt, "critic_disabled")
                break
            audit = await self._critic.audit(prefix, turn_input, text, index)
            attempt.verdict, attempt.audit = audit.verdict, audit.record
            yield SseEvent("critic_verdict", {"attempt": index, "status": audit.status,
                                              **(audit.verdict.to_contract() if audit.verdict else {})})
            if not audit.blocking:
                # TTS débloqué uniquement sur pass == true (ou Critic hors service : il ne doit pas figer le récit).
                yield _tts_release(attempt, "critic_pass" if audit.status == "pass" else f"critic_{audit.status}")
                break
            if index == settings.critic_max_retries:
                yield SseEvent("tts_withheld", {"attempt": index, "reason": "critic_rejected",
                                                "violations": audit.verdict.violations if audit.verdict else []})
                break
            assert audit.verdict is not None
            directives = [*pacing, Critic.fix_directive(audit.verdict, index)]
            # Le brouillon déjà streamé est invalidé : l'UI l'interrompt (texte + TTS) avant la réécriture.
            yield SseEvent("correction_applied", {
                "attempt": index + 1, "discarded_attempt": index, "violations": audit.verdict.violations,
                "fix_directive": audit.verdict.fix_directive, "notice": "Correction de cohérence appliquée",
            })

        yield SseEvent("_persist", {"attempts": attempts, "node_type": node_type, "critic_enabled": critic_enabled,
                                    "rag_trace": prefix.rag_trace})

    async def multi_roll(self, request: MultiRollRequest) -> dict[str, Any]:
        """M générations parallèles depuis le même état source (DAG-03).

        Même prompt pour tous les rolls (Prefix Cache maximal), températures distinctes, `id_slot` omis :
        llama-server répartit les requêtes sur ses slots. Les rolls en échec sont écartés (M-1 nœuds valides).
        """
        parent = self._db.get_node(request.parent_node_id)
        busy = self.locks.busy(parent.session_id)
        if busy:
            raise TurnInProgressError(f"session busy ({busy})", owner=busy)
        async with self.locks.hold(parent.session_id, "multi_roll"):
            route = self._config.routing_matrix.modules[NARRATOR_MODULE]
            is_cloud = isinstance(route.primary, CloudApiProfile)
            m = request.m or (DEFAULT_ROLLS_CLOUD if is_cloud else DEFAULT_ROLLS_LOCAL)
            temperatures = roll_temperatures(getattr(route.primary, "temperature", 0.8), m)
            node_type = NodeType.NPC_INITIATIVE if request.user_input is None else NodeType.TURN
            prefix = await self._builder.build_prefix(request.parent_node_id, request.user_input)
            prompt = await self._builder.assemble(prefix, Role.NARRATOR, request.user_input,
                                                  directives=self.pacing_directives(request.parent_node_id))
            critic_enabled = self._critic.enabled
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
                node = self.persist_narrative_node(
                    NodeCreate(session_id=parent.session_id, parent_id=request.parent_node_id, node_type=node_type,
                               branch_label=request.branch_label, user_raw_input=request.user_input,
                               assistant_output=roll.text, xray_metadata=xray,
                               rag_trace=prefix.rag_trace),  # préfixe commun : même trace pour chaque roll
                    parent_state,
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
        events = resolve_speakers(parser.feed(envelope.data["text"]) + parser.flush(), self.speaker_names(
            self._db.get_node(prompt.prefix.node_id).session_id))
        text = render_plain_text(events)
        if not text.strip():
            return failure | {"error": {"code": "EMPTY_RESPONSE", "message": "narrator returned no narrative text"}}
        if parser.malformed:
            envelope.data["malformed_lines"] = parser.malformed
        roll = _Attempt(index, prompt, events, text, envelope)
        if critic_enabled:  # audit unique (pas de ré-inférence en Multi-Roll : le joueur choisit)
            audit = await self._critic.audit(prefix, user_input, text, index)
            roll.verdict, roll.audit = audit.verdict, audit.record
        return roll

    def _persist(self, request: TurnRequest, session_id: str, outcome: dict[str, Any]) -> SseEvent:
        attempts: list[_Attempt] = outcome["attempts"]
        final = attempts[-1]
        warnings = []
        if final.verdict is not None and not final.verdict.passed:
            warnings.append("CRITIC_MAX_RETRIES_EXCEEDED: dernière version retenue malgré le rejet du Critic")
        final_status = final.audit["status"] if final.audit else "disabled"
        xray = {
            **_narrator_xray(final),
            "critic": {
                "enabled": outcome["critic_enabled"],
                "audits": [a.audit for a in attempts if a.audit],
                "final_status": final_status,
                "tts": "withheld" if final_status == "fail" else "released",
            },
            # Brouillons streamés puis rejetés : conservés pour l'audit (§3.4).
            "drafts_rejected": [
                {"attempt": a.index, "text": a.text, "violations": a.verdict.violations,
                 "fix_directive": a.verdict.fix_directive, "provider_profile": a.envelope.provider_profile,
                 "latency_ms": a.envelope.latency_ms, "prompt_tokens": a.prompt.total_tokens,
                 "events": [{"event": e.event, "data": e.data} for e in a.events]}
                for a in attempts[:-1] if a.verdict is not None
            ],
            "warnings": warnings,
        }
        parent_state = self._db.get_node_state(request.parent_node_id)
        assert parent_state is not None
        node = self.persist_narrative_node(
            NodeCreate(
                session_id=session_id, parent_id=request.parent_node_id, node_type=outcome["node_type"],
                branch_label=request.branch_label, user_raw_input=request.user_input,
                user_sublimated_text=request.user_sublimated_text, assistant_output=final.text, xray_metadata=xray,
                rag_trace=outcome.get("rag_trace") or {},  # M8 : trace du Bloc 3 utilisé pour ce tour
            ),
            parent_state,
        )
        return SseEvent("turn_committed", {"node": node.model_dump(mode="json", exclude={"xray_metadata"}),
                                           "warnings": warnings})


CARRY_OVER = {"mode": "carry_over", "reason": "Sidecar inactif (World Updater et Directeur de Tension coupés) : "
                                             "état T-1 reporté"}


def carried_scene(parent_metadata: dict[str, Any]) -> dict[str, Any]:
    """Décor courant (MM-03) et musique d'ambiance (M7) reportés tels quels depuis le parent."""
    return {key: parent_metadata[key] for key in ("scene", "bgm") if parent_metadata.get(key)}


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
    }


def resolve_speakers(events: list[ParsedEvent], names: dict[str, str]) -> list[ParsedEvent]:
    """CLN-01 : un `char` désignant une entité par son identifiant devient son nom, avant émission SSE et persistance."""
    for parsed in events:
        char = parsed.data.get("char")
        if isinstance(char, str) and char:
            parsed.data["char"] = resolve_speaker_name(char, names)
    return events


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


def _tts_release(attempt: _Attempt, reason: str) -> SseEvent:
    """Signal de déclenchement TTS (MOD-D1) : uniquement les segments de la version validée."""
    segments = [e.data for e in attempt.events if e.event == "text_chunk"]
    return SseEvent("tts_release", {"attempt": attempt.index, "reason": reason, "segments": segments})


def busy_code(owner: str) -> str:
    """Code d'erreur 409 selon l'occupant du verrou de session."""
    return {"sidecar": "SIDECAR_RUNNING", "forge": "FORGE_RUNNING"}.get(owner, "TURN_IN_PROGRESS")


def _error(code: str, message: str, **extra: Any) -> SseEvent:
    return SseEvent("error", {"code": code, "message": message, **extra})
