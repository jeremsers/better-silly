# FICHIER DE TRANSMISSION D'AUDIT — `20261130_044242_sprint3_lazy01_audit`

- **Généré le :** `2026-11-30 04:42:48`
- **Dossier source :** `audits\runs\20261130_044242_sprint3_lazy01_audit`

---
## Campagne : `20261130_044242_sprint3_lazy01_audit` — sprint3_lazy01_audit [CPU (bge_m3)]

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
