# FICHIER DE TRANSMISSION D'AUDIT — `20261125_050746_sprint1_cpu_calibration`

- **Généré le :** `2026-11-25 05:44:04`
- **Dossier source :** `audits\runs\20261125_050746_sprint1_cpu_calibration`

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
