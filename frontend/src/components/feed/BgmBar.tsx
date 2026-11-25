import { useEffect, useState } from "react";
import { api } from "../../api/client";
import type { BgmTrack } from "../../api/types";
import { moduleEnabled, useSession } from "../../store/sessionStore";
import { getBgmPlayer, type BgmState } from "../../utils/bgmPlayer";

export const BGM_VOLUME_KEY = "better-silly.bgm.volume";
export const BGM_DUCKING_KEY = "better-silly.bgm.ducking";
export const BGM_MODE_KEY = "better-silly.bgm.mode";
export const BGM_MANUAL_TRACK_KEY = "better-silly.bgm.manual-track";

export type BgmMode = "auto" | "manual";

function stored(key: string, fallback: string): string {
  try {
    return localStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
}

function persist(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* stockage inaccessible : réglage valable pour la session */
  }
}

const toggle = (active: boolean) =>
  `px-1.5 py-0.5 ${active ? "bg-accent-soft font-semibold text-accent" : "text-muted"}`;

/**
 * Barre de musique d'ambiance (BGM-03) : piste du nœud actif (`bgm_cue` / Quick-Load), lecture / pause, volume
 * indépendant du TTS et auto-ducking pendant la lecture vocale. Masquée si le module F-BGM est coupé.
 *
 * CLN-01 : bascule `[Auto]` / `[Manuel]`. En manuel, la piste choisie dans le catalogue de session est jouée ; `bgm_cue`
 * et la navigation ne la changent plus. Mode et piste sont persistés.
 */
export function BgmBar() {
  const enabled = useSession((s) => moduleEnabled(s, "module_f_bgm"));
  const cueTrack = useSession((s) => s.bgm);
  const sessionId = useSession((s) => s.sessionId);
  const ttsPlaying = useSession((s) => s.audio?.playing === true);
  const player = getBgmPlayer();
  const [state, setState] = useState<BgmState>(player.state);
  const [volume, setVolume] = useState(() => Number(stored(BGM_VOLUME_KEY, "0.6")) || 0);
  const [ducking, setDucking] = useState(() => stored(BGM_DUCKING_KEY, "true") !== "false");
  const [mode, setMode] = useState<BgmMode>(() => (stored(BGM_MODE_KEY, "auto") === "manual" ? "manual" : "auto"));
  const [manualId, setManualId] = useState(() => stored(BGM_MANUAL_TRACK_KEY, ""));
  const [catalog, setCatalog] = useState<BgmTrack[]>([]);

  useEffect(() => {
    if (mode !== "manual" || !sessionId || !enabled) return;
    let cancelled = false;
    api.sessionBgm(sessionId).then(
      (c) => !cancelled && setCatalog(c.tracks),
      () => !cancelled && setCatalog([]),
    );
    return () => {
      cancelled = true;
    };
  }, [mode, sessionId, enabled]);

  const manualTrack = catalog.find((t) => t.track_id === manualId) ?? null;
  const track = mode === "manual" ? manualTrack : cueTrack;

  useEffect(() => player.subscribe(setState), [player]);
  useEffect(() => player.setVolume(volume), [player, volume]);
  useEffect(() => player.setDuckingEnabled(ducking), [player, ducking]);
  useEffect(() => player.setDucked(ttsPlaying), [player, ttsPlaying]);
  useEffect(() => {
    void player.play(enabled && track ? api.assetUrl(track.url) : null, cueTrack?.fade_ms);
    // Seule l'URL compte : un objet piste recréé avec la même URL ne relance pas la lecture.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [player, enabled, track?.url]);

  if (!enabled) return null;
  const playing = state === "playing";
  const chooseMode = (next: BgmMode) => {
    setMode(next);
    persist(BGM_MODE_KEY, next);
  };
  return (
    <div
      data-testid="bgm-bar"
      data-state={state}
      data-mode={mode}
      data-ducked={ducking && ttsPlaying ? "true" : "false"}
      data-track={track?.track_id ?? ""}
      className="flex shrink-0 flex-wrap items-center gap-2 border-t border-line bg-panel px-3 py-1 text-xs"
    >
      <span aria-hidden="true" className={playing ? "text-accent" : "text-muted"}>
        ♪
      </span>
      <button
        type="button"
        aria-label={playing ? "Pause BGM" : "Lecture BGM"}
        disabled={!track}
        onClick={() => void (playing ? player.pause() : player.resume())}
        className="rounded border border-line px-2 disabled:opacity-40"
      >
        {playing ? "⏸" : "▶"}
      </button>
      <span role="group" aria-label="Mode de sélection BGM" className="flex shrink-0 overflow-hidden rounded border border-line">
        <button type="button" aria-pressed={mode === "auto"} onClick={() => chooseMode("auto")} className={toggle(mode === "auto")}>
          Auto
        </button>
        <button type="button" aria-pressed={mode === "manual"} onClick={() => chooseMode("manual")} className={toggle(mode === "manual")}>
          Manuel
        </button>
      </span>
      {mode === "manual" ? (
        <select
          aria-label="Piste BGM"
          value={manualTrack ? manualId : ""}
          onChange={(e) => {
            setManualId(e.target.value);
            persist(BGM_MANUAL_TRACK_KEY, e.target.value);
          }}
          className="min-w-0 flex-1 rounded border border-line bg-panel px-1 py-0.5"
        >
          <option value="">— Silence —</option>
          {catalog.map((t) => (
            <option key={t.track_id} value={t.track_id}>
              {t.title}
              {t.scope === "session" ? " (campagne)" : ""}
            </option>
          ))}
        </select>
      ) : (
        <span data-testid="bgm-title" className="min-w-0 flex-1 truncate" title={track?.title}>
          {track ? track.title : <span className="text-muted">Aucune musique pour cette scène</span>}
          {state === "blocked" && <span className="ml-1 text-muted">· cliquez pour activer le son</span>}
        </span>
      )}
      <label className="flex shrink-0 items-center gap-1 text-muted">
        <span aria-hidden="true">🔉</span>
        <input
          type="range"
          aria-label="Volume BGM"
          min={0}
          max={1}
          step={0.05}
          value={volume}
          onChange={(e) => {
            const next = Number(e.target.value);
            setVolume(next);
            persist(BGM_VOLUME_KEY, String(next));
          }}
          className="w-20 accent-[var(--accent-primary)]"
        />
      </label>
      <label className="flex shrink-0 items-center gap-1 text-muted" title="Atténue la musique pendant la voix (TTS)">
        <input
          type="checkbox"
          checked={ducking}
          onChange={(e) => {
            setDucking(e.target.checked);
            persist(BGM_DUCKING_KEY, String(e.target.checked));
          }}
        />
        Auto-ducking
      </label>
    </div>
  );
}
