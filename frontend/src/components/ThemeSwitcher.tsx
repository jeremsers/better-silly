import { useEffect, useRef, useState } from "react";
import { useSession } from "../store/sessionStore";

/**
 * Sélecteur compact `[Thème ▾] [☀ / ☾]` de la barre supérieure (THEME-04).
 * Deux axes indépendants : le thème (`data-theme`) et la polarité (`data-mode`). Bascule instantanée, sans
 * rechargement : ni le flux SSE ni la lecture TTS ne sont interrompus.
 */
export function ThemeSwitcher() {
  const theme = useSession((s) => s.theme);
  const themes = useSession((s) => s.themes);
  const colorMode = useSession((s) => s.colorMode);
  const setTheme = useSession((s) => s.setTheme);
  const toggleColorMode = useSession((s) => s.toggleColorMode);
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const current = themes.find((t) => t.id === theme);

  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent | KeyboardEvent) => {
      if (event instanceof KeyboardEvent ? event.key === "Escape" : !root.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  return (
    <div className="flex items-center gap-1.5">
      <div ref={root} data-testid="theme-switcher" data-theme-id={theme} className="relative">
        <button
          type="button"
          aria-haspopup="listbox"
          aria-expanded={open}
          aria-label={`Thème : ${current?.label ?? theme}`}
          onClick={() => setOpen((v) => !v)}
          className="flex items-center gap-1.5 rounded-md border border-line px-2 py-1 text-xs hover:border-line-strong"
        >
          {current && <Swatches colors={current.accentPreview} />}
          <span>{current?.label ?? "Thème"}</span>
          <span aria-hidden="true" className="text-muted">▾</span>
        </button>
        {open && (
          <ul
            role="listbox"
            aria-label="Thèmes"
            className="ui-dialog absolute right-0 z-40 mt-1 w-72 space-y-0.5 border border-line p-1 text-sm"
          >
            {themes.map((t) => (
              <li
                key={t.id}
                role="option"
                aria-selected={t.id === theme}
                tabIndex={0}
                data-theme-option={t.id}
                onClick={() => {
                  setTheme(t.id);
                  setOpen(false);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    setTheme(t.id);
                    setOpen(false);
                  }
                }}
                className={`flex cursor-pointer items-start gap-2 rounded-md px-2 py-1.5 outline-none hover:bg-accent-soft focus:bg-accent-soft ${
                  t.id === theme ? "bg-accent-soft" : ""
                }`}
              >
                <Swatches colors={t.accentPreview} />
                <span className="min-w-0">
                  <span className="block font-medium">
                    {t.label}
                    {t.isCustom && <span className="ml-1 text-[10px] uppercase text-muted">externe</span>}
                  </span>
                  <span className="block text-xs text-muted">{t.description}</span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
      <button
        type="button"
        data-testid="color-mode-toggle"
        aria-label="Basculer mode clair / sombre"
        aria-pressed={colorMode === "light"}
        title={colorMode === "dark" ? "Passer en mode clair" : "Passer en mode sombre"}
        onClick={toggleColorMode}
        className="flex h-7 w-7 items-center justify-center rounded-md border border-line text-sm hover:border-line-strong"
      >
        <span aria-hidden="true">{colorMode === "dark" ? "☀" : "☾"}</span>
      </button>
    </div>
  );
}

function Swatches({ colors }: { colors: [string, string, string] }) {
  return (
    <span aria-hidden="true" className="flex shrink-0 overflow-hidden rounded-sm border border-line">
      {colors.map((color, i) => (
        <span key={i} className="block h-3.5 w-2.5" style={{ background: color }} />
      ))}
    </span>
  );
}
