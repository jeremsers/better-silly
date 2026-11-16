import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../../api/client";
import type { Entity, EntityInput, HiddenAgenda, JsonObject } from "../../api/types";
import { useSession } from "../../store/sessionStore";
import { findArrayPaths, isObject } from "../../utils/mergePatch";

interface AgendaRow extends Omit<HiddenAgenda, "triggered"> {
  key: string; // identifiant de l'agenda (clé du dictionnaire)
}

interface Draft {
  id: string | null; // null = nouvelle entité
  name: string;
  invariants: string;
  initialState: string;
  agendas: AgendaRow[];
}

const AGENDA_ID = /^[A-Za-z0-9_-]{1,64}$/;
const EMPTY: Draft = { id: null, name: "", invariants: "{}", initialState: "{}", agendas: [] };

function toDraft(entity: Entity): Draft {
  return {
    id: entity.id,
    name: entity.name,
    invariants: JSON.stringify(entity.invariants, null, 2),
    initialState: JSON.stringify(entity.initial_state, null, 2),
    agendas: Object.entries(entity.initial_agendas).map(([key, a]) => ({
      key, objective: a.objective, target: a.target, progress: a.progress, threshold: a.threshold,
    })),
  };
}

function parseObject(label: string, text: string, errors: string[]): JsonObject | null {
  try {
    const value = JSON.parse(text);
    if (!isObject(value)) errors.push(`${label} : un objet JSON est attendu.`);
    else return value;
  } catch (e) {
    errors.push(`${label} : JSON invalide (${(e as Error).message}).`);
  }
  return null;
}

/** Validation locale miroir des règles serveur (HiddenAgenda, état mutable sans tableau). */
export function validateDraft(draft: Draft): { errors: string[]; payload: EntityInput | null } {
  const errors: string[] = [];
  if (!draft.name.trim()) errors.push("Le nom est obligatoire.");
  const invariants = parseObject("Invariants", draft.invariants, errors);
  const initialState = parseObject("Variables mutables", draft.initialState, errors);
  if (initialState) {
    const arrays = findArrayPaths(initialState, "initial_state");
    if (arrays.length) errors.push(`Variables mutables : tableaux interdits (${arrays.join(", ")}).`);
  }
  const seen = new Set<string>();
  for (const a of draft.agendas) {
    if (!AGENDA_ID.test(a.key)) errors.push(`Agenda « ${a.key || "(vide)"} » : identifiant invalide (lettres, chiffres, _ ou -).`);
    if (seen.has(a.key)) errors.push(`Agenda « ${a.key} » : identifiant en double.`);
    seen.add(a.key);
    if (!(a.progress >= 0 && a.progress <= 1)) errors.push(`Agenda « ${a.key} » : la jauge doit être entre 0 et 1.`);
    if (!(a.threshold >= 0 && a.threshold <= 1)) errors.push(`Agenda « ${a.key} » : le seuil doit être entre 0 et 1.`);
  }
  if (errors.length || !invariants || !initialState) return { errors, payload: null };
  return {
    errors,
    payload: {
      name: draft.name.trim(),
      invariants,
      initial_state: initialState,
      initial_agendas: Object.fromEntries(
        draft.agendas.map(({ key, ...a }) => [key, { ...a, target: a.target?.trim() ? a.target.trim() : null }]),
      ),
    },
  };
}

function Gauge({ progress, threshold }: { progress: number; threshold: number }) {
  return (
    <div className="relative h-2 w-full rounded bg-line" aria-hidden="true">
      <div
        className={`h-2 rounded ${progress >= threshold ? "bg-danger" : "bg-accent"}`}
        style={{ width: `${Math.min(Math.max(progress, 0), 1) * 100}%` }}
      />
      <div className="absolute -top-1 h-4 w-0.5 bg-ink" style={{ left: `${Math.min(Math.max(threshold, 0), 1) * 100}%` }} />
    </div>
  );
}

const field = "w-full rounded-md border border-line bg-panel px-2 py-1 text-sm";
const area = "w-full rounded-md border border-line bg-panel px-2 py-1 font-mono text-xs";

