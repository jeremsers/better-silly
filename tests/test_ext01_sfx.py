"""EXT-01 — Moteur SFX réactif : index sémantique CPU, manifeste auto-généré, cooldown, SSE `sfx`, mode pur."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from backend.multimodal.sfx_engine import DEFAULT_SFX, SfxEngine

from .cog_support import CogLlama, ControlledEmbedder, narration, start_app

DOOR = "porte en bois qui grince"


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def engine(tmp_path: Path, embedder=None, clock=None) -> SfxEngine:
    return SfxEngine(tmp_path / "sfx", embedder, clock=clock or Clock())


def test_manifest_is_auto_generated_with_eight_procedural_entries(tmp_path: Path) -> None:
    sfx = engine(tmp_path)
    manifest = json.loads((tmp_path / "sfx" / "manifest.json").read_text(encoding="utf-8"))
    ids = [e["id"] for e in manifest["entries"]]
    assert ids == ["door_creak", "footsteps_stone", "rain_thunder", "glass_clink", "sword_unsheath",
                   "paper_rustle", "coin_pouch", "fire_crackle"]
    assert [e["id"] for e in DEFAULT_SFX] == ids
    for entry in manifest["entries"]:
        assert {"id", "label", "filename", "procedural_preset", "tags", "category"} <= set(entry)
    assert all(item["url"] is None and item["preset"] for item in sfx.catalog())  # procédural tant qu'aucun fichier


@pytest.mark.parametrize("with_embedder", [True, False])
def test_resolve_cue_matches_semantically_on_cpu(tmp_path: Path, with_embedder: bool) -> None:
    sfx = engine(tmp_path, ControlledEmbedder() if with_embedder else None)
    match = sfx.resolve_cue(DOOR, "s1")
    assert match is not None and match.sfx_id == "door_creak" and match.score >= 0.55
    assert match.preset == "door_creak" and match.url is None
    if not with_embedder:  # cue technique du Narrateur : couverture lexicale totale (bge-m3 réel : essai réel)
        assert sfx.resolve_cue("footsteps_stone", "s2").sfx_id == "footsteps_stone"
    assert sfx.resolve_cue("une mélodie triste au loin", "s3") is None  # rien au-dessus du seuil


def test_cooldown_is_per_sfx_and_per_session(tmp_path: Path) -> None:
    clock = Clock()
    sfx = engine(tmp_path, clock=clock)
    assert sfx.resolve_cue(DOOR, "s1") is not None
    clock.now += 1.0
    assert sfx.resolve_cue(DOOR, "s1") is None          # anti-spam : < 3 s pour ce bruitage
    assert sfx.resolve_cue(DOOR, "s2") is not None      # autre session
    assert sfx.resolve_cue("pièces dans une bourse", "s1").sfx_id == "coin_pouch"  # autre bruitage
    clock.now += 2.5
    assert sfx.resolve_cue(DOOR, "s1") is not None


def test_lru_cache_avoids_re_embedding_and_is_sub_millisecond(tmp_path: Path) -> None:
    embedder = ControlledEmbedder()
    sfx = engine(tmp_path, embedder)
    sfx.resolve_cue(DOOR, None)
    calls = len(embedder.calls)
    start = time.perf_counter()
    for _ in range(200):
        sfx.resolve_cue(DOOR, None, use_cooldown=False)
    per_call_ms = (time.perf_counter() - start) * 1000 / 200
    assert len(embedder.calls) == calls  # ni le catalogue ni la requête ne sont ré-encodés
    assert per_call_ms < 0.5


def test_files_in_the_bank_are_served_and_traversal_is_refused(config_env: Path, tmp_path: Path) -> None:
    fake = CogLlama()
    client, _ = start_app(config_env, fake)
    try:
        bank = tmp_path / "sfx"
        catalog = client.get("/audio/sfx/catalog").json()
        assert catalog["enabled"] is True and len(catalog["entries"]) == 8
        manifest = json.loads((bank / "manifest.json").read_text(encoding="utf-8"))
        manifest["entries"][0]["filename"] = "door.wav"
        (bank / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (bank / "door.wav").write_bytes(b"RIFF....WAVEfmt ")
        door = next(e for e in client.get("/audio/sfx/catalog").json()["entries"] if e["id"] == "door_creak")
        assert door["url"] == "/audio/sfx/files/door.wav"
        served = client.get(door["url"])
        assert served.status_code == 200 and served.headers["content-type"] == "audio/wav"
        for bad in ("..%2Fmanifest.json", "..%2F..%2F.env", "manifest.json", "absent.wav"):
            assert client.get(f"/audio/sfx/files/{bad}").status_code in (400, 404)
    finally:
        client.__exit__(None, None, None)


def _sse(text: str) -> list[tuple[str, dict]]:
    out = []
    for frame in text.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in frame.splitlines() if ": " in line)
        out.append((fields["event"], json.loads(fields["data"])))
    return out


@pytest.mark.parametrize("module_on", [True, False])
def test_narrator_sfx_line_emits_resolved_sse_event_unless_module_off(config_env: Path, module_on: bool) -> None:
    """Gate 2 : `{"type": "sfx", "cue": "porte en bois qui grince"}` → SSE `sfx` résolu ; module coupé : rien."""
    fake = CogLlama()
    client, boot = start_app(config_env, fake)
    try:
        if not module_on:  # mode pur : tous les modules optionnels coupés à chaud (F-SFX compris)
            optional = [m["module_id"] for m in client.get("/config/modules").json()["modules"] if m["optional"]]
            assert "module_f_sfx" in optional
            body = client.patch("/config/modules", json={"modules": {m: {"enabled": False} for m in optional}}).json()
            assert body["pure_mode"] is True
        fake.turns.append([{"type": "sfx", "cue": DOOR, "vol": 0.7}, narration("La porte s'ouvre lentement.")])
        response = client.post("/turns/execute", json={"parent_node_id": boot["root_node"]["node_id"],
                                                       "user_input": "J'entre."})
        events = _sse(response.text)
        names = [n for n, _ in events]
        assert "sfx_cue" in names  # l'indication scénique brute reste dans le flux
        sfx = [d for n, d in events if n == "sfx"]
        if module_on:
            assert len(sfx) == 1
            assert sfx[0]["sfx_id"] == "door_creak" and sfx[0]["preset"] == "door_creak" and sfx[0]["vol"] == 0.7
            assert names.index("sfx") == names.index("sfx_cue") + 1  # émis au fil du flux, sans attendre la fin
        else:
            assert sfx == []
    finally:
        client.__exit__(None, None, None)
