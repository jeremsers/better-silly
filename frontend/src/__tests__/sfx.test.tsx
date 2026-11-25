// EXT-01 (M9) — canal de bruitages : polyphonie (4 voix), synthèse procédurale, indépendance vis-à-vis de la BGM.
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { BgmPlayer, setBgmPlayerFactory } from "../utils/bgmPlayer";
import { MAX_SFX_VOICES, PRESETS, SFX_MUTED_KEY, SfxPlayer, setSfxPlayerFactory } from "../utils/sfxPlayer";
import { makeNode, mockBackend, modulesConfig, NODES } from "./fixtures";

class Param {
  value = 1;
  events: unknown[][] = [];
  setValueAtTime(v: number, t: number) { this.events.push(["set", v, t]); this.value = v; }
  linearRampToValueAtTime(v: number, t: number) { this.events.push(["ramp", v, t]); this.value = v; }
}

class Node {
  connected: unknown[] = [];
  connect(target: unknown) { this.connected.push(target); }
}

class Gain extends Node { gain = new Param(); }

class Source extends Node {
  buffer: unknown = null;
  loop = false;
  started: number | null = null;
  stopped: number | null = null;
  constructor(readonly kind: string) { super(); }
  start(t = 0) { this.started = t; }
  stop(t = 0) { this.stopped = t; }
}

class Osc extends Source {
  type = "sine";
  frequency = new Param();
  constructor() { super("oscillator"); }
}

class Filter extends Node {
  type = "bandpass";
  Q = new Param();
  frequency = new Param();
}

class Ctx {
  currentTime = 0;
  sampleRate = 8000;
  state: "running" | "suspended" = "running";
  destination = {};
  gains: Gain[] = [];
  sources: Source[] = [];
  createGain() { const g = new Gain(); this.gains.push(g); return g; }
  createBufferSource() { const s = new Source("buffer"); this.sources.push(s); return s; }
  createOscillator() { const o = new Osc(); this.sources.push(o); return o; }
  createBiquadFilter() { return new Filter(); }
  createBuffer(_channels: number, length: number) { const data = new Float32Array(length); return { getChannelData: () => data, duration: 1 }; }
  async decodeAudioData() { return { duration: 1.5 }; }
  async resume() { this.state = "running"; }
  async close() {}
  get master() { return this.gains[0]; }
}

function player() {
  const ctx = new Ctx();
  const fetched: string[] = [];
  const sfx = new SfxPlayer({
    createContext: () => ctx as unknown as AudioContext,
    fetchBuffer: async (url) => (fetched.push(url), new ArrayBuffer(8)),
  });
  return { ctx, sfx, fetched };
}

describe("EXT-01 — lecteur de bruitages", () => {
  it("test_sfx_player_procedural_fallback_and_file_playback", async () => {
    const { ctx, sfx, fetched } = player();
    await sfx.play({ sfx_id: "door_creak", url: null, preset: "door_creak", vol: 0.5 });
    // Synthèse procédurale : une source par couche du préréglage, aucun fichier téléchargé.
    expect(ctx.sources).toHaveLength(PRESETS.door_creak.length);
    expect(ctx.sources.some((s) => s.kind === "oscillator")).toBe(true);
    expect(fetched).toEqual([]);
    expect(ctx.gains[1].gain.value).toBe(0.5); // gain de la voix = `vol` du Narrateur
    await sfx.play({ sfx_id: "glass_clink", url: "/api/audio/sfx/files/clink.wav", preset: "glass_clink" });
    expect(fetched).toEqual(["/api/audio/sfx/files/clink.wav"]);
    expect(ctx.sources.at(-1)?.kind).toBe("buffer");
    expect(sfx.activeVoices).toBe(2);
  });

  it("test_sfx_player_is_polyphonic_up_to_four_voices", async () => {
    const { ctx, sfx } = player();
    for (const id of ["footsteps_stone", "coin_pouch", "paper_rustle", "fire_crackle"]) {
      await sfx.play({ sfx_id: id, url: null, preset: id });
    }
    expect(sfx.activeVoices).toBe(MAX_SFX_VOICES);
    const firstVoiceSources = ctx.sources.slice(0, PRESETS.footsteps_stone.length);
    await sfx.play({ sfx_id: "rain_thunder", url: null, preset: "rain_thunder" });
    expect(sfx.activeVoices).toBe(MAX_SFX_VOICES); // le 5e remplace la voix la plus ancienne
    expect(firstVoiceSources.every((s) => s.stopped !== null)).toBe(true);
  });

  it("test_sfx_volume_mute_and_independence_from_bgm_ducking", async () => {
    const { ctx, sfx } = player();
    await sfx.play({ sfx_id: "door_creak", url: null, preset: "door_creak" });
    sfx.setVolume(0.4);
    expect(ctx.master.gain.value).toBe(0.4);
    sfx.setMuted(true);
    expect(ctx.master.gain.value).toBe(0);
    expect(await sfx.play({ sfx_id: "door_creak", url: null, preset: "door_creak" })).toBeNull();
    // Le ducking BGM (TTS) n'agit que sur le canal musical : le gain SFX est inchangé.
    sfx.setMuted(false);
    const bgm = new BgmPlayer({ createContext: () => new Ctx() as unknown as AudioContext, gestureTarget: null });
    bgm.setDucked(true);
    expect(ctx.master.gain.value).toBe(0.4);
  });
});

describe("EXT-01 — intégration du flux SSE", () => {
  beforeEach(() => {
    localStorage.clear();
    resetSessionStore();
    mockBackend();
    NODES.x1 = makeNode("x1", "root");
  });
  afterEach(() => {
    vi.restoreAllMocks();
    delete NODES.x1;
    setSfxPlayerFactory(() => new SfxPlayer());
  });

  it("test_sse_sfx_event_plays_without_ducking_and_respects_module_toggle", async () => {
    const played: unknown[] = [];
    setSfxPlayerFactory(() => {
      const sfx = new SfxPlayer({ createContext: () => null as unknown as AudioContext });
      sfx.play = async (cue) => (played.push(cue), 1);
      return sfx;
    });
    setBgmPlayerFactory(() => new BgmPlayer({ createContext: () => new Ctx() as unknown as AudioContext, gestureTarget: null }));
    const { api } = await import("../api/client");
    const cue = { sfx_id: "door_creak", label: "Porte qui grince", url: null, preset: "door_creak", vol: 0.7 };
    vi.spyOn(api, "executeTurn").mockImplementation(async (_payload, onEvent) => {
      onEvent({ event: "sfx", data: cue });
      onEvent({ event: "turn_committed", data: { node: NODES.x1 } });
    });
    render(<App />);
    await act(() => sessionStore.getState().selectNode("root"));
    await act(() => sessionStore.getState().submitTurn("J'ouvre la porte."));
    expect(played).toEqual([cue]);
    expect(sessionStore.getState().bgm).toBeNull(); // aucune incidence sur la piste musicale

    // Réglages dédiés, persistés ; module coupé (mode pur) : ni réglages ni lecture.
    fireEvent.click(screen.getByLabelText("Muet"));
    expect(localStorage.getItem(SFX_MUTED_KEY)).toBe("true");
    act(() => sessionStore.setState({ modules: modulesConfig({ disabled: ["module_f_sfx"] }) }));
    await waitFor(() => expect(screen.queryByTestId("sfx-controls")).toBeNull());
    await act(() => sessionStore.getState().submitTurn("J'ouvre encore la porte."));
    expect(played).toHaveLength(1);
  });
});
