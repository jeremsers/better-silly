import { useEffect, useState } from "react";
import { moduleEnabled, useSession } from "../../store/sessionStore";
import { getSfxPlayer, SFX_MUTED_KEY, SFX_VOLUME_KEY } from "../../utils/sfxPlayer";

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

/** Réglages du canal de bruitages (EXT-01) : volume et mode muet propres, sans effet sur la BGM ni le TTS. */
export function SfxControls({ className = "" }: { className?: string }) {
  const enabled = useSession((s) => moduleEnabled(s, "module_f_sfx"));
  const player = getSfxPlayer();
  const [volume, setVolume] = useState(() => Number(stored(SFX_VOLUME_KEY, "0.8")) || 0);
  const [muted, setMuted] = useState(() => stored(SFX_MUTED_KEY, "false") === "true");

  useEffect(() => player.setVolume(volume), [player, volume]);
  useEffect(() => player.setMuted(muted), [player, muted]);

  if (!enabled) return null;
  return (
    <div data-testid="sfx-controls" data-muted={muted ? "true" : "false"}
         className={`flex shrink-0 items-center gap-2 text-xs text-muted ${className}`}>
      <span aria-hidden="true">✦</span>
      <span>Bruitages</span>
      <input
        type="range"
        aria-label="Volume SFX"
        min={0}
        max={1}
        step={0.05}
        value={volume}
        disabled={muted}
        onChange={(e) => {
          const next = Number(e.target.value);
          setVolume(next);
          persist(SFX_VOLUME_KEY, String(next));
        }}
        className="w-20 accent-[var(--accent-primary)] disabled:opacity-40"
      />
      <label className="flex items-center gap-1">
        <input
          type="checkbox"
          checked={muted}
          onChange={(e) => {
            setMuted(e.target.checked);
            persist(SFX_MUTED_KEY, String(e.target.checked));
          }}
        />
        Muet
      </label>
    </div>
  );
}
