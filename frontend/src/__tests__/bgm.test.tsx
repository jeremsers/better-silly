// M7 (v1.2.0-bgm) — lecteur WebAudio : crossfade double canal, boucle, autoplay, auto-ducking pendant le TTS.
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { BgmCue } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { BgmPlayer, CROSSFADE_MS, DUCK_DOWN_MS, DUCK_RATIO, DUCK_UP_MS, setBgmPlayerFactory } from "../utils/bgmPlayer";
import { BGM_DUCKING_KEY, BGM_MANUAL_TRACK_KEY, BGM_MODE_KEY, BGM_VOLUME_KEY } from "../components/feed/BgmBar";
import { makeNode, mockBackend, modulesConfig, NODES } from "./fixtures";

type Event = [string, number, number?];

class FakeParam {
  value = 1;
  events: Event[] = [];
  cancelScheduledValues(t: number) { this.events.push(["cancel", t]); }
  setValueAtTime(v: number, t: number) { this.events.push(["set", v, t]); this.value = v; }
  linearRampToValueAtTime(v: number, t: number) { this.events.push(["ramp", v, t]); this.value = v; }
  lastRamp(): [number, number] | undefined {
    const ramp = [...this.events].reverse().find((e) => e[0] === "ramp");
    return ramp ? [ramp[1], ramp[2]!] : undefined;
  }
}

class FakeGain {
  gain = new FakeParam();
  connected: unknown[] = [];
  connect(node: unknown) { this.connected.push(node); }
}

class FakeSource {
  buffer: unknown = null;
  loop = false;
  started = false;
  stoppedAt: number | null = null;
  connect() {}
  start() { this.started = true; }
  stop(at: number) { this.stoppedAt = at; }
}

class FakeContext {
  currentTime = 0;
  state: "running" | "suspended" = "running";
  allowResume = true;
  destination = {};
  gains: FakeGain[] = [];
  sources: FakeSource[] = [];
  createGain() { const g = new FakeGain(); this.gains.push(g); return g; }
  createBufferSource() { const s = new FakeSource(); this.sources.push(s); return s; }
  async decodeAudioData(data: ArrayBuffer) { return { duration: 30, tag: new TextDecoder().decode(data) }; }
  async resume() { if (!this.allowResume) throw new DOMException("gesture required", "NotAllowedError"); this.state = "running"; }
  async suspend() { this.state = "suspended"; }
  async close() {}
  get master() { return this.gains[0]; }
}

function harness(options: { suspended?: boolean } = {}) {
  const ctx = new FakeContext();
  if (options.suspended) {
    ctx.state = "suspended";
    ctx.allowResume = false;
  }
  const fetched: string[] = [];
  const listeners = new Map<string, () => void>();
  const gestureTarget = {
    addEventListener: (type: string, fn: () => void) => listeners.set(type, fn),
    removeEventListener: (type: string) => listeners.delete(type),
  } as unknown as Document;
  const player = new BgmPlayer({
    createContext: () => ctx as unknown as AudioContext,
    fetchBuffer: async (url) => (fetched.push(url), new TextEncoder().encode(url).buffer as ArrayBuffer),
    gestureTarget,
  });
  return { ctx, player, fetched, listeners };
}

