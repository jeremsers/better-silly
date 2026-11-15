import { useEffect, useRef } from "react";
import { api } from "../../api/client";
import { moduleEnabled, useSession } from "../../store/sessionStore";

/**
 * Lecteur TTS intégré au fil (MM-02) : enchaîne les segments d'un nœud (rendus à la demande, le suivant
 * préchargé pendant la lecture du courant). La lecture n'est lancée
 * qu'après `tts_release` (verdict Critic) ; le personnage en cours de parole pilote le rebond des sprites (MM-03).
 */
export function AudioPlayer() {
  const audio = useSession((s) => s.audio);
  const autoNarrate = useSession((s) => s.autoNarrate);
  const audioEnded = useSession((s) => s.audioEnded);
  const setAudioPlaying = useSession((s) => s.setAudioPlaying);
  const stopAudio = useSession((s) => s.stopAudio);
  const setAutoNarrate = useSession((s) => s.setAutoNarrate);
  const ttsEnabled = useSession((s) => moduleEnabled(s, "module_f_tts"));
  const element = useRef<HTMLAudioElement>(null);
  const segment = audio?.segments[audio.index];

  // Changement de segment ou reprise : (re)charge la source et lance la lecture.
  useEffect(() => {
    const el = element.current;
    if (!el || !segment) return;
    const src = api.audioUrl(segment);
    if (!el.src.endsWith(src)) el.src = src;
    if (audio?.playing) void el.play().catch(() => setAudioPlaying(false));
    else el.pause();
  }, [segment, audio?.playing, setAudioPlaying]);

  // Le serveur synthétise chaque segment à son GET : on demande le suivant pendant la lecture du courant.
  const next = audio?.segments[audio.index + 1];
  const prefetched = useRef(new Set<string>());
  useEffect(() => {
    if (!next || prefetched.current.has(next.url)) return;
    prefetched.current.add(next.url);
    void api.prefetchAudio(next);
  }, [next]);

  if (!ttsEnabled) return null; // F-TTS coupé (MVP-01)
  return (
    <div data-testid="audio-player" className="flex shrink-0 items-center gap-2 border-t border-line bg-panel px-3 py-1.5 text-xs">
      <audio ref={element} onEnded={audioEnded} preload="auto" />
      {audio?.loading && <span className="animate-pulse text-muted">Synthèse vocale (CPU)…</span>}
      {audio?.error && <span role="alert" className="text-danger">TTS indisponible : {audio.error}</span>}
      {segment && (
        <>
          <button
            type="button"
            aria-label={audio.playing ? "Pause" : "Lecture"}
            onClick={() => setAudioPlaying(!audio.playing)}
            className="rounded border border-line px-2"
          >
            {audio.playing ? "⏸" : "▶"}
          </button>
          <button type="button" aria-label="Arrêter" onClick={stopAudio} className="rounded border border-line px-2">
            ■
          </button>
          <span data-testid="audio-now" className="min-w-0 flex-1 truncate">
            {audio.index + 1}/{audio.segments.length} · {segment.char ?? "Narration"} ({segment.voice}) — {segment.text}
          </span>
        </>
      )}
      {!segment && !audio?.loading && !audio?.error && <span className="flex-1 text-muted">🔇 Aucune lecture en cours</span>}
      <label className="ml-auto flex shrink-0 items-center gap-1 text-muted">
        <input type="checkbox" checked={autoNarrate} onChange={(e) => setAutoNarrate(e.target.checked)} />
        Lecture auto
      </label>
    </div>
  );
}
