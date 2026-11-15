"""ORCH-01 — Assembleur de Contexte Déterministe."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path

import httpx
import pytest

from backend.config import Settings
from backend.connectors.llama_cpp import LlamaCppConnector
from backend.database import Database
from backend.memory.memory_store import MemoryHit
from backend.models.dag import NodeCreate, NodeType, SessionCreate
from backend.orchestrator.prompt_builder import (
    PromptBudgetError,
    PromptBuilder,
    Role,
    StateNotReadyError,
    canonical_json,
)
from backend.orchestrator.tokens import HeuristicTokenCounter, LlamaServerTokenCounter, TokenCount

CANDIDATE = '{"type": "dialogue", "char": "Julien", "text": "CANDIDAT-UNIQUE-7f3a"}'


class WordCounter:
    """Compteur exact déterministe (1 token par mot) pour des budgets lisibles."""

    async def count(self, text: str) -> TokenCount:
        return TokenCount(len(text.split()), exact=True)


class FakeMemory:
    def __init__(self) -> None:
        self.queries: list[tuple[str, tuple[str, ...], str]] = []

    def search_memories(self, session_id: str, ancestor_ids: Sequence[str], query: str,
                        top_k: int = 5) -> list[MemoryHit]:
        self.queries.append((session_id, tuple(ancestor_ids), query))
        return [MemoryHit("m1", session_id, ancestor_ids[0], "La clé ruinée est cachée dans les égouts.",
                          0.8, 0, 0.1)]


def make_settings(**overrides) -> Settings:
    return Settings(_env_file=None, **overrides)


@pytest.fixture
def world(tmp_path: Path) -> dict:
    db = Database(tmp_path / "dag.sqlite").initialize()
    boot = db.create_session(
        SessionCreate(title="La Clé Ruinée", entities=[
            {"name": "Julien", "invariants": {"core_traits": ["Rusé"]},
             "initial_state": {"location": "Boutique", "emotional_vector": {"peur": 0.4, "colere": 0.1}},
             "initial_agendas": {"agenda_trahison": {"progress": 0.1}}},
            {"name": "Capitaine Valer", "invariants": {"core_traits": ["Rigide"]},
             "initial_state": {"location": "Poste_de_Garde"}},
        ]),
        {"modules": {}},
    )
    state = boot.root_state
    sid, parent = boot.session.id, boot.root_node.node_id
    turns = []
    for i in range(6):
        node, _ = db.create_node_with_state(
            NodeCreate(session_id=sid, parent_id=parent, user_raw_input=f"Action joueur numéro {i}",
                       assistant_output=f"Réponse narrative numéro {i} " + "mot " * 20),
            state.world_state, state.npc_agendas,
        )
        parent = node.node_id
        turns.append(parent)
    return {"db": db, "session": sid, "root": boot.root_node.node_id, "turns": turns, "boot": boot}


def builder(world: dict, counter=None, memory=None, **settings) -> PromptBuilder:
    return PromptBuilder(world["db"], counter or WordCounter(), make_settings(**settings), memory)


async def test_prefix_cache_header_consistency(world: dict, tmp_path: Path) -> None:
    memory = FakeMemory()
    b = builder(world, memory=memory)
    head = world["turns"][-1]

    first = await b.build(head, "Je demande la clé.", Role.NARRATOR)
    second = await b.build(head, "Je demande la clé.", Role.NARRATOR)
    assert first.prompt == second.prompt  # déterminisme octet pour octet
    assert [blk.index for blk in first.blocks] == [1, 2, 3, 4, 5, 6, 7]
    assert first.prompt.startswith(first.prefix.text)
    assert first.prefix.text == "".join(blk.text for blk in first.blocks[:4])

    # Le préfixe ne dépend pas du rôle.
    sublimator = await b.build(head, "Je demande la clé.", Role.SUBLIMATOR)
    assert sublimator.prefix.text == first.prefix.text

    # Sérialisation canonique : l'ordre d'insertion des clés n'altère pas le Bloc 2.
    db, sid = world["db"], world["session"]
    state = world["boot"].root_state
    shuffled_world = json.loads(json.dumps(state.world_state))
    shuffled_world["entities"] = dict(reversed(list(shuffled_world["entities"].items())))
    for entity in shuffled_world["entities"].values():
        for key in list(entity):
            entity[key] = entity.pop(key)  # réinsertion => ordre différent
        if "emotional_vector" in entity:
            entity["emotional_vector"] = dict(reversed(list(entity["emotional_vector"].items())))
    twin, _ = db.create_node_with_state(
        NodeCreate(session_id=sid, parent_id=world["root"], node_type=NodeType.STATE_OVERRIDE),
        shuffled_world, state.npc_agendas,
    )
    original = await b.build(world["root"], "x", Role.NARRATOR)
    permuted = await b.build(twin.node_id, "x", Role.NARRATOR)
    assert json.dumps(shuffled_world) != json.dumps(state.world_state)
    assert permuted.blocks[1].text == original.blocks[1].text
    assert '"colere": 0.1, "peur": 0.4' in original.blocks[1].text  # clés triées
    assert canonical_json({"b": 1, "a": 2}) == '{"a": 2, "b": 1}'


async def test_role_directive_placement_at_tail(world: dict) -> None:
    b = builder(world)
    head = world["turns"][-1]
    for role in Role:
        candidate = CANDIDATE if role in (Role.CRITIC, Role.WORLD_UPDATER) else None
        assembled = await b.build(head, "Je demande la clé.", role, candidate_output=candidate,
                                  directives=["Rupture environnementale : une cloche sonne."])
        prompt = assembled.prompt
        tags = re.findall(r"\[ROLE: [A-Z_]+\]", prompt)
        assert tags == [f"[ROLE: {role.value}]"], tags  # exactement un tag, celui du rôle
        tag_at = prompt.index(tags[0])
        # Tout le socle (1-4) et les directives (5) précèdent le tag ; seul le Bloc 7 le suit.
        for blk in assembled.blocks[:5]:
            assert prompt.index(blk.text) + len(blk.text) <= tag_at
        after_tag = prompt[tag_at + len(tags[0]):]
        assert after_tag.lstrip("\n") == assembled.blocks[6].text
        assert "Rupture environnementale" in assembled.blocks[4].text
        assert prompt.index("Rupture environnementale") > prompt.index(assembled.blocks[3].text)


async def test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged(world: dict) -> None:
    memory = FakeMemory()
    b = builder(world, memory=memory)
    head, user_input = world["turns"][-1], "Je menace de brûler le magasin."

    prefix = await b.build_prefix(head, user_input)  # calculé une fois par tour
    narrator = await b.assemble(prefix, Role.NARRATOR, user_input)
    critic = await b.assemble(prefix, Role.CRITIC, user_input, candidate_output=CANDIDATE)
    updater = await b.assemble(prefix, Role.WORLD_UPDATER, user_input, candidate_output=CANDIDATE)
    # Même via build() complet (préfixe recalculé), les Blocs 1-4 restent identiques.
    critic_rebuilt = await b.build(head, user_input, Role.CRITIC, candidate_output=CANDIDATE)

    reference = [blk.text for blk in narrator.blocks[:4]]
    for assembled in (critic, updater, critic_rebuilt):
        assert [blk.text for blk in assembled.blocks[:4]] == reference
        assert assembled.prompt.startswith("".join(reference))
        # candidate_output : uniquement dans le Bloc 7.
        assert "CANDIDAT-UNIQUE-7f3a" in assembled.blocks[6].text
        assert all("CANDIDAT-UNIQUE-7f3a" not in blk.text for blk in assembled.blocks[:6])
        assert not assembled.warnings
    assert "CANDIDAT-UNIQUE-7f3a" not in narrator.prompt
    # La requête RAG est celle du tour (identique pour tous les rôles).
    assert {q[2] for q in memory.queries} == {user_input}

    with pytest.raises(ValueError):
        await b.assemble(prefix, Role.NARRATOR, user_input, candidate_output=CANDIDATE)


async def test_budget_evicts_only_oldest_history(world: dict) -> None:
    roomy = await builder(world).build(world["turns"][-1], "x", Role.NARRATOR)
    assert roomy.prefix.evicted_turns == 0 and roomy.prefix.history_turns == 6

    sanctuarized = sum(blk.tokens for blk in roomy.blocks[:3])
    tail = sum(blk.tokens for blk in roomy.tail)
    # Budget du préfixe = sanctuarisé + en-tête du Bloc 4 + ~2 tours (≈ 33 tokens chacun).
    tight_ctx = sanctuarized + 10 + 70 + 50 + tail
    tight = await builder(world, context_tokens_per_slot=tight_ctx, generation_reserve_tokens=50,
                          tail_reserve_tokens=tail).build(world["turns"][-1], "x", Role.NARRATOR)
    assert not tight.warnings
    assert [blk.text for blk in tight.blocks[:3]] == [blk.text for blk in roomy.blocks[:3]]  # sanctuarisés
    assert 0 < tight.prefix.history_turns < 6
    assert tight.prefix.evicted_turns == 6 - tight.prefix.history_turns
    history = tight.blocks[3].text
    assert "numéro 5" in history and "numéro 0" not in history  # les plus anciens partent d'abord
    assert tight.prefix.tokens <= tight.prefix.budget

    with pytest.raises(PromptBudgetError):
        await builder(world, context_tokens_per_slot=sanctuarized, generation_reserve_tokens=1,
                      tail_reserve_tokens=1).build(world["turns"][-1], "x", Role.NARRATOR)


async def test_oversized_tail_tightens_history_with_warning(world: dict) -> None:
    probe = builder(world)
    prefix = await probe.build_prefix(world["turns"][-1], "x")
    short_tail = sum(b.tokens for b in (await probe.assemble(prefix, Role.CRITIC, "x", candidate_output="x")).tail)
    # Budget calibré sur la queue mesurée : le préfixe complet tient avec 60 tokens de marge…
    ctx = prefix.tokens + short_tail + 100 + 60
    b = builder(world, context_tokens_per_slot=ctx, generation_reserve_tokens=100, tail_reserve_tokens=short_tail)
    fitted = await b.build_prefix(world["turns"][-1], "x")
    assert fitted.evicted_turns == 0
    # …mais un brouillon de 150 tokens déborde la réserve : l'historique est resserré et signalé.
    critic = await b.assemble(fitted, Role.CRITIC, "x", candidate_output="mot " * 150)
    assert critic.warnings and critic.warnings[0].startswith("PREFIX_DIVERGENCE")
    assert critic.prefix.evicted_turns > 0
    assert critic.total_tokens <= ctx - 100


async def test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected(world: dict) -> None:
    b = builder(world)
    npc = await b.build(world["turns"][-1], None, Role.NARRATOR)
    assert npc.blocks[6].text == "### [BLOC 7 — INPUT DU TOUR]\n\n\n"
    assert "Joueur :" not in npc.blocks[6].text

    pending = world["db"].create_node(NodeCreate(session_id=world["session"], parent_id=world["turns"][-1],
                                                 user_raw_input="y", assistant_output="z"))
    with pytest.raises(StateNotReadyError):
        await b.build(pending.node_id, "x", Role.NARRATOR)


async def test_overrides_are_merged_into_effective_world_state(world: dict) -> None:
    db, boot = world["db"], world["boot"]
    julien = next(e for e in boot.entities if e.name == "Julien")
    world_state = json.loads(json.dumps(boot.root_state.world_state))
    world_state["entities_overrides"] = {julien.id: {"location": "Égouts"}}
    node, _ = db.create_node_with_state(
        NodeCreate(session_id=world["session"], parent_id=world["root"], node_type=NodeType.STATE_OVERRIDE),
        world_state, boot.root_state.npc_agendas,
    )
    block2 = (await builder(world).build(node.node_id, "x", Role.NARRATOR)).blocks[1].text
    assert '"location": "Égouts"' in block2 and '"location": "Boutique"' not in block2
    assert "entities_overrides" not in block2


async def test_llama_server_token_counter_exact_cached_and_fallback() -> None:
    calls = []

    async def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append(body)
        return httpx.Response(200, json={"tokens": list(range(len(body["content"].split()) * 2))})

    settings = make_settings(llama_server_url="http://llama.test:8080")
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    counter = LlamaServerTokenCounter(LlamaCppConnector(client, lambda: settings))
    assert await counter.count("un deux trois") == TokenCount(6, exact=True)
    assert await counter.count("un deux trois") == TokenCount(6, exact=True)
    assert len(calls) == 1 and calls[0]["add_special"] is False  # cache

    async def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    offline = LlamaServerTokenCounter(
        LlamaCppConnector(httpx.AsyncClient(transport=httpx.MockTransport(down)), lambda: settings)
    )
    fallback = await offline.count("abcdefgh")
    assert fallback == await HeuristicTokenCounter().count("abcdefgh") and not fallback.exact


async def test_token_counter_circuit_breaker_skips_unreachable_server() -> None:
    calls = []

    async def refused(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ConnectError("refused", request=request)

    now = [100.0]
    settings = make_settings(llama_server_url="http://llama.test:8080")
    connector = LlamaCppConnector(httpx.AsyncClient(transport=httpx.MockTransport(refused)), lambda: settings)
    counter = LlamaServerTokenCounter(connector, cooldown_s=30.0, clock=lambda: now[0])

    for text in ("bloc un", "bloc deux", "bloc trois"):
        assert not (await counter.count(text)).exact
    assert len(calls) == 1 and not counter.available  # un seul aller-retour réseau, puis heuristique directe

    now[0] += 31.0  # refroidissement écoulé : nouvelle tentative
    await counter.count("bloc quatre")
    assert len(calls) == 2
