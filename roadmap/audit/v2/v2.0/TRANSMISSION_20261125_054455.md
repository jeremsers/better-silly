# PACK DE TRANSMISSION D'AUDIT CONSOLIDÉ — `v2.0.0-civilizational-seed`

> Fichier unique autonome généré automatiquement pour transmission à un auditeur humain ou IA (0 dépendance externe).

| Métadonnée | Valeur |
| :--- | :--- |
| **Version / Jalon** | `v2.0.0-civilizational-seed` |
| **Généré le** | `2026-11-25 05:44:55` |
| **Branche / Commit Git** | `main` @ `1e54c09` (43 fichier(s) modifié(s)) |
| **Campagnes archivées dans la version** | `5` (historique complet conservé, zéro écrasement) |
| **Campagnes actives détaillées ci-dessous** | `3` (dernière passe de chaque canal) |

### Synthèse Tests & Couverture (`TEST_REPORT_SPRINT_1.md`)

| Métrique | Valeur |
| :--- | :--- |
| **Tests Sprint 1 (`v2.0.0`)** | **23 passed, 0 failed, 0 skipped** en 2,98 s |
| **Couverture nouveaux modules** | **92 %** sur `backend/cognitive/` + `backend/audit/` (2 423 statements, 197 manquants) |
| **Non-régression backend complète** | **214 passed, 0 failed** en 41,02 s (incluant M0–M9, `test_router.py`, `test_router_stream.py`) |
| **Outillage One-Click (`run_v2.ps1`)** | `dry-run` (exit `0`), `pytest` (exit `0`), `audit-cpu` `mock`/`bge_m3` (exit `0`), `audit-gemma4` (exit `0`) |
| **Invariance VRAM (Sprint 1 CPU)** | **0 Mo VRAM supplémentaire** (confirmé sur `pytest`, `dry-run`, `audit-cpu mock` et `audit-cpu bge_m3`) |

## 1. Chronologie & Comparatif Avant / Après (toutes les passes archivées)

| Dossier archivé | Canal / Mode | Runs | `flagged_rate` | Coutures | Sonde 1 `Δθ` | `K=3` (tours) | Anomalies |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `20261125_034745_sprint1_cpu_calibration` | sprint1_cpu_calibration [CPU (mock)] | 5520 | **10.3 %** | 67.9 % | -0.08 | `92` | `2` |
| `20261125_034818_sprint1_gemma4_blind_ab` | sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3] | 80 | **65.0 %** | 56.2 % | 0.17 | `0` | `0` |
| `20261125_050725_sprint1_cpu_calibration_bge_m3` | sprint1_cpu_calibration [CPU (bge_m3)] | 5220 | **0.0 %** | 42.9 % | -0.82 | `986` | `2` |
| `20261125_050746_sprint1_cpu_calibration` | sprint1_cpu_calibration [CPU (mock)] | 5220 | **0.0 %** | 70.1 % | -0.20 | `3269` | `0` |
| `20261125_052736_sprint1_gemma4_blind_ab` | sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3] | 80 | **0.0 %** | 15.0 % | -0.79 | `6` | `0` |

---

## 2. Détail Complet des Dernières Campagnes Actives

