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
