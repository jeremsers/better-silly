import { useEffect, useRef, useState } from "react";
import { api } from "../../api/client";
import type { Sublimation } from "../../api/types";
import { moduleEnabled, useSession } from "../../store/sessionStore";

const secondary = "rounded-md border border-line px-3 py-1.5 text-sm disabled:opacity-50";

/**
 * Barre de saisie libre : Sublimer (1 clic, prévisualisation éditable), Multi-Roll, Initiative PNJ, Envoyer.
 * Variante `vn` (UI-01, M9) : compacte, avec l'interrupteur persistant « Mode Flemme (4 choix) » ; le crayon d'une
 * carte de choix y dépose son texte (`draftRequest`) pour retouche ou sublimation avant envoi.
 */
export function InputBar({ variant = "panel" }: { variant?: "panel" | "vn" }) {
  const activeNodeId = useSession((s) => s.activeNodeId);
  const busy = useSession((s) => (s.live !== null && !s.live.error) || s.multiRoll?.pending === true);
  // Fork / Multi-Roll / nouveau tour interdits tant que le Sidecar écrit l'état du nœud actif.
  const locked = useSession((s) => s.detail?.node.sidecar_status === "pending");
  const submitTurn = useSession((s) => s.submitTurn);
  const startMultiRoll = useSession((s) => s.startMultiRoll);
  const sublimatorEnabled = useSession((s) => moduleEnabled(s, "module_b_sublimator"));
  const [text, setText] = useState("");
  const [sublimating, setSublimating] = useState(false);
  const [preview, setPreview] = useState<Sublimation | null>(null);
  const [prose, setProse] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const lowInput = useSession((s) => s.lowInput);
  const setLowInput = useSession((s) => s.setLowInput);
  const draftRequest = useSession((s) => s.draftRequest);
  const field = useRef<HTMLTextAreaElement>(null);
  const disabled = !activeNodeId || busy || locked;

  useEffect(() => {
    if (!draftRequest) return;
    setPreview(null);
    setText(draftRequest.text);
    field.current?.focus();
  }, [draftRequest]);

  const reset = () => {
    setText("");
    setPreview(null);
    setProse("");
  };

  const send = (sublimated: string | null = null) => {
    const raw = (preview?.raw_input ?? text).trim();
    if (!raw || disabled) return;
    reset();
    void submitTurn(raw, undefined, sublimated);
  };

  /** Module B : prévisualisation éditable avant envoi ; rien n'est persisté à ce stade. */
  const sublimate = async () => {
    const raw = text.trim();
    if (!raw || !activeNodeId) return;
    setSublimating(true);
    setNotice(null);
    try {
      const result = await api.sublimate(activeNodeId, raw);
      if (!result.enabled) {
        setNotice("Sublimateur désactivé : la saisie brute sera envoyée telle quelle.");
      } else if (result.error || !result.sublimated_text) {
        setNotice(`Sublimation impossible (${result.error?.code ?? "réponse vide"}) : la saisie brute reste disponible.`);
      } else {
        setPreview(result);
        setProse(result.sublimated_text);
      }
    } catch (e) {
      setNotice(`Sublimation impossible : ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setSublimating(false);
    }
  };

  if (preview) {
    return (
      <section data-testid="sublimation-preview" aria-label="Prévisualisation du Sublimateur" className="shrink-0 space-y-2 border-t border-line bg-panel p-3">
        <p className="text-xs text-muted">
          Saisie brute : <span className="italic">{preview.raw_input}</span>
        </p>
        <textarea
          aria-label="Version sublimée (éditable)"
          value={prose}
          onChange={(e) => setProse(e.target.value)}
          rows={3}
          className="w-full resize-none rounded-md border border-line bg-canvas px-3 py-2 font-serif text-sm"
        />
        {preview.intent_warning && (
          <p role="alert" className="rounded bg-danger-soft px-2 py-1 text-xs text-danger">
            Intention possiblement altérée (couverture {Math.round((preview.intent_coverage ?? 0) * 100)} %) — termes
            absents : {preview.missing_terms.join(", ")}. Relisez avant d'envoyer.
          </p>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          <button type="button" className={secondary} onClick={() => setPreview(null)}>
            Rejeter
          </button>
          <button type="button" className={secondary} disabled={disabled} onClick={() => send(null)}>
            Envoyer la saisie brute
          </button>
          <button
            type="button"
            disabled={disabled || !prose.trim()}
            onClick={() => send(prose.trim())}
            className="rounded-md bg-accent px-4 py-1.5 text-sm font-medium text-on-accent disabled:opacity-50"
          >
            Envoyer la version sublimée
          </button>
        </div>
      </section>
    );
  }

  return (
    <form
      data-testid="input-bar"
      className={variant === "vn" ? "vn-input shrink-0 px-3 pt-2 pb-3" : "shrink-0 border-t border-line bg-panel p-3"}
      onSubmit={(e) => {
        e.preventDefault();
        send();
      }}
    >
      <textarea
        ref={field}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            send();
          }
        }}
        rows={variant === "vn" ? 1 : 2}
        disabled={disabled}
        aria-label="Action du joueur"
        placeholder={activeNodeId ? "Décrivez votre action… (Entrée pour envoyer)" : "Sélectionnez un nœud"}
        className="w-full resize-none rounded-md border border-line bg-canvas px-3 py-2 text-sm disabled:opacity-60"
      />
      {notice && (
        <p role="status" className="mt-1 text-xs text-muted">
          {notice}
        </p>
      )}
      <div className="mt-2 flex flex-wrap items-center justify-end gap-2">
        {variant === "vn" && (
          <label className="vn-toggle mr-1 flex items-center gap-1.5 text-xs" title="4 choix pondérés : Raison, Empathie, Audace, Détour">
            <input type="checkbox" role="switch" aria-checked={lowInput} checked={lowInput}
                   onChange={(e) => setLowInput(e.target.checked)} />
            Mode Flemme (4 choix)
          </label>
        )}
        {sublimatorEnabled ? (
        <button
          type="button"
          disabled={disabled || !text.trim() || sublimating}
          title="Transformer l'intention en prose littéraire (prévisualisation éditable)"
          onClick={() => void sublimate()}
          className={`${secondary} mr-auto`}
        >
          {sublimating ? "Sublimation…" : "✨ Sublimer"}
        </button>
        ) : (
          <span className="mr-auto" />
        )}
        <button
          type="button"
          disabled={disabled}
          title={locked ? "Verrouillé : le Sidecar écrit encore l'état de ce nœud" : "Générer plusieurs variantes en parallèle"}
          onClick={() => {
            const value = text.trim();
            setText("");
            void startMultiRoll(value || null);
          }}
          className={secondary}
        >
          {locked ? "🔒 Multi-Roll" : "Multi-Roll"}
        </button>
        <button type="button" disabled={disabled} onClick={() => void submitTurn(null)} className={secondary}>
          Initiative PNJ
        </button>
        <button
          type="submit"
          disabled={disabled || !text.trim()}
          className="rounded-md bg-accent px-4 py-1.5 text-sm font-medium text-on-accent disabled:opacity-50"
        >
          Envoyer
        </button>
      </div>
    </form>
  );
}
