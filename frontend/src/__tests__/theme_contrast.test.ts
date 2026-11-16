// M6 (v1.1.0-themes) — contraste WCAG AA des tokens de chaque thème, en mode clair et en mode sombre.
// Les feuilles `styles/themes/*.css` sont analysées telles quelles : chaque token `light-dark(<clair>, <sombre>)` est
// résolu pour les deux polarités ; les fonds translucides sont composés sur le canvas (comme à l'écran).
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const THEMES_DIR = join(__dirname, "..", "styles", "themes");
type RGBA = [number, number, number, number];
type Mode = "light" | "dark";

function parseColor(value: string): RGBA {
  const v = value.trim();
  const hex = /^#([0-9a-f]{6})$/i.exec(v);
  if (hex) return [0, 2, 4].map((i) => parseInt(hex[1].slice(i, i + 2), 16)).concat(1) as RGBA;
  const rgb = /^rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)(?:\s*[/,]\s*([\d.]+))?\s*\)$/i.exec(v);
  if (rgb) return [Number(rgb[1]), Number(rgb[2]), Number(rgb[3]), rgb[4] === undefined ? 1 : Number(rgb[4])];
  throw new Error(`couleur non analysable : ${value}`);
}

/** Tokens d'un thème résolus pour une polarité (seules les valeurs couleur littérales sont retenues). */
function tokens(css: string, mode: Mode): Record<string, RGBA> {
  const out: Record<string, RGBA> = {};
  for (const [, name, raw] of css.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) {
    const pair = /^light-dark\((.+),\s*(#[0-9a-f]{6}|rgba?\([^)]*\))\)$/i.exec(raw.trim());
    const value = pair ? (mode === "light" ? pair[1] : pair[2]) : raw.trim();
    try {
      out[name] = parseColor(value);
    } catch {
      /* jeton non couleur (police, ombre, var()…) */
    }
  }
  return out;
}

function over(top: RGBA, bottom: RGBA): RGBA {
  const a = top[3];
  return [0, 1, 2].map((i) => top[i] * a + bottom[i] * (1 - a)).concat(1) as RGBA;
}

function luminance([r, g, b]: RGBA): number {
  const f = (c: number) => ((c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}

export function contrast(a: RGBA, b: RGBA): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const themes = readdirSync(THEMES_DIR).filter((f) => f.endsWith(".css")).map((f) => f.replace(/\.css$/, ""));

describe("THEME-02 / THEME-03 — contraste WCAG AA", () => {
  it("test_theme_tokens_meet_wcag_aa", () => {
    expect(themes).toEqual(expect.arrayContaining(["classic"]));
    const failures: string[] = [];
    for (const theme of themes) {
      const css = readFileSync(join(THEMES_DIR, `${theme}.css`), "utf-8");
      for (const mode of ["light", "dark"] as const) {
        const t = tokens(css, mode);
        const canvas = t["--bg-canvas"];
        expect(canvas, `${theme}/${mode} --bg-canvas`).toBeDefined();
        const surfaces = { canvas, panel: over(t["--bg-panel"] ?? canvas, canvas),
                           elevated: over(t["--bg-elevated"] ?? canvas, canvas) };
        const pairs: [string, RGBA | undefined, RGBA][] = [];
        for (const text of ["--text-primary", "--text-secondary", "--text-muted", "--text-accent"]) {
          for (const [surface, bg] of Object.entries(surfaces)) pairs.push([`${text} / ${surface}`, t[text], bg]);
        }
        pairs.push(["--text-on-accent / --accent-primary", t["--text-on-accent"], t["--accent-primary"]]);
        if (t["--vn-nameplate-bg"]) {
          pairs.push(["--vn-nameplate-text / --vn-nameplate-bg", t["--vn-nameplate-text"],
                      over(t["--vn-nameplate-bg"], surfaces.panel)]);
        }
        for (const [label, fg, bg] of pairs) {
          expect(fg, `${theme}/${mode} ${label} défini`).toBeDefined();
          const ratio = contrast(over(fg!, bg), bg);
          if (ratio < 4.5) failures.push(`${theme}/${mode} ${label} = ${ratio.toFixed(2)}:1`);
        }
      }
    }
    expect(failures, "paires sous le seuil AA (4,5:1)").toEqual([]);
  });
});
