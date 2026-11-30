# FICHIER DE TRANSMISSION D'AUDIT — `20261125_065008_sprint3_lazy01_audit`

- **Généré le :** `2026-11-25 06:50:09`
- **Dossier source :** `audits\runs\20261125_065008_sprint3_lazy01_audit`

---
## Campagne : `20261125_065008_sprint3_lazy01_audit` — sprint3_lazy01_audit [CPU (mock)]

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
