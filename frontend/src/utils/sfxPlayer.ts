/**
 * Lecteur de bruitages (EXT-01, spec § 5.7) — canal WebAudio polyphonique, indépendant de la BGM.
 *
 *   voix 1..4 ─ (AudioBufferSourceNode fichier | synthèse procédurale) ─ GainNode ─┐
 *                                                                                ├─ GainNode SFX (volume × mute) ─ destination
 *
 * - Polyphonie : au plus 4 bruitages simultanés ; le 5e arrête la voix la plus ancienne.
 * - `url` nul : synthèse procédurale zéro dépendance (bruit filtré, oscillateurs, enveloppes) selon `preset`.
 * - Indépendant de l'auto-ducking : le canal SFX n'est jamais atténué pendant le TTS, et n'atténue pas la BGM.
 * - Autoplay : sans geste utilisateur, le contexte reste suspendu ; le bruitage est simplement ignoré.
 */

export const MAX_SFX_VOICES = 4;
export const SFX_VOLUME_KEY = "better-silly.sfx.volume";
export const SFX_MUTED_KEY = "better-silly.sfx.muted";

export interface SfxCue {
  sfx_id: string;
  label?: string;
  url: string | null;
  preset: string;
  vol?: number;
}

export interface SfxPlayerOptions {
  createContext?: () => AudioContext;
  fetchBuffer?: (url: string) => Promise<ArrayBuffer>;
  resolveUrl?: (url: string) => string;
}

interface Voice {
  id: number;
  sfxId: string;
  gain: GainNode;
  sources: AudioScheduledSourceNode[];
  endsAt: number;
}

/** Une couche de synthèse : bruit filtré ou oscillateur, avec enveloppe attaque / décroissance. */
interface Layer {
  kind: "noise" | OscillatorType;
  at: number; // s, décalage depuis le déclenchement
  dur: number; // s
  gain: number;
  freq?: number; // oscillateur : Hz ; bruit : fréquence du filtre
  toFreq?: number; // glissando (oscillateur) ou balayage du filtre (bruit)
  filter?: BiquadFilterType;
  q?: number;
}

const burst = (at: number, dur: number, gain: number, freq: number, filter: BiquadFilterType = "bandpass"): Layer =>
  ({ kind: "noise", at, dur, gain, freq, filter, q: 1.2 });

/** Préréglages procéduraux des 8 bruitages de la banque par défaut (manifeste auto-généré). */
export const PRESETS: Record<string, Layer[]> = {
  door_creak: [
    { kind: "sawtooth", at: 0, dur: 0.9, gain: 0.12, freq: 180, toFreq: 95 },
    { kind: "square", at: 0.05, dur: 0.7, gain: 0.05, freq: 360, toFreq: 210 },
    burst(0.85, 0.12, 0.25, 220, "lowpass"),
  ],
  footsteps_stone: [0, 0.42, 0.84].map((t) => burst(t, 0.09, 0.5, 900)),
  rain_thunder: [
    { kind: "noise", at: 0, dur: 2.4, gain: 0.18, freq: 4500, filter: "highpass", q: 0.7 },
    { kind: "noise", at: 0.4, dur: 1.8, gain: 0.6, freq: 140, toFreq: 60, filter: "lowpass", q: 0.8 },
  ],
  glass_clink: [
    { kind: "sine", at: 0, dur: 0.6, gain: 0.25, freq: 2650 },
    { kind: "sine", at: 0, dur: 0.45, gain: 0.15, freq: 3980 },
    { kind: "sine", at: 0.12, dur: 0.5, gain: 0.18, freq: 2900 },
  ],
  sword_unsheath: [
    { kind: "noise", at: 0, dur: 0.55, gain: 0.35, freq: 2500, toFreq: 7500, filter: "bandpass", q: 4 },
    { kind: "triangle", at: 0.45, dur: 0.6, gain: 0.12, freq: 1850 },
  ],
  paper_rustle: [0, 0.11, 0.2, 0.34].map((t, i) => burst(t, 0.08 + i * 0.01, 0.22, 3200)),
  coin_pouch: [0, 0.07, 0.15, 0.2, 0.31].map((t, i): Layer => ({ kind: "sine", at: t, dur: 0.18, gain: 0.14,
                                                               freq: 3100 + i * 230 })),
  fire_crackle: [
    { kind: "noise", at: 0, dur: 1.6, gain: 0.08, freq: 700, filter: "lowpass", q: 0.5 },
    ...[0.1, 0.37, 0.52, 0.9, 1.21].map((t) => burst(t, 0.03, 0.45, 2400, "highpass")),
  ],
};
const FALLBACK_PRESET: Layer[] = [burst(0, 0.25, 0.3, 1200)];

export class SfxPlayer {
  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private noise: AudioBuffer | null = null;
  private readonly buffers = new Map<string, Promise<AudioBuffer>>();
  private voices: Voice[] = [];
  private nextId = 0;
  private volume = 0.8;
  private muted = false;

  constructor(private readonly options: SfxPlayerOptions = {}) {}

  get activeVoices(): number {
    this.reap();
    return this.voices.length;
  }

  get gain(): number {
    return this.muted ? 0 : this.volume;
  }

  setVolume(volume: number): void {
    this.volume = Math.min(Math.max(volume, 0), 1);
    this.applyMaster();
  }

  setMuted(muted: boolean): void {
    this.muted = muted;
    this.applyMaster();
  }

  private applyMaster(): void {
    if (this.master) this.master.gain.value = this.gain;
  }

