# PACK DE TRANSMISSION D'AUDIT CONSOLIDÉ — `v2.0.0-civilizational-seed` (`v2`)

> Fichier unique autonome généré automatiquement pour transmission à un auditeur humain ou IA (0 dépendance externe).

| Métadonnée | Valeur |
| :--- | :--- |
| **Version / Génération** | `v2.0.0-civilizational-seed` (`tech_specs/audit/v2/`) |
| **Sprints agrégés** | `sprint_1_tax01_audit01, sprint_2_civ01, sprint_3_lazy01` |
| **Généré le** | `2026-11-25 06:51:59` |
| **Branche / Commit Git** | `main` @ `3c2ee10` (30 fichier(s) modifié(s)) |
| **Campagnes archivées dans `v2`** | `10` (historique complet conservé, zéro écrasement) |
| **Campagnes actives détaillées ci-dessous** | `5` (dernière passe de chaque canal) |

### Synthèse Tests & Couverture (`sprint_3_lazy01/TEST_REPORT_SPRINT_3.md`)

| Métrique | Valeur |
| :--- | :--- |
| **Tests `v2.0.0` (Sprints 1, 2 & 3)** | **`35 / 35` PASSED** (`22,23 s`, couverture totale **`91 %`**) |
| **Non-régression backend complète** | **`226 / 226` PASSED** (`44,46 s`, `0` échec, `SCHEMA_VERSION == 4` préservé) |
| **Latence CPU Passe 2 `CIV-01` (seuil `0.52`)** | **`46,40 ms`** en moyenne (`p95 = 48,46 ms`, densité jalons **`30,8 %`**) |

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

## Campagne : `20261125_052736_sprint1_gemma4_blind_ab` (`sprint_1_tax01_audit01`) — sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3]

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
