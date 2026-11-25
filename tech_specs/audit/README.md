# ARCHIVE DES RAPPORTS D'AUDIT AUTOMATISÉS (PAR VERSION)

Ce dossier centralise les **rapports d'audit automatisés consolidés** de chaque version du projet, afin d'assurer la traçabilité historique et la comparaison inter-versions sans saturer le dépôt avec les journaux bruts (`runs.jsonl`, conservés localement dans `audits/runs/<YYYYMMDD_HHMMSS>_<audit_id>/`).

Chaque dossier de campagne archivé ici contient les artefacts compacts exploitables par un humain ou un auditeur IA :
* `report.html` — rapport interactif autonome hors-ligne (Synthèse, Diff apparié, Arène Blind A/B, Radiographie SVG de coutures),
* `summary.json` — métriques agrégées, `p95`/`p99`, bascules de régime, interactions 2D et diagnostics,
* `seam_cases_sample.jsonl` — échantillon compact des cas limites / zones de couture,
* `profile.yaml` — profil déclaratif exact exécuté,
* `pytest_summary.txt` — synthèse `pytest` / couverture associée (le cas échéant).

---

## Index par version

### `v2.0.0-civilizational-seed` (Jalon `V2-J1` — Sprint 1)

| Campagne | Type | Volume | Résumé | Dossier archivé |
| :--- | :--- | :---: | :--- | :--- |
| **`sprint1_cpu_calibration`** | CPU pur (`ofat_and_2d`, 13 HPs + 3 grilles 2D, 12 seeds) | 5 520 runs | `4 FORTE_INFLUENCE`, `4 SEAM_CRITICAL`, `3 INSTABLE`, `2 CANDIDAT_GEL`, 0 Mo VRAM | [v2.0.0-civilizational-seed/sprint1_cpu_calibration/](v2.0.0-civilizational-seed/sprint1_cpu_calibration/) |
| **`sprint1_gemma4_blind_ab`** | Passe 2 réelle `gemma-4` + `bge-m3` (`ablation`, 4 variantes × 4 seeds × 5 sondes) | 80 runs (240 tours LLM) | Exécution complète ; a mis en évidence la fuite `<|channel>thought` et la polarité Sonde 1 à corriger avant `V2-J1` | [v2.0.0-civilizational-seed/sprint1_gemma4_blind_ab/](v2.0.0-civilizational-seed/sprint1_gemma4_blind_ab/) |

### Versions antérieures (`v1.0.0` à `v1.4.0` — Audits UI & Essais Réels)

Les audits UI et essais réels des jalons `M5` à `M9` restent archivés dans leurs dossiers historiques respectifs sous `tech_specs/` :
* `v1.0.0-MVP` : `../v1.0.0-MVP_ui_audit/` & `../M5_v1.0.0-MVP/benchmark_results.json`
* `v1.1.0-themes` : `../v1.1.0-themes_ui_audit/`
* `v1.2.0-bgm` : `../v1.2.0-bgm_ui_audit/` & `../M7_v1.2.0-bgm/real_bgm_results.json`
* `v1.3.0-cognition` : `../v1.3.0-cognition_ui_audit/` & `../M8_v1.3.0-cognition/real_cognition_results.json`
* `v1.4.0-extensions` : `../v1.4.0-extensions_ui_audit/` & `../M9_v1.4.0-extensions/real_extensions_results.json`

---

## Archivage automatique

À partir de `v2.0.0`, chaque exécution via `python -m backend.audit.cli` ou `RUN_V2_AUDIT.bat` synchronise automatiquement les livrables compacts (`profile.yaml`, `summary.json`, `seam_cases_sample.jsonl`, `report.html`) dans `tech_specs/audit/<version>/<audit_id>/` (désactivable via `--no-archive`).
