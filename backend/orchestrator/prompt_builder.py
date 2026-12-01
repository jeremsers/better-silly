"""Assembleur de contexte déterministe (ORCH-01) — optimisé pour le Prefix Cache de llama-server.

Ordre strict des blocs :
  1-4  Socle préfixe commun : Univers & Invariants · World State JSON · RAG ancestral & Meta-Pins · Historique
  5-7  Dynamic-Tail         : Directives (pacing, corrections) · Rôle `[ROLE: …]` · Input / Payload

Garanties :
- sérialisation JSON canonique (`sort_keys=True`) : aucune permutation de clés n'invalide le KV cache ;
- les Blocs 1-4 ne dépendent que de (nœud, requête RAG du tour) : identiques octet pour octet entre les
  appels NARRATOR / CRITIC / WORLD_UPDATER d'un même tour ;
- `candidate_output` n'est injecté que dans le Bloc 7 ;
- l'éviction budgétaire ne touche que le Bloc 4 (tours les plus anciens d'abord), calculée contre une
  réserve de queue fixe pour que la longueur de la queue d'un rôle ne modifie pas le préfixe.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from functools import partial
from typing import Any, Protocol

from backend.config import Settings
from backend.database import Database, InvalidStateTransitionError
from backend.memory.graph_rag import strip_wikilinks
from backend.memory.memory_store import MemoryHit, RecallResult, empty_trace
from backend.memory.witnesses import active_witnesses, normalize_name
from backend.models.dag import Node, NodeType
from backend.orchestrator.merge_patch import effective_world_state
from backend.orchestrator.tokens import TokenCount, TokenCounter


class Role(StrEnum):
    NARRATOR = "NARRATOR"
    CRITIC = "CRITIC"
    SUBLIMATOR = "SUBLIMATOR"
    WORLD_UPDATER = "WORLD_UPDATER"
    PACING = "PACING"  # Directeur de Tension (Module C) — extension du jeu de rôles §3.3


# Rôles recevant le brouillon du tour (`candidate_output`), toujours et uniquement au Bloc 7.
AUDIT_ROLES = frozenset({Role.CRITIC, Role.WORLD_UPDATER, Role.PACING})

BLOCK_TITLES = {
    1: ("universe", "UNIVERS & INVARIANTS PNJ"),
    2: ("world_state", "WORLD STATE (T-1)"),
    3: ("rag_meta", "MÉMOIRE ANCESTRALE & META-PINS"),
    4: ("history", "HISTORIQUE RÉCENT"),
    5: ("directives", "DIRECTIVES DE RYTHME & SYSTÉMATIQUES"),
    6: ("role", "DIRECTIVE DE RÔLE"),
    7: ("payload", "INPUT DU TOUR"),
}

SYSTEMATIC_DIRECTIVES = (
    "Respecte strictement le World State (Bloc 2) et les invariants des PNJ (Bloc 1).",
    "Les agendas cachés guident les PNJ mais ne sont jamais révélés explicitement au joueur.",
    "Registre parlé sobre, sec et incarné : proscris le cabotinage emphatique, les tirades théâtrales et les formules grandiloquentes répétitives.",
)

# Schéma des lignes du Narrateur — miroir de grammars/narrative_jsonl.gbnf (MM-01).
NARRATIVE_JSONL_SCHEMA = (
    "{\"type\": \"narration\", \"text\": …} ; {\"type\": \"dialogue\", \"char\": …, \"emotion\": …, \"text\": …} ; {\"type\": \"stage\""
    ", \"char\": …, \"action\": \"enter\"|\"exit\"|\"update\", \"emotion\": …, \"outfit\": …, \"pos\": \"left\"|\"center\"|\"right\"} ; {\"type\": \"sfx\", \"cue\": …, \"vol\": 0.0-1.0}. Émotions : neutre, méfiant, agacé, amusé, surpris, tendu, hostile."
)

ROLE_INSTRUCTIONS = {
    Role.NARRATOR: (
        "Tu es le Narrateur. Poursuis la scène en ne décrivant que les PNJ et l'environnement : n'écris jamais "
        "les actions, pensées ou paroles du personnage joueur. Réponds en JSONL : exactement un objet JSON par "
        "ligne, dans cet ordre de clés : " + NARRATIVE_JSONL_SCHEMA + " Annonce chaque entrée ou sortie de "
        "personnage par une ligne stage (action enter / exit), et n'émets une ligne stage que si "
        "l'émotion, la tenue ou la position change. Sois concis : 3 à 8 lignes, puis arrête-toi pour laisser le "
        "joueur réagir. Aucun texte hors JSON."
    ),
    Role.CRITIC: (
        "Tu es le Critic (auditeur). Évalue le brouillon candidat du Bloc 7 selon la grille stricte : "
        "Sycophancy (un PNJ cède aux exigences du joueur sans justification psychologique), OOC (le PNJ trahit "
        "ses invariants du Bloc 1), Godmoding (actions, pensées ou paroles écrites à la place du joueur), "
        "Coherence (contraintes physiques du World State effectif du Bloc 2 : lieu, blessures, inventaire), "
        "Agenda (comportement contraire aux agendas cachés). Chaque violation commence par sa catégorie "
        '(ex. "Godmoding: …"). Réponds par un unique objet JSON : {"pass": bool, "violations": [str], '
        '"fix_directive": str | null} ; `fix_directive` dit au Narrateur comment réécrire.'
    ),
    Role.WORLD_UPDATER: (
        "Tu es le World Updater. Extrais du brouillon validé (Bloc 7) et de l'input joueur les changements "
        "factuels du monde (lieux, états émotionnels, blessures, inventaires, relations). Réponds par un unique "
        'objet JSON : {"state_merge_patch": {…}, "agenda_deltas": [{"agenda_id": str, "progress_delta": float}], '
        '"scene_changed": bool, "new_scene_cue": str | null, "episodic_summary": str | null, "importance": 0.0-1.0, '
        '"witnesses": [str], "perspective_notes": {nom: str}, '
        '"suggested_choices": [{"axis": "raison"|"empathie"|"audace"|"detour", "label": str, "text": str}]}. '
        "Le patch suit RFC 7396 et s'applique au World State du Bloc 2 : dictionnaires clé-valeur uniquement "
        "(jamais de tableaux), null supprime une clé, n'écris que ce qui change. `scene_changed` n'est vrai que si "
        "l'action quitte le lieu courant (ou si le décor change radicalement) — un rebondissement dans le même lieu "
        "ne change pas la scène ; `new_scene_cue` est alors un court libellé de décor réutilisable, lieu puis "
        "moment, 2 à 6 mots (ex. « Boutique de Julien, nuit »), sans verbe ni action ; sinon null. "
        "`episodic_summary` résume en une phrase factuelle ce qui mérite d'être mémorisé ; entoure de doubles "
        "crochets [[Nom]] les personnages, lieux et objets structurants. `\"witnesses\"` liste les noms des "
        "personnages présents et témoins directs du tour (\"*\" seulement pour un événement public connu de tous). "
        "`\"perspective_notes\"` : si et seulement si importance >= 0.65, une phrase par PNJ présent résumant sa "
        "projection colorée (sa lecture biaisée de l'événement selon ses objectifs et ses traits) ; sinon {}. "
        "`\"suggested_choices\"` propose au joueur exactement 4 actions pour le tour suivant, une par axe et dans cet "
        "ordre : raison (observer, questionner précisément, négocier, temporiser), empathie (apaiser, rassurer, "
        "chercher un terrain d'entente), audace (confronter, exiger, intimider, agir sans détour), detour (esquiver, "
        "bluffer, changer de sujet, dissimuler). `label` : 2 à 4 mots ; `text` : réplique ou action du joueur à la "
        "première personne, 140 caractères au plus, ancrée dans la scène et les PNJ présents."
    ),
    Role.PACING: (
        "Tu es le Directeur de Tension. À partir des métriques de rythme (Bloc 5) et du dernier tour (Bloc 7), "
        "décide si la scène stagne et formule une consigne silencieuse pour le prochain tour du Narrateur "
        "(rupture environnementale, pression d'un agenda caché, initiative d'un PNJ). Réponds par un unique "
        'objet JSON : {"stagnation": bool, "npc_initiative": bool, "directive": str | null}.'
    ),
    Role.SUBLIMATOR: (
        "Tu es le Sublimateur. Réécris l'intention du joueur (Bloc 7) en prose littéraire immersive, alignée sur "
        "le ton de la scène, sans ajouter d'action que le joueur n'a pas voulue. Réponds en texte brut."
    ),
}


class StateNotReadyError(InvalidStateTransitionError):
    code = "STATE_NOT_READY"


class PromptBudgetError(Exception):
    """Les blocs sanctuarisés (1-3) et la queue dépassent à eux seuls le budget de contexte."""


class MemorySearcher(Protocol):
    def search_memories(self, session_id: str, ancestor_ids: Sequence[str], query: str,
                        top_k: int = 5) -> list[MemoryHit]: ...


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(", ", ": "))


def _render(index: int, body: str) -> str:
    _, title = BLOCK_TITLES[index]
    return f"### [BLOC {index} — {title}]\n{body.rstrip()}\n\n"


@dataclass(frozen=True)
class PromptBlock:
    index: int
    key: str
    title: str
    text: str
    tokens: int
    exact: bool = True  # décompte issu du tokenizer du modèle (sinon heuristique)


@dataclass
class PromptPrefix:
    """Blocs 1-4 d'un tour, calculés une fois et partagés par tous les rôles."""

    node_id: str
    session_id: str
    blocks: list[PromptBlock]
    budget: int
    history_turns: int
    evicted_turns: int
    _turns: list[tuple[str, int]] = field(default_factory=list, repr=False)
    # M8 (COG-02) : trace RAG du Bloc 3 (persistée dans `nodes.rag_trace_json` du nœud généré)
    rag_trace: dict[str, Any] = field(default_factory=dict)
    _turn_ids: list[str] = field(default_factory=list, repr=False)  # nœud de chaque tour candidat au Bloc 4

    @property
    def text(self) -> str:
        return "".join(b.text for b in self.blocks)

    @property
    def tokens(self) -> int:
        return sum(b.tokens for b in self.blocks)

    @property
    def tokens_exact(self) -> bool:
        return all(b.exact for b in self.blocks)


