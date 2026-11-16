import { useEffect, useState } from "react";
import { api } from "../../api/client";
import type { Entity, ForgeJob, ForgeStatus } from "../../api/types";
import { moduleEnabled, useSession } from "../../store/sessionStore";
import { EXPRESSIONS, type StageCharacter } from "../../utils/stage";

const POLL_MS = 1000;

const STEP_LABELS: Record<string, string> = {
  stop_llm: "Arrêt de llama-server",
  wait_vram: "Libération de la VRAM",
  comfy_free: "Déchargement ComfyUI (POST /free)",
  relaunch_llm: "Relance de llama-server",
};

const TENSION_PRESETS: Record<string, [number, number]> = {
  calm: [0.0, 0.45],
  tense: [0.35, 0.75],
  climax: [0.65, 1.0],
};

function stepLabel(name: string): string {
  if (name.startsWith("character:")) return `Sprites — ${name.slice(10)}`;
  if (name.startsWith("decor:")) return `Décor — ${name.slice(6)}`;
  if (name.startsWith("bgm:")) return `Musique — ${name.slice(4)}`;
  return STEP_LABELS[name] ?? name;
}

function errorMessage(e: unknown): string {
  const body = (e as { body?: { detail?: { message?: string; code?: string } } }).body;
  return body?.detail?.message ?? (e instanceof Error ? e.message : String(e));
}

interface Row {
  checked: boolean;
  appearance: string;
  outfits: string; // « nom: description », une tenue par ligne
}

/** « nom: description » par ligne => dictionnaire des tenues. */
export function parseOutfits(text: string): Record<string, string> {
  const outfits: Record<string, string> = {};
  for (const line of text.split("\n")) {
    const at = line.indexOf(":");
    const name = (at > 0 ? line.slice(0, at) : "").trim();
    const description = line.slice(at + 1).trim();
    if (name && description) outfits[name] = description;
  }
  return outfits;
}

interface ForgeModalProps {
  sessionId: string;
  entities: Entity[];
  cast: StageCharacter[];
  sceneCue: string | null;
  onClose(): void;
}

/**
 * Pause & Forge (MM-04) : le LLM est arrêté, ComfyUI génère sprites (buste, expressions, tenues) et décors,
 * puis le LLM est relancé. Refusé (409) tant qu'un Sidecar écrit l'état d'un nœud.
 */