/** Module A : CRUD des entités, isolant Invariants / Variables mutables initiales / Agendas cachés. */
export function EntityEditorModal({ onClose }: { onClose: () => void }) {
  const sessionId = useSession((s) => s.sessionId);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const selectNode = useSession((s) => s.selectNode);
  const [entities, setEntities] = useState<Entity[]>([]);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [introduce, setIntroduce] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const { errors, payload } = useMemo(() => validateDraft(draft), [draft]);

  const reload = useCallback(async () => {
    if (sessionId) setEntities(await api.listEntities(sessionId));
  }, [sessionId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const run = async (task: () => Promise<string>) => {
    setServerError(null);
    try {
      setNotice(await task());
      await reload();
    } catch (e) {
      const body = (e as { body?: { detail?: unknown } }).body;
      setServerError(body?.detail ? JSON.stringify(body.detail) : String(e));
    }
  };

  const save = () =>
    run(async () => {
      if (!payload || !sessionId) return "";
      if (draft.id) {
        const updated = await api.updateEntity(draft.id, payload);
        setDraft(toDraft(updated));
        return "Définition mise à jour (s'applique aux prochaines introductions en scène).";
      }
      const created = await api.createEntity(sessionId, payload, introduce ? activeNodeId : null);
      setDraft(toDraft(created.entity));
      if (created.node) {
        await selectNode(created.node.node_id, { refreshTree: true });
        return "Entité créée et introduite dans la scène (nouveau nœud d'ajustement).";
      }
      return "Entité créée (définition seule).";
    });

  const setAgenda = (index: number, patch: Partial<AgendaRow>) =>
    setDraft((d) => ({ ...d, agendas: d.agendas.map((a, i) => (i === index ? { ...a, ...patch } : a)) }));

  return (
    <div className="fixed inset-0 z-20 flex items-center justify-center ui-backdrop p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Éditeur d'entités"
        onClick={(e) => e.stopPropagation()}
        className="ui-dialog flex max-h-[90vh] w-full max-w-4xl overflow-hidden rounded-lg border border-line bg-canvas shadow-xl"
      >
        <aside className="w-56 shrink-0 space-y-1 overflow-y-auto border-r border-line p-3">
          <button type="button" onClick={() => setDraft(EMPTY)} className="w-full rounded-md bg-accent px-2 py-1 text-sm text-on-accent">
            + Nouvelle entité
          </button>
          <ul className="mt-2 space-y-1">
            {entities.map((e) => (
              <li key={e.id}>
                <button
                  type="button"
                  aria-current={draft.id === e.id ? "true" : undefined}
                  onClick={() => {
                    setDraft(toDraft(e));
                    setNotice(null);
                  }}
                  className={`w-full rounded px-2 py-1 text-left text-sm ${draft.id === e.id ? "bg-accent-soft" : "hover:bg-panel"}`}
                >
                  {e.name}
                </button>
              </li>
            ))}
          </ul>
        </aside>

        <form
          className="min-w-0 flex-1 space-y-4 overflow-y-auto p-4"
          onSubmit={(e) => {
            e.preventDefault();
            void save();
          }}
        >
          <header className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">{draft.id ? `Modifier « ${draft.name} »` : "Nouvelle entité"}</h2>
            <button type="button" aria-label="Fermer" onClick={onClose} className="rounded border border-line px-2 text-sm">
              ×
            </button>
          </header>

          <label className="block space-y-1 text-xs font-medium">
            Nom
            <input className={field} value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} />
          </label>

          <section aria-label="Invariants" className="space-y-1">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Invariants — structure fixe</h3>
            <p className="text-xs text-muted">Personnalité, traits, registres, lignes rouges (listes autorisées).</p>
            <textarea aria-label="Invariants (JSON)" rows={4} className={area} value={draft.invariants}
                      onChange={(e) => setDraft({ ...draft, invariants: e.target.value })} />
          </section>

          <section aria-label="Variables mutables initiales" className="space-y-1">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Variables mutables initiales</h3>
            <p className="text-xs text-muted">État de départ (émotions, lieu, blessures) — dictionnaires uniquement.</p>
            <textarea aria-label="Variables mutables (JSON)" rows={4} className={area} value={draft.initialState}
                      onChange={(e) => setDraft({ ...draft, initialState: e.target.value })} />
          </section>

          <section aria-label="Agendas cachés" className="space-y-2">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Agendas cachés</h3>
              <button
                type="button"
                className="rounded border border-line px-2 py-0.5 text-xs"
                onClick={() => setDraft({ ...draft, agendas: [...draft.agendas,
                  { key: `agenda_${draft.agendas.length + 1}`, objective: "", target: null, progress: 0, threshold: 0.8 }] })}
              >
                + Agenda
              </button>
            </div>
            {draft.agendas.map((a, i) => (
              <fieldset key={i} data-testid={`agenda-${i}`} className="space-y-2 rounded-md border border-line p-2">
                <div className="grid grid-cols-2 gap-2">
                  <input aria-label="Identifiant de l'agenda" className={field} value={a.key} onChange={(e) => setAgenda(i, { key: e.target.value })} />
                  <input aria-label="Cible" placeholder="Cible (optionnelle)" className={field} value={a.target ?? ""}
                         onChange={(e) => setAgenda(i, { target: e.target.value })} />
                </div>
                <input aria-label="Objectif" placeholder="Objectif caché" className={field} value={a.objective}
                       onChange={(e) => setAgenda(i, { objective: e.target.value })} />
                <div className="grid grid-cols-[1fr_auto_auto] items-center gap-2 text-xs">
                  <Gauge progress={a.progress} threshold={a.threshold} />
                  <label>
                    Jauge{" "}
                    <input aria-label="Jauge de progression" type="number" step={0.05} className="w-16 rounded border border-line bg-panel px-1"
                           value={a.progress} onChange={(e) => setAgenda(i, { progress: Number(e.target.value) })} />
                  </label>
                  <label>
                    Seuil{" "}
                    <input aria-label="Seuil d'activation" type="number" step={0.05} className="w-16 rounded border border-line bg-panel px-1"
                           value={a.threshold} onChange={(e) => setAgenda(i, { threshold: Number(e.target.value) })} />
                  </label>
                </div>
                <button type="button" className="text-xs text-danger" onClick={() => setDraft({ ...draft, agendas: draft.agendas.filter((_, j) => j !== i) })}>
                  Retirer l'agenda
                </button>
              </fieldset>
            ))}
          </section>

          {errors.length > 0 && (
            <ul role="alert" className="space-y-0.5 rounded-md bg-danger-soft px-3 py-2 text-xs text-danger">
              {errors.map((e) => <li key={e}>{e}</li>)}
            </ul>
          )}
          {serverError && <p role="alert" className="rounded-md bg-danger-soft px-3 py-2 text-xs text-danger">{serverError}</p>}
          {notice && <p role="status" className="rounded-md bg-accent-soft px-3 py-2 text-xs text-accent">{notice}</p>}

          <footer className="flex flex-wrap items-center justify-end gap-2">
            {!draft.id && (
              <label className="mr-auto flex items-center gap-1.5 text-xs">
                <input type="checkbox" checked={introduce} disabled={!activeNodeId} onChange={(e) => setIntroduce(e.target.checked)} />
                Introduire dans la scène depuis le nœud actif
              </label>
            )}
            {draft.id && (
              <>
                <button
                  type="button"
                  className="mr-auto rounded border border-line px-3 py-1 text-xs text-danger"
                  onClick={() => void run(async () => {
                    const result = await api.deleteEntity(draft.id!);
                    setDraft(EMPTY);
                    return result.deleted === "soft"
                      ? "Entité archivée (soft delete) : elle reste lisible dans les nœuds historiques."
                      : "Entité supprimée définitivement (jamais introduite en scène).";
                  })}
                >
                  Supprimer
                </button>
                <button
                  type="button"
                  disabled={!activeNodeId}
                  className="rounded border border-line px-3 py-1 text-xs disabled:opacity-40"
                  onClick={() => void run(async () => {
                    const created = await api.introduceEntity(draft.id!, activeNodeId!);
                    await selectNode(created.node.node_id, { refreshTree: true });
                    return "Entité introduite dans la scène (nouveau nœud d'ajustement).";
                  })}
                >
                  Introduire au nœud actif
                </button>
              </>
            )}
            <button type="submit" disabled={!payload} className="rounded bg-accent px-3 py-1 text-sm font-medium text-on-accent disabled:opacity-40">
              {draft.id ? "Enregistrer" : "Créer l'entité"}
            </button>
          </footer>
        </form>
      </div>
    </div>
  );
}
