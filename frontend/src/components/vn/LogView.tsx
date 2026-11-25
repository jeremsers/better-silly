import { useMemo, useState } from "react";
import { useSession } from "../../store/sessionStore";
import { MessageBubble, type BubbleMode } from "../feed/MessageBubble";
import { MultiRollSelector } from "../feed/MultiRollSelector";

/**
 * Journal complet de la lignée (UI-01, M9) : tout le fil, avec recherche, lecture audio, épinglage, édition et fork —
 * sans encombrer l'écran de jeu. `focus` ouvre directement un nœud en édition ou en fork (boîte de dialogue VN).
 */
export function LogView({ focus }: { focus?: { nodeId: string; mode: BubbleMode } | null }) {
  const lineage = useSession((s) => s.lineage);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const [query, setQuery] = useState("");
  const shown = useMemo(() => {
    const q = query.trim().toLocaleLowerCase("fr");
    if (!q) return lineage;
    return lineage.filter((n) =>
      `${n.user_raw_input ?? ""}\n${n.user_sublimated_text ?? ""}\n${n.assistant_output}`.toLocaleLowerCase("fr").includes(q));
  }, [lineage, query]);

  return (
    <div data-testid="vn-log" className="space-y-3 p-4">
      <input
        type="search"
        aria-label="Rechercher dans le journal"
        placeholder="Rechercher une réplique, un nom, un lieu…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="w-full rounded-md border border-line bg-input px-3 py-1.5 text-sm"
      />
      {query && <p className="text-xs text-muted">{shown.length} / {lineage.length} tours</p>}
      <div className="space-y-2">
        {shown.map((node) => (
          <MessageBubble
            key={`${node.node_id}-${focus?.nodeId === node.node_id ? focus.mode : "view"}`}
            node={node}
            active={node.node_id === activeNodeId}
            initialMode={focus?.nodeId === node.node_id ? focus.mode : "view"}
          />
        ))}
      </div>
      <MultiRollSelector />
    </div>
  );
}
