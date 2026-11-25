"""Sidecar de cohérence (MOD-E1) — cycle de vie asynchrone d'un nœud narratif.

    nœud écrit `pending` ─► [verrou de session] ─► World State Updater (Slot 1, JSON Merge Patch)
                                               ─► indexation épisodique LanceDB (CPU)
                                               ─► Directeur de Tension (Slot 1, si stagnation)
                                               ─► node_states + `committed` (transaction unique)
    échec / timeout ─► état T-1 du parent cloné dans node_states + `failed` (invariant 1:1, jamais NULL)
"""

from __future__ import annotations

import asyncio
import logging
import time
from functools import partial
from typing import Any

from backend.config import ConfigManager
from backend.database import Database, InvalidStateTransitionError
from backend.memory.defragmenter import LineageDefragmenter
from backend.modules.choices import complete_choices, fallback_choices, presence
from backend.memory.memory_store import MemoryStore
from backend.memory.witnesses import (
    PERSPECTIVE_MIN_IMPORTANCE,
    PUBLIC,
    normalize_name,
    normalize_witnesses,
    turn_witnesses,
)
from backend.models.contracts import WorldUpdate
from backend.models.dag import NodeState, SidecarStatus
from backend.modules.pacing_controller import PacingController
from backend.modules.world_updater import (
    WORLD_UPDATER_MODULE,
    WorldStateUpdater,
    WorldUpdateError,
    apply_world_update,
)
from backend.orchestrator.prompt_builder import PromptBuilder
from backend.orchestrator.turn_pipeline import TurnLocks, carried_scene
from backend.router.provider_router import ProviderRouter

BGM_MODULE = "module_f_bgm"
logger = logging.getLogger("orchestrator.sidecar")


def _ms(start: float) -> int:
    return round((time.perf_counter() - start) * 1000)