  private context(): AudioContext | null {
    if (this.ctx) return this.ctx;
    const create = this.options.createContext
      ?? (() => (typeof AudioContext !== "undefined" ? new AudioContext() : null) as AudioContext);
    const ctx = create();
    if (!ctx) return null; // jsdom / navigateur sans WebAudio : bruitages silencieux
    this.ctx = ctx;
    this.master = ctx.createGain();
    this.master.gain.value = this.gain;
    this.master.connect(ctx.destination);
    return ctx;
  }

  private reap(): void {
    const now = this.ctx?.currentTime ?? 0;
    this.voices = this.voices.filter((v) => v.endsAt > now);
  }

  private stopVoice(voice: Voice): void {
    const now = this.ctx?.currentTime ?? 0;
    for (const source of voice.sources) {
      try {
        source.stop(now);
      } catch {
        /* déjà arrêtée */
      }
    }
    this.voices = this.voices.filter((v) => v !== voice);
  }

  /** Joue un bruitage ; renvoie l'identifiant de voix, ou null si aucun son n'a pu être produit. */
  async play(cue: SfxCue): Promise<number | null> {
    if (this.muted) return null;
    const ctx = this.context();
    if (!ctx || !this.master) return null;
    if (ctx.state === "suspended") {
      try {
        await ctx.resume();
      } catch {
        return null; // autoplay refusé : un bruitage ponctuel n'est pas mis en attente
      }
    }
    this.reap();
    while (this.voices.length >= MAX_SFX_VOICES) this.stopVoice(this.voices[0]);
    const gain = ctx.createGain();
    gain.gain.value = Math.min(Math.max(cue.vol ?? 1, 0), 1);
    gain.connect(this.master);
    const voice: Voice = { id: ++this.nextId, sfxId: cue.sfx_id, gain, sources: [], endsAt: ctx.currentTime + 0.05 };
    this.voices.push(voice);
    if (cue.url) {
      const url = this.options.resolveUrl ? this.options.resolveUrl(cue.url) : cue.url;
      try {
        const buffer = await this.buffer(ctx, url);
        const source = ctx.createBufferSource();
        source.buffer = buffer;
        source.connect(gain);
        source.start(ctx.currentTime);
        voice.sources.push(source);
        voice.endsAt = ctx.currentTime + buffer.duration;
        return voice.id;
      } catch {
        /* fichier illisible : repli procédural */
      }
    }
    this.synthesize(ctx, PRESETS[cue.preset] ?? PRESETS[cue.sfx_id] ?? FALLBACK_PRESET, voice);
    return voice.id;
  }

  private buffer(ctx: AudioContext, url: string): Promise<AudioBuffer> {
    let pending = this.buffers.get(url);
    if (!pending) {
      const fetchBuffer = this.options.fetchBuffer ?? (async (u: string) => (await fetch(u)).arrayBuffer());
      pending = fetchBuffer(url).then((data) => ctx.decodeAudioData(data));
      pending.catch(() => this.buffers.delete(url));
      this.buffers.set(url, pending);
    }
    return pending;
  }

  private noiseBuffer(ctx: AudioContext): AudioBuffer {
    if (!this.noise) {
      const length = Math.floor(ctx.sampleRate * 1.0);
      this.noise = ctx.createBuffer(1, length, ctx.sampleRate);
      const data = this.noise.getChannelData(0);
      let seed = 1234567; // bruit pseudo-aléatoire reproductible (aucun Math.random)
      for (let i = 0; i < length; i++) {
        seed = (seed * 1103515245 + 12345) & 0x7fffffff;
        data[i] = (seed / 0x7fffffff) * 2 - 1;
      }
    }
    return this.noise;
  }

  private synthesize(ctx: AudioContext, layers: Layer[], voice: Voice): void {
    const t0 = ctx.currentTime;
    for (const layer of layers) {
      const start = t0 + layer.at;
      const end = start + layer.dur;
      const env = ctx.createGain();
      env.gain.setValueAtTime(0, start);
      env.gain.linearRampToValueAtTime(layer.gain, start + Math.min(0.01, layer.dur / 4));
      env.gain.linearRampToValueAtTime(0, end);
      env.connect(voice.gain);
      let source: AudioScheduledSourceNode;
      if (layer.kind === "noise") {
        const noise = ctx.createBufferSource();
        noise.buffer = this.noiseBuffer(ctx);
        noise.loop = true;
        const filter = ctx.createBiquadFilter();
        filter.type = layer.filter ?? "bandpass";
        filter.Q.value = layer.q ?? 1;
        filter.frequency.setValueAtTime(layer.freq ?? 1000, start);
        if (layer.toFreq) filter.frequency.linearRampToValueAtTime(layer.toFreq, end);
        noise.connect(filter);
        filter.connect(env);
        source = noise;
      } else {
        const osc = ctx.createOscillator();
        osc.type = layer.kind;
        osc.frequency.setValueAtTime(layer.freq ?? 440, start);
        if (layer.toFreq) osc.frequency.linearRampToValueAtTime(layer.toFreq, end);
        osc.connect(env);
        source = osc;
      }
      source.start(start);
      source.stop(end + 0.02);
      voice.sources.push(source);
      voice.endsAt = Math.max(voice.endsAt, end);
    }
  }

  dispose(): void {
    for (const voice of [...this.voices]) this.stopVoice(voice);
    void this.ctx?.close?.();
    this.ctx = null;
    this.master = null;
    this.buffers.clear();
  }
}

// Instance partagée par l'application ; remplaçable dans les tests.
let factory: () => SfxPlayer = () => new SfxPlayer();
let shared: SfxPlayer | null = null;

export function getSfxPlayer(): SfxPlayer {
  shared ??= factory();
  return shared;
}

export function setSfxPlayerFactory(next: () => SfxPlayer): void {
  shared?.dispose();
  shared = null;
  factory = next;
}
