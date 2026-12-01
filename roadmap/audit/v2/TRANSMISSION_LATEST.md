# SPRINT 2 — PACK UNIQUE CONSOLIDÉ (RUNDOWN, TESTS, AUDIT & LOGS) — `sprint_2_bivalence_psychologie`

> Dossier unifié auto-portant (`roadmap/v2/v2.1/<sprint>/output/`). Un seul fichier suffit pour l'audit humain ou IA.

| Métadonnée | Valeur |
| :--- | :--- |
| **Sprint** | `Sprint 2` (`sprint_2_bivalence_psychologie`) |
| **Dossier de sortie** | `roadmap/v2/v2.1/sprint_2_bivalence_psychologie/output` |
| **Généré le** | `2026-12-01 02:51:56` |
| **Branche / Commit Git** | `main` @ `608be87` (31 fichier(s) modifié(s)) |
| **Campagnes d'audit agrégées** | `1` |
| **Invariants** | `0 Mo VRAM` CPU · Déterminisme CRN · `SCHEMA_VERSION == 4` (`P53`) |

---

## 1. Rundown du Sprint (`SPRINT_2_RUNDOWN.md`)

# SPRINT 2 RUNDOWN (`v2.1.0`) — NOYAU BIVALENT & PSYCHOLOGIE PNJ `v2.1` (→ Jalon `V2.1-J2`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Version & Jalon** | `v2.1.0-unified-cognition` — Candidat Porte **`V2.1-J2`** (succède au tag `v2.1.0-V2.1-J1` / `608be87`) |
| **Date** | 2026-12-01 |
| **Tickets couverts** | `COG-01.1`, `COG-01.2`, `COG-01.3`, `PSY-01.1`, `PSY-01.2`, `AUDIT-03.1` |
| **Budget VRAM** | **`0 Mo`** (tests `packages/` & non-régression `255/255`, Sondes 1 à 8 et campagne `v21_sprint2_psy_audit` sous **`bge-m3` ONNX CPU réel**) |
| **Invariants** | `0 Mo VRAM` CPU · Déterminisme **CRN** (`SHA-256` prouvé) · Immuabilité DAG (`P53`) · **`SCHEMA_VERSION == 4`** inchangé · **`0` violation AST** |

---

## 1. Phase 0 — Clôture Git du Jalon `V2.1-J1`

* Commit `608be87` (`feat(v2.1.0): validate V2.1-J1 (monorepo M1 extraction, AST boundaries, FIN-01.1..2 & Playwright E2E)`).
* Tag annoté **`v2.1.0-V2.1-J1`** posé et poussé sur `origin` (`main` + tags).

---

## 2. Phase 1 — Noyau Cognitif Bivalent & Isomorphisme (`COG-01.1` à `COG-01.3`)

### `COG-01.1` — Bivalence Cognitive (`EMULATION` / `AMPLIFICATION`) & Anti-Fermeture Sémantique
* **`packages/schemas/cognitive.py` & `__init__.py` :** ajout de `CognitiveMode` (`"EMULATION"` par défaut \| `"AMPLIFICATION"`), `seam_guard_margin` ($\delta_{\text{couture}} = 0.08$), `max_density_ceiling` ($\rho_{\max} = 0.98 < 1.0$) et `SeamHoldDirective` dans `BinaryGateResult`.
* **`packages/cognitive_core/pipeline_stages_1_3.py` :** en mode `AMPLIFICATION`, le bruit perceptif $\epsilon_I$ est strictement coupé ($\sigma_I = 0$ sur toutes les bandes de régime).
* **`packages/cognitive_core/pipeline_stages_4_7.py` & `transmission.py` :**
  * En mode `AMPLIFICATION`, toute entrée dans la zone de couture ($|\Delta_\theta| < \delta_{\text{couture}}$) suspend le verdict binaire sec et émet une `SeamHoldDirective` exposant les conditions minimales de bascule (`[Suspension de clôture]` sans décimale ni fuite technique).
  * En mode `EMULATION`, toute posture de certitude absolue reste bloquée en zone de couture (`hesitation = True`).
  * Plafond strict anti-fermeture appliqué à l'Étage 7 : $\rho_k \le \rho_{\max}$ (`0.98`, et `<= 0.95` pour l'alignement) vérifié même après `100` renforcements consécutifs.
