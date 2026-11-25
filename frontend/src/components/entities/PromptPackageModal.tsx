import { useState } from "react";
import { api, ApiError } from "../../api/client";
import { useSession } from "../../store/sessionStore";
import { EntityForgePanel } from "./EntityForgePanel";

type Tab = "export" | "import";
type View = "forge" | "handoff";

interface ImportError {
  key: string;
  message: string;
}

/**
 * Forge d'entités (EXT-02, onglet par défaut) et Hand-off SOTA (MOD-A2) : export d'un Prompt-Package autonome,
 * import validé de la réponse de l'agent externe.
 */
export function PromptPackageModal({ onClose }: { onClose: () => void }) {
  const sessionId = useSession((s) => s.sessionId);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const selectNode = useSession((s) => s.selectNode);
  const [view, setView] = useState<View>("forge");
  const [tab, setTab] = useState<Tab>("export");
  const [seed, setSeed] = useState("");
  const [packageText, setPackageText] = useState("");
  const [copied, setCopied] = useState(false);
  const [response, setResponse] = useState("");
  const [introduce, setIntroduce] = useState(true);
  const [errors, setErrors] = useState<ImportError[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  const generate = async () => {
    if (!sessionId) return;
    const result = await api.exportPromptPackage(sessionId, seed.trim(), activeNodeId);
    setPackageText(result.package_text);
    setCopied(false);
  };

  const copy = async () => {
    await navigator.clipboard.writeText(packageText);
    setCopied(true);
  };

  const importResponse = async () => {
    if (!sessionId) return;
    setErrors([]);
    setMessage(null);
    try {
      const result = await api.importPromptPackage(sessionId, response, {
        introduceAtNodeId: introduce ? activeNodeId : null,
      });
      setMessage(`Entité « ${result.entity.name} » importée${result.node ? " et introduite dans la scène" : ""}.`);
      if (result.node) await selectNode(result.node.node_id, { refreshTree: true });
    } catch (e) {
      const detail =
        e instanceof ApiError
          ? (e.body as { detail?: { code?: string; message?: string; errors?: ImportError[] } } | null)?.detail
          : undefined;
      setErrors(
        detail?.errors?.length
          ? detail.errors
          : [{ key: detail?.code ?? "erreur", message: detail?.message ?? String(e) }],
      );
    }
  };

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

  const viewButton = (id: View, label: string) => (
    <button
      type="button"
      role="tab"
      aria-selected={view === id}
      onClick={() => setView(id)}
      className={`px-3 py-2 text-sm ${view === id ? "border-b-2 border-accent font-medium" : "text-muted"}`}
    >
      {label}
    </button>
  );

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center ui-backdrop p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Hand-off SOTA"
        onClick={(e) => e.stopPropagation()}
        className="ui-dialog flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-lg border border-line bg-canvas shadow-xl"
      >
        <header className="flex items-center justify-between border-b border-line px-4 pt-3">
          <div role="tablist" aria-label="Mode de création" className="flex">
            {viewButton("forge", "Forger avec l'IA (Interne)")}
            {viewButton("handoff", "Import / Export JSON (Hand-off externe)")}
          </div>
          <button type="button" aria-label="Fermer" onClick={onClose} className="mb-2 rounded border border-line px-2 text-sm">
            ×
          </button>
        </header>
        {view === "handoff" && (
          <div role="tablist" aria-label="Hand-off externe" className="flex border-b border-line px-4">
            {tabButton("export", "Exporter un Prompt-Package")}
            {tabButton("import", "Importer la réponse")}
          </div>
        )}
        <div className="space-y-3 overflow-y-auto p-4">
          {view === "forge" ? (
            <EntityForgePanel />
          ) : tab === "export" ? (
            <>
              <label className="block space-y-1 text-xs font-medium">
                Graine du personnage
                <textarea
                  aria-label="Graine"
                  rows={3}
                  value={seed}
                  onChange={(e) => setSeed(e.target.value)}
                  placeholder="Ex. : un capitaine de la garde, intègre en apparence, endetté envers la guilde."
                  className="w-full rounded-md border border-line bg-panel px-2 py-1 text-sm"
                />
              </label>
              <button
                type="button"
                disabled={!seed.trim()}
                onClick={() => void generate()}
                className="rounded bg-accent px-3 py-1 text-sm font-medium text-on-accent disabled:opacity-40"
              >
                Générer le Prompt-Package
              </button>
              {packageText && (
                <>
                  <div className="flex items-center justify-between text-xs text-muted">
                    <span>À copier-coller dans un agent SOTA externe (interface web ou API).</span>
                    <button type="button" onClick={() => void copy()} className="rounded border border-line px-2 py-0.5">
                      {copied ? "Copié ✓" : "Copier"}
                    </button>
                  </div>
                  <pre
                    data-testid="package-text"
                    className="max-h-80 overflow-auto rounded-md border border-line bg-panel p-2 font-mono text-[11px] whitespace-pre-wrap"
                  >
                    {packageText}
                  </pre>
                </>
              )}
            </>
          ) : (
            <>
              <label className="block space-y-1 text-xs font-medium">
                Réponse de l'agent (texte libre et blocs Markdown acceptés)
                <textarea
                  aria-label="Réponse de l'agent"
                  rows={10}
                  value={response}
                  onChange={(e) => setResponse(e.target.value)}
                  className="w-full rounded-md border border-line bg-panel px-2 py-1 font-mono text-xs"
                />
              </label>
              <label className="flex items-center gap-1.5 text-xs">
                <input type="checkbox" checked={introduce} disabled={!activeNodeId} onChange={(e) => setIntroduce(e.target.checked)} />
                Introduire dans la scène depuis le nœud actif
              </label>
              <button
                type="button"
                disabled={!response.trim()}
                onClick={() => void importResponse()}
                className="rounded bg-accent px-3 py-1 text-sm font-medium text-on-accent disabled:opacity-40"
              >
                Valider et importer
              </button>
              {errors.length > 0 && (
                <ul role="alert" className="space-y-0.5 rounded-md bg-danger-soft px-3 py-2 text-xs text-danger">
                  {errors.map((e) => (
                    <li key={e.key + e.message}>
                      <code className="font-mono">{e.key}</code> : {e.message}
                    </li>
                  ))}
                </ul>
              )}
              {message && (
                <p role="status" className="rounded-md bg-accent-soft px-3 py-2 text-xs text-accent">
                  {message}
                </p>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
