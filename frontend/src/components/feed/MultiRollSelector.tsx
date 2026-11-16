import { useSession } from "../../store/sessionStore";
import { Narration } from "./MessageBubble";

/** Carrousel des M variantes d'un Multi-Roll (DAG-03) : chacune est déjà un nœud frère persisté. */
export function MultiRollSelector() {
  const multiRoll = useSession((s) => s.multiRoll);
  const showRoll = useSession((s) => s.showRoll);
  const chooseRoll = useSession((s) => s.chooseRoll);
  const dismiss = useSession((s) => s.dismissMultiRoll);
  if (!multiRoll) return null;

  if (multiRoll.pending) {
    return (
      <section data-testid="multi-roll" role="status" className="rounded-lg border border-dashed border-line px-4 py-3 text-sm text-muted">
        <span className="animate-pulse">Génération des variantes en parallèle…</span>
      </section>
    );
  }
  if (multiRoll.error || !multiRoll.result) {
    return (
      <section data-testid="multi-roll" className="space-y-2 rounded-lg border border-line px-4 py-3">
        <p role="alert" className="rounded bg-danger-soft px-2 py-1 text-xs text-danger">
          Multi-Roll impossible : {multiRoll.error}
        </p>
        <button type="button" onClick={dismiss} className="rounded border border-line px-2 py-0.5 text-xs">
          Fermer
        </button>
      </section>
    );
  }

  const { result, index } = multiRoll;
  const candidate = result.nodes[index];
  const verdict = candidate.critic?.verdict;
  return (
    <section
      data-testid="multi-roll"
      aria-roledescription="carrousel"
      aria-label={`Multi-Roll : ${result.nodes.length} variantes`}
      className="space-y-3 rounded-lg border border-accent bg-panel px-4 py-3"
    >
      <header className="flex items-center justify-between gap-2 text-xs">
        <button type="button" aria-label="Variante précédente" onClick={() => showRoll(index - 1)} className="rounded border border-line px-2 py-0.5">
          ‹
        </button>
        <p data-testid="multi-roll-position" className="font-medium">
          Variante {index + 1} / {result.nodes.length} · T = {candidate.temperature}
          {candidate.critic && (
            <span className={`ml-2 rounded px-1 ${verdict?.pass === false ? "bg-danger-soft text-danger" : "bg-accent-soft text-accent"}`}>
              Critic : {candidate.critic.status}
            </span>
          )}
        </p>
        <button type="button" aria-label="Variante suivante" onClick={() => showRoll(index + 1)} className="rounded border border-line px-2 py-0.5">
          ›
        </button>
      </header>
      <div data-testid="multi-roll-candidate">
        <Narration text={candidate.node.assistant_output} />
      </div>
      {result.failures.length > 0 && (
        <p className="text-xs text-muted">
          {result.failures.length} variante(s) sur {result.m} ont échoué et ont été écartées.
        </p>
      )}
      <div className="flex justify-end gap-2">
        <button type="button" onClick={dismiss} className="rounded border border-line px-2 py-1 text-xs">
          Fermer
        </button>
        <button
          type="button"
          onClick={() => void chooseRoll(candidate.node.node_id)}
          className="rounded bg-accent px-3 py-1 text-xs font-medium text-on-accent"
        >
          Explorer cette branche
        </button>
      </div>
    </section>
  );
}
