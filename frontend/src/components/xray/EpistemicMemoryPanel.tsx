import type { DagNode, MemoryView, NodeState, RagMemory } from "../../api/types";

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
    </section>
  );
}
