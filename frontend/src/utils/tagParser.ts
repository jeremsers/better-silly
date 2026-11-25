// Homologue TypeScript de backend/multimodal/tag_parser.py (MM-01) — mêmes cas de référence
// (tests/fixtures/jsonl_cases.json). Sert à rejouer côté client un flux JSONL brut du Narrateur
// (ex. sortie Cloud sans GBNF) avec exactement la même sémantique que le backend.

export type SceneEventName = "stage_cue" | "text_chunk" | "sfx_cue";

export interface SceneEvent {
  event: SceneEventName;
  data: Record<string, string | number>;
}

const LEADING_FENCE = /^```[\w-]*/;
const TRAILING_FENCE = /```\s*$/;
const TEXT_FIELD = /"text"\s*:\s*"((?:[^"\\]|\\.)*)"?/;
const TEXT_KINDS = new Set(["narration", "dialogue"]);

function pick(obj: Record<string, unknown>, ...keys: string[]): Record<string, string | number> {
  const out: Record<string, string | number> = {};
  for (const key of keys) {
    const value = obj[key];
    if ((typeof value === "string" && value !== "") || (typeof value === "number" && Number.isFinite(value))) {
      out[key] = value;
    }
  }
  return out;
}

function volume(value: unknown): number {
  const n = typeof value === "number" ? value : typeof value === "string" ? Number(value) : Number.NaN;
  return Number.isFinite(n) ? Math.min(Math.max(n, 0), 1) : 1;
}

/** Décode l'objet JSON commençant à `start` ; renvoie l'objet et l'index de fin, ou null si invalide/tronqué. */
function decodeAt(text: string, start: number): { value: unknown; end: number } | null {
  let depth = 0;
  let inString = false;
  for (let i = start; i < text.length; i++) {
    const c = text[i];
    if (inString) {
      if (c === "\\") i++;
      else if (c === '"') inString = false;
    } else if (c === '"') inString = true;
    else if (c === "{") depth++;
    else if (c === "}" && --depth === 0) {
      try {
        return { value: JSON.parse(text.slice(start, i + 1)), end: i + 1 };
      } catch {
        return null;
      }
    }
  }
  return null;
}

export class LineBufferedJsonlParser {
  private buffer = "";
  readonly malformed: string[] = [];
  /** Repères scéniques identiques à l'état courant du personnage : sans effet, donc filtrés. */
  redundantStage = 0;
  private readonly lastStage = new Map<string, string>();

  /** Ajoute un fragment ; n'émet que les lignes complètes (`\n`). */
  feed(chunk: string): SceneEvent[] {
    this.buffer += chunk;
    const lines = this.buffer.split("\n");
    this.buffer = lines.pop() ?? "";
    return lines.flatMap((line) => this.parseLine(line));
  }

  /** Fin de flux : traite la dernière ligne, éventuellement sans `\n` final. */
  flush(): SceneEvent[] {
    const line = this.buffer;
    this.buffer = "";
    return this.parseLine(line);
  }

  private parseLine(line: string): SceneEvent[] {
    const stripped = line.trim().replace(LEADING_FENCE, "").replace(TRAILING_FENCE, "").trim();
    if (!stripped) return []; // ligne vide ou démarcation Markdown seule
    if (!stripped.startsWith("{")) return [{ event: "text_chunk", data: { kind: "narration", text: stripped } }];
    const events: SceneEvent[] = [];
    let position = 0;
    while (position < stripped.length) {
      const decoded = decodeAt(stripped, position);
      if (!decoded) {
        events.push(...this.salvage(stripped.slice(position)));
        break;
      }
      if (decoded.value && typeof decoded.value === "object" && !Array.isArray(decoded.value)) {
        const event = this.toEvent(decoded.value as Record<string, unknown>);
        if (event) events.push(event);
      }
      position = decoded.end;
      while (position < stripped.length && " \t,".includes(stripped[position])) position++;
    }
    return events;
  }

  private toEvent(obj: Record<string, unknown>): SceneEvent | null {
    const kind = obj.type;
    if (kind === "stage") {
      const data = pick(obj, "char", "action", "emotion", "outfit", "pos");
      const key = String(data.char ?? "");
      const signature = JSON.stringify(Object.entries(data).sort(([a], [b]) => a.localeCompare(b)));
      if (this.lastStage.get(key) === signature) {
        this.redundantStage++;
        return null;
      }
      this.lastStage.set(key, signature);
      return { event: "stage_cue", data };
    }
    if (kind === "sfx") {
      if (typeof obj.cue !== "string") {
        this.malformed.push(JSON.stringify(obj));
        return null;
      }
      return { event: "sfx_cue", data: { cue: obj.cue, vol: volume(obj.vol) } };
    }
    if (typeof obj.text === "string" && obj.text.trim()) {
      return {
        event: "text_chunk",
        data: { ...pick(obj, "char", "emotion"), kind: TEXT_KINDS.has(String(kind)) ? String(kind) : "narration", text: obj.text.trim() },
      };
    }
    this.malformed.push(JSON.stringify(obj));
    return null;
  }

  /** JSON tronqué / mal formé : on réintroduit uniquement le texte lisible, jamais le JSON brut. */
  private salvage(fragment: string): SceneEvent[] {
    this.malformed.push(fragment);
    const match = TEXT_FIELD.exec(fragment);
    if (!match) return [];
    let text: string;
    try {
      text = JSON.parse(`"${match[1]}"`);
    } catch {
      text = match[1].replace(/\\"/g, '"');
    }
    return text.trim() ? [{ event: "text_chunk", data: { kind: "narration", text: text.trim() } }] : [];
  }
}

/** Analyse complète d'un flux JSONL brut. */
export function parseJsonl(stream: string): { events: SceneEvent[]; malformed: string[] } {
  const parser = new LineBufferedJsonlParser();
  const events = [...parser.feed(stream), ...parser.flush()];
  return { events, malformed: parser.malformed };
}

/** Préfixe minimal d'un identifiant d'entité accepté par `resolveSpeakerName` (miroir du backend, CLN-01). */
const MIN_ID_PREFIX = 8;

/**
 * Nom canonique d'un locuteur (CLN-01, miroir de `backend/memory/witnesses.resolve_speaker_name`) : un identifiant
 * d'entité (casse ignorée) ou un préfixe non ambigu d'au moins 8 caractères devient le nom de l'entité. Sert aux
 * nœuds antérieurs à la résolution côté backend. `entities` : identifiant -> entité (`world_state.entities`) ou nom.
 */
export function resolveSpeakerName(speaker: string, entities: Record<string, unknown> | null | undefined): string {
  const wanted = speaker.trim().toLowerCase();
  if (!wanted || !entities) return speaker;
  const names = new Map<string, string>();
  for (const [id, value] of Object.entries(entities)) {
    const name = typeof value === "string" ? value : (value as { name?: unknown } | null)?.name;
    if (typeof name === "string" && name.trim()) names.set(id.toLowerCase(), name);
  }
  const exact = names.get(wanted);
  if (exact) return exact;
  if (wanted.length >= MIN_ID_PREFIX) {
    const matches = new Set([...names].filter(([id]) => id.startsWith(wanted)).map(([, name]) => name));
    if (matches.size === 1) return [...matches][0];
  }
  return speaker;
}
