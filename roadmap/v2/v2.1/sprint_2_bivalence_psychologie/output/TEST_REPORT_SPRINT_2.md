# TEST REPORT — SPRINT 2 (`v2.1.0`) — NOYAU BIVALENT & PSYCHOLOGIE PNJ (`V2.1-J2`)

| Indicateur | Valeur |
| :--- | :--- |
| **Date d'exécution** | 2026-12-01 |
| **Frontières AST (`scripts/check_boundaries.py`)** | **`0` violation** (`60` fichiers `packages/`, `18` fichiers `apps/`) |
| **Suite `tests/packages/`** | **`20 / 20` PASS** (`4,48 s`, `0 Mo` VRAM, dont calibration réelle `bge-m3`) |
| **Suite `v2.0.0 / v2.1` + couverture** | **`61 / 61` PASS** (`27,92 s`, `0 Mo` VRAM) |
| **Couverture `packages/cognitive_core/`** | **`95,2 %`** (`979 / 1028` statements — cible **`>= 90 %` VALIDÉE**) |
| **Couverture globale `packages/` + `apps/rpg_engine/`** | **`88 %`** (`6037 / 6874` statements) |
| **Non-régression backend complète** | **`255 / 255` PASS** (`53,55 s`, `0` échec, `0 Mo` VRAM) |
| **Profils `dry-run`** | **`9 / 9` profils YAML VALIDÉS** (dont `v21_sprint2_psy_audit.yaml`) |
| **Non-régression Sondes 1 à 8 sous `bge-m3` réel** | **`8 / 8` sondes PASS** (`0` fuite technique, `0 Mo` VRAM) |
| **Campagne `v21_sprint2_psy_audit` (`bge-m3` réel)** | **`320 / 320` PASS (`0,0 %` flagged, `0` anomalie, `4,92 s`, `0 Mo` VRAM)** |
| **Déterminisme CRN (`SHA-256` sur 2 runs isolés)** | **`MATCH = True`** (`df2a313136171006d722ca731d1be92a0645aab2ac27a97bc58e42cbdf2b999f`) |
| **Invariant schéma SQLite** | **`SCHEMA_VERSION == 4`** (extension additive `world_state_json`, `P53` immuable) |

---

## 1. Couverture Dédiée `packages/cognitive_core/` (`95,2 % >= 90 %`)

| Module `packages/cognitive_core/` | Statements | Manqués | Couverture |
| :--- | :--- | :--- | :--- |
| `__init__.py` | `9` | `0` | **`100 %`** |
| `bipolar_projection.py` (`COG-01.2`) | `17` | `0` | **`100 %`** |
| `turn_engine.py` | `36` | `0` | **`100 %`** |
| `pipeline_stages_4_7.py` (`COG-01.1`, `PSY-01.1..2`) | `208` | `3` | **`99 %`** |
| `pipeline_stages_1_3.py` (`COG-01.1..2`) | `100` | `2` | **`98 %`** |
| `solver.py` | `133` | `3` | **`98 %`** |
| `transmission.py` (`COG-01.1`, `PSY-01.1`) | `201` | `9` | **`96 %`** |
| `low_input.py` | `78` | `4` | **`95 %`** |
| `isomorphism.py` (`COG-01.3`) | `60` | `4` | **`93 %`** |
| `embedding_interface.py` | `112` | `12` | **`89 %`** |
| `world_tensor.py` | `73` | `11` | **`85 %`** |
| `taxonomy.py` (ré-export 1 ligne) | `1` | `1` | `0 %` |
| **TOTAL `packages/cognitive_core/`** | **`1028`** | **`49`** | **`95,2 %`** |

---

## 2. Nouveaux Tests Unitaires Sprint 2 (`tests/packages/`)

| Fichier de test | Ticket | Tests | Statut |
| :--- | :--- | :--- | :--- |
| `tests/packages/test_cognitive_bivalence.py` | `COG-01.1` | `3` | **PASS** (divergence `EMULATION`/`AMPLIFICATION`, `SeamHoldDirective`, $\rho_k \le 0.98$ sur `100` tours) |
| `tests/packages/test_polarity_calibration.py` | `COG-01.2` | `4` | **PASS** (`UNIDIRECTIONAL` neutre=`0.0` monotone, rétrocompatibilité `BIPOLAR`, calibration croisée `bge-m3` réel) |
| `tests/packages/test_topological_isomorphism.py` | `COG-01.3` | `2` | **PASS** (plafond Halford $K \le 3$, score isomorphe `> 0.85` sur domaines lexicaux disjoints `rpg_engine` ↔ `exocortex`) |
| `tests/packages/test_psy_update_delta.py` | `PSY-01.1` | `3` | **PASS** (choc $\Delta_{\text{act}}$ confiant vs méfiant, `theta_relief` sur surprise positive, encart Niveau 1 `<= 40` tokens, `P53`) |
| `tests/packages/test_psy_satiety_inhibition.py` | `PSY-01.2` | `3` | **PASS** (maintien de l'axe dense menacé dans $S(T)$ sur 4 tours, rotation bénigne `v2.0.0` inchangée, renforcement dissonance à chaud) |

---

## 3. Résultats Campagne `v21_sprint2_psy_audit` (`AUDIT-03.1` — `bge-m3` Réel, `0 Mo` VRAM)

| Hyperparamètre OFAT | Diagnostic | Effet moyen | Queue `p95`/`p99` | Bascules régime | Coutures | Cohérence dir. | SNR |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `satiety_pain_inhibition` | **`FORTE_INFLUENCE`** | `0.0729` | `0.2500` / `0.2500` | `21.88 %` | `10` | `100.0 %` (`16/16`) | `2.16` |
| `epistemic_pain_threshold` | **`FORTE_INFLUENCE`** | `0.0722` | `0.2500` / `0.2500` | `20.31 %` | `10` | `100.0 %` (`16/16`) | `2.55` |
| `update_shock_threshold` | **`SEAM_CRITICAL`** | `0.0259` | `0.0550` / `0.1580` | `15.63 %` | `7` | `50.0 %` (`8/16`) | `1.77` |
| `expectation_ema_alpha` | **`SEAM_CRITICAL`** | `0.0210` | `0.0251` / `0.3333` | `6.25 %` | `4` | `62.5 %` (`10/16`) | `1.70` |

* **Sonde 7 (`update_delta_shock`) :** `160` runs, `mean_i_eff = 0.3172`, `k_shift_rate = 100 %`, `k_distribution = {1: 214, 2: 166, 3: 100}`, `0` flagged.
* **Sonde 8 (`satiety_inhibition_pain`) :** `160` runs, `mean_i_eff = 0.4098`, `k_shift_rate = 75 %`, `k_distribution = {2: 460, 3: 180}`, `0` flagged.
