# ARCHIVE DES RAPPORTS D'AUDIT AUTOMATISÉS (`v1` & `v2/sprint_X`)

Ce dossier centralise les **rapports d'audit automatisés consolidés** avec une séparation granulaire **1 dossier par sprint** (`tech_specs/audit/v2/<sprint_slug>/`), afin d'assurer la traçabilité historique sans saturer le dépôt avec les journaux bruts (`runs.jsonl`, conservés localement dans `audits/runs/<YYYYMMDD_HHMMSS>_<audit_id>/`).

Chaque campagne archivée porte un **horodatage unique non-destructif** (`tech_specs/audit/v2/<sprint_slug>/<YYYYMMDD_HHMMSS>_<audit_id>/` — aucun rapport antérieur n'est jamais écrasé) et contient les artefacts compacts exploitables par un humain ou un auditeur IA :
* `report.html` — rapport interactif autonome hors-ligne (Synthèse, Diff apparié, Arène Blind A/B, Radiographie SVG de coutures),
* `summary.json` — métriques agrégées, `p95`/`p99`, bascules de régime, interactions 2D et diagnostics,
* `seam_cases_sample.jsonl` — échantillon compact des cas limites / zones de couture,
* `transmission.md` — condensé Markdown autonome de la campagne,
* `profile.yaml` — profil déclaratif exact exécuté.

En fin de sprint ou de boucle de correction, **`EXPORT_AUDIT_MD.bat`** (ou `RUN_V2_AUDIT.bat -Mode export-md`) agrège automatiquement **`tech_specs/audit/v2/*/`** et génère le **fichier unique consolidé** `tech_specs/audit/v2/TRANSMISSION_<YYYYMMDD_HHMMSS>.md` (+ pointeur global **`tech_specs/audit/v2/TRANSMISSION_LATEST.md`**).

---

## Index `v2` (`v2.0.0-civilizational-seed`)

* **Pack unique consolidé global (prêt à transmettre) :** [v2/TRANSMISSION_LATEST.md](v2/TRANSMISSION_LATEST.md)

### `sprint_1_tax01_audit01` (Jalon `V2-J1` — Noyau cognitif `TAX-01` & Harnais `AUDIT-01` + Prélude `κ=3.1`)

| Passe | Dossier archivé (`v2/sprint_1_tax01_audit01/`) | Type | Volume | Résumé |
| :--- | :--- | :--- | :---: | :--- |
| **Passe 1 (initiale)** | [20261125_034745_sprint1_cpu_calibration/](v2/sprint_1_tax01_audit01/20261125_034745_sprint1_cpu_calibration/) | CPU `mock` (pré-Correction 1) | 5 520 runs | Audit initial : `4 FORTE_INFLUENCE`, `4 SEAM_CRITICAL`, `3 INSTABLE`, `2 CANDIDAT_GEL`, `p05 I_eff = 0,011` |
| **Passe 1 (initiale)** | [20261125_034818_sprint1_gemma4_blind_ab/](v2/sprint_1_tax01_audit01/20261125_034818_sprint1_gemma4_blind_ab/) | `gemma-4` + `bge-m3` (pré-Correction 1) | 80 runs | Audit initial : `flagged_rate = 80–100 %` sur variantes cognitives (fuite `<|channel>thought`), Sonde 1 `Δθ = +0,17` |
| **Correction 1 (`κ=4.5`)** | [20261125_050725_sprint1_cpu_calibration_bge_m3/](v2/sprint_1_tax01_audit01/20261125_050725_sprint1_cpu_calibration_bge_m3/) | CPU contrôle réel `bge-m3` (5 sondes) | 5 220 runs | **`0,0 %` flagged** · `5 FORTE_INFLUENCE`, `5 SEAM_CRITICAL`, `0 INSTABLE`, `2 CANDIDAT_GEL` · Sonde 1 `Δθ = -0,82` |
| **Correction 1 (`κ=4.5`)** | [20261125_050746_sprint1_cpu_calibration/](v2/sprint_1_tax01_audit01/20261125_050746_sprint1_cpu_calibration/) | CPU `mock` (12 HPs OFAT + 3 grilles 2D) | 5 220 runs | **`0,0 %` flagged** · `0` anomalie · `4 FORTE_INFLUENCE`, `5 SEAM_CRITICAL`, `3 INSTABLE`, `0 CANDIDAT_GEL` |
| **Correction 1 (`κ=4.5`)** | [20261125_052736_sprint1_gemma4_blind_ab/](v2/sprint_1_tax01_audit01/20261125_052736_sprint1_gemma4_blind_ab/) | `gemma-4` + `bge-m3` réel (Blind A/B) | 80 runs (240 tours) | **`0,0 %` flagged (`80/80 passed`)** · `V2-J1` validé à l'aveugle (`full_engine` vainqueur 7/12 tours, 3/4 duels) |
| **Prélude S2 (`κ=3.1`)** | [20261125_061803_sprint1_cpu_calibration_bge_m3/](v2/sprint_1_tax01_audit01/20261125_061803_sprint1_cpu_calibration_bge_m3/) | CPU contrôle réel `bge-m3` (`κ=3.1`, `high=0.58`) | 5 220 runs | **`0,0 %` flagged** · Sonde 1 `Δθ = -0,68`, Sonde 2 `framing_flip = 97,3 %`, `K=3 : 5` tours |
| **Apurement S3 (`κ=3.1, K3=0.46`)** | [20261125_064859_sprint1_cpu_calibration_bge_m3/](v2/sprint_1_tax01_audit01/20261125_064859_sprint1_cpu_calibration_bge_m3/) | CPU contrôle réel `bge-m3` (`κ=3.1`, `intelligence_thresholds=(0.28, 0.46)`) | 5 220 runs | **`0,0 %` flagged** · **`K=3` rouvert (`1 615` tours)** sur les 5 sondes · Sonde 1 `Δθ = -0,67` · Daran `K=1` `56,0 %` préservé |

### `sprint_2_civ01` (Jalon `V2-J2` — Genèse Civilisationnelle `CIV-01` & Pré-Seeding Décors)

| Passe | Dossier archivé (`v2/sprint_2_civ01/`) | Type | Volume | Résumé |
| :--- | :--- | :--- | :---: | :--- |
| **Sprint 2 (`CIV-01`, seuil `0.30`)** | [20261125_061824_sprint2_civ01_audit/](v2/sprint_2_civ01/20261125_061824_sprint2_civ01_audit/) | CPU simulation multi-générationnelle (`10 HPs OFAT + 3 grilles 2D`) | 924 runs | **`0,0 %` flagged** · `6 SEAM_CRITICAL` (dont `weight_lr` & `alignment_lr`) · `48,15 ms` moy. · densité jalons `92,0 %` |
| **Apurement S3 (`seuil=0.52`, FR)** | [20261125_064921_sprint2_civ01_audit/](v2/sprint_2_civ01/20261125_064921_sprint2_civ01_audit/) | CPU simulation multi-générationnelle (`milestone_delta_threshold=0.52`, libellés FR) | 924 runs | **`0,0 %` flagged** · densité jalons **`30,8 %`** (`1,3–1,8`/gén.) · libellés 100 % FR · `46,40 ms` moy. · entropie `0,961` |

### `sprint_3_lazy01` (Jalon `V2-J3` — Population Latente Fermée, Mass RP, Réveil & `LAZY-01` / `SFX-01`)

| Passe | Dossier archivé (`v2/sprint_3_lazy01/`) | Type | Volume | Résumé |
| :--- | :--- | :--- | :---: | :--- |
| **Sprint 3 (`LAZY-01`)** | [20261125_065008_sprint3_lazy01_audit/](v2/sprint_3_lazy01/20261125_065008_sprint3_lazy01_audit/) | CPU cycle de vie `LAZY-01` (`5 HPs OFAT + 2 grilles 2D`) | 516 runs | **`0,0 %` flagged** · conservation `N` `100 %`, 0 calcul dormant `100 %`, silence SFX `100 %`, `lazy_wake_threshold` `SEAM_CRITICAL`, `1,76 ms` moy. |

### Emplacements réservés (`Sprint 4` — DoD clause 8)
* `v2/sprint_4_ui02_audit02/` — Interface `UI-02`, Audits multimodaux « Fancy » & E2E Playwright (`V2-J4`).

---

## Index `v1` (`M0..M9` — Historique `v0.1.0` à `v1.4.0`)

Les rundowns, benchmarks et audits UI des versions `v1.x` sont archivés sous `../v1/` :
* `v1.0.0-MVP` : `../v1/v1.0.0-MVP_ui_audit/` & `../v1/M5_v1.0.0-MVP/benchmark_results.json`
* `v1.1.0-themes` : `../v1/v1.1.0-themes_ui_audit/`
* `v1.2.0-bgm` : `../v1/v1.2.0-bgm_ui_audit/` & `../v1/M7_v1.2.0-bgm/real_bgm_results.json`
* `v1.3.0-cognition` : `../v1/v1.3.0-cognition_ui_audit/` & `../v1/M8_v1.3.0-cognition/real_cognition_results.json`
* `v1.4.0-extensions` : `../v1/v1.4.0-extensions_ui_audit/` & `../v1/M9_v1.4.0-extensions/real_extensions_results.json`
