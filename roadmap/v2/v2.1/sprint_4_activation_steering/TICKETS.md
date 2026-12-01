# SPRINT 4 (`v2.1.0`) — CONTRÔLE SUB-LINGUISTIQUE (*ACTIVATION STEERING*) & RELEASE `v2.1.0` (Jalon `V2.1-J4`)

* **Source :** [../specs_and_backlog_v2.1.0_unified_cognition.md](../specs_and_backlog_v2.1.0_unified_cognition.md) (Partie I § 4 & § 6, Partie II Sprint 4)
* **Dossier de sortie unifié :** [`output/`](output/) (`SPRINT_4_RUNDOWN.md`, `TEST_REPORT_SPRINT_4.md`, audits, `SPRINT_4_ALL_LOGS_AND_AUDIT.md`)
* **Pré-requis :** Porte `V2.1-J2` validée (parallélisable avec Sprint 3 ; consolidation finale après `V2.1-J3`).
* **Porte Go/No-Go `V2.1-J4` (Release `v2.1.0`) :** Tous les tests `packages/`, `apps/rpg_engine`, `apps/exocortex` et E2E Playwright verts, campagne Blind A/B Steering (Sonde 9) archivée sous `gemma-4` + `bge-m3`, `SPRINT_4_ALL_LOGS_AND_AUDIT.md` & `LATEST_HANDOFF.md` audités avant pose du tag `v2.1.0`.

---

## `STEER-01.1` — Interface `BaseSteeringAdapter`, `NullSteerer` & Extension `LlamaCppConnector`
* **Statut :** `[x]` Fait
* **Objectif :** Implémenter l'abstraction `BaseSteeringAdapter` et son implémentation par défaut **`NullSteerer`** (`0 Mo` VRAM, coût nul) dans `packages/llm_runtime/steering.py`, puis étendre `LlamaCppConnector` pour transmettre les vecteurs de contrôle et leurs gains $\alpha_i$ uniquement lorsque `steering_alpha_budget > 0`.
* **Fichiers cibles :**
  * `packages/llm_runtime/steering.py`
  * `packages/llm_runtime/llama_cpp.py`
  * `packages/schemas/` (`steering_alpha_budget = 0.0` par défaut)
  * `tests/packages/test_steering_adapter.py`
* **Invariants techniques :** Par défaut (`NullSteerer`, `steering_alpha_budget = 0.0`), comportement strictement identique à `v2.0.0` (`0 Mo` VRAM sur CPU) ; zéro modification des poids GGUF ; budget de norme strict $\sum_i |\alpha_i| \le \alpha_{\text{budget}}$.
* **Critères d'acceptation :**
  * [x] En mode `NullSteerer`, aucune dépendance ni champ de steering n'est injecté dans les requêtes.
  * [x] Rejet déterministe (`ValueError` / `ValidationError`) si $\sum_i |\alpha_i| > \alpha_{\text{budget}}$.
* **Sondes / Audits associés :** Tests unitaires `test_steering_adapter.py` + non-régression `LlamaCppConnector`.

---

## `STEER-01.2` — Script Hors-Ligne d'Extraction des Vecteurs de Contrôle (`gemma-4`)
* **Statut :** `[x]` Fait
* **Objectif :** Créer un utilitaire reproductible (`scripts/extract_control_vectors.py`) extrayant hors-ligne les 4 vecteurs de contrôle sur couches intermédiaires à partir de paires contrastives versionnées :
  1. `v_defensive_restraint` (fermeté / retenue vs complaisance),
  2. `v_cognitive_tension` (dissonance / malaise sous contrainte vs aisance),
  3. `v_analytical_precision` (rigueur structurelle vs dilution narrative),
  4. `v_oblique_subtext` (sous-texte / façade sociale vs franchise directe),
  avec manifeste JSON versionné contenant les empreintes SHA-256.
* **Fichiers cibles :**
  * `scripts/extract_control_vectors.py`
  * `models/control_vectors/manifest.json` (fichiers binaires vecteurs ignorés par `.gitignore`)
