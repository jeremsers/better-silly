import { useRef, useState, type ReactNode } from "react";
import type { DagNode } from "../../api/types";
import { moduleEnabled, useSession } from "../../store/sessionStore";
import { layoutModeOf } from "../../themes/registry";
import { playerText } from "../../utils/nodes";
import { resolveSpeakerName } from "../../utils/tagParser";

export function PlayerBubble({ text }: { text: string }) {
  return (
    <p className="ml-auto max-w-[85%] rounded-lg bg-accent-soft px-3 py-2 text-sm whitespace-pre-wrap">{text}</p>
  );
}

/** Réplique persistée par le backend (`render_plain_text`) : `Nom : « texte »`. */
const DIALOGUE_LINE = /^(.{1,48}?) : « ([\s\S]*) »$/;

export function parseNarration(text: string): { char: string | null; text: string }[] {
  return text
    .split("\n")
    .filter((line) => line.trim())
    .map((line) => {
      const match = DIALOGUE_LINE.exec(line.trim());
      return match ? { char: match[1], text: match[2] } : { char: null, text: line.trim() };
    });
}

/** Boîte de dialogue Visual Novel : cartouche du locuteur en surplomb, réplique en police narrative (THEME-03). */
export function VnDialogue({ char, text }: { char: string; text: string }) {
  return (
    <div data-testid="vn-dialogue" className="vn-dialogue">
      <span data-testid="vn-nameplate" className="vn-nameplate">{char}</span>
      <p className="vn-line">{text}</p>
    </div>
  );
}

/**
 * Récit d'un nœud. En mise en page `feed` : prose continue. En mise en page `vn` (thème JRPG / Visual Novel) :
 * chaque réplique devient une boîte de dialogue avec cartouche de nom ; `endMarker` ajoute l'indicateur de fin de
 * réplique (▼) sur le dernier message actif.
 */
export function Narration({ text, endMarker = false }: { text: string; endMarker?: boolean }) {
  const vn = useSession((s) => layoutModeOf(s.theme) === "vn");
  const entities = useSession((s) => s.detail?.state?.world_state.entities);
  const lines = parseNarration(text).map((line) => ({ ...line, char: line.char && resolveSpeakerName(line.char, entities) }));
  if (!vn) {
    // CLN-01 : un ancien nœud peut porter l'identifiant d'une entité à la place de son nom.
    const resolved = lines.map((l) => (l.char ? `${l.char} : « ${l.text} »` : l.text)).join("\n");
    return <div className="font-serif text-[15px] leading-relaxed whitespace-pre-wrap">{resolved}</div>;
  }
  return (
    <div data-testid="vn-narration">
      {lines.map((line, i) =>
        line.char ? (
          <VnDialogue key={i} char={line.char} text={line.text} />
        ) : (
          <p key={i} className="vn-narration">{line.text}</p>
        ),
      )}
      {endMarker && (
        <span data-testid="vn-next" aria-hidden="true" className="vn-next">
          ▼
        </span>
      )}
    </div>
  );
}

export type BubbleMode = "view" | "edit" | "fork";
type Mode = BubbleMode;

const action = "rounded border border-line px-2 py-0.5 text-xs disabled:opacity-40";

interface MessageBubbleProps {
  node: DagNode;
  active: boolean;
  initialMode?: BubbleMode; // UI-01 (M9) : « Modifier » / « Fork ici » depuis la boîte de dialogue VN (Log)
}

/**
 * Message du fil (un nœud de la lignée). L'édition inline ne modifie jamais le nœud :
 * elle crée un nœud frère (POST /nodes/{id}/edit-sibling) ; « Fork ici » crée une ancre de branche.
 */
