# SPRINT 1 — PACK UNIQUE CONSOLIDÉ (RUNDOWN, TESTS, AUDIT & LOGS) — `sprint_1_monorepo_finitions`

> Dossier unifié auto-portant (`roadmap/v2/v2.1/<sprint>/output/`). Un seul fichier suffit pour l'audit humain ou IA.

| Métadonnée | Valeur |
| :--- | :--- |
| **Sprint** | `Sprint 1` (`sprint_1_monorepo_finitions`) |
| **Dossier de sortie** | `roadmap/v2/v2.1/sprint_1_monorepo_finitions/output` |
| **Généré le** | `2026-11-30 05:53:24` |
| **Branche / Commit Git** | `main` @ `c4ab70a` (76 fichier(s) modifié(s)) |
| **Campagnes d'audit agrégées** | `1` |
| **Invariants** | `0 Mo VRAM` CPU · Déterminisme CRN · `SCHEMA_VERSION == 4` (`P53`) |

---

## 1. Rundown du Sprint (`SPRINT_1_RUNDOWN.md`)

# SPRINT 1 RUNDOWN (`v2.1.0`) — FINITIONS `V2-J4` & EXTRACTION MONOREPO (`M1` → Jalon `V2.1-J1`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Version & Jalon** | `v2.1.0-unified-cognition` — Candidat Porte **`V2.1-J1`** (succède au tag `v2.0.0` / `d365c23`) |
| **Date** | 2026-11-30 |
| **Tickets couverts** | `FIN-01.1`, `FIN-01.2`, `MONO-01.1`, `MONO-01.2` |
| **Budget VRAM** | **`0 Mo`** (tests `packages/`, non-régression backend `240/240`, frontend Vitest `100/100`, audits CPU et E2E Playwright mocké) |
| **Invariants** | `0 Mo VRAM` CPU · Déterminisme **CRN** · Immuabilité DAG (`P53`) · **`SCHEMA_VERSION == 4`** inchangé |

---

## 1. Phase 1 — Finitions `V2-J4` (`FIN-01.1` & `FIN-01.2`)