* **Invariants techniques :** Extraction déterministe documentée, aucun binaire volumineux commité dans Git, compatibilité exacte avec le binaire `llama-server` local.
* **Critères d'acceptation :**
  * [x] Les 4 paires contrastives et leur protocole d'extraction sont versionnés et reproductibles.
  * [x] Le manifeste JSON vérifie les empreintes SHA-256 avant tout chargement.
* **Sondes / Audits associés :** Validation de chargement + contrôle d'intégrité SHA-256.

---

## `STEER-01.3` — Couplage Déterministe CPU $\to \alpha_{\text{steer}}$ & Sécurité GBNF
* **Statut :** `[x]` Fait
* **Objectif :** Relier les sorties du pipeline CPU ($\Delta_\theta$, `hot_dissonance`, $\Delta_{\text{act}}$, `lying_friction_cost`) au calcul déterministe des gains $\alpha_i$, avec plafonnement global $\alpha_{\text{budget}}$, garde-fou anti-boucle et compatibilité stricte GBNF.
* **Fichiers cibles :**
  * `packages/llm_runtime/steering_mapper.py` (ou dans `steering.py`)
  * `tests/packages/test_steering_coupling.py`
* **Invariants techniques :** Déterminisme strict, monotonie bornée, `temperature <= 0.85`, `0` contournement GBNF, `0` fuite `<|channel>thought`.
* **Critères d'acceptation :**
  * [x] Tests unitaires prouvant le bornage $\sum |\alpha_i| \le \alpha_{\text{budget}}$ et la monotonie vis-à-vis de $\Delta_\theta$, `hot_dissonance`, $\Delta_{\text{act}}$ et `lying_friction_cost`.
  * [x] `0` violation GBNF et `0` troncature sur les runs de stress.
* **Sondes / Audits associés :** Tests de stress GBNF + pré-contrôle CPU.

---

## `AUDIT-03.3` — Sonde 9 (`steering_ablation_ab`) en Blind A/B Réel `gemma-4` & Consolidation `v2.1.0`
* **Statut :** `[x]` Fait (revue humaine Blind A/B prête, rideau fermé)
* **Objectif :** Exécuter la campagne Blind A/B appariée (`prompt_only` vs `steering_only` vs `hybrid`) sur les Sondes 1, 2 et 4 sous `gemma-4` + `bge-m3` réel, décider factuellement du mode par défaut recommandé (`prompt_only` vs `hybrid`), compiler `LATEST_HANDOFF.md` et consolider les livrables de release `v2.1.0` dans `output/`.
* **Fichiers cibles :**
  * `packages/audit_harness/probes/steering_ablation_ab.py`
  * `audits/profiles/v21_sprint4_steering_blind_ab.yaml`
  * `roadmap/v2/v2.1/sprint_4_activation_steering/output/` (`SPRINT_4_RUNDOWN.md`, `TEST_REPORT_SPRINT_4.md`, `SPRINT_4_ALL_LOGS_AND_AUDIT.md`)
* **Invariants techniques :** `0,0 %` fuite `<|channel>thought`, `0` réponse vide, `0` troncature, équilibre Blind A/B `L/R = 0.50`, `0` fuite d'anonymisation, arrêt propre `llama-server` dans `finally`.
* **Critères d'acceptation :**
  * [x] Campagne Blind A/B Sonde 9 complète et archivée sous `output/` avec `0` casse LLM et `0` fuite d'anonymisation.
  * [x] Paquet aveugle `BLIND_AB_HUMAN_REVIEW.md` et clé scellée séparée prêts pour dépouillement humain et décision finale du mode par défaut.
  * [x] `SPRINT_4_ALL_LOGS_AND_AUDIT.md` et `LATEST_HANDOFF.md` prêts pour revue `V2.1-J4` avant tag `v2.1.0`.
* **Sondes / Audits associés :** **Sonde 9** (`steering_ablation_ab`) sous `gemma-4` + `bge-m3` réel + suite complète non-régression `v2.1.0`.
