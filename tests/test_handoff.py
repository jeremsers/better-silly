"""MOD-A2 — Protocole Hand-off SOTA (Prompt-Package & import validé)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.orchestrator.handoff import EntityPackage, entity_package_schema, parse_entity_package

PACKAGE = {
    "schema_version": "1.6",
    "invariants": {"name": "Capitaine Valer", "core_traits": ["Rigide", "Observateur", "Rancunier"],
                   "internal_fractures": ["Loyal à la garde mais endetté envers la guilde"]},
    "mutable_state": {"location": "Poste_de_Garde", "emotional_vector": {"peur": 0.1, "colere": 0.6}},
    "hidden_agendas": [{"id": "agenda_arrestation", "objective": "Arrêter le joueur", "target": "Joueur",
                        "trigger_threshold": 0.8}],
    "stage_assets": {"sprite_manifest_id": "valer_v1_manifest"},
}

CHATTY = f"""Bien sûr ! Voici une fiche pensée pour l'émergence {{avec des tensions internes}} :

```json
{json.dumps(PACKAGE, ensure_ascii=False, indent=2)}
```

N'hésitez pas à me demander des variantes plus sombres."""


@pytest.fixture
def client(config_env: Path):
    with TestClient(create_app(env_file=config_env)) as c:
        yield c


def _session(client: TestClient) -> dict:
    return client.post("/sessions", json={"title": "La Clé Ruinée", "entities": [
        {"name": "Julien", "invariants": {"core_traits": ["Rusé"]}, "initial_state": {"location": "Boutique"}}]}).json()


def test_handoff_export_contains_schema(client: TestClient) -> None:
    boot = _session(client)
    response = client.post(f"/sessions/{boot['session']['id']}/handoff/export", json={
        "seed": "Un capitaine de la garde, intègre en apparence, endetté envers la guilde des voleurs.",
        "node_id": boot["root_node"]["node_id"]})
    assert response.status_code == 200
    body = response.json()
    assert body["schema_version"] == "1.6"
    assert body["schema"] == entity_package_schema()
    text = body["package_text"]

    # Le schéma JSON strict est embarqué tel quel dans le Prompt-Package (copier-coller autonome).
    blocks = re.findall(r"```json\n(.*?)```", text, re.DOTALL)
    embedded = [json.loads(b) for b in blocks]
    assert entity_package_schema() in embedded
    schema = embedded[-1]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {"schema_version", "invariants"}
    assert "PackageAgenda" in schema["$defs"] and schema["$defs"]["PackageAgenda"]["properties"]["trigger_threshold"][
        "maximum"] == 1.0

    # Contexte de session, graine, consignes orientées émergence, état du monde du nœud fourni.
    assert "endetté envers la guilde des voleurs" in text
    assert "La Clé Ruinée" in text and "Julien" in text and '"Rusé"' in text
    for keyword in ("fracture interne", "biais cognitifs", "agendas cachés", "variantes de gravité"):
        assert keyword in text
    assert '"location": "Boutique"' in text  # état effectif du nœud actif
    assert "jamais de\ntableaux" in text or "jamais de tableaux" in text


def test_handoff_import_strips_markdown_and_validates(client: TestClient) -> None:
    boot = _session(client)
    sid = boot["session"]["id"]

    # 1) Réponse bavarde + balises ```json : JSON isolé, validé, injecté dans le Module A.
    response = client.post(f"/sessions/{sid}/handoff/import", json={"response_text": CHATTY})
    assert response.status_code == 201, response.text
    entity = response.json()["entity"]
    assert entity["name"] == "Capitaine Valer"
    assert entity["invariants"] == {"core_traits": ["Rigide", "Observateur", "Rancunier"],
                                    "internal_fractures": ["Loyal à la garde mais endetté envers la guilde"]}
    assert entity["initial_state"] == PACKAGE["mutable_state"]
    # Liste d'agendas du contrat => dictionnaire indexé par id.
    assert entity["initial_agendas"] == {"agenda_arrestation": {
        "objective": "Arrêter le joueur", "target": "Joueur", "progress": 0.0, "threshold": 0.8, "triggered": False}}
    assert entity["sprite_manifest"] == {"sprite_manifest_id": "valer_v1_manifest"}
    assert [e["name"] for e in client.get(f"/sessions/{sid}/entities").json()] == ["Julien", "Capitaine Valer"]

    # 2) JSON au milieu du texte, sans balise ; mise à jour d'une entité existante + introduction en scène.
    inline = "Voici la version révisée : " + json.dumps({**PACKAGE, "invariants": {
        **PACKAGE["invariants"], "name": "Capitaine Valer d'Ostrel"}}) + " — bonne partie !"
    updated = client.post(f"/sessions/{sid}/handoff/import", json={
        "response_text": inline, "target_entity_id": entity["id"],
        "introduce_at_node_id": boot["root_node"]["node_id"]})
    assert updated.status_code == 201
    assert updated.json()["entity"]["id"] == entity["id"]
    assert updated.json()["entity"]["name"] == "Capitaine Valer d'Ostrel"
    assert entity["id"] in updated.json()["state"]["world_state"]["entities"]

    # 3) Champs manquants ou invalides : erreur détaillée avec la clé exacte en défaut.
    def errors(package: dict) -> list[dict]:
        bad = client.post(f"/sessions/{sid}/handoff/import",
                          json={"response_text": f"```json\n{json.dumps(package)}\n```"})
        assert bad.status_code == 422
        assert bad.json()["detail"]["code"] == "HANDOFF_INVALID"
        return bad.json()["detail"]["errors"]

    missing_name = {**PACKAGE, "invariants": {"core_traits": ["Rigide"]}}
    assert errors(missing_name) == [{"key": "invariants.name", "message": "Field required"}]
    too_high = {**PACKAGE, "hidden_agendas": [{**PACKAGE["hidden_agendas"][0], "trigger_threshold": 1.5}]}
    assert [e["key"] for e in errors(too_high)] == ["hidden_agendas.0.trigger_threshold"]
    arrays = {**PACKAGE, "mutable_state": {"inventaire": ["torche"]}}
    (array_error,) = errors(arrays)
    assert array_error["key"] == "mutable_state" and "mutable_state.inventaire" in array_error["message"]
    wrong_version = {**PACKAGE, "schema_version": "1.5", "surprise": True}
    assert sorted(e["key"] for e in errors(wrong_version)) == ["schema_version", "surprise"]

    no_json = client.post(f"/sessions/{sid}/handoff/import", json={"response_text": "Désolé, je ne peux pas."})
    assert no_json.status_code == 422 and no_json.json()["detail"]["code"] == "NO_JSON_FOUND"
    assert len(client.get(f"/sessions/{sid}/entities").json()) == 2  # aucun import invalide n'a écrit

    # Fonction pure : préfère le bloc balisé à un objet parasite dans le texte.
    decoy = 'Exemple de format : {"schema_version": "0"}\n```json\n' + json.dumps(PACKAGE) + "\n```"
    assert parse_entity_package(decoy) == EntityPackage.model_validate(PACKAGE)