export function ForgeModal({ sessionId, entities, cast, sceneCue, onClose }: ForgeModalProps) {
  const assetsChanged = useSession((s) => s.assetsChanged);
  const active = entities.filter((e) => e.deleted_at === null);
  const onStage = (e: Entity) => cast.some((c) => c.char.toLocaleLowerCase("fr") === e.name.toLocaleLowerCase("fr"));
  const [rows, setRows] = useState<Record<string, Row>>(() =>
    Object.fromEntries(active.map((e) => [e.id, {
      checked: onStage(e) && !e.sprite_manifest,
      appearance: typeof e.invariants.appearance === "string" ? e.invariants.appearance : "",
      outfits: "",
    }])),
  );
  const [expressions, setExpressions] = useState<string[]>([...EXPRESSIONS]);
  const [decor, setDecor] = useState({ checked: Boolean(sceneCue), cue: sceneCue ?? "", prompt: "" });
  const [music, setMusic] = useState({ checked: false, cue: sceneCue ?? "", tags: "", duration: 30, tension: "calm" });
  const bgmEnabled = useSession((s) => moduleEnabled(s, "module_f_bgm"));
  const [status, setStatus] = useState<ForgeStatus | null>(null);
  const [job, setJob] = useState<ForgeJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.forgeStatus().then(setStatus, (e) => setError(errorMessage(e)));
  }, []);

  const finished = job && (job.status === "succeeded" || job.status === "failed");
  useEffect(() => {
    if (!job || finished) return;
    const timer = setTimeout(() => {
      api.forgeJob(job.job_id).then((next) => {
        setJob(next);
        if (next.status === "succeeded" || next.status === "failed") assetsChanged();
      }, (e) => setError(errorMessage(e)));
    }, POLL_MS);
    return () => clearTimeout(timer);
  }, [job, finished, assetsChanged]);

  const characters = active.filter((e) => rows[e.id]?.checked);
  const missingAppearance = characters.filter((e) => !rows[e.id].appearance.trim());
  const wantsMusic = bgmEnabled && music.checked && Boolean(music.cue.trim()) && Boolean(music.tags.trim());
  const canSubmit = !submitting && !job && (characters.length > 0 || (decor.checked && decor.cue.trim()) || wantsMusic)
    && missingAppearance.length === 0 && status?.comfyui.available !== false;

  const submit = async () => {
    setError(null);
    setSubmitting(true);
    try {
      setJob(await api.pauseAndForge({
        session_id: sessionId,
        characters: characters.map((e) => ({
          entity_id: e.id,
          appearance: rows[e.id].appearance.trim(),
          expressions,
          outfits: parseOutfits(rows[e.id].outfits),
        })),
        decors: decor.checked && decor.cue.trim()
          ? [{ cue: decor.cue.trim(), ...(decor.prompt.trim() ? { prompt: decor.prompt.trim() } : {}) }]
          : [],
        ...(wantsMusic ? { bgm: { cue: music.cue.trim(), prompt_tags: music.tags.trim(), duration_s: music.duration,
                                  tension_range: TENSION_PRESETS[music.tension] } } : {}),
      }));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSubmitting(false);
    }
  };

  const setRow = (id: string, patch: Partial<Row>) => setRows((r) => ({ ...r, [id]: { ...r[id], ...patch } }));
  const input = "w-full rounded-md border border-line bg-canvas px-2 py-1 text-sm";

  return (
    <div className="fixed inset-0 z-30 flex items-center justify-center ui-backdrop p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Pause & Forge"
        onClick={(e) => e.stopPropagation()}
        className="ui-dialog flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-lg border border-line bg-canvas text-ink shadow-xl"
      >
        <header className="flex items-center justify-between border-b border-line px-4 py-2">
          <h2 className="text-sm font-semibold">🎨 Pause &amp; Forge — Asset Factory</h2>
          <button type="button" onClick={onClose} aria-label="Fermer" className="text-muted hover:text-ink">✕</button>
        </header>
        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto px-4 py-3 text-sm">
          <p data-testid="forge-status" className="text-xs text-muted">
            {status === null && "Vérification de ComfyUI…"}
            {status?.comfyui.available && `ComfyUI ${status.comfyui.version ?? ""} disponible · `}
            {status && !status.comfyui.available && (
              <span className="text-danger">ComfyUI injoignable : la forge est indisponible, le récit continue normalement. </span>
            )}
            {status && (status.llama.relaunchable ? "llama-server sera arrêté puis relancé automatiquement."
                                                  : "⚠ Relance de llama-server non configurée (LLAMA_SERVER_EXE).")}
          </p>

          {!job && (
            <>
              <fieldset className="space-y-2">
                <legend className="text-xs font-semibold uppercase tracking-wide text-muted">Personnages</legend>
                {active.length === 0 && <p className="text-xs text-muted">Aucune entité dans cette session.</p>}
                {active.map((e) => (
                  <div key={e.id} className="space-y-1 rounded-md border border-line p-2">
                    <label className="flex items-center gap-2">
                      <input type="checkbox" checked={rows[e.id]?.checked ?? false}
                             onChange={(ev) => setRow(e.id, { checked: ev.target.checked })} />
                      <span className="font-medium">{e.name}</span>
                      {e.sprite_manifest && <span className="text-xs text-muted">(sprites existants : régénération)</span>}
                    </label>
                    {rows[e.id]?.checked && (
                      <>
                        <input aria-label={`Apparence de ${e.name}`} className={input} value={rows[e.id].appearance}
                               placeholder="Apparence (tags anglais) : 1boy, middle-aged merchant, brown hair, apron"
                               onChange={(ev) => setRow(e.id, { appearance: ev.target.value })} />
                        <textarea aria-label={`Tenues de ${e.name}`} className={input} rows={2} value={rows[e.id].outfits}
                                  placeholder={"Tenues optionnelles, une par ligne — manteau: long dark coat"}
                                  onChange={(ev) => setRow(e.id, { outfits: ev.target.value })} />
                      </>
                    )}
                  </div>
                ))}
                <div className="flex flex-wrap gap-x-3 gap-y-1 text-xs">
                  {EXPRESSIONS.map((x) => (
                    <label key={x} className="flex items-center gap-1">
                      <input type="checkbox" checked={expressions.includes(x)} disabled={x === "neutre"}
                             onChange={(ev) => setExpressions((list) => ev.target.checked ? [...list, x] : list.filter((y) => y !== x))} />
                      {x}
                    </label>
                  ))}
                </div>
              </fieldset>

              <fieldset className="space-y-1">
                <legend className="text-xs font-semibold uppercase tracking-wide text-muted">Décor</legend>
                <label className="flex items-center gap-2">
                  <input type="checkbox" checked={decor.checked} onChange={(ev) => setDecor({ ...decor, checked: ev.target.checked })} />
                  Générer le décor de la scène
                </label>
                {decor.checked && (
                  <>
                    <input aria-label="Scène (new_scene_cue)" className={input} value={decor.cue}
                           onChange={(ev) => setDecor({ ...decor, cue: ev.target.value })} placeholder="Scène (new_scene_cue)" />
                    <input aria-label="Description du décor" className={input} value={decor.prompt}
                           onChange={(ev) => setDecor({ ...decor, prompt: ev.target.value })}
                           placeholder="Description (tags anglais), ex. old shop interior, dusk, candles" />
                  </>
                )}
              </fieldset>

              {bgmEnabled && (
                <fieldset data-testid="forge-bgm" className="space-y-1">
                  <legend className="text-xs font-semibold uppercase tracking-wide text-muted">Musique d'ambiance (BGM)</legend>
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={music.checked} disabled={status?.audio_checkpoint === null}
                           onChange={(ev) => setMusic({ ...music, checked: ev.target.checked })} />
                    Forger une boucle musicale pour la scène
                  </label>
                  {status?.audio_checkpoint === null && (
                    <p className="text-xs text-muted">Aucun modèle audio ComfyUI (ACE-Step / Stable Audio) : forge musicale indisponible.</p>
                  )}
                  {status?.audio_checkpoint && <p className="text-xs text-muted">Modèle : {status.audio_checkpoint}</p>}
                  {music.checked && (
                    <>
                      <input aria-label="Scène de la musique" className={input} value={music.cue}
                             onChange={(ev) => setMusic({ ...music, cue: ev.target.value })} placeholder="Scène (scene.cue)" />
                      <input aria-label="Style musical" className={input} value={music.tags}
                             onChange={(ev) => setMusic({ ...music, tags: ev.target.value })}
                             placeholder="Tags musicaux (anglais), ex. melancholic piano, soft rain, nocturnal" />
                      <div className="flex gap-2 text-xs">
                        <label className="flex items-center gap-1">
                          Durée
                          <select aria-label="Durée de la boucle" value={music.duration}
                                  onChange={(ev) => setMusic({ ...music, duration: Number(ev.target.value) })}
                                  className="rounded border border-line bg-canvas px-1">
                            {[15, 30, 45, 60].map((d) => <option key={d} value={d}>{d} s</option>)}
                          </select>
                        </label>
                        <label className="flex items-center gap-1">
                          Tension
                          <select aria-label="Tension de la musique" value={music.tension}
                                  onChange={(ev) => setMusic({ ...music, tension: ev.target.value })}
                                  className="rounded border border-line bg-canvas px-1">
                            <option value="calm">calme</option>
                            <option value="tense">tendue</option>
                            <option value="climax">paroxysme</option>
                          </select>
                        </label>
                      </div>
                    </>
                  )}
                </fieldset>
              )}
            </>
          )}

          {job && (
            <ol data-testid="forge-steps" className="space-y-1">
              {job.steps.map((step, i) => (
                <li key={i} className="flex items-baseline gap-2">
                  <span aria-hidden>{step.status === "done" ? "✔" : step.status === "failed" ? "✖" : "…"}</span>
                  <span className={step.status === "failed" ? "text-danger" : ""}>{stepLabel(step.name)}</span>
                  {step.duration_ms !== null && <span className="text-xs text-muted">{(step.duration_ms / 1000).toFixed(1)} s</span>}
                </li>
              ))}
              {!finished && <li className="animate-pulse text-xs text-muted">Forge en cours (LLM en pause)…</li>}
              {job.status === "succeeded" && <li role="status" className="text-ok">Assets générés : la scène est à jour.</li>}
              {job.status === "failed" && job.error && (
                <li role="alert" className="text-danger">Échec de la forge : {job.error.message}</li>
              )}
            </ol>
          )}

          {error && <p role="alert" className="rounded bg-danger-soft px-2 py-1 text-xs text-danger">{error}</p>}
          {missingAppearance.length > 0 && !job && (
            <p className="text-xs text-danger">Apparence requise pour : {missingAppearance.map((e) => e.name).join(", ")}</p>
          )}
        </div>
        <footer className="flex justify-end gap-2 border-t border-line px-4 py-2">
          <button type="button" onClick={onClose} className="rounded border border-line px-3 py-1 text-sm">
            {finished ? "Fermer" : job ? "Masquer (la forge continue)" : "Annuler"}
          </button>
          {!job && (
            <button type="button" disabled={!canSubmit} onClick={() => void submit()}
                    className="rounded bg-accent px-3 py-1 text-sm font-medium text-on-accent disabled:opacity-40">
              Lancer la forge
            </button>
          )}
        </footer>
      </div>
    </div>
  );
}