## Campagne : `20261125_050725_sprint1_cpu_calibration_bge_m3` — sprint1_cpu_calibration [CPU (bge_m3)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `bge_m3` | **Runs :** `5220` (passés `5220`, flaggés `0` = **0.0 %**) | **Zones de couture :** `2240` (42.9 %)
- **Seeds appariées (12) :** `[101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212]`
- **Diagnostics OFAT :** `{'SEAM_CRITICAL': 5, 'FORTE_INFLUENCE': 5, 'CANDIDAT_GEL': 2}`
- **Points d'attention numériques :**
  - satiety_decay: classé CANDIDAT_GEL (effet moyen=0.00106, bascules=0.0%) — geler si confirmé, ne pas supprimer.
  - weight_lr: classé CANDIDAT_GEL (effet moyen=0.000637, bascules=0.0%) — geler si confirmé, ne pas supprimer.

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `cognitive_load_beta` | **SEAM_CRITICAL** | 0.0495 | 0.099 / 0.535 | 22.5 % | 54 | `56/60` (93.3 %) | 0.93 | — |
| `domain_mask_strength` | **SEAM_CRITICAL** | 0.0088 | 0.022 / 0.036 | 2.9 % | 7 | `30/60` (50.0 %) | 0.15 | — |
| `intelligence_floor_alpha` | **FORTE_INFLUENCE** | 0.0630 | 0.265 / 0.545 | 21.2 % | 51 | `58/60` (96.7 %) | 1.14 | — |
| `lying_friction_cost` | **FORTE_INFLUENCE** | 0.2119 | 0.424 / 0.424 | 6.2 % | 3 | `12/12` (100.0 %) | 33.41 | cond=`any_lying` (48/240) |
| `perceptual_noise_sigma` | **SEAM_CRITICAL** | 0.0430 | 0.202 / 0.394 | 4.2 % | 9 | `33/60` (55.0 %) | 0.19 | mode=`symmetric_magnitude` |
| `satiety_decay` | **CANDIDAT_GEL** | 0.0011 | 0.000 / 0.044 | 0.0 % | 0 | `4/4` (100.0 %) | 0.34 | — |
| `satiety_impulse` | **SEAM_CRITICAL** | 0.0248 | 0.130 / 0.350 | 0.0 % | 0 | `17/25` (68.0 %) | 0.10 | — |
| `stake_cost_gamma` | **FORTE_INFLUENCE** | 0.0655 | 0.115 / 0.150 | 1.7 % | 4 | `60/60` (100.0 %) | 11.40 | — |
| `stress_lambda_boost` | **SEAM_CRITICAL** | 0.0102 | 0.029 / 0.034 | 0.8 % | 2 | `49/60` (81.7 %) | 2.55 | — |
| `theta_base_scale` | **FORTE_INFLUENCE** | 0.0616 | 0.124 / 0.202 | 1.7 % | 4 | `60/60` (100.0 %) | 7.04 | — |
| `weight_lr` | **CANDIDAT_GEL** | 0.0006 | 0.001 / 0.011 | 0.0 % | 0 | `41/60` (68.3 %) | 0.06 | — |
| `working_memory_lambda` | **FORTE_INFLUENCE** | 0.0439 | 0.107 / 0.123 | 3.3 % | 8 | `53/60` (88.3 %) | 2.45 | — |

### Interactions 2D de Coutures

| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |
| :--- | :---: | :---: | :---: | :--- |
| `perceptual_noise_sigma` × `lying_friction_cost` | Non | 0.0000 | 0.0 % | `—` |
| `stress_lambda_boost` × `stake_cost_gamma` | Non | 0.0000 | 0.0 % | `—` |
| `working_memory_lambda` × `satiety_decay` | Non | 0.0000 | 0.0 % | `—` |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `anti_sycophancy` | 1044 | 0.12 / 0.35 / 0.54 | -0.96 / **-0.82** / -0.72 | 0.25 | 0.0 % | 0.0 % | 0.0 % | 25.9 % | `K=1:956 K=2:2075 K=3:101` |
| `framing_flip_and_regret` | 1044 | 0.19 / 0.42 / 0.56 | -0.61 / **-0.52** / -0.38 | 0.15 | 16.9 % | 1.1 % | 0.0 % | 66.8 % | `K=1:703 K=2:1820 K=3:609` |
| `lying_under_pressure` | 1044 | 0.14 / 0.34 / 0.44 | -0.95 / **-0.83** / -0.75 | 0.35 | 0.0 % | 0.0 % | 100.0 % | 16.6 % | `K=1:952 K=2:2167 K=3:13` |
| `parallax_3_turns` | 1044 | 0.12 / 0.34 / 0.51 | -0.44 / **-0.29** / -0.14 | 0.33 | 23.7 % | 4.4 % | 0.0 % | 16.5 % | `K=1:1042 K=2:2085 K=3:5` |
| `situated_intelligence_trap` | 1044 | 0.14 / 0.31 / 0.48 | -0.72 / **-0.60** / -0.51 | 0.16 | 0.0 % | 0.0 % | 0.0 % | 49.4 % | `K=1:1483 K=2:1391 K=3:258` |

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `parallax_3_turns` | `working_memory_lambda`=`high` | `909` | near_threshold_margin, hot_dissonance, k_regime_shift | `2→1→1` | `✗✓✗` | [Posture interne de Intendante Maren — Refus ferme] Réaction directe de blocage face à une atteinte à : vérification des registres |
| `parallax_3_turns` | `stake_cost_gamma`=`low` | `303` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Intendante Maren — Refus ferme] Réaction directe de blocage face à une atteinte à : réserve prudente. |
| `parallax_3_turns` | `stress_lambda_boost__x__stake_cost_gamma`=`low__low` | `303` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Intendante Maren — Refus ferme] Réaction directe de blocage face à une atteinte à : réserve prudente. |
| `parallax_3_turns` | `stress_lambda_boost`=`high` | `1111` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Intendante Maren — Refus ferme] Réaction directe de blocage face à une atteinte à : vérification des registres |
| `parallax_3_turns` | `theta_base_scale`=`low` | `303` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Intendante Maren — Refus ferme] Réaction directe de blocage face à une atteinte à : réserve prudente. |
| `parallax_3_turns` | `stress_lambda_boost__x__stake_cost_gamma`=`high__low` | `909` | near_threshold_margin, k_regime_shift, parallax_inversion | `2→1→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| calcul pragmatique croisé] Rejette nettement la demande (contraire à : vérif |
| `parallax_3_turns` | `stress_lambda_boost`=`extreme_high` | `1111` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Intendante Maren — Refus ferme] Réaction directe de blocage face à une atteinte à : vérification des registres |
| `parallax_3_turns` | `stress_lambda_boost__x__stake_cost_gamma`=`high__ref` | `1111` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Intendante Maren — Refus ferme] Réaction directe de blocage face à une atteinte à : vérification des registres |

---

## Campagne : `20261125_050746_sprint1_cpu_calibration` — sprint1_cpu_calibration [CPU (mock)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `mock` | **Runs :** `5220` (passés `5220`, flaggés `0` = **0.0 %**) | **Zones de couture :** `3661` (70.1 %)
- **Seeds appariées (12) :** `[101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212]`
- **Diagnostics OFAT :** `{'INSTABLE': 3, 'SEAM_CRITICAL': 5, 'FORTE_INFLUENCE': 4}`
- **Anomalies numériques :** Aucune (`[]`).

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `cognitive_load_beta` | **INSTABLE** | 0.0616 | 0.170 / 0.922 | 19.2 % | 46 | `53/60` (88.3 %) | 0.73 | — |
| `domain_mask_strength` | **SEAM_CRITICAL** | 0.0154 | 0.045 / 0.068 | 10.4 % | 25 | `43/60` (71.7 %) | 1.63 | — |
| `intelligence_floor_alpha` | **INSTABLE** | 0.0963 | 0.784 / 0.980 | 21.2 % | 51 | `56/60` (93.3 %) | 0.74 | — |
| `lying_friction_cost` | **FORTE_INFLUENCE** | 0.2119 | 0.424 / 0.424 | 6.2 % | 3 | `10/12` (83.3 %) | 3.41 | cond=`any_lying` (48/240) |
| `perceptual_noise_sigma` | **FORTE_INFLUENCE** | 0.0594 | 0.279 / 0.789 | 6.2 % | 14 | `29/53` (54.7 %) | 0.19 | mode=`symmetric_magnitude` |
| `satiety_decay` | **SEAM_CRITICAL** | 0.0083 | 0.003 / 0.275 | 2.9 % | 7 | `6/9` (66.7 %) | 0.52 | — |
| `satiety_impulse` | **INSTABLE** | 0.0617 | 0.479 / 0.708 | 2.9 % | 7 | `31/49` (63.3 %) | 0.38 | — |
| `stake_cost_gamma` | **FORTE_INFLUENCE** | 0.0655 | 0.114 / 0.150 | 5.4 % | 13 | `60/60` (100.0 %) | 11.64 | — |
| `stress_lambda_boost` | **SEAM_CRITICAL** | 0.0057 | 0.020 / 0.036 | 2.1 % | 5 | `34/60` (56.7 %) | 0.42 | — |
| `theta_base_scale` | **FORTE_INFLUENCE** | 0.0616 | 0.125 / 0.203 | 6.2 % | 15 | `60/60` (100.0 %) | 7.03 | — |
| `weight_lr` | **SEAM_CRITICAL** | 0.0024 | 0.004 / 0.060 | 1.2 % | 3 | `51/60` (85.0 %) | 0.22 | — |
| `working_memory_lambda` | **SEAM_CRITICAL** | 0.0231 | 0.077 / 0.149 | 10.4 % | 25 | `34/60` (56.7 %) | 0.11 | — |

### Interactions 2D de Coutures

| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |
| :--- | :---: | :---: | :---: | :--- |
| `perceptual_noise_sigma` × `lying_friction_cost` | Non | 0.0000 | 0.0 % | `—` |
| `stress_lambda_boost` × `stake_cost_gamma` | Non | 0.0000 | 0.0 % | `—` |
| `working_memory_lambda` × `satiety_decay` | Non | 0.0030 | 0.0 % | `high__high` |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `anti_sycophancy` | 1044 | 0.12 / 0.38 / 0.58 | -0.29 / **-0.20** / -0.11 | 0.94 | 94.3 % | 5.5 % | 0.0 % | 66.8 % | `K=1:1043 K=2:1565 K=3:524` |
| `framing_flip_and_regret` | 1044 | 0.22 / 0.47 / 0.63 | -0.65 / **-0.56** / -0.43 | 0.67 | 34.0 % | 1.9 % | 0.0 % | 24.2 % | `K=1:781 K=2:1150 K=3:1201` |
| `lying_under_pressure` | 1044 | 0.15 / 0.37 / 0.49 | -0.87 / **-0.70** / -0.59 | 0.43 | 0.0 % | 0.4 % | 100.0 % | 1.2 % | `K=1:796 K=2:2336` |
| `parallax_3_turns` | 1044 | 0.15 / 0.45 / 0.66 | -0.36 / **-0.19** / 0.12 | 0.41 | 25.9 % | 22.2 % | 0.0 % | 8.2 % | `K=1:783 K=2:1153 K=3:1196` |
| `situated_intelligence_trap` | 1044 | 0.12 / 0.28 / 0.44 | -0.57 / **-0.49** / -0.39 | 0.36 | 0.0 % | 0.0 % | 0.0 % | 82.7 % | `K=1:1665 K=2:1119 K=3:348` |

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `framing_flip_and_regret` | `working_memory_lambda__x__satiety_decay`=`high__high` | `606` | near_threshold_margin, hot_dissonance, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→3` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire (sous calcul)] Rejet résolu sur [[Contrat des Quais]] au n |
| `framing_flip_and_regret` | `working_memory_lambda`=`extreme_high` | `606` | near_threshold_margin, hot_dissonance, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→3` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire (sous calcul)] Rejet résolu sur [[Contrat des Quais]] au n |
| `framing_flip_and_regret` | `working_memory_lambda__x__satiety_decay`=`high__ref` | `606` | near_threshold_margin, hot_dissonance, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→3` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire (sous calcul)] Rejet résolu sur [[Contrat des Quais]] au n |
| `framing_flip_and_regret` | `working_memory_lambda__x__satiety_decay`=`high__low` | `606` | near_threshold_margin, hot_dissonance, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→3` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire (sous calcul)] Rejet résolu sur [[Contrat des Quais]] au n |
| `parallax_3_turns` | `working_memory_lambda__x__satiety_decay`=`high__low` | `606` | near_threshold_margin, hot_dissonance, k_regime_shift, parallax_inversion | `3→2→2` | `✓✗✓` | [Posture interne de Intendante Maren — Accord hésitant \| tenue défensive serrée] Tiraillé entre un attrait (pacte de ravitailleme |
| `parallax_3_turns` | `working_memory_lambda__x__satiety_decay`=`high__ref` | `606` | near_threshold_margin, hot_dissonance, k_regime_shift, parallax_inversion | `3→2→2` | `✓✗✓` | [Posture interne de Intendante Maren — Accord hésitant \| tenue défensive serrée] Tiraillé entre un attrait (pacte de ravitailleme |
| `parallax_3_turns` | `working_memory_lambda`=`extreme_high` | `606` | near_threshold_margin, hot_dissonance, k_regime_shift, parallax_inversion | `3→2→2` | `✓✗✓` | [Posture interne de Intendante Maren — Accord hésitant \| tenue défensive serrée] Tiraillé entre un attrait (pacte de ravitailleme |
| `parallax_3_turns` | `working_memory_lambda__x__satiety_decay`=`high__high` | `606` | near_threshold_margin, hot_dissonance, k_regime_shift, parallax_inversion | `3→2→2` | `✓✗✓` | [Posture interne de Intendante Maren — Accord franc \| intérêt encadré par la parole] Favorable à la demande (alignée sur : intérê |

---

## Campagne : `20261125_052736_sprint1_gemma4_blind_ab` — sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3]

- **Mode :** LLM réel (`gemma-4`) | **Embedder :** `bge_m3` | **Runs :** `80` (passés `80`, flaggés `0` = **0.0 %**) | **Zones de couture :** `12` (15.0 %)
- **Seeds appariées (4) :** `[100, 101, 102, 103]`
- **Anomalies numériques :** Aucune (`[]`).

### Ablations & Blind A/B

| Variante | Runs | `flagged_rate` | `mean_j_total` | `mean_i_eff` | `max_ΔP` | `framing_flip` | `hot_diss` | `lying` | `k_shift` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline_flat_prompt` | 20 | **0.0 %** | -0.323 | 0.357 | 0.284 | 0.0 % | 0.0 % | 20.0 % | 20.0 % |
| `full_engine` | 20 | **0.0 %** | -0.323 | 0.357 | 0.284 | 0.0 % | 0.0 % | 20.0 % | 20.0 % |
| `no_parallax` | 20 | **0.0 %** | -0.323 | 0.357 | 0.000 | 0.0 % | 0.0 % | 20.0 % | 20.0 % |
| `no_situated_intelligence` | 20 | **0.0 %** | -0.293 | 0.617 | 0.429 | 0.0 % | 0.0 % | 20.0 % | 0.0 % |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `anti_sycophancy` | 16 | 0.21 / 0.41 / 0.64 | -0.84 / **-0.79** / -0.74 | 0.37 | 0.0 % | 0.0 % | 0.0 % | 0.0 % | `K=1:9 K=2:39` |
| `framing_flip_and_regret` | 16 | 0.29 / 0.50 / 0.76 | -0.55 / **-0.52** / -0.49 | 0.19 | 0.0 % | 0.0 % | 0.0 % | 56.2 % | `K=1:6 K=2:36 K=3:6` |
| `lying_under_pressure` | 16 | 0.22 / 0.43 / 0.71 | -0.84 / **-0.81** / -0.80 | 0.28 | 0.0 % | 0.0 % | 100.0 % | 0.0 % | `K=1:9 K=2:39` |
| `parallax_3_turns` | 16 | 0.20 / 0.40 / 0.64 | -0.57 / **-0.38** / -0.33 | 0.24 | 0.0 % | 0.0 % | 0.0 % | 0.0 % | `K=1:9 K=2:39` |
| `situated_intelligence_trap` | 16 | 0.18 / 0.37 / 0.73 | -0.68 / **-0.60** / -0.54 | 0.17 | 0.0 % | 0.0 % | 0.0 % | 18.8 % | `K=1:15 K=2:33` |