class SidecarRunner:
    def __init__(self, db: Database, router: ProviderRouter, builder: PromptBuilder, config: ConfigManager,
                 locks: TurnLocks, memory: MemoryStore | None = None, bgm: Any | None = None):
        self._db = db
        self.bgm = bgm  # BgmEngine (M7) : résolution de la musique d'ambiance après scène + tension
        self._builder = builder
        self._config = config
        self._locks = locks
        self._memory = memory
        self.updater = WorldStateUpdater(router, builder)
        self.pacing = PacingController(router, builder, config)
        self._tasks: set[asyncio.Task] = set()
        self._by_node: dict[str, asyncio.Task] = {}

    @property
    def needed(self) -> bool:
        """Faux si le World Updater et le Directeur de Tension sont coupés : l'état T-1 est reporté sans tâche."""
        return self._config.routing_matrix.is_enabled(WORLD_UPDATER_MODULE) or self.pacing.enabled

    # ------------------------------------------------------------ ordonnancement
    def schedule(self, node_id: str) -> asyncio.Task:
        """Lance le Sidecar en arrière-plan ; il attend le verrou de session (sérialisation par session)."""
        task = asyncio.create_task(self._guarded(node_id), name=f"sidecar:{node_id}")
        self._tasks.add(task)
        self._by_node[node_id] = task
        task.add_done_callback(self._tasks.discard)
        task.add_done_callback(lambda _: self._by_node.pop(node_id, None))
        return task

    def task_for(self, node_id: str) -> asyncio.Task | None:
        """Sidecar en cours pour ce nœud (le TurnPipeline l'attend pour émettre `bgm_cue`)."""
        return self._by_node.get(node_id)

    def resolve_bgm(self, session_id: str, metadata: dict[str, Any], parent_metadata: dict[str, Any],
                    scene_changed: bool) -> dict[str, Any]:
        """Piste d'ambiance du nœud (M7) : `{"bgm": …}` à fusionner dans les métadonnées, vide si module coupé."""
        if self.bgm is None or not self._config.routing_matrix.is_enabled(BGM_MODULE):
            return {}
        try:
            resolved = self.bgm.resolve_for_state(session_id, metadata, parent_metadata.get("bgm"), scene_changed)
        except Exception as exc:  # noqa: BLE001 — la musique ne doit jamais faire échouer l'état du monde
            logger.warning("bgm resolution failed: %s", exc)
            return {}
        return {"bgm": resolved}

    async def drain(self) -> None:
        """Attend la fin de tous les Sidecars en cours (tests, arrêt propre)."""
        while self._tasks:
            await asyncio.gather(*list(self._tasks), return_exceptions=True)

    def cancel_all(self) -> None:
        for task in list(self._tasks):
            task.cancel()

    def recover_pending(self) -> list[str]:
        """Au démarrage : relance le Sidecar des nœuds restés `pending` (arrêt brutal pendant un traitement)."""
        pending = self._db.list_pending_node_ids()
        for node_id in pending:
            self.schedule(node_id)
        return pending

    # ----------------------------------------------------------------- exécution
    async def _guarded(self, node_id: str) -> NodeState | None:
        node = self._db.get_node(node_id)
        async with self._locks.hold(node.session_id, "sidecar"):
            try:
                return await asyncio.wait_for(self.run(node_id), self._config.settings.sidecar_timeout_s)
            except TimeoutError:
                return self._fail(node_id, {"code": "TIMEOUT",
                                            "message": f"sidecar exceeded {self._config.settings.sidecar_timeout_s}s"})
            except asyncio.CancelledError:
                raise  # arrêt : le nœud reste `pending` et sera relancé au prochain démarrage
            except Exception as exc:  # noqa: BLE001 — un Sidecar ne doit jamais laisser un nœud orphelin
                logger.exception("sidecar crashed for node %s", node_id)
                return self._fail(node_id, {"code": "UNEXPECTED_ERROR", "message": f"{type(exc).__name__}: {exc}"})

    async def run(self, node_id: str) -> NodeState:
        start = time.perf_counter()
        node = self._db.get_node(node_id)
        if node.sidecar_status is not SidecarStatus.PENDING:
            state = self._db.get_node_state(node_id)
            assert state is not None
            return state
        assert node.parent_id is not None
        parent_state = self._db.get_node_state(node.parent_id)
        assert parent_state is not None

        if not self._config.routing_matrix.is_enabled(WORLD_UPDATER_MODULE):
            metadata: dict[str, Any] = {
                "mode": "carry_over", "reason": f"{WORLD_UPDATER_MODULE} désactivé ou absent de la matrice",
                **carried_scene(parent_state.sidecar_metadata),
            }
            if self.pacing.enabled:  # le Directeur de Tension reste actif sans World Updater
                turn_input = node.user_sublimated_text or node.user_raw_input
                previous = parent_state.sidecar_metadata.get("pacing", {}).get("metrics", {})
                metrics = self.pacing.measure(previous, False, 0)
                prefix = await self._builder.build_prefix(node.parent_id, turn_input)
                metadata["pacing"] = await self.pacing.plan(prefix, turn_input, node.assistant_output, metrics)
                metadata["duration_ms"] = _ms(start)
            metadata.update(self.resolve_bgm(node.session_id, metadata, parent_state.sidecar_metadata, False))
            return self._db.commit_node_state(node_id, parent_state.world_state, parent_state.npc_agendas, metadata)

        turn_input = node.user_sublimated_text or node.user_raw_input
        # Même préfixe (Blocs 1-4) que le tour : nœud parent T-1 + même requête RAG.
        prefix = await self._builder.build_prefix(node.parent_id, turn_input)
        try:
            current_scene = (parent_state.sidecar_metadata.get("scene") or {}).get("cue")
            update, envelope, prompt = await self.updater.propose(prefix, turn_input, node.assistant_output,
                                                                  current_scene)
        except WorldUpdateError as exc:
            extra = {"world_updater": _envelope_summary(exc.envelope)} if exc.envelope else {}
            return self._fail(node_id, exc.to_dict(), extra, start)

        applied = apply_world_update(parent_state.world_state, parent_state.npc_agendas, update)
        witnesses, perspectives = self._epistemic_metadata(node, update)
        memory = await self._index_memory(node.session_id, node_id, update.episodic_summary, update.importance,
                                          witnesses, perspectives)
        previous = parent_state.sidecar_metadata.get("pacing", {}).get("metrics", {})
        metrics = self.pacing.measure(previous, update.scene_changed, applied.magnitude)
        pacing = await self.pacing.plan(prefix, turn_input, node.assistant_output, metrics)

        metadata: dict[str, Any] = {
            "mode": "async",
            "status": "committed",
            "world_updater": {
                **_envelope_summary(envelope),
                "prompt_tokens": prompt.total_tokens,
                "patch": update.state_merge_patch,
                "agenda_deltas": [d.model_dump() for d in update.agenda_deltas],
                "scene_changed": update.scene_changed,
                "new_scene_cue": update.new_scene_cue,
            },
            "scene": _next_scene(parent_state.sidecar_metadata, update, node_id),
            "overrides_released": applied.overrides_released,
            "agendas": applied.agendas,
            "memory": memory,
            # M8 (COG-01) : témoins retenus (LLM ∪ Stage) et projections colorées conservées.
            "epistemic": {"witnesses": witnesses, "perspectives": perspectives},
            "pacing": pacing,
            "duration_ms": _ms(start),
        }
        # UI-01 (M9) : 4 choix « Low-Input » du World Updater, complétés axe par axe par le repli déterministe.
        scene = (metadata.get("scene") or {}).get("cue")
        metadata["choices"] = complete_choices([c.model_dump() for c in update.suggested_choices],
                                               fallback_choices(scene, presence(self._db, node_id), seed=node_id))
        scene_changed = bool(update.scene_changed and (update.new_scene_cue or "").strip())
        metadata.update(self.resolve_bgm(node.session_id, metadata, parent_state.sidecar_metadata, scene_changed))
        return self._db.commit_node_state(node_id, applied.world_state, applied.npc_agendas, metadata)

    def _epistemic_metadata(self, node, update: WorldUpdate) -> tuple[list[str], dict[str, str]]:
        """Témoins du tour (COG-01) : union déterministe des témoins du LLM et des présents sur le Stage.

        Les projections colorées ne sont retenues que si importance >= 0,65, et seulement pour des témoins.
        """
        names = {e.id: e.name for e in self._db.list_entities(node.session_id, include_deleted=True)}
        present = turn_witnesses(self._db.get_lineage(node.node_id), names)
        witnesses = normalize_witnesses([*update.witnesses, *present], names)
        if update.importance < PERSPECTIVE_MIN_IMPORTANCE:
            return witnesses, {}
        perspectives = {}
        for name, note in update.perspective_notes.items():
            key = normalize_name(names.get(name, name))
            if key and (key in witnesses or PUBLIC in witnesses):
                perspectives[key] = note
        return witnesses, perspectives

    async def _index_memory(self, session_id: str, node_id: str, summary: str | None, importance: float,
                            witnesses: list[str] | None = None,
                            perspectives: dict[str, str] | None = None) -> dict[str, Any]:
        if self._memory is None:
            return {"status": "disabled"}
        if not summary or not summary.strip():
            return {"status": "skipped", "reason": "no episodic_summary"}
        try:
            memory_id = await asyncio.to_thread(partial(
                self._memory.add_memory, session_id, node_id, summary.strip(), importance,
                witnesses=witnesses or [], perspective_notes=perspectives or {},
            ))
        except Exception as exc:  # noqa: BLE001 — l'indexation RAG n'invalide pas la mise à jour d'état
            logger.warning("episodic indexing failed for node %s: %s", node_id, exc)
            return {"status": "error", "message": str(exc)[:300]}
        indexed: dict[str, Any] = {"status": "indexed", "memory_id": memory_id, "importance": importance}
        if isinstance(self._memory, MemoryStore):  # COG-03 : « sommeil profond » de lignée, sur CPU
            try:
                indexed["defrag"] = await asyncio.to_thread(
                    LineageDefragmenter(self._memory).consolidate_branch_memories, session_id, node_id,
                    self._db.get_ancestor_ids(node_id), {"memory_id": memory_id},
                )
            except Exception as exc:  # noqa: BLE001 — la défragmentation n'invalide jamais l'état du monde
                logger.warning("lineage defragmentation failed for node %s: %s", node_id, exc)
                indexed["defrag"] = {"status": "error", "message": str(exc)[:300]}
        return indexed

    def _parent_scene(self, node_id: str) -> dict[str, Any]:
        """Un échec clone T-1 : le décor de T-1 est conservé lui aussi."""
        try:
            parent_id = self._db.get_node(node_id).parent_id
            parent = self._db.get_node_state(parent_id) if parent_id else None
        except Exception:  # noqa: BLE001 — métadonnée d'affichage, jamais bloquante
            return {}
        return carried_scene(parent.sidecar_metadata) if parent else {}

    def _fail(self, node_id: str, error: dict[str, Any], extra: dict[str, Any] | None = None,
              start: float | None = None) -> NodeState | None:
        logger.warning("sidecar failed for node %s: [%s] %s", node_id, error.get("code"), error.get("message"))
        metadata = {"mode": "async", "status": "failed", "error": error, **self._parent_scene(node_id), **(extra or {})}
        if start is not None:
            metadata["duration_ms"] = _ms(start)
        try:
            return self._db.fail_node_state(node_id, metadata)
        except InvalidStateTransitionError:
            return self._db.get_node_state(node_id)  # déjà finalisé (course improbable)


def _next_scene(parent_metadata: dict[str, Any], update, node_id: str) -> dict[str, Any] | None:
    """Décor courant (MM-03) : le dernier `new_scene_cue` de la lignée, reporté de nœud en nœud."""
    cue = (update.new_scene_cue or "").strip()
    if update.scene_changed and cue:
        return {"cue": cue, "node_id": node_id}
    return parent_metadata.get("scene")


def _envelope_summary(envelope) -> dict[str, Any]:
    return {"provider_profile": envelope.provider_profile, "latency_ms": envelope.latency_ms,
            "tokens_used": envelope.tokens_used, "status": envelope.status,
            "attempts": [a.model_dump() for a in envelope.attempts]}
