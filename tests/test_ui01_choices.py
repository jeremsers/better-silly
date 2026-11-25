"""UI-01 (M9) — Mode « Flemme / Low-Input » : 4 choix pondérés sur les axes raison / empathie / audace / détour.

Contrat 3 (`suggested_choices`), grammaire GBNF, consigne du World Updater, persistance par le Sidecar, repli
déterministe (Sidecar coupé, mode pur, choix LLM incomplets), exposition `GET /nodes/{id}` et SSE `choices`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from backend.models.contracts import AXES, SuggestedChoice, WorldUpdate
from backend.modules.choices import fallback_choices
from backend.orchestrator.prompt_builder import ROLE_INSTRUCTIONS, Role

from .cog_support import CogLlama, dialogue, narration, stage, start_app
from .conftest import REPO_ROOT, drain_sidecar

LLM_CHOICES = [
    {"axis": "raison", "label": "Questionner Julien", "text": "Julien, d'où vient exactement cette clé ?"},
    {"axis": "empathie", "label": "Rassurer le marchand", "text": "Je pose une main apaisante sur le comptoir : je ne vous veux aucun mal."},
    {"axis": "audace", "label": "Exiger la clé", "text": "Je frappe le comptoir : donnez-moi cette clé, maintenant."},
    {"axis": "detour", "label": "Feindre le désintérêt", "text": "Je fais mine d'examiner une lanterne, l'air distrait."},
]


def _update(**extra) -> dict:
    return {"state_merge_patch": {}, "agenda_deltas": [], "scene_changed": True, "new_scene_cue": "Boutique de Julien, nuit",
            "episodic_summary": None, "importance": 0.3, "witnesses": ["Julien"], "perspective_notes": {}, **extra}


def _sse(text: str) -> list[tuple[str, dict]]:
    out = []
    for frame in text.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in frame.splitlines() if ": " in line)
        out.append((fields["event"], json.loads(fields["data"])))
    return out


def test_contract3_suggested_choices_are_optional_cleaned_and_bounded() -> None:
    assert AXES == ("raison", "empathie", "audace", "detour")
    assert WorldUpdate.model_validate({"state_merge_patch": {}}).suggested_choices == []
    update = WorldUpdate.model_validate({"state_merge_patch": {}, "suggested_choices": [
        *LLM_CHOICES[:2],
        {"axis": "raison", "label": "Doublon", "text": "ignoré"},          # axe déjà couvert : le premier prévaut
        {"axis": "colere", "label": "Hors axe", "text": "ignoré"},          # axe inconnu : écarté
        {"axis": "audace", "label": "Un libellé beaucoup trop long pour une carte de choix", "text": "x" * 300},
        {"axis": "detour", "label": "", "text": ""},                        # vide : écarté
    ]})
    axes = [c.axis for c in update.suggested_choices]
    assert axes == ["raison", "empathie", "audace"]
    long = update.suggested_choices[2]
    assert len(long.text) <= 140 and len(long.label) <= 40
    assert SuggestedChoice(axis="detour", label="Bluffer", text="Je bluffe.").axis == "detour"


def test_grammar_and_instructions_request_four_axis_choices() -> None:
    grammar = (REPO_ROOT / "grammars" / "json_merge_patch.gbnf").read_text(encoding="utf-8")
    rules = dict(re.findall(r"^([\w-]+)\s+::=\s+(.+)$", grammar, re.M))
    root = grammar[grammar.index("root  "):grammar.index("patch-object  ::=")]
    assert root.index("perspective_notes") < root.index("suggested_choices")
    for axis in AXES:
        assert f'\\"{axis}\\"' in rules["axis"]
    assert "{0,3}" in rules["choices"]
    instructions = ROLE_INSTRUCTIONS[Role.WORLD_UPDATER]
    for expected in ('"suggested_choices"', "raison", "empathie", "audace", "detour", "140"):
        assert expected in instructions, expected


def test_fallback_choices_are_deterministic_and_cover_the_four_axes() -> None:
    first = fallback_choices("Boutique de Julien, nuit", ["Julien"], seed="n1")
    assert [c["axis"] for c in first] == list(AXES)
    assert all(c["source"] == "fallback" and 0 < len(c["text"]) <= 140 and c["label"] for c in first)
    assert any("Julien" in c["text"] for c in first)
    assert fallback_choices("Boutique de Julien, nuit", ["Julien"], seed="n1") == first
    alone = fallback_choices(None, [], seed="root")
    assert [c["axis"] for c in alone] == list(AXES) and all("None" not in c["text"] for c in alone)


def test_sidecar_persists_llm_choices_and_completes_missing_axes(config_env: Path) -> None:
    """Gate 4 : le Sidecar produit les 4 choix (validés par la grammaire et Pydantic)."""
    fake = CogLlama()
    client, boot = start_app(config_env, fake)
    try:
        fake.turns += [[stage("Julien"), dialogue("Julien", "Vous revoilà.")], [narration("La pluie redouble.")]]
        fake.updates += [_update(suggested_choices=LLM_CHOICES), _update(suggested_choices=LLM_CHOICES[:2])]
        first = client.post("/turns/execute", json={"parent_node_id": boot["root_node"]["node_id"],
                                                    "user_input": "J'entre."})
        node = next(d for n, d in _sse(first.text) if n == "turn_committed")["node"]
        drain_sidecar(client)
        view = client.get(f"/nodes/{node['node_id']}").json()
        assert view["state"]["sidecar_metadata"]["choices"]["source"] == "llm"
        assert view["choices"]["source"] == "llm" and view["choices"]["items"][0]["text"] == LLM_CHOICES[0]["text"]
        assert "suggested_choices" in fake.updater_prompts[0]

        second = client.post("/turns/execute", json={"parent_node_id": node["node_id"], "user_input": "J'attends."})
        node2 = next(d for n, d in _sse(second.text) if n == "turn_committed")["node"]
        drain_sidecar(client)
        choices = client.get(f"/nodes/{node2['node_id']}").json()["choices"]
        assert choices["source"] == "mixed" and [c["axis"] for c in choices["items"]] == list(AXES)
        assert [c["source"] for c in choices["items"]] == ["llm", "llm", "fallback", "fallback"]
    finally:
        client.__exit__(None, None, None)


def test_pure_mode_streams_fallback_choices_and_root_has_choices(config_env: Path) -> None:
    fake = CogLlama()
    client, boot = start_app(config_env, fake)
    try:
        root = boot["root_node"]["node_id"]
        root_choices = client.get(f"/nodes/{root}").json()["choices"]
        assert root_choices["source"] == "fallback" and len(root_choices["items"]) == 4
        optional = [m["module_id"] for m in client.get("/config/modules").json()["modules"] if m["optional"]]
        client.patch("/config/modules", json={"modules": {m: {"enabled": False} for m in optional}})
        fake.turns.append([stage("Julien"), dialogue("Julien", "Encore vous ?")])
        events = _sse(client.post("/turns/execute", json={"parent_node_id": root, "user_input": "Bonsoir."}).text)
        names = [n for n, _ in events]
        assert names.index("choices") > names.index("turn_committed")  # mode pur : pas de Sidecar, choix immédiats
        streamed = next(d for n, d in events if n == "choices")
        assert streamed["source"] == "fallback" and [c["axis"] for c in streamed["items"]] == list(AXES)
        assert any("Julien" in c["text"] for c in streamed["items"])  # PNJ présent à l'issue du tour
        assert client.get(f"/nodes/{streamed['node_id']}").json()["choices"] == {
            k: v for k, v in streamed.items() if k != "node_id"}
    finally:
        client.__exit__(None, None, None)
