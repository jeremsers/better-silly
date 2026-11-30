# SPRINT 1 (`v2.1.0`) — FINITIONS `V2-J4` & EXTRACTION MONOREPO (`M1` → Jalon `V2.1-J1`)

* **Source :** [../specs_and_backlog_v2.1.0_unified_cognition.md](../specs_and_backlog_v2.1.0_unified_cognition.md) (Partie I § 1 & § 5.1, Partie II Sprint 1)
* **Dossier de sortie unifié :** [`output/`](output/) (`SPRINT_1_RUNDOWN.md`, `TEST_REPORT_SPRINT_1.md`, audits, `SPRINT_1_ALL_LOGS_AND_AUDIT.md`)
* **Pré-requis :** Tag `v2.0.0` (`V2-J4`) clôturé et poussé.
* **Porte Go/No-Go `V2.1-J1` :** `0` régression backend/frontend (`232+` backend, `100` frontend), E2E Playwright vert sur navigateur réel, `check_boundaries.py` actif en CI/pytest, `0 Mo` VRAM sur toute la suite `packages/`.

---

## `FIN-01.1` — Correctifs `md_exporter.py` & Lisibilité `audit-sprint4`
* **Statut :** `[x]` Implémenté (prêt pour revue `V2.1-J1`)
* **Objectif :** Corriger l'alignement strict du tableau `Synthèse Tests & Couverture` dans `md_exporter.py` (éviter l'injection d'une ligne 5 colonnes dans un en-tête 2 colonnes) et masquer/remplacer conditionnellement la table `Ablations & Blind A/B` à zéros sur les profils purement UI/multimodaux (`audit-sprint4`).
* **Fichiers cibles :**
  * `backend/audit/md_exporter.py` (puis `packages/audit_harness/md_exporter.py`)
  * `tests/test_v2_audit02_blind_and_multimodal.py`
* **Invariants techniques :** `0 Mo` VRAM, rétrocompatibilité totale de `EXPORT_AUDIT_MD.bat` et des archives `roadmap/audit/v2/v2.0/`.
* **Critères d'acceptation :**
  * [x] `TRANSMISSION_LATEST.md` passe un contrôle syntaxique de tableaux Markdown (nombre de colonnes cohérent par tableau).
  * [x] `audit-sprint4` n'affiche plus de tableau d'ablation rempli de `0.000`.
* **Sondes / Audits associés :** `sprint4_audit02_blind_and_multimodal.yaml` + contrôle automatisé de sortie `md_exporter.py`.

---

## `FIN-01.2` — Exécution E2E Playwright Réelle & Branchement One-Click (`-Mode e2e`)
* **Statut :** `[x]` Implémenté (prêt pour revue `V2.1-J1`)
* **Objectif :** Exécuter `frontend/e2e/v2_civilizational_seed.spec.ts` contre les serveurs backend/frontend locaux réels, stabiliser tout sélecteur ou temporisation, et exposer `-Mode e2e` dans `scripts/run_v2.ps1` / `RUN_V2_AUDIT.bat`.
* **Fichiers cibles :**
  * `frontend/e2e/v2_civilizational_seed.spec.ts`
  * `frontend/playwright.config.ts`
  * `scripts/run_v2.ps1`, `RUN_V2_AUDIT.bat`
* **Invariants techniques :** Arrêt propre garanti (`try / finally`) de tous les serveurs démarrés par le script ; `0 Mo` VRAM (moteurs mockés pour l'E2E UI).
* **Critères d'acceptation :**
  * [x] Scénario E2E Playwright `PASS` sur navigateur réel (Genèse 1 phrase + seed → Registre dormants → Matérialisation `P53` → Forge située → X-Ray).
  * [x] `-Mode e2e` exécutable en un clic sans laisser aucun processus orphelin après fin ou erreur.
* **Sondes / Audits associés :** Suite Playwright E2E + journal de trace archivé dans `output/`.

---

## `MONO-01.1` — Initialisation du Workspace Monorepo & Extraction des `packages/`
* **Statut :** `[x]` Implémenté (prêt pour revue `V2.1-J1`)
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
  * [x] Aucun fichier de `packages/` n'importe un module issu de `apps/`.
  * [x] `pytest tests/packages/` passe à `100 %` en `0 Mo` VRAM.
* **Sondes / Audits associés :** `dry-run` de tous les profils YAML + non-régression CPU Sprints 1–4.

---

## `MONO-01.2` — Migration `apps/rpg_engine` & Garde-Fou AST `scripts/check_boundaries.py`
* **Statut :** `[x]` Implémenté (prêt pour revue `V2.1-J1`)
* **Objectif :** Migrer le code métier Better-Silly (`TAX-01`, `CIV-01`, `LAZY-01`, `SFX-01`, `UI-02`) dans `apps/rpg_engine/` en consommant `packages/*`, et intégrer `scripts/check_boundaries.py` (analyse AST des imports Python) dans la suite `pytest` et le lanceur One-Click.
* **Fichiers cibles :**
  * `apps/rpg_engine/`
  * `scripts/check_boundaries.py`
  * `tests/apps/` & `scripts/run_v2.ps1`
* **Invariants techniques :** Iso-fonctionnalité stricte (`SCHEMA_VERSION == 4`, `P53`, `0` régression backend/frontend), isolation physique `data/rpg/`.
* **Critères d'acceptation :**
  * [x] `232+` tests backend et `100` tests frontend verts sans régression.
  * [x] `scripts/check_boundaries.py` échoue immédiatement si un import interdit (`apps/exocortex ↔ apps/rpg_engine` ou `packages/ → apps/`) est introduit.
* **Sondes / Audits associés :** Vérification AST `check_boundaries.py` + `audit-sprint4` + `SPRINT_1_ALL_LOGS_AND_AUDIT.md`.
