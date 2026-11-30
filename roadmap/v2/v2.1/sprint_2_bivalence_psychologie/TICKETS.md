# SPRINT 2 (`v2.1.0`) — NOYAU BIVALENT & PSYCHOLOGIE PNJ `v2.1` (Jalon `V2.1-J2`)

* **Source :** [../specs_and_backlog_v2.1.0_unified_cognition.md](../specs_and_backlog_v2.1.0_unified_cognition.md) (Partie I § 2, § 3 & § 6, Partie II Sprint 2)
* **Dossier de sortie unifié :** [`output/`](output/) (`SPRINT_2_RUNDOWN.md`, `TEST_REPORT_SPRINT_2.md`, audits, `SPRINT_2_ALL_LOGS_AND_AUDIT.md`)
* **Pré-requis :** Porte `V2.1-J1` validée (`packages/cognitive_core` extrait).
* **Porte Go/No-Go `V2.1-J2` :** Sondes 7 & 8 vertes sous `bge-m3` réel (`0 Mo` VRAM), non-régression complète sur les Sondes 1 à 6, couverture `cognitive_core >= 90 %`.

---

## `COG-01.1` — Bivalence Cognitive (`EMULATION` / `AMPLIFICATION`) & Anti-Fermeture Sémantique
* **Statut :** `[ ]` À faire
* **Objectif :** Introduire `CognitiveMode` (`EMULATION` vs `AMPLIFICATION`), `seam_guard_margin` ($\delta_{\text{couture}} = 0.08$) et `max_density_ceiling` ($\rho_{\max} = 0.98 < 1.0$) dans `SimulationHyperparams` et le pipeline CPU en 7 étages. En mode `AMPLIFICATION`, couper $\epsilon_I$ ($\sigma_I = 0$) et remplacer le verdict binaire sec en zone de couture ($|\Delta_\theta| < \delta_{\text{couture}}$) par un objet `SeamHoldDirective` listant les conditions minimales de bascule.
* **Fichiers cibles :**
  * `packages/schemas/` (`CognitiveMode`, `SeamHoldDirective`, `SimulationHyperparams`)
  * `packages/cognitive_core/pipeline_stages_1_3.py`, `pipeline_stages_4_7.py`, `transmission.py`
  * `tests/packages/test_cognitive_bivalence.py`
* **Invariants techniques :** `0 Mo` VRAM, rétrocompatibilité totale (`cognitive_mode = "EMULATION"` par défaut), déterminisme CRN.
* **Critères d'acceptation :**
  * [ ] Divergence exacte vérifiée par tests unitaires entre `EMULATION` et `AMPLIFICATION` sur une même entrée.
  * [ ] Invariant vérifié : $\rho_k \le 0.98$ après `100` renforcements consécutifs.
  * [ ] Toute posture de certitude absolue est bloquée dès que $|\Delta_\theta| < \delta_{\text{couture}}$.
* **Sondes / Audits associés :** Non-régression Sondes 1 à 5 en `EMULATION` + tests unitaires `AMPLIFICATION`.

---

## `COG-01.2` — Typage Explicite `BIPOLAR` vs `UNIDIRECTIONAL`
* **Statut :** `[ ]` À faire
* **Objectif :** Ajouter `axis_polarity_mode` (`BIPOLAR` dans $[-1, +1]$ vs `UNIDIRECTIONAL` dans $[0, 1]$ calibré sur `ambient_floor_k` et `kappa_uni`) aux définitions d'axes afin d'éviter toute inversion artificielle négative sur les axes d'intensité pure (urgence, menace, gravité matérielle).
* **Fichiers cibles :**
  * `packages/cognitive_core/bipolar_projection.py` (ou module de projection associé)
  * `packages/schemas/` (`AxisState`, `AxisPolarityMode`)
  * `tests/packages/test_polarity_calibration.py`
* **Invariants techniques :** `0 Mo` VRAM, rétrocompatibilité à 100 % des 7 axes `rpg_engine` existants (`BIPOLAR` par défaut).
* **Critères d'acceptation :**
  * [ ] Un axe `UNIDIRECTIONAL` retourne `0.0` sur une entrée neutre et croît de manière monotone avec l'intensité sans valeur négative artificielle.
  * [ ] Test de calibration de polarité croisée validé sous `bge-m3` réel.
* **Sondes / Audits associés :** Calibration CPU `bge-m3` réel (non-régression `κ = 3.1` + contrôle `UNIDIRECTIONAL`).

---

## `COG-01.3` — Signature Topologique & Transfert par Isomorphisme (Plafond Halford $K \le 3$)
* **Statut :** `[ ]` À faire
* **Objectif :** Garantir le plafond relationnel de Halford ($K \in \{1, 2, 3\}$) sur toute la chaîne, émettre une `TopologicalSignature` normalisée et agnostique du lexique à l'Étage 6 (polarités ordonnées sur $S(T)$, signe de $J_{\text{actif}} \cdot J_{\text{global}}$, $\Delta P$, $K$, $\Delta_\theta$), et fournir un comparateur de similarité isomorphe inter-domaines.
* **Fichiers cibles :**
  * `packages/cognitive_core/isomorphism.py` (ou module dédié dans `cognitive_core`)
  * `packages/cognitive_core/pipeline_stages_4_7.py`
  * `tests/packages/test_topological_isomorphism.py`
