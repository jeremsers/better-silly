import { useEffect, useMemo, useState } from "react";
import { api } from "../../api/client";
import type { Entity } from "../../api/types";
import { moduleEnabled, speakingCharacter, useSession } from "../../store/sessionStore";
import { activeSpeaker, asManifest, castFromLineage, findEntity, type StageCharacter } from "../../utils/stage";
import { CharacterSprite } from "./CharacterSprite";
import { ForgeModal } from "./ForgeModal";

export interface StageBackground {
  cue: string;
  url: string | null;
}

interface VisualNovelStageProps {
  cast: StageCharacter[];
  entities: Entity[];
  background: StageBackground | null;
  active: string | null; // interlocuteur actif : les autres sont assombris
  speaking: string | null; // parole TTS en cours : rebond vertical
}

const same = (a: string | null, b: string) => a !== null && a.toLocaleLowerCase("fr") === b.toLocaleLowerCase("fr");

/** Scène Visual Novel (MM-03) : décor flouté en fond, sprites modulaires superposés au premier plan. */
export function VisualNovelStage({ cast, entities, background, active, speaking }: VisualNovelStageProps) {
  return (
    <section
      data-testid="vn-stage"
      aria-label="Scène"
      className="relative h-44 shrink-0 overflow-hidden border-b border-line bg-gradient-to-b from-[#2b2f38] to-[#4a4036] sm:h-56"
    >
      {background?.url && (
        <img
          data-testid="stage-background"
          src={api.assetUrl(background.url)}
          alt=""
          className="absolute inset-0 h-full w-full scale-105 object-cover blur-[3px] brightness-75"
        />
      )}
      {background && (
        <p data-testid="stage-scene" className="absolute top-2 left-3 z-10 rounded bg-black/45 px-1.5 text-[11px] text-white/90">
          {background.cue}
        </p>
      )}
      {cast.map((character) => {
        const entity = findEntity(entities, character.char);
        return (
          <CharacterSprite
            key={character.char.toLocaleLowerCase("fr")}
            character={character}
            manifest={asManifest(entity?.sprite_manifest)}
            dimmed={active !== null && !same(active, character.char)}
            speaking={same(speaking, character.char)}
          />
        );
      })}
      {cast.length === 0 && !background && (
        <p className="absolute inset-0 flex items-center justify-center text-xs text-white/60">Scène vide</p>
      )}
    </section>
  );
}

/** Décor généré (MM-04) pour un `new_scene_cue` : correspondance exacte, insensible à la casse. */
export function decorFor(decors: Record<string, { url: string }>, cue: string): string | null {
  const key = Object.keys(decors).find((k) => k.trim().toLocaleLowerCase("fr") === cue.trim().toLocaleLowerCase("fr"));
  return key ? decors[key].url : null;
}

/** Scène reliée au store : distribution issue de la lignée + tour en cours, décor du nœud actif. */
export function StagePanel() {
  const sessionId = useSession((s) => s.sessionId);
  const lineage = useSession((s) => s.lineage);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const liveEvents = useSession((s) => s.live?.events ?? null);
  const scene = useSession((s) => s.detail?.state?.sidecar_metadata?.scene ?? null);
  const assetsVersion = useSession((s) => s.assetsVersion);
  const speaking = useSession(speakingCharacter);
  const visualsEnabled = useSession((s) => moduleEnabled(s, "module_f_visuals"));
  const [entities, setEntities] = useState<Entity[]>([]);
  const [decors, setDecors] = useState<Record<string, { url: string }>>({});
  const [shown, setShown] = useState(true);
  const [forging, setForging] = useState(false);
  const [lastCue, setLastCue] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId) {
      setEntities([]);
      setDecors({});
      return;
    }
    let cancelled = false;
    api.listEntities(sessionId, true).then(
      (list) => !cancelled && setEntities(list),
      () => !cancelled && setEntities([]),
    );
    api.listDecors(sessionId).then(
      (body) => !cancelled && setDecors(body.decors),
      () => !cancelled && setDecors({}),
    );
    return () => {
      cancelled = true;
    };
  }, [sessionId, activeNodeId, assetsVersion]);

  // Sidecar en cours sur le nœud actif (état pas encore écrit) : on garde le décor précédent.
  const cue = scene?.cue ?? null;
  useEffect(() => {
    if (cue) setLastCue(cue);
  }, [cue]);
  useEffect(() => setLastCue(null), [sessionId]);

  const cast = useMemo(() => castFromLineage(lineage, liveEvents), [lineage, liveEvents]);
  const currentCue = cue ?? lastCue;
  const background = currentCue ? { cue: currentCue, url: decorFor(decors, currentCue) } : null;

  if (lineage.length === 0 || !visualsEnabled) return null; // F-Visuals coupé (MVP-01)
  const forge = forging && sessionId && (
    <ForgeModal sessionId={sessionId} entities={entities} cast={cast} sceneCue={currentCue} onClose={() => setForging(false)} />
  );
  if (!shown) {
    return (
      <div className="flex shrink-0 justify-end gap-3 border-b border-line px-2 py-0.5">
        <button type="button" onClick={() => setForging(true)} className="text-[11px] text-muted hover:text-ink">
          🎨 Pause &amp; Forge
        </button>
        <button type="button" onClick={() => setShown(true)} className="text-[11px] text-muted hover:text-ink">
          Afficher la scène
        </button>
        {forge}
      </div>
    );
  }
  return (
    <div className="relative shrink-0">
      <VisualNovelStage
        cast={cast}
        entities={entities}
        background={background}
        active={activeSpeaker(speaking, liveEvents)}
        speaking={speaking}
      />
      <div className="absolute top-2 right-2 z-20 flex gap-1.5">
        <button
          type="button"
          onClick={() => setForging(true)}
          title="Arrête le LLM, génère sprites et décors avec ComfyUI, puis relance le LLM"
          className="rounded bg-black/45 px-1.5 text-[11px] text-white/90"
        >
          🎨 Pause &amp; Forge
        </button>
        <button type="button" onClick={() => setShown(false)} className="rounded bg-black/45 px-1.5 text-[11px] text-white/90">
          Masquer la scène
        </button>
      </div>
      {forge}
    </div>
  );
}
