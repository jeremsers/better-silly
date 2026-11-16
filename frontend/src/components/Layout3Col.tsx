import { useState, type ReactNode } from "react";
import { ThemeSwitcher } from "./ThemeSwitcher";

type Panel = "left" | "center" | "right";

const PANELS: { id: Panel; label: string }[] = [
  { id: "left", label: "Navigation" },
  { id: "center", label: "Récit" },
  { id: "right", label: "X-Ray" },
];

interface Layout3ColProps {
  left: ReactNode;
  center: ReactNode;
  right: ReactNode;
}

/**
 * Hauteur fixe 100vh, aucun défilement global : chaque colonne défile indépendamment.
 * Sous `lg`, une seule colonne est visible à la fois (sélecteur de panneau).
 */
export function Layout3Col({ left, center, right }: Layout3ColProps) {
  const [visible, setVisible] = useState<Panel>("center");
  const column = (id: Panel, extra: string) =>
    `${visible === id ? "flex" : "hidden"} lg:flex min-h-0 min-w-0 flex-col overflow-hidden ${extra}`;

  return (
    <div data-testid="layout-root" className="flex h-screen flex-col overflow-hidden bg-canvas text-ink">
      <header className="ui-topbar relative z-30 flex h-10 shrink-0 items-center gap-3 border-b border-line px-3">
        <span className="font-serif text-sm font-semibold tracking-wide">Orchestrateur Narratif</span>
        <span className="ml-auto" />
        <ThemeSwitcher />
      </header>
      <nav aria-label="Panneaux" className="flex shrink-0 border-b border-line lg:hidden">
        {PANELS.map((panel) => (
          <button
            key={panel.id}
            type="button"
            aria-pressed={visible === panel.id}
            onClick={() => setVisible(panel.id)}
            className={`flex-1 px-3 py-2 text-sm ${
              visible === panel.id ? "border-b-2 border-accent font-medium text-ink" : "text-muted"
            }`}
          >
            {panel.label}
          </button>
        ))}
      </nav>
      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[minmax(220px,280px)_minmax(0,1fr)_minmax(320px,440px)]">
        <aside data-testid="col-left" aria-label="Navigation & DAG" className={column("left", "ui-column border-line lg:border-r")}>
          {left}
        </aside>
        <main data-testid="col-center" aria-label="Flux narratif" className={column("center", "")}>
          {center}
        </main>
        <aside data-testid="col-right" aria-label="Inspecteur X-Ray" className={column("right", "ui-column border-line lg:border-l")}>
          {right}
        </aside>
      </div>
    </div>
  );
}
