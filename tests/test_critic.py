"""MOD-D1 — Boucle de rétroaction synchrone : Critic (streaming optimiste, blocage TTS, archivage X-Ray)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from backend.modules.critic import VIOLATION_CATEGORIES

from .conftest import REPO_ROOT, drain_sidecar
from .test_turns import PASS, ScriptedLlama, execute, start

DRAFT_A = [  # brouillon godmoding, streamé en deux lignes
    '{"type": "narration", "text": "Tu cèdes aussitôt."}\n',
    '{"type": "narration", "text": "Tu tends ta bourse à Julien."}\n',
]
DRAFT_B = ['{"type": "dialogue", "char": "Julien", "emotion": "méfiant", "text": "Montre-moi l\'or d\'abord."}\n']
DRAFT_C = ['{"type": "narration", "text": "Julien compte les pièces, impassible."}\n']
GODMODING = {"pass": False, "violations": ["Godmoding: le joueur agit sans l'avoir décidé."],
             "fix_directive": "Ne décris que Julien."}
SYCOPHANCY = {"pass": False, "violations": ["Sycophancy: Julien cède sans raison."],
              "fix_directive": "Julien doit négocier."}


def names(events: list[tuple[str, dict]]) -> list[str]:
    return [n for n, _ in events]


@pytest.fixture
def grammars(config_env: Path) -> None:
    import shutil
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)


def test_critic_optimistic_stream_interruption(config_env: Path, grammars: None) -> None:
    fake = ScriptedLlama([DRAFT_A, DRAFT_B], [GODMODING, PASS])
    client, boot = start(config_env, fake)
    try:
        events = execute(client, parent_node_id=boot["root_node"]["node_id"], user_input="Je négocie.")
        seq = names(events)
        first_verdict = seq.index("critic_verdict")
        correction = seq.index("correction_applied")
        # Optimiste : le brouillon A entier est streamé AVANT le verdict (aucune attente du Critic).
        draft_a = [d["text"] for n, d in events[:first_verdict] if n == "text_chunk"]
        assert draft_a == ["Tu cèdes aussitôt.", "Tu tends ta bourse à Julien."]
        assert all(d["attempt"] == 0 for n, d in events[:first_verdict] if n == "text_chunk")
        # Rejet => interruption explicite du brouillon affiché, puis flux de la réécriture.
        assert events[first_verdict][1]["status"] == "fail"
        assert events[correction][1] | {"violations": None} == {
            "attempt": 1, "discarded_attempt": 0, "violations": None,
            "fix_directive": "Ne décris que Julien.", "notice": "Correction de cohérence appliquée"}
        rewrite = [d for n, d in events[correction:] if n == "text_chunk"]
        assert [d["attempt"] for d in rewrite] == [1] and rewrite[0]["char"] == "Julien"

        # Seule la réécriture validée est persistée ; le brouillon interrompu n'y figure pas.
        node = events[-1][1]["node"]
        assert node["assistant_output"] == "Julien : « Montre-moi l'or d'abord. »"
        assert "bourse" not in node["assistant_output"]
        # Réécriture silencieuse : directive corrective au Bloc 5 uniquement, Blocs 1-4 inchangés (Slot 0).
        first, second = fake.narrator_prompts
        cut = first.index("### [BLOC 5")
        assert second[:cut] == first[:cut]
        assert "Ne décris que Julien." in second[cut:].split("### [BLOC 6")[0]
        drain_sidecar(client)
    finally:
        client.__exit__(None, None, None)


def test_tts_holds_until_critic_pass(config_env: Path, grammars: None) -> None:
    fake = ScriptedLlama([DRAFT_A, DRAFT_B], [GODMODING, PASS])
    client, boot = start(config_env, fake)
    root = boot["root_node"]["node_id"]
    try:
        events = execute(client, parent_node_id=root, user_input="Je négocie.")
        seq = names(events)
        verdicts = [i for i, n in enumerate(seq) if n == "critic_verdict"]
        assert seq.count("tts_release") == 1 and "tts_withheld" not in seq
        release = seq.index("tts_release")
        assert release > verdicts[-1] and events[verdicts[-1]][1]["pass"] is True  # jamais avant pass == true
        assert release < seq.index("turn_committed")
        tts = events[release][1]
        assert tts["attempt"] == 1 and tts["reason"] == "critic_pass"
        assert tts["segments"] == [{"kind": "dialogue", "char": "Julien", "emotion": "méfiant",
                                    "text": "Montre-moi l'or d'abord."}]  # uniquement la version validée
        drain_sidecar(client)

        # Rejets jusqu'à max_retries : la synthèse vocale reste bloquée (tts_withheld).
        fake.narrations, fake.verdicts = [DRAFT_A, DRAFT_A, DRAFT_A], [GODMODING, GODMODING, GODMODING]
        exhausted = names(execute(client, parent_node_id=root, user_input="Encore."))
        assert "tts_release" not in exhausted
        assert exhausted[-2] == "tts_withheld"
        drain_sidecar(client)

        # Critic injoignable : il ne fige pas le récit, le TTS est libéré avec la raison tracée.
        fake.narrations, fake.verdicts = [DRAFT_C], ["pas un verdict"]
        events = execute(client, parent_node_id=root, user_input="Et alors ?")
        assert events[-2][0] == "tts_release" and events[-2][1]["reason"] == "critic_invalid_verdict"
        drain_sidecar(client)
    finally:
        client.__exit__(None, None, None)

    # Critic désactivé (absent de la matrice) : TTS libéré dès la fin du flux, sans verdict.
    matrix_path = config_env.parent / "routing_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    del matrix["modules"]["module_d_critic"]
    matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
    fake = ScriptedLlama([DRAFT_C])
    client, boot = start(config_env, fake)
    try:
        seq = names(execute(client, parent_node_id=boot["root_node"]["node_id"], user_input="x"))
        assert "critic_verdict" not in seq and seq[-2] == "tts_release"
        drain_sidecar(client)
    finally:
        client.__exit__(None, None, None)


def test_rejected_draft_saved_in_xray(config_env: Path, grammars: None) -> None:
    fake = ScriptedLlama([DRAFT_A, DRAFT_B, DRAFT_C], [GODMODING, SYCOPHANCY, PASS])
    client, boot = start(config_env, fake)
    try:
        events = execute(client, parent_node_id=boot["root_node"]["node_id"], user_input="Je négocie.")
        node_id = events[-1][1]["node"]["node_id"]
        xray = client.get(f"/nodes/{node_id}").json()["node"]["xray_metadata"]

        drafts = xray["drafts_rejected"]
        assert [d["attempt"] for d in drafts] == [0, 1]
        assert drafts[0]["text"] == "Tu cèdes aussitôt.\nTu tends ta bourse à Julien."
        assert drafts[0]["violations"] == GODMODING["violations"] and drafts[0]["fix_directive"] == "Ne décris que Julien."
        assert drafts[1]["text"] == "Julien : « Montre-moi l'or d'abord. »"
        assert drafts[1]["violations"] == SYCOPHANCY["violations"]
        for draft in drafts:  # traçabilité complète de chaque tentative
            assert draft["provider_profile"] == "local_llama_server_slot_0"
            assert draft["prompt_tokens"] > 0 and isinstance(draft["latency_ms"], int)
            assert all(e["event"] == "text_chunk" for e in draft["events"])
        critic = xray["critic"]
        assert [a["status"] for a in critic["audits"]] == ["fail", "fail", "pass"]
        assert critic["final_status"] == "pass" and critic["tts"] == "released"
        assert all(a["provider_profile"] == "local_llama_server_slot_0" for a in critic["audits"])
        assert xray["warnings"] == []
        assert client.get(f"/nodes/{node_id}").json()["node"]["assistant_output"] == "Julien compte les pièces, impassible."

        # Le Critic audite sous grammaire GBNF, sur le même préfixe que le Narrateur, brouillon au Bloc 7.
        cut = fake.narrator_prompts[0].index("### [BLOC 5")
        for prompt in fake.critic_prompts:
            assert prompt[:cut] == fake.narrator_prompts[0][:cut]
            assert prompt.index("Brouillon candidat") > prompt.index("### [BLOC 7")
        assert "Godmoding" in fake.critic_prompts[0] and "Agenda" in fake.critic_prompts[0]
        drain_sidecar(client)
    finally:
        client.__exit__(None, None, None)


def test_critic_grammar_enforces_categorized_violations() -> None:
    grammar = (REPO_ROOT / "grammars" / "critic_verdict.gbnf").read_text(encoding="utf-8")
    rules = dict(re.findall(r"^([\w-]+)\s+::=\s+(.+)$", grammar, re.M))
    assert set(re.findall(r'"(\w+)"', rules["category"])) == set(VIOLATION_CATEGORIES)
    assert rules["violation"].startswith('"\\"" category ": "')
    assert "{0,4}" in rules["violations"]  # au plus 5 violations
