/**
 * Lecteur de musique d'ambiance (BGM-03, spec § 5.5) — WebAudio à double canal.
 *
 *   canal A ─ AudioBufferSourceNode (loop) ─ GainNode ─┐
 *                                                      ├─ GainNode maître (volume × ducking) ─ destination
 *   canal B ─ AudioBufferSourceNode (loop) ─ GainNode ─┘
 *
 * - Boucle sans coupure : la piste est décodée en mémoire et rejouée par `AudioBufferSourceNode.loop`.
 * - Crossfade : le nouveau canal monte de 0 à 1 pendant que l'ancien descend à 0 (2,5 s), puis s'arrête.
 * - Auto-ducking : pendant la lecture TTS, le gain maître rampe à 35 % du volume en 300 ms, puis revient à 100 %
 *   en 600 ms. Indépendant du volume du TTS.
 * - Autoplay : un `AudioContext` créé sans geste utilisateur reste suspendu ; la piste est mise en attente et
 *   démarre au premier geste (`pointerdown` / `keydown`), sans exception non capturée.
 */

export const CROSSFADE_MS = 2500;
export const DUCK_RATIO = 0.35;
export const DUCK_DOWN_MS = 300;
export const DUCK_UP_MS = 600;
const VOLUME_RAMP_MS = 120;

export type BgmState = "idle" | "blocked" | "playing" | "paused";

export interface BgmPlayerOptions {
  createContext?: () => AudioContext;
  fetchBuffer?: (url: string) => Promise<ArrayBuffer>;
  gestureTarget?: Pick<Document, "addEventListener" | "removeEventListener"> | null;
  crossfadeMs?: number;
}

interface Deck {
  url: string;
  source: AudioBufferSourceNode;
  gain: GainNode;
}

export class BgmPlayer {
  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private current: Deck | null = null;
  private readonly buffers = new Map<string, Promise<AudioBuffer>>();
  private pendingUrl: string | null = null;
  private wantedUrl: string | null = null;
  private generation = 0;
  private volume = 0.6;
  private duckingEnabled = true;
  private ducked = false;
  private userPaused = false;
  private listeners = new Set<(state: BgmState) => void>();
  state: BgmState = "idle";

  constructor(private readonly options: BgmPlayerOptions = {}) {}

  get url(): string | null {
    return this.wantedUrl;
  }

