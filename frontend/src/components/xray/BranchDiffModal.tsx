import { useEffect, useState } from "react";
import { api } from "../../api/client";
import type { DiffChange, NodeDiff, TreeNode } from "../../api/types";

interface BranchDiffModalProps {
  baseNodeId: string;
  /** Nœuds candidats à la comparaison (projection de l'arbre). */
  nodes: TreeNode[];
  /** entity_id -> nom, pour des chemins lisibles. */
  entityNames: Record<string, string>;
  onClose: () => void;
}

function formatPath(path: DiffChange["path"], names: Record<string, string>): string {
  return path.map((segment, i) => (path[i - 1] === "entities" && names[String(segment)]) || String(segment)).join(" › ");
}

const show = (value: unknown) => JSON.stringify(value);

function ChangeRow({ change, names }: { change: DiffChange; names: Record<string, string> }) {
  return (
    <li data-testid="diff-change" data-op={change.op} className="rounded border border-line bg-panel px-2 py-1 font-mono text-xs">
      <p className="mb-1 text-muted">{formatPath(change.path, names)}</p>
      {change.op !== "added" && <p className="rounded bg-danger-soft px-1 text-danger">- {show(change.before)}</p>}
      {change.op !== "removed" && <p className="rounded bg-accent-soft px-1 text-ok">+ {show(change.after)}</p>}
    </li>
  );
}

/** Comparateur de branches (State Diff — DAG-04) : World State effectif et agendas de deux nœuds. */
export function BranchDiffModal({ baseNodeId, nodes, entityNames, onClose }: BranchDiffModalProps) {
  const [target, setTarget] = useState("");
  const [diff, setDiff] = useState<NodeDiff | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  useEffect(() => {
    if (!target) return;
    let stale = false;
    setDiff(null);
    setError(null);
    api
      .diffNodes(baseNodeId, target)
      .then((result) => !stale && setDiff(result))
      .catch((e) => !stale && setError(e instanceof Error ? e.message : String(e)));
    return () => {
      stale = true;
    };
  }, [baseNodeId, target]);

  const candidates = nodes.filter((n) => n.node_id !== baseNodeId);
  const sections: [string, DiffChange[]][] = diff ? [["World State", diff.world_state], ["Agendas PNJ", diff.npc_agendas]] : [];

  return (
    <div className="fixed inset-0 z-20 flex items-center justify-center ui-backdrop p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Comparateur de branches"
        onClick={(e) => e.stopPropagation()}
        className="ui-dialog flex max-h-[85vh] w-full max-w-2xl flex-col overflow-hidden rounded-lg border border-line bg-canvas shadow-xl"
      >
        <header className="flex items-center justify-between border-b border-line px-4 py-3">
          <h2 className="text-sm font-semibold">Comparateur de branches (State Diff)</h2>
          <button type="button" aria-label="Fermer" onClick={onClose} className="rounded border border-line px-2 text-sm">
            ×
          </button>
        </header>
        <div className="space-y-3 overflow-y-auto p-4">
          <label className="block text-xs text-muted" htmlFor="diff-target">
            Comparer le nœud actif ({baseNodeId.slice(0, 8)}) avec :
          </label>
          <select
            id="diff-target"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            className="w-full rounded-md border border-line bg-panel px-2 py-1.5 text-sm"
          >
            <option value="">Choisir un nœud…</option>
            {candidates.map((n) => (
              <option key={n.node_id} value={n.node_id}>
                {n.branch_label ? `[${n.branch_label}] ` : ""}
                {n.excerpt || (n.parent_id ? n.node_type : "Origine")} · {n.node_id.slice(0, 8)}
              </option>
            ))}
          </select>
          {error && (
            <p role="alert" className="rounded bg-danger-soft px-2 py-1 text-xs text-danger">
              {error}
            </p>
          )}
          {diff && (
            <>
              <p data-testid="diff-summary" className="text-xs text-muted">
                {diff.summary.changed} modification(s) · {diff.summary.added} ajout(s) · {diff.summary.removed} suppression(s)
                {diff.common_ancestor_id && ` · ancêtre commun ${diff.common_ancestor_id.slice(0, 8)}`}
              </p>
              {sections.map(([title, changes]) => (
                <section key={title}>
                  <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">{title}</h3>
                  {changes.length === 0 ? (
                    <p className="text-xs text-muted">Identique.</p>
                  ) : (
                    <ul className="space-y-1">
                      {changes.map((change) => (
                        <ChangeRow key={change.path.join("\u0000")} change={change} names={entityNames} />
                      ))}
                    </ul>
                  )}
                </section>
              ))}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
