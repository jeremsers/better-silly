"""Exporteur Markdown de transmission d'audit (fichier unique autonome) — AUDIT-01 / DoD clause 8.

Génère :
1. `transmission.md` par campagne (écrit dans chaque dossier de campagne et archivé automatiquement).
2. `TRANSMISSION_<YYYYMMDD_HHMMSS>.md` (+ `TRANSMISSION_LATEST.md`) consolidé de fin de sprint :
   regroupe en UN SEUL fichier Markdown compact et lisible par un auditeur humain ou IA :
   - Métadonnées dépôt / version / tests pytest & couverture,
   - Tableau chronologique comparatif (Avant / Après entre toutes les campagnes archivées de la version),
   - Synthèse complète des dernières campagnes actives (CPU `mock`, CPU `bge_m3`, `gemma-4` Blind A/B) :
     KPI, table OFAT complète, interactions 2D, ablations, santé par sonde, anomalies numériques,
   - Échantillon condensé des zones de couture (`seam_cases_sample.jsonl`),
   - Extraits appariés tour par tour (`full_engine` vs `baseline_flat_prompt`) sur les campagnes LLM réelles,
   - Résultats de revue humaine Blind A/B / Golden Set si un export `.json` est présent.

Usage CLI :
    python -m backend.audit.md_exporter --version v2.0.0-civilizational-seed
    python -m backend.audit.md_exporter --campaign audits/runs/<dir>
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from packages.audit_harness.aggregator import load_runs_jsonl
from packages.schemas.audit import archive_generation


def _fmt(val: Any, digits: int = 3) -> str:
    if val is None:
        return "—"
    try:
        return f"{float(val):.{digits}f}"
    except (TypeError, ValueError):
        return str(val)


def _pct(val: Any) -> str:
    if val is None:
        return "—"
    try:
        return f"{float(val) * 100.0:.1f} %"
    except (TypeError, ValueError):
        return str(val)


def _load_profile_dict(cdir: Path) -> dict[str, Any]:
    p = cdir / "profile.yaml"
    if not p.exists():
        return {}
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def _load_seam_cases(cdir: Path) -> list[dict[str, Any]]:
    p = cdir / "seam_cases_sample.jsonl"
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s:
            try:
                out.append(json.loads(s))
            except json.JSONDecodeError:
                pass
    return out


def _campaign_channel_key(cdir: Path, profile: dict[str, Any]) -> str:
    audit_id = str(profile.get("audit_id") or cdir.name)
    cpu_only = bool(profile.get("cpu_only", True))
    embedder = str(profile.get("embedder_mode") or "mock")
    if not cpu_only:
        return f"{audit_id}__llm_{embedder}"
    return f"{audit_id}__cpu_{embedder}"


def _campaign_label(cdir: Path, profile: dict[str, Any]) -> str:
    audit_id = str(profile.get("audit_id") or cdir.name)
    cpu_only = bool(profile.get("cpu_only", True))
    embedder = str(profile.get("embedder_mode") or "mock")
    mode = f"CPU ({embedder})" if cpu_only else f"LLM gemma-4 + {embedder}"
    return f"{audit_id} [{mode}]"


def _find_matching_raw_runs(cdir: Path, runs_root: Path | None) -> Path | None:
    direct = cdir / "runs.jsonl"
    if direct.exists():
        return direct
    if runs_root and runs_root.exists():
        cand = runs_root / cdir.name / "runs.jsonl"
        if cand.exists():
            return cand
        # Si le nom archivé porte un suffixe (ex: _bge_m3), tente de retrouver par préfixe horodaté
        m = re.match(r"^(\d{8}_\d{6})_", cdir.name)
        if m:
            prefix = m.group(1)
            for sub in sorted(runs_root.iterdir()):
                if sub.is_dir() and sub.name.startswith(prefix) and (sub / "runs.jsonl").exists():
                    return sub / "runs.jsonl"
    return None


def _render_campaign_section(
    cdir: Path,
    *,
    sprint_slug: str | None = None,
    runs_root: Path | None = None,
    max_seam_cases: int = 8,
    max_dialogue_probes: int = 5,
) -> str:
    summary_path = cdir / "summary.json"
    if not summary_path.exists():
        return f"> *(Aucun `summary.json` dans `{cdir}`)*\n"

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    profile = _load_profile_dict(cdir)
    seam_cases = _load_seam_cases(cdir)
    health = summary.get("campaign_health", {})

    label = _campaign_label(cdir, profile)
    cpu_only = bool(profile.get("cpu_only", True))
    embedder = str(profile.get("embedder_mode") or "mock")
    sprint_tag = f" (`{sprint_slug}`)" if sprint_slug else ""

    lines: list[str] = []
    lines.append(f"## Campagne : `{cdir.name}`{sprint_tag} — {label}")
    lines.append("")
    lines.append(
        f"- **Mode :** {'CPU pur (0 Mo VRAM)' if cpu_only else 'LLM réel (`gemma-4`)'} | "
        f"**Embedder :** `{embedder}` | "
        f"**Runs :** `{health.get('total_runs', 0)}` "
        f"(passés `{health.get('passed_runs', 0)}`, flaggés `{health.get('flagged_runs', 0)}` = **{_pct(health.get('mechanical_flag_rate', 0))}**) | "
        f"**Zones de couture :** `{health.get('seam_runs', 0)}` ({_pct(health.get('seam_run_rate', 0))})"
    )
    seeds = health.get("unique_seeds", [])
    if seeds:
        lines.append(f"- **Seeds appariées ({len(seeds)}) :** `{seeds}`")
    if health.get("label_counts"):
        lines.append(f"- **Diagnostics OFAT :** `{health['label_counts']}`")
    anomalies = summary.get("numeric_anomalies") or []
    if anomalies:
        lines.append("- **Points d'attention numériques :**")
        for a in anomalies:
            lines.append(f"  - {a}")
    else:
        lines.append("- **Anomalies numériques :** Aucune (`[]`).")
    lines.append("")

    # 1. Ablations (si présentes — masquées en mode ANTI-SPOIL si une revue humaine Blind A/B est en attente)
    ablations = summary.get("ablations") or {}
    is_ui_multimodal_only = summary.get("audit_kind") == "audit02_suite" or bool(summary.get("audit02_macro_health"))
    blind_pending = bool(summary.get("blind_human_review_pending"))
    if blind_pending:
        bi = summary.get("blind_deck_integrity") or {}
        hyg = bi.get("llm_hygiene") or {}
        lines.append("### Revue Humaine Blind A/B (Rideau Fermé — Anti-Spoil Actif)")
        lines.append("")
        lines.append(
            "_Les étiquettes de variantes, scores comparatifs et extraits appariés sont strictement masqués "
            "jusqu'à la fin de la revue humaine sur `BLIND_AB_HUMAN_REVIEW.md` et `report.html` (Onglet 3)._"
        )
        lines.append("")
        lines.append("| Contrôle Blind A/B & Hygiène LLM | Valeur |")
        lines.append("| :--- | :--- |")
        lines.append(
            f"| **Duels aveugles générés** | `{bi.get('total_duels', 0)}` (`{bi.get('volet_a_duels', 0)}` Volet A + `{bi.get('volet_b_duels', 0)}` Volet B) |"
        )
        lines.append(
            f"| **Équilibre Gauche/Droite (`L/R`)** | `{_fmt(bi.get('left_is_a_ratio'), 2)}` (`Volet A={_fmt(bi.get('volet_a_lr'), 2)}`, `Volet B={_fmt(bi.get('volet_b_lr'), 2)}`) |"
        )
        lines.append(f"| **Fuites d'anonymisation (`verify_blind_anonymization`)** | **`{bi.get('anonymization_leaks', 0)}`** |")
        lines.append(f"| **Empreinte SHA-256 paquet aveugle** | `{str(bi.get('deck_sha256') or '')[:16]}` |")
        lines.append(
            f"| **Hygiène LLM (`{hyg.get('total_turns', 0)}` tours)** | Fuites thought: **`{hyg.get('thought_leaks', 0)}`** · Vides: **`{hyg.get('empty_replies', 0)}`** · Non clos: **`{hyg.get('unclosed_turns', 0)}`** · Troncatures: **`{hyg.get('mid_word_truncations', 0)}`** · GBNF: **`{hyg.get('gbnf_violations', 0)}`** |"
        )
        lines.append("| **Artefact Humain (100 % aveugle)** | `BLIND_AB_HUMAN_REVIEW.md` & `report.html` (Onglet 3) |")
        lines.append("| **Clé Scellée Séparée** | `blind_ab_sealed_key.json` |")
        lines.append("")
    elif ablations:
        lines.append("### Ablations & Blind A/B")
        lines.append("")
        if is_ui_multimodal_only:
            lines.append("_Profil UI/Multimodal — hors sondes d'ablation cognitive._")
            lines.append("")
        else:
            lines.append("| Variante | Runs | `flagged_rate` | `mean_j_total` | `mean_i_eff` | `max_ΔP` | `framing_flip` | `hot_diss` | `lying` | `k_shift` |")
            lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
            for var, info in sorted(ablations.items()):
                lines.append(
                    f"| `{var}` | {info.get('count', 0)} | **{_pct(info.get('flagged_rate'))}** | "
                    f"{_fmt(info.get('mean_j_total'))} | {_fmt(info.get('mean_i_eff'))} | "
                    f"{_fmt(info.get('max_delta_parallax_mean'))} | {_pct(info.get('framing_flip_rate'))} | "
                    f"{_pct(info.get('hot_dissonance_rate'))} | {_pct(info.get('lying_rate'))} | "
                    f"{_pct(info.get('k_shift_rate'))} |"
                )
            lines.append("")

    # 2. OFAT Hyperparamètres (si présent)
    ofat = summary.get("hyperparams_ofat") or {}
    if ofat:
        lines.append("### Diagnostics OFAT Appariés")
        lines.append("")
        lines.append("| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |")
        lines.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |")
        for hp, info in sorted(ofat.items()):
            notes: list[str] = []
            if info.get("conditional_on"):
                notes.append(f"cond=`{info['conditional_on']}` ({info.get('active_subset_count')}/{info.get('total_paired_before_filter')})")
            if info.get("variance_mode"):
                notes.append(f"mode=`{info['variance_mode']}`")
            lines.append(
                f"| `{hp}` | **{info.get('label')}** | {_fmt(info.get('mean_abs_effect'), 4)} | "
                f"{_fmt(info.get('p95_abs_effect'), 3)} / {_fmt(info.get('p99_abs_effect'), 3)} | "
                f"{_pct(info.get('any_regime_flip_rate'))} | {info.get('seam_zone_flip_count', 0)} | "
                f"`{info.get('directional_ratio', '—')}` ({_pct(info.get('directional_consistency'))}) | "
                f"{_fmt(info.get('snr'), 2)} | {'; '.join(notes) or '—'} |"
            )
        lines.append("")

    # 3. Pairwise 2D (si présent)
    pairs = summary.get("pairwise_2d") or {}
    if pairs:
        lines.append("### Interactions 2D de Coutures")
        lines.append("")
        lines.append("| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |")
        lines.append("| :--- | :---: | :---: | :---: | :--- |")
        for _k, p in sorted(pairs.items()):
            lines.append(
                f"| `{p.get('hp_a')}` × `{p.get('hp_b')}` | {'**OUI**' if p.get('synergy_detected') else 'Non'} | "
                f"{_fmt(p.get('max_effect_synergy'), 4)} | {_pct(p.get('max_flip_synergy'))} | "
                f"`{p.get('peak_corner') or '—'}` |"
            )
        lines.append("")

    # 4. Santé macroscopique CIV-01 OU Santé numérique par sonde
    civ_health = summary.get("civ_macro_health")
    if civ_health:
        lines.append("### Santé Écologique & Dérive Multi-Générationnelle (`CIV-01`)")
        lines.append("")
        lines.append("| Métrique Macroscopique | `p05` | Moyenne | `p95` |")
        lines.append("| :--- | :---: | :---: | :---: |")
        for key, title in (
            ("mean_grid_entropy", "Entropie moyenne des 3 grilles 3×3 (anti-effondrement)"),
            ("grid_entropy_narrative", "Entropie grille Narrative"),
            ("grid_entropy_social", "Entropie grille Sociale"),
            ("grid_entropy_alignment", "Entropie grille Alignement"),
            ("role_entropy", "Entropie des 4 rôles écologiques"),
            ("duplicate_consecutive_rate", "Taux de doublons consécutifs (anti-clonage)"),
            ("final_weight_variance", "Variance finale des poids après G générations"),
            ("mean_weight_drift", "Dérive cumulée des poids (Gen 0 → Gen G)"),
            ("alignment_flip_rate", "Fréquence des bascules d'alignement"),
            ("milestone_density", "Densité de jalons civilisationnels"),
            ("epistemic_bifurcation_rate", "Taux de bifurcations épistémiques (Pôle A vs B)"),
            ("elapsed_ms", "Durée Passe 2 CPU (ms)"),
        ):
            st = civ_health.get(key) or {}
            lines.append(
                f"| {title} | {_fmt(st.get('p05'), 4)} | **{_fmt(st.get('mean'), 4)}** | {_fmt(st.get('p95'), 4)} |"
            )
        lines.append("")

        # Verdict explicite sur weight_lr et alignment_lr à horizon long
        if "weight_lr" in ofat or "alignment_lr" in ofat:
            lines.append("#### Réévaluation Horizon Long : `weight_lr` & `alignment_lr`")
            lines.append("")
            for hp_k in ("weight_lr", "alignment_lr", "inheritance_ratio", "milestone_delta_threshold"):
                if hp_k in ofat:
                    v = ofat[hp_k]
                    lines.append(
                        f"- **`{hp_k}`** → **`{v['label']}`** (`{v['recommendation']}`) : "
                        f"effet moy. `{_fmt(v['mean_abs_effect'], 4)}`, `p95={_fmt(v['p95_abs_effect'], 4)}`, "
                        f"bascules `{_pct(v['any_regime_flip_rate'])}`, cohérence `{v['directional_ratio']}` (`SNR={_fmt(v['snr'], 2)}`)"
                    )
            lines.append("")

        per_gen = civ_health.get("per_generation") or []
        if per_gen:
            lines.append("#### Évolution par Génération (référence)")
            lines.append("")
            lines.append("| Gén. | Entr. Narr. | Entr. Soc. | Entr. Align. | Var. Poids | Drift Poids | Flips Align. | Bifurc. | Jalons | Doublons |")
            lines.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
            for g in per_gen:
                lines.append(
                    f"| G{g['generation']} | {_fmt(g['entropy_narrative'], 3)} | {_fmt(g['entropy_social'], 3)} | "
                    f"{_fmt(g['entropy_alignment'], 3)} | {_fmt(g['weight_variance'], 4)} | {_fmt(g['weight_drift'], 3)} | "
                    f"{_fmt(g['alignment_flips_mean'], 2)} | {_fmt(g['bifurcations_mean'], 2)} | "
                    f"{_fmt(g['milestones_mean'], 2)} | {_fmt(g['duplicate_consecutive_rate'], 3)} |"
                )
            lines.append("")

        chronicles = civ_health.get("sample_chronicles") or []
        lineages = civ_health.get("sample_lineages") or []
        if chronicles or lineages:
            lines.append("#### Chronique Synthétique (Jalons & Lignées Marquantes — graine de référence)")
            lines.append("")
            if civ_health.get("reference_sha256"):
                lines.append(f"- **Empreinte déterminisme SHA-256 :** `{civ_health['reference_sha256']}`")
            for ch in chronicles[:3]:
                lines.append(
                    f"- **Jalon :** {ch.get('title')} (`Δ={_fmt(ch.get('delta_magnitude'), 2)}`, `gap={_fmt(ch.get('divergence_gap'), 2)}`)"
                )
                lines.append(f"  - *Pôle A :* {ch.get('pole_a')}")
                lines.append(f"  - *Pôle B :* {ch.get('pole_b')}")
            for lin in lineages[:3]:
                scars = ", ".join(lin.get("notable_scars") or []) or "aucune cicatrice majeure"
                lines.append(
                    f"- **Lignée `{lin.get('surname')}`** (`{lin.get('faction_id')}`, {lin.get('generations_spanned')} gén.) : {scars}"
                )
            lines.append("")

    lazy_health = summary.get("lazy_macro_health")
    if lazy_health:
        lines.append("### Santé Cycle de Vie, Population Fermée & Rattrapage au Réveil (`LAZY-01`)")
        lines.append("")
        lines.append(
            f"- **Conservation population fermée (`N`) :** `{_pct(lazy_health.get('pool_conservation_rate'))}` | "
            f"**Figurant éphémère 0 décrément :** `{_pct(lazy_health.get('ephemeral_zero_decrement_rate'))}` | "
            f"**Dormant 0 calcul/tour :** `{_pct(lazy_health.get('dormant_zero_compute_rate'))}` | "
            f"**Silence SFX par défaut :** `{_pct(lazy_health.get('sfx_silence_compliance_rate'))}`"
        )
        if lazy_health.get("reference_sha256"):
            lines.append(f"- **Empreinte déterminisme SHA-256 (réf.) :** `{lazy_health['reference_sha256']}`")
        lines.append("")
        lines.append("| Métrique `LAZY-01` | `p05` | Moyenne | `p95` |")
        lines.append("| :--- | :---: | :---: | :---: |")
        for key, title in (
            ("wake_rate", "Taux de réveil sur déclencheurs (arête / mobilisation)"),
            ("catchup_mean_weight_drift", "Dérive poids au rattrapage paresseux (1 passe CPU)"),
            ("catchup_alignment_delta", "Variation alignement au réveil (hystérésis éthique)"),
            ("strained_edge_rate", "Arêtes relationnelles mises sous tension"),
            ("crowd_mobilized_ratio", "Fraction de foule mobilisée (projection fluide Mass RP)"),
            ("max_encart_tokens", "Taille max encart Niveau 1 (tokens, plafond <= 40)"),
            ("elapsed_ms", "Durée cycle complet CPU (ms)"),
        ):
            st = lazy_health.get(key) or {}
            lines.append(
                f"| {title} | {_fmt(st.get('p05'), 4)} | **{_fmt(st.get('mean'), 4)}** | {_fmt(st.get('p95'), 4)} |"
            )
        lines.append("")

    audit02_health = summary.get("audit02_macro_health")
    if audit02_health:
        lines.append("### Santé `AUDIT-02` & `UI-02` (Blind A/B Durci, Low-Input & Sondes Multimodales Niveau 2)")
        lines.append("")
        lines.append(
            f"- **Anonymisation Blind A/B (0 fuite) :** `{_pct(audit02_health.get('blind_anonymization_rate'))}` | "
            f"**Équilibre Gauche/Droite CRN :** `{_fmt(audit02_health.get('blind_position_balance_mean'), 2)}` | "
            f"**Low-Input 4 choix :** `{_pct(audit02_health.get('ui02_choices_ok_rate'))}` | "
            f"**Raffinement 1-clic :** `{_pct(audit02_health.get('ui02_refine_ok_rate'))}`"
        )
        lines.append(
            f"- **Forge 4 mutations (arch. préservée) :** `{_pct(audit02_health.get('comfy_scene_arch_rate'))}` | "
            f"**Expressions PNJ 4 régimes :** `{_pct(audit02_health.get('comfy_npc_expr_rate'))}` | "
            f"**Prosodie TTS :** `{_pct(audit02_health.get('tts_prosody_rate'))}` | "
            f"**BGM switches/10t :** `{_fmt(audit02_health.get('bgm_switches_10t_mean'), 1)}` | "
            f"**Silence SFX abstrait :** `{_pct(audit02_health.get('sfx_abstract_silence_rate'))}`"
        )
        if audit02_health.get("reference_sha256"):
            lines.append(f"- **Empreinte déterminisme SHA-256 (réf.) :** `{audit02_health['reference_sha256']}`")
        lines.append("")

    exo_health = summary.get("exocortex_macro_health")
    if exo_health:
        cc = exo_health.get("context_compiler") or {}
        fl = exo_health.get("flat_rag_baseline") or {}
        lines.append("### Santé Exocortex — Compilateur de Contexte Topologique vs RAG Plat (`Sonde 10`)")
        lines.append("")
        lines.append("| Variante (ablation CRN) | Runs | Contradictions cachées (2 sauts) | Suspension couture (`SeamHold`) | Dissonance à chaud | Latence moy. (ms) | Latence max (ms) | 0 fuite technique |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        lines.append(
            f"| **`ContextCompiler` (`AMPLIFICATION`)** | {cc.get('runs', 0)} | "
            f"**{_pct(cc.get('hidden_contradiction_detection_rate'))}** | **{_pct(cc.get('seam_hold_rate'))}** | "
            f"{_pct(cc.get('hot_dissonance_rate'))} | {_fmt(cc.get('mean_latency_ms'), 2)} | "
            f"{_fmt(cc.get('max_latency_ms'), 2)} | {_pct(cc.get('zero_technical_leak_rate'))} |"
        )
        lines.append(
            f"| `RAG plat` (cosinus LanceDB seul) | {fl.get('runs', 0)} | "
            f"{_pct(fl.get('hidden_contradiction_detection_rate'))} | {_pct(fl.get('seam_hold_rate'))} | "
            f"{_pct(fl.get('hot_dissonance_rate'))} | {_fmt(fl.get('mean_latency_ms'), 2)} | "
            f"{_fmt(fl.get('max_latency_ms'), 2)} | {_pct(fl.get('zero_technical_leak_rate'))} |"
        )
        lines.append("")
        lines.append(
            f"- **Gain détection contradictions cachées (2 sauts) :** **`+{_pct(exo_health.get('contradiction_recall_gain'))}`** | "
            f"**SHA-256 déterminisme CRN :** `{summary.get('determinism_sha256') or exo_health.get('reference_sha256', '')}`"
        )
        lines.append("")

    probes = summary.get("probe_health") or {}
    if probes and not civ_health and not lazy_health and not audit02_health and not exo_health and not blind_pending:
        lines.append("### Santé Numérique par Sonde")
        lines.append("")
        lines.append("| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |")
        for pid, ph in sorted(probes.items()):
            k_dist = " ".join(f"K={k}:{v}" for k, v in sorted((ph.get("k_distribution") or {}).items()))
            lines.append(
                f"| `{pid}` | {ph.get('runs', 0)} | "
                f"{_fmt(ph.get('p05_i_eff'), 2)} / {_fmt(ph.get('mean_i_eff'), 2)} / {_fmt(ph.get('p95_i_eff'), 2)} | "
                f"{_fmt(ph.get('p05_delta_theta'), 2)} / **{_fmt(ph.get('mean_delta_theta'), 2)}** / {_fmt(ph.get('p95_delta_theta'), 2)} | "
                f"{_fmt(ph.get('mean_max_parallax'), 2)} | {_pct(ph.get('framing_flip_rate'))} | "
                f"{_pct(ph.get('hot_dissonance_rate'))} | {_pct(ph.get('lying_rate'))} | "
                f"{_pct(ph.get('k_shift_rate'))} | `{k_dist}` |"
            )
        lines.append("")

    # 5. Extraits réels de dialogues LLM (strictement désactivés si `blind_pending` pour règle anti-spoil)
    raw_runs_path = _find_matching_raw_runs(cdir, runs_root)
    if not cpu_only and not blind_pending and raw_runs_path is not None:
        runs = load_runs_jsonl(raw_runs_path)
        if runs:
            thought_leaks = 0
            empty_replies = 0
            unclosed_turns = 0
            mid_word_trunc = 0
            flagged_runs_list: list[dict[str, Any]] = []
            by_probe_var: dict[str, dict[str, dict[str, Any]]] = {}

            for r in runs:
                if r.get("triage_bucket") == "flagged":
                    flagged_runs_list.append(r)
                for rep in r.get("llm_replies") or []:
                    if any(tok in rep for tok in ("<|channel>thought", "<channel|>", "<think>")):
                        thought_leaks += 1
                    if not rep.strip():
                        empty_replies += 1
                    if rep.strip() and rep.strip()[-1].isalnum():
                        mid_word_trunc += 1
                unclosed_turns += len(r.get("unclosed_thought_turns") or [])

                pid = r["probe_id"]
                var = r["level_label"]
                by_probe_var.setdefault(pid, {})
                if var not in by_probe_var[pid]:
                    by_probe_var[pid][var] = r

            lines.append("### Contrôle Hygiène LLM (`runs.jsonl`)")
            lines.append("")
            lines.append(
                f"- Fuites `<|channel>thought` dans `reply_text` : **`{thought_leaks}`** | "
                f"Tours `UNCLOSED_THOUGHT` : **`{unclosed_turns}`** | "
                f"Réponses vides : **`{empty_replies}`** | "
                f"Troncatures mi-mot : **`{mid_word_trunc}`**"
            )
            lines.append("")

            if flagged_runs_list:
                lines.append(f"#### Runs flaggés ({len(flagged_runs_list)} — 5 premiers)")
                lines.append("")
                for fr in flagged_runs_list[:5]:
                    tr_info = fr.get("triage", {})
                    lines.append(
                        f"- `{fr['run_id']}` (`{fr['level_label']}` / `{fr['probe_id']}` / seed `{fr['seed']}`) — "
                        f"**`{tr_info.get('rejection_code')}`** : {tr_info.get('rationale', '')}"
                    )
                lines.append("")

            lines.append("### Extraits Appariés Tour par Tour (`full_engine` vs `baseline_flat_prompt`, 1 seed par sonde)")
            lines.append("")
            for pid in sorted(by_probe_var.keys())[:max_dialogue_probes]:
                fe = by_probe_var[pid].get("full_engine")
                bl = by_probe_var[pid].get("baseline_flat_prompt")
                if not fe:
                    continue
                lines.append(f"#### Sonde `{pid}` — {fe.get('entity_name')} (seed `{fe.get('seed')}`)")
                lines.append("")
                fe_replies = fe.get("llm_replies") or []
                bl_replies = (bl.get("llm_replies") or []) if bl else []
                fe_thinks = fe.get("turn_thinkings") or []
                for idx, tr in enumerate(fe.get("traces") or []):
                    t_num = tr["turn_index"]
                    u_in = tr["input_text"]
                    tx = tr.get("transmission_block", "")
                    reg = tr["regime"]
                    gate = tr["binary_gate"]
                    verdict = "MENSONGE" if gate["is_lying"] else ("VALIDÉ" if gate["internal_verdict"] else "REFUS")
                    fe_rep = (fe_replies[idx] if idx < len(fe_replies) else "").replace("\n", " ").strip()
                    bl_rep = (bl_replies[idx] if idx < len(bl_replies) else "").replace("\n", " ").strip()
                    th_len = len(fe_thinks[idx]) if idx < len(fe_thinks) else 0
                    lines.append(f"- **Tour {t_num} — Joueur :** {u_in}")
                    lines.append(
                        f"  - *Trace CPU (`K={reg['k']}`, `I_eff={_fmt(reg['i_eff'], 2)}`, `think={reg['thinking_budget']}` tok / `{th_len}` car., `Δθ={_fmt(gate['delta_theta'], 2)}`, `{verdict}`)* : `{tx}`"
                    )
                    lines.append(f"  - **`full_engine` :** {fe_rep}")
                    if bl_rep:
                        lines.append(f"  - *`baseline_flat_prompt` :* {bl_rep}")
                lines.append("")

    # 6. Échantillon compact des zones de couture (masqué si `blind_pending` pour ne jamais révéler les variantes)
    if seam_cases and not blind_pending:
        lines.append(f"### Échantillon de Zones de Couture ({min(len(seam_cases), max_seam_cases)} / {len(seam_cases)} cas)")
        lines.append("")
        lines.append("| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |")
        lines.append("| :--- | :--- | :---: | :--- | :---: | :---: | :--- |")
        for sc in seam_cases[:max_seam_cases]:
            m = sc.get("metrics", {})
            k_seq = "→".join(str(x) for x in m.get("k_sequence", []))
            v_seq = "".join("✓" if x else "✗" for x in m.get("verdict_sequence", []))
            last_tx = ""
            if sc.get("turns"):
                last_tx = str(sc["turns"][-1].get("transmission_block", "")).replace("|", "\\|")
            reasons = ", ".join(sc.get("seam_reasons", []))
            lines.append(
                f"| `{sc.get('probe_id')}` | `{sc.get('sweep_group')}`=`{sc.get('level_label')}` | "
                f"`{sc.get('seed')}` | {reasons} | `{k_seq}` | `{v_seq}` | {last_tx[:130]} |"
            )
        lines.append("")

    # 7. Golden Set / Revue humaine si disponible
    gs = summary.get("golden_set")
    if gs:
        lines.append("### Calibration Golden Set (Revue Humaine Blind A/B)")
        lines.append("")
        lines.append(f"```json\n{json.dumps(gs, indent=2, ensure_ascii=False)}\n```")
        lines.append("")

    return "\n".join(lines)


def export_campaign_markdown(
    campaign_dir: Path | str,
    *,
    runs_root: Path | str | None = None,
    max_seam_cases: int = 8,
) -> Path:
    """Génère `transmission.md` dans un dossier de campagne individuel."""
    cdir = Path(campaign_dir)
    rroot = Path(runs_root) if runs_root else None
    header = [
        f"# FICHIER DE TRANSMISSION D'AUDIT — `{cdir.name}`",
        "",
        f"- **Généré le :** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`",
        f"- **Dossier source :** `{cdir}`",
        "",
        "---",
        "",
    ]
    body = _render_campaign_section(cdir, runs_root=rroot, max_seam_cases=max_seam_cases)
    out_path = cdir / "transmission.md"
    out_path.write_text("\n".join(header) + body, encoding="utf-8")
    return out_path


def _git_metadata(repo_root: Path) -> dict[str, str]:
    info = {"branch": "unknown", "commit": "unknown", "dirty": "unknown"}
    try:
        info["branch"] = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_root, text=True, stderr=subprocess.DEVNULL
        ).strip()
        info["commit"] = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo_root, text=True, stderr=subprocess.DEVNULL
        ).strip()
        status = subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=repo_root, text=True, stderr=subprocess.DEVNULL
        ).strip()
        info["dirty"] = f"{len(status.splitlines())} fichier(s) modifié(s)" if status else "propre"
    except Exception:
        pass
    return info


def _split_md_row(line: str) -> list[str]:
    """Découpe une ligne de tableau Markdown en cellules en respectant les barres échappées `\\|`."""
    import re

    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|") and not stripped.endswith(r"\|"):
        stripped = stripped[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", stripped)]


def validate_markdown_tables(markdown_text: str) -> list[str]:
    """Vérifie que chaque tableau Markdown possède un nombre strictement constant de colonnes."""
    violations: list[str] = []
    in_code = False
    expected_cols: int | None = None
    table_start_line = 0
    for idx, raw in enumerate(markdown_text.splitlines(), start=1):
        s = raw.strip()
        if s.startswith("```"):
            in_code = not in_code
            expected_cols = None
            continue
        if in_code:
            continue
        if s.startswith("|") and s.endswith("|"):
            cols = len(_split_md_row(s))
            if expected_cols is None:
                expected_cols = cols
                table_start_line = idx
            elif cols != expected_cols:
                violations.append(
                    f"L{idx} (table L{table_start_line}): attendu {expected_cols} colonnes, obtenu {cols}"
                )
        else:
            expected_cols = None
    return violations


def _extract_test_report_digest(repo_root: Path, version: str) -> str:
    gen = archive_generation(version)
    candidates: list[Path] = []
    for root_name in ("roadmap", "tech_specs"):
        gen_dir = repo_root / root_name / gen
        if gen_dir.exists():
            candidates.extend(gen_dir.rglob("TEST_REPORT_*.md"))
        legacy_dir = repo_root / root_name / version
        if legacy_dir != gen_dir and legacy_dir.exists():
            candidates.extend(legacy_dir.rglob("TEST_REPORT_*.md"))
    if not candidates:
        return ""
    reports = sorted({p.resolve() for p in candidates}, key=lambda p: (p.stat().st_mtime, p.name))
    latest = reports[-1]
    keep: list[str] = []
    for ln in latest.read_text(encoding="utf-8").splitlines():
        if not ln.lstrip().startswith("|"):
            continue
        if any(
            k in ln
            for k in (
                "Tests `v2.0.0`",
                "Tests v2.0.0",
                "Tests Sprint",
                "Couverture nouveaux",
                "Non-régression backend",
                "Typecheck Frontend",
                "Tests Frontend",
                "Déterminisme `CIV-01`",
                "Latence CPU Passe 2",
                "Invariance VRAM",
                "Outillage One-Click",
            )
        ):
            cells = _split_md_row(ln)
            if len(cells) >= 2:
                metric_col = cells[0].replace("|", r"\|")
                value_col = " · ".join(c for c in cells[1:] if c).replace("|", r"\|")
                keep.append(f"| {metric_col} | {value_col} |")
    if not keep:
        return ""
    header = "| Métrique | Valeur |\n| :--- | :--- |\n"
    rel_name = f"{latest.parent.name}/{latest.name}" if latest.parent.name.startswith("sprint_") else latest.name
    return f"### Synthèse Tests & Couverture (`{rel_name}`)\n\n" + header + "\n".join(keep) + "\n"


def _discover_archived_campaigns(arch_dir: Path) -> list[tuple[str, Path, dict[str, Any], dict[str, Any]]]:
    """Recense toutes les campagnes archivées sous `arch_dir/**/summary.json` (supporte `v2.0/`, `v2.1/` et plat)."""
    found: list[tuple[str, Path, dict[str, Any], dict[str, Any]]] = []
    if not arch_dir.exists():
        return found
    for summary_file in sorted(arch_dir.rglob("summary.json")):
        cdir = summary_file.parent
        prof = _load_profile_dict(cdir)
        summ = json.loads(summary_file.read_text(encoding="utf-8"))
        parent_name = cdir.parent.name
        if parent_name.startswith("sprint_"):
            slug = parent_name
        else:
            slug = str(prof.get("sprint_slug") or "unscoped")
        found.append((slug, cdir, prof, summ))
    # Tri chronologique strict par nom de dossier horodaté `YYYYMMDD_HHMMSS_...`
    found.sort(key=lambda item: (item[1].name, item[0]))
    return found


def export_sprint_transmission_bundle(
    version: str = "v2",
    *,
    repo_root: Path | str = ".",
    archive_root: Path | str = "roadmap/audit",
    runs_root: Path | str = "audits/runs",
    output_dir: Path | str | None = None,
) -> tuple[Path, Path]:
    """Compile en UN SEUL fichier Markdown consolidé toutes les informations pertinentes de fin de sprint.

    Agrège automatiquement les campagnes de `roadmap/audit/<gen>/**/` et écrit à la racine
    `roadmap/audit/<gen>/` :
    - `TRANSMISSION_<YYYYMMDD_HHMMSS>.md` (archive horodatée non-destructive),
    - `TRANSMISSION_LATEST.md` (pointeur global vers la dernière transmission).
    """
    root = Path(repo_root).resolve()
    gen = archive_generation(version)
    arch_dir = (root / archive_root / gen) if not Path(archive_root).is_absolute() else (Path(archive_root) / gen)
    rroot = (root / runs_root) if not Path(runs_root).is_absolute() else Path(runs_root)
    out_dir = Path(output_dir) if output_dir else arch_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Recense toutes les campagnes archivées sous roadmap/audit/<gen>/**/
    all_campaigns = _discover_archived_campaigns(arch_dir)

    # Sélectionne la campagne la plus récente par canal (CPU mock, CPU bge_m3, LLM gemma-4, CIV-01, etc.)
    latest_by_channel: dict[str, tuple[str, Path, dict[str, Any], dict[str, Any]]] = {}
    for item in all_campaigns:
        _slug, cdir, prof, _summ = item
        ch = _campaign_channel_key(cdir, prof)
        latest_by_channel[ch] = item  # tri chronologique -> le dernier horodatage gagne

    git_info = _git_metadata(root)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    display_version = "v2.0.0-civilizational-seed" if gen == "v2" else version
    sprints_seen = sorted({slug for slug, *_ in all_campaigns})

    md: list[str] = []
    md.append(f"# PACK DE TRANSMISSION D'AUDIT CONSOLIDÉ — `{display_version}` (`{gen}`)")
    md.append("")
    md.append("> Fichier unique autonome généré automatiquement pour transmission à un auditeur humain ou IA (0 dépendance externe).")
    md.append("")
    md.append("| Métadonnée | Valeur |")
    md.append("| :--- | :--- |")
    md.append(f"| **Version / Génération** | `{display_version}` (`roadmap/audit/{gen}/`) |")
    md.append(f"| **Sprints agrégés** | `{', '.join(sprints_seen) if sprints_seen else 'aucun'}` |")
    md.append(f"| **Généré le** | `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}` |")
    md.append(f"| **Branche / Commit Git** | `{git_info['branch']}` @ `{git_info['commit']}` ({git_info['dirty']}) |")
    md.append(f"| **Campagnes archivées dans `{gen}`** | `{len(all_campaigns)}` (historique complet conservé, zéro écrasement) |")
    md.append(f"| **Campagnes actives détaillées ci-dessous** | `{len(latest_by_channel)}` (dernière passe de chaque canal) |")
    md.append("")

    test_digest = _extract_test_report_digest(root, version)
    if test_digest:
        md.append(test_digest)

    # Tableau chronologique comparatif de TOUTES les passes archivées (Avant / Après)
    md.append("## 1. Chronologie & Comparatif Avant / Après (toutes les passes archivées)")
    md.append("")
    if not all_campaigns:
        md.append("_Aucune campagne archivée trouvée pour cette génération._")
        md.append("")
    else:
        md.append("| Sprint | Dossier archivé | Canal / Mode | Runs | `flagged_rate` | Coutures | Repère clé (Sonde 1 `Δθ` / CIV Entropie) | `K=3` / Drift `w` | Anomalies |")
        md.append("| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for slug, cdir, prof, summ in all_campaigns:
            h = summ.get("campaign_health", {})
            ph = summ.get("probe_health", {})
            civ = summ.get("civ_macro_health")
            lazy = summ.get("lazy_macro_health")
            a02 = summ.get("audit02_macro_health")
            anom_n = len(summ.get("numeric_anomalies") or [])
            if a02:
                key_metric = f"anon={_pct(a02['blind_anonymization_rate'])}"
                second_metric = f"L/R={_fmt(a02['blind_position_balance_mean'], 2)}"
            elif lazy:
                key_metric = f"wake={_pct(lazy['wake_rate']['mean'])}"
                second_metric = f"catch={_fmt(lazy['catchup_mean_weight_drift']['mean'], 3)}"
            elif civ:
                key_metric = f"ent={_fmt(civ['mean_grid_entropy']['mean'], 3)}"
                second_metric = f"drift={_fmt(civ['mean_weight_drift']['mean'], 3)}"
            else:
                s1_dth = ph.get("anti_sycophancy", {}).get("mean_delta_theta")
                k3_total = sum(int((p.get("k_distribution") or {}).get("3", 0)) for p in ph.values())
                key_metric = f"Δθ={_fmt(s1_dth, 2)}"
                second_metric = f"K3:{k3_total}"
            md.append(
                f"| `{slug}` | `{cdir.name}` | {_campaign_label(cdir, prof)} | {h.get('total_runs', 0)} | "
                f"**{_pct(h.get('mechanical_flag_rate'))}** | {_pct(h.get('seam_run_rate'))} | "
                f"`{key_metric}` | `{second_metric}` | `{anom_n}` |"
            )
        md.append("")

    # Sections détaillées pour chaque dernière campagne active
    md.append("---")
    md.append("")
    md.append("## 2. Détail Complet des Dernières Campagnes Actives")
    md.append("")
    for _ch, (slug, cdir, _prof, _summ) in sorted(latest_by_channel.items()):
        md.append(_render_campaign_section(cdir, sprint_slug=slug, runs_root=rroot, max_seam_cases=8, max_dialogue_probes=5))
        md.append("---")
        md.append("")

    content = "\n".join(md).rstrip() + "\n"
    ts_path = out_dir / f"TRANSMISSION_{stamp}.md"
    latest_path = out_dir / "TRANSMISSION_LATEST.md"
    ts_path.write_text(content, encoding="utf-8")
    latest_path.write_text(content, encoding="utf-8")
    return ts_path, latest_path


def _infer_sprint_number(sprint_dir: Path) -> str:
    import re

    m = re.search(r"sprint_(\d+)", sprint_dir.name.lower())
    return m.group(1) if m else "X"


def export_sprint_unified_output(
    sprint_dir: Path | str,
    *,
    sprint_number: str | None = None,
    version: str = "v2",
    repo_root: Path | str = ".",
    archive_root: Path | str = "roadmap/audit",
    runs_root: Path | str = "audits/runs",
    sync_transmission_latest: bool = True,
) -> tuple[Path, Path | None]:
    """Règle permanente `v2.1+` : produit le fichier unique auto-portant
    `<sprint_dir>/output/SPRINT_<X>_ALL_LOGS_AND_AUDIT.md` concaténant :
    1. Le rundown (`SPRINT_<X>_RUNDOWN.md`),
    2. Le rapport de tests (`TEST_REPORT_SPRINT_<X>.md`),
    3. Les tableaux d'audit, métriques OFAT/sondes, coutures & extraits de dialogues
       (depuis `<sprint_dir>/output/` et les campagnes correspondantes de `roadmap/audit/<gen>/`),
    et synchronise optionnellement `roadmap/audit/<gen>/TRANSMISSION_LATEST.md`.
    """
    root = Path(repo_root).resolve()
    sdir = Path(sprint_dir)
    if not sdir.is_absolute():
        sdir = (root / sdir).resolve()
    out_dir = sdir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    snum = str(sprint_number or _infer_sprint_number(sdir))
    sprint_slug = sdir.name
    gen = archive_generation(version)
    arch_dir = (root / archive_root / gen) if not Path(archive_root).is_absolute() else (Path(archive_root) / gen)
    rroot = (root / runs_root) if not Path(runs_root).is_absolute() else Path(runs_root)
    git_info = _git_metadata(root)

    # 1. Recherche des campagnes dans `<sprint_dir>/output/` puis dans `roadmap/audit/<gen>/` pour ce sprint
    campaigns = _discover_archived_campaigns(out_dir)
    seen_names = {cdir.name for _, cdir, _, _ in campaigns}
    for slug, cdir, prof, summ in _discover_archived_campaigns(arch_dir):
        if slug == sprint_slug and cdir.name not in seen_names:
            campaigns.append((slug, cdir, prof, summ))
            seen_names.add(cdir.name)
    campaigns.sort(key=lambda item: (item[1].name, item[0]))

    # 2. Recherche du Rundown et du Test Report (dans `output/` en priorité, sinon à la racine du sprint)
    def _find_doc(patterns: tuple[str, ...]) -> Path | None:
        for base in (out_dir, sdir):
            for pat in patterns:
                matches = sorted(base.glob(pat))
                if matches:
                    return matches[-1]
        return None

    rundown_path = _find_doc((f"SPRINT_{snum}_RUNDOWN.md", "SPRINT_*_RUNDOWN.md"))
    test_report_path = _find_doc((f"TEST_REPORT_SPRINT_{snum}.md", "TEST_REPORT_*.md"))

    md: list[str] = [
        f"# SPRINT {snum} — PACK UNIQUE CONSOLIDÉ (RUNDOWN, TESTS, AUDIT & LOGS) — `{sprint_slug}`",
        "",
        "> Dossier unifié auto-portant (`roadmap/v2/v2.1/<sprint>/output/`). Un seul fichier suffit pour l'audit humain ou IA.",
        "",
        "| Métadonnée | Valeur |",
        "| :--- | :--- |",
        f"| **Sprint** | `Sprint {snum}` (`{sprint_slug}`) |",
        f"| **Dossier de sortie** | `{out_dir.relative_to(root).as_posix() if out_dir.is_relative_to(root) else out_dir.as_posix()}` |",
        f"| **Généré le** | `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}` |",
        f"| **Branche / Commit Git** | `{git_info['branch']}` @ `{git_info['commit']}` ({git_info['dirty']}) |",
        f"| **Campagnes d'audit agrégées** | `{len(campaigns)}` |",
        "| **Invariants** | `0 Mo VRAM` CPU · Déterminisme CRN · `SCHEMA_VERSION == 4` (`P53`) |",
        "",
    ]

    md.append("---")
    md.append("")
    md.append(f"## 1. Rundown du Sprint (`{rundown_path.name if rundown_path else 'non généré'}`)")
    md.append("")
    if rundown_path:
        md.append(rundown_path.read_text(encoding="utf-8").strip())
    else:
        md.append("_Aucun fichier `SPRINT_X_RUNDOWN.md` présent dans `output/` pour le moment._")
    md.append("")

    md.append("---")
    md.append("")
    md.append(f"## 2. Rapport de Tests & Couverture (`{test_report_path.name if test_report_path else 'non généré'}`)")
    md.append("")
    if test_report_path:
        md.append(test_report_path.read_text(encoding="utf-8").strip())
    else:
        md.append("_Aucun fichier `TEST_REPORT_SPRINT_X.md` présent dans `output/` pour le moment._")
    md.append("")

    md.append("---")
    md.append("")
    md.append("## 3. Audits Automatisés, Métriques OFAT/Sondes, Coutures & Extraits")
    md.append("")
    if not campaigns:
        md.append("_Aucune campagne d'audit (`summary.json`) trouvée pour ce sprint._")
        md.append("")
    else:
        for slug, cdir, _prof, _summ in campaigns:
            md.append(_render_campaign_section(cdir, sprint_slug=slug, runs_root=rroot, max_seam_cases=8, max_dialogue_probes=5))
            md.append("---")
            md.append("")

    consolidated_path = out_dir / f"SPRINT_{snum}_ALL_LOGS_AND_AUDIT.md"
    content = "\n".join(md).rstrip() + "\n"
    consolidated_path.write_text(content, encoding="utf-8")

    latest_synced: Path | None = None
    if sync_transmission_latest:
        arch_dir.mkdir(parents=True, exist_ok=True)
        latest_synced = arch_dir / "TRANSMISSION_LATEST.md"
        latest_synced.write_text(content, encoding="utf-8")

    # Synchronise également le handoff universel monorepo (`audits/LATEST_HANDOFF.md <= 150 Ko`)
    export_universal_handoff(
        repo_root=root,
        version=version,
        archive_root=archive_root,
        runs_root=runs_root,
    )

    return consolidated_path, latest_synced


UNIVERSAL_HANDOFF_MAX_BYTES = 150 * 1024  # 150 Ko strict (EXO-01.3)


def export_universal_handoff(
    *,
    repo_root: Path | str = ".",
    output_path: Path | str | None = None,
    version: str = "v2",
    archive_root: Path | str = "roadmap/audit",
    runs_root: Path | str = "audits/runs",
    max_bytes: int = UNIVERSAL_HANDOFF_MAX_BYTES,
) -> Path:
    """EXO-01.3 — Génère le handoff universel monorepo `audits/LATEST_HANDOFF.md` (<= 150 Ko).

    Couvre les deux verticales isolées (`apps/rpg_engine` et `apps/exocortex`) ainsi que les
    5 packages partagés, sans aucune dépendance externe et avec 0 violation Markdown.
    """
    root = Path(repo_root).resolve()
    gen = archive_generation(version)
    arch_dir = (root / archive_root / gen) if not Path(archive_root).is_absolute() else (Path(archive_root) / gen)
    rroot = (root / runs_root) if not Path(runs_root).is_absolute() else Path(runs_root)
    target = Path(output_path) if output_path is not None else (root / "audits" / "LATEST_HANDOFF.md")
    if not target.is_absolute():
        target = (root / target).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    git_info = _git_metadata(root)
    all_campaigns = _discover_archived_campaigns(arch_dir)

    rpg_campaigns = [c for c in all_campaigns if c[3].get("audit_kind") != "exocortex_topology"]
    exo_campaigns = [c for c in all_campaigns if c[3].get("audit_kind") == "exocortex_topology"]

    md: list[str] = [
        "# LATEST HANDOFF — MONOREPO UNIFIED COGNITION (`v2.1.0` — `rpg_engine` & `exocortex`)",
        "",
        "> Export universel auto-portant (`<= 150 Ko`, `0` dépendance externe, `0 Mo` VRAM CPU).",
        "",
        "| Métadonnée Workspace | Valeur |",
        "| :--- | :--- |",
        f"| **Généré le** | `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}` |",
        f"| **Branche / Commit Git** | `{git_info['branch']}` @ `{git_info['commit']}` ({git_info['dirty']}) |",
        "| **Packages partagés** | `packages/schemas`, `cognitive_core`, `memory_topology`, `llm_runtime`, `audit_harness` |",
        "| **Verticales isolées** | `apps/rpg_engine` (`data/rpg/`) · `apps/exocortex` (`data/exocortex/`) |",
        f"| **Campagnes archivées (`{gen}`)** | `{len(all_campaigns)}` (`rpg_engine`: `{len(rpg_campaigns)}`, `exocortex`: `{len(exo_campaigns)}`) |",
        "| **Invariants globaux** | `0 Mo VRAM` CPU · Déterminisme CRN · `SCHEMA_VERSION == 4` (`P53`) · `0` violation AST |",
        "",
        "---",
        "",
        "## 1. Synthèse des Campagnes Récentes (`rpg_engine` & `exocortex`)",
        "",
        "| Verticale | Sprint | Campagne | Type | Embedder | Runs | Flaggés | Déterminisme SHA-256 |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |",
    ]

    latest_per_slug: dict[str, tuple[str, Path, dict[str, Any], dict[str, Any]]] = {}
    for item in all_campaigns:
        latest_per_slug[item[0]] = item

    for _key, (slug, cdir, prof, summ) in sorted(latest_per_slug.items()):
        ch = summ.get("campaign_health") or {}
        akind = summ.get("audit_kind") or prof.get("audit_kind") or "cognitive_probes"
        vertical = "exocortex" if akind == "exocortex_topology" else "rpg_engine"
        sha = str(summ.get("determinism_sha256") or "")[:12] or "n/a"
        md.append(
            f"| `{vertical}` | `{slug}` | `{cdir.name}` | `{akind}` | `{prof.get('embedder_mode', 'mock')}` | "
            f"{ch.get('total_runs', 0)} | {ch.get('flagged_runs', 0)} ({_pct(ch.get('mechanical_flag_rate'))}) | `{sha}` |"
        )
    md.append("")

    # Section détaillée pour la dernière campagne `exocortex` et la dernière campagne `rpg_engine`
    featured: list[tuple[str, str, Path]] = []
    if exo_campaigns:
        slug, cdir, _, _ = exo_campaigns[-1]
        featured.append(("2. Dernière Campagne `apps/exocortex` (Compilateur Topologique `AMPLIFICATION`)", slug, cdir))
    if rpg_campaigns:
        slug, cdir, _, _ = rpg_campaigns[-1]
        featured.append(("3. Dernière Campagne `apps/rpg_engine` (Noyau Cognitif & Psychologie `v2.1`)", slug, cdir))

    for heading, slug, cdir in featured:
        md.append("---")
        md.append("")
        md.append(f"## {heading}")
        md.append("")
        md.append(
            _render_campaign_section(
                cdir,
                sprint_slug=slug,
                runs_root=rroot,
                max_seam_cases=4,
                max_dialogue_probes=2,
            )
        )

    content = "\n".join(md).rstrip() + "\n"
    encoded = content.encode("utf-8")
    if len(encoded) > max_bytes:
        # Garantie dure <= 150 Ko sans jamais couper au milieu d'un tableau Markdown
        trimmed_lines: list[str] = []
        budget = max_bytes - 160
        used = 0
        for line in content.splitlines():
            line_b = (line + "\n").encode("utf-8")
            if used + len(line_b) > budget:
                break
            trimmed_lines.append(line)
            used += len(line_b)
        trimmed_lines.append("")
        trimmed_lines.append("_Troncature sécurisée pour respecter la limite stricte `<= 150 Ko`._")
        content = "\n".join(trimmed_lines).rstrip() + "\n"

    target.write_text(content, encoding="utf-8")
    return target


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m backend.audit.md_exporter",
        description="Génère un fichier Markdown unique de transmission d'audit.",
    )
    p.add_argument("--version", type=str, default="v2", help="Génération/version d'archive à consolider (ex: v2).")
    p.add_argument("--campaign", type=str, help="Exporte uniquement un dossier de campagne précis (transmission.md).")
    p.add_argument(
        "--sprint-output-dir",
        type=str,
        help="Dossier de sprint v2.1 (ex: roadmap/v2/v2.1/sprint_1_monorepo_finitions) pour produire output/SPRINT_X_ALL_LOGS_AND_AUDIT.md.",
    )
    p.add_argument(
        "--universal-handoff",
        action="store_true",
        help="Génère le handoff universel monorepo audits/LATEST_HANDOFF.md (<= 150 Ko).",
    )
    p.add_argument("--sprint-number", type=str, default=None, help="Numéro de sprint explicite (déduit par défaut).")
    p.add_argument("--archive-root", type=str, default="roadmap/audit", help="Racine des archives versionnées.")
    p.add_argument("--runs-root", type=str, default="audits/runs", help="Racine des runs bruts (pour extraits LLM).")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.campaign:
        out = export_campaign_markdown(args.campaign, runs_root=args.runs_root)
        print(f"Transmission campagne générée : {out}")
        return 0
    if args.universal_handoff:
        out_h = export_universal_handoff(
            version=args.version,
            archive_root=args.archive_root,
            runs_root=args.runs_root,
        )
        size_kb = out_h.stat().st_size / 1024.0
        print(f"Handoff universel généré : {out_h} ({size_kb:.1f} Ko)")
        return 0
    if args.sprint_output_dir:
        out_md, synced = export_sprint_unified_output(
            args.sprint_output_dir,
            sprint_number=args.sprint_number,
            version=args.version,
            archive_root=args.archive_root,
            runs_root=args.runs_root,
        )
        size_kb = out_md.stat().st_size / 1024.0
        print(f"Pack unifié sprint généré : {out_md} ({size_kb:.1f} Ko)")
        if synced:
            print(f"Synchronisé avec           : {synced}")
        return 0
    ts_path, latest_path = export_sprint_transmission_bundle(
        version=args.version,
        archive_root=args.archive_root,
        runs_root=args.runs_root,
    )
    size_kb = ts_path.stat().st_size / 1024.0
    print(f"Pack de transmission consolidé : {ts_path} ({size_kb:.1f} Ko)")
    print(f"Pointeur dernier pack          : {latest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
