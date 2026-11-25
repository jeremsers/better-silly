/**
 * Registre déclaratif des thèmes (THEME-01, spec § 5.4).
 *
 * Deux axes orthogonaux portés par `<html>` : `data-theme` (identité visuelle + mise en scène `layoutMode`) et
 * `data-mode` (polarité `dark` / `light`). Un thème ne fournit qu'une feuille de tokens `light-dark()` ; la polarité
 * s'applique sans duplication. Les thèmes externes (THEME-05) s'enregistrent ici avec `isCustom: true`.
 */

export type ThemeLayoutMode = "feed" | "vn"; // `vn` : application Visual Novel plein écran (UI-01, M9)
export type ColorMode = "dark" | "light";

export interface ThemeDefinition {
  id: string; // ex. 'classic' | 'jrpg-vn'
  label: string; // libellé affiché dans l'UI
  description: string; // courte description de l'ambiance
  layoutMode: ThemeLayoutMode; // 'feed' (discussion) ou 'vn' (scène étendue + cartouches)
  accentPreview: [string, string, string]; // 3 pastilles hex : fond sombre, surface, accent
  isCustom?: boolean; // chargé dynamiquement depuis data/themes/ (THEME-05)
}

export const THEME_STORAGE_KEY = "better-silly.theme";
export const MODE_STORAGE_KEY = "better-silly.mode";
/** Thème de lancement (UI-01, M9) : l'expérience Visual Novel plein écran. `classic` garde le layout 3 colonnes. */
export const DEFAULT_THEME = "jrpg-vn";
let launchDefault = DEFAULT_THEME;

/** Thème appliqué sans préférence enregistrée (et en repli d'un thème inconnu). */
export function defaultTheme(): string {
  return launchDefault;
}

/** Remplace le thème par défaut (environnements de test : les suites historiques épinglent `classic`). */
export function setDefaultTheme(id: string): void {
  launchDefault = id;
}
export const DEFAULT_MODE: ColorMode = "dark";
export const THEME_ID_PATTERN = /^[a-z0-9][a-z0-9-]{0,39}$/;

export const BUILTIN_THEMES: readonly ThemeDefinition[] = [
  {
    id: "classic",
    label: "Classique",
    description: "Studio / Orchestrateur — lisibilité dense, ardoise et indigo.",
    layoutMode: "feed",
    accentPreview: ["#0f1117", "#161922", "#5b5ff0"],
  },
  {
    id: "jrpg-vn",
    label: "Chronique JRPG / VN",
    description: "Visual Novel — scène étendue, cartouches de dialogue, liserés d'or.",
    layoutMode: "vn",
    accentPreview: ["#090d1a", "#121a33", "#e2b857"],
  },
];

const registry = new Map<string, ThemeDefinition>(BUILTIN_THEMES.map((t) => [t.id, t]));

export function listThemes(): ThemeDefinition[] {
  return [...registry.values()];
}

export function getTheme(id: string): ThemeDefinition | undefined {
  return registry.get(id);
}

export function layoutModeOf(id: string): ThemeLayoutMode {
  return registry.get(id)?.layoutMode ?? "feed";
}

/** Enregistre un thème externe ; refuse un identifiant invalide ou réservé par un thème intégré. */
export function registerTheme(theme: ThemeDefinition): boolean {
  if (!THEME_ID_PATTERN.test(theme.id) || BUILTIN_THEMES.some((t) => t.id === theme.id)) return false;
  registry.set(theme.id, { ...theme, isCustom: true });
  return true;
}

/** Retire les thèmes externes (tests, rechargement). */
export function resetCustomThemes(): void {
  for (const theme of [...registry.values()]) if (theme.isCustom) registry.delete(theme.id);
}

function storage(): Storage | null {
  try {
    return typeof window !== "undefined" ? window.localStorage : null;
  } catch {
    return null; // stockage inaccessible (navigation privée, iframe sandbox)
  }
}

export function isColorMode(value: unknown): value is ColorMode {
  return value === "dark" || value === "light";
}

/** Préférences enregistrées. `theme` peut désigner un thème externe pas encore chargé (validé plus tard). */
export function readStoredPreferences(): { theme: string; mode: ColorMode } {
  let theme: string | null = null;
  let mode: string | null = null;
  try {
    theme = storage()?.getItem(THEME_STORAGE_KEY) ?? null;
    mode = storage()?.getItem(MODE_STORAGE_KEY) ?? null;
  } catch {
    /* lecture refusée : valeurs par défaut */
  }
  return {
    theme: theme && THEME_ID_PATTERN.test(theme) ? theme : defaultTheme(),
    mode: isColorMode(mode) ? mode : DEFAULT_MODE,
  };
}

export function persistPreferences(theme: string, mode: ColorMode): void {
  try {
    storage()?.setItem(THEME_STORAGE_KEY, theme);
    storage()?.setItem(MODE_STORAGE_KEY, mode);
  } catch {
    /* écriture refusée : la bascule reste effective pour la session */
  }
}

/** Applique le couple (thème, mode) sur `<html>` : effet immédiat, sans rechargement. */
export function applyTheme(theme: string, mode: ColorMode, root: HTMLElement = document.documentElement): void {
  root.dataset.theme = theme;
  root.dataset.mode = mode;
  root.dataset.layout = layoutModeOf(theme);
}
