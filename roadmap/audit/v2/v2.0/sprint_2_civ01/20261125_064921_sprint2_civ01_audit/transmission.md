# FICHIER DE TRANSMISSION D'AUDIT — `20261125_064921_sprint2_civ01_audit`

- **Généré le :** `2026-11-25 06:50:07`
- **Dossier source :** `audits\runs\20261125_064921_sprint2_civ01_audit`

---
## Campagne : `20261125_064921_sprint2_civ01_audit` — sprint2_civ01_audit [CPU (mock)]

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
