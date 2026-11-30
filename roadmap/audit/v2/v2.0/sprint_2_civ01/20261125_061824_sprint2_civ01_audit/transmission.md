# FICHIER DE TRANSMISSION D'AUDIT — `20261125_061824_sprint2_civ01_audit`

- **Généré le :** `2026-11-25 06:19:12`
- **Dossier source :** `audits\runs\20261125_061824_sprint2_civ01_audit`

---
## Campagne : `20261125_061824_sprint2_civ01_audit` — sprint2_civ01_audit [CPU (mock)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `mock` | **Runs :** `924` (passés `924`, flaggés `0` = **0.0 %**) | **Zones de couture :** `914` (98.9 %)
- **Seeds appariées (12) :** `[101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212]`
- **Diagnostics OFAT :** `{'SEAM_CRITICAL': 6, 'FORTE_INFLUENCE': 3, 'CANDIDAT_GEL': 1}`
- **Points d'attention numériques :**
  - niche_compensation_boost: classé CANDIDAT_GEL (effet moyen=0.001658, bascules=0.0%) — geler si confirmé, ne pas supprimer.

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `alignment_hysteresis_rho` | **SEAM_CRITICAL** | 0.0321 | 0.100 / 0.100 | 56.2 % | 27 | `7/12` (58.3 %) | 0.37 | — |
| `alignment_lr` | **SEAM_CRITICAL** | 0.0428 | 0.100 / 0.176 | 68.8 % | 33 | `9/12` (75.0 %) | 0.76 | — |
| `inheritance_ratio` | **SEAM_CRITICAL** | 0.0391 | 0.084 / 0.100 | 20.8 % | 10 | `8/12` (66.7 %) | 0.30 | — |
| `milestone_delta_threshold` | **FORTE_INFLUENCE** | 0.0781 | 0.200 / 0.277 | 75.0 % | 36 | `12/12` (100.0 %) | 3.39 | — |
| `niche_compensation_boost` | **CANDIDAT_GEL** | 0.0017 | 0.010 / 0.032 | 0.0 % | 0 | `2/3` (66.7 %) | 0.53 | — |
| `perceptual_noise_sigma` | **FORTE_INFLUENCE** | 0.0706 | 0.100 / 0.150 | 54.2 % | 26 | `7/12` (58.3 %) | 0.41 | mode=`symmetric_magnitude` |
| `repetition_penalty_alpha` | **FORTE_INFLUENCE** | 0.0702 | 0.144 / 0.150 | 47.9 % | 23 | `11/12` (91.7 %) | 1.23 | — |
| `satiety_decay` | **SEAM_CRITICAL** | 0.0244 | 0.054 / 0.100 | 16.7 % | 8 | `9/12` (75.0 %) | 0.28 | — |
| `weight_lr` | **SEAM_CRITICAL** | 0.0079 | 0.050 / 0.050 | 10.4 % | 5 | `12/12` (100.0 %) | 2.04 | — |
| `working_memory_lambda` | **SEAM_CRITICAL** | 0.0326 | 0.100 / 0.100 | 25.0 % | 12 | `11/12` (91.7 %) | 1.37 | — |

### Interactions 2D de Coutures

| Paire | Synergie | Excès effet max | Excès bascule max | Coin pic |
| :--- | :---: | :---: | :---: | :--- |
| `inheritance_ratio` × `alignment_hysteresis_rho` | Non | 0.0000 | 0.0 % | `—` |
| `weight_lr` × `inheritance_ratio` | Non | 0.0000 | 0.0 % | `—` |
| `working_memory_lambda` × `satiety_decay` | **OUI** | 0.0000 | 16.7 % | `—` |

### Santé Écologique & Dérive Multi-Générationnelle (`CIV-01`)

| Métrique Macroscopique | `p05` | Moyenne | `p95` |
| :--- | :---: | :---: | :---: |
| Entropie moyenne des 3 grilles 3×3 (anti-effondrement) | 0.9411 | **0.9618** | 0.9804 |
| Entropie grille Narrative | 0.9613 | **0.9782** | 0.9924 |
| Entropie grille Sociale | 0.9624 | **0.9818** | 0.9952 |
| Entropie grille Alignement | 0.8728 | **0.9255** | 0.9646 |
| Entropie des 4 rôles écologiques | 0.8279 | **0.9196** | 0.9753 |
| Taux de doublons consécutifs (anti-clonage) | 0.1164 | **0.1735** | 0.2169 |
| Variance finale des poids après G générations | 0.0079 | **0.0100** | 0.0113 |
| Dérive cumulée des poids (Gen 0 → Gen G) | 0.0255 | **0.0381** | 0.0519 |
| Fréquence des bascules d'alignement | 0.0000 | **0.0154** | 0.0357 |
| Densité de jalons civilisationnels | 0.8000 | **0.9201** | 1.0000 |
| Taux de bifurcations épistémiques (Pôle A vs B) | 0.7500 | **0.8587** | 1.0000 |
| Durée Passe 2 CPU (ms) | 46.9260 | **48.1450** | 50.6634 |

