"""Moteurs simulés pour les tests fonctionnels Playwright : faux llama-server (:8091) et faux ComfyUI (:8092).

Le faux llama-server répond comme llama-server (`/health`, `/tokenize`, `/completion` en SSE ou non) et joue chaque
rôle d'après la directive `[ROLE: …]` du prompt : Narrateur (flux JSONL scénique, avec une pause après la réplique
de Julien pour laisser observer la mise en scène en direct), Critic (pass), World Updater (patch RFC 7396 + scène),
Directeur de Tension et Sublimateur. Aucun GPU n'est sollicité ; le reste du backend (SQLite, Sidecar, TTS Kokoro CPU,
assets) est réel.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import os
import re

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

LLAMA_PORT = int(os.environ.get("MOCK_LLAMA_PORT", "8091"))
COMFY_PORT = int(os.environ.get("MOCK_COMFY_PORT", "8092"))
SCENE = "Boutique de Julien, nuit"
PAUSE_AFTER_DIALOGUE_S = float(os.environ.get("MOCK_DIALOGUE_PAUSE_S", "1.5"))

NARRATOR_LINES = [
    {"type": "stage", "char": "Julien", "action": "enter", "emotion": "méfiant", "outfit": "manteau", "pos": "left"},
    {"type": "stage", "char": "Mara", "action": "enter", "emotion": "neutre", "pos": "right"},
    {"type": "dialogue", "char": "Julien", "emotion": "méfiant", "text": "Vous revoilà. Que voulez-vous, cette fois ? Je vous préviens : la clé n'est pas à vendre, pas ce soir, et certainement pas à vous."},
    {"type": "narration", "text": "La pluie martèle la vitrine tandis que Mara observe la scène depuis l'ombre."},
]

llama = FastAPI()
comfy = FastAPI()
counter = itertools.count(1)


def role_of(prompt: str) -> str:
    for role in ("CRITIC", "WORLD_UPDATER", "PACING", "SUBLIMATOR"):
        if f"[ROLE: {role}]" in prompt:
            return role
    return "NARRATOR"


def json_reply(payload: dict | str) -> JSONResponse:
    content = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    return JSONResponse({"content": content, "tokens_predicted": 40, "tokens_evaluated": 800, "stop": True,
                         "stopped_eos": True, "stop_type": "eos"})


@llama.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@llama.post("/tokenize")
async def tokenize(request: Request) -> dict:
    body = await request.json()
    return {"tokens": [0] * max(1, len(str(body.get("content", "")).split()))}


@llama.post("/completion")
async def completion(request: Request):
    body = await request.json()
    role = role_of(body.get("prompt", ""))
    if role == "CRITIC":
        return json_reply({"pass": True, "violations": [], "fix_directive": None})
    if role == "PACING":
        return json_reply({"stagnation": False, "npc_initiative": False, "directive": None})
    if role == "SUBLIMATOR":
        return json_reply("Je pousse la porte de la boutique, le regard posé sur le comptoir.")
    if role == "WORLD_UPDATER":
        turn = next(counter)
        # M8 : souvenir épisodique tiré de la saisie du joueur, avec témoins et projections colorées.
        # Importance 0,68 : projections conservées (≥ 0,65) sans évolution d'arbitrage (< 0,70) — scénario stable.
        spoken = re.search(r"Input joueur : (.*?)\n\nBrouillon candidat", body.get("prompt", ""), re.S)
        said = spoken.group(1).strip() if spoken and spoken.group(1).strip() != "(initiative PNJ)" else None
        return json_reply({
            "state_merge_patch": {"chronique": {"tours": turn, "meteo": "pluie" if turn % 2 else "brume"}},
            "agenda_deltas": [], "scene_changed": True, "new_scene_cue": SCENE,
            "episodic_summary": f"[[Julien]] entend le joueur : {said}" if said else None, "importance": 0.68,
            "witnesses": ["Julien", "Mara"],
            "perspective_notes": {"Julien": f"Il y voit une menace pour son commerce : {said}",
                                  "Mara": f"Elle y voit une occasion : {said}"} if said else {},
            # M9 (UI-01) : 4 choix « Low-Input », un par axe.
            "suggested_choices": [
                {"axis": "raison", "label": "Questionner Julien", "text": "Julien, d'où vient vraiment cette clé ?"},
                {"axis": "empathie", "label": "Rassurer le marchand", "text": "Je ne vous veux aucun mal, Julien."},
                {"axis": "audace", "label": "Exiger la clé", "text": "Donnez-moi cette clé, maintenant."},
                {"axis": "detour", "label": "Feindre l'intérêt", "text": "J'examine une lanterne, l'air distrait."},
            ],
        })
    narrator = list(NARRATOR_LINES)
    # M9 (EXT-01) : une action qui ouvre une porte déclenche une indication sonore (résolue sur CPU par le backend).
    if "porte" in body.get("prompt", "").rsplit("[ROLE: NARRATOR]", 1)[-1].lower():
        narrator.insert(0, {"type": "sfx", "cue": "porte en bois qui grince", "vol": 0.8})
    lines = [json.dumps(line, ensure_ascii=False) + "\n" for line in narrator]
    if not body.get("stream"):
        return json_reply("".join(lines))

    async def frames():
        for line in lines:
            yield f"data: {json.dumps({'content': line, 'stop': False}, ensure_ascii=False)}\n\n"
            await asyncio.sleep(PAUSE_AFTER_DIALOGUE_S if '"dialogue"' in line else 0.15)
        final = {"content": "", "stop": True, "tokens_predicted": 90, "tokens_evaluated": 800, "stopped_eos": True,
                 "stop_type": "eos"}
        yield f"data: {json.dumps(final)}\n\n"

    return StreamingResponse(frames(), media_type="text/event-stream")


@comfy.get("/system_stats")
async def system_stats() -> dict:
    return {"system": {"os": "mock", "comfyui_version": "mock-0.0"}, "devices": []}


# Forge musicale (M7) : checkpoint ACE-Step listé, graphe exécuté instantanément, sortie FLAC (tonalité réelle).
GRAPHS: dict[str, dict] = {}


@comfy.get("/object_info/CheckpointLoaderSimple")
async def object_info() -> dict:
    names = ["animagine-xl-3.1.safetensors", "ace_step_v1_3.5b.safetensors"]
    return {"CheckpointLoaderSimple": {"input": {"required": {"ckpt_name": [names, {}]}}}}


@comfy.post("/prompt")
async def prompt(request: Request) -> dict:
    prompt_id = f"p{len(GRAPHS) + 1}"
    GRAPHS[prompt_id] = (await request.json())["prompt"]
    return {"prompt_id": prompt_id}


@comfy.get("/history/{prompt_id}")
async def history(prompt_id: str) -> dict:
    graph = GRAPHS.get(prompt_id, {})
    audio = graph.get("decode", {}).get("class_type") == "VAEDecodeAudio"
    output = ({"audio": [{"filename": f"{prompt_id}.flac", "subfolder": "audio", "type": "output"}]} if audio
              else {"images": [{"filename": f"{prompt_id}.png", "subfolder": "", "type": "output"}]})
    return {prompt_id: {"status": {"status_str": "success", "completed": True}, "outputs": {"save": output}}}


@comfy.get("/view")
async def view(filename: str):
    import io

    import numpy as np
    import soundfile as sf
    from fastapi import Response

    if not filename.endswith(".flac"):
        return Response(status_code=404)
    t = np.linspace(0, 8, 8 * 44100, endpoint=False)
    wave = (0.2 * np.sin(2 * np.pi * 196 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * t))).astype(np.float32)
    out = io.BytesIO()
    sf.write(out, np.stack([wave, wave], axis=1), 44100, format="FLAC")
    return Response(out.getvalue(), media_type="audio/flac")


@comfy.post("/free")
async def free() -> dict:
    return {}


async def main() -> None:
    servers = [uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
               for app, port in ((llama, LLAMA_PORT), (comfy, COMFY_PORT))]
    await asyncio.gather(*(server.serve() for server in servers))


if __name__ == "__main__":
    asyncio.run(main())
