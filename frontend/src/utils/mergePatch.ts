import type { JsonObject } from "../api/types";

export function isObject(value: unknown): value is JsonObject {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** RFC 7396 : applique `patch` à `target` sans muter les arguments. */
export function applyMergePatch(target: unknown, patch: unknown): unknown {
  if (!isObject(patch)) return structuredClone(patch);
  const result: JsonObject = isObject(target) ? structuredClone(target) : {};
  for (const [key, value] of Object.entries(patch)) {
    if (value === null) delete result[key];
    else result[key] = applyMergePatch(result[key], value);
  }
  return result;
}

function deepEqual(a: unknown, b: unknown): boolean {
  return JSON.stringify(sortKeys(a)) === JSON.stringify(sortKeys(b));
}

export function sortKeys(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(sortKeys);
  if (!isObject(value)) return value;
  return Object.fromEntries(
    Object.keys(value)
      .sort()
      .map((key) => [key, sortKeys(value[key])]),
  );
}

/** Patch RFC 7396 minimal transformant `before` en `after` (undefined si identiques). */
export function mergeDiff(before: unknown, after: unknown): unknown {
  if (isObject(before) && isObject(after)) {
    const patch: JsonObject = {};
    for (const key of Object.keys(before)) if (!(key in after)) patch[key] = null;
    for (const [key, value] of Object.entries(after)) {
      const diff = mergeDiff(before[key], value);
      if (diff !== undefined) patch[key] = diff;
    }
    return Object.keys(patch).length ? patch : undefined;
  }
  return deepEqual(before, after) ? undefined : structuredClone(after);
}

/** Chemins JSON des tableaux — interdits dans l'état mutable (invariant RFC 7396 du moteur). */
export function findArrayPaths(value: unknown, path = "$"): string[] {
  if (Array.isArray(value)) return [path];
  if (!isObject(value)) return [];
  return Object.entries(value).flatMap(([key, child]) => findArrayPaths(child, `${path}.${key}`));
}

/** Ligne (1-based) d'une erreur `JSON.parse`, d'après le message du moteur JS. */
export function jsonErrorLine(text: string, error: unknown): number | null {
  const message = error instanceof Error ? error.message : String(error);
  const explicit = /line (\d+)/i.exec(message);
  if (explicit) return Number(explicit[1]);
  const position = /position (\d+)/i.exec(message);
  if (position) return text.slice(0, Number(position[1])).split("\n").length;
  return null;
}