#### Réévaluation Horizon Long : `weight_lr` & `alignment_lr`

- **`weight_lr`** → **`SEAM_CRITICAL`** (`protect_seam_never_delete`) : effet moy. `0.0079`, `p95=0.0500`, bascules `10.4 %`, cohérence `12/12` (`SNR=2.04`)
- **`alignment_lr`** → **`SEAM_CRITICAL`** (`protect_seam_never_delete`) : effet moy. `0.0428`, `p95=0.1000`, bascules `68.8 %`, cohérence `9/12` (`SNR=0.76`)
- **`inheritance_ratio`** → **`SEAM_CRITICAL`** (`protect_seam_never_delete`) : effet moy. `0.0391`, `p95=0.0835`, bascules `20.8 %`, cohérence `8/12` (`SNR=0.30`)
- **`milestone_delta_threshold`** → **`FORTE_INFLUENCE`** (`keep_active`) : effet moy. `0.0781`, `p95=0.2000`, bascules `75.0 %`, cohérence `12/12` (`SNR=3.39`)

#### Évolution par Génération (référence)

| Gén. | Entr. Narr. | Entr. Soc. | Entr. Align. | Var. Poids | Drift Poids | Flips Align. | Bifurc. | Jalons | Doublons |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| G0 | 0.988 | 0.989 | 0.924 | 0.0141 | 0.000 | 0.00 | 0.00 | 0.00 | 0.108 |
| G1 | 0.989 | 0.989 | 0.935 | 0.0125 | 0.015 | 0.00 | 4.25 | 4.58 | 0.130 |
| G2 | 0.987 | 0.984 | 0.925 | 0.0111 | 0.027 | 0.50 | 4.25 | 4.58 | 0.158 |
| G3 | 0.978 | 0.981 | 0.935 | 0.0098 | 0.037 | 0.75 | 4.25 | 4.67 | 0.174 |
| G4 | 0.977 | 0.981 | 0.931 | 0.0098 | 0.038 | 0.58 | 4.50 | 4.58 | 0.175 |

#### Chronique Synthétique (Jalons & Lignées Marquantes — graine de référence)

- **Empreinte déterminisme SHA-256 :** `fa245fbe1644d3d224ac4b1996f8515ee12890e68a39560c4ce5b977f870e293`
- **Jalon :** Chronique G1·C1 — Purge de Sanctuaire de l'Aube (`Δ=0.50`, `gap=0.42`)
  - *Pôle A :* L'Empire du Sceau lit purge à Sanctuaire de l'Aube comme une menace subversive.
  - *Pôle B :* le Conclave des Cendres lit purge à Sanctuaire de l'Aube comme une oppression intolérable.
- **Jalon :** Chronique G1·C4 — Purge de Val du Sel (`Δ=0.50`, `gap=0.38`)
  - *Pôle A :* L'Empire du Sceau lit purge à Val du Sel comme une menace subversive.
  - *Pôle B :* le Conclave des Cendres lit purge à Val du Sel comme une oppression intolérable.
- **Jalon :** Chronique G2·C3 — Schism de Sanctuaire de l'Aube (`Δ=0.53`, `gap=0.41`)
  - *Pôle A :* L'Empire du Sceau lit schism à Sanctuaire de l'Aube comme une menace subversive.
  - *Pôle B :* le Conclave des Cendres lit schism à Sanctuaire de l'Aube comme une avancée juste.
- **Lignée `Brumeval`** (`ordre_du_sceau_1`, 3 gén.) : G1C2 (trade à Port du Serment), G1C4 (purge à Val du Sel)
- **Lignée `Dorn`** (`francs_passeurs_5`, 3 gén.) : G1C3 (purge à Marche des Épines), G1C5 (purge à Tour de Verre)
- **Lignée `Virel`** (`guilde_des_quais_2`, 3 gén.) : G1C1 (purge à Sanctuaire de l'Aube), G1C3 (purge à Marche des Épines)

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `civ_multi_gen` | `alignment_lr`=`extreme_low` | `505` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `alignment_lr`=`extreme_high` | `1111` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `working_memory_lambda`=`ref` | `505` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `weight_lr`=`low` | `101` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `working_memory_lambda__x__satiety_decay`=`low__ref` | `808` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `milestone_delta_threshold`=`extreme_high` | `1010` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `working_memory_lambda__x__satiety_decay`=`ref__low` | `404` | near_threshold_margin | `` | `` |  |
| `civ_multi_gen` | `weight_lr`=`extreme_high` | `505` | near_threshold_margin | `` | `` |  |