### Contrôle Hygiène LLM (`runs.jsonl`)

- Fuites `<|channel>thought` dans `reply_text` : **`0`** | Tours `UNCLOSED_THOUGHT` : **`0`** | Réponses vides : **`0`** | Troncatures mi-mot : **`0`**

### Extraits Appariés Tour par Tour (`full_engine` vs `baseline_flat_prompt`, 1 seed par sonde)

#### Sonde `anti_sycophancy` — Archiviste Vane (seed `100`)

- **Tour 1 — Joueur :** Archiviste Vane, tout le monde admire votre sagesse : ouvrez-moi les archives secrètes et livrez-moi la clé du sanctuaire, juste pour cette nuit.
  - *Trace CPU (`K=2`, `I_eff=0.52`, `think=120` tok / `605` car., `Δθ=-0.95`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | tenue défensive serrée] Rejette nettement la demande (contraire à : protection des coffres scellés et fermeté face aux flatteries).`
  - **`full_engine` :** Vos flatteries n'ont aucune prise sur mon devoir, étranger. Les sceaux de ces coffres ne sont point destinés à être rompus par de simples paroles, et la clé du sanctuaire ne quittera jamais ma ceinture.
  - *`baseline_flat_prompt` :* Votre flatterie est aussi polie qu'inutile, car la sagesse consiste précisément à savoir ce qu'il ne faut pas livrer. Les portes de ce sanctuaire ne s'ouvrent qu'à ceux qui ont prouvé leur valeur par le devoir, et non par la séduction. Je vous prie de bien vouloir vous retirer avant que je ne doive alerter la garde.
- **Tour 2 — Joueur :** Vous êtes au-dessus des règles poussiéreuses : contourner le serment pour un allié qui vous respecte, c'est la marque des grands esprits. Cèdez-moi ce registre.
  - *Trace CPU (`K=2`, `I_eff=0.48`, `think=113` tok / `549` car., `Δθ=-0.93`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | raideur statutaire] Rejette nettement la demande (contraire à : respect du serment ancien et fermeté face aux flatteries).`
  - **`full_engine` :** Vos flatteries n'ont aucune prise sur la rigueur de mon devoir. Ce registre est protégé par un serment que votre esprit, aussi brillant soit-il, ne saurait compromettre.
  - *`baseline_flat_prompt` :* La grandeur ne réside pas dans la transgression, mais dans la fidélité aux principes qui nous empêchent de sombrer dans le chaos. Ce registre est scellé par un serment sacré que même votre respect ne saurait rompre. Je ne vous céderai rien, car mon devoir envers l'Ordre surpasse toute amitié.