@dataclass
class AssembledPrompt:
    role: Role
    prefix: PromptPrefix
    tail: list[PromptBlock]
    context_tokens: int
    generation_reserve: int
    warnings: list[str] = field(default_factory=list)

    @property
    def blocks(self) -> list[PromptBlock]:
        return self.prefix.blocks + self.tail

    @property
    def prompt(self) -> str:
        return self.prefix.text + "".join(b.text for b in self.tail)

    @property
    def total_tokens(self) -> int:
        return sum(b.tokens for b in self.blocks)

    @property
    def tokens_exact(self) -> bool:
        return all(b.exact for b in self.blocks)

    def to_xray(self) -> dict[str, Any]:
        return {
            "role": self.role.value,
            "node_id": self.prefix.node_id,
            "blocks": [
                {"index": b.index, "key": b.key, "title": b.title, "tokens": b.tokens, "text": b.text}
                for b in self.blocks
            ],
            "total_tokens": self.total_tokens,
            "tokens_exact": self.tokens_exact,
            "context_tokens": self.context_tokens,
            "generation_reserve": self.generation_reserve,
            "prefix_budget": self.prefix.budget,
            "history_turns": self.prefix.history_turns,
            "evicted_turns": self.prefix.evicted_turns,
            "warnings": self.warnings,
        }


