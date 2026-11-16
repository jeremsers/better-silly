// MM-03 — modèle de la scène Visual Novel : distribution courante dérivée des `stage_cue` (JSONL, MM-01)
// et résolution des calques d'un sprite modulaire (base + tenue + expression) depuis le manifeste de l'entité.
import type { DagNode, Entity, TurnEvent } from "../api/types";

export const EXPRESSIONS = ["neutre", "méfiant", "agacé", "amusé", "surpris", "tendu", "hostile"] as const;
export const FALLBACK_EXPRESSION = "neutre";
export type StagePos = "left" | "center" | "right";
const POSITIONS: StagePos[] = ["left", "center", "right"];

/**
 * Manifeste de sprites d'une entité (`entities.sprite_manifest_json`). Les URL sont relatives à l'API
 * (`/assets/...`, servies par MM-04) ou absolues. `outfits` et `expressions` sont des calques détourés
 * superposés au buste `base` ; l'expression absente du manifeste retombe sur `neutre`.
 */
export interface SpriteManifest {
  base?: string;
  expressions?: Record<string, string>;
  outfits?: Record<string, string>;
  default_outfit?: string;
}

export interface StageCharacter {
  char: string; // nom tel qu'émis par le Narrateur
  emotion: string;
  outfit: string | null;
  pos: StagePos;
  leaving: boolean; // sortie (`exit`) pendant le dernier tour : transition de sortie avant retrait
}

export interface SpriteLayers {
  base: string | null;
  outfit: string | null;
  expression: string | null;
  expressionName: string; // expression effectivement affichée
  fallback: boolean; // l'expression demandée était absente du manifeste
}

const same = (a: string, b: string) => a.trim().toLocaleLowerCase("fr") === b.trim().toLocaleLowerCase("fr");

function freePosition(cast: StageCharacter[]): StagePos {
  const taken = new Set(cast.filter((c) => !c.leaving).map((c) => c.pos));
  return POSITIONS.find((p) => !taken.has(p)) ?? "center";
}

/** Applique un `stage_cue` (enter / update / exit). Un `update` sur un absent vaut entrée en scène. */
export function applyStageCue(cast: StageCharacter[], cue: Record<string, unknown>): StageCharacter[] {
  const char = typeof cue.char === "string" ? cue.char.trim() : "";
  if (!char) return cast;
  const action = cue.action === "exit" ? "exit" : cue.action === "enter" ? "enter" : "update";
  const current = cast.find((c) => same(c.char, char));
  const rest = cast.filter((c) => c !== current);
  if (action === "exit") return current ? [...rest, { ...current, leaving: true }] : cast;
  const pos = POSITIONS.includes(cue.pos as StagePos) ? (cue.pos as StagePos) : (current?.pos ?? freePosition(rest));
  const next: StageCharacter = {
    char: current?.char ?? char,
    emotion: typeof cue.emotion === "string" && cue.emotion ? cue.emotion : (current?.emotion ?? FALLBACK_EXPRESSION),
    outfit: typeof cue.outfit === "string" && cue.outfit ? cue.outfit : (current?.outfit ?? null),
    pos,
    leaving: false,
  };
  // Un seul personnage par position : celui qui l'occupait cède la place.
  return [...rest.map((c) => (c.pos === pos && !c.leaving ? { ...c, pos: freePosition([...rest, next]) } : c)), next];
}

function cuesOf(events: unknown): Record<string, unknown>[] {
  if (!Array.isArray(events)) return [];
  return (events as TurnEvent[]).filter((e) => e?.event === "stage_cue").map((e) => e.data);
}

/**
 * Distribution à l'issue de la lignée (racine → nœud actif), puis des événements du tour en cours.
 * Les sorties des tours précédents sont retirées ; celles du dernier tour restent marquées `leaving`.
 */
export function castFromLineage(lineage: DagNode[], liveEvents: TurnEvent[] | null = null,
                                entities: Entity[] = []): StageCharacter[] {
  const turns = lineage.map((n) => cuesOf(n.xray_metadata?.events));
  if (liveEvents) turns.push(cuesOf(liveEvents));
  // Un LLM réel désigne parfois un personnage par son identifiant d'entité (lu au Bloc 1) : ramené à son nom.
  const byId = new Map(entities.map((e) => [e.id, e.name]));
  let cast: StageCharacter[] = [];
  turns.forEach((cues, i) => {
    if (i > 0) cast = cast.filter((c) => !c.leaving);
    for (const cue of cues) {
      const char = typeof cue.char === "string" ? byId.get(cue.char.trim()) : undefined;
      cast = applyStageCue(cast, char ? { ...cue, char } : cue);
    }
  });
  return cast;
}

export function findEntity(entities: Entity[], char: string): Entity | undefined {
  return entities.find((e) => same(e.name, char));
}

export function asManifest(raw: unknown): SpriteManifest | null {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
  const m = raw as Record<string, unknown>;
  const dict = (v: unknown) =>
    v && typeof v === "object" && !Array.isArray(v)
      ? Object.fromEntries(Object.entries(v).filter(([, url]) => typeof url === "string")) as Record<string, string>
      : undefined;
  return {
    base: typeof m.base === "string" ? m.base : undefined,
    expressions: dict(m.expressions),
    outfits: dict(m.outfits),
    default_outfit: typeof m.default_outfit === "string" ? m.default_outfit : undefined,
  };
}

/** Calques à superposer ; expression indisponible => `neutre` (puis la première disponible, sinon aucune). */
export function resolveSprite(manifest: SpriteManifest | null, emotion: string, outfit: string | null): SpriteLayers {
  const expressions = manifest?.expressions ?? {};
  let expressionName = emotion;
  if (!expressions[emotion]) {
    expressionName = expressions[FALLBACK_EXPRESSION] ? FALLBACK_EXPRESSION : (Object.keys(expressions)[0] ?? FALLBACK_EXPRESSION);
  }
  const outfits = manifest?.outfits ?? {};
  const outfitUrl = (outfit && outfits[outfit]) || (manifest?.default_outfit && outfits[manifest.default_outfit]) || null;
  return {
    base: manifest?.base ?? null,
    outfit: outfitUrl,
    expression: expressions[expressionName] ?? null,
    expressionName,
    fallback: expressionName !== emotion,
  };
}

/** Personnage « actif » : celui que le TTS fait parler, sinon le dernier à avoir parlé pendant le tour en cours. */
export function activeSpeaker(speaking: string | null, liveEvents: TurnEvent[] | null): string | null {
  if (speaking) return speaking;
  const dialogue = [...(liveEvents ?? [])].reverse().find((e) => e.event === "text_chunk" && e.data.kind === "dialogue");
  return typeof dialogue?.data.char === "string" ? dialogue.data.char : null;
}
