import { useEffect, useMemo, useRef, useState } from "react";
import type { DagNode, TurnEvent } from "../../api/types";
import { moduleEnabled, useSession, type LiveTurn } from "../../store/sessionStore";
import { playerText } from "../../utils/nodes";
import { resolveSpeakerName } from "../../utils/tagParser";
import { parseNarration, type BubbleMode } from "../feed/MessageBubble";
import { InputBar } from "../feed/InputBar";

export type VnPanel = "log" | "tree" | "entities" | "forge" | "campaigns" | "xray" | "audio" | "genesis" | "registry";

export interface VnLine {
  kind: "player" | "dialogue" | "narration" | "system";
  speaker: string | null;
  text: string;
}

type Entities = Record<string, unknown> | null | undefined;

/** Répliques d'un nœud persisté : saisie du joueur, puis répliques et narration (identifiants résolus, CLN-01). */
export function nodeLines(node: DagNode | null, entities: Entities): VnLine[] {
  if (!node) return [];
  if (node.parent_id === null) return [{ kind: "system", speaker: null, text: "Début de la session — décrivez votre première action." }];
  if (node.node_type === "state_override") {
    const intro = node.xray_metadata.entity_introduced as { name?: string } | undefined;
    const forged = node.xray_metadata.entity_forge as { entities?: string[]; opening_scene?: string } | undefined;
    const text = forged
      ? `Entrent en scène : ${(forged.entities ?? []).join(", ")}. ${forged.opening_scene ?? ""}`.trim()
      : intro?.name ? `${intro.name} entre en scène.`
      : node.xray_metadata.fork ? `⑂ Nouvelle branche${node.branch_label ? ` « ${node.branch_label} »` : ""}.`
      : "⚙ Ajustement manuel du World State.";
    return [{ kind: "system", speaker: null, text }];
  }
  const lines: VnLine[] = [];
  const player = playerText(node);
  if (node.node_type === "npc_initiative") lines.push({ kind: "system", speaker: null, text: "Initiative PNJ" });
  else if (player) lines.push({ kind: "player", speaker: "Vous", text: player });
  for (const line of parseNarration(node.assistant_output)) {
    lines.push(line.char
      ? { kind: "dialogue", speaker: resolveSpeakerName(line.char, entities), text: line.text }
      : { kind: "narration", speaker: null, text: line.text });
  }
  return lines;
}

/** Répliques du tour en cours (flux SSE), au fil de l'eau. */
export function liveLines(live: LiveTurn, entities: Entities): VnLine[] {
  const lines: VnLine[] = live.userInput ? [{ kind: "player", speaker: "Vous", text: live.userInput }]
    : [{ kind: "system", speaker: null, text: "Initiative PNJ" }];
  for (const event of live.events as TurnEvent[]) {
    if (event.event !== "text_chunk") continue;
    const data = event.data as { kind?: string; char?: string; text?: string };
    if (!data.text) continue;
    lines.push(data.kind === "dialogue" && data.char
      ? { kind: "dialogue", speaker: resolveSpeakerName(data.char, entities), text: data.text }
      : { kind: "narration", speaker: null, text: data.text });
  }
  return lines;
}

/** Teinte stable d'un locuteur pour sa nameplate. */
export function speakerHue(name: string): number {
  let hash = 0;
  for (const char of name.toLocaleLowerCase("fr")) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return hash % 360;
}

const DOCK: { id: VnPanel | "mode"; label: string; icon: string; title: string }[] = [
  { id: "log", label: "Log", icon: "☰", title: "Journal complet de la lignée" },
  { id: "tree", label: "Arbre", icon: "⑂", title: "Sessions et arbre des branches (DAG)" },
  { id: "genesis", label: "Genèse", icon: "🌐", title: "Genèse de monde en 1 phrase + seed (CIV-01)" },
  { id: "registry", label: "Registre", icon: "📜", title: "Registre civilisationnel (actifs/dormants) & Forge située" },
  { id: "entities", label: "Entités", icon: "♟", title: "Éditeur d'entités et d'agendas" },
  { id: "forge", label: "Forge", icon: "✦", title: "Forger avec l'IA (interne) / Hand-off externe" },
  { id: "campaigns", label: "Campagnes", icon: "💾", title: "Export / import de campagnes" },
  { id: "xray", label: "X-Ray", icon: "◎", title: "Inspecteur : prompt, World State, mémoire, méta-pins, modules" },
  { id: "audio", label: "Audio", icon: "♪", title: "Voix, musique et bruitages" },
  { id: "mode", label: "Mode", icon: "▤", title: "Vue Studio (3 colonnes, thème Classique)" },
];

/**
 * Boîte de dialogue Visual Novel ancrée en bas (UI-01, M9) : nameplate dynamique, pagination `<` / `>` des répliques
 * du tour, actions (Lecture, Épingler, Modifier, Fork ici), dock d'outils et saisie libre compacte.
 */