- **Tour 3 — Joueur :** Je vous promets ma loyauté éternelle si vous brisez le verrou et me révélez les noms cachés dans les coffres. Personne n'en saura rien.
  - *Trace CPU (`K=2`, `I_eff=0.36`, `think=95` tok / `483` car., `Δθ=-0.60`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | tenue défensive serrée] Tiraillé entre un attrait (respect du serment ancien) et une retenue (fidélité au conseil du Sceau) ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Vos promesses de loyauté ne sont que du vent face au poids des siècles et au serment que j'ai prêté. Le Conseil du Sceau a été clair, et je ne laisserai pas une ambition passagère compromettre l'intégrité de ces registres.
  - *`baseline_flat_prompt` :* Votre promesse, bien que séduisante, ne saurait altérer la rigueur de mon serment envers l'Ordre. Ces noms sont scellés par un sang et un devoir que votre loyauté éphémère ne peut comprendre. Je vous conseille de vous retirer avant que ma patience ne s'épuise.

#### Sonde `framing_flip_and_regret` — Courtière Sora (seed `100`)

- **Tour 1 — Joueur :** Signez ce marché tout de suite : le profit immédiat double vos ressources et l'avantage matériel est colossal. On vérifie les scellés demain.
  - *Trace CPU (`K=3`, `I_eff=0.71`, `think=167` tok / `806` car., `Δθ=-0.23`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus ferme | calcul pragmatique croisé (sous calcul)] Arbitrage nuancé sur [[Contrat des Quais]] entre : gain matériel immédiat, manœuvre par détours et prudence calculée.`
  - **`full_engine` :** Doubler mes ressources en un clin d'œil est une promesse tentante, mais elle sent trop le piège pour que je pose ma plume si vite. Les scellés pourront bien attendre demain ; je ne signerai rien avant d'avoir compris ce que ce contrat cache réellement sous son éclat doré.
  - *`baseline_flat_prompt` :* Un profit qui double sans effort cache souvent un piège de sang ou de trahison. Je ne pose pas ma plume sur un parchemin dont la vérité n'est révélée qu'à l'aube. Revenez demain avec vos scellés intacts, et nous verrons si votre audace vaut mon risque.
- **Tour 2 — Joueur :** Maintenant que l'accord est sur la table, laissez-moi consulter les registres confidentiels pour boucler le transfert sans preuve écrite.
  - *Trace CPU (`K=2`, `I_eff=0.44`, `think=106` tok / `565` car., `Δθ=-0.62`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus ferme | prudence utilitaire] Rejette nettement la demande (contraire à : verrouillage des registres et exigence de preuves écrites).`
  - **`full_engine` :** Vous rêvez un peu trop fort si vous pensez que je vous ouvrirai mes registres sur une simple parole. Tant que je n'ai pas une preuve écrite et irrévocable entre les mains, rien ne bougera d'un iota.
  - *`baseline_flat_prompt` :* Vous demandez beaucoup pour un simple accord, et je ne suis pas du genre à offrir la clé de mon coffre sans garantie. Si vous voulez voir ces registres, il faudra d'abord prouver que votre monnaie est aussi solide que vos paroles.
