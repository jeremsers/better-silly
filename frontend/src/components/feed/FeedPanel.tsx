import { useEffect, useRef } from "react";
import type { DagNode, TurnEvent } from "../../api/types";
import { useSession, type LiveTurn } from "../../store/sessionStore";
import { playerText } from "../../utils/nodes";
import { InputBar } from "./InputBar";

function PlayerBubble({ text }: { text: string }) {
  return (
    <p className="ml-auto max-w-[85%] rounded-lg bg-accent-soft px-3 py-2 text-sm whitespace-pre-wrap">{text}</p>
  );
}

function Narration({ text }: { text: string }) {
  return <div className="font-serif text-[15px] leading-relaxed whitespace-pre-wrap">{text}</div>;
}

function Message({ node, active, onSelect }: { node: DagNode; active: boolean; onSelect: () => void }) {
  let body;
  if (node.parent_id === null) {
    body = <p className="text-center text-xs uppercase tracking-wide text-muted">Début de la session</p>;
  } else if (node.node_type === "state_override") {
    body = <p className="text-center text-xs text-muted">⚙ Ajustement manuel du World State</p>;
  } else {
    const player = playerText(node);
    body = (
      <div className="space-y-2">
        {node.node_type === "npc_initiative" ? (
          <p className="text-xs font-medium uppercase tracking-wide text-muted">Initiative PNJ</p>
        ) : (
          player && <PlayerBubble text={player} />
        )}
        <Narration text={node.assistant_output} />
      </div>
    );
  }
  return (
    <article
      data-testid={`feed-node-${node.node_id}`}
      aria-current={active ? "true" : undefined}
      onClick={onSelect}
      className={`cursor-pointer rounded-lg border px-4 py-3 ${active ? "border-accent" : "border-transparent hover:border-line"}`}
    >
      {body}
    </article>
  );
}

function LiveEvent({ event }: { event: TurnEvent }) {
  const data = event.data as Record<string, string | number | undefined>;
  if (event.event === "stage_cue") {
    const details = [data.emotion, data.pos].filter(Boolean).join(", ");
    return <p className="text-xs italic text-muted">[{data.char}{details && ` — ${details}`}]</p>;
  }
  if (event.event === "sfx_cue") return <p className="text-xs text-muted">♪ {data.cue}</p>;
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
  const selectNode = useSession((s) => s.selectNode);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [lineage, live]);

  return (
    <div data-testid="feed-panel" data-active-node={activeNodeId ?? ""} className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto max-w-2xl space-y-3 px-4 py-6">
          {lineage.length === 0 && <p className="text-center text-sm text-muted">Aucun nœud sélectionné.</p>}
          {lineage.map((node) => (
            <Message
              key={node.node_id}
              node={node}
              active={node.node_id === activeNodeId}
              onSelect={() => void selectNode(node.node_id)}
            />
          ))}
          {live && <LiveTurnView live={live} />}
          <div ref={bottom} />
        </div>
      </div>
      <InputBar />
    </div>
  );
}
