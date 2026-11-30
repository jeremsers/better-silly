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