describe("BGM-03 — lecteur WebAudio", () => {
  it("test_bgm_player_crossfades_on_cue_change", async () => {
    const { ctx, player, fetched } = harness();
    await player.play("/api/assets/bgm/nuit.ogg");
    const [first] = ctx.sources;
    const firstGain = ctx.gains[1];
    expect(first.started && first.loop).toBe(true); // boucle sans coupure (AudioBufferSourceNode.loop)
    expect(firstGain.connected).toContain(ctx.master); // canal -> gain maître -> destination
    expect(firstGain.gain.events.slice(-2)).toEqual([["set", 0, 0], ["ramp", 1, CROSSFADE_MS / 1000]]);
    expect(player.state).toBe("playing");

    // Nouveau cue : crossfade 2,5 s — le nouveau canal monte, l'ancien descend puis s'arrête.
    ctx.currentTime = 10;
    await player.play("/api/assets/bgm/combat.ogg");
    const second = ctx.sources[1];
    const secondGain = ctx.gains[2];
    expect(second.started && second.loop).toBe(true);
    expect(secondGain.gain.lastRamp()).toEqual([1, 12.5]);
    expect(firstGain.gain.lastRamp()).toEqual([0, 12.5]);
    expect(first.stoppedAt).toBe(12.5);

    // Cue identique : aucun redémarrage ; piste déjà décodée : aucun nouveau téléchargement.
    await player.play("/api/assets/bgm/combat.ogg");
    expect(ctx.sources).toHaveLength(2);
    await player.play("/api/assets/bgm/nuit.ogg");
    expect(fetched).toEqual(["/api/assets/bgm/nuit.ogg", "/api/assets/bgm/combat.ogg"]);

    // Cues rapprochés : seul le plus récent est joué (pas de canal orphelin).
    const sourcesBefore = ctx.sources.length;
    const late = player.play("/api/assets/bgm/a.ogg");
    await player.play("/api/assets/bgm/b.ogg");
    await late;
    expect(ctx.sources.length).toBe(sourcesBefore + 1);
    expect(player.url).toBe("/api/assets/bgm/b.ogg");

    // Fin de musique (cue nul) : fondu de sortie, état inactif.
    ctx.currentTime = 20;
    await player.play(null);
    expect(ctx.sources.at(-1)!.stoppedAt).toBe(22.5);
    expect(player.state).toBe("idle");

    // Autoplay refusé : piste en attente, démarrage au premier geste, aucune exception.
    const blocked = harness({ suspended: true });
    await expect(blocked.player.play("/api/assets/bgm/nuit.ogg")).resolves.toBeUndefined();
    expect(blocked.player.state).toBe("blocked");
    expect(blocked.ctx.sources).toHaveLength(0);
    blocked.ctx.allowResume = true;
    blocked.listeners.get("pointerdown")!();
    await waitFor(() => expect(blocked.player.state).toBe("playing"));
    expect(blocked.ctx.sources[0].started).toBe(true);
    expect(blocked.listeners.size).toBe(0);

    // Piste illisible : la musique en cours est conservée (dégradation gracieuse).
    const broken = new BgmPlayer({ createContext: () => ctx as unknown as AudioContext,
                                   fetchBuffer: async () => { throw new Error("404"); } });
    await expect(broken.play("/api/assets/bgm/absent.ogg")).resolves.toBeUndefined();
    expect(broken.state).toBe("idle");
  });
});

