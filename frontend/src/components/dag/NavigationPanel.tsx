import { useMemo, useState } from "react";
import type { DagNode, TreeNode } from "../../api/types";
import { useSession } from "../../store/sessionStore";
import { excerpt, nodeLabel, nodeSummary } from "../../utils/nodes";
import { EntityEditorModal } from "../entities/EntityEditorModal";
import { PromptPackageModal } from "../entities/PromptPackageModal";
import { CampaignManagerModal } from "./CampaignManagerModal";
import { DagTreeView } from "./DagTreeView";

function toTreeNode(node: DagNode): TreeNode {
  return {
    node_id: node.node_id,
    parent_id: node.parent_id,
    node_type: node.node_type,
    branch_label: node.branch_label,
    sidecar_status: node.sidecar_status,
    created_at: node.created_at,
    excerpt: excerpt(node.assistant_output || node.user_raw_input || ""),
    actions_locked: node.sidecar_status === "pending",
  };
}

/** Arbre affiché = projection `/tree` ∪ nœuds déjà chargés (lignée, suites) : jamais vide pendant un chargement. */
function mergeNodes(tree: TreeNode[], lineage: DagNode[], children: DagNode[]): TreeNode[] {
  const merged = new Map(tree.map((n) => [n.node_id, n]));
  for (const node of [...lineage, ...children]) merged.set(node.node_id, toTreeNode(node));
  return [...merged.values()];
}

export function NavigationPanel() {
  const sessions = useSession((s) => s.sessions);
  const sessionId = useSession((s) => s.sessionId);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const lineage = useSession((s) => s.lineage);
  const children = useSession((s) => s.children);
  const tree = useSession((s) => s.tree);
  const openSession = useSession((s) => s.openSession);
  const createSession = useSession((s) => s.createSession);
  const selectNode = useSession((s) => s.selectNode);
  const [title, setTitle] = useState("");
  const [editingEntities, setEditingEntities] = useState(false);
  const [handoff, setHandoff] = useState(false);
  const [campaigns, setCampaigns] = useState(false);

  const nodes = useMemo(() => mergeNodes(tree, lineage, children), [tree, lineage, children]);
  const lineageIds = useMemo(() => new Set(lineage.map((n) => n.node_id)), [lineage]);
  const active = lineage.at(-1);
  const locked = active?.sidecar_status === "pending";

  return (
    <div data-testid="nav-panel" data-active-node={activeNodeId ?? ""} className="flex min-h-0 flex-1 flex-col">
      <header className="shrink-0 space-y-2 border-b border-line p-3">
        <div className="flex items-center justify-between">
          <label className="block text-xs font-medium text-muted" htmlFor="session-select">
            Session
          </label>
          <span className="flex gap-1">
            <button
              type="button"
              disabled={!sessionId}
              onClick={() => setEditingEntities(true)}
              className="rounded border border-line px-2 py-0.5 text-xs disabled:opacity-40"
            >
              Entités
            </button>
            <button
              type="button"
              disabled={!sessionId}
              onClick={() => setHandoff(true)}
              title="Exporter un Prompt-Package vers un agent SOTA externe et réimporter sa réponse"
              className="rounded border border-line px-2 py-0.5 text-xs disabled:opacity-40"
            >
              Hand-off
            </button>
            <button
              type="button"
              onClick={() => setCampaigns(true)}
              title="Exporter / importer une campagne complète (.zip)"
              className="rounded border border-line px-2 py-0.5 text-xs"
            >
              💾 Campagnes
            </button>
          </span>
        </div>
        <select
          id="session-select"
          value={sessionId ?? ""}
          onChange={(e) => {
            const session = sessions.find((s) => s.id === e.target.value);
            if (session) void openSession(session);
          }}
          className="w-full rounded-md border border-line bg-panel px-2 py-1.5 text-sm"
        >
          <option value="" disabled>
            {sessions.length ? "Choisir une session…" : "Aucune session"}
          </option>
          {sessions.map((s) => (
            <option key={s.id} value={s.id}>
              {s.title}
            </option>
          ))}
        </select>
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (title.trim()) void createSession(title.trim()).then(() => setTitle(""));
          }}
        >
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Nouvelle session"
            aria-label="Titre de la nouvelle session"
            className="min-w-0 flex-1 rounded-md border border-line bg-panel px-2 py-1.5 text-sm"
          />
          <button type="submit" className="rounded-md bg-accent px-3 text-sm font-medium text-on-accent">
            Créer
          </button>
        </form>
      </header>

      {nodes.length === 0 ? (
        <p className="p-3 text-sm text-muted">Ouvrez ou créez une session.</p>
      ) : (
        <DagTreeView nodes={nodes} activeNodeId={activeNodeId} lineageIds={lineageIds} onSelect={(id) => void selectNode(id)} />
      )}

      {editingEntities && <EntityEditorModal onClose={() => setEditingEntities(false)} />}
      {handoff && <PromptPackageModal onClose={() => setHandoff(false)} />}

      {active && (
        <section data-testid="active-node-card" className="shrink-0 space-y-2 border-t border-line p-3">
          <p className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-wide text-muted">
            {nodeLabel(active)}
            {active.branch_label && <span className="rounded bg-accent-soft px-1 normal-case text-accent">{active.branch_label}</span>}
          </p>
          <p className="text-sm leading-snug">{nodeSummary(active)}</p>
          {locked && (
            <p data-testid="actions-lock" role="status" className="rounded bg-danger-soft px-2 py-1 text-xs text-danger">
              🔒 Sidecar en cours d'écriture : Fork et Multi-Roll verrouillés.
            </p>
          )}
        </section>
      )}
      {campaigns && <CampaignManagerModal onClose={() => setCampaigns(false)} />}
    </div>
  );
}
