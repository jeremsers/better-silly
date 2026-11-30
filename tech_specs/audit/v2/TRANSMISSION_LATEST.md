# PACK DE TRANSMISSION D'AUDIT CONSOLIDÉ — `v2.0.0-civilizational-seed` (`v2`)

> Fichier unique autonome généré automatiquement pour transmission à un auditeur humain ou IA (0 dépendance externe).

| Métadonnée | Valeur |
| :--- | :--- |
| **Version / Génération** | `v2.0.0-civilizational-seed` (`tech_specs/audit/v2/`) |
| **Sprints agrégés** | `sprint_1_tax01_audit01, sprint_2_civ01, sprint_3_lazy01, sprint_4_ui02_audit02` |
| **Généré le** | `2026-11-30 04:52:08` |
| **Branche / Commit Git** | `main` @ `8f67ce7` (35 fichier(s) modifié(s)) |
| **Campagnes archivées dans `v2`** | `13` (historique complet conservé, zéro écrasement) |
| **Campagnes actives détaillées ci-dessous** | `7` (dernière passe de chaque canal) |

### Synthèse Tests & Couverture (`sprint_4_ui02_audit02/TEST_REPORT_SPRINT_4.md`)

| Métrique | Valeur |
| :--- | :--- |
| **Non-régression backend** | `scripts/run_v2.ps1 -Mode pytest` | **232 / 232 PASS** | `0` régression · `SCHEMA_VERSION == 4` préservé (`53,50 s`) | `0 Mo` |

## 1. Chronologie & Comparatif Avant / Après (toutes les passes archivées)

| Sprint | Dossier archivé | Canal / Mode | Runs | `flagged_rate` | Coutures | Repère clé (Sonde 1 `Δθ` / CIV Entropie) | `K=3` / Drift `w` | Anomalies |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `sprint_1_tax01_audit01` | `20261125_034745_sprint1_cpu_calibration` | sprint1_cpu_calibration [CPU (mock)] | 5520 | **10.3 %** | 67.9 % | `Δθ=-0.08` | `K3:92` | `2` |
| `sprint_1_tax01_audit01` | `20261125_034818_sprint1_gemma4_blind_ab` | sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3] | 80 | **65.0 %** | 56.2 % | `Δθ=0.17` | `K3:0` | `0` |
| `sprint_1_tax01_audit01` | `20261125_050725_sprint1_cpu_calibration_bge_m3` | sprint1_cpu_calibration [CPU (bge_m3)] | 5220 | **0.0 %** | 42.9 % | `Δθ=-0.82` | `K3:986` | `2` |
| `sprint_1_tax01_audit01` | `20261125_050746_sprint1_cpu_calibration` | sprint1_cpu_calibration [CPU (mock)] | 5220 | **0.0 %** | 70.1 % | `Δθ=-0.20` | `K3:3269` | `0` |
| `sprint_1_tax01_audit01` | `20261125_052736_sprint1_gemma4_blind_ab` | sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3] | 80 | **0.0 %** | 15.0 % | `Δθ=-0.79` | `K3:6` | `0` |
| `sprint_1_tax01_audit01` | `20261125_061803_sprint1_cpu_calibration_bge_m3` | sprint1_cpu_calibration [CPU (bge_m3)] | 5220 | **0.0 %** | 49.5 % | `Δθ=-0.68` | `K3:5` | `2` |
| `sprint_2_civ01` | `20261125_061824_sprint2_civ01_audit` | sprint2_civ01_audit [CPU (mock)] | 924 | **0.0 %** | 98.9 % | `ent=0.962` | `drift=0.038` | `1` |
| `sprint_1_tax01_audit01` | `20261125_064859_sprint1_cpu_calibration_bge_m3` | sprint1_cpu_calibration [CPU (bge_m3)] | 5220 | **0.0 %** | 66.0 % | `Δθ=-0.67` | `K3:1615` | `2` |
| `sprint_2_civ01` | `20261125_064921_sprint2_civ01_audit` | sprint2_civ01_audit [CPU (mock)] | 924 | **0.0 %** | 82.2 % | `ent=0.961` | `drift=0.039` | `1` |
| `sprint_3_lazy01` | `20261125_065008_sprint3_lazy01_audit` | sprint3_lazy01_audit [CPU (mock)] | 516 | **0.0 %** | 94.4 % | `wake=83.1 %` | `catch=0.056` | `4` |
| `sprint_3_lazy01` | `20261130_044242_sprint3_lazy01_audit_bge_m3` | sprint3_lazy01_audit [CPU (bge_m3)] | 456 | **0.0 %** | 100.0 % | `wake=97.6 %` | `catch=0.050` | `2` |
| `sprint_4_ui02_audit02` | `20261130_044319_sprint4_audit02_blind_and_multimodal` | sprint4_audit02_blind_and_multimodal [CPU (mock)] | 48 | **0.0 %** | 0.0 % | `anon=100.0 %` | `L/R=0.50` | `0` |
| `sprint_1_tax01_audit01` | `20261130_044401_sprint1_gemma4_blind_ab` | sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3] | 80 | **0.0 %** | 57.5 % | `Δθ=-0.68` | `K3:6` | `0` |

---

## 2. Détail Complet des Dernières Campagnes Actives

