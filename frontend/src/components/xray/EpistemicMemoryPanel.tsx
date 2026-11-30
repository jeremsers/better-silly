import { useState } from "react";
import type { DagNode, MemoryView, NodeState, RagMemory, TurnCognitiveTraceView } from "../../api/types";

/** Marqueur posé par la défragmentation de lignée (COG-03) sur une projection dont la posture a basculé. */
export const ARBITRAGE_TAG = "[Évolution d'Arbitrage]";

/** Clé canonique d'un témoin (miroir de `backend/memory/witnesses.normalize_name`). */
export function normalizeName(name: string): string {
  return name.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/\s+/g, " ").trim();
}

function displayNames(state: NodeState | null): Record<string, string> {
  const entities = state?.world_state.entities ?? {};
  return Object.fromEntries(
    Object.values(entities)
      .map((e) => String(e.name ?? ""))
      .filter(Boolean)
      .map((name) => [normalizeName(name), name]),
  );
}

const nameOf = (key: string, names: Record<string, string>) =>
  names[key] ?? (key === "*" ? "Public" : key.replace(/\b\w/g, (c) => c.toUpperCase()));
const fmt = (value: number | null | undefined) => (typeof value === "number" ? value.toFixed(2) : "—");

function Counter({ label, value, testId }: { label: string; value: number; testId: string }) {
  return (
    <div className="rounded border border-line px-2 py-1 text-center">
      <div data-testid={testId} className="font-mono text-sm">{value}</div>
      <div className="text-[10px] uppercase tracking-wide text-muted">{label}</div>
    </div>
  );
}

