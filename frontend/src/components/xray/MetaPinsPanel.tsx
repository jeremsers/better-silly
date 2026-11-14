import { useSession } from "../../store/sessionStore";

/** Méta-pins de la session : injectés dans le Bloc 3 de toutes les branches tant qu'ils sont actifs. */
export function MetaPinsPanel() {
  const pins = useSession((s) => s.metaPins);
  const setPinActive = useSession((s) => s.setPinActive);
  const removePin = useSession((s) => s.removePin);
  const selectNode = useSession((s) => s.selectNode);

  return (
    <div data-testid="meta-pins" className="space-y-2 p-3">
      <p className="text-xs text-muted">
        Faits épinglés depuis n'importe quelle branche. Actifs, ils sont injectés dans le Bloc 3 (sanctuarisé) du prompt,
        quelle que soit la branche jouée.
      </p>
      {pins.length === 0 && <p className="text-sm text-muted">Aucun méta-pin. Utilisez « 📌 Épingler » sur un message.</p>}
      <ul className="space-y-2">
        {pins.map((pin) => (
          <li key={pin.id} data-testid={`meta-pin-${pin.id}`} className="rounded-md border border-line bg-panel p-2 text-sm">
            <p className={pin.is_active_in_prompt ? "" : "text-muted line-through"}>{pin.extracted_fact}</p>
            <div className="mt-2 flex items-center justify-between gap-2 text-xs">
              <label className="flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={pin.is_active_in_prompt}
                  onChange={(e) => void setPinActive(pin.id, e.target.checked)}
                />
                Injecté dans le prompt
              </label>
              <span className="flex gap-1">
                <button type="button" className="rounded border border-line px-2" onClick={() => void selectNode(pin.source_node_id)}>
                  Source
                </button>
                <button type="button" className="rounded border border-line px-2 text-danger" onClick={() => void removePin(pin.id)}>
                  Supprimer
                </button>
              </span>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