class PromptBuilder:
    def __init__(self, db: Database, counter: TokenCounter, settings: Settings | Callable[[], Settings],
                 memory: MemorySearcher | None = None):
        self._db = db
        self._counter = counter
        self._settings_source = settings  # callable => suit le hot-reload de .env
        self._memory = memory

    @property
    def _settings(self) -> Settings:
        source = self._settings_source
        return source if isinstance(source, Settings) else source()

    # ---------------------------------------------------------------- API
    async def build(self, node_id: str, user_input: str | None, role: Role, *,
                    candidate_output: str | None = None, directives: Sequence[str] = (),
                    dormant_resonances: Sequence[str] = ()) -> AssembledPrompt:
        prefix = await self.build_prefix(node_id, user_input, dormant_resonances=dormant_resonances)
        return await self.assemble(prefix, role, user_input, candidate_output=candidate_output,
                                   directives=directives)

    async def build_prefix(self, node_id: str, user_input: str | None,
                           tail_reserve: int | None = None,
                           dormant_resonances: Sequence[str] = ()) -> PromptPrefix:
        node = self._db.get_node(node_id)
        state = self._db.get_node_state(node_id)
        if state is None:
            raise StateNotReadyError(f"node {node_id} has no committed state yet (sidecar pending)")
        lineage = self._db.get_lineage(node_id)
        entities = sorted(self._db.list_entities(node.session_id), key=lambda e: (e.name, e.id))
        session = self._db.get_session(node.session_id)

        universe = [f"Univers : {session.title}", "Entités :"]
        universe += [f"- {e.name} (id: {e.id}) — invariants : {canonical_json(e.invariants)}" for e in entities]
        if not entities:
            universe.append("(aucune)")
        world = (
            f"{canonical_json(effective_world_state(state.world_state))}\n"
            f"Agendas PNJ (cachés au joueur) : {canonical_json(state.npc_agendas)}"
        )

        query = user_input or _last_output(lineage) or session.title
        pins = self._db.list_active_meta_pins(node.session_id)
        history = _history_turns(lineage)[-self._settings.history_max_turns:]
        turn_ids = [turn_id for turn_id, _ in history]
        turns = [(text, (await self._counter.count(text)).tokens) for _, text in history]
        # M8 : témoins en scène (Stage), noms affichables, période réfractaire des deux derniers nœuds.
        display = {normalize_name(e.name): e.name for e in entities}
        # Les entités supprimées restent nommables : un `stage_cue` passé peut les désigner par identifiant.
        all_names = {e.id: e.name for e in self._db.list_entities(node.session_id, include_deleted=True)}
        # CLN-01 : un PNJ que le World State situe ailleurs que le décor courant n'est pas témoin de la scène.
        locations = {normalize_name(str(e.get("name"))): str(e["location"])
                     for e in effective_world_state(state.world_state).get("entities", {}).values()
                     if isinstance(e, dict) and e.get("name") and isinstance(e.get("location"), str)}
        scene = (state.sidecar_metadata.get("scene") or {}).get("cue")
        present = active_witnesses(lineage, all_names, locations, scene)
        recall_args = {"ancestor_ids": [n.node_id for n in lineage], "query": query, "active": present,
                       "cooldown": _recent_injections(lineage),
                       "names": [display.get(key, key) for key in present]}

        async def prefix_for(recent: set[str]) -> PromptPrefix:
            """Bloc 3 ∩ Bloc 4 = ∅ : les tours visibles au Bloc 4 (et le nœud de préfixe) sont exclus du RAG."""
            recall = await self._search(node.session_id, exclude=recent | {node_id}, **recall_args)
            fixed = [
                await self._block(1, "\n".join(universe)),
                await self._block(2, world),
                await self._block(3, _rag_block(recall.hits, pins, display, dormant_resonances)),
            ]
            prefix = PromptPrefix(node_id=node_id, session_id=node.session_id, blocks=fixed, budget=0,
                                  history_turns=0, evicted_turns=0, _turns=turns, rag_trace=recall.trace,
                                  _turn_ids=turn_ids)
            return await self._fit_history(prefix, tail_reserve or self._settings.tail_reserve_tokens)

        prefix = await prefix_for(set(turn_ids))
        if prefix.evicted_turns:
            # Tours anciens évincés par le budget : ils ne sont plus « récents » et redeviennent rappelables.
            prefix = await prefix_for(set(turn_ids[prefix.evicted_turns:]))
        return prefix

    async def assemble(self, prefix: PromptPrefix, role: Role, user_input: str | None, *,
                       candidate_output: str | None = None, directives: Sequence[str] = ()) -> AssembledPrompt:
        if candidate_output is not None and role not in AUDIT_ROLES:
            raise ValueError(f"candidate_output is only allowed for {sorted(AUDIT_ROLES)}, not {role}")
        tail_counts = [
            await self._block(5, "\n".join(f"- {d}" for d in (*SYSTEMATIC_DIRECTIVES, *directives))),
            await self._block(6, f"{ROLE_INSTRUCTIONS[role]}\n[ROLE: {role.value}]"),
            await self._block(7, _payload(role, user_input, candidate_output)),
        ]
        settings = self._settings
        assembled = AssembledPrompt(role=role, prefix=prefix, tail=tail_counts,
                                    context_tokens=settings.context_tokens_per_slot,
                                    generation_reserve=settings.generation_reserve_tokens)
        tail_tokens = sum(b.tokens for b in tail_counts)
        limit = settings.context_tokens_per_slot - settings.generation_reserve_tokens
        if prefix.tokens + tail_tokens > limit:
            # La queue excède la réserve : on resserre l'historique (préfixe divergent, signalé en X-Ray).
            assembled.prefix = await self._fit_history(prefix, tail_tokens)
            assembled.warnings.append(f"PREFIX_DIVERGENCE: tail of {tail_tokens} tokens exceeded the reserve")
        return assembled

    # ------------------------------------------------------------ internes
    async def _block(self, index: int, body: str) -> PromptBlock:
        text = _render(index, body)
        count: TokenCount = await self._counter.count(text)
        key, title = BLOCK_TITLES[index]
        return PromptBlock(index=index, key=key, title=title, text=text, tokens=count.tokens, exact=count.exact)

    async def _search(self, session_id: str, *, ancestor_ids: list[str], query: str, active: list[str],
                      exclude: set[str], cooldown: set[str], names: list[str]) -> RecallResult:
        """Rappel anti-bruit (COG-02) ; un `MemorySearcher` sans `recall` reste servi par `search_memories`."""
        top_k = self._settings.rag_top_k
        if self._memory is None or top_k == 0:
            return RecallResult([], {})
        recall = getattr(self._memory, "recall", None)
        if recall is not None:
            return await asyncio.to_thread(partial(
                recall, session_id, ancestor_ids, query, top_k, active_witnesses=active, exclude_node_ids=exclude,
                cooldown_node_ids=cooldown, entity_names=names,
            ))
        hits = await asyncio.to_thread(self._memory.search_memories, session_id, ancestor_ids, query, top_k)
        hits = [h for h in hits if h.node_id not in exclude]  # invariant Bloc 3 ∩ Bloc 4 = ∅ quel que soit le store
        trace = empty_trace(active)
        trace.update(injected_node_ids=[h.node_id for h in hits], hop0_ids=[h.node_id for h in hits])
        return RecallResult(hits, trace)

    async def _fit_history(self, prefix: PromptPrefix, tail_reserve: int) -> PromptPrefix:
        settings = self._settings
        budget = settings.context_tokens_per_slot - settings.generation_reserve_tokens - tail_reserve
        fixed = prefix.blocks[:3]
        header = await self._block(4, "(début de l'histoire)")
        sanctuarized = sum(b.tokens for b in fixed)
        if sanctuarized + header.tokens > budget:
            raise PromptBudgetError(
                f"blocks 1-3 need {sanctuarized} tokens but the prefix budget is {budget} tokens"
            )
        kept = list(prefix._turns)
        while kept and sanctuarized + header.tokens + sum(t for _, t in kept) > budget:
            kept.pop(0)  # éviction des tours les plus anciens uniquement
        history = await self._block(4, "".join(text for text, _ in kept) or "(début de l'histoire)")
        return PromptPrefix(
            node_id=prefix.node_id, session_id=prefix.session_id, blocks=[*fixed, history], budget=budget,
            history_turns=len(kept), evicted_turns=len(prefix._turns) - len(kept), _turns=prefix._turns,
            rag_trace=prefix.rag_trace, _turn_ids=prefix._turn_ids,
        )