function MemoryCard({ memory, names }: { memory: RagMemory; names: Record<string, string> }) {
  const hop1 = memory.hop === 1;
  return (
    <li data-testid="rag-memory" data-node={memory.node_id} className="space-y-1 rounded-md border border-line bg-panel px-2 py-1.5">
      <div className="flex flex-wrap items-center gap-1.5">
        <span
          data-testid="hop-badge"
          className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${hop1 ? "bg-accent-soft text-accent" : "border border-line"}`}
        >
          {hop1 ? "Hop 1 (Wikilink)" : "Hop 0 (Vecteur + BM25)"}
        </span>
        <span className="font-mono text-[11px] text-muted" title="Score hybride · cosinus · lexical">
          S = {fmt(memory.score)} · cos {fmt(memory.cosine)} · lex {fmt(memory.lexical)}
        </span>
        {hop1 && memory.via && <span className="text-[11px] text-muted">via [[{memory.via}]]</span>}
        {memory.cooldown && <span className="text-[10px] text-danger">cooldown</span>}
      </div>
      <p className="text-xs">{memory.summary}</p>
      {memory.wikilinks.length > 0 && (
        <p className="flex flex-wrap gap-1">
          {memory.wikilinks.map((link) => (
            <span key={link} data-testid="wikilink" className="rounded bg-accent-soft px-1 font-mono text-[10px] text-accent">
              [[{link}]]
            </span>
          ))}
        </p>
      )}
      {Object.entries(memory.perspectives).map(([key, note]) => (
        <p key={key} data-testid="perspective" className="border-l-2 border-accent pl-2 text-[11px]">
          <span className="font-medium">[Point de vue de {nameOf(key, names)}]</span>{" "}
          {note.includes(ARBITRAGE_TAG) && (
            <span data-testid="arbitrage-badge" className="mr-1 rounded bg-accent-soft px-1 text-[10px] font-semibold text-accent">
              {ARBITRAGE_TAG}
            </span>
          )}
          <span className="text-muted">{note.replace(ARBITRAGE_TAG, "").trim()}</span>
        </p>
      ))}
    </li>
  );
}

/** Section X-Ray « Mémoire Épistémique & GraphRAG (M8) » : trace RAG du tour, projections, anti-overfitting. */
export function EpistemicMemoryPanel({ node, state, memory }: { node: DagNode; state: NodeState | null; memory?: MemoryView | null }) {
  const trace = memory?.rag_trace ?? node.rag_trace ?? {};
  const names = displayNames(state);
  const memories = trace.memories ?? [];
  const consolidation = memory?.consolidation;
  const merged = consolidation?.merged ?? [];
  const arbitrage = consolidation?.arbitrage ?? [];
  const hasTrace = Object.keys(trace).length > 0;
  const witnesses = memory?.epistemic?.witnesses ?? [];

  return (
    <section data-testid="epistemic-memory" className="mx-3 mt-3 space-y-3 text-xs">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Mémoire Épistémique &amp; GraphRAG (M8)</h3>
      {!hasTrace ? (
        <p className="text-muted">Aucune trace RAG pour ce nœud (racine, override d'état ou mémoire désactivée).</p>
      ) : (
        <>
          <div className="grid grid-cols-3 gap-2">
            <Counter label="Évincés (Bloc 4)" value={trace.evicted_bloc4_count ?? 0} testId="count-evicted" />
            <Counter label="Cooldown P38" value={(trace.cooldown_penalized_ids ?? []).length} testId="count-cooldown" />
            <Counter label="Consolidés" value={trace.defragmented_skipped_count ?? 0} testId="count-defrag" />
          </div>
          <p className="text-muted">
            En scène :{" "}
            {(trace.active_witnesses ?? []).length
              ? (trace.active_witnesses ?? []).map((key) => nameOf(key, names)).join(", ")
              : "personne (aucun filtrage épistémique)"}
            {typeof trace.unwitnessed_count === "number" && trace.unwitnessed_count > 0 && (
              <> · {trace.unwitnessed_count} souvenir(s) cloisonné(s)</>
            )}
            {typeof trace.rejected_count === "number" && trace.rejected_count > 0 && (
              <> · {trace.rejected_count} rejeté(s) par le garde-fou anti-bruit</>
            )}
          </p>
          {memories.length === 0 ? (
            <p data-testid="rag-empty" className="text-muted">Aucun souvenir injecté au Bloc 3 pour ce tour.</p>
          ) : (
            <ol className="space-y-2">
              {memories.map((m) => (
                <MemoryCard key={m.memory_id} memory={m} names={names} />
              ))}
            </ol>
          )}
        </>
      )}
      {(witnesses.length > 0 || merged.length > 0 || arbitrage.length > 0) && (
        <div data-testid="memory-indexed" className="space-y-1 rounded-md border border-line px-2 py-1.5">
          <p className="font-medium">Souvenir indexé à ce nœud</p>
          {witnesses.length > 0 && (
            <p className="text-muted">Témoins : {witnesses.map((key) => nameOf(key, names)).join(", ")}</p>
          )}
          {merged.length > 0 && (
            <p data-testid="defrag-merged">
              Fusion de lignée : {merged.length} souvenir(s) redondant(s) consolidé(s) (cos ≥ 0,85)
            </p>
          )}
          {arbitrage.length > 0 && (
            <p data-testid="defrag-arbitrage">
              <span className="rounded bg-accent-soft px-1 text-[10px] font-semibold text-accent">{ARBITRAGE_TAG}</span>{" "}
              {arbitrage.map((a) => (a.witnesses ?? []).map((key) => nameOf(key, names)).join(", ")).join(" ; ")}
            </p>
          )}
        </div>
      )}
      <GeometricCognitiveXRay trace={node.xray_metadata?.cognitive_trace as TurnCognitiveTraceView | undefined} />
    </section>
  );
}

/** UI-02.3 — Cartographie Géométrique X-Ray (ActiveSubspace K=1/2/3, Intelligence située, Jauge duale). */
export function GeometricCognitiveXRay({ trace }: { trace?: TurnCognitiveTraceView | null }) {
  const [showAxes, setShowAxes] = useState(false);
  if (!trace || !trace.regime || !trace.dual_integral || !trace.binary_gate) return null;

  const k = trace.regime.k;
  const sub = trace.active_subspace ?? [];
  const toGaugeX = (v: number) => Math.round(10 + ((Math.max(-1, Math.min(1, v)) + 1) / 2) * 200);
  const verdictLabel = trace.binary_gate.is_lying
    ? "MENSONGE"
    : trace.binary_gate.internal_verdict
      ? "VALIDÉ"
      : "REFUS";

  // Coordonnées projetées dans le mini-plan SVG (180×110)
  const p0 = sub[0]?.perceived_projection ?? 0;
  const p1 = sub[1]?.perceived_projection ?? 0;
  const p2 = sub[2]?.perceived_projection ?? 0;
  const px = Math.round(90 + p0 * 55 + (k === 3 ? p2 * 18 : 0));
  const py = Math.round(55 - (k >= 2 ? p1 * 38 : 0) - (k === 3 ? p2 * 14 : 0));
  const noiseRadius = Math.max(4, Math.round((trace.regime.noise_sigma ?? 0) * 90));

  return (
    <div data-testid="geometric-cognitive-xray" data-regime-k={k} className="space-y-2.5 rounded-md border border-line bg-panel p-2.5">
      <div className="flex flex-wrap items-center justify-between gap-1">
        <span className="font-semibold uppercase tracking-wide text-muted">Géométrie Cognitive (v2.0.0)</span>
        <span data-testid="xray-regime-badge" className="rounded bg-accent-soft px-1.5 py-0.5 font-mono text-[10px] font-semibold text-accent">
          K={k} · think={trace.regime.thinking_budget} · {verdictLabel}
        </span>
      </div>

      {/* Bandeau Intelligence Située */}
      <div data-testid="xray-intelligence-banner" className="grid grid-cols-3 gap-1.5 text-center font-mono text-[11px]">
        <div className="rounded border border-line px-1.5 py-1">
          <div>{typeof trace.base_intelligence === "number" ? `${trace.base_intelligence.toFixed(2)} → ` : ""}{trace.regime.i_eff.toFixed(2)}</div>
          <div className="text-[9px] text-muted">I₀ → I_eff</div>
        </div>
        <div className="rounded border border-line px-1.5 py-1">
          <div>{trace.regime.cognitive_charge.toFixed(2)}</div>
          <div className="text-[9px] text-muted">Charge</div>
        </div>
        <div className="rounded border border-line px-1.5 py-1">
          <div>ΔP {trace.parallax.delta_parallax.toFixed(2)}</div>
          <div className="text-[9px] text-muted">Parallaxe</div>
        </div>
      </div>

      {/* Mini-plan SVG ActiveSubspace (K=1 tunnel, K=2 plan 2D, K=3 projection 3D légère) */}
      <svg data-testid="xray-subspace-svg" viewBox="0 0 180 110" className="h-28 w-full rounded border border-line bg-canvas">
        <line x1="15" y1="55" x2="165" y2="55" stroke="currentColor" strokeOpacity="0.3" />
        {k >= 2 && <line x1="90" y1="10" x2="90" y2="100" stroke="currentColor" strokeOpacity="0.3" />}
        {k === 3 && <line x1="40" y1="95" x2="140" y2="15" stroke="currentColor" strokeOpacity="0.2" strokeDasharray="3 2" />}
        {trace.parallax.delta_parallax > 0.05 && (
          <line x1={Math.max(15, px - 22)} y1={Math.min(95, py + 12)} x2={px} y2={py} stroke="var(--accent, #6366f1)" strokeWidth="1.5" strokeDasharray="2 2" />
        )}
        <circle cx={px} cy={py} r={noiseRadius} fill="var(--accent, #6366f1)" fillOpacity="0.18" />
        <circle cx={px} cy={py} r="4" fill="var(--accent, #6366f1)" />
        <text x="8" y="14" fontSize="8" fill="currentColor" opacity="0.7">
          {trace.relative_color_label || `K=${k}`} ({trace.polarity_pattern || "—"})
        </text>
      </svg>

      {/* Jauge Duale [-1, +1] vs Seuil theta_eff */}
      <div data-testid="xray-dual-gauge" className="space-y-1">
        <svg viewBox="0 0 220 28" className="h-7 w-full">
          <line x1="10" y1="14" x2="210" y2="14" stroke="currentColor" strokeOpacity="0.25" strokeWidth="4" strokeLinecap="round" />
          <line x1={toGaugeX(trace.binary_gate.theta_eff)} y1="4" x2={toGaugeX(trace.binary_gate.theta_eff)} y2="24" stroke="#ef4444" strokeWidth="2" />
          <circle cx={toGaugeX(trace.dual_integral.j_global)} cy="14" r="3.5" fill="#64748b" />
          <circle cx={toGaugeX(trace.dual_integral.j_active)} cy="14" r="3.5" fill="#f59e0b" />
          <circle cx={toGaugeX(trace.dual_integral.j_total)} cy="14" r="4.5" fill="var(--accent, #6366f1)" />
        </svg>
        <p className="font-mono text-[10px] text-muted">
          J_glob {trace.dual_integral.j_global.toFixed(2)} · J_act {trace.dual_integral.j_active.toFixed(2)} · J_tot {trace.dual_integral.j_total.toFixed(2)} · θ {trace.binary_gate.theta_eff.toFixed(2)} (Δθ {trace.binary_gate.delta_theta.toFixed(2)})
          {trace.dual_integral.hot_dissonance ? " · DISSONANCE" : ""}
        </p>
      </div>

      {/* Vue détaillée repliable des 7 coordonnées */}
      {trace.axes && trace.axes.length > 0 && (
        <div>
          <button
            type="button"
            data-testid="xray-toggle-axes"
            onClick={() => setShowAxes((v) => !v)}
            className="text-[11px] font-medium text-accent underline"
          >
            {showAxes ? "Masquer les 7 coordonnées" : "Afficher les 7 coordonnées"}
          </button>
          {showAxes && (
            <table data-testid="xray-axes-table" className="mt-1.5 w-full border-collapse font-mono text-[10px]">
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th>Axe</th><th>w</th><th>ρ</th><th>f</th>
                </tr>
              </thead>
              <tbody>
                {trace.axes.map((ax) => (
                  <tr key={ax.coord_id} className="border-b border-line/40">
                    <td>{ax.coord_id}</td>
                    <td>{ax.weight.toFixed(2)}</td>
                    <td>{ax.density.toFixed(2)}</td>
                    <td>{ax.satiety.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
