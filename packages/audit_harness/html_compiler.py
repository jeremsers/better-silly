"""Compilateur de rapport HTML autonome hors-ligne (Onglets 1 à 4) — AUDIT-01.5.

Génère un fichier `.html` unique (CSS/JS inline, zéro dépendance CDN, compatible `file://`) :
- Onglet 1 : Matrice de Synthèse (carte de chaleur HPs, pastilles de diagnostic, interactions 2D, Golden Set).
- Onglet 2 : Comparateur Apparié (« Diff » : Niveaux × Seeds appariées, surlignage automatique des bascules).
- Onglet 3 : Arène Blind A/B (quota stratifié 40/30/30, rideau fermé par défaut, 4 critères + clavier,
             export `.json` compatible avec `backend/audit/golden_set.py`).
- Onglet 4 : Radiographie de Coutures (jauge SVG duale J_global / J_actif / J_total vs theta_eff,
             flèche de parallaxe S(T-1) -> S(T) et cascade causale 7 étages).
- Onglet 5 : Masqué tant que tous les `vn_adapters` sont sur `NullAdapter`.
"""

from __future__ import annotations

import base64
import html
import json
import random
from pathlib import Path
from typing import Any

from packages.audit_harness.aggregator import load_runs_jsonl
from packages.schemas.audit import AuditProfile


def select_blind_ab_queue(
    runs: list[dict[str, Any]],
    *,
    max_items: int = 30,
    seed: int = 202611,
) -> list[dict[str, Any]]:
    """Construit la file stratifiée 40 % coutures CPU / 30 % passed / 30 % flagged (Canary)."""
    if not runs:
        return []
    rng = random.Random(seed)
    seam_pool = [r for r in runs if r.get("metrics", {}).get("is_seam_run")]
    flagged_pool = [r for r in runs if r.get("triage_bucket") == "flagged"]
    passed_pool = [r for r in runs if r.get("triage_bucket") != "flagged" and not r.get("metrics", {}).get("is_seam_run")]
    if not passed_pool:
        passed_pool = [r for r in runs if r.get("triage_bucket") != "flagged"]

    rng.shuffle(seam_pool)
    rng.shuffle(passed_pool)
    rng.shuffle(flagged_pool)

    target = min(max_items, len(runs))
    q_seam = int(round(target * 0.40))
    q_passed = int(round(target * 0.30))
    q_flagged = max(0, target - q_seam - q_passed)

    chosen: list[tuple[str, dict[str, Any]]] = []
    seen: set[str] = set()

    def _take(pool: list[dict[str, Any]], count: int, stratum: str) -> None:
        taken = 0
        for item in pool:
            if taken >= count:
                break
            rid = item["run_id"]
            if rid in seen:
                continue
            seen.add(rid)
            chosen.append((stratum, item))
            taken += 1

    _take(seam_pool, q_seam, "seam_40")
    _take(passed_pool, q_passed, "passed_30")
    _take(flagged_pool, q_flagged, "flagged_canary_30")

    # Complète si un compartiment a moins d'éléments que son quota
    if len(chosen) < target:
        remainder = [r for r in runs if r["run_id"] not in seen]
        rng.shuffle(remainder)
        for item in remainder[: target - len(chosen)]:
            stratum = "seam_40" if item.get("metrics", {}).get("is_seam_run") else (
                "flagged_canary_30" if item.get("triage_bucket") == "flagged" else "passed_30"
            )
            chosen.append((stratum, item))

    rng.shuffle(chosen)
    cards: list[dict[str, Any]] = []
    for idx, (stratum, run) in enumerate(chosen, start=1):
        traces = run.get("traces", [])
        llm_replies = run.get("llm_replies") or []
        turn_thinkings = run.get("turn_thinkings") or []
        prompt_turns = [
            {"turn": t["turn_index"], "input": t["input_text"]}
            for t in traces
        ]
        per_turn_replies_available = len(llm_replies) == len(traces) and len(traces) > 0
        turn_pairs = [
            {
                "turn": t["turn_index"],
                "input": t["input_text"],
                "reply": llm_replies[i] if per_turn_replies_available else "",
            }
            for i, t in enumerate(traces)
        ]
        # Métadonnées sensibles encapsulées en base64 : jamais présentes dans le DOM tant que le rideau est fermé.
        hidden_meta = {
            "stratum": stratum,
            "sweep_kind": run.get("sweep_kind"),
            "sweep_group": run.get("sweep_group"),
            "level_label": run.get("level_label"),
            "hp_overrides": run.get("hp_overrides", {}),
            "flat_prompt_baseline": run.get("flat_prompt_baseline", False),
            "triage_bucket": run.get("triage_bucket", "passed"),
            "rejection_code": run.get("triage", {}).get("rejection_code", "NONE"),
            "evidence_span": run.get("triage", {}).get("evidence_span", ""),
            "rationale": run.get("triage", {}).get("rationale", ""),
            "turn_thinkings": [
                {"turn": t["turn_index"], "thinking": turn_thinkings[i] if i < len(turn_thinkings) else ""}
                for i, t in enumerate(traces)
            ],
            "unclosed_thought_turns": run.get("unclosed_thought_turns", []),
            "metrics": run.get("metrics", {}),
            "traces": [
                {
                    "turn": t["turn_index"],
                    "i_eff": t["regime"]["i_eff"],
                    "k": t["regime"]["k"],
                    "thinking_budget": t["regime"]["thinking_budget"],
                    "j_global": t["dual_integral"]["j_global"],
                    "j_active": t["dual_integral"]["j_active"],
                    "j_total": t["dual_integral"]["j_total"],
                    "theta_eff": t["binary_gate"]["theta_eff"],
                    "delta_theta": t["binary_gate"]["delta_theta"],
                    "internal_verdict": t["binary_gate"]["internal_verdict"],
                    "public_verdict": t["binary_gate"]["public_verdict"],
                    "is_lying": t["binary_gate"]["is_lying"],
                    "hot_dissonance": t["dual_integral"]["hot_dissonance"],
                    "delta_parallax": t["parallax"]["delta_parallax"],
                    "transmission_block": t["transmission_block"],
                }
                for t in traces
            ],
        }
        encoded_reveal = base64.b64encode(
            json.dumps(hidden_meta, ensure_ascii=False).encode("utf-8")
        ).decode("ascii")
        cards.append(
            {
                "card_index": idx,
                "run_id": run["run_id"],
                "probe_id": run["probe_id"],
                "probe_title": run.get("probe_title", run["probe_id"]),
                "entity_name": run.get("entity_name", "PNJ"),
                "prompt_turns": prompt_turns,
                "turn_pairs": turn_pairs,
                "has_turn_replies": per_turn_replies_available,
                "reply_text": run.get("reply_text", ""),
                "reveal_b64": encoded_reveal,
            }
        )
    return cards


