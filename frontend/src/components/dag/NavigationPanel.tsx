import { useState } from "react";
import type { DagNode } from "../../api/types";
import { useSession } from "../../store/sessionStore";
import { nodeLabel, nodeSummary } from "../../utils/nodes";

// M1 : navigation par lignée + suites directes. La vue arborescente complète arrive avec DAG-01 (M2).

function NodeItem({ node, active, onSelect }: { node: DagNode; active: boolean; onSelect: () => void }) {
  return (
    <li>
      <button
        type="button"
        data-testid={`nav-node-${node.node_id}`}
        aria-current={active ? "true" : undefined}
        onClick={onSelect}
        className={`w-full rounded-md border px-3 py-2 text-left transition-colors ${
          active ? "border-accent bg-accent-soft" : "border-transparent hover:border-line hover:bg-panel"
        }`}
      >
        <span className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-wide text-muted">
          {nodeLabel(node)}
          {node.sidecar_status !== "committed" && (
            <span className="rounded bg-danger-soft px-1 text-danger normal-case">{node.sidecar_status}</span>
          )}
        </span>
        <span className="mt-0.5 block text-sm leading-snug">{nodeSummary(node)}</span>
      </button>
    </li>
  );
}

export function NavigationPanel() {
  const sessions = useSession((s) => s.sessions);
  const sessionId = useSession((s) => s.sessionId);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const lineage = useSession((s) => s.lineage);
  const children = useSession((s) => s.children);
  const openSession = useSession((s) => s.openSession);
  const createSession = useSession((s) => s.createSession);
  const selectNode = useSession((s) => s.selectNode);
  const [title, setTitle] = useState("");

  return (
    <div data-testid="nav-panel" data-active-node={activeNodeId ?? ""} className="flex min-h-0 flex-1 flex-col">
      <header className="shrink-0 space-y-2 border-b border-line p-3">
        <label className="block text-xs font-medium text-muted" htmlFor="session-select">
          Session
        </label>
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
          <button type="submit" className="rounded-md bg-accent px-3 text-sm font-medium text-white">
            Créer
          </button>
        </form>
      </header>

      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-3">
        <section>
          <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Lignée active</h2>
          {lineage.length === 0 ? (
            <p className="text-sm text-muted">Ouvrez ou créez une session.</p>
          ) : (
            <ol className="space-y-1">
              {lineage.map((node) => (
                <NodeItem
                  key={node.node_id}
                  node={node}
                  active={node.node_id === activeNodeId}
                  onSelect={() => void selectNode(node.node_id)}
                />
              ))}
            </ol>
          )}
        </section>
        {children.length > 0 && (
          <section>
            <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">
              Suites existantes ({children.length})
            </h2>
            <ul className="space-y-1">
              {children.map((node) => (
                <NodeItem key={node.node_id} node={node} active={false} onSelect={() => void selectNode(node.node_id)} />
              ))}
            </ul>
          </section>
        )}
      </div>
    </div>
  );
}
