# AUDIT COMPLET DU DÉCOUPAGE `v2.1.0` (`roadmap/v2/v2.1/`)

> Généré le `2026-11-30 05:30:31` — Concaténation intégrale de tous les fichiers présents sous `roadmap/v2/v2.1/`.

## Inventaire des fichiers inclus

| # | Chemin relatif (`roadmap/v2/v2.1/`) | Lignes | Taille |
| :---: | :--- | :---: | :---: |
| 1 | `README.md` | 45 | 3.6 Ko |
| 2 | `sprint_1_monorepo_finitions/TICKETS.md` | 70 | 5.3 Ko |
| 3 | `sprint_1_monorepo_finitions/output/.gitkeep` | 1 | 0.1 Ko |
| 4 | `sprint_2_bivalence_psychologie/TICKETS.md` | 97 | 8.0 Ko |
| 5 | `sprint_2_bivalence_psychologie/output/.gitkeep` | 1 | 0.1 Ko |
| 6 | `sprint_3_exocortex_compiler/TICKETS.md` | 68 | 5.6 Ko |
| 7 | `sprint_3_exocortex_compiler/output/.gitkeep` | 1 | 0.1 Ko |
| 8 | `sprint_4_activation_steering/TICKETS.md` | 71 | 5.9 Ko |
| 9 | `sprint_4_activation_steering/output/.gitkeep` | 1 | 0.1 Ko |
| 10 | `specs_and_backlog_v2.1.0_unified_cognition.md` | 422 | 29.0 Ko |

---

<!-- ==================== [1/10] README.md ==================== -->
# [1/10] FICHIER : `roadmap/v2/v2.1/README.md`

# FEUILLE DE ROUTE `v2.1.0` (`v2.1.0-unified-cognition`) — INDEX & PROTOCOLE DE SORTIE

* **Spécification & backlog de référence :** [specs_and_backlog_v2.1.0_unified_cognition.md](specs_and_backlog_v2.1.0_unified_cognition.md)
* **Socle hérité (archivé) :** `v2.0.0-civilizational-seed` ([../v2.0/](../v2.0/), tags `v2.0.0-V2-J1` à `v2.0.0-V2-J4` & `v2.0.0`)
* **Invariants permanents :** **`0 Mo` VRAM supplémentaire** sur toute la logique CPU / tests `packages/` / audits CPU · déterminisme strict (**CRN**) · immuabilité DAG (`P53`, `SCHEMA_VERSION == 4`) · hygiène LLM stricte (`0` fuite `<|channel>thought`, `0` réponse vide, `0` troncature) · outillage One-Click branché avant clôture.

---

## 1. Index des Sprints `v2.1.0`

| Sprint | Dossier | Jalon Go/No-Go | Tickets | Pré-requis | Budget VRAM tests/audits CPU |
| :--- | :--- | :---: | :--- | :---: | :---: |
| **Sprint 1** | [sprint_1_monorepo_finitions/](sprint_1_monorepo_finitions/TICKETS.md) | **`V2.1-J1`** | `FIN-01.1`, `FIN-01.2`, `MONO-01.1`, `MONO-01.2` | Tag `v2.0.0` | `0 Mo` |
| **Sprint 2** | [sprint_2_bivalence_psychologie/](sprint_2_bivalence_psychologie/TICKETS.md) | **`V2.1-J2`** | `COG-01.1`, `COG-01.2`, `COG-01.3`, `PSY-01.1`, `PSY-01.2`, `AUDIT-03.1` | `V2.1-J1` | `0 Mo` |
| **Sprint 3** | [sprint_3_exocortex_compiler/](sprint_3_exocortex_compiler/TICKETS.md) | **`V2.1-J3`** | `EXO-01.1`, `EXO-01.2`, `EXO-01.3`, `AUDIT-03.2` | `V2.1-J2` | `0 Mo` |
| **Sprint 4** | [sprint_4_activation_steering/](sprint_4_activation_steering/TICKETS.md) | **`V2.1-J4`** | `STEER-01.1`, `STEER-01.2`, `STEER-01.3`, `AUDIT-03.3` | `V2.1-J2` (parallélisable S3) | `0 Mo` CPU / `gemma-4` Sonde 9 |

---

## 2. Règle Permanente de Sortie de Sprint — Dossier Unifié `output/`

**Clause obligatoire de clôture pour chaque sprint `v2.1` :** aucune porte Go/No-Go (`V2.1-J1` à `V2.1-J4`) ne peut être présentée à la revue sans son dossier unique auto-portant **`roadmap/v2/v2.1/<sprint>/output/`** contenant exactement les 3 familles d'artefacts suivantes :