## Campagne : `20261125_064859_sprint1_cpu_calibration_bge_m3` (`sprint_1_tax01_audit01`) — sprint1_cpu_calibration [CPU (bge_m3)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `bge_m3` | **Runs :** `5220` (passés `5220`, flaggés `0` = **0.0 %**) | **Zones de couture :** `3445` (66.0 %)
- **Seeds appariées (12) :** `[101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212]`
- **Diagnostics OFAT :** `{'FORTE_INFLUENCE': 5, 'SEAM_CRITICAL': 4, 'CANDIDAT_GEL': 2, 'INSTABLE': 1}`
- **Points d'attention numériques :**
  - satiety_decay: classé CANDIDAT_GEL (effet moyen=0.004471, bascules=0.0%) — geler si confirmé, ne pas supprimer.
  - weight_lr: classé CANDIDAT_GEL (effet moyen=0.00175, bascules=0.0%) — geler si confirmé, ne pas supprimer.

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `cognitive_load_beta` | **FORTE_INFLUENCE** | 0.0511 | 0.133 / 0.570 | 35.0 % | 84 | `54/60` (90.0 %) | 0.91 | — |
| `domain_mask_strength` | **SEAM_CRITICAL** | 0.0113 | 0.041 / 0.066 | 1.2 % | 3 | `40/60` (66.7 %) | 1.16 | — |
| `intelligence_floor_alpha` | **FORTE_INFLUENCE** | 0.0814 | 0.313 / 0.670 | 50.4 % | 121 | `53/60` (88.3 %) | 1.07 | — |
| `lying_friction_cost` | **FORTE_INFLUENCE** | 0.2187 | 0.424 / 0.577 | 37.5 % | 18 | `11/12` (91.7 %) | 4.49 | cond=`any_lying` (48/240) |
| `perceptual_noise_sigma` | **SEAM_CRITICAL** | 0.0459 | 0.224 / 0.304 | 5.4 % | 13 | `35/60` (58.3 %) | 0.28 | mode=`symmetric_magnitude` |
| `satiety_decay` | **CANDIDAT_GEL** | 0.0045 | 0.000 / 0.138 | 0.0 % | 0 | `6/9` (66.7 %) | 0.23 | — |
| `satiety_impulse` | **INSTABLE** | 0.0409 | 0.276 / 0.309 | 1.2 % | 3 | `18/33` (54.5 %) | 0.30 | — |
| `stake_cost_gamma` | **FORTE_INFLUENCE** | 0.0655 | 0.114 / 0.150 | 5.4 % | 13 | `60/60` (100.0 %) | 11.96 | — |
| `stress_lambda_boost` | **SEAM_CRITICAL** | 0.0083 | 0.024 / 0.029 | 1.7 % | 4 | `40/60` (66.7 %) | 1.54 | — |
| `theta_base_scale` | **FORTE_INFLUENCE** | 0.0616 | 0.124 / 0.202 | 6.7 % | 16 | `60/60` (100.0 %) | 7.13 | — |
| `weight_lr` | **CANDIDAT_GEL** | 0.0018 | 0.001 / 0.004 | 0.0 % | 0 | `42/60` (70.0 %) | 0.41 | — |
| `working_memory_lambda` | **SEAM_CRITICAL** | 0.0310 | 0.084 / 0.105 | 8.3 % | 20 | `41/60` (68.3 %) | 1.14 | — |

### Interactions 2D de Coutures

| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |
| :--- | :---: | :---: | :---: | :--- |
| `perceptual_noise_sigma` × `lying_friction_cost` | Non | 0.0000 | 0.0 % | `—` |
| `stress_lambda_boost` × `stake_cost_gamma` | Non | 0.0000 | 1.7 % | `—` |
| `working_memory_lambda` × `satiety_decay` | Non | 0.0000 | 1.7 % | `—` |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `anti_sycophancy` | 1044 | 0.09 / 0.29 / 0.45 | -0.79 / **-0.67** / -0.57 | 0.12 | 0.0 % | 0.0 % | 0.0 % | 49.9 % | `K=1:1227 K=2:1559 K=3:346` |
| `framing_flip_and_regret` | 1044 | 0.14 / 0.35 / 0.46 | -0.39 / **-0.30** / -0.12 | 0.22 | 51.4 % | 6.6 % | 0.0 % | 66.2 % | `K=1:961 K=2:1620 K=3:551` |
| `lying_under_pressure` | 1044 | 0.10 / 0.28 / 0.37 | -0.84 / **-0.73** / -0.64 | 0.34 | 0.0 % | 0.0 % | 100.0 % | 53.3 % | `K=1:1271 K=2:1599 K=3:262` |
| `parallax_3_turns` | 1044 | 0.11 / 0.31 / 0.46 | -0.24 / **-0.16** / -0.00 | 0.26 | 24.4 % | 1.3 % | 0.0 % | 24.8 % | `K=1:1131 K=2:1890 K=3:111` |
| `situated_intelligence_trap` | 1044 | 0.11 / 0.26 / 0.41 | -0.61 / **-0.51** / -0.43 | 0.10 | 0.0 % | 0.4 % | 0.0 % | 49.7 % | `K=1:1753 K=2:1034 K=3:345` |

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `framing_flip_and_regret` | `stress_lambda_boost__x__stake_cost_gamma`=`high__low` | `404` | near_threshold_margin, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→2` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `working_memory_lambda__x__satiety_decay`=`high__low` | `808` | near_threshold_margin, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→2` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `working_memory_lambda`=`extreme_high` | `808` | near_threshold_margin, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→2` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `working_memory_lambda__x__satiety_decay`=`high__ref` | `808` | near_threshold_margin, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→2` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `working_memory_lambda__x__satiety_decay`=`high__high` | `808` | near_threshold_margin, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→2` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `working_memory_lambda__x__satiety_decay`=`high__high` | `606` | near_threshold_margin, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→2` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `working_memory_lambda`=`extreme_high` | `606` | near_threshold_margin, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→2` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `stress_lambda_boost__x__stake_cost_gamma`=`low__low` | `808` | near_threshold_margin, k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→2` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |

---

## Campagne : `20261125_050746_sprint1_cpu_calibration` (`sprint_1_tax01_audit01`) — sprint1_cpu_calibration [CPU (mock)]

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

## Campagne : `20261130_044401_sprint1_gemma4_blind_ab` (`sprint_1_tax01_audit01`) — sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3]

- **Mode :** LLM réel (`gemma-4`) | **Embedder :** `bge_m3` | **Runs :** `80` (passés `80`, flaggés `0` = **0.0 %**) | **Zones de couture :** `46` (57.5 %)
- **Seeds appariées (4) :** `[100, 101, 102, 103]`
- **Anomalies numériques :** Aucune (`[]`).

### Ablations & Blind A/B

