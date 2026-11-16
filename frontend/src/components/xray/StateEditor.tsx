import { useMemo, useRef, useState } from "react";
import type { JsonObject, NodeState } from "../../api/types";
import { applyMergePatch, findArrayPaths, isObject, jsonErrorLine, mergeDiff, sortKeys } from "../../utils/mergePatch";

interface Validation {
  error: string | null;
  line: number | null;
  patch: JsonObject | null; // patch RFC 7396 à appliquer sur entities_overrides
}

function effectiveEntities(state: NodeState): JsonObject {
  const { entities, entities_overrides } = state.world_state;
  return applyMergePatch(entities, entities_overrides ?? {}) as JsonObject;
}

function validate(text: string, effective: JsonObject, base: JsonObject): Validation {
  let edited: unknown;
  try {
    edited = JSON.parse(text);
  } catch (error) {
    const line = jsonErrorLine(text, error);
    return { error: `JSON invalide${line ? ` (ligne ${line})` : ""} : ${(error as Error).message}`, line, patch: null };
  }
  if (!isObject(edited)) return { error: "La racine doit être un objet { entity_id: {…} }.", line: 1, patch: null };
  const unknown = Object.keys(edited).filter((id) => !(id in effective));
  if (unknown.length) return { error: `Entité inconnue : ${unknown.join(", ")}`, line: null, patch: null };
  const arrays = findArrayPaths(edited, "entities");
  if (arrays.length) {
    return { error: `Tableaux interdits (dictionnaires uniquement) : ${arrays.join(", ")}`, line: null, patch: null };
  }
  const patch = mergeDiff(effective, edited) as JsonObject | undefined;
  if (!patch) return { error: null, line: null, patch: null };
  // Un `null` sur un attribut initial le restaurerait au lieu de le supprimer : on l'interdit.
  for (const [id, changes] of Object.entries(patch)) {
    if (changes === null) return { error: `Suppression de l'entité ${id} impossible.`, line: null, patch: null };
    for (const [key, value] of Object.entries(changes as JsonObject)) {
      if (value === null && isObject(base[id]) && key in (base[id] as JsonObject)) {
        return { error: `L'attribut initial « ${key} » (${id}) ne peut pas être supprimé, seulement modifié.`, line: null, patch: null };
      }
    }
  }
  return { error: null, line: null, patch };
}

interface StateEditorProps {
  state: NodeState;
  onSave: (entitiesOverrides: JsonObject) => Promise<void>;
}

/** Édition « à chaud » des variables d'entités : chaque sauvegarde crée un nœud enfant `state_override`. */
export function StateEditor({ state, onSave }: StateEditorProps) {
  const effective = useMemo(() => effectiveEntities(state), [state]);
  const initialText = useMemo(() => JSON.stringify(sortKeys(effective), null, 2), [effective]);
  const [text, setText] = useState(initialText);
  const [saving, setSaving] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const gutter = useRef<HTMLDivElement>(null);

  const validation = useMemo(() => validate(text, effective, state.world_state.entities), [text, effective, state]);
  const lineCount = text.split("\n").length;
  const canSave = !saving && validation.error === null && validation.patch !== null;

  const save = async () => {
    if (!canSave || !validation.patch) return;
    setSaving(true);
    setServerError(null);
    try {
      await onSave(validation.patch);
    } catch (error) {
      setServerError(error instanceof Error ? error.message : String(error));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div data-testid="state-editor" className="flex min-h-0 flex-1 flex-col gap-2 p-3">
      <p className="text-xs text-muted">
        État effectif des entités (initial + surcharges). Enregistrer crée un nœud enfant « Ajustement d'état » ; les
        surcharges sont stockées dans <code className="font-mono">entities_overrides</code>.
      </p>
      <div
        className={`flex min-h-[16rem] flex-1 overflow-hidden rounded-md border font-mono text-xs ${
          validation.error ? "border-danger" : "border-line"
        }`}
      >
        <div ref={gutter} aria-hidden="true" className="select-none overflow-hidden bg-canvas py-2 text-right text-muted">
          {Array.from({ length: lineCount }, (_, i) => (
            <div
              key={i}
              data-testid={validation.line === i + 1 ? "error-line" : undefined}
              className={`px-2 leading-5 ${validation.line === i + 1 ? "bg-danger-soft font-bold text-danger" : ""}`}
            >
              {i + 1}
            </div>
          ))}
        </div>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          onScroll={(e) => gutter.current && (gutter.current.scrollTop = e.currentTarget.scrollTop)}
          spellCheck={false}
          aria-label="World State JSON (entités)"
          aria-invalid={validation.error !== null}
          className="min-h-0 flex-1 resize-none bg-panel p-2 leading-5 outline-none"
        />
      </div>
      {validation.error && (
        <p role="alert" className="rounded-md bg-danger-soft px-2 py-1 text-xs text-danger">
          {validation.error}
        </p>
      )}
      {serverError && (
        <p role="alert" className="rounded-md bg-danger-soft px-2 py-1 text-xs text-danger">
          Échec de l'enregistrement : {serverError}
        </p>
      )}
      <div className="flex justify-end gap-2">
        <button
          type="button"
          onClick={() => setText(initialText)}
          disabled={text === initialText || saving}
          className="rounded-md border border-line px-3 py-1.5 text-sm disabled:opacity-50"
        >
          Annuler
        </button>
        <button
          type="button"
          onClick={() => void save()}
          disabled={!canSave}
          className="rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-on-accent disabled:opacity-50"
        >
          {saving ? "Enregistrement…" : "Sauvegarder les modifications"}
        </button>
      </div>
    </div>
  );
}
