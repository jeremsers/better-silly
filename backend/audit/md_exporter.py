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

from backend.audit.aggregator import load_runs_jsonl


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

    lines: list[str] = []
    lines.append(f"## Campagne : `{cdir.name}` — {label}")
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

    # 1. Ablations (si présentes)
    ablations = summary.get("ablations") or {}
    if ablations:
        lines.append("### Ablations & Blind A/B")
        lines.append("")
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

    # 4. Santé par sonde
    probes = summary.get("probe_health") or {}
    if probes:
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

    # 5. Extraits réels de dialogues LLM (comparaison appariée full_engine vs baseline_flat_prompt)
    raw_runs_path = _find_matching_raw_runs(cdir, runs_root)
    if not cpu_only and raw_runs_path is not None:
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

    # 6. Échantillon compact des zones de couture
    if seam_cases:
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


def _extract_test_report_digest(repo_root: Path, version: str) -> str:
    spec_dir = repo_root / "tech_specs" / version
    if not spec_dir.exists():
        return ""
    reports = sorted(spec_dir.glob("TEST_REPORT_*.md"))
    if not reports:
        return ""
    latest = reports[-1]
    keep: list[str] = []
    for ln in latest.read_text(encoding="utf-8").splitlines():
        if not ln.lstrip().startswith("|"):
            continue
        if any(
            k in ln
            for k in (
                "Tests Sprint",
                "Couverture nouveaux",
                "Non-régression backend",
                "Invariance VRAM",
                "Outillage One-Click",
            )
        ):
            keep.append(ln)
    if not keep:
        return ""
    header = "| Métrique | Valeur |\n| :--- | :--- |\n"
    return f"### Synthèse Tests & Couverture (`{latest.name}`)\n\n" + header + "\n".join(keep) + "\n"


def export_sprint_transmission_bundle(
    version: str = "v2.0.0-civilizational-seed",
    *,
    repo_root: Path | str = ".",
    archive_root: Path | str = "tech_specs/audit",
    runs_root: Path | str = "audits/runs",
    output_dir: Path | str | None = None,
) -> tuple[Path, Path]:
    """Compile en UN SEUL fichier Markdown consolidé toutes les informations pertinentes de fin de sprint.

    Retourne `(timestamped_path, latest_path)` :
    - `TRANSMISSION_<YYYYMMDD_HHMMSS>.md` (archive horodatée non-destructive),
    - `TRANSMISSION_LATEST.md` (pointeur vers la dernière transmission de la version).
    """
    root = Path(repo_root).resolve()
    arch_dir = (root / archive_root / version) if not Path(archive_root).is_absolute() else (Path(archive_root) / version)
    rroot = (root / runs_root) if not Path(runs_root).is_absolute() else Path(runs_root)
    out_dir = Path(output_dir) if output_dir else arch_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Recense toutes les campagnes archivées contenant un summary.json
    all_campaigns: list[tuple[Path, dict[str, Any], dict[str, Any]]] = []
    if arch_dir.exists():
        for sub in sorted(arch_dir.iterdir()):
            if sub.is_dir() and (sub / "summary.json").exists():
                prof = _load_profile_dict(sub)
                summ = json.loads((sub / "summary.json").read_text(encoding="utf-8"))
                all_campaigns.append((sub, prof, summ))

    # Sélectionne la campagne la plus récente par canal (CPU mock, CPU bge_m3, LLM gemma-4, etc.)
    latest_by_channel: dict[str, tuple[Path, dict[str, Any], dict[str, Any]]] = {}
    for item in all_campaigns:
        cdir, prof, _summ = item
        ch = _campaign_channel_key(cdir, prof)
        latest_by_channel[ch] = item  # sorted(iterdir) -> le dernier horodatage gagne

    git_info = _git_metadata(root)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    md: list[str] = []
    md.append(f"# PACK DE TRANSMISSION D'AUDIT CONSOLIDÉ — `{version}`")
    md.append("")
    md.append("> Fichier unique autonome généré automatiquement pour transmission à un auditeur humain ou IA (0 dépendance externe).")
    md.append("")
    md.append("| Métadonnée | Valeur |")
    md.append("| :--- | :--- |")
    md.append(f"| **Version / Jalon** | `{version}` |")
    md.append(f"| **Généré le** | `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}` |")
    md.append(f"| **Branche / Commit Git** | `{git_info['branch']}` @ `{git_info['commit']}` ({git_info['dirty']}) |")
    md.append(f"| **Campagnes archivées dans la version** | `{len(all_campaigns)}` (historique complet conservé, zéro écrasement) |")
    md.append(f"| **Campagnes actives détaillées ci-dessous** | `{len(latest_by_channel)}` (dernière passe de chaque canal) |")
    md.append("")

    test_digest = _extract_test_report_digest(root, version)
    if test_digest:
        md.append(test_digest)

    # Tableau chronologique comparatif de TOUTES les passes archivées (Avant / Après)
    md.append("## 1. Chronologie & Comparatif Avant / Après (toutes les passes archivées)")
    md.append("")
    if not all_campaigns:
        md.append("_Aucune campagne archivée trouvée pour cette version._")
        md.append("")
    else:
        md.append("| Dossier archivé | Canal / Mode | Runs | `flagged_rate` | Coutures | Sonde 1 `Δθ` | `K=3` (tours) | Anomalies |")
        md.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for cdir, prof, summ in all_campaigns:
            h = summ.get("campaign_health", {})
            ph = summ.get("probe_health", {})
            s1_dth = ph.get("anti_sycophancy", {}).get("mean_delta_theta")
            k3_total = sum(int((p.get("k_distribution") or {}).get("3", 0)) for p in ph.values())
            anom_n = len(summ.get("numeric_anomalies") or [])
            md.append(
                f"| `{cdir.name}` | {_campaign_label(cdir, prof)} | {h.get('total_runs', 0)} | "
                f"**{_pct(h.get('mechanical_flag_rate'))}** | {_pct(h.get('seam_run_rate'))} | "
                f"{_fmt(s1_dth, 2)} | `{k3_total}` | `{anom_n}` |"
            )
        md.append("")

    # Sections détaillées pour chaque dernière campagne active
    md.append("---")
    md.append("")
    md.append("## 2. Détail Complet des Dernières Campagnes Actives")
    md.append("")
    for _ch, (cdir, _prof, _summ) in sorted(latest_by_channel.items()):
        md.append(_render_campaign_section(cdir, runs_root=rroot, max_seam_cases=8, max_dialogue_probes=5))
        md.append("---")
        md.append("")

    content = "\n".join(md).rstrip() + "\n"
    ts_path = out_dir / f"TRANSMISSION_{stamp}.md"
    latest_path = out_dir / "TRANSMISSION_LATEST.md"
    ts_path.write_text(content, encoding="utf-8")
    latest_path.write_text(content, encoding="utf-8")
    return ts_path, latest_path


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m backend.audit.md_exporter",
        description="Génère un fichier Markdown unique de transmission d'audit.",
    )
    p.add_argument("--version", type=str, default="v2.0.0-civilizational-seed", help="Version d'archive à consolider.")
    p.add_argument("--campaign", type=str, help="Exporte uniquement un dossier de campagne précis (transmission.md).")
    p.add_argument("--archive-root", type=str, default="tech_specs/audit", help="Racine des archives versionnées.")
    p.add_argument("--runs-root", type=str, default="audits/runs", help="Racine des runs bruts (pour extraits LLM).")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.campaign:
        out = export_campaign_markdown(args.campaign, runs_root=args.runs_root)
        print(f"Transmission campagne générée : {out}")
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