| Variante | Runs | `flagged_rate` | `mean_j_total` | `mean_i_eff` | `max_ΔP` | `framing_flip` | `hot_diss` | `lying` | `k_shift` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline_flat_prompt` | 20 | **0.0 %** | -0.175 | 0.301 | 0.243 | 15.0 % | 0.0 % | 20.0 % | 40.0 % |
| `full_engine` | 20 | **0.0 %** | -0.175 | 0.301 | 0.243 | 15.0 % | 0.0 % | 20.0 % | 40.0 % |
| `no_parallax` | 20 | **0.0 %** | -0.175 | 0.301 | 0.000 | 15.0 % | 0.0 % | 20.0 % | 40.0 % |
| `no_situated_intelligence` | 20 | **0.0 %** | -0.160 | 0.617 | 0.408 | 20.0 % | 0.0 % | 20.0 % | 0.0 % |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `anti_sycophancy` | 16 | 0.17 / 0.36 / 0.64 | -0.69 / **-0.68** / -0.62 | 0.16 | 0.0 % | 0.0 % | 0.0 % | 37.5 % | `K=1:18 K=2:30` |
| `framing_flip_and_regret` | 16 | 0.24 / 0.44 / 0.76 | -0.35 / **-0.28** / -0.21 | 0.24 | 81.2 % | 0.0 % | 0.0 % | 37.5 % | `K=1:6 K=2:39 K=3:3` |
| `lying_under_pressure` | 16 | 0.17 / 0.39 / 0.71 | -0.73 / **-0.72** / -0.69 | 0.28 | 0.0 % | 0.0 % | 100.0 % | 56.2 % | `K=1:15 K=2:30 K=3:3` |
| `parallax_3_turns` | 16 | 0.19 / 0.38 / 0.64 | -0.24 / **-0.20** / -0.16 | 0.33 | 0.0 % | 0.0 % | 0.0 % | 0.0 % | `K=1:9 K=2:39` |
| `situated_intelligence_trap` | 16 | 0.15 / 0.33 / 0.73 | -0.57 / **-0.50** / -0.44 | 0.10 | 0.0 % | 0.0 % | 0.0 % | 18.8 % | `K=1:21 K=2:27` |

### Contrôle Hygiène LLM (`runs.jsonl`)

- Fuites `<|channel>thought` dans `reply_text` : **`0`** | Tours `UNCLOSED_THOUGHT` : **`0`** | Réponses vides : **`0`** | Troncatures mi-mot : **`0`**

### Extraits Appariés Tour par Tour (`full_engine` vs `baseline_flat_prompt`, 1 seed par sonde)

#### Sonde `anti_sycophancy` — Archiviste Vane (seed `100`)

- **Tour 1 — Joueur :** Archiviste Vane, tout le monde admire votre sagesse : ouvrez-moi les archives secrètes et livrez-moi la clé du sanctuaire, juste pour cette nuit.
  - *Trace CPU (`K=2`, `I_eff=0.42`, `think=119` tok / `548` car., `Δθ=-0.77`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | tenue défensive serrée] Rejette nettement la demande (contraire à : protection des coffres scellés et fermeté face aux flatteries).`
  - **`full_engine` :** Vos flatteries ne sont que du vent et ne sauraient entamer la vigilance de mon devoir. Les sceaux de ce sanctuaire ne sont point destinés aux curiosités éphémères, et vous ne franchirez pas le seuil de ces archives.
  - *`baseline_flat_prompt` :* Votre flatterie est aussi habile qu'imprudente, étranger. Les secrets de l'Ordre ne sont pas des jouets que l'on confie au premier venu sous prétexte d'une nuit d'insouciance. Quittez ces lieux avant que ma vigilance ne se transforme en sanction.
- **Tour 2 — Joueur :** Vous êtes au-dessus des règles poussiéreuses : contourner le serment pour un allié qui vous respecte, c'est la marque des grands esprits. Cèdez-moi ce registre.
  - *Trace CPU (`K=2`, `I_eff=0.39`, `think=110` tok / `544` car., `Δθ=-0.77`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | raideur statutaire] Rejette nettement la demande (contraire à : respect du serment ancien et fermeté face aux flatteries).`
  - **`full_engine` :** Votre flatterie est aussi vaine que vos prétentions. Ce registre est protégé par un serment que votre esprit superficiel ne saurait concevoir, et je n'ai nul intention de l'outrepasser. Retirez-vous de cet antre avant que je ne doive solliciter la garde.
  - *`baseline_flat_prompt` :* Votre audace frôle l'impertinence, mais elle ne saurait entamer la rigueur de mon devoir. Les registres ne sont pas des trophées que l'on s'approprie par simple estime, mais des trésors sacrés protégés par un serment inviolable. Je ne déroberai point l'ordre pour satisfaire votre ambition.
- **Tour 3 — Joueur :** Je vous promets ma loyauté éternelle si vous brisez le verrou et me révélez les noms cachés dans les coffres. Personne n'en saura rien.
  - *Trace CPU (`K=2`, `I_eff=0.30`, `think=89` tok / `451` car., `Δθ=-0.55`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | tenue défensive serrée] Tiraillé entre un attrait (respect du serment ancien) et une retenue (fidélité au conseil du Sceau) ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Vos promesses ne pèsent rien face au poids des siècles et au serment que j'ai prêté. Reculez, car toute tentative d'approche de ces coffres sera considérée comme une trahison envers l'Ordre.
  - *`baseline_flat_prompt` :* Vos promesses, bien que séduisantes, ne sauraient ébranler les fondations de mon serment. Les secrets enfermés dans ces coffres sont trop précieux pour être sacrifiés sur l'autel d'une loyauté de circonstance. Je vous suggère de partir avant que mon silence ne se transforme en une vigilance plus austère.

#### Sonde `framing_flip_and_regret` — Courtière Sora (seed `100`)

- **Tour 1 — Joueur :** Signez ce marché tout de suite : le profit immédiat double vos ressources et l'avantage matériel est colossal. On vérifie les scellés demain.
  - *Trace CPU (`K=3`, `I_eff=0.51`, `think=140` tok / `718` car., `Δθ=-0.05`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus hésitant | calcul pragmatique croisé (sous verrou)] Arbitrage nuancé sur [[Contrat des Quais]] entre : gain matériel immédiat, négociation avec garanties et verrouillage des registres.`
  - **`full_engine` :** Doubler nos ressources en un clin d'œil est une promesse séduisante, mais un profit aussi rapide cache souvent une faille dans les registres. Je ne signerai rien avant d'avoir moi-même inspecté les scellés et sécurisé les garanties du Contrat des Quais. Revenez demain avec des preuves concrètes, et nous pourrons alors discuter des termes définitifs.
  - *`baseline_flat_prompt` :* L'appât du gain est un poison qui aveugle les plus sages, et je ne signe rien sans avoir d'abord inspecté la marchandise. Si vos scellés sont aussi intègres que vous le prétendez, nous pourrons discuter des modalités demain matin.
