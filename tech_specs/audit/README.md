# ARCHIVE DES RAPPORTS D'AUDIT AUTOMATISÉS (PAR VERSION)

Ce dossier centralise les **rapports d'audit automatisés consolidés** de chaque version du projet, afin d'assurer la traçabilité historique et la comparaison inter-versions sans saturer le dépôt avec les journaux bruts (`runs.jsonl`, conservés localement dans `audits/runs/<YYYYMMDD_HHMMSS>_<audit_id>/`).

Chaque dossier de campagne archivé ici porte un **horodatage unique non-destructif** (`<YYYYMMDD_HHMMSS>_<audit_id>/` — aucun rapport antérieur n'est jamais écrasé) et contient les artefacts compacts exploitables par un humain ou un auditeur IA :
* `report.html` — rapport interactif autonome hors-ligne (Synthèse, Diff apparié, Arène Blind A/B, Radiographie SVG de coutures),
* `summary.json` — métriques agrégées, `p95`/`p99`, bascules de régime, interactions 2D et diagnostics,
* `seam_cases_sample.jsonl` — échantillon compact des cas limites / zones de couture,
* `transmission.md` — condensé Markdown autonome de la campagne,
* `profile.yaml` — profil déclaratif exact exécuté.

En fin de sprint ou de boucle de correction, **`EXPORT_AUDIT_MD.bat`** (ou `RUN_V2_AUDIT.bat -Mode export-md`) génère le **fichier unique consolidé** `TRANSMISSION_<YYYYMMDD_HHMMSS>.md` (+ `TRANSMISSION_LATEST.md`) regroupant la chronologie avant/après, tous les KPI, les tables OFAT/2D/ablations, la santé par sonde, les coutures et les extraits LLM appariés.

---

## Index par version

### `v2.0.0-civilizational-seed` (Jalon `V2-J1` — Sprint 1 & Boucle Correction 1)

* **Pack unique consolidé (prêt à transmettre) :** [TRANSMISSION_LATEST.md](v2.0.0-civilizational-seed/TRANSMISSION_LATEST.md)

| Passe | Dossier archivé (horodaté, non-destructif) | Type | Volume | Résumé |
| :--- | :--- | :--- | :---: | :--- |
| **Passe 1 (initiale)** | [20261125_034745_sprint1_cpu_calibration/](v2.0.0-civilizational-seed/20261125_034745_sprint1_cpu_calibration/) | CPU `mock` (pré-Correction 1) | 5 520 runs | Audit initial : `4 FORTE_INFLUENCE`, `4 SEAM_CRITICAL`, `3 INSTABLE`, `2 CANDIDAT_GEL`, `p05 I_eff = 0,011` |
| **Passe 1 (initiale)** | [20261125_034818_sprint1_gemma4_blind_ab/](v2.0.0-civilizational-seed/20261125_034818_sprint1_gemma4_blind_ab/) | `gemma-4` + `bge-m3` (pré-Correction 1) | 80 runs | Audit initial : `flagged_rate = 80–100 %` sur variantes cognitives (fuite `<|channel>thought`), Sonde 1 `Δθ = +0,17` |
| **Correction 1** | [20261125_050725_sprint1_cpu_calibration_bge_m3/](v2.0.0-civilizational-seed/20261125_050725_sprint1_cpu_calibration_bge_m3/) | CPU contrôle réel `bge-m3` (100 % des 5 sondes) | 5 220 runs | **`0,0 %` flagged** · `5 FORTE_INFLUENCE`, `5 SEAM_CRITICAL`, `0 INSTABLE`, `2 CANDIDAT_GEL` · Sonde 1 `Δθ = -0,82` · `K=3` (986 tours) |
| **Correction 1** | [20261125_050746_sprint1_cpu_calibration/](v2.0.0-civilizational-seed/20261125_050746_sprint1_cpu_calibration/) | CPU `mock` (12 HPs OFAT + 3 grilles 2D) | 5 220 runs | **`0,0 %` flagged** · `0` anomalie · `4 FORTE_INFLUENCE`, `5 SEAM_CRITICAL`, `3 INSTABLE`, `0 CANDIDAT_GEL` · `K=3` (3 269 tours) |
| **Correction 1** | [20261125_052736_sprint1_gemma4_blind_ab/](v2.0.0-civilizational-seed/20261125_052736_sprint1_gemma4_blind_ab/) | `gemma-4` + `bge-m3` réel (Blind A/B) | 80 runs (240 tours) | **`0,0 %` flagged (`80/80 passed`)** · `0` fuite thought · `0` troncature · Sonde 1 `Δθ = -0,79` (100 % refus) |

### Versions antérieures (`v1.0.0` à `v1.4.0` — Audits UI & Essais Réels)

Les audits UI et essais réels des jalons `M5` à `M9` restent archivés dans leurs dossiers historiques respectifs sous `tech_specs/` :
* `v1.0.0-MVP` : `../v1.0.0-MVP_ui_audit/` & `../M5_v1.0.0-MVP/benchmark_results.json`
* `v1.1.0-themes` : `../v1.1.0-themes_ui_audit/`
* `v1.2.0-bgm` : `../v1.2.0-bgm_ui_audit/` & `../M7_v1.2.0-bgm/real_bgm_results.json`
* `v1.3.0-cognition` : `../v1.3.0-cognition_ui_audit/` & `../M8_v1.3.0-cognition/real_cognition_results.json`
* `v1.4.0-extensions` : `../v1.4.0-extensions_ui_audit/` & `../M9_v1.4.0-extensions/real_extensions_results.json`

---

## Archivage automatique & Export Markdown

À partir de `v2.0.0` (DoD clause 8), chaque exécution via `python -m backend.audit.cli` ou `RUN_V2_AUDIT.bat` archive automatiquement les livrables compacts (`profile.yaml`, `summary.json`, `seam_cases_sample.jsonl`, `transmission.md`, `report.html`) dans un dossier horodaté `tech_specs/audit/<version>/<YYYYMMDD_HHMMSS>_<audit_id>/` (jamais d'écrasement, désactivable via `--no-archive`), et **`EXPORT_AUDIT_MD.bat`** compile le fichier unique consolidé `TRANSMISSION_LATEST.md` à chaque fin de sprint.
