import { useMemo, useState } from "react";
import { api } from "../api/client";
import type { CognitiveEntityView, SituatedForgeResponse } from "../api/types";
import { useSession } from "../store/sessionStore";
import { VnModal } from "./vn/VnOverlays";

interface LocationSeedSummary {
  alias: string;
  territory_name?: string;
  location_type?: string;
  time_cycle?: string;
}

/**
 * UI-02.2 — Registre Civilisationnel (`civilization_registry`) & Bouton *Forge* Situé.
 * - Filtre les PNJ actifs/dormants par faction et statut, avec bouton « Invoquer / Matérialiser » (`LAZY-01.3`).
 * - Expose l'alias déterministe courant (`loc_<territoire>_<type>_<cycle>_<seed>`) avec clic manuel *Forge*
 *   (aucune régénération ComfyUI automatique lors d'un simple changement de scène).
 */
export function CivilizationRegistryPanel({ onClose }: { onClose: () => void }) {
  const sessionId = useSession((s) => s.sessionId);
  const activeNodeId = useSession((s) => s.activeNodeId);
  const worldState = useSession((s) => s.detail?.state?.world_state ?? null);
  const openSession = useSession((s) => s.openSession);
  const selectNode = useSession((s) => s.selectNode);
  const currentSession = useSession((s) => s.sessions.find((x) => x.id === s.sessionId) ?? null);

  const [statusFilter, setStatusFilter] = useState<"all" | "active" | "dormant">("all");
  const [factionFilter, setFactionFilter] = useState<string>("all");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [forgeResult, setForgeResult] = useState<SituatedForgeResponse | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const registry = useMemo<CognitiveEntityView[]>(() => {
    const raw = (worldState?.civilization_registry as CognitiveEntityView[] | undefined) ?? [];
    const opening = (worldState?.opening_entities as CognitiveEntityView[] | undefined) ?? [];
    const seen = new Set<string>();
    const merged: CognitiveEntityView[] = [];
    for (const item of [...opening, ...raw]) {
      if (item && item.entity_id && !seen.has(item.entity_id)) {
        seen.add(item.entity_id);
        merged.push(item);
      }
    }
    return merged;
  }, [worldState]);

  const locationSeeds = useMemo<LocationSeedSummary[]>(() => {
    return ((worldState?.location_seeds as LocationSeedSummary[] | undefined) ?? []).slice(0, 8);
  }, [worldState]);

  const factions = useMemo(() => Array.from(new Set(registry.map((e) => e.faction))).sort(), [registry]);

  const filtered = useMemo(() => {
    return registry.filter((e) => {
      if (statusFilter === "active" && !e.is_materialized) return false;
      if (statusFilter === "dormant" && e.is_materialized) return false;
      if (factionFilter !== "all" && e.faction !== factionFilter) return false;
      return true;
    });
  }, [registry, statusFilter, factionFilter]);

  const handleMaterialize = async (entity: CognitiveEntityView) => {
    if (!sessionId) return;
    setBusyId(entity.entity_id);
    setNotice(null);
    try {
      const res = await api.materializeNpc(sessionId, {
        entity_id: entity.entity_id,
        parent_node_id: activeNodeId,
      });
      setNotice(`${res.entity.name} matérialisé en ${res.elapsed_ms.toFixed(1)} ms sur le nœud courant (P53).`);
      if (currentSession) await openSession(currentSession);
      if (res.node_id) await selectNode(res.node_id);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Échec de la matérialisation.");
    } finally {
      setBusyId(null);
    }
  };

  const handleSituatedForge = async (alias: string) => {
    if (!sessionId) return;
    setBusyId(alias);
    setNotice(null);
    try {
      const res = await api.resolveSituatedForge(sessionId, {
        alias,
        node_id: activeNodeId,
        active_npcs: registry.filter((e) => e.is_materialized).map((e) => e.name),
      });
      setForgeResult(res);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Échec de la résolution Forge.");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <VnModal title="Registre Civilisationnel & Forge Située" testId="civilization-registry-modal" onClose={onClose} width="max-w-3xl">
      <div className="space-y-4 p-4 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Filtrer par statut"
            data-testid="registry-status-filter"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as "all" | "active" | "dormant")}
            className="rounded border border-line bg-input px-2 py-1"
          >
            <option value="all">Tous ({registry.length})</option>
            <option value="active">Actifs ({registry.filter((e) => e.is_materialized).length})</option>
            <option value="dormant">Dormants ({registry.filter((e) => !e.is_materialized).length})</option>
          </select>

          <select
            aria-label="Filtrer par faction"
            data-testid="registry-faction-filter"
            value={factionFilter}
            onChange={(e) => setFactionFilter(e.target.value)}
            className="rounded border border-line bg-input px-2 py-1"
          >
            <option value="all">Toutes les factions</option>
            {factions.map((f) => (
              <option key={f} value={f}>{f}</option>
            ))}
          </select>
        </div>

        {notice && (
          <p data-testid="registry-notice" role="status" className="rounded border border-line bg-panel px-2.5 py-1.5 text-muted">
            {notice}
          </p>
        )}

        {filtered.length === 0 ? (
          <p className="text-muted">Aucun PNJ dans le registre civilisationnel (lancez d'abord la Genèse).</p>
        ) : (
          <ul data-testid="registry-list" className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {filtered.map((npc) => (
              <li key={npc.entity_id} data-testid={`registry-npc-${npc.entity_id}`} className="space-y-1 rounded-md border border-line bg-panel p-2.5">
                <div className="flex items-center justify-between gap-2">
                  <strong className="text-sm">{npc.name}</strong>
                  <span className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${npc.is_materialized ? "bg-accent-soft text-accent" : "border border-line text-muted"}`}>
                    {npc.is_materialized ? "Actif" : "Dormant"}
                  </span>
                </div>
                <p className="text-muted">{npc.faction} · {npc.ecological_role} · {npc.lineage}</p>
                {npc.historical_scars.length > 0 && (
                  <p className="text-[11px] text-muted">Cicatrices : {npc.historical_scars.slice(-2).join(" ; ")}</p>
                )}
                {!npc.is_materialized && (
                  <button
                    type="button"
                    data-testid={`materialize-${npc.entity_id}`}
                    disabled={busyId === npc.entity_id}
                    onClick={() => void handleMaterialize(npc)}
                    className="mt-1 rounded bg-accent px-2.5 py-1 text-[11px] font-medium text-on-accent disabled:opacity-50"
                  >
                    {busyId === npc.entity_id ? "Matérialisation…" : "Invoquer / Matérialiser"}
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}

        {locationSeeds.length > 0 && (
          <section data-testid="situated-forge-section" className="space-y-2 border-t border-line pt-3">
            <h3 className="font-semibold uppercase tracking-wide text-muted">Décors pré-seedés &amp; Actualisation Forge (manuel)</h3>
            <div className="flex flex-wrap gap-2">
              {locationSeeds.map((loc) => (
                <button
                  key={loc.alias}
                  type="button"
                  data-testid={`forge-alias-${loc.alias}`}
                  disabled={busyId === loc.alias}
                  onClick={() => void handleSituatedForge(loc.alias)}
                  className="rounded border border-line bg-panel px-2.5 py-1 font-mono text-[11px] hover:border-accent"
                >
                  ✦ Forge : {loc.alias}
                </button>
              ))}
            </div>
            {forgeResult && (
              <div data-testid="situated-forge-result" className="rounded border border-line bg-panel p-2.5 font-mono text-[11px]">
                <p className="font-semibold text-accent">{forgeResult.alias}</p>
                <p className="mt-1 text-muted">{forgeResult.comfyui_payload.positive_prompt}</p>
              </div>
            )}
          </section>
        )}
      </div>
    </VnModal>
  );
}