1. **Audit automatisé :** résultats horodatés générés par le harnais d'audit pour le sprint (`summary.json`, `report.html`, `seam_cases_sample.jsonl`, `profile.yaml`, et référence/extrait de `runs.jsonl` pour le sprint).
2. **Rundown du sprint :**
   * `SPRINT_<X>_RUNDOWN.md` (résumé des livrables, décisions d'architecture, statut des invariants `0 Mo VRAM` / CRN / `SCHEMA_VERSION == 4`),
   * `TEST_REPORT_SPRINT_<X>.md` (résultats `pytest`, couverture `packages/` et `apps/`, `tsc --noEmit`, `vitest`, Playwright E2E).
3. **Fichier unique consolidé des logs & métriques :** **`SPRINT_<X>_ALL_LOGS_AND_AUDIT.md`** (automatiquement synchronisé avec `roadmap/audit/v2/TRANSMISSION_LATEST.md`) concaténant de manière structurée et lisible :
   * le rundown du sprint,
   * le rapport de tests et de couverture,
   * les tableaux d'audit et métriques OFAT / sondes / coutures,
   * les extraits pertinents de logs, duels Blind A/B appariés et traces de coutures,

   de sorte qu'un auditeur humain ou IA puisse inspecter l'intégralité du sprint en **ouvrant un seul fichier** dans `output/`.

### Commande One-Click de génération (`0 Mo` VRAM)

```powershell
# Génère roadmap/v2/v2.1/<sprint>/output/SPRINT_<X>_ALL_LOGS_AND_AUDIT.md
# et synchronise roadmap/audit/v2/TRANSMISSION_LATEST.md :
.\RUN_V2_AUDIT.bat -Mode export-md -SprintDir roadmap\v2\v2.1\sprint_1_monorepo_finitions -NoOpenReport

# Equivalent CLI direct :
.\.venv\Scripts\python.exe -m backend.audit.md_exporter --version v2 --sprint-output-dir roadmap/v2/v2.1/sprint_1_monorepo_finitions
```

---

<!-- ==================== [2/10] sprint_1_monorepo_finitions/TICKETS.md ==================== -->
# [2/10] FICHIER : `roadmap/v2/v2.1/sprint_1_monorepo_finitions/TICKETS.md`

# SPRINT 1 (`v2.1.0`) — FINITIONS `V2-J4` & EXTRACTION MONOREPO (`M1` → Jalon `V2.1-J1`)

* **Source :** [../specs_and_backlog_v2.1.0_unified_cognition.md](../specs_and_backlog_v2.1.0_unified_cognition.md) (Partie I § 1 & § 5.1, Partie II Sprint 1)
* **Dossier de sortie unifié :** [`output/`](output/) (`SPRINT_1_RUNDOWN.md`, `TEST_REPORT_SPRINT_1.md`, audits, `SPRINT_1_ALL_LOGS_AND_AUDIT.md`)
* **Pré-requis :** Tag `v2.0.0` (`V2-J4`) clôturé et poussé.
* **Porte Go/No-Go `V2.1-J1` :** `0` régression backend/frontend (`232+` backend, `100` frontend), E2E Playwright vert sur navigateur réel, `check_boundaries.py` actif en CI/pytest, `0 Mo` VRAM sur toute la suite `packages/`.

---

## `FIN-01.1` — Correctifs `md_exporter.py` & Lisibilité `audit-sprint4`
* **Statut :** `[ ]` À faire (note : la clôture Git `v2.0.0-V2-J4` / `v2.0.0` est déjà réalisée en Phase 0)
* **Objectif :** Corriger l'alignement strict du tableau `Synthèse Tests & Couverture` dans `md_exporter.py` (éviter l'injection d'une ligne 5 colonnes dans un en-tête 2 colonnes) et masquer/remplacer conditionnellement la table `Ablations & Blind A/B` à zéros sur les profils purement UI/multimodaux (`audit-sprint4`).
* **Fichiers cibles :**
  * `backend/audit/md_exporter.py` (puis `packages/audit_harness/md_exporter.py`)
  * `tests/test_v2_audit02_blind_and_multimodal.py`
* **Invariants techniques :** `0 Mo` VRAM, rétrocompatibilité totale de `EXPORT_AUDIT_MD.bat` et des archives `roadmap/audit/v2/v2.0/`.
* **Critères d'acceptation :**
  * [ ] `TRANSMISSION_LATEST.md` passe un contrôle syntaxique de tableaux Markdown (nombre de colonnes cohérent par tableau).
  * [ ] `audit-sprint4` n'affiche plus de tableau d'ablation rempli de `0.000`.
* **Sondes / Audits associés :** `sprint4_audit02_blind_and_multimodal.yaml` + contrôle automatisé de sortie `md_exporter.py`.

---

## `FIN-01.2` — Exécution E2E Playwright Réelle & Branchement One-Click (`-Mode e2e`)
* **Statut :** `[ ]` À faire
* **Objectif :** Exécuter `frontend/e2e/v2_civilizational_seed.spec.ts` contre les serveurs backend/frontend locaux réels, stabiliser tout sélecteur ou temporisation, et exposer `-Mode e2e` dans `scripts/run_v2.ps1` / `RUN_V2_AUDIT.bat`.
* **Fichiers cibles :**
  * `frontend/e2e/v2_civilizational_seed.spec.ts`
  * `frontend/playwright.config.ts`
  * `scripts/run_v2.ps1`, `RUN_V2_AUDIT.bat`
* **Invariants techniques :** Arrêt propre garanti (`try / finally`) de tous les serveurs démarrés par le script ; `0 Mo` VRAM (moteurs mockés pour l'E2E UI).
* **Critères d'acceptation :**
  * [ ] Scénario E2E Playwright `PASS` sur navigateur réel (Genèse 1 phrase + seed → Registre dormants → Matérialisation `P53` → Forge située → X-Ray).
  * [ ] `-Mode e2e` exécutable en un clic sans laisser aucun processus orphelin après fin ou erreur.
* **Sondes / Audits associés :** Suite Playwright E2E + journal de trace archivé dans `output/`.

---

## `MONO-01.1` — Initialisation du Workspace Monorepo & Extraction des `packages/`
* **Statut :** `[ ]` À faire
* **Objectif :** Structurer le workspace unifié (`pyproject.toml`) et extraire les 5 packages partagés sans aucune dépendance vers `apps/` :
  1. `packages/schemas/` (contrats Pydantic versionnés)
  2. `packages/cognitive_core/` (pipeline CPU 7 étages, solveur, taxonomie, transmission)
  3. `packages/memory_topology/` (`bge-m3` ONNX CPU, LanceDB, SQLite Graph, hydratation paresseuse)
  4. `packages/llm_runtime/` (`LlamaCppConnector`, GBNF, gestion budget additif)
  5. `packages/audit_harness/` (runner CRN, sweeps, triage, Blind A/B, `md_exporter`)
* **Fichiers cibles :**
  * `pyproject.toml`
  * `packages/{schemas,cognitive_core,memory_topology,llm_runtime,audit_harness}/`
  * `tests/packages/`
* **Invariants techniques :** Règle de dépendance unidirectionnelle stricte (`apps/* → packages/audit_harness → packages/cognitive_core → packages/schemas`) ; **`0 Mo` VRAM** sur toute la suite `tests/packages/`.
* **Critères d'acceptation :**
  * [ ] Aucun fichier de `packages/` n'importe un module issu de `apps/`.
  * [ ] `pytest tests/packages/` passe à `100 %` en `0 Mo` VRAM.
* **Sondes / Audits associés :** `dry-run` de tous les profils YAML + non-régression CPU Sprints 1–4.

---

## `MONO-01.2` — Migration `apps/rpg_engine` & Garde-Fou AST `scripts/check_boundaries.py`
* **Statut :** `[ ]` À faire
* **Objectif :** Migrer le code métier Better-Silly (`TAX-01`, `CIV-01`, `LAZY-01`, `SFX-01`, `UI-02`) dans `apps/rpg_engine/` en consommant `packages/*`, et intégrer `scripts/check_boundaries.py` (analyse AST des imports Python) dans la suite `pytest` et le lanceur One-Click.
* **Fichiers cibles :**
  * `apps/rpg_engine/`
  * `scripts/check_boundaries.py`
  * `tests/apps/` & `scripts/run_v2.ps1`
* **Invariants techniques :** Iso-fonctionnalité stricte (`SCHEMA_VERSION == 4`, `P53`, `0` régression backend/frontend), isolation physique `data/rpg/`.
* **Critères d'acceptation :**
  * [ ] `232+` tests backend et `100` tests frontend verts sans régression.
  * [ ] `scripts/check_boundaries.py` échoue immédiatement si un import interdit (`apps/exocortex ↔ apps/rpg_engine` ou `packages/ → apps/`) est introduit.
* **Sondes / Audits associés :** Vérification AST `check_boundaries.py` + `audit-sprint4` + `SPRINT_1_ALL_LOGS_AND_AUDIT.md`.

---

<!-- ==================== [3/10] sprint_1_monorepo_finitions/output/.gitkeep ==================== -->
# [3/10] FICHIER : `roadmap/v2/v2.1/sprint_1_monorepo_finitions/output/.gitkeep`

# Dossier unifié de sortie du Sprint 1 (`v2.1.0`) — audits, rundown, test report et `SPRINT_1_ALL_LOGS_AND_AUDIT.md`.

---

<!-- ==================== [4/10] sprint_2_bivalence_psychologie/TICKETS.md ==================== -->
# [4/10] FICHIER : `roadmap/v2/v2.1/sprint_2_bivalence_psychologie/TICKETS.md`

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

---

<!-- ==================== [5/10] sprint_2_bivalence_psychologie/output/.gitkeep ==================== -->
# [5/10] FICHIER : `roadmap/v2/v2.1/sprint_2_bivalence_psychologie/output/.gitkeep`

# Dossier unifié de sortie du Sprint 2 (`v2.1.0`) — audits, rundown, test report et `SPRINT_2_ALL_LOGS_AND_AUDIT.md`.

---

<!-- ==================== [6/10] sprint_3_exocortex_compiler/TICKETS.md ==================== -->
# [6/10] FICHIER : `roadmap/v2/v2.1/sprint_3_exocortex_compiler/TICKETS.md`

# SPRINT 3 (`v2.1.0`) — GREFFE EXOCORTEX (`M2`) & COMPILATEUR DE CONTEXTE TOPOLOGIQUE (`M3` → Jalon `V2.1-J3`)

* **Source :** [../specs_and_backlog_v2.1.0_unified_cognition.md](../specs_and_backlog_v2.1.0_unified_cognition.md) (Partie I § 2.1, § 2.3 & § 5.2, Partie II Sprint 3)
* **Dossier de sortie unifié :** [`output/`](output/) (`SPRINT_3_RUNDOWN.md`, `TEST_REPORT_SPRINT_3.md`, audits, `SPRINT_3_ALL_LOGS_AND_AUDIT.md`)
* **Pré-requis :** Porte `V2.1-J2` validée (`CognitiveMode.AMPLIFICATION` + `SeamHoldDirective` + `UNIDIRECTIONAL` opérationnels).
* **Porte Go/No-Go `V2.1-J3` :** `ContextCompiler` supérieur au RAG plat sur la Sonde 10 sous `bge-m3` réel (`>= 90 %` détection contradictions cachées à 2 sauts), isolation stricte `data/exocortex/` vs `data/rpg/`, `LATEST_HANDOFF.md` validé (`<= 150 Ko`).

---

## `EXO-01.1` — Import de `cerveau-deux` dans `apps/exocortex` & Mutualisation Runtime
* **Statut :** `[ ]` À faire
* **Objectif :** Migrer les collecteurs (Obsidian `watchdog`, télémétrie locale), le distillateur et l'interface Streamlit dans `apps/exocortex/`, en mutualisant l'inférence via `packages/llm_runtime` et les embeddings/stockages via `packages/memory_topology`, avec isolation physique complète sous `data/exocortex/`.
* **Fichiers cibles :**
  * `apps/exocortex/{collectors,distiller,ui}/`
  * `packages/memory_topology/` (Obsidian IO, SQLite Graph, LanceDB)
  * `tests/apps/test_exocortex_runtime.py`
* **Invariants techniques :** Isolation stricte `apps/exocortex` ↔ `apps/rpg_engine` vérifiée par `scripts/check_boundaries.py` ; isolation physique `data/exocortex/` vs `data/rpg/` ; un seul `LlamaCppConnector` et un seul bridge `bge-m3` CPU partagés (`0 Mo` VRAM supp.).
* **Critères d'acceptation :**
  * [ ] `scripts/check_boundaries.py` 100 % vert.
  * [ ] Un seul client `llama-server` (budget additif + split `thought`/`reply`) et un seul bridge `bge-m3` CPU utilisés par les deux verticales.
* **Sondes / Audits associés :** `check_boundaries.py` + tests d'intégration `tests/apps/test_exocortex_runtime.py`.

---

## `EXO-01.2` — Implémentation du `ContextCompiler` (`AMPLIFICATION`)
* **Statut :** `[ ]` À faire
* **Objectif :** Créer `apps/exocortex/context_compiler/` instanciant `packages/cognitive_core` en mode **`AMPLIFICATION`** : ancres bipolaires/unidirectionnelles sur les axes de projets, extension *Graph RAG* SQLite à 1–2 sauts avec **contre-arête forcée** (`contredit` / `bloque`), détection de dissonance à chaud inter-notes, suivi de parallaxe inter-sessions ($\Delta P$) et sortie compacte `[Contexte compilé]` bornée sous plafond Halford ($K \le 3$).
* **Fichiers cibles :**
  * `apps/exocortex/context_compiler/`
  * `packages/memory_topology/sqlite_graph.py`
  * `tests/apps/test_context_compiler.py`
* **Invariants techniques :** Temps de compilation CPU `< 50 ms` (cache `bge-m3` chaud, `0 Mo` VRAM) ; plafond Halford $K \le 3$ ; anti-fermeture sémantique en zone de couture (`SeamHoldDirective`).
* **Critères d'acceptation :**
  * [ ] Latence CPU `< 50 ms` mesurée sur corpus de test.
  * [ ] Remontée vérifiée d'au moins 1 contre-arête SQLite (`contredit`/`bloque` à `<= 2` sauts) invisible au seul cosinus LanceDB.
  * [ ] Bloc `[Contexte compilé]` sérialisable et sans fuite de jargon technique brut.
* **Sondes / Audits associés :** **Sonde 10** (`exocortex_topology_probe`).

---

## `EXO-01.3` — Export `LATEST_HANDOFF.md` Universel & `RUN_WORKSPACE.bat`
* **Statut :** `[ ]` À faire
* **Objectif :** Unifier l'exporteur de transmission (`packages/audit_harness/md_exporter.py`) pour produire un handoff universel `audits/LATEST_HANDOFF.md` (`<= 150 Ko`, zéro dépendance externe) couvrant `rpg_engine` et `exocortex` (tout en maintenant le dossier unifié `output/` par sprint), et livrer le lanceur One-Click `RUN_WORKSPACE.bat`.
* **Fichiers cibles :**
  * `packages/audit_harness/md_exporter.py`
  * `RUN_WORKSPACE.bat`, `scripts/run_v2.ps1`
  * `tests/packages/test_handoff_export.py`
* **Invariants techniques :** `0 Mo` VRAM, taille `<= 150 Ko`, zéro dépendance externe, compatibilité UTF-8 BOM PowerShell 5.1.
* **Critères d'acceptation :**
  * [ ] Export `LATEST_HANDOFF.md` généré en 1 clic, taille `<= 150 Ko`.
  * [ ] `RUN_WORKSPACE.bat` couvre les modes `rpg_engine`, `exocortex`, `packages`, audits et `export-md`.
* **Sondes / Audits associés :** Self-check du lanceur + validation de taille et de structure Markdown.

---

## `AUDIT-03.2` — Sonde 10 (`exocortex_topology_probe`) & Campagne d'Audit Exocortex
* **Statut :** `[ ]` À faire
* **Objectif :** Construire un corpus synthétique déterministe de notes Obsidian + graphe SQLite contenant des contradictions cachées à 2 sauts et des zones de couture ambiguës, implémenter la Sonde 10 (`exocortex_topology_probe`) et exécuter le profil `audits/profiles/v21_sprint3_exocortex_audit.yaml` sous `bge-m3` réel (ablation `ContextCompiler` vs RAG plat).
* **Fichiers cibles :**
  * `packages/audit_harness/probes/exocortex_topology_probe.py`
  * `audits/profiles/v21_sprint3_exocortex_audit.yaml`
  * `scripts/run_v2.ps1`
* **Invariants techniques :** `0 Mo` VRAM, déterminisme CRN par SHA-256, archivage complet dans `roadmap/v2/v2.1/sprint_3_exocortex_compiler/output/`.
* **Critères d'acceptation :**
  * [ ] Taux de détection de contradiction cachée `>= 90 %` (supérieur au RAG plat en ablation appariée).
  * [ ] `100 %` de suspension de clôture (`SeamHoldDirective`) sur les requêtes en zone de couture.
  * [ ] `SPRINT_3_ALL_LOGS_AND_AUDIT.md` généré et synchronisé avec `TRANSMISSION_LATEST.md`.
* **Sondes / Audits associés :** **Sonde 10** (`exocortex_topology_probe`) en ablation appariée sous `bge-m3` réel.

---

<!-- ==================== [7/10] sprint_3_exocortex_compiler/output/.gitkeep ==================== -->
# [7/10] FICHIER : `roadmap/v2/v2.1/sprint_3_exocortex_compiler/output/.gitkeep`

# Dossier unifié de sortie du Sprint 3 (`v2.1.0`) — audits, rundown, test report et `SPRINT_3_ALL_LOGS_AND_AUDIT.md`.

---

<!-- ==================== [8/10] sprint_4_activation_steering/TICKETS.md ==================== -->
# [8/10] FICHIER : `roadmap/v2/v2.1/sprint_4_activation_steering/TICKETS.md`

# SPRINT 4 (`v2.1.0`) — CONTRÔLE SUB-LINGUISTIQUE (*ACTIVATION STEERING*) & RELEASE `v2.1.0` (Jalon `V2.1-J4`)

* **Source :** [../specs_and_backlog_v2.1.0_unified_cognition.md](../specs_and_backlog_v2.1.0_unified_cognition.md) (Partie I § 4 & § 6, Partie II Sprint 4)
* **Dossier de sortie unifié :** [`output/`](output/) (`SPRINT_4_RUNDOWN.md`, `TEST_REPORT_SPRINT_4.md`, audits, `SPRINT_4_ALL_LOGS_AND_AUDIT.md`)
* **Pré-requis :** Porte `V2.1-J2` validée (parallélisable avec Sprint 3 ; consolidation finale après `V2.1-J3`).
* **Porte Go/No-Go `V2.1-J4` (Release `v2.1.0`) :** Tous les tests `packages/`, `apps/rpg_engine`, `apps/exocortex` et E2E Playwright verts, campagne Blind A/B Steering (Sonde 9) archivée sous `gemma-4` + `bge-m3`, `SPRINT_4_ALL_LOGS_AND_AUDIT.md` & `LATEST_HANDOFF.md` audités avant pose du tag `v2.1.0`.

---

## `STEER-01.1` — Interface `BaseSteeringAdapter`, `NullSteerer` & Extension `LlamaCppConnector`
* **Statut :** `[ ]` À faire
* **Objectif :** Implémenter l'abstraction `BaseSteeringAdapter` et son implémentation par défaut **`NullSteerer`** (`0 Mo` VRAM, coût nul) dans `packages/llm_runtime/steering.py`, puis étendre `LlamaCppConnector` pour transmettre les vecteurs de contrôle et leurs gains $\alpha_i$ uniquement lorsque `steering_alpha_budget > 0`.
* **Fichiers cibles :**
  * `packages/llm_runtime/steering.py`
  * `packages/llm_runtime/llama_cpp.py`
  * `packages/schemas/` (`steering_alpha_budget = 0.0` par défaut)
  * `tests/packages/test_steering_adapter.py`
* **Invariants techniques :** Par défaut (`NullSteerer`, `steering_alpha_budget = 0.0`), comportement strictement identique à `v2.0.0` (`0 Mo` VRAM sur CPU) ; zéro modification des poids GGUF ; budget de norme strict $\sum_i |\alpha_i| \le \alpha_{\text{budget}}$.
* **Critères d'acceptation :**
  * [ ] En mode `NullSteerer`, aucune dépendance ni champ de steering n'est injecté dans les requêtes.
  * [ ] Rejet déterministe (`ValueError` / `ValidationError`) si $\sum_i |\alpha_i| > \alpha_{\text{budget}}$.
* **Sondes / Audits associés :** Tests unitaires `test_steering_adapter.py` + non-régression `LlamaCppConnector`.

---

## `STEER-01.2` — Script Hors-Ligne d'Extraction des Vecteurs de Contrôle (`gemma-4`)
* **Statut :** `[ ]` À faire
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
  * [ ] Les 4 paires contrastives et leur protocole d'extraction sont versionnés et reproductibles.
  * [ ] Le manifeste JSON vérifie les empreintes SHA-256 avant tout chargement.
* **Sondes / Audits associés :** Validation de chargement + contrôle d'intégrité SHA-256.

---

## `STEER-01.3` — Couplage Déterministe CPU $\to \alpha_{\text{steer}}$ & Sécurité GBNF
* **Statut :** `[ ]` À faire
* **Objectif :** Relier les sorties du pipeline CPU ($\Delta_\theta$, `hot_dissonance`, $\Delta_{\text{act}}$, `lying_friction_cost`) au calcul déterministe des gains $\alpha_i$, avec plafonnement global $\alpha_{\text{budget}}$, garde-fou anti-boucle et compatibilité stricte GBNF.
* **Fichiers cibles :**
  * `packages/llm_runtime/steering_mapper.py` (ou dans `steering.py`)
  * `tests/packages/test_steering_coupling.py`
* **Invariants techniques :** Déterminisme strict, monotonie bornée, `temperature <= 0.85`, `0` contournement GBNF, `0` fuite `<|channel>thought`.
* **Critères d'acceptation :**
  * [ ] Tests unitaires prouvant le bornage $\sum |\alpha_i| \le \alpha_{\text{budget}}$ et la monotonie vis-à-vis de $\Delta_\theta$, `hot_dissonance`, $\Delta_{\text{act}}$ et `lying_friction_cost`.
  * [ ] `0` violation GBNF et `0` troncature sur les runs de stress.
* **Sondes / Audits associés :** Tests de stress GBNF + pré-contrôle CPU.

---

## `AUDIT-03.3` — Sonde 9 (`steering_ablation_ab`) en Blind A/B Réel `gemma-4` & Consolidation `v2.1.0`
* **Statut :** `[ ]` À faire
* **Objectif :** Exécuter la campagne Blind A/B appariée (`prompt_only` vs `steering_only` vs `hybrid`) sur les Sondes 1, 2 et 4 sous `gemma-4` + `bge-m3` réel, décider factuellement du mode par défaut recommandé (`prompt_only` vs `hybrid`), compiler `LATEST_HANDOFF.md` et consolider les livrables de release `v2.1.0` dans `output/`.
* **Fichiers cibles :**
  * `packages/audit_harness/probes/steering_ablation_ab.py`
  * `audits/profiles/v21_sprint4_steering_blind_ab.yaml`
  * `roadmap/v2/v2.1/sprint_4_activation_steering/output/` (`SPRINT_4_RUNDOWN.md`, `TEST_REPORT_SPRINT_4.md`, `SPRINT_4_ALL_LOGS_AND_AUDIT.md`)
* **Invariants techniques :** `0,0 %` fuite `<|channel>thought`, `0` réponse vide, `0` troncature, équilibre Blind A/B `L/R = 0.50`, `0` fuite d'anonymisation, arrêt propre `llama-server` dans `finally`.
* **Critères d'acceptation :**
  * [ ] Campagne Blind A/B Sonde 9 complète et archivée sous `output/` avec `0` casse LLM et `0` fuite d'anonymisation.
  * [ ] Décision documentée (`prompt_only` vs `hybrid`) appuyée sur les scores Blind A/B.
  * [ ] `SPRINT_4_ALL_LOGS_AND_AUDIT.md` et `LATEST_HANDOFF.md` prêts pour revue `V2.1-J4` avant tag `v2.1.0`.
* **Sondes / Audits associés :** **Sonde 9** (`steering_ablation_ab`) sous `gemma-4` + `bge-m3` réel + suite complète non-régression `v2.1.0`.

---

<!-- ==================== [9/10] sprint_4_activation_steering/output/.gitkeep ==================== -->
# [9/10] FICHIER : `roadmap/v2/v2.1/sprint_4_activation_steering/output/.gitkeep`

# Dossier unifié de sortie du Sprint 4 (`v2.1.0`) — audits, rundown, test report et `SPRINT_4_ALL_LOGS_AND_AUDIT.md`.

---

<!-- ==================== [10/10] specs_and_backlog_v2.1.0_unified_cognition.md ==================== -->
# [10/10] FICHIER : `roadmap/v2/v2.1/specs_and_backlog_v2.1.0_unified_cognition.md`

# SPÉCIFICATIONS FONCTIONNELLES, ARCHITECTURE & BACKLOG — `v2.1.0` (`v2.1.0-unified-cognition`)

| Métadonnée | Valeur | 
| ----- | ----- | 
| **Version & Jalons** | **`v2.1.0` (`v2.1.0-unified-cognition`)** — succède à `v2.0.0-civilizational-seed` (jalon `V2-J4` validé). Portes Go/No-Go : **`V2.1-J1` à `V2.1-J4`**. | 
| **Périmètre couvert** | 1\. Finitions `V2-J4` & Migration Monorepo (`M1`) · 2. Noyau Cognitif Bivalent (Halford $K \le 3$, isomorphisme, anti-fermeture sémantique) & Psychologie PNJ `v2.1` ($\Delta_{\text{act}}$, inhibition de satiété, axes unidirectionnels) · 3. Greffe Exocortex (`M2` + `M3`) · 4. Contrôle Sub-Linguistique (*Activation Steering* local). | 
| **Invariants hérités (`v2.0.0`)** | $0\text{ Mo}$ **de VRAM supplémentaire** sur toute la logique CPU, les tests `packages/` et les audits CPU ; déterminisme strict (**CRN**) ; immuabilité DAG (`P53`, `SCHEMA_VERSION == 4`) ; hygiène LLM stricte (`0` fuite \`< | 
| **Outillage One-Click** | Règle permanente : tout nouveau package, service, profil d'audit ou suite de tests (incluant Playwright E2E et `check_boundaries.py`) doit être branché dans l'orchestrateur unifié (`scripts/run_v2.ps1` / `RUN_WORKSPACE.bat`) avant clôture du sprint. | 

# PARTIE I — SPÉCIFICATIONS FONCTIONNELLES & ARCHITECTURALES (`v2.1.0`)

## 1. SOCLE ACQUIS (`v2.0.0`) & FINITIONS `V2-J4`

La version `v2.0.0-civilizational-seed` a validé sur audits CPU (`bge-m3` réel) et LLM (`gemma-4` + `bge-m3`) le pipeline cognitif en 7 étages, la genèse civilisationnelle (`CIV-01`), la population latente fermée et le rattrapage au réveil (`LAZY-01`), le dispatcher audio strict (`SFX-01`), l'interface VN plein écran (`UI-02`) et le harnais Blind A/B durci (`AUDIT-02`).

Trois micro-finitions non bloquantes relevées à la revue `V2-J4` sont apurées en ouverture de `v2.1.0` :

1. **Formatage `md_exporter.py` :** Alignement strict du tableau `Synthèse Tests & Couverture` dans `TRANSMISSION_LATEST.md` (correction de l'injection d'une ligne à 5 colonnes dans un en-tête à 2 colonnes).

2. **Lisibilité `audit-sprint4` :** Suppression ou remplacement conditionnel de la table `Ablations & Blind A/B` (actuellement à `0.000`) lorsque le profil audité porte uniquement sur des contrats UI/multimodaux.

3. **Validation Playwright réelle :** Exécution effective de `frontend/e2e/v2_civilizational_seed.spec.ts` contre le serveur local et branchement dans le lanceur One-Click.

## 2. NOYAU COGNITIF UNIFIÉ : BIVALENCE, HALFORD & ANTI-FERMETURE SÉMANTIQUE

Le pipeline CPU en 7 étages évolue d'un moteur spécialisé JDR vers un **noyau cognitif paramétrable** capable de servir deux finalités inverses sans duplication mathématique.

### 2.1 Bivalence Cognitive (`CognitiveMode` : `EMULATION` vs `AMPLIFICATION`)

Chaque exécution du pipeline reçoit un `CognitiveMode` qui inverse l'usage des mêmes opérateurs mathématiques :

| Opérateur CPU | Mode `EMULATION` (`apps/rpg_engine`) | Mode `AMPLIFICATION` (`apps/exocortex`) | 
| ----- | ----- | ----- | 
| **Bruit perceptif** $\epsilon_I$ | Actif à bas $I_{\text{eff}}$ pour produire des erreurs humaines crédibles (méprise, premier degré, angles morts). | **Désactivé (**$\sigma_I = 0$**)** ou utilisé en mode *sonde de robustesse* pour tester la stabilité d'une synthèse. | 
| **Hystérésis & Biais (**$\rho_k, \lambda_{\text{eff}}$**)** | Modélise la rigidité caractérielle, le biais de confirmation et l'effet tunnel sous stress. | Sert de **détecteur de biais** : signale les zones où l'historique personnel écrase une information nouvelle. | 
| **Porte binaire (**$\Delta_\theta$**)** | Tranche une action ou un refus incarné (anti-sycophancy). | **Refuse de trancher** en zone de couture (\$ | 
| **Parallaxe (**$\Delta P$**)** | Produit de l'ambivalence psychologique sur un PNJ ou une proposition. | Cartographie les **rotations d'angle inter-sessions** et les contradictions non résolues entre notes. | 

### 2.2 Limite de Halford ($K \le 3$), Sérialisation 1D & Transfert par Isomorphisme

* **Plafond relationnel strict (**$K \in \{1, 2, 3\}$**) :** Conformément à la limite de complexité relationnelle de Halford (maximum 3 variables en interaction simultanée avant dégradation de la synthèse), le sous-espace actif $S(T)$ ne dépasse jamais $K = 3$ dimensions actives, quel que soit le nombre d'axes disponibles dans l'application cliente.

* **Sérialisation 1D sans perte critique :** Le projecteur (`LatentTransmissionProjector` / `ContextTransmissionProjector`) compresse l'état $K\text{-D}$ en un en-tête 1D borné ($\le 40\text{ tokens}$ en `EMULATION`, budget configurable en `AMPLIFICATION`) en respectant l'ordre de priorité :

  1. Verdict ou statut de couture,

  2. Contraste différentiel entre les $K$ axes actifs,

  3. Glissement de parallaxe et/ou choc d'actualisation.

* **Transfert par isomorphisme (Signature Topologique) :** Chaque tour produit une `TopologicalSignature` indépendante du vocabulaire métier : vecteur ordonné des polarités sur $S(T)$, signe du produit $J_{\text{actif}} \cdot J_{\text{global}}$, amplitude de parallaxe $\Delta P$, régime $K$ et marge $\Delta_\theta$. Deux situations lexicalement disjointes (ex. un schisme de faction dans `rpg_engine` et une dette d'architecture dans `exocortex`) deviennent comparables par isomorphisme structurel.

### 2.3 Verrouillage contre la Fermeture Sémantique (*Anti-Premature Closure*)

Pour empêcher un PNJ (`EMULATION`) ou le compilateur de contexte (`AMPLIFICATION`) de figer prématurément une interprétation :

1. **Zone de couture obligatoire (`seam_guard_margin`** $\delta_{\text{couture}}$**, défaut** $0,08$**) :** Lorsque $|\Delta_\theta| < \delta_{\text{couture}}$, toute posture de certitude absolue est bloquée. En `EMULATION`, le projecteur impose l'hésitation ; en `AMPLIFICATION`, il injecte une directive de **suspension de clôture** listant les conditions minimales de bascule.

2. **Contre-arête forcée (mode `AMPLIFICATION`) :** Si la densité consensuelle d'un cluster de notes dépasse un seuil critique, le *Graph RAG* SQLite force la remontée d'au moins $1$ arête typée `contredit` ou `bloque` à distance $\le 2$ sauts lorsqu'elle existe.

3. **Plafond de cristallisation (**$\rho_{\max} = 0,98 < 1,0$**) :** Aucune densité $\rho_k$ ne peut atteindre $1,0$ ; une capacité résiduelle d'érosion est toujours préservée face aux chocs orthogonaux majeurs.

## 3. RAFFINEMENT DE LA PSYCHOLOGIE PNJ (DYNAMIQUE CPU `v2.1`)

Ces trois mécaniques s'insèrent dans les étages 1, 4, 6 et 7 du pipeline CPU à $0\text{ Mo}$ **VRAM** et en compatibilité stricte avec `SCHEMA_VERSION == 4` (extension additive dans `world_state_json`).

### 3.1 Dérivée d'Actualisation Émotionnelle (Delta d'Arbre d'Actualisation)

Un PNJ ne réagit plus seulement à la valeur instantanée $J_{\text{total}}(x, T)$, mais à l'écart par rapport à son attente glissante $\hat{J}_{\text{exp}}(\text{cible}, T)$ (moyenne mobile exponentielle de paramètre $\alpha_{\text{exp}}$, défaut $0,35$) :

$$
\Delta_{\text{act}}(T) = J_{\text{total}}(x, T) - \hat{J}_{\text{exp}}(\text{cible}, T)
$$

$$
\hat{J}_{\text{exp}}(\text{cible}, T+1) = (1 - \alpha_{\text{exp}}) \cdot \hat{J}_{\text{exp}}(\text{cible}, T) + \alpha_{\text{exp}} \cdot J_{\text{total}}(x, T)
$$

* **Choc de révision négatif (**$\Delta_{\text{act}} < -\tau_{\text{shock}}$**, défaut** $\tau_{\text{shock}} = 0,25$**) :** Injecte un pic temporaire dans $\text{charge}(T)$ (dégradation momentanée d'$I_{\text{eff}}$ sous la stupeur) et accélère le rétrécissement attentionnel $\lambda_{\text{eff}}$.

* **Surprise positive (**$\Delta_{\text{act}} > +\tau_{\text{shock}}$**) :** Réduit temporairement la friction sur le seuil $\theta_{\text{eff}}$ pour créer une fenêtre d'ouverture sans réécrire immédiatement les poids profonds $w_k$.

* **Transmission :** Lorsque $|\Delta_{\text{act}}| > \tau_{\text{shock}}$, le projecteur ajoute une indication qualitative de surprise ou de trahison (sans décimale).

### 3.2 Inhibition de la Satiété face aux Douleurs Épistémiques

Pour éviter que `satiety_impulse` n'émousse artificiellement un axe critique lorsqu'un PNJ subit une menace vitale, une trahison ou une contradiction frontale sur un axe dense ($\rho_k$ élevé), le moteur calcule une **douleur épistémique** $D_{\text{epist}}(k, T) \in [0, 1]$ :

$$
D_{\text{epist}}(k, T) = \text{clip}\!\left( \frac{\max(0, -s_k) \cdot \rho_k - \tau_{\text{pain}}}{1 - \tau_{\text{pain}}}, \; 0, \; 1 \right)
$$

(renforcée en cas de dissonance à chaud sévère $J_{\text{actif}} \cdot J_{\text{global}} < 0$). L'impulsion de satiété appliquée à l'axe $k$ devient :

$$
\text{satiety\_impulse}_{\text{eff}}(k) = \text{satiety\_impulse} \cdot \Big(1 - \eta_{\text{inhib}} \cdot D_{\text{epist}}(k, T)\Big)
$$

* Avec $\tau_{\text{pain}} = 0,45$ et $\eta_{\text{inhib}} = 0,85$ par défaut, une douleur épistémique forte bloque presque totalement la rotation par satiété (*rumination / fixation légitime*). La rotation normale reprend dès que la menace retombe.

### 3.3 Typage Explicite : Bipolarité vs Modulation d'Intensité Unidirectionnelle

La projection bipolaire $\kappa \cdot (\cos(x, e_k^+) - \cos(x, e_k^-))$ convient aux axes symétriques (loyauté vs trahison, preuve vs rumeur), mais crée des artefacts sur les variables d'intensité pure (urgence, gravité matérielle, menace), où « l'absence de menace » n'est pas l'opposé géométrique d'une menace.

Chaque axe déclare désormais un `axis_polarity_mode` :

* **`BIPOLAR` (**$s_k \in [-1, +1]$**) :**
  

  $$
  s_k^{\text{brut}} = \text{clip}\Big(\kappa \cdot \big(\cos(x, e_k^+) - \cos(x, e_k^-)\big), \; -1, \; +1\Big)
  $$

* **`UNIDIRECTIONAL` (**$s_k \in [0, 1]$**) :**
  

  $$
  s_k^{\text{brut}} = \text{clip}\Big(\kappa_{\text{uni}} \cdot \max\big(0, \; \cos(x, e_k^+) - \text{ambient\_floor}_k\big), \; 0, \; 1\Big)
  $$

## 4. CONTRÔLE SUB-LINGUISTIQUE (*ACTIVATION STEERING* LOCAL)

L'objectif est de compléter (ou remplacer partiellement) le pilotage purement textuel (`[Posture interne ...]`) par une orientation directe des activations internes de `gemma-4` **sans modification des poids** et sans dégrader les grammaires GBNF.

### 4.1 Architecture (`BaseSteeringAdapter` & `NullSteerer`)

* **Abstraction dans `packages/llm_runtime/steering.py` :** Interface `BaseSteeringAdapter` avec implémentation par défaut **`NullSteerer`** ($0\text{ Mo}$ VRAM, coût nul) pour tous les tests CPU et campagnes sans steering.

* **Banque de vecteurs de contrôle (*Control Vectors*) :** Extraits hors-ligne une seule fois par modèle GGUF via paires contrastives propres sur les couches intermédiaires :

  1. `v_defensive_restraint` (fermeté / retenue vs complaisance),

  2. `v_cognitive_tension` (dissonance / malaise sous contrainte vs aisance),

  3. `v_analytical_precision` (rigueur structurelle vs dilution narrative),

  4. `v_oblique_subtext` (sous-texte / façade sociale vs franchise directe).

* **Couplage déterministe CPU** $\to$ **gains** $\alpha_{\text{steer}}$ **:** Les coefficients $\alpha_i$ sont dérivés directement de $\Delta_\theta$, du drapeau de dissonance à chaud, de $\Delta_{\text{act}}$ et de `lying_friction_cost`, puis plafonnés par un budget global de norme :
  

  $$
  \sum_i |\alpha_i| \le \alpha_{\text{budget}}
  $$

  
  afin d'interdire tout effondrement syntaxique ou violation GBNF.

## 5. MIGRATION MONOREPO & CONVERGENCE EXOCORTEX (`M1` $\to$ `M3`)

### 5.1 Arborescence Cible & Règle de Dépendance Unidirectionnelle

$$
\text{apps/*} \longrightarrow \text{packages/audit\_harness} \longrightarrow \text{packages/cognitive\_core} \longrightarrow \text{packages/schemas}
$$

```
monorepo/
├── pyproject.toml                  # Workspace Python unifié (pytest, ruff)
├── RUN_WORKSPACE.bat               # Lanceur One-Click unifié
├── scripts/
│   ├── run_v2.ps1                  # Orchestrateur PowerShell (tests, audits, serveurs, handoff)
│   └── check_boundaries.py         # Garde-fou d'imports inter-apps et packages/
├── packages/                       # Zéro dépendance vers apps/
│   ├── schemas/                    # Contrats Pydantic versionnés
│   ├── cognitive_core/             # Pipeline CPU 7 étages, bivalence, psychologie v2.1
│   ├── memory_topology/            # bge-m3 ONNX CPU, LanceDB, SQLite Graph, Obsidian IO
│   ├── llm_runtime/                # LlamaCppConnector, GBNF, BaseSteeringAdapter
│   └── audit_harness/              # Runner CRN, sweeps, triage, Blind A/B, LATEST_HANDOFF.md
├── apps/                           # Verticales métier strictement isolées entre elles
│   ├── rpg_engine/                 # Better-Silly (TAX-01, CIV-01, LAZY-01, SFX-01, UI-02)
│   └── exocortex/                  # Ex-cerveau-deux (collectors, distiller, ContextCompiler, UI)
├── tests/
│   ├── packages/                   # 0 Mo VRAM garanti
│   └── apps/
└── data/                           # Isolation physique stricte : data/rpg/ vs data/exocortex/

```

### 5.2 Compilateur de Contexte Topologique (`apps/exocortex/context_compiler/`)

Remplace le RAG plat d'Exocortex par une instance de `packages/cognitive_core` en mode **`AMPLIFICATION`** :

* **Entrées :** Requête utilisateur + voisinage hybride LanceDB (`bge-m3` CPU) étendu à $1\text{--}2$ sauts sur le graphe SQLite (`contredit`, `dépend_de`, `prolonge`, `bloque`).

* **Sortie :** Bloc `[Contexte compilé]` compact listant les notes sélectionnées sous plafond Halford ($K \le 3$), les dissonances à chaud détectées contre les notes existantes, les rotations d'angle inter-sessions ($\Delta P$) et les éventuelles conditions de bascule (anti-fermeture sémantique).

* **Handoff universel :** Export consolidé `audits/LATEST_HANDOFF.md` ($\le 150\text{ Ko}$) couvrant aussi bien les campagnes `rpg_engine` qu'`exocortex`.

## 6. EXTENSIONS `SimulationHyperparams` & NOUVELLES SONDES (`v2.1`)

### 6.1 Hyperparamètres Ajoutés (rétrocompatibles)

| Groupe | Hyperparamètre | Défaut | Rôle | 
| ----- | ----- | ----- | ----- | 
| **Bivalence & Couture** | `cognitive_mode` | `"EMULATION"` | Mode d'exécution (`EMULATION` / `AMPLIFICATION`). | 
|  | `seam_guard_margin` ($\delta_{\text{couture}}$) | `0.08` | Largeur de zone de couture déclenchant l'anti-fermeture. | 
|  | `max_density_ceiling` ($\rho_{\max}$) | `0.98` | Plafond strict de cristallisation (anti-rigidité absolue). | 
| **Psychologie `v2.1`** | `expectation_ema_alpha` ($\alpha_{\text{exp}}$) | `0.35` | Vitesse de mise à jour de l'attente glissante $\hat{J}_{\text{exp}}$. | 
|  | `update_shock_threshold` ($\tau_{\text{shock}}$) | `0.25` | Seuil de \$ | 
|  | `epistemic_pain_threshold` ($\tau_{\text{pain}}$) | `0.45` | Seuil \$ | 
|  | `satiety_pain_inhibition` ($\eta_{\text{inhib}}$) | `0.85` | Facteur d'inhibition de `satiety_impulse` sous douleur épistémique. | 
| **Steering** | `steering_alpha_budget` ($\alpha_{\text{budget}}$) | `0.0` | Plafond global de norme des vecteurs de contrôle (`0.0` = inactif). | 

### 6.2 Batterie de 4 Nouvelles Sondes (`Sonde 7` à `Sonde 10`)

* **Sonde 7 — Trahison vs Attente (`update_delta_shock`) :** Même événement négatif présenté à un PNJ qui s'y attendait ($\hat{J}_{\text{exp}} < 0$) vs un PNJ confiant ($\hat{J}_{\text{exp}} > 0$). Vérifie la divergence de $\Delta_{\text{act}}$, de charge cognitive et de posture.

* **Sonde 8 — Persistance sous Douleur Épistémique (`satiety_inhibition_pain`) :** Contradiction ou menace majeure maintenue sur 4 tours sur un axe dense. Vérifie que la satiété n'émousse pas l'axe critique tant que $D_{\text{epist}} > 0$.

* **Sonde 9 — Ablation *Activation Steering* (`steering_ablation_ab`) :** Comparaison Blind A/B appariée (`prompt_only` vs `steering_only` vs `hybrid`) sur les sondes 1, 2 et 4 sous `gemma-4`.

* **Sonde 10 — Exocortex Anti-Fermeture & Contradiction (`exocortex_topology_probe`) :** Requête ambiguë sur un corpus de notes contenant une contradiction cachée à 2 sauts SQLite. Vérifie la remontée de contre-arête, la levée de dissonance à chaud et l'absence de clôture prématurée.

# PARTIE II — DÉCOUPAGE EN SPRINTS & TICKETS FONCTIONNELS DÉTAILLÉS (`V2.1-J1` à `V2.1-J4`)

## SPRINT 1 — CLÔTURE `v2.0.0`, FINITIONS `V2-J4` & EXTRACTION MONOREPO (`M1` $\to$ Jalon `V2.1-J1`)

**Objectif :** Verrouiller la release `v2.0.0`, solder les 3 micro-points de `V2-J4` et extraire le socle partagé en monorepo sans aucune régression fonctionnelle.

### `FIN-01.1` — Clôture Git `v2.0.0` & Correctifs `md_exporter.py` / `audit-sprint4`

* **Description :** Committer et tagger `v2.0.0-V2-J4` et `v2.0.0`, puis corriger le générateur de tableau `Synthèse Tests & Couverture` dans `md_exporter.py` (alignement strict des colonnes) et masquer la table d'ablation à zéros sur les profils purement UI/multimodaux (`audit-sprint4`).

* **Critères d'acceptation :**

  * Tags `v2.0.0-V2-J4` et `v2.0.0` poussés sur `origin`.

  * `TRANSMISSION_LATEST.md` passe un contrôle syntaxique Markdown sans ligne mal formée.

  * `audit-sprint4` n'affiche plus de tableau d'ablation vide.

### `FIN-01.2` — Exécution E2E Playwright Réelle & Branchement One-Click

* **Description :** Exécuter `frontend/e2e/v2_civilizational_seed.spec.ts` contre le backend et le frontend locaux, corriger tout sélecteur ou délai instable, et exposer un mode `-Mode e2e` dans `scripts/run_v2.ps1` / `RUN_V2_AUDIT.bat`.

* **Critères d'acceptation :**

  * Scénario E2E Playwright `PASS` sur navigateur réel (Genèse $\to$ Registre $\to$ Forge $\to$ X-Ray).

  * Arrêt propre garanti des serveurs démarrés par le script (bloc `finally`).

### `MONO-01.1` — Initialisation du Workspace Monorepo & Extraction des `packages/`

* **Description :** Structurer le workspace (`pyproject.toml`) et extraire les 5 packages partagés (`schemas`, `cognitive_core`, `memory_topology`, `llm_runtime`, `audit_harness`) avec leurs tests unitaires dans `tests/packages/`.

* **Critères d'acceptation :**

  * Aucun package dans `packages/` n'importe de module issu de `apps/`.

  * `pytest tests/packages/` passe à $100\%$ en **`0 Mo` VRAM**.

### `MONO-01.2` — Migration `apps/rpg_engine` & Garde-Fou `check_boundaries.py`

* **Description :** Déplacer le code métier Better-Silly dans `apps/rpg_engine` en consommant `packages/*`, et ajouter `scripts/check_boundaries.py` (analysant l'AST Python des imports) dans la suite `pytest`.

* **Critères d'acceptation :**

  * Iso-fonctionnalité stricte : `232+` tests backend et `100` tests frontend verts, `SCHEMA_VERSION == 4` préservé.

  * `check_boundaries.py` échoue immédiatement si un import interdit (`apps/exocortex` $\leftrightarrow$ `apps/rpg_engine` ou `packages/` $\to$ `apps/`) est introduit.

> **Porte Go/No-Go `V2.1-J1` :** `0` régression backend/frontend, E2E Playwright vert, `check_boundaries.py` actif, `0 Mo` VRAM sur toute la suite `packages/`.

## SPRINT 2 — NOYAU BIVALENT (HALFORD & ANTI-FERMETURE) & PSYCHOLOGIE PNJ `v2.1` (Jalon `V2.1-J2`)

**Objectif :** Généraliser `packages/cognitive_core` (bivalence, anti-fermeture, isomorphisme, axes unidirectionnels) et enrichir la dynamique émotionnelle CPU des PNJ.

### `COG-01.1` — Bivalence Cognitive (`EMULATION` / `AMPLIFICATION`) & Anti-Fermeture Sémantique

* **Description :** Introduire `CognitiveMode`, `seam_guard_margin` ($\delta_{\text{couture}}$) et `max_density_ceiling` ($\rho_{\max} = 0,98$) dans `SimulationHyperparams` et le pipeline 7 étages. En mode `AMPLIFICATION`, couper $\epsilon_I$ et remplacer le verdict binaire sec en zone de couture par un objet `SeamHoldDirective` exposant les conditions de bascule.

* **Critères d'acceptation :**

  * Tests unitaires vérifiant la divergence exacte de comportement entre `EMULATION` et `AMPLIFICATION` sur une même entrée.

  * Invariant vérifié : $\rho_k \le 0,98$ après $100$ renforcements consécutifs.

### `COG-01.2` — Typage Explicite `BIPOLAR` vs `UNIDIRECTIONAL`

* **Description :** Ajouter `axis_polarity_mode` aux définitions d'axes dans `packages/cognitive_core/bipolar_projection.py`, implémenter la projection unidirectionnelle calibrée sur `ambient_floor`, et ajouter un test de calibration de polarité croisée.

* **Critères d'acceptation :**

  * Rétrocompatibilité totale des 7 axes `rpg_engine` existants (mode `BIPOLAR` par défaut).

  * Un axe `UNIDIRECTIONAL` retourne $0,0$ sur une entrée neutre et croît de façon monotone avec l'intensité sans inversion artificielle négative.

### `COG-01.3` — Signature Topologique & Transfert par Isomorphisme (Plafond Halford $K \le 3$)

* **Description :** Émettre une `TopologicalSignature` normalisée à l'Étage 6 et implémenter un comparateur de similarité isomorphe entre deux signatures issues de domaines lexicaux différents, en garantissant $K \le 3$ sur toute la chaîne.

* **Critères d'acceptation :**

  * Deux scènes structurellement analogues (ex. tiraillement `+-` avec dissonance à chaud et forte parallaxe) obtiennent un score d'isomorphisme $> 0,85$ malgré un recouvrement lexical nul.

### `PSY-01.1` — Dérivée d'Actualisation Émotionnelle ($\Delta_{\text{act}}$)

* **Description :** Ajouter le suivi par cible de l'attente glissante $\hat{J}_{\text{exp}}$ dans `world_state_json` (additif, `P53`), calculer $\Delta_{\text{act}}(T)$ à l'Étage 4, injecter le pic de charge cognitive si $\Delta_{\text{act}} < -\tau_{\text{shock}}$, et transmettre le marqueur qualitatif de surprise/révision dans `LatentTransmissionProjector`.

* **Critères d'acceptation :**

  * Sur une même entrée négative, un PNJ en confiance ($\hat{J}_{\text{exp}} > 0$) subit une hausse de charge cognitive et une baisse temporaire d'$I_{\text{eff}}$ supérieures à un PNJ déjà méfiant.

  * Encart Niveau 1 maintenu $\le 40\text{ tokens}$.

### `PSY-01.2` — Inhibition de la Satiété face aux Douleurs Épistémiques ($D_{\text{epist}}$)

* **Description :** Calculer $D_{\text{epist}}(k, T)$ à l'Étage 7 et moduler `satiety_impulse` par $(1 - \eta_{\text{inhib}} \cdot D_{\text{epist}})$.

* **Critères d'acceptation :**

  * Sur 4 tours de menace frontale contre un axe dense ($\rho_k \ge 0,80$), l'axe critique reste dans $S(T)$ au lieu d'être évincé par la satiété.

  * Sur un échange bénin, la rotation de satiété et la parallaxe `v2.0.0` restent inchangées.

### `AUDIT-03.1` — Sondes 7 & 8 + Campagne CPU `bge-m3` Réel

* **Description :** Implémenter `update_delta_shock` (Sonde 7) et `satiety_inhibition_pain` (Sonde 8) dans `packages/audit_harness`, créer le profil `audits/profiles/v21_sprint2_psy_audit.yaml` et lancer la campagne sous `bge-m3` réel (`0 Mo` VRAM).

* **Critères d'acceptation :**

  * `0,0 %` flagged, déterminisme CRN vérifié par SHA-256, `expectation_ema_alpha` et `satiety_pain_inhibition` caractérisés en OFAT.

> **Porte Go/No-Go `V2.1-J2` :** Sondes 7 & 8 vertes sous `bge-m3` réel (`0 Mo` VRAM), non-régression complète sur les Sondes 1 à 6, couverture `cognitive_core` $\ge 90\%$.

## SPRINT 3 — GREFFE EXOCORTEX (`M2`) & COMPILATEUR DE CONTEXTE TOPOLOGIQUE (`M3` $\to$ Jalon `V2.1-J3`)

**Objectif :** Intégrer `cerveau-deux` dans le monorepo et remplacer son RAG plat par le Compilateur de Contexte Topologique en mode `AMPLIFICATION`.

### `EXO-01.1` — Import de `cerveau-deux` dans `apps/exocortex` & Mutualisation Runtime

* **Description :** Migrer les collecteurs (Obsidian `watchdog`, télémétrie locale), le distillateur et le dashboard Streamlit dans `apps/exocortex`, en branchant l'inférence sur `packages/llm_runtime` et les embeddings/stockages sur `packages/memory_topology` avec isolation physique sous `data/exocortex/`.

* **Critères d'acceptation :**

  * `check_boundaries.py` vert (zéro import croisé avec `apps/rpg_engine`).

  * Un seul client `llama-server` (budget additif + split `thought`/`reply`) et un seul bridge `bge-m3` CPU partagés.

### `EXO-01.2` — Implémentation du `ContextCompiler` (`AMPLIFICATION`)

* **Description :** Créer `apps/exocortex/context_compiler/` instanciant `packages/cognitive_core` en mode `AMPLIFICATION` : ancres bipolaires/unidirectionnelles sur les axes de projets, extension *Graph RAG* SQLite à $1\text{--}2$ sauts avec **contre-arête forcée** (`contredit` / `bloque`), détection de dissonance à chaud inter-notes, suivi de parallaxe inter-sessions et sortie `[Contexte compilé]` bornée sous plafond Halford ($K \le 3$).

* **Critères d'acceptation :**

  * Temps de compilation CPU $< 50\text{ ms}$ (cache `bge-m3` chaud, `0 Mo` VRAM).

  * Remontée vérifiée des contre-arêtes SQLite invisibles au seul cosinus LanceDB.

### `EXO-01.3` — Export `LATEST_HANDOFF.md` Universel & `RUN_WORKSPACE.bat`

* **Description :** Unifier l'exporteur de transmission pour produire `audits/LATEST_HANDOFF.md` ($\le 150\text{ Ko}$) pour `rpg_engine` et `exocortex`, et livrer `RUN_WORKSPACE.bat` couvrant les deux apps.

* **Critères d'acceptation :**

  * Export généré en 1 clic, taille $\le 150\text{ Ko}$, zéro dépendance externe.

### `AUDIT-03.2` — Sonde 10 (`exocortex_topology_probe`) & Campagne d'Audit Exocortex

* **Description :** Créer un jeu de test synthétique de notes Obsidian + graphe SQLite comportant des contradictions à 2 sauts et des angles morts, implémenter la Sonde 10 et exécuter le profil `audits/profiles/v21_sprint3_exocortex_audit.yaml` sous `bge-m3` réel.

* **Critères d'acceptation :**

  * Taux de détection de contradiction cachée $\ge 90\%$ (vs RAG plat en ablation).

  * $100\%$ de suspension de clôture sur les requêtes en zone de couture.

> **Porte Go/No-Go `V2.1-J3` :** `ContextCompiler` supérieur au RAG plat sur la Sonde 10 sous `bge-m3` réel, isolation stricte `data/exocortex/` vs `data/rpg/`, `LATEST_HANDOFF.md` validé.

## SPRINT 4 — CONTRÔLE SUB-LINGUISTIQUE (*ACTIVATION STEERING*) & RELEASE `v2.1.0` (Jalon `V2.1-J4`)

**Objectif :** Ajouter un canal sub-linguistique optionnel sur `gemma-4` sans altérer les poids ni les grammaires GBNF, le valider en Blind A/B réel, puis consolider la release `v2.1.0`.

### `STEER-01.1` — Interface `BaseSteeringAdapter`, `NullSteerer` & Extension `LlamaCppConnector`

* **Description :** Implémenter `BaseSteeringAdapter` et `NullSteerer` dans `packages/llm_runtime/steering.py`, puis étendre `LlamaCppConnector` pour transmettre proprement les vecteurs de contrôle et leurs gains $\alpha_i$ lorsque `steering_alpha_budget > 0`.

* **Critères d'acceptation :**

  * Par défaut (`NullSteerer`, `steering_alpha_budget = 0.0`), comportement $100\%$ identique à `v2.0.0` et `0 Mo` VRAM sur CPU.

  * Rejet déterministe si $\sum |\alpha_i| > \alpha_{\text{budget}}$.

### `STEER-01.2` — Script Hors-Ligne d'Extraction des Vecteurs de Contrôle (`gemma-4`)

* **Description :** Créer un utilitaire reproductible (`scripts/extract_control_vectors.py`) générant les 4 vecteurs de contrôle (`v_defensive_restraint`, `v_cognitive_tension`, `v_analytical_precision`, `v_oblique_subtext`) à partir de paires contrastives versionnées et stockant leurs empreintes SHA-256.

* **Critères d'acceptation :**

  * Extraction déterministe documentée, fichiers vecteurs non versionnés dans `models/control_vectors/` avec manifeste JSON versionné.

### `STEER-01.3` — Couplage Déterministe CPU $\to \alpha_{\text{steer}}$ & Sécurité GBNF

* **Description :** Relier les sorties du pipeline CPU ($\Delta_\theta$, dissonance à chaud, $\Delta_{\text{act}}$, `lying_friction_cost`) au calcul des gains $\alpha_i$, avec garde-fou anti-boucle et compatibilité stricte GBNF.

* **Critères d'acceptation :**

  * Tests unitaires vérifiant le bornage des gains et la monotonie par rapport aux variables d'état CPU.

  * `0` violation GBNF et `0` troncature sur les runs de stress.

### `AUDIT-03.3` — Sonde 9 (`steering_ablation_ab`) en Blind A/B Réel `gemma-4` & Consolidation `v2.1.0`

* **Description :** Exécuter la campagne Blind A/B appariée (`prompt_only` vs `steering_only` vs `hybrid`) sur les sondes 1, 2 et 4 sous `gemma-4` + `bge-m3`, compiler `LATEST_HANDOFF.md` et synchroniser la documentation de release (`SPRINT_4_RUNDOWN.md`, `TEST_REPORT_V2.1.md`).

* **Critères d'acceptation :**

  * `0,0 %` fuite `<|channel>thought`, `0` réponse vide, `0` troncature, équilibre Blind A/B `L/R = 0,50`, `0` fuite d'anonymisation.

  * Décision documentée sur le mode recommandé par défaut (`prompt_only` vs `hybrid`) fondée sur les scores Blind A/B.

> **Porte Go/No-Go `V2.1-J4` (Release `v2.1.0`) :** Tous les tests `packages/`, `apps/rpg_engine`, `apps/exocortex` et E2E Playwright verts, campagne Blind A/B Steering archivée, pack `LATEST_HANDOFF.md` audité avant pose du tag `v2.1.0`.

## SYNTHÈSE DES JALONS & DÉPENDANCES

| Jalon | Sprint | Tickets | Pré-requis | Budget VRAM tests/audits CPU | 
| ----- | ----- | ----- | ----- | ----- | 
| **`V2.1-J1`** | Sprint 1 — Monorepo & Finitions | `FIN-01.1..2`, `MONO-01.1..2` | Tag `v2.0.0` | `0 Mo` | 
| **`V2.1-J2`** | Sprint 2 — Bivalence & Psychologie `v2.1` | `COG-01.1..3`, `PSY-01.1..2`, `AUDIT-03.1` | `V2.1-J1` | `0 Mo` | 
| **`V2.1-J3`** | Sprint 3 — Exocortex `M2` + `M3` | `EXO-01.1..3`, `AUDIT-03.2` | `V2.1-J2` | `0 Mo` | 
| **`V2.1-J4`** | Sprint 4 — *Activation Steering* & Release | `STEER-01.1..3`, `AUDIT-03.3` | `V2.1-J2` (parallélisable avec S3) | `0 Mo` CPU / `gemma-4` sur Sonde 9 |

---