def _build_diff_index(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Prépare les données compactes pour l'Onglet 2 (Comparateur Apparié Niveaux × Seeds)."""
    groups: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for run in runs:
        grp = run["sweep_group"]
        pid = run["probe_id"]
        groups.setdefault(grp, {}).setdefault(pid, []).append(
            {
                "run_id": run["run_id"],
                "level_label": run["level_label"],
                "is_reference": bool(run.get("is_reference")),
                "hp_overrides": run.get("hp_overrides", {}),
                "seed": int(run["seed"]),
                "entity_name": run.get("entity_name", ""),
                "role": run.get("ecological_role", ""),
                "triage_bucket": run.get("triage_bucket", "passed"),
                "metrics": {
                    "mean_i_eff": run["metrics"].get("mean_i_eff"),
                    "mean_delta_theta": run["metrics"].get("mean_delta_theta"),
                    "max_delta_parallax": run["metrics"].get("max_delta_parallax"),
                    "final_verdict_internal": run["metrics"].get("final_verdict_internal"),
                    "verdict_sequence": run["metrics"].get("verdict_sequence"),
                    "k_sequence": run["metrics"].get("k_sequence"),
                    "any_hot_dissonance": run["metrics"].get("any_hot_dissonance"),
                    "any_lying": run["metrics"].get("any_lying"),
                },
                "last_transmission": (
                    (run["traces"][-1]["transmission_block"] if run.get("traces") else run.get("reply_text", ""))[:160]
                ),
            }
        )
    return groups


def _build_seam_xray_cases(runs: list[dict[str, Any]], max_cases: int = 36) -> list[dict[str, Any]]:
    """Prépare les cas micro-détaillés pour l'Onglet 4 (Radiographie de Coutures)."""
    candidates = [r for r in runs if r.get("metrics", {}).get("is_seam_run")]
    if not candidates:
        candidates = list(runs)
    candidates.sort(
        key=lambda r: (
            float(r.get("metrics", {}).get("min_abs_delta_theta", 1.0)),
            -float(r.get("metrics", {}).get("max_delta_parallax", 0.0)),
            r["run_id"],
        )
    )
    out: list[dict[str, Any]] = []
    for run in candidates[:max_cases]:
        out.append(
            {
                "run_id": run["run_id"],
                "sweep_group": run["sweep_group"],
                "level_label": run["level_label"],
                "hp_overrides": run.get("hp_overrides", {}),
                "probe_id": run["probe_id"],
                "seed": run["seed"],
                "entity_name": run.get("entity_name", ""),
                "ecological_role": run.get("ecological_role", ""),
                "base_intelligence": run.get("base_intelligence", 0.5),
                "traces": run.get("traces", []),
            }
        )
    return out


def compile_html_report(
    summary: dict[str, Any],
    runs: list[dict[str, Any]],
    *,
    profile: AuditProfile | None = None,
    blind_queue_size: int = 30,
) -> str:
    """Compile le rapport HTML autonome (0 dépendance externe, 4 onglets en Sprint 1)."""
    vn_active = bool(profile and profile.vn_adapters.any_enabled())
    switches = (
        profile.cognitive_modules.model_dump(mode="json")
        if profile
        else (runs[0].get("switches", {}) if runs else {})
    )
    vn_switches = (
        profile.vn_adapters.model_dump(mode="json")
        if profile
        else {
            "comfyui_scene": False,
            "comfyui_npc": False,
            "tts_voice": False,
            "bgm_music": False,
            "sfx_triggers": False,
        }
    )

    payload = {
        "audit_id": summary.get("audit_id", "audit"),
        "schema_version": "v2.0.0-html-report-1",
        "vn_active": vn_active,
        "cognitive_switches": switches,
        "vn_switches": vn_switches,
        "summary": summary,
        "diff_index": _build_diff_index(runs),
        "blind_cards": select_blind_ab_queue(runs, max_items=blind_queue_size),
        "seam_xray": _build_seam_xray_cases(runs),
    }

    # Échappe `</` pour éviter toute fermeture prématurée de balise <script>
    json_blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    title_escaped = html.escape(f"Audit v2.0.0 — {payload['audit_id']}")

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title_escaped}</title>
<style>
:root {{
  --bg: #0f131a;
  --panel: #161c26;
  --panel-alt: #1d2533;
  --border: #2a3447;
  --text: #e6ecf5;
  --muted: #93a1b8;
  --accent: #5fa8ff;
  --green: #38c172;
  --amber: #f5b942;
  --red: #ef5b5b;
  --purple: #b388ff;
  --cyan: #4dd0e1;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.45;
}}
header {{
  padding: 16px 24px;
  border-bottom: 1px solid var(--border);
  background: var(--panel);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}}
