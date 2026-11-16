import { useMemo, useState } from "react";
import { useSession } from "../../store/sessionStore";
import { nodeLabel } from "../../utils/nodes";
import { BranchDiffModal } from "./BranchDiffModal";
import { EpistemicMemoryPanel } from "./EpistemicMemoryPanel";
import { MetaPinsPanel } from "./MetaPinsPanel";
import { ModuleControlPanel } from "./ModuleControlPanel";
import { PromptViewer } from "./PromptViewer";
import { SidecarSummary } from "./SidecarSummary";
import { StateEditor } from "./StateEditor";

type Tab = "prompt" | "state" | "memory" | "pins" | "modules";

export function XRayPanel() {
  const detail = useSession((s) => s.detail);
  const saveStateOverride = useSession((s) => s.saveStateOverride);
  const tree = useSession((s) => s.tree);
  const pinCount = useSession((s) => s.metaPins.filter((p) => p.is_active_in_prompt).length);
  const [tab, setTab] = useState<Tab>("prompt");
  const [comparing, setComparing] = useState(false);
  const node = detail?.node;
  const entityNames = useMemo(() => {
    const entities = detail?.state?.world_state.entities ?? {};
    return Object.fromEntries(Object.entries(entities).map(([id, e]) => [id, String(e.name ?? id)]));
  }, [detail]);

  const tabButton = (id: Tab, label: string) => (
    <button
      type="button"
      role="tab"
      aria-selected={tab === id}
      onClick={() => setTab(id)}
      className={`whitespace-nowrap px-2 py-2 text-sm ${tab === id ? "border-b-2 border-accent font-medium" : "text-muted"}`}
    >
      {label}
    </button>
  );

  return (
    <div data-testid="xray-panel" data-active-node={node?.node_id ?? ""} className="flex min-h-0 flex-1 flex-col">
      <header className="shrink-0 border-b border-line px-3 pt-3">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-xs font-semibold uppercase tracking-wide text-muted">Inspecteur X-Ray</h2>
          <button
            type="button"
            disabled={!node || !detail?.state}
            onClick={() => setComparing(true)}
            className="rounded border border-line px-2 py-0.5 text-xs disabled:opacity-40"
          >
            Comparer…
          </button>
        </div>
        <p className="mt-1 font-mono text-xs">
          {node ? `${nodeLabel(node)} · ${node.node_id.slice(0, 8)} · ${node.sidecar_status}` : "Aucun nœud actif."}
        </p>
        <div role="tablist" className="mt-2 flex">
          {tabButton("prompt", "Prompt")}
          {tabButton("state", "World State")}
          {tabButton("memory", "Mémoire")}
          {tabButton("pins", `Méta-Pins (${pinCount})`)}
          {tabButton("modules", "Modules")}
        </div>
      </header>
      <div role="tabpanel" className="flex min-h-0 flex-1 flex-col overflow-y-auto">
        {tab === "modules" ? (
          <ModuleControlPanel />
        ) : tab === "pins" ? (
          <MetaPinsPanel />
        ) : !node ? null : tab === "prompt" ? (
          <PromptViewer prompt={node.xray_metadata.prompt} />
        ) : tab === "memory" ? (
          <EpistemicMemoryPanel node={node} state={detail.state} memory={detail.memory} />
        ) : (
          <>
            <SidecarSummary node={node} state={detail.state} />
            {detail.state && (
              // `key` : l'éditeur repart de l'état du nœud actif à chaque changement de nœud.
              <StateEditor key={node.node_id} state={detail.state} onSave={saveStateOverride} />
            )}
          </>
        )}
      </div>
      {comparing && node && (
        <BranchDiffModal baseNodeId={node.node_id} nodes={tree} entityNames={entityNames} onClose={() => setComparing(false)} />
      )}
    </div>
  );
}
