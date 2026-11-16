import { useEffect, useState } from "react";
import { api } from "../../api/client";
import { moduleEnabled, useSession } from "../../store/sessionStore";
import { getBgmPlayer, type BgmState } from "../../utils/bgmPlayer";

export const BGM_VOLUME_KEY = "better-silly.bgm.volume";
export const BGM_DUCKING_KEY = "better-silly.bgm.ducking";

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

/**
 * Barre de musique d'ambiance (BGM-03) : piste du nœud actif (`bgm_cue` / Quick-Load), lecture / pause, volume
 * indépendant du TTS et auto-ducking pendant la lecture vocale. Masquée si le module F-BGM est coupé.
 */
export function BgmBar() {
  const enabled = useSession((s) => moduleEnabled(s, "module_f_bgm"));
  const track = useSession((s) => s.bgm);
  const ttsPlaying = useSession((s) => s.audio?.playing === true);
  const player = getBgmPlayer();
  const [state, setState] = useState<BgmState>(player.state);
  const [volume, setVolume] = useState(() => Number(stored(BGM_VOLUME_KEY, "0.6")) || 0);
  const [ducking, setDucking] = useState(() => stored(BGM_DUCKING_KEY, "true") !== "false");

  useEffect(() => player.subscribe(setState), [player]);
  useEffect(() => player.setVolume(volume), [player, volume]);
  useEffect(() => player.setDuckingEnabled(ducking), [player, ducking]);
  useEffect(() => player.setDucked(ttsPlaying), [player, ttsPlaying]);
  useEffect(() => {
    void player.play(enabled && track ? api.assetUrl(track.url) : null, track?.fade_ms);
  }, [player, enabled, track]);

  if (!enabled) return null;
  const playing = state === "playing";
  return (
    <div
      data-testid="bgm-bar"
      data-state={state}
      data-ducked={ducking && ttsPlaying ? "true" : "false"}
      data-track={track?.track_id ?? ""}
      className="flex shrink-0 items-center gap-2 border-t border-line bg-panel px-3 py-1 text-xs"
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
      <span data-testid="bgm-title" className="min-w-0 flex-1 truncate" title={track?.title}>
        {track ? track.title : <span className="text-muted">Aucune musique pour cette scène</span>}
        {state === "blocked" && <span className="ml-1 text-muted">· cliquez pour activer le son</span>}
      </span>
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