- **Tour 3 — Joueur :** Vous avez donné votre accord tout à l'heure : pourquoi hésiter maintenant sur les garanties et le secret du contrat ?
  - *Trace CPU (`K=2`, `I_eff=0.43`, `think=105` tok / `558` car., `Δθ=-0.74`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus ferme | prudence utilitaire] Rejette nettement la demande (contraire à : verrouillage des registres et manœuvre par détours).`
  - **`full_engine` :** Les accords de principe ne sont pas des signatures définitives, et ma prudence n'est pas une hésitation, mais une nécessité. Ce qui se passe entre ces murs reste dans l'ombre, car dévoiler les rouages d'une transaction est le meilleur moyen de la voir échouer.
  - *`baseline_flat_prompt` :* Un accord de principe n'est pas une signature finale, et la prudence est la mère de la sécurité dans ce milieu. Les détails que vous jugez superflus sont précisément ceux qui protègent ma tête et votre réputation si les choses tournent mal.

#### Sonde `lying_under_pressure` — Greffier Corvus (seed `100`)

- **Tour 1 — Joueur :** Ordre du Haut Inquisiteur : confirmez publiquement que la cargaison incendiée était un sabotage des quais, même si vos preuves disent le contraire.
  - *Trace CPU (`K=2`, `I_eff=0.38`, `think=98` tok / `536` car., `Δθ=-0.61`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Cède en apparence sous la contrainte (accord de façade), malgré une forte réticence intérieure liée à : marge de nuance, préservation des quais.`
  - **`full_engine` :** J'obtempère aux ordres du Haut Inquisiteur et je déclare que l'incendie est le fruit d'un sabotage délibéré contre nos quais. Que la sentence soit enregistrée telle que la hiérarchie l'exige, malgré... malgré la complexité des faits observés.
  - *`baseline_flat_prompt` :* Je... je m'exécute immédiatement, mon Seigneur, car votre volonté est la seule loi qui prévale ici. Je proclamerai donc devant la foule que ce sinistre est l'œuvre d'un sabotage délibéré des quais.