### `FIN-01.1` — Correctifs `md_exporter.py` & Lisibilité `audit-sprint4`
* **`packages/audit_harness/md_exporter.py` :**
  * Ajout de `_split_md_row` et `validate_markdown_tables(markdown_text)` validant strictement le nombre de colonnes de chaque tableau Markdown (en respectant les barres échappées `\|`).
  * Normalisation stricte à **2 colonnes** (`| Métrique | Valeur |`) dans `_extract_test_report_digest` (corrigeant l'injection de lignes 5 colonnes dans un tableau 2 colonnes).
  * Remplacement conditionnel du tableau `Ablations & Blind A/B` à `0.000` sur les profils purement UI/multimodaux (`audit02_suite`) par la mention explicite : `_Profil UI/Multimodal — hors sondes d'ablation cognitive._`.
* **`roadmap/v2/v2.1/specs_and_backlog_v2.1.0_unified_cognition.md` :** échappement propre des `|` dans les tableaux (`<\|channel>thought`, `\|\Delta_\theta\|`, `\|\Delta_{\text{act}}\|`, `\|s_k\|`).
* **Preuve automatisée :** `tests/packages/test_audit_harness_and_fin01.py` + `tests/test_v2_audit02_blind_and_multimodal.py` + campagne `20261130_054953_sprint4_audit02_blind_and_multimodal`.

### `FIN-01.2` — Exécution E2E Playwright Réelle & Branchement `-Mode e2e`
* **`frontend/e2e/v2_civilizational_seed.spec.ts` :** stabilisé et validé sur Chromium réel (`openSession`, `dock-genesis` → `genesis-submit` → sélection auto du nœud `P53` → `dock-registry` → filtre dormants → matérialisation `LAZY-01` → Forge située manuelle → `dock-xray` onglet `Mémoire` → contrats API Low-Input 4 choix, Refine 1-clic et SFX silence par défaut).
* **`frontend/src/components/CivilizationGenesisModal.tsx` & `CivilizationRegistryPanel.tsx` :** sélection automatique du nouveau nœud immuable (`selectNode(result.node_id)`) après Genèse ou Matérialisation.
* **`scripts/run_v2.ps1` & `RUN_V2_AUDIT.bat` :** ajout de `-Mode e2e` et des 3 services gérés (`e2e_mock_engines :8091`, `e2e_backend :8010`, `e2e_frontend :5174`) via `Ensure-Service` + `Wait-ServiceHealth` + arrêt garanti dans `finally` (`0` processus orphelin vérifié sur les 3 ports).

---

## 2. Phase 2 — Extraction Monorepo (`MONO-01.1` & `MONO-01.2`)

### `MONO-01.1` — Workspace `pyproject.toml` & 5 `packages/` Partagés (`0` import `apps/` ou `backend/`)
1. **`packages/schemas/`** — Contrats Pydantic v2 versionnés (`taxonomy`, `cognitive`, `contracts`, `dag`, `audit`, `runtime`, `handoff`). **0 dépendance interne.**
2. **`packages/cognitive_core/`** — Pipeline CPU 7 étages, `WorldProbabilityTensor`, `ConstrainedEntitySolver`, `LatentTransmissionProjector`, `low_input`, `embedding_interface`. Dépend uniquement de `packages.schemas`.
3. **`packages/memory_topology/`** — `bge-m3` ONNX CPU (`embedding_bridge`), `MemoryStore` LanceDB, `graph_rag`, `witnesses`, `latent_population`, `epistemic_rag`, `mention_detector`, `lazy_hydrator`. Dépend uniquement de `packages.schemas` et `packages.cognitive_core`.
4. **`packages/llm_runtime/`** — `LlamaCppConnector`, split canal `<|channel>thought`, budget additif, helpers GBNF (`grammars.py`), primitives HTTP (`base.py`). Dépend uniquement de `packages.schemas`.
5. **`packages/audit_harness/`** — Runner CRN extensible (`register_audit_executor`), `planner`, `triage`, `golden_set`, `blind_ab`, `aggregator`, `html_compiler`, `md_exporter`, `probes/` (6 sondes), `adapters/` (`NullAdapter` + ComfyUI/Audio Niveau 2 découplés + `sfx_policy`). Dépend uniquement des 4 packages précédents.
* **Tests dédiés :** `tests/packages/` (`5/5 PASS` en `2,06 s`, `0 Mo` VRAM).

### `MONO-01.2` — Migration `apps/rpg_engine/` & Garde-Fou AST `scripts/check_boundaries.py`
* **`apps/rpg_engine/`** regroupe le code métier Better-Silly (`civilization/`, `forge/`, `multimodal/sfx_dispatcher.py`, `api/civilization.py`, `audit_executors.py`, `audit_cli.py`, `app.py` avec `RPG_DATA_DIR = Path("data/rpg")` et `default_rpg_data_paths()`).
* **Shims de compatibilité `backend/` :** pointent directement vers la source unique de vérité (`packages/*` et `apps/rpg_engine/*`), assurant `0` régression sur les 232 tests existants, `uvicorn backend.main:app` et les scripts existants.
* **`scripts/check_boundaries.py` :** analyseur AST Python vérifiant la flèche unidirectionnelle stricte (`apps/* → packages/audit_harness → packages/cognitive_core → packages/schemas`) et l'isolation inter-apps (`apps/exocortex ↔ apps/rpg_engine` interdit). Branché dans `pytest` (`tests/apps/test_monorepo_boundaries_and_rpg_engine.py`) et `scripts/run_v2.ps1` (`-Mode boundaries` + appel systématique dans `-Mode pytest`).
* **Résultat réel :** `[BOUNDARY CHECK OK] 0 violation (56 fichiers packages/, 18 fichiers apps/)`.

---

## 3. Statut de Clôture

Aucun commit ni tag `V2.1-J1` posé — prêt pour revue humaine à partir du fichier unique `output/SPRINT_1_ALL_LOGS_AND_AUDIT.md`.

---

## 2. Rapport de Tests & Couverture (`TEST_REPORT_SPRINT_1.md`)

# TEST REPORT — SPRINT 1 (`v2.1.0` — Finitions `V2-J4` & Monorepo `M1` / Jalon `V2.1-J1`)

**Date :** 2026-11-30  
**Version :** `v2.1.0-unified-cognition` (Candidat Porte **`V2.1-J1`**)  
**Exécuteur :** `scripts/run_v2.ps1` + `frontend` (`tsc --noEmit`, `vitest`, Playwright)

---

## 1. Synthèse Tests, Couverture & Frontières (`0 Mo` VRAM)

| Suite | Commande | Résultat | Détails / Couverture | VRAM |
| :--- | :--- | :---: | :--- | :---: |
| **Frontières AST Monorepo** | `python scripts/check_boundaries.py` | **PASS (0 violation)** | `56` fichiers `packages/`, `18` fichiers `apps/` · `0` violation · tests négatifs (`packages->apps`, `rpg<->exocortex`, `schemas->core`) vérifiés | `0 Mo` |
| **Tests `packages/` monorepo** | `pytest tests/packages/` | **5 / 5 PASS** | `2,06 s` · couvre les 5 packages (`schemas`, `cognitive_core`, `memory_topology`, `llm_runtime`, `audit_harness`) + `FIN-01.1` | `0 Mo` |
| **Tests v2.0.0 / v2.1** | `scripts/run_v2.ps1 -Mode pytest` | **41 / 41 PASS** | **88 %** de couverture sur `6 595` instructions (`packages/*` + `apps/rpg_engine/*`) | `0 Mo` |
| **Non-régression backend** | `scripts/run_v2.ps1 -Mode pytest` | **240 / 240 PASS** | `56,20 s` · `0` régression · `SCHEMA_VERSION == 4` & `P53` préservés | `0 Mo` |
| **Dry-run profils YAML** | `scripts/run_v2.ps1 -Mode dry-run` | **8 / 8 PASS** | Tous les profils `audits/profiles/*.yaml` validés (`roadmap/audit`) | `0 Mo` |
| **Audit `audit-sprint4`** | `scripts/run_v2.ps1 -Mode audit-sprint4` | **48 / 48 PASS** | `0,0 %` flagged · `0,11 s` · table d'ablation vide remplacée par note explicite UI/Multimodal | `0 Mo` |
| **Typecheck Frontend** | `cd frontend && npm run typecheck` | **PASS (0 erreur)** | `tsc --noEmit` TypeScript 5.9 | `0 Mo` |
| **Tests Frontend Vitest** | `cd frontend && npm test` | **25 / 25 fichiers · 100 / 100 PASS** | `20,98 s` · inclut `ui02_v2.test.tsx` + 97 tests M0–M9 | `0 Mo` |
| **E2E Playwright réel** | `scripts/run_v2.ps1 -Mode e2e` | **1 / 1 PASS** | Chromium réel (`v2_civilizational_seed.spec.ts`, `5,5 s`) · `0` erreur console/HTTP 5xx · `0` processus orphelin sur `:8091`, `:8010`, `:5174` | `0 Mo` |

---

## 2. Contrôles Spécifiques `FIN-01.1` & `MONO-01`

* **Cohérence Markdown (`validate_markdown_tables`) :** `0` violation sur `TRANSMISSION_LATEST.md` et `SPRINT_1_ALL_LOGS_AND_AUDIT.md` (normalisation stricte 2 colonnes dans `Synthèse Tests & Couverture`).
* **Isolation physique des données :** `apps.rpg_engine.RPG_DATA_DIR == Path("data/rpg")`, `SCHEMA_VERSION == 4`.
* **Arborescence monorepo validée :**
  * `packages/{schemas,cognitive_core,memory_topology,llm_runtime,audit_harness}/`
  * `apps/rpg_engine/{civilization,forge,multimodal,api}/`
  * `tests/packages/` & `tests/apps/`

---

## 3. Audits Automatisés, Métriques OFAT/Sondes, Coutures & Extraits

## Campagne : `20261130_054953_sprint4_audit02_blind_and_multimodal` (`sprint_4_ui02_audit02`) — sprint4_audit02_blind_and_multimodal [CPU (mock)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `mock` | **Runs :** `48` (passés `48`, flaggés `0` = **0.0 %**) | **Zones de couture :** `0` (0.0 %)
- **Seeds appariées (8) :** `[101, 202, 303, 404, 505, 606, 707, 808]`
- **Anomalies numériques :** Aucune (`[]`).

### Ablations & Blind A/B

_Profil UI/Multimodal — hors sondes d'ablation cognitive._

### Santé `AUDIT-02` & `UI-02` (Blind A/B Durci, Low-Input & Sondes Multimodales Niveau 2)

- **Anonymisation Blind A/B (0 fuite) :** `100.0 %` | **Équilibre Gauche/Droite CRN :** `0.50` | **Low-Input 4 choix :** `100.0 %` | **Raffinement 1-clic :** `100.0 %`
- **Forge 4 mutations (arch. préservée) :** `100.0 %` | **Expressions PNJ 4 régimes :** `100.0 %` | **Prosodie TTS :** `100.0 %` | **BGM switches/10t :** `3.0` | **Silence SFX abstrait :** `100.0 %`
- **Empreinte déterminisme SHA-256 (réf.) :** `8b5e4047f0cd575fab109ef40f56b01724b9cc9dc20b4f76877d082a94155230`

---
