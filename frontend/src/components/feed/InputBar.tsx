import { useState } from "react";
import { useSession } from "../../store/sessionStore";

export function InputBar() {
  const activeNodeId = useSession((s) => s.activeNodeId);
  const busy = useSession((s) => (s.live !== null && !s.live.error) || s.multiRoll?.pending === true);
  // Fork / Multi-Roll / nouveau tour interdits tant que le Sidecar écrit l'état du nœud actif.
  const locked = useSession((s) => s.detail?.node.sidecar_status === "pending");
  const submitTurn = useSession((s) => s.submitTurn);
  const startMultiRoll = useSession((s) => s.startMultiRoll);
  const [text, setText] = useState("");
  const disabled = !activeNodeId || busy || locked;

  const send = () => {
    const value = text.trim();
    if (!value || disabled) return;
    setText("");
    void submitTurn(value);
  };

  return (
    <form
      className="shrink-0 border-t border-line bg-panel p-3"
      onSubmit={(e) => {
        e.preventDefault();
        send();
      }}
    >
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            send();
          }
        }}
        rows={2}
        disabled={disabled}
        aria-label="Action du joueur"
        placeholder={activeNodeId ? "Décrivez votre action… (Entrée pour envoyer)" : "Sélectionnez un nœud"}
        className="w-full resize-none rounded-md border border-line bg-canvas px-3 py-2 text-sm disabled:opacity-60"
      />
      <div className="mt-2 flex items-center justify-end gap-2">
        <button
          type="button"
          disabled={disabled}
          title={locked ? "Verrouillé : le Sidecar écrit encore l'état de ce nœud" : "Générer plusieurs variantes en parallèle"}
          onClick={() => {
            const value = text.trim();
            setText("");
            void startMultiRoll(value || null);
          }}
          className="rounded-md border border-line px-3 py-1.5 text-sm disabled:opacity-50"
        >
          {locked ? "🔒 Multi-Roll" : "Multi-Roll"}
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => void submitTurn(null)}
          className="rounded-md border border-line px-3 py-1.5 text-sm disabled:opacity-50"
        >
          Initiative PNJ
        </button>
        <button
          type="submit"
          disabled={disabled || !text.trim()}
          className="rounded-md bg-accent px-4 py-1.5 text-sm font-medium text-white disabled:opacity-50"
        >
          Envoyer
        </button>
      </div>
    </form>
  );
}
