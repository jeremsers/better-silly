import type { DagNode, NodeState } from "../../api/types";

/** Observabilité du Sidecar (MOD-E1) : statut, erreur, patch appliqué, consigne du Directeur de Tension. */
export function SidecarSummary({ node, state }: { node: DagNode; state: NodeState | null }) {
  if (node.sidecar_status === "pending") {
    return (
      <p data-testid="sidecar-summary" role="status" className="mx-3 mt-3 animate-pulse rounded bg-accent-soft px-2 py-1 text-xs text-accent">
        Sidecar en cours : mise à jour du World State (Slot 1)…
      </p>
    );
  }
  const meta = state?.sidecar_metadata;
  if (!meta?.mode) return null;
  const patch = meta.world_updater?.patch;
  const directive = meta.pacing?.directive;
  return (
    <section data-testid="sidecar-summary" className="mx-3 mt-3 space-y-1 rounded-md border border-line bg-panel px-2 py-1.5 text-xs">
      <p className="font-medium">
        Sidecar :{" "}
        {meta.mode === "carry_over" ? "état reporté (World Updater désactivé)" : meta.status === "failed" ? (
          <span className="text-danger">échec — état T-1 cloné</span>
        ) : (
          <span className="text-ok">état mis à jour</span>
        )}
        {meta.duration_ms !== undefined && <span className="text-muted"> · {meta.duration_ms} ms</span>}
      </p>
      {meta.error && (
        <p className="text-danger">
          {meta.error.code} : {meta.error.message}
        </p>
      )}
      {patch && Object.keys(patch).length > 0 && (
        <details>
          <summary className="cursor-pointer text-muted">Patch RFC 7396 appliqué</summary>
          <pre className="mt-1 overflow-auto font-mono text-[11px]">{JSON.stringify(patch, null, 2)}</pre>
        </details>
      )}
      {directive && <p className="text-muted">Directeur de Tension → tour suivant : « {directive} »</p>}
    </section>
  );
}