  subscribe(listener: (state: BgmState) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private setState(state: BgmState): void {
    if (this.state === state) return;
    this.state = state;
    for (const listener of this.listeners) listener(state);
  }

  private context(): AudioContext {
    if (!this.ctx) {
      const create = this.options.createContext ?? (() => new AudioContext());
      this.ctx = create();
      this.master = this.ctx.createGain();
      this.master.gain.value = this.targetGain();
      this.master.connect(this.ctx.destination);
    }
    return this.ctx;
  }

  private targetGain(): number {
    return this.volume * (this.duckingEnabled && this.ducked ? DUCK_RATIO : 1);
  }

  private ramp(param: AudioParam, target: number, ms: number): void {
    const now = this.context().currentTime;
    param.cancelScheduledValues(now);
    param.setValueAtTime(param.value, now);
    param.linearRampToValueAtTime(target, now + ms / 1000);
  }

  private buffer(url: string): Promise<AudioBuffer> {
    let pending = this.buffers.get(url);
    if (!pending) {
      const fetchBuffer = this.options.fetchBuffer ?? ((u: string) => fetch(u).then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.arrayBuffer();
      }));
      pending = fetchBuffer(url).then((data) => this.context().decodeAudioData(data));
      pending.catch(() => this.buffers.delete(url)); // nouvel essai possible au prochain cue
      this.buffers.set(url, pending);
    }
    return pending;
  }

  /** Piste recommandée (cue) : crossfade vers `url`, ou fondu de sortie si `null`. Idempotent. */
  async play(url: string | null, fadeMs = this.options.crossfadeMs ?? CROSSFADE_MS): Promise<void> {
    if (url === this.wantedUrl && (this.current?.url === url || this.pendingUrl === url)) return;
    this.wantedUrl = url;
    const generation = ++this.generation;
    if (url === null) {
      this.fadeOut(fadeMs);
      this.pendingUrl = null;
      this.setState("idle");
      return;
    }
    let ctx: AudioContext;
    try {
      ctx = this.context();
    } catch {
      this.setState("idle"); // WebAudio indisponible (navigateur ancien, environnement de test) : silence
      return;
    }
    if (ctx.state === "suspended" && !this.userPaused) {
      try {
        await ctx.resume();
      } catch {
        /* refusé sans geste utilisateur : géré ci-dessous */
      }
    }
    if (this.userPaused || ctx.state === "suspended") {
      this.pendingUrl = url;
      if (!this.userPaused) this.armGesture();
      this.setState(this.userPaused ? "paused" : "blocked");
      return;
    }
    let buffer: AudioBuffer;
    try {
      buffer = await this.buffer(url);
    } catch {
      if (generation === this.generation) this.setState(this.current ? "playing" : "idle");
      return; // piste illisible : on garde la musique en cours (dégradation gracieuse)
    }
    if (generation !== this.generation) return; // un cue plus récent est arrivé pendant le décodage
    this.pendingUrl = null;
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    const gain = ctx.createGain();
    gain.gain.value = 0;
    source.connect(gain);
    gain.connect(this.master!);
    source.start();
    this.ramp(gain.gain, 1, fadeMs);
    this.fadeOut(fadeMs);
    this.current = { url, source, gain };
    this.setState("playing");
  }

  private fadeOut(fadeMs: number): void {
    const previous = this.current;
    if (!previous || !this.ctx) return;
    this.current = null;
    this.ramp(previous.gain.gain, 0, fadeMs);
    try {
      previous.source.stop(this.ctx.currentTime + fadeMs / 1000);
    } catch {
      /* déjà arrêtée */
    }
  }

  private gestureHandler = (): void => {
    this.disarmGesture();
    void this.unlock();
  };

  private armGesture(): void {
    const target = this.options.gestureTarget === undefined ? globalThis.document ?? null : this.options.gestureTarget;
    target?.addEventListener("pointerdown", this.gestureHandler);
    target?.addEventListener("keydown", this.gestureHandler);
  }

  private disarmGesture(): void {
    const target = this.options.gestureTarget === undefined ? globalThis.document ?? null : this.options.gestureTarget;
    target?.removeEventListener("pointerdown", this.gestureHandler);
    target?.removeEventListener("keydown", this.gestureHandler);
  }

  /** Premier geste utilisateur : reprise du contexte et lancement de la piste en attente. */
  async unlock(): Promise<void> {
    if (!this.ctx) return;
    try {
      await this.ctx.resume();
    } catch {
      return;
    }
    const pending = this.pendingUrl;
    if (pending && !this.userPaused) {
      this.wantedUrl = null;
      await this.play(pending);
    }
  }

  async pause(): Promise<void> {
    this.userPaused = true;
    if (this.ctx && this.ctx.state === "running") await this.ctx.suspend();
    this.setState("paused");
  }

  async resume(): Promise<void> {
    this.userPaused = false;
    this.disarmGesture();
    const ctx = this.context();
    try {
      await ctx.resume();
    } catch {
      this.setState("blocked");
      return;
    }
    if (this.pendingUrl) {
      const url = this.pendingUrl;
      this.wantedUrl = null;
      await this.play(url);
    } else {
      this.setState(this.current ? "playing" : "idle");
    }
  }

  setVolume(volume: number): void {
    this.volume = Math.min(1, Math.max(0, volume));
    if (this.master) this.ramp(this.master.gain, this.targetGain(), VOLUME_RAMP_MS);
  }

  setDuckingEnabled(enabled: boolean): void {
    this.duckingEnabled = enabled;
    if (this.master) this.ramp(this.master.gain, this.targetGain(), enabled && this.ducked ? DUCK_DOWN_MS : DUCK_UP_MS);
  }

  /** Lecture TTS en cours : atténuation (300 ms), puis retour au volume (600 ms) à la fin de la réplique. */
  setDucked(ducked: boolean): void {
    if (this.ducked === ducked) return;
    this.ducked = ducked;
    if (this.master) this.ramp(this.master.gain, this.targetGain(), ducked ? DUCK_DOWN_MS : DUCK_UP_MS);
  }

  dispose(): void {
    this.disarmGesture();
    this.fadeOut(0);
    void this.ctx?.close?.();
    this.ctx = null;
    this.master = null;
    this.buffers.clear();
    this.listeners.clear();
  }
}

// Instance partagée par l'application (un seul canal musical) ; remplaçable dans les tests.
let factory: () => BgmPlayer = () => new BgmPlayer();
let shared: BgmPlayer | null = null;

export function getBgmPlayer(): BgmPlayer {
  shared ??= factory();
  return shared;
}

export function setBgmPlayerFactory(next: () => BgmPlayer): void {
  shared?.dispose();
  shared = null;
  factory = next;
}