* **Tests :** `tests/packages/test_cognitive_bivalence.py` (`3/3 PASS`).

### `COG-01.2` — Typage Explicite `BIPOLAR` vs `UNIDIRECTIONAL`
* **`packages/schemas/cognitive.py` :** ajout de `AxisPolarityMode` (`"BIPOLAR"` par défaut \| `"UNIDIRECTIONAL"`), `ambient_floor = 0.20` et `kappa_uni = 2.5` sur `AxisState`.
* **`packages/cognitive_core/bipolar_projection.py` :** module dédié implémentant $s_k^{\text{brut}} = \text{clip}(\kappa_{\text{uni}} \cdot \max(0, \cos(x, e_k^+) - \text{ambient\_floor}_k), 0, 1)$ en mode `UNIDIRECTIONAL` (et préservation à `100 %` de la formule différentielle bipolaire `κ = 3.1` en mode `BIPOLAR`), câblé dans `pipeline_stages_1_3.py` (incluant bornage `[0, 1]` sous bruit perceptif).
* **Tests :** `tests/packages/test_polarity_calibration.py` (`4/4 PASS`, incluant calibration croisée réelle sous **`bge-m3` ONNX CPU**).

### `COG-01.3` — Signature Topologique & Transfert par Isomorphisme (Plafond Halford $K \le 3$)
* **`packages/cognitive_core/isomorphism.py` :** application stricte du plafond relationnel de Halford (`enforce_halford_k`, $K \in \{1, 2, 3\}$), émission de `TopologicalSignature` agnostique du lexique à l'Étage 6 (`k_active`, `polarities`, `dissonance_product_sign`, `hot_dissonance`, `delta_parallax`, `delta_theta`, `in_seam_zone`), et comparateur `compute_isomorphism_similarity(sig_a, sig_b)`.
* **Tests :** `tests/packages/test_topological_isomorphism.py` (`2/2 PASS` — deux situations analogues sans recouvrement lexical entre `rpg_engine` et `exocortex` scorent `> 0.85`, contre `< 0.35` pour un contrôle opposé).

---

## 3. Phase 2 — Psychologie PNJ `v2.1` (`PSY-01.1` & `PSY-01.2`)

### `PSY-01.1` — Dérivée d'Actualisation Émotionnelle ($\Delta_{\text{act}}$)
* **`packages/schemas/cognitive.py` :** ajout de `expectation_ema_alpha = 0.35`, `update_shock_threshold = 0.25`, `target_expectation_ema` et `update_shock_load` sur `EntityCognitiveState` (extension additive sérialisée dans `world_state_json`, **`SCHEMA_VERSION == 4`** intact, immuabilité `P53`), et `UpdateDeltaResult` sur `TurnCognitiveTrace`.
* **`packages/cognitive_core/pipeline_stages_4_7.py` & `turn_engine.py` :** calcul de $\Delta_{\text{act}}(T) = J_{\text{total}}(x, T) - \hat{J}_{\text{exp}}(\text{cible}, T)$ à l'Étage 4 :
  * Si $\Delta_{\text{act}} < -\tau_{\text{shock}}$ : injection d'un pic de charge cognitive (`charge_spike` calibré `[0.20, 0.75]`) dégradant $I_{\text{eff}}$ et resserrant $\lambda_{\text{eff}}$ sans casser la parallaxe des agents à forte base d'intelligence.
  * Si $\Delta_{\text{act}} > +\tau_{\text{shock}}$ : allègement temporaire de friction `theta_relief` sur $\theta_{\text{eff}}$ sans réécrire brutalement $w_k$.
* **`packages/cognitive_core/transmission.py` :** marqueurs qualitatifs de choc/surprise sans décimale ni fuite technique, et garde-fou strict **`<= 40` tokens** sur l'encart Niveau 1 (`format_dormant_resonance`).
* **Tests :** `tests/packages/test_psy_update_delta.py` (`3/3 PASS`).

