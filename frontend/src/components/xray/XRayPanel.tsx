import { useState } from "react";
import { useSession } from "../../store/sessionStore";
import { nodeLabel } from "../../utils/nodes";
import { PromptViewer } from "./PromptViewer";
import { StateEditor } from "./StateEditor";

type Tab = "prompt" | "state";

export function XRayPanel() {
  const detail = useSession((s) => s.detail);
  const saveStateOverride = useSession((s) => s.saveStateOverride);
  const [tab, setTab] = useState<Tab>("prompt");
  const node = detail?.node;

  const tabButton = (id: Tab, label: string) => (
    <button
      type="button"
      role="tab"
      aria-selected={tab === id}
      onClick={() => setTab(id)}
      className={`px-3 py-2 text-sm ${tab === id ? "border-b-2 border-accent font-medium" : "text-muted"}`}
    >
      {label}
    </button>
  );

  return (
    <div data-testid="xray-panel" data-active-node={node?.node_id ?? ""} className="flex min-h-0 flex-1 flex-col">
      <header className="shrink-0 border-b border-line px-3 pt-3">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-muted">Inspecteur X-Ray</h2>
        <p className="mt-1 font-mono text-xs">
          {node ? `${nodeLabel(node)} · ${node.node_id.slice(0, 8)} · ${node.sidecar_status}` : "Aucun nœud actif."}
        </p>
        <div role="tablist" className="mt-2 flex">
          {tabButton("prompt", "Prompt")}
          {tabButton("state", "World State")}
        </div>
      </header>
      <div role="tabpanel" className="flex min-h-0 flex-1 flex-col overflow-y-auto">
        {!node ? null : tab === "prompt" ? (
          <PromptViewer prompt={node.xray_metadata.prompt} />
        ) : detail.state ? (
          // `key` : l'éditeur repart de l'état du nœud actif à chaque changement de nœud.
          <StateEditor key={node.node_id} state={detail.state} onSave={saveStateOverride} />
        ) : (
          <p className="p-3 text-sm text-muted">État en cours d'écriture par le Sidecar (pending).</p>
        )}
      </div>
    </div>
  );
}
