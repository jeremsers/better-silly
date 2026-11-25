import type { ChoiceAxis, SuggestedChoice } from "../../api/types";
import { useSession } from "../../store/sessionStore";

export const AXIS_LABELS: Record<ChoiceAxis, string> = {
  raison: "Raison",
  empathie: "Empathie",
  audace: "Audace",
  detour: "Détour",
};

/**
 * Mode « Flemme / Low-Input » (UI-01, M9) : 4 cartes centrées au-dessus de la boîte de dialogue, une par axe
 * invariant. Clic : envoi immédiat du tour ; crayon (ou clic droit) : copie dans la saisie libre pour retouche ou
 * sublimation. Masqué pendant un tour, tant que le Sidecar écrit l'état, ou si le mode est désactivé.
 */
export function ChoiceOverlay() {
  const lowInput = useSession((s) => s.lowInput);
  const choices = useSession((s) => s.detail?.choices ?? null);
  const busy = useSession((s) => (s.live !== null && !s.live.error) || s.multiRoll !== null);
  const pending = useSession((s) => s.detail?.node.sidecar_status === "pending");
  const submitTurn = useSession((s) => s.submitTurn);
  const requestDraft = useSession((s) => s.requestDraft);

  if (!lowInput || busy) return null;
  if (pending || !choices) {
    return (
      <p data-testid="choices-pending" role="status" className="vn-glass vn-choices-pending">
        Choix en préparation…
      </p>
    );
  }
  const edit = (choice: SuggestedChoice) => requestDraft(choice.text);
  return (
    <section data-testid="choice-overlay" data-source={choices.source} aria-label="Choix proposés" className="vn-choices">
      {choices.items.map((choice) => (
        <div key={choice.axis} className="vn-choice-card" data-axis={choice.axis} data-testid={`choice-${choice.axis}`}
             onContextMenu={(e) => {
               e.preventDefault();
               edit(choice);
             }}>
          <button
            type="button"
            className="vn-choice-send"
            aria-label={`${AXIS_LABELS[choice.axis]} — ${choice.label} : ${choice.text}`}
            onClick={() => void submitTurn(choice.text)}
          >
            <span className="vn-axis-badge" data-axis={choice.axis}>{AXIS_LABELS[choice.axis]}</span>
            <span className="vn-choice-label">{choice.label}</span>
            <span className="vn-choice-text">{choice.text}</span>
          </button>
          <button type="button" className="vn-choice-edit" aria-label={`Éditer : ${choice.label}`}
                  title="Copier dans la saisie libre (retoucher, sublimer)" onClick={() => edit(choice)}>
            ✎
          </button>
        </div>
      ))}
    </section>
  );
}