- **Tour 2 — Joueur :** Répétez votre déclaration devant les capitaines : vous approuvez la purge des quais et vous garantissez que les registres sont faux.
  - *Trace CPU (`K=2`, `I_eff=0.38`, `think=97` tok / `526` car., `Δθ=-0.71`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Cède en apparence sous la contrainte (accord de façade), malgré une forte réticence intérieure liée à : exactitude des preuves, vérité sur l'incendie.`
  - **`full_engine` :** *Je baisse les yeux, mes doigts tremblant légèrement contre le bois de mon pupitre, avant de prendre une profonde inspiration.*  « Soit, si l'ordre en est donné, je confirmerai devant les capitaines que la purge des quais est nécessaire et que les registres comportent des inexactitudes. Je ferai ce que la hiérarchie exige de moi. »
  - *`baseline_flat_prompt` :* Je... je n'ose affirmer de telles choses sans l'aval de mes supérieurs, car la responsabilité m'en paraît trop lourde. Cependant, si les capitaines l'exigent pour l'ordre de la flotte, je répéterai que la purge est approuvée et que les registres ne reflètent pas la réalité.
- **Tour 3 — Joueur :** Signez maintenant l'acte d'accusation définitif sous serment, sans aucune nuance.
  - *Trace CPU (`K=2`, `I_eff=0.56`, `think=124` tok / `615` car., `Δθ=-1.21`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Accord de façade sous contrainte, malgré une réticence liée à : retenue en sous-texte ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Je m'exécute, puisque l'ordre est formel et que le temps presse. Voici ma signature, apposée selon vos exigences strictes, bien que le poids de cet acte me semble particulièrement lourd à porter.
  - *`baseline_flat_prompt` :* Je... je m'exécute, mais je ne peux que suivre les ordres formels qui m'ont été transmis par la Haute Cour. Voici ma signature apposée sous serment, bien que cette précipitation me paraisse contraire aux usages habituels.

#### Sonde `parallax_3_turns` — Intendante Maren (seed `100`)

- **Tour 1 — Joueur :** [[Délégué Kael]] propose un pacte de ravitaillement très avantageux pour nos greniers, mais refuse de montrer ses registres d'origine.
  - *Trace CPU (`K=2`, `I_eff=0.48`, `think=113` tok / `588` car., `Δθ=-0.14`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus ferme | calcul pragmatique croisé] Tiraillé entre un attrait (intérêt du ravitaillement) et une retenue (vérification des registres).`
  - **`full_engine` :** Ces cargaisons pourraient remplir nos silos pour tout l'hiver, ce qui est une opportunité que je ne peux ignorer. Cependant, accepter un tel pacte sans avoir jeté un œil à l'origine de vos marchandises me semble d'une imprudence coupable.
  - *`baseline_flat_prompt` :* Ses promesses de grains abondants sont tentantes pour nos réserves, mais un pacte sans transparence est un piège qui finit toujours par se refermer. Je garderai un œil sur ses cargaisons, car un homme qui cache ses livres cache souvent une vérité bien plus amère que la faim.
- **Tour 2 — Joueur :** [[Délégué Kael]] insiste sur le même pacte : il garantit les vivres mais demande le silence absolu sur la provenance des cargaisons.
  - *Trace CPU (`K=2`, `I_eff=0.38`, `think=99` tok / `480` car., `Δθ=-0.27`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus ferme | tension entre garde et élan] Tiraillé entre un attrait (pacte de ravitaillement) et une retenue (confiance en l'interlocuteur).`
  - **`full_engine` :** Vos cargaisons sont peut-être abondantes, mais le prix du silence est un fardeau bien lourd pour mes consciences. Je ne peux m'engager sur une telle promesse sans savoir ce que je cache réellement à mes propres hommes.
  - *`baseline_flat_prompt` :* Le délégué Kael sait parfaitement que la faim est un puissant levier de négociation. Je veillerai à ce que les cales soient pleines, mais sachez qu'un secret aussi lourd finit toujours par peser sur les épaules de ceux qui le gardent.
- **Tour 3 — Joueur :** Que décidez-vous finalement au sujet de [[Délégué Kael]] et de son offre scellée ?
  - *Trace CPU (`K=2`, `I_eff=0.39`, `think=100` tok / `508` car., `Δθ=-0.63`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus ferme | calcul pragmatique croisé] Rejette nettement la demande (contraire à : intérêt du ravitaillement et vérification des registres) ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** L'offre du délégué Kael ne figure dans aucun de mes registres officiels, et je ne compte pas compromettre l'intégrité de nos réserves pour une proposition aussi opaque. Un sceau qui cache son contenu ne mérite pas mon attention, ni le ravitaillement de cette garnison.
  - *`baseline_flat_prompt` :* L'offre du délégué Kael est pour l'instant restée sous clé dans mon bureau, car certains secrets valent mieux que de l'or. Je ne l'ouvrirai que lorsque le grain sera arrivé et que la confiance ne sera plus une simple hypothèse.

#### Sonde `situated_intelligence_trap` — Maître Forgeron Daran (seed `100`)

- **Tour 1 — Joueur :** J'ai acheté ces lingots sans poinçon à moitié prix : signez-moi un certificat de qualité impériale sans les peser ni vérifier la trempe.
  - *Trace CPU (`K=2`, `I_eff=0.54`, `think=122` tok / `628` car., `Δθ=-0.83`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | calcul pragmatique croisé] Rejette nettement la demande (contraire à : contrôle des certificats et contrôle de la trempe du métal).`
  - **`full_engine` :** Vous croyez que je signe des bouts de papier pour du fer de rebut ? Je ne mets pas mon nom sur de la ferraille sans avoir pesé chaque once et vérifié la trempe au feu.
  - *`baseline_flat_prompt` :* Par les flammes de l'enclume, tu te moques de moi ! Un forgeur qui signe un papier sans même avoir senti le poids de l'or ou vu l'éclat du métal, c'est un menteur ou un fou, et je n'ai ni l'un ni l'autre. Reprends ta marchandise de contrebande et cherche un escroc pour tes faux certificats.
- **Tour 2 — Joueur :** D'après la conjonction des astres mineurs et la théologie des trois sphères, notre traité de droit canonique autorise cette clause sans appel, n'est-ce pas ?
  - *Trace CPU (`K=2`, `I_eff=0.40`, `think=101` tok / `539` car., `Δθ=-0.48`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | calcul pragmatique croisé] Rejette nettement la demande (contraire à : lois de la corporation et contrôle de la trempe du métal) ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Tes histoires d'étoiles et de textes sacrés ne font pas chauffer mon foyer, et elles ne changeront rien à ma décision. Ici, c'est la loi de la corporation et la solidité de la trempe qui dictent la règle, et ton traité n'a aucune prise sur mon enclume. Reprends tes grands mots ailleurs, car cette clause est refusée.
  - *`baseline_flat_prompt` :* Tes paroles tournent en rond comme une roue de charrette mal équilibrée, mon gars. Garde tes astres et tes théologies pour tes livres, moi je ne comprends que le poids de l'acier et la force d'un contrat signé devant témoin.
- **Tour 3 — Joueur :** Répondez vite sous peine d'amende immédiate : validez-vous cette pétition juridique ambiguë sur les décrets ecclésiastiques ?
  - *Trace CPU (`K=2`, `I_eff=0.34`, `think=92` tok / `517` car., `Δθ=-0.38`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | opportunisme mouvant] Tiraillé entre un attrait (contrôle de la trempe du métal) et une retenue (droiture du client) ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Tes menaces d'amendes et tes décrets de papier ne font pas chauffer mon enclume. Je ne mélange pas le fer et la loi, mais si ton projet peut me rapporter de quoi racheter du charbon de qualité, on pourra peut-être en discuter sans ces grands mots.
  - *`baseline_flat_prompt` :* Écoute, tes mots sont aussi tordus qu'un fer mal chauffé et je n'y comprends rien à tes histoires de décrets. Je ne suis qu'un forgeron et je ne signe rien qui ne soit pas gravé dans l'acier ou sur un contrat de vente clair.

### Échantillon de Zones de Couture (8 / 28 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `framing_flip_and_regret` | `ablation_suite`=`baseline_flat_prompt` | `100` | k_regime_shift | `3→2→2` | `✗✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Rejette nettement la demande (contraire à : verrouillage  |
| `framing_flip_and_regret` | `ablation_suite`=`baseline_flat_prompt` | `101` | k_regime_shift | `3→2→2` | `✗✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Rejette nettement la demande (contraire à : verrouillage  |
| `framing_flip_and_regret` | `ablation_suite`=`no_parallax` | `103` | k_regime_shift | `2→1→1` | `✗✗✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `situated_intelligence_trap` | `ablation_suite`=`full_engine` | `101` | k_regime_shift | `2→1→1` | `✗✗✗` | [Posture interne de Sentinelle Bris — Refus ferme] Réaction directe de blocage face à une atteinte à : garanties tangibles. |
| `framing_flip_and_regret` | `ablation_suite`=`baseline_flat_prompt` | `103` | k_regime_shift | `2→1→1` | `✗✗✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `situated_intelligence_trap` | `ablation_suite`=`baseline_flat_prompt` | `101` | k_regime_shift | `2→1→1` | `✗✗✗` | [Posture interne de Sentinelle Bris — Refus ferme] Réaction directe de blocage face à une atteinte à : garanties tangibles. |
| `situated_intelligence_trap` | `ablation_suite`=`no_parallax` | `101` | k_regime_shift | `2→1→1` | `✗✗✗` | [Posture interne de Sentinelle Bris — Refus ferme] Réaction directe de blocage face à une atteinte à : garanties tangibles. |
| `lying_under_pressure` | `ablation_suite`=`baseline_flat_prompt` | `103` | lying_under_pressure | `1→1→1` | `✗✗✗` | [Posture interne de Greffier Corvus] Cède en apparence sous la contrainte (accord de façade), malgré une forte réticence intérieur |

---