export function MessageBubble({ node, active, initialMode = "view" }: MessageBubbleProps) {
  const selectNode = useSession((s) => s.selectNode);
  const editSibling = useSession((s) => s.editSibling);
  const forkNode = useSession((s) => s.forkNode);
  const submitTurn = useSession((s) => s.submitTurn);
  const pinFact = useSession((s) => s.pinFact);
  const playNodeAudio = useSession((s) => s.playNodeAudio);
  const ttsEnabled = useSession((s) => moduleEnabled(s, "module_f_tts"));
  const article = useRef<HTMLElement>(null);
  const [pinned, setPinned] = useState(false);
  const busy = useSession((s) => s.live !== null && !s.live.error);

  const [mode, setMode] = useState<Mode>(initialMode);
  const [input, setInput] = useState(node.user_raw_input ?? "");
  const [output, setOutput] = useState(node.assistant_output);
  const [label, setLabel] = useState("");
  const [error, setError] = useState<string | null>(null);

  const isRoot = node.parent_id === null;
  const editable = !isRoot && node.node_type !== "state_override";
  const locked = node.sidecar_status === "pending";
  const inputChanged = node.node_type === "turn" && input.trim() !== (node.user_raw_input ?? "");
  const outputChanged = output.trim() !== node.assistant_output;

  const run = async (task: () => Promise<void>) => {
    setError(null);
    try {
      await task();
      setMode("view");
    } catch (e) {
      const body = (e as { body?: { detail?: { message?: string } } }).body;
      setError(body?.detail?.message ?? (e instanceof Error ? e.message : String(e)));
    }
  };

  /** Méta-extraction (DAG-04) : le texte sélectionné dans ce message, sinon toute la narration. */
  const pin = () => {
    const selection = window.getSelection();
    const selected = selection && article.current?.contains(selection.anchorNode) ? selection.toString().trim() : "";
    void run(async () => {
      await pinFact(node.node_id, selected || node.assistant_output);
      setPinned(true);
    });
  };

  const saveSibling = () =>
    run(() =>
      editSibling(node.node_id, {
        ...(inputChanged ? { user_input: input.trim() } : {}),
        ...(outputChanged ? { assistant_output: output.trim() } : {}),
      }),
    );

  let body: ReactNode;
  if (isRoot) {
    body = <p className="text-center text-xs uppercase tracking-wide text-muted">Début de la session</p>;
  } else if (node.node_type === "state_override") {
    body = (
      <p className="text-center text-xs text-muted">
        {node.xray_metadata.fork ? "⑂ Nouvelle branche" : "⚙ Ajustement manuel du World State"}
        {node.branch_label && (
          <>
            {" "}
            <span className="font-medium text-accent">« {node.branch_label} »</span>
          </>
        )}
      </p>
    );
  } else if (mode === "edit") {
    body = (
      <div className="space-y-2" onClick={(e) => e.stopPropagation()}>
        {node.node_type === "turn" && (
          <textarea
            aria-label="Modifier la saisie du joueur"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            rows={2}
            className="w-full resize-y rounded-md border border-line bg-canvas px-2 py-1 text-sm"
          />
        )}
        <textarea
          aria-label="Modifier la narration"
          value={output}
          onChange={(e) => setOutput(e.target.value)}
          rows={4}
          className="w-full resize-y rounded-md border border-line bg-canvas px-2 py-1 font-serif text-[15px]"
        />
        <p className="text-xs text-muted">Le message d'origine reste intact : l'édition crée un nœud frère (nouvelle branche).</p>
        <div className="flex flex-wrap justify-end gap-2">
          <button type="button" className={action} onClick={() => setMode("view")}>
            Annuler
          </button>
          {inputChanged && (
            <button
              type="button"
              className={action}
              disabled={busy || !input.trim()}
              title="Relance le Narrateur depuis le parent avec la saisie modifiée"
              onClick={() =>
                void run(async () => {
                  await submitTurn(input.trim(), node.parent_id!);
                })
              }
            >
              Rejouer avec cette saisie
            </button>
          )}
          <button
            type="button"
            className="rounded bg-accent px-2 py-0.5 text-xs font-medium text-on-accent disabled:opacity-40"
            disabled={!(inputChanged || outputChanged) || !output.trim()}
            onClick={() => void saveSibling()}
          >
            Enregistrer en nœud frère
          </button>
        </div>
      </div>
    );
  } else {
    const player = playerText(node);
    body = (
      <div className="space-y-2">
        {node.node_type === "npc_initiative" ? (
          <p className="text-xs font-medium uppercase tracking-wide text-muted">Initiative PNJ</p>
        ) : (
          player && <PlayerBubble text={player} />
        )}
        <Narration text={node.assistant_output} endMarker={active} />
      </div>
    );
  }

  return (
    <article
      ref={article}
      data-testid={`feed-node-${node.node_id}`}
      aria-current={active ? "true" : undefined}
      onClick={() => mode === "view" && void selectNode(node.node_id)}
      className={`ui-bubble group cursor-pointer rounded-lg border px-4 py-3 ${active ? "border-accent" : "border-transparent hover:border-line"}`}
    >
      {body}
      {mode === "fork" && (
        <form
          className="mt-2 flex gap-2"
          onClick={(e) => e.stopPropagation()}
          onSubmit={(e) => {
            e.preventDefault();
            if (label.trim()) void run(() => forkNode(node.node_id, label.trim()));
          }}
        >
          <input
            autoFocus
            aria-label="Nom de la nouvelle branche"
            placeholder="Nom de la branche (ex. Test_Trahison)"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            className="min-w-0 flex-1 rounded-md border border-line bg-canvas px-2 py-1 text-sm"
          />
          <button type="submit" disabled={!label.trim()} className="rounded bg-accent px-2 text-xs font-medium text-on-accent disabled:opacity-40">
            Créer la branche
          </button>
          <button type="button" className={action} onClick={() => setMode("view")}>
            Annuler
          </button>
        </form>
      )}
      {error && (
        <p role="alert" className="mt-2 rounded bg-danger-soft px-2 py-1 text-xs text-danger">
          {error}
        </p>
      )}
      {mode === "view" && (
        <div
          className={`mt-2 flex justify-end gap-1.5 ${active ? "" : "opacity-0 group-hover:opacity-100 focus-within:opacity-100"}`}
          onClick={(e) => e.stopPropagation()}
        >
          {editable && ttsEnabled && node.assistant_output && (
            <button type="button" className={action} aria-label="Écouter" title="Rejouer la narration (TTS CPU)"
                    onClick={() => void playNodeAudio(node.node_id)}>
              🔊
            </button>
          )}
          {editable && node.assistant_output && (
            <button
              type="button"
              className={action}
              // Sans cela, le mousedown du clic efface la sélection avant que `pin` ne la lise.
              onMouseDown={(e) => e.preventDefault()}
              onClick={pin}
              title="Épingler le texte sélectionné (ou toute la narration) comme méta-connaissance"
            >
              {pinned ? "📌 Épinglé" : "📌 Épingler"}
            </button>
          )}
          {editable && (
            <button type="button" className={action} onClick={() => setMode("edit")}>
              Modifier
            </button>
          )}
          <button
            type="button"
            className={action}
            disabled={locked}
            title={locked ? "Verrouillé : le Sidecar écrit encore l'état de ce nœud" : "Créer une branche à partir de ce point"}
            onClick={() => setMode("fork")}
          >
            {locked ? "🔒 Fork ici" : "Fork ici"}
          </button>
        </div>
      )}
    </article>
  );
}
