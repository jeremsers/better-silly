"""MVP-02 — Gestionnaire de sauvegardes & export de campagne (archive .zip portable)."""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import zipfile
from collections.abc import Sequence
from pathlib import Path

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.database import SCHEMA_VERSION, SNAPSHOT_COLUMNS
from backend.main import create_app
from backend.memory.memory_store import EMBEDDING_DIM, MemoryStore
from backend.models.dag import EntityUpdate, NodeCreate
from backend.orchestrator.campaign import remap_snapshot

from .conftest import EMPTY_WORLD_UPDATE, NO_STAGNATION, REPO_ROOT, drain_sidecar

PASS = {"pass": True, "violations": [], "fix_directive": None}
PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 4


class HashEmbedder:
    """Embedder déterministe (dim 1024) : sac de mots haché, normalisé."""

    dim = EMBEDDING_DIM

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        out = np.zeros((len(texts), EMBEDDING_DIM), dtype=np.float32)
        for i, text in enumerate(texts):
            for word in text.lower().split():
                out[i, int(hashlib.md5(word.encode()).hexdigest(), 16) % EMBEDDING_DIM] += 1.0
            out[i] /= max(np.linalg.norm(out[i]), 1e-6)
        return out


class Llama:
    def __init__(self) -> None:
        self.update = EMPTY_WORLD_UPDATE

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        prompt = body["prompt"]
        for role, reply in (("WORLD_UPDATER", None), ("PACING", NO_STAGNATION), ("CRITIC", PASS)):
            if f"[ROLE: {role}]" in prompt:
                return httpx.Response(200, json={"content": json.dumps(reply or self.update), "stopped_eos": True})
        line = json.dumps({"type": "dialogue", "char": "Julien", "emotion": "méfiant", "text": "Qui va là ?"}) + "\n"
        frames = [{"content": line, "stop": False}, {"content": "", "stop": True, "stopped_eos": True}]
        return httpx.Response(200, content="".join(f"data: {json.dumps(f)}\n\n" for f in frames).encode(),
                              headers={"content-type": "text/event-stream"})


def start(config_env: Path, llama: Llama) -> TestClient:
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(llama)))
    client.__enter__()
    client.app.state.memory = MemoryStore(config_env.parent / "lancedb", HashEmbedder())
    return client


def play(client: TestClient, parent: str, text: str) -> str:
    response = client.post("/turns/execute", json={"parent_node_id": parent, "user_input": text})
    frame = next(f for f in response.text.split("\n\n") if "event: turn_committed" in f)
    node_id = json.loads(frame.split("data: ", 1)[1])["node"]["node_id"]
    drain_sidecar(client)
    return node_id


def build_campaign(client: TestClient, llama: Llama, config_env: Path) -> dict:
    """Session riche : 2 entités (sprites), branches (fork), override d'état, méta-pins, souvenirs, décors."""
    boot = client.post("/sessions", json={"title": "Les Égouts", "entities": [
        {"name": "Julien", "invariants": {"voice": "am_adam", "appearance": "1boy, apron"},
         "initial_state": {"location": "Boutique", "inventaire": {"cle": {"qty": 1}}},
         "initial_agendas": {"vendre": {"objective": "Vendre la clé", "progress": 0.2, "threshold": 0.8}}},
        {"name": "Mara", "initial_state": {"location": "Ruelle"}},
    ]}).json()
    sid, root = boot["session"]["id"], boot["root_node"]["node_id"]
    julien = next(e for e in boot["entities"] if e["name"] == "Julien")["id"]
    db = client.app.state.db

    # Sprites et décor écrits par une forge (fichiers + manifeste + index), URL contenant les UUID.
    assets = config_env.parent / "assets" / sid
    (assets / julien).mkdir(parents=True)
    (assets / julien / "base.png").write_bytes(PNG)
    (assets / julien / "expr_méfiant.png").write_bytes(PNG[::-1])
    (assets / "decors").mkdir()
    (assets / "decors" / "boutique.png").write_bytes(PNG + b"decor")
    (assets / "decors" / "index.json").write_text(json.dumps({"Boutique, crépuscule": {
        "url": f"/assets/files/{sid}/decors/boutique.png?v=job1", "prompt": "shop", "seed": 7, "job_id": "job1"}}),
        encoding="utf-8")
    db.update_entity(julien, EntityUpdate(sprite_manifest={
        "base": f"/assets/files/{sid}/{julien}/base.png?v=job1",
        "expressions": {"méfiant": f"/assets/files/{sid}/{julien}/expr_méfiant.png?v=job1"}, "seed": 42}))

    llama.update = {**EMPTY_WORLD_UPDATE, "scene_changed": True, "new_scene_cue": "Boutique, crépuscule",
                    "state_merge_patch": {"entities": {julien: {"location": "Arrière-boutique"}}},
                    "agenda_deltas": [{"agenda_id": "vendre", "progress_delta": 0.3}]}
    n1 = play(client, root, "J'entre dans la boutique.")
    llama.update = EMPTY_WORLD_UPDATE
    n2 = play(client, n1, "Je demande la clé.")  # branche A
    fork = client.post(f"/nodes/{n1}/fork", json={"branch_label": "Trahison"}).json()["node"]["node_id"]
    n3 = play(client, fork, "Je menace Julien.")  # branche B
    override = client.post(f"/nodes/{n3}/state-override", json={
        "entities_overrides": {julien: {"blessure": "main gauche"}}}).json()["node"]["node_id"]
    pin_a = client.post("/meta-pins", json={"source_node_id": n2, "extracted_fact": "La clé ouvre les égouts."}).json()
    client.patch(f"/meta-pins/{pin_a['id']}", json={"is_active_in_prompt": False})
    client.post("/meta-pins", json={"source_node_id": n3, "extracted_fact": "Julien ment sur sa sœur."})
    memory = client.app.state.memory
    memory.add_memory(sid, n2, "Julien cède la clé rouillée des égouts", 0.8)
    memory.add_memory(sid, n3, "Julien est menacé et ment sur sa sœur", 0.6)
    return {"sid": sid, "root": root, "julien": julien, "n1": n1, "n2": n2, "fork": fork, "n3": n3,
            "override": override, "title": "Les Égouts"}


