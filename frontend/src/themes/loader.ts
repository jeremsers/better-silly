/**
 * Chargement des thèmes externes (THEME-05) : `GET /config/themes` → feuille CSS injectée + registre.
 *
 * Le backend a déjà validé et compilé les paquets (`[clair, sombre]` → `light-dark()`) ; le client revalide
 * identifiants, noms et valeurs (défense en profondeur) avant d'écrire une règle `:root[data-theme="<id>"]`.
 */
import { api } from "../api/client";
import type { ExternalTheme } from "../api/types";
import { registerTheme, resetCustomThemes, THEME_ID_PATTERN } from "./registry";

export const CUSTOM_THEMES_STYLE_ID = "custom-themes";
const TOKEN_NAME = /^--[a-z][a-z0-9-]{0,47}$/;
const FORBIDDEN_VALUE = /[;{}<>\\@`]|url\s*\(|expression\s*\(|javascript:|\/\*|\*\//i;

function tokenValue(value: string | [string, string]): string | null {
  const css = Array.isArray(value) ? `light-dark(${value[0].trim()}, ${value[1].trim()})` : value.trim();
  return css && css.length <= 620 && !FORBIDDEN_VALUE.test(css) ? css : null;
}

/** Règle CSS d'un thème externe ; tokens invalides écartés, `null` si l'identifiant est invalide. */
export function compileThemeCss(theme: ExternalTheme): string | null {
  if (!THEME_ID_PATTERN.test(theme.id)) return null;
  const lines = Object.entries(theme.tokens)
    .filter(([name]) => TOKEN_NAME.test(name))
    .map(([name, value]) => [name, tokenValue(value)] as const)
    .filter((entry): entry is readonly [string, string] => entry[1] !== null)
    .map(([name, value]) => `  ${name}: ${value};`);
  return `:root[data-theme="${theme.id}"] {\n${lines.join("\n")}\n}`;
}

/** Charge, enregistre et injecte les thèmes externes ; renvoie les identifiants enregistrés. */
export async function loadCustomThemes(fetchThemes: () => Promise<{ themes: ExternalTheme[] }> = api.getThemes):
  Promise<string[]> {
  const { themes } = await fetchThemes();
  resetCustomThemes();
  const rules: string[] = [];
  const registered: string[] = [];
  for (const theme of themes) {
    const css = compileThemeCss(theme);
    const preview = theme.accentPreview;
    if (!css || !Array.isArray(preview) || preview.length !== 3) continue;
    const ok = registerTheme({
      id: theme.id, label: theme.label, description: theme.description ?? "",
      layoutMode: theme.layoutMode === "vn" ? "vn" : "feed", accentPreview: [preview[0], preview[1], preview[2]],
    });
    if (ok) {
      rules.push(css);
      registered.push(theme.id);
    }
  }
  let style = document.getElementById(CUSTOM_THEMES_STYLE_ID) as HTMLStyleElement | null;
  if (!style) {
    style = document.createElement("style");
    style.id = CUSTOM_THEMES_STYLE_ID;
    document.head.appendChild(style);
  }
  style.textContent = rules.join("\n\n");
  return registered;
}