### `PSY-01.2` — Inhibition de la Satiété face aux Douleurs Épistémiques ($D_{\text{epist}}$)
* **`packages/schemas/cognitive.py` & `pipeline_stages_4_7.py` :** ajout de `epistemic_pain_threshold = 0.45`, `satiety_pain_inhibition = 0.85` et `compute_epistemic_pain` (renforcée en cas de dissonance à chaud sur axe dense). Modulation de `satiety_impulse` par $(1 - \eta_{\text{inhib}} \cdot D_{\text{epist}}(k, T))$ à l'Étage 7.
* **Tests :** `tests/packages/test_psy_satiety_inhibition.py` (`3/3 PASS` — maintien garanti de l'axe dense menacé dans $S(T)$ sur 4 tours consécutifs, et préservation bit-pour-bit de la rotation de satiété `v2.0.0` sur échanges bénins).

---

## 4. Phase 3 — `AUDIT-03.1` : Sondes 7 & 8 et Campagne `bge-m3` Réel

* **Sondes ajoutées (`packages/audit_harness/probes/` + shims `backend/audit/probes/`) :**
  * **Sonde 7 (`update_delta_shock`)** : confiance préalable envers `[[Émissaire Valen]]` puis trahison et réplique hostile sur 3 tours.
  * **Sonde 8 (`satiety_inhibition_pain`)** : 4 tours de menace frontale sur un axe dense ($\rho \ge 0.86$) mêlée à un cadrage commercial secondaire.
* **Profil & Lanceur :** `audits/profiles/v21_sprint2_psy_audit.yaml` (`bge_m3` ONNX CPU réel, `320` runs OFAT sur 8 seeds CRN) branché sur `-Mode audit-v21-s2` dans `scripts/run_v2.ps1` et `RUN_V2_AUDIT.bat`.
* **Résultat campagne (`20261201_024647_v21_sprint2_psy_audit_bge_m3`) :**
  * **`320 / 320` PASS (`0,0 %` flagged, `0` anomalie numérique, `4,92 s`, `0 Mo` VRAM)**.
  * **Déterminisme CRN prouvé par SHA-256 identique sur 2 exécutions indépendantes :** `df2a313136171006d722ca731d1be92a0645aab2ac27a97bc58e42cbdf2b999f`.
  * **Diagnostics OFAT (4/4 caractérisés, 0 `CANDIDAT_GEL`, 0 `INSTABLE`) :**
    * `satiety_pain_inhibition` → **`FORTE_INFLUENCE`** (`effet = 0.0729`, `p95 = 0.250`, `bascules = 21.9 %`, `cohérence = 100 %`, `SNR = 2.16`)
    * `epistemic_pain_threshold` → **`FORTE_INFLUENCE`** (`effet = 0.0722`, `p95 = 0.250`, `bascules = 20.3 %`, `cohérence = 100 %`, `SNR = 2.55`)
    * `update_shock_threshold` → **`SEAM_CRITICAL`** (`effet = 0.0259`, `p99 = 0.158`, `bascules = 15.6 %`, `coutures = 7`, `SNR = 1.77`)
    * `expectation_ema_alpha` → **`SEAM_CRITICAL`** (`effet = 0.0210`, `p99 = 0.333`, `bascules = 6.25 %`, `coutures = 4`, `SNR = 1.70`)

---

## 5. Statut de Clôture

Aucun commit ni tag `V2.1-J2` posé — prêt pour revue humaine à partir du fichier unique `output/SPRINT_2_ALL_LOGS_AND_AUDIT.md`.

---

## 2. Rapport de Tests & Couverture (`TEST_REPORT_SPRINT_2.md`)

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

---

## 3. Audits Automatisés, Métriques OFAT/Sondes, Coutures & Extraits

## Campagne : `20261201_024647_v21_sprint2_psy_audit_bge_m3` (`sprint_2_bivalence_psychologie`) — v21_sprint2_psy_audit [CPU (bge_m3)]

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

---
