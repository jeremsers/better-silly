import type { ReactNode } from "react";

/**
 * Modale vitrée centrée (UI-01, M9) — Log, réglages… Fermeture : bouton, clic extérieur, `Esc` (géré par le viewport).
 */
export function VnModal({ title, onClose, children, testId, width = "max-w-3xl" }: {
  title: string;
  onClose: () => void;
  children: ReactNode;
  testId?: string;
  width?: string;
}) {
  return (
    <div className="vn-backdrop fixed inset-0 z-40 flex items-center justify-center p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label={title}
        data-testid={testId}
        onClick={(e) => e.stopPropagation()}
        className={`vn-glass vn-modal flex max-h-[86vh] w-full ${width} flex-col overflow-hidden`}
      >
        <header className="flex shrink-0 items-center justify-between border-b border-line px-4 py-2">
          <h2 className="vn-title text-sm font-semibold tracking-wide">{title}</h2>
          <button type="button" aria-label="Fermer" onClick={onClose} className="vn-icon-button">
            ✕
          </button>
        </header>
        <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}

/**
 * Tiroir latéral vitré escamotable (Arbre, X-Ray, Audio). Le contenu reste monté une fois ouvert (état, lecture
 * audio) ; fermé, il est masqué et inerte. Fermeture : bouton, clic sur le voile, `Esc`.
 */
export function VnDrawer({ title, side, open, onClose, children, testId }: {
  title: string;
  side: "left" | "right";
  open: boolean;
  onClose: () => void;
  children: ReactNode;
  testId?: string;
}) {
  return (
    <>
      {open && <div className="vn-veil fixed inset-0 z-30" onClick={onClose} aria-hidden="true" />}
      <aside
        role="dialog"
        aria-label={title}
        aria-hidden={!open}
        data-testid={testId}
        data-open={open ? "true" : "false"}
        inert={!open}
        className={`vn-glass vn-drawer vn-drawer-${side} fixed top-3 bottom-3 z-30 flex flex-col overflow-hidden ${open ? "" : "vn-drawer-closed"}`}
      >
        <header className="flex shrink-0 items-center justify-between border-b border-line px-3 py-2">
          <h2 className="vn-title text-sm font-semibold tracking-wide">{title}</h2>
          <button type="button" aria-label="Fermer" onClick={onClose} className="vn-icon-button">
            ✕
          </button>
        </header>
        <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">{children}</div>
      </aside>
    </>
  );
}
