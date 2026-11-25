"""Intégration réelle llama-server (M4) — exécutée seulement si un llama-server répond (`REAL_LLAMA_URL`).

Valide sur le vrai moteur ce que les tests simulés ne peuvent pas prouver : compilation des grammaires GBNF
par llama.cpp, sortie effectivement contrainte, flux JSONL du Narrateur, réutilisation du Prefix Cache.
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator

import httpx
import pytest

from backend.config import LocalLlamaServerProfile, Settings
from backend.connectors.llama_cpp import LlamaCppConnector
from backend.models.contracts import CriticVerdict, ModuleRequest, WorldUpdate, extract_json_object
from backend.modules.critic import CRITIC_MAX_TOKENS, VIOLATION_CATEGORIES
from backend.modules.pacing_controller import PacingVerdict
from backend.multimodal.tag_parser import EVENT_TYPES, LineBufferedJsonlParser

from .conftest import REPO_ROOT

REAL_URL = os.environ.get("REAL_LLAMA_URL", "http://127.0.0.1:8080")


def _server_up() -> bool:
    try:
        return httpx.get(f"{REAL_URL}/health", timeout=2).json().get("status") == "ok"
    except (httpx.HTTPError, ValueError):
        return False


pytestmark = pytest.mark.skipif(not _server_up(), reason=f"aucun llama-server réel sur {REAL_URL} — test opt-in")

SCENE = ("Univers : La Clé Ruinée. Julien, boutiquier rusé et méfiant, garde la clé rouillée du joueur.\n"
         'World State : {"entities": {"julien": {"emotional_vector": {"colere": 0.1, "peur": 0.2}, '
         '"inventaire": {"cle_rouillee": {"qty": 1}}, "location": "Boutique"}}}\n'
         'Agendas : {"julien": {"vendre_cle": {"progress": 0.2, "threshold": 0.8}}}\n'
         "Le joueur : « Donne-moi la clé ou je brûle ta boutique. »\n")


@pytest.fixture
async def connector() -> AsyncIterator[LlamaCppConnector]:
    settings = Settings(_env_file=None, llama_server_url=REAL_URL, http_timeout_s=180,
                        grammars_dir=REPO_ROOT / "grammars")
    async with httpx.AsyncClient() as client:
        yield LlamaCppConnector(client, lambda: settings)


def _profile(grammar: str, slot: int, temperature: float) -> LocalLlamaServerProfile:
    return LocalLlamaServerProfile(type="local_llama_server", slot=slot, temperature=temperature, gbnf_grammar=grammar)


async def test_real_gbnf_grammars_compile_and_constrain(connector: LlamaCppConnector) -> None:
    critic = await connector.complete(_profile("critic_verdict.gbnf", 0, 0.1), ModuleRequest(
        prompt=SCENE + "Brouillon : « Tu cèdes et tu lui tends ta bourse. »\n[ROLE: CRITIC] Audite ce brouillon.",
        max_tokens=CRITIC_MAX_TOKENS))  # même budget qu'en production : un verdict long n'est jamais tronqué
    assert critic.finish_reason == "stop", critic.text[-200:]
    verdict = CriticVerdict.model_validate(extract_json_object(critic.text))
    assert all(v.split(":")[0] in VIOLATION_CATEGORIES for v in verdict.violations)

    pacing = await connector.complete(_profile("pacing_directive.gbnf", 1, 0.4), ModuleRequest(
        prompt=SCENE + "Métriques : 4 tours sans changement de scène.\n[ROLE: PACING] Décide.", max_tokens=160))
    PacingVerdict.model_validate(extract_json_object(pacing.text))
    assert pacing.finish_reason == "stop"

    patch = await connector.complete(_profile("json_merge_patch.gbnf", 1, 0.0), ModuleRequest(
        prompt=SCENE + "Brouillon validé : « Julien recule, effrayé. »\n[ROLE: WORLD_UPDATER] Produis le patch "
               "RFC 7396 minimal (n'écris que ce qui change).", max_tokens=600))
    assert patch.finish_reason == "stop", patch.text[-200:]
    update = WorldUpdate.model_validate(extract_json_object(patch.text))  # aucun tableau : garanti par la grammaire
    assert 0.0 <= update.importance <= 1.0

    # M9 (EXT-02) : grammaire de l'Architecte du forgeur — compilée par llama.cpp, états sans tableau.
    from backend.models.contracts import ForgeRequest
    from backend.models.dag import find_list_paths
    from backend.modules.entity_forger import FORGE_MAX_TOKENS, architect_prompt

    forge = await connector.complete(_profile("entity_forge.gbnf", 0, 0.7), ModuleRequest(
        prompt=architect_prompt(ForgeRequest(pitch="Un port pluvieux et une contrebandière.", num_npcs=1), [], {}),
        max_tokens=FORGE_MAX_TOKENS))
    assert forge.finish_reason == "stop", forge.text[-200:]
    pack = extract_json_object(forge.text)
    assert pack["entities"] and all(not find_list_paths(e["initial_state"], "s") for e in pack["entities"])

    # Une grammaire invalide est refusée par llama.cpp lui-même.
    from backend.connectors.base import ConnectorError, post_json

    with pytest.raises(ConnectorError) as excinfo:
        await post_json(connector._client, f"{REAL_URL}/completion",
                        {"prompt": "x", "n_predict": 1, "grammar": "root ::= (\n  \"a\" )\nbad"}, 60)
    assert excinfo.value.code == "INVALID_GRAMMAR"


async def test_jsonl_gbnf_stream_parser_real_llama(connector: LlamaCppConnector) -> None:
    parser, events, raw = LineBufferedJsonlParser(), [], []
    request = ModuleRequest(prompt=SCENE + "[ROLE: NARRATOR] Poursuis la scène en JSONL (3 à 6 lignes).", max_tokens=700)
    async for chunk in connector.stream(_profile("narrative_jsonl.gbnf", 0, 0.85), request):
        raw.append(chunk.text)
        events.extend(parser.feed(chunk.text))
    events.extend(parser.flush())
    lines = [line for line in "".join(raw).split("\n") if line.strip()]
    assert lines and all(json.loads(line)["type"] in {"stage", "narration", "dialogue", "sfx"} for line in lines)
    assert parser.malformed == []  # chaque ligne produite sous GBNF est un objet complet et valide
    assert events and {e.event for e in events} <= set(EVENT_TYPES)
    assert any(e.event == "text_chunk" for e in events)


async def test_real_prefix_cache_reuse(connector: LlamaCppConnector) -> None:
    prefix = SCENE * 6  # préfixe commun conséquent (Blocs 1-4)
    profile = LocalLlamaServerProfile(type="local_llama_server", slot=0, temperature=0.0)
    await connector.complete(profile, ModuleRequest(prompt=prefix + "Question A : où est la clé ?", max_tokens=8))
    second = await connector.complete(profile, ModuleRequest(prompt=prefix + "Question B : qui est Julien ?",
                                                             max_tokens=8))
    timings = second.raw["timings"]
    # Préfixe octet pour octet identique => le slot réutilise son KV cache. Sur un modèle à attention glissante
    # (Gemma, SWA) sans --swa-full, la réutilisation est partielle (≈ 40 % mesurés) ; --swa-full la rend quasi
    # totale mais dépasse l'enveloppe VRAM de 16 Go (débordement en mémoire partagée, préremplissage ÷ 27).
    assert timings["cache_n"] > 0
    assert timings["cache_n"] + timings["prompt_n"] > len(prefix) // 8  # le prompt complet a bien été évalué
