import { useMemo, useState } from "react";
import { api, ApiError } from "../../api/client";
import type { EntityForgeResult, ForgedPackage } from "../../api/types";
import { useSession } from "../../store/sessionStore";

interface ForgeIssue {
  key: string;
  message: string;
}

function issuesOf(error: unknown): ForgeIssue[] {
  const detail = error instanceof ApiError
    ? (error.body as { detail?: { code?: string; message?: string; errors?: ForgeIssue[] } } | null)?.detail
    : undefined;
  if (detail?.errors?.length) return detail.errors;
  return [{ key: detail?.code ?? "erreur", message: detail?.message ?? String(error) }];
}

function parsePackage(text: string): ForgedPackage | null {
  try {
    const value = JSON.parse(text) as ForgedPackage;
    return value && Array.isArray(value.entities) ? value : null;
  } catch {
    return null;
  }
}

/**
 * Forgeur d'entités interne (EXT-02) : pitch → Architecte (slot 0) → Critic de forge (Pydantic, 1 réparation).
 * Le pack est prévisualisé et éditable (JSON) avant d'être injecté en un clic dans la scène, depuis le nœud actif :
 * le backend le revalide, crée les entités et les introduit dans un seul nœud `state_override`.
 */
export function EntityForgePanel() {
  const sessionId = useSession((s) => s.sessionId);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const selectNode = useSession((s) => s.selectNode);
  const [pitch, setPitch] = useState("");
  const [count, setCount] = useState(2);
  const [tone, setTone] = useState("");
  const [busy, setBusy] = useState<"forge" | "apply" | null>(null);
  const [result, setResult] = useState<EntityForgeResult | null>(null);
  const [draft, setDraft] = useState("");
  const [issues, setIssues] = useState<ForgeIssue[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const preview = useMemo(() => parsePackage(draft), [draft]);

  const forge = async () => {
    setBusy("forge");
    setIssues([]);
    setMessage(null);
    try {
      const forged = await api.forgeEntities({ session_id: sessionId, pitch: pitch.trim(), num_npcs: count, tone: tone.trim() });
      setResult(forged);
      setDraft(JSON.stringify(forged.package, null, 2));
    } catch (e) {
      setIssues(issuesOf(e));
    } finally {
      setBusy(null);
    }
  };

  const inject = async () => {
    if (!sessionId || !preview) return;
    setBusy("apply");
    setIssues([]);
    try {
      const applied = await api.forgeEntities({ session_id: sessionId, package: preview, apply_immediately: true,
                                                node_id: activeNodeId });
      const names = applied.applied?.entities.map((e) => e.name).join(", ") ?? "";
      setMessage(`Entités injectées dans la scène : ${names}.`);
      if (applied.applied) await selectNode(applied.applied.node.node_id, { refreshTree: true });
    } catch (e) {
      setIssues(issuesOf(e));
    } finally {
      setBusy(null);
    }
  };

  const repaired = result?.attempts.some((a) => a.pass === "repair");
  return (
    <div data-testid="entity-forge" className="space-y-3">
      <label className="block space-y-1 text-xs font-medium">
        Pitch du scénario
        <textarea
          aria-label="Pitch"
          rows={3}
          value={pitch}
          onChange={(e) => setPitch(e.target.value)}
          placeholder="Ex. : un port pluvieux où une contrebandière veut empoisonner le marchand qui la fait chanter."
          className="w-full rounded-md border border-line bg-panel px-2 py-1 text-sm"
        />
      </label>
      <div className="flex flex-wrap items-end gap-3 text-xs">
        <label className="space-y-1 font-medium">
          <span className="block">Nombre de PNJ</span>
          <input type="number" aria-label="Nombre de PNJ" min={1} max={5} value={count}
                 onChange={(e) => setCount(Math.min(5, Math.max(1, Number(e.target.value) || 1)))}
                 className="w-16 rounded-md border border-line bg-panel px-2 py-1" />
        </label>
        <label className="min-w-0 flex-1 space-y-1 font-medium">
          <span className="block">Ton</span>
          <input aria-label="Ton" value={tone} onChange={(e) => setTone(e.target.value)} placeholder="noir, intrigue"
                 className="w-full rounded-md border border-line bg-panel px-2 py-1" />
        </label>
        <button
          type="button"
          disabled={!pitch.trim() || busy !== null}
          onClick={() => void forge()}
          className="rounded bg-accent px-3 py-1 text-sm font-medium text-on-accent disabled:opacity-40"
        >
          {busy === "forge" ? "Forge en cours…" : "Forger"}
        </button>
      </div>
      {busy === "forge" && (
        <p role="status" className="animate-pulse text-xs text-muted">Architecte puis Critic de forge (slot 0)…</p>
      )}
      {result && (
        <section data-testid="forge-preview" className="space-y-2">
          <p className="text-xs text-ok">
            {repaired ? "Pack réparé automatiquement puis validé par le Critic de forge." : "Pack validé par le Critic de forge."}
          </p>
          {preview ? (
            <ul className="grid gap-2 sm:grid-cols-2">
              {preview.entities.map((npc, i) => (
                <li key={`${npc.name}-${i}`} data-testid="forge-npc" className="ui-card space-y-1 rounded-md border border-line bg-panel p-2 text-xs">
                  <p className="font-semibold">{npc.name}</p>
                  <p className="text-muted">{(npc.traits ?? []).join(" · ")}</p>
                  {(npc.hidden_agendas ?? []).map((a) => (
                    <p key={a.id} className="text-[11px]">▸ {a.objective} <span className="text-muted">(seuil {a.threshold})</span></p>
                  ))}
                </li>
              ))}
            </ul>
          ) : (
            <p role="alert" className="text-xs text-danger">JSON invalide : corrigez le pack avant injection.</p>
          )}
          {preview?.opening_scene && <p className="rounded-md bg-accent-soft px-2 py-1 text-xs italic">{preview.opening_scene}</p>}
          <label className="block space-y-1 text-xs font-medium">
            Pack forgé (JSON éditable)
            <textarea
              aria-label="Pack forgé (JSON éditable)"
              rows={10}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              className="w-full rounded-md border border-line bg-panel px-2 py-1 font-mono text-[11px]"
            />
          </label>
          <button
            type="button"
            disabled={!preview || !activeNodeId || busy !== null}
            onClick={() => void inject()}
            className="rounded bg-accent px-3 py-1 text-sm font-medium text-on-accent disabled:opacity-40"
          >
            Injecter dans la scène (nœud actif)
          </button>
        </section>
      )}
      {issues.length > 0 && (
        <ul role="alert" className="space-y-0.5 rounded-md bg-danger-soft px-3 py-2 text-xs text-danger">
          {issues.map((e) => (
            <li key={e.key + e.message}>
              <code className="font-mono">{e.key}</code> : {e.message}
            </li>
          ))}
        </ul>
      )}
      {message && <p role="status" className="rounded-md bg-accent-soft px-3 py-2 text-xs text-accent">{message}</p>}
    </div>
  );
}
