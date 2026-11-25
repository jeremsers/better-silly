import { useEffect, useRef } from "react";
import type { TurnEvent } from "../../api/types";
import { useSession, type LiveTurn } from "../../store/sessionStore";
import { layoutModeOf } from "../../themes/registry";
import { resolveSpeakerName } from "../../utils/tagParser";
import { StagePanel } from "../stage/VisualNovelStage";
import { AudioPlayer } from "./AudioPlayer";
import { BgmBar } from "./BgmBar";
import { InputBar } from "./InputBar";
import { MessageBubble, PlayerBubble, VnDialogue } from "./MessageBubble";
import { MultiRollSelector } from "./MultiRollSelector";
import { SfxControls } from "./SfxControls";

function LiveEvent({ event }: { event: TurnEvent }) {
  const vn = useSession((s) => layoutModeOf(s.theme) === "vn");
  const entities = useSession((s) => s.detail?.state?.world_state.entities);
  const raw = event.data as Record<string, string | number | undefined>;
  // CLN-01 : défense côté client si un locuteur arrive encore sous forme d'identifiant d'entité.
  const data = typeof raw.char === "string" ? { ...raw, char: resolveSpeakerName(raw.char, entities) } : raw;
  if (event.event === "stage_cue") {
    const details = [data.emotion, data.pos].filter(Boolean).join(", ");
    return <p className="text-xs italic text-muted">[{data.char}{details && ` — ${details}`}]</p>;
  }
  if (event.event === "sfx_cue") return <p className="text-xs text-muted">♪ {data.cue}</p>;
  if (vn && data.kind === "dialogue" && data.char) return <VnDialogue char={String(data.char)} text={String(data.text ?? "")} />;
  if (vn) return <p className="vn-narration">{data.text}</p>;
  if (data.kind === "dialogue" && data.char) {
    return (
      <p className="font-serif text-[15px] leading-relaxed">
        <span className="font-semibold">{data.char}</span> : « {data.text} »
      </p>
    );
  }
  return <p className="font-serif text-[15px] leading-relaxed">{data.text}</p>;
}

function LiveTurnView({ live }: { live: LiveTurn }) {
  return (
    <article data-testid="live-turn" className="space-y-2 rounded-lg border border-dashed border-line px-4 py-3">
      {live.userInput ? (
        <PlayerBubble text={live.userInput} />
      ) : (
        <p className="text-xs font-medium uppercase tracking-wide text-muted">Initiative PNJ</p>
      )}
      {live.notice && (
        <p role="status" className="rounded-md bg-accent-soft px-2 py-1 text-xs text-accent">
          {live.notice}
        </p>
      )}
      {live.events.map((event, i) => (
        <LiveEvent key={`${live.attempt}-${i}`} event={event} />
      ))}
      {live.tts !== "pending" && (
        <p data-testid="tts-status" className="text-xs text-muted">
          {live.tts === "released" ? "🔊 Synthèse vocale autorisée (version validée)" : "🔇 Synthèse vocale retenue : rejet du Critic"}
        </p>
      )}
      {live.criticPending && !live.error && (
        <p className="inline-block animate-pulse rounded bg-panel px-2 py-0.5 text-xs text-muted">
          Audit Critic en cours…
        </p>
      )}
      {live.error && (
        <p role="alert" className="rounded-md bg-danger-soft px-2 py-1 text-xs text-danger">
          Tour interrompu : {live.error}
        </p>
      )}
    </article>
  );
}

export function FeedPanel() {
  const activeNodeId = useSession((s) => s.activeNodeId);
  const lineage = useSession((s) => s.lineage);
  const live = useSession((s) => s.live);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [lineage, live]);

  return (
    <div data-testid="feed-panel" data-active-node={activeNodeId ?? ""} className="flex min-h-0 flex-1 flex-col">
      <StagePanel />
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto max-w-2xl space-y-3 px-4 py-6">
          {lineage.length === 0 && <p className="text-center text-sm text-muted">Aucun nœud sélectionné.</p>}
          {lineage.map((node) => (
            <MessageBubble key={node.node_id} node={node} active={node.node_id === activeNodeId} />
          ))}
          {live && <LiveTurnView live={live} />}
          <MultiRollSelector />
          <div ref={bottom} />
        </div>
      </div>
      <AudioPlayer />
      <BgmBar />
      <SfxControls className="border-t border-line bg-panel px-3 py-1" />
      <InputBar />
    </div>
  );
}
