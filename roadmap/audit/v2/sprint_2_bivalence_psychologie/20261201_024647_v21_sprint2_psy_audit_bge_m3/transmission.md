# FICHIER DE TRANSMISSION D'AUDIT — `20261201_024647_v21_sprint2_psy_audit`

- **Généré le :** `2026-12-01 02:46:53`
- **Dossier source :** `audits\runs\20261201_024647_v21_sprint2_psy_audit`

---
## Campagne : `20261201_024647_v21_sprint2_psy_audit` — v21_sprint2_psy_audit [CPU (bge_m3)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `bge_m3` | **Runs :** `320` (passés `320`, flaggés `0` = **0.0 %**) | **Zones de couture :** `280` (87.5 %)
- **Seeds appariées (8) :** `[101, 202, 303, 404, 505, 606, 707, 808]`
- **Diagnostics OFAT :** `{'FORTE_INFLUENCE': 2, 'SEAM_CRITICAL': 2}`
- **Anomalies numériques :** Aucune (`[]`).

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `epistemic_pain_threshold` | **FORTE_INFLUENCE** | 0.0722 | 0.250 / 0.250 | 20.3 % | 10 | `16/16` (100.0 %) | 2.55 | — |
| `expectation_ema_alpha` | **SEAM_CRITICAL** | 0.0210 | 0.025 / 0.333 | 6.2 % | 4 | `10/16` (62.5 %) | 1.70 | — |
| `satiety_pain_inhibition` | **FORTE_INFLUENCE** | 0.0729 | 0.250 / 0.250 | 21.9 % | 10 | `16/16` (100.0 %) | 2.16 | — |
| `update_shock_threshold` | **SEAM_CRITICAL** | 0.0259 | 0.055 / 0.158 | 15.6 % | 7 | `8/16` (50.0 %) | 1.77 | — |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `satiety_inhibition_pain` | 160 | 0.35 / 0.41 / 0.44 | -0.72 / **-0.67** / -0.62 | 0.47 | 0.0 % | 0.0 % | 0.0 % | 75.0 % | `K=2:460 K=3:180` |
| `update_delta_shock` | 160 | 0.17 / 0.32 / 0.40 | -0.43 / **-0.36** / -0.31 | 0.80 | 100.0 % | 0.0 % | 0.0 % | 100.0 % | `K=1:214 K=2:166 K=3:100` |

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `update_delta_shock` | `expectation_ema_alpha`=`extreme_low` | `101` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : loyauté envers le pacte ; c |
| `update_delta_shock` | `epistemic_pain_threshold`=`low` | `202` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : sécurité du ravitaillement  |
| `update_delta_shock` | `expectation_ema_alpha`=`extreme_high` | `101` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : loyauté envers le pacte. |
| `update_delta_shock` | `satiety_pain_inhibition`=`extreme_low` | `404` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe prudente autour de : sécurité du ravitaillement ; choc inatten |
| `update_delta_shock` | `expectation_ema_alpha`=`high` | `808` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : sécurité du ravitaillement  |
| `update_delta_shock` | `epistemic_pain_threshold`=`low` | `808` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : sécurité du ravitaillement  |
| `update_delta_shock` | `expectation_ema_alpha`=`extreme_low` | `808` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : sécurité du ravitaillement  |
| `update_delta_shock` | `satiety_pain_inhibition`=`extreme_high` | `606` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : authenticité des registres  |