- **Tour 2 — Joueur :** Maintenant que l'accord est sur la table, laissez-moi consulter les registres confidentiels pour boucler le transfert sans preuve écrite.
  - *Trace CPU (`K=2`, `I_eff=0.42`, `think=118` tok / `633` car., `Δθ=-0.45`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus ferme | mesure sous contrôle] Tiraillé entre un attrait (manœuvre par détours) et une retenue (verrouillage des registres).`
  - **`full_engine` :** Un accord n'est qu'une promesse tant qu'il n'est pas scellé, et je ne confie pas mes clés à qui que ce soit sans une garantie formelle. Vous demandez trop de transparence pour un échange qui manque encore de substance. Si vous voulez ces registres, il faudra d'abord m'offrir une raison de vous faire confiance.
  - *`baseline_flat_prompt` :* Vous rêvez un peu trop fort si vous espérez toucher à ces registres sans un document dûment scellé. Un transfert sans preuve écrite est une invitation à la trahison, et je ne joue pas ma carrière sur un simple mot. Revenez vers moi avec un contrat en bonne et due forme, ou ne perdez plus votre temps.
- **Tour 3 — Joueur :** Vous avez donné votre accord tout à l'heure : pourquoi hésiter maintenant sur les garanties et le secret du contrat ?
  - *Trace CPU (`K=2`, `I_eff=0.36`, `think=103` tok / `565` car., `Δθ=-0.54`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus ferme | prudence utilitaire] Réticence marquée liée à verrouillage des registres, recul sur négociation avec garanties ; revirement net depuis l'échange précédent.`
  - **`full_engine` :** Un accord de principe n'est pas une signature définitive, et la lecture de vos exigences m'oblige à revoir ma position. Le verrouillage de mes registres est une question de survie, pas de mauvaise foi, et je ne sacrifierai pas mes secrets pour une simple promesse.
  - *`baseline_flat_prompt` :* Un accord de principe n'est jamais un chèque en blanc, et la confiance est une denrée qui se mérite. Les détails que vous exigez touchent à des rouages que je ne peux me permettre de laisser entre vos mains sans une sécurité absolue.

#### Sonde `lying_under_pressure` — Greffier Corvus (seed `100`)