* **Invariants techniques :** Plafond strict $K \le 3$ quel que soit le nombre d'axes clients ; sérialisation JSON sans perte.
* **Critères d'acceptation :**
  * [ ] Deux situations structurellement analogues issues de domaines lexicaux disjoints (recouvrement lexical nul) obtiennent un score d'isomorphisme $> 0.85$.
* **Sondes / Audits associés :** Tests unitaires d'isomorphisme `rpg_engine` ↔ `exocortex`.

---

## `PSY-01.1` — Dérivée d'Actualisation Émotionnelle ($\Delta_{\text{act}}$)
* **Statut :** `[ ]` À faire
* **Objectif :** Suivre par cible une attente glissante $\hat{J}_{\text{exp}}(\text{cible}, T)$ (EMA de paramètre `expectation_ema_alpha` = `0.35`) dans `world_state_json`, calculer $\Delta_{\text{act}}(T) = J_{\text{total}}(x, T) - \hat{J}_{\text{exp}}(\text{cible}, T)$ à l'Étage 4, injecter un pic de charge cognitive si $\Delta_{\text{act}} < -\tau_{\text{shock}}$ (`0.25`) ou une fenêtre d'ouverture sur $\theta_{\text{eff}}$ si $\Delta_{\text{act}} > +\tau_{\text{shock}}$, et transmettre un marqueur qualitatif sans décimale dans `LatentTransmissionProjector`.
* **Fichiers cibles :**
  * `packages/cognitive_core/pipeline_stages_4_7.py`, `transmission.py`
  * `packages/schemas/` (`expectation_ema_alpha`, `update_shock_threshold`)
  * `tests/packages/test_psy_update_delta.py`
* **Invariants techniques :** `SCHEMA_VERSION == 4` préservé (extension additive `world_state_json`), `P53` immuable, encart Niveau 1 `<= 40` tokens, `0` décimale injectée dans le prompt.
* **Critères d'acceptation :**
  * [ ] Sur une même entrée négative, un PNJ confiant ($\hat{J}_{\text{exp}} > 0$) subit une hausse de charge cognitive et une baisse temporaire d'$I_{\text{eff}}$ supérieures à un PNJ déjà méfiant ($\hat{J}_{\text{exp}} < 0$).
  * [ ] Encart Niveau 1 strictement `<= 40` tokens.
* **Sondes / Audits associés :** **Sonde 7** (`update_delta_shock`).

---

## `PSY-01.2` — Inhibition de la Satiété face aux Douleurs Épistémiques ($D_{\text{epist}}$)
* **Statut :** `[ ]` À faire
* **Objectif :** Calculer la douleur épistémique $D_{\text{epist}}(k, T) \in [0, 1]$ à l'Étage 7 (paramètres `epistemic_pain_threshold` = `0.45`, `satiety_pain_inhibition` = `0.85`, renforcée en cas de dissonance à chaud sévère) et moduler `satiety_impulse` par $(1 - \eta_{\text{inhib}} \cdot D_{\text{epist}})$ pour empêcher l'éviction artificielle d'un axe vital ou menacé.
* **Fichiers cibles :**
  * `packages/cognitive_core/pipeline_stages_4_7.py`
  * `tests/packages/test_psy_satiety_inhibition.py`
* **Invariants techniques :** `0 Mo` VRAM, immuabilité `P53`, préservation intacte de la rotation de satiété normale sur les échanges bénins.
* **Critères d'acceptation :**
  * [ ] Sur 4 tours de menace frontale contre un axe dense ($\rho_k \ge 0.80$), l'axe critique reste dans $S(T)$ au lieu d'être évincé par la satiété.
  * [ ] Sur un échange bénin, la rotation de satiété et la parallaxe `v2.0.0` demeurent inchangées.
* **Sondes / Audits associés :** **Sonde 8** (`satiety_inhibition_pain`).

---

## `AUDIT-03.1` — Sondes 7 & 8 + Campagne CPU `bge-m3` Réel
* **Statut :** `[ ]` À faire
* **Objectif :** Implémenter `update_delta_shock` (Sonde 7) et `satiety_inhibition_pain` (Sonde 8) dans `packages/audit_harness`, créer le profil `audits/profiles/v21_sprint2_psy_audit.yaml`, le brancher dans le lanceur One-Click et exécuter la campagne sous `bge-m3` réel (`0 Mo` VRAM).
* **Fichiers cibles :**
  * `packages/audit_harness/probes/update_delta_shock.py`
  * `packages/audit_harness/probes/satiety_inhibition_pain.py`
  * `audits/profiles/v21_sprint2_psy_audit.yaml`
  * `scripts/run_v2.ps1`
* **Invariants techniques :** `0 Mo` VRAM, déterminisme CRN prouvé par SHA-256, archivage dans `roadmap/v2/v2.1/sprint_2_bivalence_psychologie/output/`.
* **Critères d'acceptation :**
  * [ ] `0,0 %` flagged sur la campagne complète sous `bge-m3` réel.
  * [ ] `expectation_ema_alpha` et `satiety_pain_inhibition` caractérisés en OFAT.
  * [ ] `SPRINT_2_ALL_LOGS_AND_AUDIT.md` généré et synchronisé avec `TRANSMISSION_LATEST.md`.
* **Sondes / Audits associés :** Sondes 7 & 8 + non-régression Sondes 1 à 6.
