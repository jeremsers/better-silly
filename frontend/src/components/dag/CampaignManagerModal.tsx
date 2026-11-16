import { useState } from "react";
import { ApiError, api } from "../../api/client";
import type { CampaignImport } from "../../api/types";
import { useSession } from "../../store/sessionStore";

function message(error: unknown): string {
  if (error instanceof ApiError) {
    const detail = (error.body as { detail?: { code?: string; message?: string } } | null)?.detail;
    if (detail?.message) return `${detail.code ? `${detail.code} — ` : ""}${detail.message}`;
    return `HTTP ${error.status}`;
  }
  return error instanceof Error ? error.message : String(error);
}

function size(bytes: number): string {
  return bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} Mo` : `${Math.max(1, Math.round(bytes / 1024))} Ko`;
}

/**
 * Gestionnaire de sauvegardes (MVP-02) : export de la session courante en archive `.zip` portable
 * (SQLite isolé + souvenirs LanceDB + assets) et import validé d'une archive, avec réallocation des identifiants.
 */
export function CampaignManagerModal({ onClose }: { onClose: () => void }) {
  const sessionId = useSession((s) => s.sessionId);
  const sessions = useSession((s) => s.sessions);
  const addImportedSession = useSession((s) => s.addImportedSession);
  const current = sessions.find((s) => s.id === sessionId) ?? null;
  const [exporting, setExporting] = useState(false);
  const [exported, setExported] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [importing, setImporting] = useState(false);
  const [imported, setImported] = useState<CampaignImport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const exportCampaign = async () => {
    if (!sessionId) return;
    setExporting(true);
    setError(null);
    setExported(null);
    try {
      const { blob, filename } = await api.exportSession(sessionId);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setExported(`${filename} (${size(blob.size)})`);
    } catch (e) {
      setError(message(e));
    } finally {
      setExporting(false);
    }
  };

  const importCampaign = async () => {
    if (!file) return;
    setImporting(true);
    setError(null);
    setImported(null);
    try {
      const result = await api.importSession(file);
      setImported(result);
      await addImportedSession(result.session);
    } catch (e) {
      setError(message(e));
    } finally {
      setImporting(false);
    }
  };

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="campaign-title"
         className="fixed inset-0 z-40 flex items-center justify-center ui-backdrop p-4">
      <div className="ui-dialog w-full max-w-lg space-y-4 rounded-lg border border-line bg-panel p-4 text-sm shadow-xl">
        <header className="flex items-center justify-between">
          <h2 id="campaign-title" className="font-semibold">Gestionnaire de campagnes</h2>
          <button type="button" aria-label="Fermer" onClick={onClose} className="rounded px-2 text-muted hover:text-ink">✕</button>
        </header>

        <section className="space-y-2">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Exporter</h3>
          <p className="text-xs text-muted">
            Archive portable : graphe complet (nœuds, branches, états), entités et sprites, méta-pins, souvenirs RAG et
            décors.
          </p>
          <button type="button" disabled={!sessionId || exporting} onClick={() => void exportCampaign()}
                  className="rounded border border-line px-3 py-1 disabled:opacity-40">
            {exporting ? "Export…" : current ? `Exporter « ${current.title} » (.zip)` : "Aucune session ouverte"}
          </button>
          {exported && <p role="status" className="text-xs text-muted">Archive téléchargée : {exported}</p>}
        </section>

        <section className="space-y-2">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Importer</h3>
          <input type="file" accept=".zip,application/zip" aria-label="Archive de campagne"
                 onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="block w-full text-xs" />
          <button type="button" disabled={!file || importing} onClick={() => void importCampaign()}
                  className="rounded border border-line px-3 py-1 disabled:opacity-40">
            {importing ? "Vérification et import…" : "Importer"}
          </button>
          {imported && (
            <div data-testid="campaign-imported" className="rounded border border-line p-2 text-xs">
              <p className="font-medium">Session « {imported.session.title} » importée et ouverte.</p>
              {imported.renamed_from && <p className="text-muted">Titre déjà utilisé : « {imported.renamed_from} » renommée.</p>}
              <p className="text-muted">
                {imported.counts.nodes} nœuds · {imported.counts.entities} entités · {imported.counts.meta_pins} méta-pins ·{" "}
                {imported.counts.memories} souvenirs · {imported.counts.assets} assets
              </p>
            </div>
          )}
        </section>

        {error && <p role="alert" className="text-xs text-danger">{error}</p>}
      </div>
    </div>
  );
}