def export(client: TestClient, sid: str) -> bytes:
    response = client.get(f"/sessions/{sid}/export")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/zip"
    assert response.headers["content-disposition"].startswith('attachment; filename="Les_Egouts_')
    return response.content


def import_(client: TestClient, data: bytes) -> httpx.Response:
    return client.post("/sessions/import", content=data, headers={"content-type": "application/zip"})


def rewrite(data: bytes, edit) -> bytes:
    """Réécrit l'archive : `edit(files)` modifie le dict {nom: octets} (manifeste compris)."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    edit(files)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return out.getvalue()


def manifest_edit(change):
    def edit(files: dict[str, bytes]) -> None:
        manifest = json.loads(files["manifest.json"])
        change(manifest, files)
        files["manifest.json"] = json.dumps(manifest).encode()
    return edit


# --------------------------------------------------------------------------- #
# DoD
# --------------------------------------------------------------------------- #
def test_campaign_export_and_reimport_roundtrip(config_env: Path, tmp_path: Path) -> None:
    llama = Llama()
    client = start(config_env, llama)
    try:
        c = build_campaign(client, llama, config_env)
        db = client.app.state.db
        original = db.export_session_rows(c["sid"])
        data = export(client, c["sid"])

        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = set(archive.namelist())
            manifest = json.loads(archive.read("manifest.json"))
        assert manifest["format"] == "better-silly-campaign" and manifest["schema_version"] == SCHEMA_VERSION  # v4 depuis M8
        assert manifest["counts"] == {"entities": 2, "nodes": 6, "node_states": 6, "meta_pins": 2, "memories": 2,
                                      "assets": 4}
        assert names == {"manifest.json", "session.sqlite", "memories.arrow", "assets/decors/index.json",
                         "assets/decors/boutique.png", f"assets/{c['julien']}/base.png",
                         f"assets/{c['julien']}/expr_méfiant.png"}
        assert set(manifest["files"]) == names - {"manifest.json"}

        # Réimport dans la même instance : session homonyme => titre suffixé, tous les UUID réalloués.
        response = import_(client, data)
        assert response.status_code == 201, response.text
        body = response.json()
        new_sid = body["session"]["id"]
        assert body["session"]["title"] == "Les Égouts (import 2)" and body["renamed_from"] == "Les Égouts"
        assert body["source_session_id"] == c["sid"] and body["counts"]["memories"] == 2
        mapping = body["id_map"]
        assert len(mapping) == 1 + 6 + 2 + 2 and all(old != new for old, new in mapping.items())

        # Round-trip exact : les lignes importées sont les lignes d'origine aux UUID près (statuts, horodatages,
        # JSON d'état, X-Ray, manifestes de sprites compris).
        imported = db.export_session_rows(new_sid)
        expected = remap_snapshot(original, mapping)
        expected["sessions"][0]["title"] = "Les Égouts (import 2)"
        assert imported == expected
        assert set(SNAPSHOT_COLUMNS) == set(imported)
        assert db.export_session_rows(c["sid"]) == original  # source intacte

        # 100 % des nœuds restaurables avec leur état exact.
        for node in original["nodes"]:
            view = client.get(f"/nodes/{mapping[node['node_id']]}").json()
            source = client.get(f"/nodes/{node['node_id']}").json()
            assert view["node"]["sidecar_status"] == source["node"]["sidecar_status"] == "committed"
            assert json.dumps(view["state"]["world_state"]) == \
                remap_snapshot({"s": [{"v": json.dumps(source["state"]["world_state"])}]}, mapping)["s"][0]["v"]
        new_julien = mapping[c["julien"]]
        n3_state = client.get(f"/nodes/{mapping[c['override']]}").json()["state"]
        assert n3_state["world_state"]["entities_overrides"] == {new_julien: {"blessure": "main gauche"}}
        assert n3_state["sidecar_metadata"]["scene"] == {"cue": "Boutique, crépuscule", "node_id": mapping[c["n1"]]}
        tree = client.get(f"/sessions/{new_sid}/tree").json()
        assert tree["root_node_id"] == mapping[c["root"]] and tree["node_count"] == 6 and not tree["has_pending"]
        labels = {n["node_id"]: n["branch_label"] for n in tree["nodes"]}
        assert labels[mapping[c["fork"]]] == "Trahison"

        # Méta-pins : faits, activation et nœud source réalloués.
        pins = {p["extracted_fact"]: p for p in client.get(f"/sessions/{new_sid}/meta-pins").json()}
        assert pins["La clé ouvre les égouts."]["is_active_in_prompt"] is False
        assert pins["Julien ment sur sa sœur."]["source_node_id"] == mapping[c["n3"]]

        # Sprites & décors : chemins réécrits, fichiers servis à l'identique.
        manifest_sprites = client.get(f"/entities/{new_julien}").json()["sprite_manifest"]
        assert manifest_sprites["base"] == f"/assets/files/{new_sid}/{new_julien}/base.png?v=job1"
        assert client.get(manifest_sprites["base"]).content == PNG
        assert client.get(manifest_sprites["expressions"]["méfiant"]).content == PNG[::-1]
        decor = client.get(f"/sessions/{new_sid}/decors").json()["decors"]["Boutique, crépuscule"]
        assert decor["url"].startswith(f"/assets/files/{new_sid}/decors/")
        assert client.get(decor["url"]).content == PNG + b"decor"

        # Souvenirs LanceDB : vecteurs restaurés, isolation stricte par lignée sur la session importée.
        memory = client.app.state.memory
        lineage_a = db.get_ancestor_ids(mapping[c["n2"]])
        lineage_b = db.get_ancestor_ids(mapping[c["override"]])
        hits_a = memory.search_memories(new_sid, lineage_a, "clé des égouts")
        hits_b = memory.search_memories(new_sid, lineage_b, "clé des égouts")
        assert [h.summary_text for h in hits_a] == ["Julien cède la clé rouillée des égouts"]
        assert [h.summary_text for h in hits_b] == ["Julien est menacé et ment sur sa sœur"]
        assert hits_a[0].node_id == mapping[c["n2"]] and hits_a[0].distance == pytest.approx(
            memory.search_memories(c["sid"], db.get_ancestor_ids(c["n2"]), "clé des égouts")[0].distance)

        # La session importée est jouable (nouveau tour sur la branche B réallouée).
        child = play(client, mapping[c["override"]], "Je fouille l'arrière-boutique.")
        assert client.get(f"/nodes/{child}").json()["node"]["sidecar_status"] == "committed"
    finally:
        client.__exit__(None, None, None)

    # Import dans une instance vierge (autre base, autres dossiers) : titre conservé.
    fresh_env = tmp_path / "fresh" / ".env"
    fresh_env.parent.mkdir()
    fresh_env.write_text(config_env.read_text(encoding="utf-8").replace(config_env.parent.as_posix(),
                                                                         fresh_env.parent.as_posix()),
                         encoding="utf-8")
    shutil.copy(config_env.parent / "routing_matrix.json", fresh_env.parent / "routing_matrix.json")
    fresh = start(fresh_env, Llama())
    try:
        body = import_(fresh, data).json()
        assert body["session"]["title"] == "Les Égouts" and body["renamed_from"] is None
        assert body["counts"] == {"entities": 2, "nodes": 6, "node_states": 6, "meta_pins": 2, "memories": 2,
                                  "assets": 4}
        assert (fresh_env.parent / "assets" / body["session"]["id"] / "decors" / "boutique.png").is_file()
    finally:
        fresh.__exit__(None, None, None)


# --------------------------------------------------------------------------- #
# Tests complémentaires
# --------------------------------------------------------------------------- #
def test_campaign_import_rejects_corrupt_or_incompatible_archives(config_env: Path) -> None:
    llama = Llama()
    client = start(config_env, llama)
    try:
        c = build_campaign(client, llama, config_env)
        data = export(client, c["sid"])
        sessions_before = len(client.get("/sessions").json())
        assets_before = sorted(p.name for p in (config_env.parent / "assets").iterdir())

        def flip_sqlite(files, offset=200):
            raw = bytearray(files["session.sqlite"])
            raw[offset] ^= 0xFF  # 0 : en-tête « SQLite format 3 » détruit
            files["session.sqlite"] = bytes(raw)

        def fix_checksum(name):
            def change(manifest, files):
                manifest["files"][name] = {"sha256": hashlib.sha256(files[name]).hexdigest(),
                                           "bytes": len(files[name])}
            return change

        def bad_count(manifest, files):
            manifest["counts"]["nodes"] = 99

        def drop_memory_node(manifest, files):  # souvenirs d'une autre session, empreinte recalculée
            import pyarrow.feather as feather
            table = feather.read_table(io.BytesIO(files["memories.arrow"]))
            table = table.set_column(1, "session_id", __import__("pyarrow").array(["autre"] * table.num_rows))
            sink = io.BytesIO()
            feather.write_feather(table, sink)
            files["memories.arrow"] = sink.getvalue()
            fix_checksum("memories.arrow")(manifest, files)

        cases = [
            (b"PK\x03\x04 not really a zip", 400, "ARCHIVE_CORRUPT"),
            (rewrite(data, lambda f: f.pop("manifest.json")), 400, "MANIFEST_MISSING"),
            (rewrite(data, lambda f: f.update({"manifest.json": b"{oops"})), 422, "MANIFEST_INVALID"),
            (rewrite(data, flip_sqlite), 400, "CHECKSUM_MISMATCH"),
            (rewrite(data, lambda f: f.update({"extra.txt": b"x"})), 400, "ARCHIVE_TAMPERED"),
            (rewrite(data, lambda f: f.update({"../evil.png": b"x"})), 400, "UNSAFE_PATH"),
            (rewrite(data, lambda f: f.pop("memories.arrow")), 400, "ARCHIVE_INCOMPLETE"),
            (rewrite(data, manifest_edit(lambda m, f: m.update(schema_version=99))), 422, "SCHEMA_INCOMPATIBLE"),
            (rewrite(data, manifest_edit(lambda m, f: m.update(format_version=2))), 422, "UNSUPPORTED_FORMAT"),
            (rewrite(data, manifest_edit(lambda m, f: m.update(format="other"))), 422, "UNSUPPORTED_FORMAT"),
            (rewrite(data, manifest_edit(lambda m, f: m["embedding"].update(dim=768))), 422, "EMBEDDING_INCOMPATIBLE"),
            (rewrite(data, manifest_edit(bad_count)), 422, "ARCHIVE_INCONSISTENT"),
            (rewrite(data, manifest_edit(drop_memory_node)), 422, "ARCHIVE_INCONSISTENT"),
            (rewrite(data, manifest_edit(lambda m, f: (flip_sqlite(f, 0), fix_checksum("session.sqlite")(m, f)))), 400,
             "ARCHIVE_CORRUPT"),
            (b"", 400, "EMPTY_ARCHIVE"),
        ]
        for payload, status, code in cases:
            response = import_(client, payload)
            assert (response.status_code, response.json().get("detail", {}).get("code")) == (status, code),                 (code, response.text[:300])

        # Échec en cours d'écriture (base) : assets et souvenirs déjà écrits sont annulés.
        db = client.app.state.db
        original = db.import_session_rows
        db.import_session_rows = lambda snapshot: (_ for _ in ()).throw(RuntimeError("disk full"))
        rows_before = client.app.state.memory.table.count_rows()
        with pytest.raises(RuntimeError):
            import_(client, data)
        db.import_session_rows = original
        assert client.app.state.memory.table.count_rows() == rows_before
        assert len(client.get("/sessions").json()) == sessions_before
        assert sorted(p.name for p in (config_env.parent / "assets").iterdir()) == assets_before

        # Export refusé tant qu'un Sidecar écrit l'état d'un nœud de la session.
        db.create_node(NodeCreate(session_id=c["sid"], parent_id=c["n2"], user_raw_input="x", assistant_output="y"))
        response = client.get(f"/sessions/{c['sid']}/export")
        assert response.status_code == 409 and response.json()["detail"]["code"] == "SIDECAR_PENDING"
        assert client.get("/sessions/unknown/export").status_code == 404
    finally:
        client.app.state.sidecar.cancel_all()
        client.__exit__(None, None, None)
