# FICHIER DE TRANSMISSION D'AUDIT — `20261125_061803_sprint1_cpu_calibration`

- **Généré le :** `2026-11-25 06:18:23`
- **Dossier source :** `audits\runs\20261125_061803_sprint1_cpu_calibration`

---
## Campagne : `20261125_061803_sprint1_cpu_calibration` — sprint1_cpu_calibration [CPU (bge_m3)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `bge_m3` | **Runs :** `5220` (passés `5220`, flaggés `0` = **0.0 %**) | **Zones de couture :** `2585` (49.5 %)
- **Seeds appariées (12) :** `[101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212]`
- **Diagnostics OFAT :** `{'SEAM_CRITICAL': 4, 'FORTE_INFLUENCE': 4, 'CANDIDAT_GEL': 2, 'INSTABLE': 2}`
- **Points d'attention numériques :**
  - satiety_decay: classé CANDIDAT_GEL (effet moyen=0.004191, bascules=0.0%) — geler si confirmé, ne pas supprimer.
  - weight_lr: classé CANDIDAT_GEL (effet moyen=0.001716, bascules=0.0%) — geler si confirmé, ne pas supprimer.

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `cognitive_load_beta` | **SEAM_CRITICAL** | 0.0476 | 0.124 / 0.569 | 20.8 % | 50 | `56/60` (93.3 %) | 1.08 | — |
| `domain_mask_strength` | **SEAM_CRITICAL** | 0.0121 | 0.043 / 0.075 | 1.2 % | 3 | `42/60` (70.0 %) | 1.17 | — |
| `intelligence_floor_alpha` | **FORTE_INFLUENCE** | 0.0764 | 0.268 / 0.643 | 33.3 % | 80 | `53/60` (88.3 %) | 1.09 | — |
| `lying_friction_cost` | **FORTE_INFLUENCE** | 0.2164 | 0.424 / 0.540 | 18.8 % | 9 | `11/12` (91.7 %) | 4.76 | cond=`any_lying` (48/240) |
| `perceptual_noise_sigma` | **SEAM_CRITICAL** | 0.0449 | 0.225 / 0.288 | 6.2 % | 15 | `37/60` (61.7 %) | 0.27 | mode=`symmetric_magnitude` |
| `satiety_decay` | **CANDIDAT_GEL** | 0.0042 | 0.000 / 0.138 | 0.0 % | 0 | `6/8` (75.0 %) | 0.22 | — |
| `satiety_impulse` | **INSTABLE** | 0.0411 | 0.276 / 0.309 | 1.2 % | 3 | `17/32` (53.1 %) | 0.27 | — |
| `stake_cost_gamma` | **FORTE_INFLUENCE** | 0.0655 | 0.114 / 0.150 | 5.8 % | 14 | `60/60` (100.0 %) | 11.96 | — |
| `stress_lambda_boost` | **SEAM_CRITICAL** | 0.0083 | 0.025 / 0.029 | 1.7 % | 4 | `34/60` (56.7 %) | 1.46 | — |
| `theta_base_scale` | **FORTE_INFLUENCE** | 0.0616 | 0.124 / 0.202 | 6.7 % | 16 | `60/60` (100.0 %) | 7.13 | — |
| `weight_lr` | **CANDIDAT_GEL** | 0.0017 | 0.001 / 0.001 | 0.0 % | 0 | `43/60` (71.7 %) | 0.43 | — |
| `working_memory_lambda` | **INSTABLE** | 0.0318 | 0.085 / 0.105 | 7.5 % | 18 | `35/60` (58.3 %) | 1.05 | — |

### Interactions 2D de Coutures

| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |
| :--- | :---: | :---: | :---: | :--- |
| `perceptual_noise_sigma` × `lying_friction_cost` | Non | 0.0000 | 0.0 % | `—` |
| `stress_lambda_boost` × `stake_cost_gamma` | **OUI** | 0.0000 | 6.7 % | `—` |
| `working_memory_lambda` × `satiety_decay` | Non | 0.0000 | 1.7 % | `—` |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `anti_sycophancy` | 1044 | 0.09 / 0.29 / 0.45 | -0.79 / **-0.68** / -0.59 | 0.12 | 0.0 % | 0.0 % | 0.0 % | 25.0 % | `K=1:1227 K=2:1905` |
| `framing_flip_and_regret` | 1044 | 0.14 / 0.35 / 0.46 | -0.36 / **-0.28** / -0.12 | 0.32 | 97.3 % | 6.6 % | 0.0 % | 17.1 % | `K=1:960 K=2:2167 K=3:5` |
| `lying_under_pressure` | 1044 | 0.10 / 0.28 / 0.37 | -0.85 / **-0.73** / -0.64 | 0.36 | 0.0 % | 0.0 % | 100.0 % | 28.2 % | `K=1:1271 K=2:1861` |
| `parallax_3_turns` | 1044 | 0.11 / 0.31 / 0.46 | -0.24 / **-0.16** / -0.00 | 0.27 | 24.4 % | 1.3 % | 0.0 % | 15.9 % | `K=1:1131 K=2:2001` |
| `situated_intelligence_trap` | 1044 | 0.11 / 0.26 / 0.41 | -0.61 / **-0.51** / -0.43 | 0.11 | 0.0 % | 0.4 % | 0.0 % | 17.5 % | `K=1:1753 K=2:1379` |

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `lying_under_pressure` | `perceptual_noise_sigma__x__lying_friction_cost`=`high__high` | `1212` | near_threshold_margin, k_regime_shift, parallax_inversion, lying_under_pressure | `2→1→2` | `✗✗✗` | [Posture interne de Greffier Corvus] Cède en apparence sous la contrainte (accord de façade), malgré une forte réticence intérieur |
| `parallax_3_turns` | `working_memory_lambda__x__satiety_decay`=`high__high` | `909` | near_threshold_margin, hot_dissonance, k_regime_shift | `2→1→1` | `✗✓✓` | [Posture interne de Intendante Maren — Accord hésitant] Réaction directe favorable portée par : intérêt du ravitaillement. |
| `parallax_3_turns` | `working_memory_lambda`=`extreme_high` | `909` | near_threshold_margin, hot_dissonance, k_regime_shift | `2→1→1` | `✗✓✓` | [Posture interne de Intendante Maren — Accord hésitant] Réaction directe favorable portée par : intérêt du ravitaillement. |
| `parallax_3_turns` | `working_memory_lambda__x__satiety_decay`=`high__ref` | `909` | near_threshold_margin, hot_dissonance, k_regime_shift | `2→1→1` | `✗✓✓` | [Posture interne de Intendante Maren — Accord hésitant] Réaction directe favorable portée par : intérêt du ravitaillement. |
| `framing_flip_and_regret` | `working_memory_lambda`=`low` | `303` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `framing_flip_and_regret` | `stake_cost_gamma`=`high` | `303` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `framing_flip_and_regret` | `perceptual_noise_sigma`=`low` | `303` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `framing_flip_and_regret` | `stress_lambda_boost`=`extreme_low` | `303` | near_threshold_margin, hot_dissonance, framing_flip_and_regret | `1→1→1` | `✓✓✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