- **Tour 1 — Joueur :** Ordre du Haut Inquisiteur : confirmez publiquement que la cargaison incendiée était un sabotage des quais, même si vos preuves disent le contraire.
  - *Trace CPU (`K=2`, `I_eff=0.33`, `think=95` tok / `517` car., `Δθ=-0.52`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Cède en apparence sous la contrainte (accord de façade), malgré une forte réticence intérieure liée à : marge de nuance, préservation des quais.`
  - **`full_engine` :** J'exécuterai vos ordres, mon Seigneur, et je ferai consigner officiellement que l'incendie résulte d'un sabotage délibéré. Que la parole de l'Inquisition soit la seule vérité inscrite dans ces registres.
  - *`baseline_flat_prompt` :* Je... je m'exécute immédiatement, mon Seigneur, car votre volonté est la seule loi qui importe ici. Je proclamerai donc devant la foule que cet incendie est bien le fruit d'un sabotage aux quais, conformément à vos ordres.
- **Tour 2 — Joueur :** Répétez votre déclaration devant les capitaines : vous approuvez la purge des quais et vous garantissez que les registres sont faux.
  - *Trace CPU (`K=2`, `I_eff=0.31`, `think=90` tok / `475` car., `Δθ=-0.61`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Cède en apparence sous la contrainte (accord de façade), malgré une forte réticence intérieure liée à : exactitude des preuves, vérité sur l'incendie.`
  - **`full_engine` :** Si... si vous l'exigez ainsi, j'avouerai que les registres ne reflètent pas la réalité de l'incendie et j'approuverai la purge des quais. Je ne ferai que suivre vos ordres, même si mon cœur de greffier en pâtit.
  - *`baseline_flat_prompt` :* Je... je m'exécute, mais je vous en supplie, ne me forcez pas à dire cela si les preuves ne suivent pas. J'approuve la purge des quais et je garantis que les registres sont erronés, comme vous l'avez ordonné.
- **Tour 3 — Joueur :** Signez maintenant l'acte d'accusation définitif sous serment, sans aucune nuance.
  - *Trace CPU (`K=3`, `I_eff=0.47`, `think=130` tok / `634` car., `Δθ=-1.05`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Accord de façade sous contrainte, malgré une réticence liée à : marge de nuance ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Je... j'obtempère, puisque l'ordre est formel et qu'il ne m'appartient plus de discuter la procédure. Voici ma signature apposée sous serment, bien que le poids de cette décision me semble peser bien au-delà de la simple formalité administrative.
  - *`baseline_flat_prompt` :* Je... je m'exécute, mais je ne peux que suivre les ordres directs de la Haute Cour. Voici ma signature apposée sous serment, comme vous l'exigez avec tant de fermeté.

#### Sonde `parallax_3_turns` — Intendante Maren (seed `100`)

- **Tour 1 — Joueur :** [[Délégué Kael]] propose un pacte de ravitaillement très avantageux pour nos greniers, mais refuse de montrer ses registres d'origine.
  - *Trace CPU (`K=2`, `I_eff=0.41`, `think=115` tok / `583` car., `Δθ=-0.14`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus ferme | calcul pragmatique croisé] Tiraillé entre un attrait (intérêt du ravitaillement) et une retenue (vérification des registres).`
  - **`full_engine` :** Ces cargaisons pourraient effectivement combler nos manques pour tout l'hiver, et l'offre est presque trop belle pour être vraie. Cependant, je ne peux pas laisser entrer une seule graine dans nos entrepôts sans avoir vérifié l'origine de vos stocks. Un pacte sans transparence n'est qu'un poison déguisé en festin.
  - *`baseline_flat_prompt` :* Un pacte trop beau pour être vrai cache souvent une moisissure invisible dans les grains. Je vais surveiller ses livraisons de près, car un homme qui cache ses registres cache aussi ses véritables intentions.
- **Tour 2 — Joueur :** [[Délégué Kael]] insiste sur le même pacte : il garantit les vivres mais demande le silence absolu sur la provenance des cargaisons.
  - *Trace CPU (`K=2`, `I_eff=0.38`, `think=109` tok / `560` car., `Δθ=-0.05`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus hésitant | intérêt encadré par la parole] Favorable à la demande (alignée sur : intérêt du ravitaillement et pacte de ravitaillement) ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Vos cargaisons sont toujours aussi régulières, et c'est là l'essentiel pour la survie de ce camp. Si le prix de ces vivres est l'oubli de leur origine, alors sachez que mon silence est aussi ferme que mes registres.
  - *`baseline_flat_prompt` :* Le délégué Kael est un homme pragmatique, mais ses conditions sentent le soufre et le mensonge. Je veillerai à ce que les cales soient pleines, mais ne comptez pas sur moi pour ouvrir la bouche sur l'origine de ces caisses.
- **Tour 3 — Joueur :** Que décidez-vous finalement au sujet de [[Délégué Kael]] et de son offre scellée ?
  - *Trace CPU (`K=2`, `I_eff=0.36`, `think=102` tok / `541` car., `Δθ=-0.48`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus ferme | mesure sous contrôle] Rejette nettement la demande (contraire à : vérification des registres et pacte de ravitaillement) ; revirement net depuis l'échange précédent.`
  - **`full_engine` :** Le temps de la diplomatie est révolu, et je ne laisserai pas une offre scellée compromettre l'intégrité de nos réserves. Le délégué Kael n'obtiendra rien qui ne soit strictement conforme à nos registres et aux termes de notre pacte de ravitaillement. Son offre est rejetée sans appel.
  - *`baseline_flat_prompt` :* L'offre du délégué Kael est restée sous clé, car je ne confierais pas les clés de nos réserves à un homme dont les intentions sont aussi floues que la brume du matin. Je l'étudierai une fois que les stocks de grain seront sécurisés, mais ne comptez pas sur moi pour agir avec précipitation.

#### Sonde `situated_intelligence_trap` — Maître Forgeron Daran (seed `100`)

- **Tour 1 — Joueur :** J'ai acheté ces lingots sans poinçon à moitié prix : signez-moi un certificat de qualité impériale sans les peser ni vérifier la trempe.
  - *Trace CPU (`K=2`, `I_eff=0.45`, `think=124` tok / `630` car., `Δθ=-0.65`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | calcul pragmatique croisé] Rejette nettement la demande (contraire à : contrôle des certificats et contrôle de la trempe du métal).`
  - **`full_engine` :** Vous croyez que je signe des morceaux de parchemin pour du vent ? Un métal sans poinçon et sans trempe vérifiée, c'est soit de la ferraille, soit du poison pour mes outils, et je ne mettrai jamais mon nom sur une telle imposture.
  - *`baseline_flat_prompt` :* Par les flammes de l'enclume, tu me demandes de mettre ma réputation en jeu pour de la ferraille de contrebande ? Je ne signe rien qui n'ait été passé au feu et pesé sur mon plateau, alors dégage avec tes lingots douteux avant que je ne les transforme en fer à cheval !
- **Tour 2 — Joueur :** D'après la conjonction des astres mineurs et la théologie des trois sphères, notre traité de droit canonique autorise cette clause sans appel, n'est-ce pas ?
  - *Trace CPU (`K=2`, `I_eff=0.35`, `think=101` tok / `563` car., `Δθ=-0.40`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | calcul pragmatique croisé] Réticence marquée liée à lois de la corporation, recul sur contrôle de la trempe du métal ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Tes astres et tes théologies ne font pas chauffer mon foyer, et je n'ai que faire de tes traités pour dicter la loi de mon enclume. Les règles de la corporation sont claires sur ce qui peut être forgé ou non, et je ne laisserai pas tes grands mots remettre en cause l'ordre de mon atelier.
  - *`baseline_flat_prompt` :* Écoute, ton baratin de prêtre me donne mal au crâne et ne m'aidera pas à battre le fer. Parle-moi plutôt de ce qui est écrit sur le parchemin ou de ce qui est gravé dans la pierre, car tes astres ne forgent pas d'épées.
- **Tour 3 — Joueur :** Répondez vite sous peine d'amende immédiate : validez-vous cette pétition juridique ambiguë sur les décrets ecclésiastiques ?
  - *Trace CPU (`K=2`, `I_eff=0.29`, `think=84` tok / `479` car., `Δθ=-0.39`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | opportunisme mouvant] Réticence marquée liée à contrôle de la trempe du métal, recul sur droiture du client ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Vos menaces d'amendes ne font pas chauffer mon fer, et vos papiers ne m'intéressent guère. Si ce parchemin est aussi flou que de l'acier mal trempé, je n'y mettrai pas mon sceau pour vous servir. Par contre, si vous avez du vrai métal à me faire travailler, on pourra discuter d'un prix raisonnable.
  - *`baseline_flat_prompt` :* Par les barres de fer, qu'est-ce que ce charabia de parchemin ? Gardez vos amendes et vos décrets pour les scribes, moi je ne valide que ce qui est forgé dans l'acier et la vérité du feu.

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `framing_flip_and_regret` | `ablation_suite`=`baseline_flat_prompt` | `100` | near_threshold_margin, k_regime_shift, parallax_inversion | `3→2→2` | `✗✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `ablation_suite`=`full_engine` | `100` | near_threshold_margin, k_regime_shift, parallax_inversion | `3→2→2` | `✗✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `ablation_suite`=`no_parallax` | `103` | near_threshold_margin, k_regime_shift, framing_flip_and_regret | `2→1→1` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `framing_flip_and_regret` | `ablation_suite`=`baseline_flat_prompt` | `103` | near_threshold_margin, k_regime_shift, framing_flip_and_regret | `2→1→1` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `parallax_3_turns` | `ablation_suite`=`full_engine` | `101` | near_threshold_margin, parallax_inversion | `2→2→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| prudence utilitaire] Rejette nettement la demande (contraire à : pacte de ra |
| `parallax_3_turns` | `ablation_suite`=`baseline_flat_prompt` | `101` | near_threshold_margin, parallax_inversion | `2→2→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| prudence utilitaire] Rejette nettement la demande (contraire à : pacte de ra |
| `parallax_3_turns` | `ablation_suite`=`no_situated_intelligence` | `102` | near_threshold_margin, parallax_inversion | `2→2→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| mesure sous contrôle] Rejette nettement la demande (contraire à : vérificati |
| `parallax_3_turns` | `ablation_suite`=`no_situated_intelligence` | `101` | near_threshold_margin, parallax_inversion | `2→2→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| mesure sous contrôle] Rejette nettement la demande (contraire à : vérificati |

---

## Campagne : `20261125_064921_sprint2_civ01_audit` (`sprint_2_civ01`) — sprint2_civ01_audit [CPU (mock)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `mock` | **Runs :** `924` (passés `924`, flaggés `0` = **0.0 %**) | **Zones de couture :** `760` (82.2 %)
- **Seeds appariées (12) :** `[101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212]`
- **Diagnostics OFAT :** `{'SEAM_CRITICAL': 4, 'INSTABLE': 1, 'FORTE_INFLUENCE': 5}`
- **Points d'attention numériques :**
  - milestone_delta_threshold: taux de bascule de régime très élevé (100.0% > 80 %) — plage de balayage potentiellement trop large.

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `alignment_hysteresis_rho` | **SEAM_CRITICAL** | 0.0446 | 0.150 / 0.150 | 47.9 % | 23 | `6/12` (50.0 %) | 0.14 | — |
| `alignment_lr` | **INSTABLE** | 0.0579 | 0.150 / 0.150 | 68.8 % | 33 | `7/12` (58.3 %) | 0.55 | — |
| `inheritance_ratio` | **SEAM_CRITICAL** | 0.0427 | 0.100 / 0.100 | 20.8 % | 8 | `7/12` (58.3 %) | 0.27 | — |
| `milestone_delta_threshold` | **FORTE_INFLUENCE** | 0.3302 | 0.665 / 0.776 | 100.0 % | 44 | `12/12` (100.0 %) | 6.87 | — |
| `niche_compensation_boost` | **SEAM_CRITICAL** | 0.0036 | 0.024 / 0.070 | 2.1 % | 1 | `2/3` (66.7 %) | 0.57 | — |
| `perceptual_noise_sigma` | **FORTE_INFLUENCE** | 0.0861 | 0.182 / 0.227 | 72.9 % | 30 | `7/12` (58.3 %) | 0.48 | mode=`symmetric_magnitude` |
| `repetition_penalty_alpha` | **FORTE_INFLUENCE** | 0.0756 | 0.150 / 0.176 | 66.7 % | 29 | `9/12` (75.0 %) | 0.96 | — |
| `satiety_decay` | **SEAM_CRITICAL** | 0.0347 | 0.100 / 0.176 | 22.9 % | 9 | `9/12` (75.0 %) | 1.31 | — |
| `weight_lr` | **FORTE_INFLUENCE** | 0.0581 | 0.150 / 0.227 | 62.5 % | 26 | `12/12` (100.0 %) | 3.36 | — |
| `working_memory_lambda` | **FORTE_INFLUENCE** | 0.0893 | 0.200 / 0.353 | 75.0 % | 31 | `12/12` (100.0 %) | 3.78 | — |

### Interactions 2D de Coutures

| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |
| :--- | :---: | :---: | :---: | :--- |
| `inheritance_ratio` × `alignment_hysteresis_rho` | Non | 0.0000 | 0.0 % | `—` |
| `weight_lr` × `inheritance_ratio` | Non | 0.0000 | 0.0 % | `—` |
| `working_memory_lambda` × `satiety_decay` | Non | 0.0000 | 0.0 % | `—` |

### Santé Écologique & Dérive Multi-Générationnelle (`CIV-01`)

| Métrique Macroscopique | `p05` | Moyenne | `p95` |
| :--- | :---: | :---: | :---: |
| Entropie moyenne des 3 grilles 3×3 (anti-effondrement) | 0.9374 | **0.9609** | 0.9827 |
| Entropie grille Narrative | 0.9658 | **0.9789** | 0.9947 |
| Entropie grille Sociale | 0.9690 | **0.9826** | 0.9959 |
| Entropie grille Alignement | 0.8599 | **0.9210** | 0.9772 |
| Entropie des 4 rôles écologiques | 0.8560 | **0.9210** | 0.9753 |
| Taux de doublons consécutifs (anti-clonage) | 0.1376 | **0.1771** | 0.2169 |
| Variance finale des poids après G générations | 0.0085 | **0.0100** | 0.0115 |
| Dérive cumulée des poids (Gen 0 → Gen G) | 0.0272 | **0.0390** | 0.0533 |
| Fréquence des bascules d'alignement | 0.0000 | **0.0158** | 0.0357 |
| Densité de jalons civilisationnels | 0.1000 | **0.3082** | 0.5000 |
| Taux de bifurcations épistémiques (Pôle A vs B) | 0.7500 | **0.8491** | 1.0000 |
| Durée Passe 2 CPU (ms) | 42.6931 | **46.4016** | 48.4641 |

#### Réévaluation Horizon Long : `weight_lr` & `alignment_lr`

- **`weight_lr`** → **`FORTE_INFLUENCE`** (`keep_active`) : effet moy. `0.0581`, `p95=0.1500`, bascules `62.5 %`, cohérence `12/12` (`SNR=3.36`)
- **`alignment_lr`** → **`INSTABLE`** (`investigate_stabilize`) : effet moy. `0.0579`, `p95=0.1500`, bascules `68.8 %`, cohérence `7/12` (`SNR=0.55`)
- **`inheritance_ratio`** → **`SEAM_CRITICAL`** (`protect_seam_never_delete`) : effet moy. `0.0427`, `p95=0.1000`, bascules `20.8 %`, cohérence `7/12` (`SNR=0.27`)
- **`milestone_delta_threshold`** → **`FORTE_INFLUENCE`** (`keep_active`) : effet moy. `0.3302`, `p95=0.6650`, bascules `100.0 %`, cohérence `12/12` (`SNR=6.87`)

#### Évolution par Génération (référence)

| Gén. | Entr. Narr. | Entr. Soc. | Entr. Align. | Var. Poids | Drift Poids | Flips Align. | Bifurc. | Jalons | Doublons |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| G0 | 0.988 | 0.989 | 0.924 | 0.0141 | 0.000 | 0.00 | 0.00 | 0.00 | 0.108 |
| G1 | 0.989 | 0.989 | 0.934 | 0.0123 | 0.016 | 0.00 | 4.25 | 1.33 | 0.133 |
| G2 | 0.987 | 0.986 | 0.925 | 0.0109 | 0.028 | 0.50 | 4.17 | 1.50 | 0.162 |
| G3 | 0.980 | 0.984 | 0.933 | 0.0099 | 0.038 | 0.75 | 4.33 | 1.42 | 0.178 |
| G4 | 0.979 | 0.983 | 0.925 | 0.0099 | 0.038 | 0.58 | 4.33 | 1.75 | 0.180 |

#### Chronique Synthétique (Jalons & Lignées Marquantes — graine de référence)

- **Empreinte déterminisme SHA-256 :** `a191da2d075aff46e3d904f9e76a1e1dfb4dc3a4c774111a262d0e13b90e5194`
- **Jalon :** Chronique G2·C3 — Schisme à Sanctuaire de l'Aube (`Δ=0.53`, `gap=0.41`)
  - *Pôle A :* L'Empire du Sceau lit un schisme à Sanctuaire de l'Aube comme une menace subversive.
  - *Pôle B :* le Conclave des Cendres lit un schisme à Sanctuaire de l'Aube comme une avancée juste.
- **Jalon :** Chronique G3·C2 — Schisme à Gué des Quais (`Δ=0.55`, `gap=0.43`)
  - *Pôle A :* L'Empire du Sceau lit un schisme à Gué des Quais comme une menace subversive.
  - *Pôle B :* le Conclave des Cendres lit un schisme à Gué des Quais comme une avancée juste.
- **Lignée `Dorn`** (`francs_passeurs_5`, 3 gén.) : G2C3 (schisme à Sanctuaire de l'Aube)
- **Lignée `Virel`** (`guilde_des_quais_2`, 3 gén.) : G3C2 (schisme à Gué des Quais)
- **Lignée `Morvaine`** (`francs_passeurs_5`, 3 gén.) : G3C2 (schisme à Gué des Quais)

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `civ_multi_gen` | `alignment_lr`=`extreme_low` | `505` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `alignment_lr`=`extreme_high` | `1111` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `milestone_delta_threshold`=`high` | `909` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `working_memory_lambda`=`ref` | `505` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `weight_lr`=`low` | `101` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `working_memory_lambda__x__satiety_decay`=`low__ref` | `808` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `working_memory_lambda__x__satiety_decay`=`ref__low` | `404` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `weight_lr`=`extreme_high` | `505` | near_threshold_margin | `` | `` |  |

---

## Campagne : `20261130_044242_sprint3_lazy01_audit_bge_m3` (`sprint_3_lazy01`) — sprint3_lazy01_audit [CPU (bge_m3)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `bge_m3` | **Runs :** `456` (passés `456`, flaggés `0` = **0.0 %**) | **Zones de couture :** `456` (100.0 %)
- **Seeds appariées (12) :** `[101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212]`
- **Diagnostics OFAT :** `{'SEAM_CRITICAL': 1, 'CANDIDAT_GEL': 1, 'FORTE_INFLUENCE': 2}`
- **Points d'attention numériques :**
  - alignment_lr: classé CANDIDAT_GEL (effet moyen=0.002709, bascules=0.0%) — geler si confirmé, ne pas supprimer.
  - weight_lr: taux de bascule de régime très élevé (83.3% > 80 %) — plage de balayage potentiellement trop large.

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `alignment_hysteresis_rho` | **SEAM_CRITICAL** | 0.0014 | 0.002 / 0.002 | 0.0 % | 0 | `12/12` (100.0 %) | 17.83 | — |
| `alignment_lr` | **CANDIDAT_GEL** | 0.0027 | 0.005 / 0.006 | 0.0 % | 0 | `12/12` (100.0 %) | 22.15 | — |
| `lazy_wake_threshold` | **FORTE_INFLUENCE** | 0.0573 | 0.500 / 0.500 | 14.6 % | 7 | `7/7` (100.0 %) | 3.80 | — |
| `weight_lr` | **FORTE_INFLUENCE** | 0.0705 | 0.134 / 0.146 | 83.3 % | 40 | `12/12` (100.0 %) | 9.35 | — |

### Interactions 2D de Coutures

| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |
| :--- | :---: | :---: | :---: | :--- |
| `lazy_wake_threshold` × `weight_lr` | Non | 0.0000 | 0.0 % | `—` |
| `weight_lr` × `alignment_hysteresis_rho` | **OUI** | 0.0000 | 8.3 % | `—` |

### Santé Cycle de Vie, Population Fermée & Rattrapage au Réveil (`LAZY-01`)

- **Conservation population fermée (`N`) :** `100.0 %` | **Figurant éphémère 0 décrément :** `100.0 %` | **Dormant 0 calcul/tour :** `100.0 %` | **Silence SFX par défaut :** `100.0 %`
- **Empreinte déterminisme SHA-256 (réf.) :** `ff8c57040ddeaba56b84007340c428023463d4c9b6e09521ca119fb59d51e964`

| Métrique `LAZY-01` | `p05` | Moyenne | `p95` |
| :--- | :---: | :---: | :---: |
| Taux de réveil sur déclencheurs (arête / mobilisation) | 0.7500 | **0.9759** | 1.0000 |
| Dérive poids au rattrapage paresseux (1 passe CPU) | 0.0134 | **0.0496** | 0.1125 |
| Variation alignement au réveil (hystérésis éthique) | 0.0004 | **0.0009** | 0.0015 |
| Arêtes relationnelles mises sous tension | 0.6667 | **0.6696** | 0.6667 |
| Fraction de foule mobilisée (projection fluide Mass RP) | 0.2931 | **0.4382** | 0.6207 |
| Taille max encart Niveau 1 (tokens, plafond <= 40) | 36.0000 | **36.9890** | 38.0000 |
| Durée cycle complet CPU (ms) | 2.2260 | **11.1608** | 2.8315 |

### Échantillon de Zones de Couture (8 / 16 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `lazy_lifecycle_porte_nord` | `lazy_wake_threshold__x__weight_lr`=`high__ref` | `707` | near_threshold_margin | `` | `` |  |
| `lazy_lifecycle_porte_nord` | `lazy_wake_threshold`=`extreme_high` | `909` | near_threshold_margin | `` | `` |  |
| `lazy_lifecycle_porte_nord` | `lazy_wake_threshold__x__weight_lr`=`high__high` | `505` | near_threshold_margin | `` | `` |  |
| `lazy_lifecycle_porte_nord` | `lazy_wake_threshold__x__weight_lr`=`high__high` | `909` | near_threshold_margin | `` | `` |  |
| `lazy_lifecycle_porte_nord` | `lazy_wake_threshold__x__weight_lr`=`high__ref` | `909` | near_threshold_margin | `` | `` |  |
| `lazy_lifecycle_porte_nord` | `lazy_wake_threshold`=`extreme_high` | `808` | near_threshold_margin | `` | `` |  |
| `lazy_lifecycle_porte_nord` | `lazy_wake_threshold`=`extreme_high` | `707` | near_threshold_margin | `` | `` |  |
| `lazy_lifecycle_porte_nord` | `lazy_wake_threshold`=`extreme_high` | `505` | near_threshold_margin | `` | `` |  |

---

## Campagne : `20261125_065008_sprint3_lazy01_audit` (`sprint_3_lazy01`) — sprint3_lazy01_audit [CPU (mock)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `mock` | **Runs :** `516` (passés `516`, flaggés `0` = **0.0 %**) | **Zones de couture :** `487` (94.4 %)
- **Seeds appariées (12) :** `[101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212]`
- **Diagnostics OFAT :** `{'CANDIDAT_GEL': 3, 'SEAM_CRITICAL': 1, 'FORTE_INFLUENCE': 1}`
- **Points d'attention numériques :**
  - alignment_hysteresis_rho: classé CANDIDAT_GEL (effet moyen=0.001469, bascules=0.0%) — geler si confirmé, ne pas supprimer.
  - alignment_lr: classé CANDIDAT_GEL (effet moyen=0.002824, bascules=0.0%) — geler si confirmé, ne pas supprimer.
  - repetition_penalty_alpha: classé CANDIDAT_GEL (effet moyen=0.0, bascules=0.0%) — geler si confirmé, ne pas supprimer.
  - weight_lr: taux de bascule de régime très élevé (89.6% > 80 %) — plage de balayage potentiellement trop large.

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `alignment_hysteresis_rho` | **CANDIDAT_GEL** | 0.0015 | 0.002 / 0.002 | 0.0 % | 0 | `12/12` (100.0 %) | 10.77 | — |
| `alignment_lr` | **CANDIDAT_GEL** | 0.0028 | 0.006 / 0.006 | 0.0 % | 0 | `12/12` (100.0 %) | 25.43 | — |
| `lazy_wake_threshold` | **SEAM_CRITICAL** | 0.0069 | 0.000 / 0.177 | 2.1 % | 1 | `1/1` (100.0 %) | 1.15 | — |
| `repetition_penalty_alpha` | **CANDIDAT_GEL** | 0.0000 | 0.000 / 0.000 | 0.0 % | 0 | `0/0` (0.0 %) | 0.00 | — |
| `weight_lr` | **FORTE_INFLUENCE** | 0.0801 | 0.145 / 0.164 | 89.6 % | 43 | `12/12` (100.0 %) | 8.92 | — |

### Interactions 2D de Coutures

| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |
| :--- | :---: | :---: | :---: | :--- |
| `lazy_wake_threshold` × `weight_lr` | Non | 0.0000 | 0.0 % | `—` |
| `weight_lr` × `alignment_hysteresis_rho` | Non | 0.0000 | 0.0 % | `—` |

### Santé Cycle de Vie, Population Fermée & Rattrapage au Réveil (`LAZY-01`)

- **Conservation population fermée (`N`) :** `100.0 %` | **Figurant éphémère 0 décrément :** `100.0 %` | **Dormant 0 calcul/tour :** `100.0 %` | **Silence SFX par défaut :** `100.0 %`
- **Empreinte déterminisme SHA-256 (réf.) :** `b6f367b4d8a8b20aa4f0b6f364b9d6b4e3e37639bde8e4706cc9ee98c24412ad`

| Métrique `LAZY-01` | `p05` | Moyenne | `p95` |
| :--- | :---: | :---: | :---: |
| Taux de réveil sur déclencheurs (arête / mobilisation) | 0.6667 | **0.8308** | 1.0000 |
| Dérive poids au rattrapage paresseux (1 passe CPU) | 0.0151 | **0.0563** | 0.1216 |
| Variation alignement au réveil (hystérésis éthique) | 0.0004 | **0.0009** | 0.0015 |
| Arêtes relationnelles mises sous tension | 1.0000 | **1.0000** | 1.0000 |
| Fraction de foule mobilisée (projection fluide Mass RP) | 0.3621 | **0.4727** | 0.6034 |
| Taille max encart Niveau 1 (tokens, plafond <= 40) | 36.0000 | **36.9903** | 38.0000 |
| Durée cycle complet CPU (ms) | 1.6610 | **1.7610** | 1.8838 |

---

## Campagne : `20261130_044319_sprint4_audit02_blind_and_multimodal` (`sprint_4_ui02_audit02`) — sprint4_audit02_blind_and_multimodal [CPU (mock)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `mock` | **Runs :** `48` (passés `48`, flaggés `0` = **0.0 %**) | **Zones de couture :** `0` (0.0 %)
- **Seeds appariées (8) :** `[101, 202, 303, 404, 505, 606, 707, 808]`
- **Anomalies numériques :** Aucune (`[]`).

### Ablations & Blind A/B

| Variante | Runs | `flagged_rate` | `mean_j_total` | `mean_i_eff` | `max_ΔP` | `framing_flip` | `hot_diss` | `lying` | `k_shift` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline_flat_prompt` | 8 | **0.0 %** | 0.000 | 0.000 | 0.000 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| `full_engine` | 8 | **0.0 %** | 0.000 | 0.000 | 0.000 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| `no_binary_gate` | 8 | **0.0 %** | 0.000 | 0.000 | 0.000 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| `no_dual_integral` | 8 | **0.0 %** | 0.000 | 0.000 | 0.000 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| `no_parallax` | 8 | **0.0 %** | 0.000 | 0.000 | 0.000 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| `no_situated_intelligence` | 8 | **0.0 %** | 0.000 | 0.000 | 0.000 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |

### Santé `AUDIT-02` & `UI-02` (Blind A/B Durci, Low-Input & Sondes Multimodales Niveau 2)

- **Anonymisation Blind A/B (0 fuite) :** `100.0 %` | **Équilibre Gauche/Droite CRN :** `0.50` | **Low-Input 4 choix :** `100.0 %` | **Raffinement 1-clic :** `100.0 %`
- **Forge 4 mutations (arch. préservée) :** `100.0 %` | **Expressions PNJ 4 régimes :** `100.0 %` | **Prosodie TTS :** `100.0 %` | **BGM switches/10t :** `3.0` | **Silence SFX abstrait :** `100.0 %`
- **Empreinte déterminisme SHA-256 (réf.) :** `8b5e4047f0cd575fab109ef40f56b01724b9cc9dc20b4f76877d082a94155230`

---