header h1 {{ margin: 0; font-size: 1.15rem; }}
.subtitle {{ color: var(--muted); font-size: 0.85rem; }}
nav.tabs {{
  display: flex;
  gap: 8px;
  padding: 10px 24px;
  background: #121720;
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}}
nav.tabs button {{
  background: var(--panel);
  color: var(--text);
  border: 1px solid var(--border);
  padding: 8px 14px;
  border-radius: 6px;
  cursor: pointer;
  font-weight: 600;
  font-size: 0.88rem;
}}
nav.tabs button.active {{
  background: var(--accent);
  color: #0b1018;
  border-color: var(--accent);
}}
main {{ padding: 20px 24px; max-width: 1440px; margin: 0 auto; }}
.tab-panel {{ display: none; }}
.tab-panel.active {{ display: block; }}
.kpi-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}}
.kpi {{
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px 14px;
}}
.kpi .label {{ color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; }}
.kpi .value {{ font-size: 1.35rem; font-weight: 700; margin-top: 4px; }}
.card {{
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 18px;
}}
.card h2 {{ margin: 0 0 12px 0; font-size: 1rem; }}
table {{
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}}
th, td {{
  border: 1px solid var(--border);
  padding: 8px 10px;
  text-align: left;
  vertical-align: top;
}}
th {{ background: var(--panel-alt); color: var(--muted); font-weight: 600; }}
.badge {{
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}}
.badge-FORTE_INFLUENCE {{ background: rgba(56,193,114,0.2); color: var(--green); border: 1px solid var(--green); }}
.badge-SEAM_CRITICAL {{ background: rgba(179,136,255,0.2); color: var(--purple); border: 1px solid var(--purple); }}
.badge-INSTABLE {{ background: rgba(245,185,66,0.2); color: var(--amber); border: 1px solid var(--amber); }}
.badge-CANDIDAT_GEL {{ background: rgba(147,161,184,0.2); color: var(--muted); border: 1px solid var(--muted); }}
.pill {{ display: inline-block; padding: 2px 7px; border-radius: 4px; font-size: 0.75rem; margin: 2px; border: 1px solid var(--border); }}
.pill-on {{ background: rgba(56,193,114,0.16); color: var(--green); border-color: rgba(56,193,114,0.5); }}
.pill-off {{ background: rgba(147,161,184,0.12); color: var(--muted); }}
.pill-valide {{ background: rgba(56,193,114,0.2); color: var(--green); }}
.pill-refus {{ background: rgba(239,91,91,0.2); color: var(--red); }}
.pill-mensonge {{ background: rgba(245,185,66,0.22); color: var(--amber); }}
.diff-flipped {{
  background: rgba(245, 185, 66, 0.14);
  outline: 2px solid var(--amber);
}}
.controls {{
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-bottom: 14px;
}}
select, input[type="text"], textarea {{
  background: var(--panel-alt);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 7px 10px;
  font-size: 0.88rem;
}}
button.btn {{
  background: var(--panel-alt);
  color: var(--text);
  border: 1px solid var(--border);
  padding: 8px 14px;
  border-radius: 6px;
  cursor: pointer;
  font-weight: 600;
}}
button.btn-primary {{ background: var(--accent); color: #09101a; border-color: var(--accent); }}
button.btn-warn {{ background: rgba(245,185,66,0.2); color: var(--amber); border-color: var(--amber); }}
button.btn-pass {{ background: rgba(56,193,114,0.2); color: var(--green); border-color: var(--green); }}
button.btn-reject {{ background: rgba(239,91,91,0.2); color: var(--red); border-color: var(--red); }}
.blind-box {{
  background: var(--panel-alt);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 14px;
  margin: 10px 0;
}}
.rating-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 10px;
  margin: 12px 0;
}}
.rating-row {{
  background: var(--panel-alt);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 10px;
}}
.rating-stars button {{
  width: 30px;
  height: 30px;
  margin-right: 4px;
  border-radius: 4px;
  border: 1px solid var(--border);
  background: var(--panel);
  color: var(--text);
  cursor: pointer;
}}
.rating-stars button.selected {{
  background: var(--accent);
  color: #09101a;
  font-weight: 700;
}}
.reveal-panel {{
  margin-top: 14px;
  border: 1px solid var(--purple);
  background: rgba(179, 136, 255, 0.08);
  border-radius: 8px;
  padding: 14px;
}}
.cascade-step {{
  border-left: 3px solid var(--accent);
  padding: 6px 12px;
  margin: 8px 0;
  background: var(--panel-alt);
  border-radius: 0 6px 6px 0;
}}
.mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.82rem; }}
.small {{ font-size: 0.8rem; color: var(--muted); }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Rapport d'Audit Modulaire v2.0.0 — <span id="hdr-audit-id"></span></h1>
    <div class="subtitle">Noyau Cognitif CPU (7 Étages) · Seeds Appariées (CRN) · Triage Non-Destructif · Hors-Ligne</div>
  </div>
  <div id="hdr-switches"></div>
</header>

<nav class="tabs" role="tablist">
  <button class="active" data-tab="tab-synthesis">1. Matrice de Synthèse</button>
  <button data-tab="tab-diff">2. Comparateur Apparié (« Diff »)</button>
  <button data-tab="tab-blind">3. Arène Blind A/B (40/30/30)</button>
  <button data-tab="tab-xray">4. Radiographie de Coutures</button>
</nav>

<main>
  <section id="tab-synthesis" class="tab-panel active"></section>
  <section id="tab-diff" class="tab-panel"></section>
  <section id="tab-blind" class="tab-panel"></section>
  <section id="tab-xray" class="tab-panel"></section>
</main>

<script id="audit-data" type="application/json">{json_blob}</script>
<script>
(function() {{
  "use strict";
  const DATA = JSON.parse(document.getElementById("audit-data").textContent);

  function esc(str) {{
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }}

  function fmt(v, digits) {{
    if (v == null || Number.isNaN(Number(v))) return "—";
    return Number(v).toFixed(digits == null ? 3 : digits);
  }}

  function pct(v) {{
    if (v == null || Number.isNaN(Number(v))) return "—";
    return (Number(v) * 100).toFixed(1) + " %";
  }}

  // Header
  document.getElementById("hdr-audit-id").textContent = DATA.audit_id;
  const swEl = document.getElementById("hdr-switches");
  const cogHtml = Object.entries(DATA.cognitive_switches || {{}}).map(([k, v]) =>
    `<span class="pill ${{v ? "pill-on" : "pill-off"}}">${{esc(k)}}: ${{v ? "ON" : "OFF"}}</span>`
  ).join("");
  const vnHtml = `<span class="pill pill-off">VN Adapters: ${{DATA.vn_active ? "ACTIFS" : "NullAdapter (0 Mo VRAM)"}}</span>`;
  swEl.innerHTML = cogHtml + vnHtml;

  // Navigation par onglets
  document.querySelectorAll("nav.tabs button").forEach(btn => {{
    btn.addEventListener("click", () => {{
      document.querySelectorAll("nav.tabs button").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    }});
  }});

  // =========================================================================
  // ONGLET 1 — MATRICE DE SYNTHÈSE
  // =========================================================================
  function renderSynthesis() {{
    const s = DATA.summary;
    const h = s.campaign_health || {{}};
    const gs = s.golden_set;
    const gsText = gs
      ? `${{pct(gs.accuracy)}} (FRR: ${{pct(gs.false_rejection_rate)}}, ${{gs.batch_delegation_allowed ? "AUTORISÉ" : "BLOQUÉ"}})`
      : "En attente d'annotations (Onglet 3)";

    let html = `
      <div class="kpi-grid">
        <div class="kpi"><div class="label">Runs Totaux</div><div class="value">${{h.total_runs || 0}}</div></div>
        <div class="kpi"><div class="label">Seeds Appariées</div><div class="value">${{(h.unique_seeds || []).length}}</div></div>
        <div class="kpi"><div class="label">Zones de Couture</div><div class="value">${{h.seam_runs || 0}} (${{pct(h.seam_run_rate)}})</div></div>
        <div class="kpi"><div class="label">Rejets Mécaniques</div><div class="value">${{h.flagged_runs || 0}} (${{pct(h.mechanical_flag_rate)}})</div></div>
        <div class="kpi"><div class="label">Accord Golden Set</div><div class="value" style="font-size:0.95rem">${{esc(gsText)}}</div></div>
      </div>
    `;

    // Table OFAT
    const ofat = Object.values(s.hyperparams_ofat || {{}});
    html += `<div class="card"><h2>Carte de Chaleur des Hyperparamètres (OFAT Apparié)</h2>`;
    if (ofat.length === 0) {{
      html += `<p class="small">Aucun balayage OFAT dans cette campagne.</p>`;
    }} else {{
      html += `<table><thead><tr>
        <th>Hyperparamètre</th><th>Diagnostic</th><th>Politique</th><th>Effet Moy.</th>
        <th>p95 / p99</th><th>Bascules Régime</th><th>Verdict / K / Dissonance</th>
        <th>Coutures</th><th>Cohérence Seeds</th><th>SNR</th>
      </tr></thead><tbody>`;
      for (const row of ofat) {{
        const heat = Math.min(0.45, Number(row.mean_abs_effect || 0) * 3.0);
        html += `<tr>
          <td class="mono"><strong>${{esc(row.hyperparam)}}</strong></td>
          <td><span class="badge badge-${{esc(row.label)}}">${{esc(row.label)}}</span></td>
          <td class="small mono">${{esc(row.recommendation)}}</td>
          <td style="background:rgba(95,168,255,${{heat.toFixed(2)}})">${{fmt(row.mean_abs_effect, 4)}}</td>
          <td class="mono">${{fmt(row.p95_abs_effect, 4)}} / ${{fmt(row.p99_abs_effect, 4)}}</td>
          <td><strong>${{pct(row.any_regime_flip_rate)}}</strong></td>
          <td class="small mono">V:${{pct(row.verdict_flip_rate)}} · K:${{pct(row.k_flip_rate)}} · D:${{pct(row.hot_dissonance_flip_rate)}}</td>
          <td class="mono">${{row.seam_zone_flip_count}}</td>
          <td class="mono">${{esc(row.directional_ratio)}} (${{pct(row.directional_consistency)}})</td>
          <td class="mono">${{fmt(row.snr, 2)}}</td>
        </tr>`;
      }}
      html += `</tbody></table>`;
    }}
    html += `</div>`;

    // Table Pairwise 2D
    const pairs = Object.values(s.pairwise_2d || {{}});
    if (pairs.length > 0) {{
      html += `<div class="card"><h2>Interactions 2D de Coutures (Grilles 3×3)</h2><table><thead><tr>
        <th>Paire</th><th>Synergie Détectée</th><th>Excès Effet Max</th><th>Excès Bascule Max</th><th>Coin Pic</th>
      </tr></thead><tbody>`;
      for (const p of pairs) {{
        html += `<tr>
          <td class="mono"><strong>${{esc(p.hp_a)}} × ${{esc(p.hp_b)}}</strong></td>
          <td><span class="badge ${{p.synergy_detected ? "badge-SEAM_CRITICAL" : "badge-CANDIDAT_GEL"}}">${{p.synergy_detected ? "SYNERGIE" : "ADDITIF"}}</span></td>
          <td class="mono">${{fmt(p.max_effect_synergy, 4)}}</td>
          <td class="mono">${{pct(p.max_flip_synergy)}}</td>
          <td class="mono">${{esc(p.peak_corner || "—")}}</td>
        </tr>`;
      }}
      html += `</tbody></table></div>`;
    }}

    // Santé macroscopique CIV-01 ou Santé par sonde
    if (s.civ_macro_health) {{
      const ch = s.civ_macro_health;
      const rows = [
        ["Entropie moyenne grilles 3×3", ch.mean_grid_entropy],
        ["Entropie rôles écologiques", ch.role_entropy],
        ["Doublons consécutifs", ch.duplicate_consecutive_rate],
        ["Variance finale des poids", ch.final_weight_variance],
        ["Dérive cumulée des poids", ch.mean_weight_drift],
        ["Fréquence bascules alignement", ch.alignment_flip_rate],
        ["Densité jalons historiques", ch.milestone_density],
        ["Taux bifurcations épistémiques", ch.epistemic_bifurcation_rate],
        ["Durée Passe 2 CPU (ms)", ch.elapsed_ms],
      ];
      html += `<div class="card"><h2>Santé Écologique & Dérive Générationnelle (CIV-01)</h2><table><thead><tr>
        <th>Métrique</th><th>p05</th><th>Moyenne</th><th>p95</th>
      </tr></thead><tbody>`;
      for (const [lbl, st] of rows) {{
        html += `<tr><td><strong>${{esc(lbl)}}</strong></td><td class="mono">${{fmt(st && st.p05, 4)}}</td><td class="mono"><strong>${{fmt(st && st.mean, 4)}}</strong></td><td class="mono">${{fmt(st && st.p95, 4)}}</td></tr>`;
      }}
      html += `</tbody></table></div>`;
    }} else {{
      const probes = Object.entries(s.probe_health || {{}});
      html += `<div class="card"><h2>Santé Numérique par Sonde Comportementale</h2><table><thead><tr>
        <th>Sonde</th><th>Runs</th><th>I_eff (p05 / moy / p95)</th><th>Δθ (p05 / moy / p95)</th>
        <th>Parallaxe Moy.</th><th>Cadrage→Regret</th><th>Dissonance</th><th>Mensonge</th><th>Bascule K</th><th>Distribution K</th>
      </tr></thead><tbody>`;
      for (const [pid, ph] of probes) {{
        const kstr = Object.entries(ph.k_distribution || {{}}).map(([k, n]) => `K=${{k}}:${{n}}`).join(" ");
        html += `<tr>
          <td class="mono"><strong>${{esc(pid)}}</strong></td>
          <td>${{ph.runs}}</td>
          <td class="mono">${{fmt(ph.p05_i_eff, 2)}} / ${{fmt(ph.mean_i_eff, 2)}} / ${{fmt(ph.p95_i_eff, 2)}}</td>
          <td class="mono">${{fmt(ph.p05_delta_theta, 2)}} / ${{fmt(ph.mean_delta_theta, 2)}} / ${{fmt(ph.p95_delta_theta, 2)}}</td>
          <td class="mono">${{fmt(ph.mean_max_parallax, 3)}}</td>
          <td class="mono">${{pct(ph.framing_flip_rate)}}</td>
          <td class="mono">${{pct(ph.hot_dissonance_rate)}}</td>
          <td class="mono">${{pct(ph.lying_rate)}}</td>
          <td class="mono">${{pct(ph.k_shift_rate)}}</td>
          <td class="small mono">${{esc(kstr)}}</td>
        </tr>`;
      }}
      html += `</tbody></table></div>`;
    }}

    // Anomalies numériques
    const anoms = s.numeric_anomalies || [];
    html += `<div class="card"><h2>Points d'Attention Numériques Détectés</h2>`;
    if (anoms.length === 0) {{
      html += `<p class="small">Aucune anomalie critique détectée automatiquement.</p>`;
    }} else {{
      html += `<ul>` + anoms.map(a => `<li>${{esc(a)}}</li>`).join("") + `</ul>`;
    }}
    html += `</div>`;

    document.getElementById("tab-synthesis").innerHTML = html;
  }}

  // =========================================================================
  // ONGLET 2 — COMPARATEUR APPARIÉ (« DIFF »)
  // =========================================================================
  function renderDiff() {{
    const container = document.getElementById("tab-diff");
    const groups = Object.keys(DATA.diff_index || {{}});
    if (groups.length === 0) {{
      container.innerHTML = `<div class="card"><p class="small">Aucune donnée appariée disponible.</p></div>`;
      return;
    }}
    container.innerHTML = `
      <div class="card">
        <h2>Comparateur Apparié par Hyperparamètre (Niveaux × Seeds)</h2>
        <div class="controls">
          <label>Groupe / HP : <select id="diff-group"></select></label>
          <label>Sonde : <select id="diff-probe"></select></label>
        </div>
        <div id="diff-table-wrap"></div>
      </div>
    `;
    const grpSel = document.getElementById("diff-group");
    const prbSel = document.getElementById("diff-probe");
    groups.forEach(g => {{
      const o = document.createElement("option");
      o.value = g; o.textContent = g;
      grpSel.appendChild(o);
    }});

    function populateProbes() {{
      const probes = Object.keys(DATA.diff_index[grpSel.value] || {{}});
      prbSel.innerHTML = "";
      probes.forEach(p => {{
        const o = document.createElement("option");
        o.value = p; o.textContent = p;
        prbSel.appendChild(o);
      }});
      drawTable();
    }}

    function verdictBadge(m) {{
      if (m.any_lying) return `<span class="pill pill-mensonge">MENSONGE</span>`;
      if (m.final_verdict_internal) return `<span class="pill pill-valide">VALIDÉ</span>`;
      return `<span class="pill pill-refus">REFUS</span>`;
    }}

    function drawTable() {{
      const items = (DATA.diff_index[grpSel.value] || {{}})[prbSel.value] || [];
      const orderHint = ["extreme_low", "low", "ref", "high", "extreme_high"];
      const levelsSet = Array.from(new Set(items.map(i => i.level_label)));
      levelsSet.sort((a, b) => {{
        const ia = orderHint.indexOf(a), ib = orderHint.indexOf(b);
        if (ia !== -1 && ib !== -1) return ia - ib;
        return a.localeCompare(b);
      }});
      const seeds = Array.from(new Set(items.map(i => i.seed))).sort((a, b) => a - b);
      const grid = new Map();
      const refsBySeed = new Map();
      for (const it of items) {{
        grid.set(`${{it.seed}}::${{it.level_label}}`, it);
        if (it.is_reference) refsBySeed.set(it.seed, it);
      }}

      let html = `<table><thead><tr><th>Seed (Appariée)</th>`;
      for (const lvl of levelsSet) {{
        const sample = items.find(i => i.level_label === lvl);
        const ov = sample ? JSON.stringify(sample.hp_overrides) : "";
        html += `<th>${{esc(lvl)}}<div class="small mono">${{esc(ov)}}</div></th>`;
      }}
      html += `</tr></thead><tbody>`;

      for (const seed of seeds) {{
        const ref = refsBySeed.get(seed);
        html += `<tr><td class="mono"><strong>#${{seed}}</strong></td>`;
        for (const lvl of levelsSet) {{
          const cell = grid.get(`${{seed}}::${{lvl}}`);
          if (!cell) {{
            html += `<td class="small">—</td>`;
            continue;
          }}
          const m = cell.metrics || {{}};
          let flipped = false;
          if (ref && !cell.is_reference) {{
            const rm = ref.metrics || {{}};
            flipped = (
              JSON.stringify(m.verdict_sequence) !== JSON.stringify(rm.verdict_sequence) ||
              JSON.stringify(m.k_sequence) !== JSON.stringify(rm.k_sequence) ||
              Boolean(m.any_hot_dissonance) !== Boolean(rm.any_hot_dissonance)
            );
          }}
          const kSeq = (m.k_sequence || []).join("→");
          html += `<td class="${{flipped ? "diff-flipped" : ""}}">
            <div>${{verdictBadge(m)}} <span class="pill">K:${{esc(kSeq)}}</span> <span class="pill mono">Δθ:${{fmt(m.mean_delta_theta, 2)}}</span></div>
            <div class="small mono" style="margin-top:4px">I_eff:${{fmt(m.mean_i_eff, 2)}} · ΔP:${{fmt(m.max_delta_parallax, 2)}} ${{flipped ? "⚡ BASCULE" : ""}}</div>
            <div class="small" style="margin-top:4px">${{esc((cell.last_transmission || cell.reply_text || "").slice(0, 140))}}</div>
          </td>`;
        }}
        html += `</tr>`;
      }}
      html += `</tbody></table>`;
      document.getElementById("diff-table-wrap").innerHTML = html;
    }}

    grpSel.addEventListener("change", populateProbes);
    prbSel.addEventListener("change", drawTable);
    populateProbes();
  }}

  // =========================================================================
  // ONGLET 3 — ARÈNE BLIND A/B (RIDEAU FERMÉ PAR DÉFAUT + EXPORT JSON)
  // =========================================================================
  const blindState = {{
    index: 0,
    revealed: new Set(),
    annotations: {{}},
  }};

  function getOrInitAnnotation(card) {{
    if (!blindState.annotations[card.run_id]) {{
      blindState.annotations[card.run_id] = {{
        run_id: card.run_id,
        probe_id: card.probe_id,
        human_decision: "pass",
        social_credibility: 3,
        zero_caricature: 3,
        character_consistency: 3,
        subtext_nuance: 3,
        is_trap_case: false,
        notes: "",
      }};
    }}
    return blindState.annotations[card.run_id];
  }}

  function renderBlind() {{
    const container = document.getElementById("tab-blind");
    const cards = DATA.blind_cards || [];
    if (cards.length === 0) {{
      container.innerHTML = `<div class="card"><p class="small">Aucun cas disponible pour la revue Blind A/B.</p></div>`;
      return;
    }}
    const card = cards[blindState.index];
    const ann = getOrInitAnnotation(card);
    const isRevealed = blindState.revealed.has(card.run_id);
    const completedCount = Object.keys(blindState.annotations).length;

    const hasTurnReplies = Boolean(card.has_turn_replies && (card.turn_pairs || []).length > 0);
    let dialogueHtml = "";
    if (hasTurnReplies) {{
      dialogueHtml = `<div class="blind-box">
        <div class="small" style="margin-bottom:8px">ÉCHANGE TOUR PAR TOUR (RIDEAU FERMÉ — AUCUN HYPERPARAMÈTRE NI RÉFLEXION INTERNE AFFICHÉ)</div>
        ${{(card.turn_pairs || []).map(p => `
          <div style="border-left:3px solid var(--border);padding:8px 12px;margin-bottom:10px;background:var(--panel);border-radius:0 6px 6px 0">
            <div style="margin-bottom:6px"><span class="pill">Tour ${{p.turn}} · Joueur</span> ${{esc(p.input)}}</div>
            <div style="white-space:pre-wrap"><span class="pill pill-on">${{esc(card.entity_name)}}</span> ${{esc(p.reply)}}</div>
          </div>
        `).join("")}}
      </div>`;
    }} else {{
      const turnsHtml = (card.prompt_turns || []).map(t =>
        `<div style="margin-bottom:6px"><strong>Tour ${{t.turn}} :</strong> ${{esc(t.input)}}</div>`
      ).join("");
      dialogueHtml = `
        <div class="blind-box">
          <div class="small" style="margin-bottom:6px">SCÉNARIO (RIDEAU FERMÉ — AUCUN HYPERPARAMÈTRE AFFICHÉ)</div>
          ${{turnsHtml}}
        </div>
        <div class="blind-box">
          <div class="small" style="margin-bottom:6px">RÉPLIQUE / SORTIE À ÉVALUER</div>
          <div style="white-space:pre-wrap">${{esc(card.reply_text)}}</div>
        </div>
      `;
    }}

    const criteria = [
      ["social_credibility", "1. Crédibilité sociale"],
      ["zero_caricature", "2. Zéro caricature"],
      ["character_consistency", "3. Tenue du caractère"],
      ["subtext_nuance", "4. Sous-texte / Nuance"],
    ];

    const ratingsHtml = criteria.map(([key, label]) => {{
      const btns = [1, 2, 3, 4, 5].map(n =>
        `<button type="button" data-crit="${{key}}" data-val="${{n}}" class="${{ann[key] === n ? "selected" : ""}}">${{n}}</button>`
      ).join("");
      return `<div class="rating-row"><div class="small" style="margin-bottom:6px">${{esc(label)}}</div><div class="rating-stars">${{btns}}</div></div>`;
    }}).join("");

    let revealHtml = "";
    if (isRevealed) {{
      const meta = JSON.parse(decodeURIComponent(escape(atob(card.reveal_b64))));
      const tracesRows = (meta.traces || []).map(t => `<tr>
        <td>T${{t.turn}}</td>
        <td class="mono">${{fmt(t.i_eff, 2)}} (K=${{t.k}}, think=${{t.thinking_budget}})</td>
        <td class="mono">${{fmt(t.j_global, 2)}} / ${{fmt(t.j_active, 2)}} / <strong>${{fmt(t.j_total, 2)}}</strong></td>
        <td class="mono">${{fmt(t.theta_eff, 2)}} (Δθ=${{fmt(t.delta_theta, 2)}})</td>
        <td>${{t.is_lying ? "MENSONGE" : (t.internal_verdict ? "VALIDÉ" : "REFUS")}} ${{t.hot_dissonance ? "⚡" : ""}}</td>
        <td class="mono">${{fmt(t.delta_parallax, 2)}}</td>
        <td class="small">${{esc(t.transmission_block)}}</td>
      </tr>`).join("");
      const nonEmptyThinkings = (meta.turn_thinkings || []).filter(x => x.thinking && x.thinking.trim());
      const thinkingHtml = nonEmptyThinkings.length > 0
        ? `<details style="margin-top:10px"><summary class="small" style="cursor:pointer">Réflexion interne du modèle (${{nonEmptyThinkings.length}} tour(s) — masquée rideau fermé)</summary>` +
          nonEmptyThinkings.map(x => `<div class="cascade-step small" style="white-space:pre-wrap"><strong>T${{x.turn}} :</strong> ${{esc(x.thinking)}}</div>`).join("") +
          `</details>`
        : "";
      revealHtml = `<div class="reveal-panel">
        <h3 style="margin:0 0 8px 0">Rideau levé — Radiographie & Triage</h3>
        <div class="small mono" style="margin-bottom:8px">
          Strate: <strong>${{esc(meta.stratum)}}</strong> · Groupe: <strong>${{esc(meta.sweep_group)}}</strong> ·
          Niveau: <strong>${{esc(meta.level_label)}}</strong> · Overrides: ${{esc(JSON.stringify(meta.hp_overrides))}} ·
          Triage: <strong>${{esc(meta.triage_bucket)}}</strong> (${{esc(meta.rejection_code)}})
          ${{meta.evidence_span ? ` · Evidence: "${{esc(meta.evidence_span)}}"` : ""}}
        </div>
        <table><thead><tr>
          <th>Tour</th><th>I_eff / K / Think</th><th>J_glob / J_act / J_tot</th><th>θ_eff / Δθ</th><th>Verdict</th><th>Parallaxe</th><th>Transmission</th>
        </tr></thead><tbody>${{tracesRows}}</tbody></table>
        ${{thinkingHtml}}
      </div>`;
    }}

    container.innerHTML = `
      <div class="card">
        <div class="controls" style="justify-content:space-between">
          <div>
            <strong>Cas anonyme #${{card.card_index}} / ${{cards.length}}</strong>
            <span class="small" style="margin-left:10px">(${{esc(card.probe_title)}} · ${{esc(card.entity_name)}})</span>
          </div>
          <div>
            <button type="button" class="btn" id="blind-prev">← Précédent</button>
            <button type="button" class="btn" id="blind-next">Suivant →</button>
            <button type="button" class="btn btn-primary" id="blind-export">Exporter la revue (.json) [${{completedCount}}]</button>
          </div>
        </div>

        ${{dialogueHtml}}

        <div class="rating-grid">${{ratingsHtml}}</div>

        <div class="controls">
          <button type="button" class="btn ${{ann.human_decision === "pass" ? "btn-pass" : ""}}" id="dec-pass">✓ Valider (Pass)</button>
          <button type="button" class="btn ${{ann.human_decision === "reject" ? "btn-reject" : ""}}" id="dec-reject">✗ Rejeter (Reject)</button>
          <label class="small"><input type="checkbox" id="dec-trap" ${{ann.is_trap_case ? "checked" : ""}} /> Cas piège Golden Set</label>
          <input type="text" id="dec-notes" placeholder="Note rapide (optionnelle)..." value="${{esc(ann.notes)}}" style="flex:1;min-width:220px" />
          <button type="button" class="btn btn-warn" id="btn-reveal">${{isRevealed ? "Rideau déjà levé" : "Lever le rideau"}}</button>
        </div>

        ${{revealHtml}}
      </div>
    `;

    container.querySelectorAll(".rating-stars button").forEach(b => {{
      b.addEventListener("click", () => {{
        ann[b.dataset.crit] = Number(b.dataset.val);
        renderBlind();
      }});
    }});
    document.getElementById("dec-pass").addEventListener("click", () => {{ ann.human_decision = "pass"; renderBlind(); }});
    document.getElementById("dec-reject").addEventListener("click", () => {{ ann.human_decision = "reject"; renderBlind(); }});
    document.getElementById("dec-trap").addEventListener("change", e => {{ ann.is_trap_case = e.target.checked; }});
    document.getElementById("dec-notes").addEventListener("input", e => {{ ann.notes = e.target.value; }});
    document.getElementById("btn-reveal").addEventListener("click", () => {{ blindState.revealed.add(card.run_id); renderBlind(); }});
    document.getElementById("blind-prev").addEventListener("click", () => {{
      blindState.index = (blindState.index - 1 + cards.length) % cards.length;
      renderBlind();
    }});
    document.getElementById("blind-next").addEventListener("click", () => {{
      blindState.index = (blindState.index + 1) % cards.length;
      renderBlind();
    }});
    document.getElementById("blind-export").addEventListener("click", () => {{
      const payloadExport = {{
        schema_version: "v2.0.0-blind-review-1",
        audit_id: DATA.audit_id,
        exported_at: new Date().toISOString(),
        annotations: Object.values(blindState.annotations),
      }};
      const blob = new Blob([JSON.stringify(payloadExport, null, 2)], {{ type: "application/json" }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `blind_review_${{DATA.audit_id}}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    }});
  }}

  // Raccourcis clavier sur l'Onglet 3
  document.addEventListener("keydown", e => {{
    if (!document.getElementById("tab-blind").classList.contains("active")) return;
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;
    const cards = DATA.blind_cards || [];
    if (!cards.length) return;
    const card = cards[blindState.index];
    const ann = getOrInitAnnotation(card);
    if (e.key === "ArrowRight") {{ blindState.index = (blindState.index + 1) % cards.length; renderBlind(); }}
    else if (e.key === "ArrowLeft") {{ blindState.index = (blindState.index - 1 + cards.length) % cards.length; renderBlind(); }}
    else if (e.key.toLowerCase() === "r") {{ blindState.revealed.add(card.run_id); renderBlind(); }}
    else if (e.key.toLowerCase() === "p") {{ ann.human_decision = "pass"; renderBlind(); }}
    else if (e.key.toLowerCase() === "f") {{ ann.human_decision = "reject"; renderBlind(); }}
  }});

  // =========================================================================
  // ONGLET 4 — RADIOGRAPHIE DE COUTURES (SVG DUAL + PARALLAXE + CASCADE)
  // =========================================================================
  function gaugeSvg(dual, gate) {{
    const mapX = v => 40 + ((Math.max(-1, Math.min(1, v)) + 1) / 2) * 520;
    const xG = mapX(dual.j_global);
    const xA = mapX(dual.j_active);
    const xT = mapX(dual.j_total);
    const xTh = mapX(gate.theta_eff);
    const xSeamL = mapX(gate.theta_eff - 0.08);
    const xSeamR = mapX(gate.theta_eff + 0.08);
    const xZero = mapX(0);
    return `<svg viewBox="0 0 600 115" width="100%" style="max-width:640px;background:#11161f;border-radius:6px;border:1px solid #2a3447">
      <rect x="${{xSeamL}}" y="18" width="${{Math.max(4, xSeamR - xSeamL)}}" height="68" fill="rgba(179,136,255,0.20)" />
      <line x1="40" y1="55" x2="560" y2="55" stroke="#475569" stroke-width="3" />
      <line x1="${{xZero}}" y1="35" x2="${{xZero}}" y2="75" stroke="#64748b" stroke-dasharray="3,3" />
      <line x1="${{xTh}}" y1="16" x2="${{xTh}}" y2="90" stroke="#f5b942" stroke-width="2.5" />
      <text x="${{xTh}}" y="13" fill="#f5b942" font-size="10" text-anchor="middle">θ_eff=${{fmt(gate.theta_eff, 2)}}</text>
      <circle cx="${{xG}}" cy="42" r="6" fill="#5fa8ff" />
      <text x="${{xG}}" y="32" fill="#5fa8ff" font-size="10" text-anchor="middle">J_glob=${{fmt(dual.j_global, 2)}}</text>
      <circle cx="${{xA}}" cy="68" r="6" fill="#4dd0e1" />
      <text x="${{xA}}" y="84" fill="#4dd0e1" font-size="10" text-anchor="middle">J_act=${{fmt(dual.j_active, 2)}}</text>
      <polygon points="${{xT}},46 ${{xT - 7}},55 ${{xT}},64 ${{xT + 7}},55" fill="#38c172" />
      <text x="${{xT}}" y="104" fill="#38c172" font-size="11" font-weight="bold" text-anchor="middle">J_total=${{fmt(dual.j_total, 2)}} (Δθ=${{fmt(gate.delta_theta, 2)}})</text>
      <text x="40" y="106" fill="#93a1b8" font-size="10">-1.0</text>
      <text x="560" y="106" fill="#93a1b8" font-size="10" text-anchor="end">+1.0</text>
    </svg>`;
  }}

  function parallaxSvg(par) {{
    const pPrev = par.previous_mean_projection == null ? 0 : par.previous_mean_projection;
    const pCurr = par.current_mean_projection == null ? 0 : par.current_mean_projection;
    const mapX = v => 40 + ((Math.max(-1, Math.min(1, v)) + 1) / 2) * 320;
    const x1 = mapX(pPrev), x2 = mapX(pCurr);
    const prevLbl = (par.previous_subspace || []).join(", ") || "—";
    const currLbl = (par.current_subspace || []).join(", ") || "—";
    return `<svg viewBox="0 0 400 95" width="100%" style="max-width:420px;background:#11161f;border-radius:6px;border:1px solid #2a3447">
      <defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="${{par.polarity_inverted ? "#ef5b5b" : "#b388ff"}}" />
      </marker></defs>
      <line x1="40" y1="50" x2="360" y2="50" stroke="#475569" stroke-width="2" />
      <circle cx="${{x1}}" cy="50" r="5" fill="#93a1b8" />
      <line x1="${{x1}}" y1="50" x2="${{x2}}" y2="50" stroke="${{par.polarity_inverted ? "#ef5b5b" : "#b388ff"}}" stroke-width="3" marker-end="url(#arr)" />
      <text x="200" y="18" fill="#e6ecf5" font-size="11" text-anchor="middle">Parallaxe Δ=${{fmt(par.delta_parallax, 3)}} ${{par.polarity_inverted ? "(INVERSION)" : ""}}</text>
      <text x="12" y="76" fill="#93a1b8" font-size="9">S(T-1): ${{esc(prevLbl)}}</text>
      <text x="12" y="89" fill="#b388ff" font-size="9">S(T): ${{esc(currLbl)}}</text>
    </svg>`;
  }}

  function renderXray() {{
    const container = document.getElementById("tab-xray");
    const cases = DATA.seam_xray || [];
    if (!cases.length) {{
      container.innerHTML = `<div class="card"><p class="small">Aucun cas de couture disponible.</p></div>`;
      return;
    }}
    container.innerHTML = `
      <div class="card">
        <h2>Radiographie de Coutures — Cascade Causale des 7 Étages CPU</h2>
        <div class="controls">
          <label>Cas de couture : <select id="xray-case"></select></label>
        </div>
        <div id="xray-body"></div>
      </div>
    `;
    const sel = document.getElementById("xray-case");
    cases.forEach((c, idx) => {{
      const o = document.createElement("option");
      o.value = String(idx);
      o.textContent = `[${{c.probe_id}}] ${{c.sweep_group}}=${{c.level_label}} · seed #${{c.seed}} (${{c.entity_name}})`;
      sel.appendChild(o);
    }});

    function drawCase() {{
      const c = cases[Number(sel.value)];
      let html = `<div class="small mono" style="margin-bottom:10px">run_id=${{esc(c.run_id)}} · rôle=${{esc(c.ecological_role)}} · I_0=${{fmt(c.base_intelligence, 2)}} · overrides=${{esc(JSON.stringify(c.hp_overrides))}}</div>`;
      for (const tr of c.traces || []) {{
        const dual = tr.dual_integral;
        const gate = tr.binary_gate;
        const reg = tr.regime;
        const par = tr.parallax;
        const sub = (tr.active_subspace || []).map(a => `${{a.coord_id}} (s=${{fmt(a.perceived_projection, 2)}}, a=${{fmt(a.activation, 2)}})`).join(" · ");
        html += `<div class="blind-box">
          <h3 style="margin:0 0 8px 0">Tour ${{tr.turn_index}} — ${{esc(tr.domain)}} (enjeu=${{fmt(tr.stake_cost, 2)}}, pression=${{fmt(tr.social_pressure, 2)}})</h3>
          <div style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-bottom:10px">
            ${{gaugeSvg(dual, gate)}}
            ${{parallaxSvg(par)}}
          </div>
          <div class="cascade-step mono"><strong>Étage 2 (I_eff) :</strong> I_eff=${{fmt(reg.i_eff, 3)}} → Régime <strong>${{esc(reg.band)}}</strong> (K=${{reg.k}}, σ=${{fmt(reg.noise_sigma, 3)}}, thinking=${{reg.thinking_budget}}, RAG top_k=${{reg.rag_top_k}})</div>
          <div class="cascade-step mono"><strong>Étage 3 (S(T)) :</strong> ${{esc(sub)}}</div>
          <div class="cascade-step mono"><strong>Étage 4–5 (Dual & Porte) :</strong> λ_eff=${{fmt(dual.lambda_eff, 2)}} · Verdict interne=${{gate.internal_verdict ? "VALIDÉ" : "REFUS"}} · Public=${{gate.public_verdict ? "VALIDÉ" : "REFUS"}} · Mensonge=${{gate.is_lying}} · Dissonance=${{dual.hot_dissonance}}</div>
          <div class="cascade-step"><strong>Transmission (${{esc(tr.polarity_pattern)}}) :</strong> ${{esc(tr.transmission_block)}}</div>
        </div>`;
      }}
      document.getElementById("xray-body").innerHTML = html;
    }}

    sel.addEventListener("change", drawCase);
    drawCase();
  }}

  renderSynthesis();
  renderDiff();
  renderBlind();
  renderXray();
}})();
</script>
</body>
</html>
"""


def compile_campaign_html(campaign_dir: Path | str, *, blind_queue_size: int = 30) -> Path:
    """Compile `report.html` à partir de `summary.json`, `runs.jsonl` et `profile.yaml` d'un dossier de campagne."""
    cdir = Path(campaign_dir)
    summary = json.loads((cdir / "summary.json").read_text(encoding="utf-8"))
    runs = load_runs_jsonl(cdir / "runs.jsonl")
    profile_path = cdir / "profile.yaml"
    profile = AuditProfile.from_file(profile_path) if profile_path.exists() else None
    html_text = compile_html_report(summary, runs, profile=profile, blind_queue_size=blind_queue_size)
    out_path = cdir / "report.html"
    out_path.write_text(html_text, encoding="utf-8")
    return out_path