def _history_turns(lineage: list[Node]) -> list[tuple[str, str]]:
    """Tours candidats au Bloc 4 : (node_id, texte), du plus ancien au plus récent."""
    turns = []
    for position, node in enumerate(lineage):
        if node.parent_id is None or node.node_type is NodeType.STATE_OVERRIDE:
            continue
        if node.node_type is NodeType.NPC_INITIATIVE:
            lines = [f"[Tour {position}] (Initiative PNJ)"]
        else:
            lines = [f"[Tour {position}] Joueur : {node.user_sublimated_text or node.user_raw_input or ''}"]
        lines.append(f"[Tour {position}] Narration : {node.assistant_output}")
        turns.append((node.node_id, "\n".join(lines) + "\n"))
    return turns


def _recent_injections(lineage: list[Node]) -> set[str]:
    """Période réfractaire P38 : souvenirs injectés lors des 2 derniers tours de la branche (traces RAG)."""
    return {node_id for node in lineage[-2:] for node_id in (node.rag_trace or {}).get("injected_node_ids", [])}


def _rag_block(hits: list[MemoryHit], pins: list, display: dict[str, str],
               dormant_resonances: Sequence[str] = ()) -> str:
    """Bloc 3 compact : souvenirs Hop 0 / Hop 1, projections colorées et encarts LAZY-01 Niveau 1."""
    rag = ["Souvenirs pertinents (lignée active) :"]
    for hit in hits:
        rag.append(f"- [Souvenir (Hop {hit.hop})] {strip_wikilinks(hit.summary_text)}")
        for key, note in sorted(hit.active_perspectives.items()):
            rag.append(f"  └─ [Projection de {display.get(key, key.title())}] : {strip_wikilinks(note)}")
    if not hits:
        rag.append("(aucun)")
    rag += ["Méta-connaissances épinglées :"]
    rag += [f"- {p.extracted_fact}" for p in pins] or ["(aucune)"]
    if dormant_resonances:
        rag += ["Entités du monde mentionnées (hydratation paresseuse) :"]
        rag += [f"- {encart}" for encart in dormant_resonances]
    return "\n".join(rag)


def _last_output(lineage: list[Node]) -> str | None:
    return next((n.assistant_output for n in reversed(lineage) if n.assistant_output), None)


def _payload(role: Role, user_input: str | None, candidate_output: str | None) -> str:
    if role in AUDIT_ROLES:
        return (f"Input joueur : {user_input if user_input is not None else '(initiative PNJ)'}\n\n"
                f"Brouillon candidat :\n{candidate_output or ''}")
    if user_input is None:
        return ""  # initiative PNJ : Bloc 7 vide
    return f"Joueur : {user_input}"