describe("BGM-03 — barre BGM & auto-ducking", () => {
  let ctx: FakeContext;
  const cue: BgmCue = { track_id: "nuit", title: "Nuit pluvieuse", url: "/assets/bgm/nuit.ogg?v=1", fade_ms: 2500 };

  beforeEach(() => {
    localStorage.clear();
    resetSessionStore();
    mockBackend();
    ({ ctx } = harness());
    setBgmPlayerFactory(() => new BgmPlayer({
      createContext: () => ctx as unknown as AudioContext,
      fetchBuffer: async (url) => new TextEncoder().encode(url).buffer as ArrayBuffer,
      gestureTarget: null,
    }));
    NODES.m1 = makeNode("m1", "root", { assistant_output: "Julien attend." });
  });
  afterEach(() => {
    vi.restoreAllMocks();
    delete NODES.m1;
  });

  it("test_bgm_auto_ducking_lowers_volume_during_tts", async () => {
    render(<App />);
    expect(await screen.findByTestId("bgm-bar")).toHaveTextContent("Aucune musique pour cette scène");
    act(() => sessionStore.setState({ bgm: cue }));
    await waitFor(() => expect(screen.getByTestId("bgm-bar")).toHaveAttribute("data-state", "playing"));
    expect(screen.getByTestId("bgm-title")).toHaveTextContent("Nuit pluvieuse");
    expect(screen.getByTestId("bgm-bar")).toHaveAttribute("data-track", "nuit");
    expect(ctx.sources[0].loop).toBe(true);
    const master = ctx.master.gain;
    const volume = 0.6; // défaut

    // Réplique TTS en cours : gain maître à 35 % du volume en 300 ms.
    ctx.currentTime = 5;
    act(() => sessionStore.setState({ audio: { nodeId: "m1", segments: [], index: 0, playing: true, loading: false,
                                                error: null } }));
    expect(master.lastRamp()).toEqual([volume * DUCK_RATIO, 5 + DUCK_DOWN_MS / 1000]);
    expect(screen.getByTestId("bgm-bar")).toHaveAttribute("data-ducked", "true");
    // Fin de la réplique : retour à 100 % en 600 ms.
    ctx.currentTime = 9;
    act(() => sessionStore.setState({ audio: { nodeId: "m1", segments: [], index: 0, playing: false, loading: false,
                                                error: null } }));
    expect(master.lastRamp()).toEqual([volume, 9 + DUCK_UP_MS / 1000]);

    // Volume indépendant du TTS, persisté.
    const slider = screen.getByRole("slider", { name: "Volume BGM" });
    fireEvent.change(slider, { target: { value: "0.4" } });
    await waitFor(() => expect(localStorage.getItem(BGM_VOLUME_KEY)).toBe("0.4"));
    expect(master.lastRamp()![0]).toBeCloseTo(0.4);

    // Auto-ducking désactivé : la voix ne baisse plus la musique.
    await userEvent.click(screen.getByRole("checkbox", { name: "Auto-ducking" }));
    expect(localStorage.getItem(BGM_DUCKING_KEY)).toBe("false");
    act(() => sessionStore.setState({ audio: { nodeId: "m1", segments: [], index: 0, playing: true, loading: false,
                                                error: null } }));
    expect(master.lastRamp()![0]).toBeCloseTo(0.4);
    expect(screen.getByTestId("bgm-bar")).toHaveAttribute("data-ducked", "false");

    // Pause / reprise utilisateur.
    await userEvent.click(screen.getByRole("button", { name: "Pause BGM" }));
    expect(screen.getByTestId("bgm-bar")).toHaveAttribute("data-state", "paused");
    await userEvent.click(screen.getByRole("button", { name: "Lecture BGM" }));
    expect(screen.getByTestId("bgm-bar")).toHaveAttribute("data-state", "playing");

    // Module F-BGM coupé : barre masquée et fondu de sortie de la piste.
    act(() => sessionStore.setState({ modules: modulesConfig({ disabled: ["module_f_bgm"] }) }));
    expect(screen.queryByTestId("bgm-bar")).toBeNull();
    await waitFor(() => expect(ctx.sources[0].stoppedAt).not.toBeNull());
  });

  it("test_bgm_cue_event_and_quick_load_drive_the_track", async () => {
    const { api } = await import("../api/client");
    NODES.m1 = makeNode("m1", "root", { assistant_output: "Julien attend." });
    vi.spyOn(api, "getNode").mockImplementation(async (id) => ({
      node: NODES[id], state: null, bgm: id === "m1" ? { ...cue, track_id: "quai", title: "Quai brumeux" } : null,
    }));
    vi.spyOn(api, "executeTurn").mockImplementation(async (_payload, onEvent) => {
      onEvent({ event: "turn_committed", data: { node: NODES.m1 } });
      onEvent({ event: "bgm_cue", data: { ...cue, node_id: "m1" } });
    });
    render(<App />);
    await act(() => sessionStore.getState().selectNode("root"));
    expect(sessionStore.getState().bgm).toBeNull();
    // Quick-Load : la piste du nœud sélectionné suit la navigation.
    await act(() => sessionStore.getState().selectNode("m1"));
    expect(sessionStore.getState().bgm?.track_id).toBe("quai");
    await act(() => sessionStore.getState().selectNode("root"));
    expect(sessionStore.getState().bgm).toBeNull();
    // Tour : `bgm_cue` reçu après `turn_committed` (Sidecar) pour le nœud commité.
    await act(() => sessionStore.getState().submitTurn("J'écoute la pluie."));
    await waitFor(() => expect(screen.getByTestId("bgm-title")).toHaveTextContent(/Nuit pluvieuse|Quai brumeux/));
    expect(sessionStore.getState().live).toBeNull();
  });

  it("test_bgm_manual_track_selector_overrides_cues_and_persists", async () => {
    // CLN-01 : bascule [Auto] / [Manuel] ; en manuel, la piste choisie ignore bgm_cue et Quick-Load.
    const { api } = await import("../api/client");
    vi.spyOn(api, "getNode").mockImplementation(async (id) => ({ node: NODES[id], state: null, bgm: cue }));
    const catalog = vi.spyOn(api, "sessionBgm").mockResolvedValue({
      enabled: true, matching: true, active: null,
      tracks: [{ track_id: "nuit", title: "Nuit pluvieuse", url: cue.url, scope: "global" },
               { track_id: "taverne", title: "Taverne joyeuse", url: "/assets/bgm/taverne.ogg", scope: "session" }],
    });
    sessionStore.setState({ sessionId: "s1" });
    render(<App />);
    await act(() => sessionStore.getState().selectNode("m1"));
    const bar = screen.getByTestId("bgm-bar");
    await waitFor(() => expect(bar).toHaveAttribute("data-track", "nuit"));
    expect(bar).toHaveAttribute("data-mode", "auto");

    await userEvent.click(screen.getByRole("button", { name: "Manuel" }));
    await waitFor(() => expect(catalog).toHaveBeenCalledWith("s1"));
    const select = await screen.findByRole("combobox", { name: "Piste BGM" });
    expect([...select.querySelectorAll("option")].map((o) => o.textContent)).toEqual(
      ["— Silence —", "Nuit pluvieuse", "Taverne joyeuse (campagne)"]);
    fireEvent.change(select, { target: { value: "taverne" } });
    await waitFor(() => expect(bar).toHaveAttribute("data-track", "taverne"));
    expect(localStorage.getItem(BGM_MODE_KEY)).toBe("manual");
    expect(localStorage.getItem(BGM_MANUAL_TRACK_KEY)).toBe("taverne");
    // La navigation ne change pas la piste choisie.
    await act(() => sessionStore.getState().selectNode("root"));
    expect(bar).toHaveAttribute("data-track", "taverne");
    // Retour en automatique : la piste du nœud reprend la main.
    await userEvent.click(screen.getByRole("button", { name: "Auto" }));
    await waitFor(() => expect(bar).toHaveAttribute("data-track", "nuit"));
  });
});