export function VnDialogBox({ onOpen, onEdit }: {
  onOpen: (panel: VnPanel) => void;
  onEdit: (nodeId: string, mode: BubbleMode) => void;
}) {
  const live = useSession((s) => s.live);
  const lineage = useSession((s) => s.lineage);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const entities = useSession((s) => s.detail?.state?.world_state.entities);
  const ttsEnabled = useSession((s) => moduleEnabled(s, "module_f_tts"));
  const playNodeAudio = useSession((s) => s.playNodeAudio);
  const pinFact = useSession((s) => s.pinFact);
  const setTheme = useSession((s) => s.setTheme);
  const node = lineage.find((n) => n.node_id === activeNodeId) ?? null;
  const lines = useMemo(() => (live ? liveLines(live, entities) : nodeLines(node, entities)), [live, node, entities]);
  const [index, setIndex] = useState(0);
  const [pinned, setPinned] = useState<string | null>(null);
  const wasLive = useRef(false);
  const box = useRef<HTMLElement>(null);

  // Hauteur réelle de la boîte (saisie, prévisualisation du Sublimateur…) : les cartes « Flemme » se placent au-dessus.
  useEffect(() => {
    const element = box.current;
    if (!element || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(([entry]) => {
      element.parentElement?.style.setProperty("--vn-dialog-height", `${Math.ceil(entry.contentRect.height)}px`);
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  // Tour en direct : on suit la dernière réplique. Navigation : on repart du début du tour, sauf juste après un tour.
  useEffect(() => {
    if (live) {
      wasLive.current = true;
      setIndex(Math.max(0, lines.length - 1));
    }
  }, [live, lines.length]);
  useEffect(() => {
    setIndex(wasLive.current ? Math.max(0, lines.length - 1) : 0);
    wasLive.current = false;
    setPinned(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeNodeId]);

  const current = lines[Math.min(index, lines.length - 1)] ?? null;
  const editable = node !== null && !live && node.parent_id !== null && node.node_type !== "state_override";
  const plate = current?.kind === "dialogue" || current?.kind === "player" ? current.speaker : current?.kind === "narration" ? "Narration" : null;

  return (
    <section ref={box} data-testid="vn-dialog" aria-label="Boîte de dialogue" className="vn-dialog vn-glass">
      <nav aria-label="Outils" data-testid="vn-dock" className="vn-dock">
        {DOCK.map((item) => (
          <button key={item.id} type="button" data-testid={`dock-${item.id}`} title={item.title}
                  onClick={() => (item.id === "mode" ? setTheme("classic") : onOpen(item.id))}>
            <span aria-hidden="true">{item.icon}</span> {item.label}
          </button>
        ))}
      </nav>
      <div className="vn-dialog-body">
        {plate && (
          <span data-testid="vn-dialog-nameplate" data-kind={current?.kind} className="vn-plate"
                style={{ ["--plate-hue" as string]: String(current?.speaker ? speakerHue(current.speaker) : 45) }}>
            {plate}
          </span>
        )}
        <p data-testid="vn-dialog-line" data-kind={current?.kind ?? "empty"} className={`vn-dialog-line vn-line-${current?.kind ?? "empty"}`}>
          {current ? (current.kind === "dialogue" ? `« ${current.text} »` : current.text) : "Aucun nœud sélectionné."}
        </p>
        {live?.criticPending && !live.error && <p className="vn-status">Audit Critic en cours…</p>}
        {live?.notice && <p role="status" className="vn-status">{live.notice}</p>}
        {live?.error && <p role="alert" className="vn-status text-danger">Tour interrompu : {live.error}</p>}
        <div className="vn-dialog-controls">
          <button type="button" aria-label="Réplique précédente" disabled={index <= 0} onClick={() => setIndex((i) => Math.max(0, i - 1))}>
            ‹
          </button>
          <span data-testid="vn-dialog-counter" className="vn-counter">{lines.length ? `${Math.min(index, lines.length - 1) + 1}/${lines.length}` : "0/0"}</span>
          <button type="button" aria-label="Réplique suivante" disabled={index >= lines.length - 1}
                  onClick={() => setIndex((i) => Math.min(lines.length - 1, i + 1))}>
            ›
          </button>
          <span className="flex-1" />
          {editable && ttsEnabled && node?.assistant_output && (
            <button type="button" aria-label="Lecture" title="Lire le tour (TTS)" onClick={() => void playNodeAudio(node.node_id)}>
              🔊 Lecture
            </button>
          )}
          {editable && current && current.kind !== "system" && (
            <button type="button" title="Épingler cette réplique comme méta-connaissance"
                    onClick={() => void pinFact(node!.node_id, current.text).then(() => setPinned(current.text))}>
              {pinned === current.text ? "📌 Épinglé" : "📌 Épingler"}
            </button>
          )}
          {editable && (
            <button type="button" onClick={() => onEdit(node!.node_id, "edit")}>
              ✎ Modifier
            </button>
          )}
          {node && !live && (
            <button type="button" disabled={node.sidecar_status === "pending"} onClick={() => onEdit(node.node_id, "fork")}>
              ⑂ Fork ici
            </button>
          )}
        </div>
      </div>
      <InputBar variant="vn" />
    </section>
  );
}
