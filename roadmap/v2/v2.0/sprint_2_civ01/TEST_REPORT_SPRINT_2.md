# TEST REPORT — SPRINT 2 (`v2.0.0-civilizational-seed` / `CIV-01`)

| Champ | Valeur |
| :--- | :--- |
| **Date d'exécution** | 2026-11-25 |
| **Commande one-click** | `.\RUN_V2_AUDIT.bat -Mode pytest` (`0 Mo VRAM`) |
| **Tests `v2.0.0` (Sprint 1 + Sprint 2)** | **`29 / 29` PASSED** (`16,56 s`, couverture totale **`91 %`**) |
| **Non-régression backend complète** | **`220 / 220` PASSED** (`43,12 s`, `0` échec, `SCHEMA_VERSION == 4` préservé) |
| **Déterminisme `CIV-01` (SHA-256 réf. seed 101)** | `fa245fbe1644d3d224ac4b1996f8515ee12890e68a39560c4ce5b977f870e293` |
| **Latence CPU Passe 2 (32 PNJ, 4 gén. × 5 cycles)** | **`48,15 ms`** en moyenne sur `924` runs (`p05 = 46,93 ms`, `p95 = 50,66 ms`, cible `< 50 ms`) |

---

## 1. Couverture des modules clés Sprint 1 & Sprint 2

| Module | Stmts | Miss | Cover |
| :--- | :---: | :---: | :---: |
| `backend/civilization/__init__.py` | 6 | 0 | **100 %** |
| `backend/civilization/models.py` | 177 | 10 | **94 %** |
| `backend/civilization/macro_genesis.py` | 151 | 5 | **97 %** |
| `backend/civilization/silent_simulator.py` | 296 | 5 | **98 %** |
| `backend/civilization/chronicle_extractor.py` | 35 | 1 | **97 %** |
| `backend/civilization/landing_pass.py` | 76 | 15 | **80 %** |
| `backend/forge/__init__.py` | 3 | 0 | **100 %** |
| `backend/forge/location_seeder.py` | 103 | 3 | **97 %** |
| `backend/forge/situated_resolver.py` | 61 | 1 | **98 %** |
| `backend/cognitive/pipeline_stages_1_3.py` | 97 | 2 | **98 %** |
| `backend/cognitive/pipeline_stages_4_7.py` | 155 | 1 | **99 %** |
| `backend/cognitive/solver.py` | 133 | 4 | **97 %** |
| `backend/audit/aggregator.py` | 355 | 21 | **94 %** |
| `backend/audit/html_compiler.py` | 94 | 2 | **98 %** |
| **TOTAL périmètre `v2.0.0`** | **3 813** | **355** | **91 %** |

---

## 2. Détail des tests Sprint 2 (`tests/test_v2_civ01_genesis_and_forge.py`)

1. `test_phase1_bipolar_gain_3_1_real_bge_m3_control` — **PASSED** : contrôle sur `bge-m3` réel avec `bipolar_gain_kappa = 3.1` (Sonde 1 refus `100 %`, Sonde 2 bascule `framing_flip` à chaud puis revirement à froid, Sonde 3 `matiere_levier` positif T1–T3, Sonde 5 Daran bascule `K=2 → K=1` hors-domaine).
2. `test_civ01_1_macro_genesis_3_contrasting_phrases_and_llm_gbnf` — **PASSED** : `3` phrases fondatrices contrastées, `16` territoires `4×4` uniques, normalisation `WorldProbabilityTensor` & `ΔP_zone`, et mock `1` appel LLM Slot 0 + `MACRO_GENESIS_GBNF`.
3. `test_civ01_2_silent_simulator_performance_determinism_immutability_and_bifurcations` — **PASSED** : `32` PNJ × `4` gén. × `5` cycles, SHA-256 bit-à-bit identique entre deux exécutions, snapshots immuables (`P53`), bifurcations épistémiques, entropie `>= 0,55` et cicatrices historiques.
4. `test_civ01_3_chronicles_lancedb_landing_pass_and_api_endpoint` — **PASSED** : extraction chroniques, indexation & recherche LanceDB (`MemoryStore.add_memory` / `search_memories`), budget `total_llm_calls <= 2`, `2–3` PNJ matérialisés + `20+` PNJ dormants valides (`EntityCognitiveState`), et test bout-en-bout FastAPI `POST /sessions/{id}/civilization/generate`.
5. `test_civ01_4_location_seeder_aliases_wikilinks_and_situated_forge_mutations` — **PASSED** : stabilité des alias `loc_<territoire>_<type>_<cycle>_<seed>`, validité référentielle des `[[wikilinks]]`, et `4` mutations situées (`faction`, `siège`, `dégâts`, `PNJ actifs`) préservant l'architecture de base.
6. `test_civ01_5_civ_audit_profiles_dry_run_and_mini_pipeline` — **PASSED** : `dry-run` des profils `CIV-01` (`sprint2_civ01_audit`, `civ_cpu_ofat_9000`, `civ_cpu_2d_seams`, `civ_latin_hypercube`) + exécution mini-campagne `civ_simulation` complète (`summary.json`, `report.html`, `transmission.md`).

---

## 3. Campagnes d'audit CPU archivées (Sprint 2, 0 Mo VRAM)

| Campagne | Dossier archivé | Runs | Durée | Verdict |
| :--- | :--- | :---: | :---: | :--- |
| **Contrôle `bge-m3` (`κ=3.1`)** | `tech_specs/audit/v2/sprint_1_tax01_audit01/20261125_061803_sprint1_cpu_calibration_bge_m3/` | `5 220` | `17,36 s` | **`0,0 %` flagged** — Sonde 1 `Δθ = -0,68`, Sonde 2 `framing_flip = 97,3 %`, Sonde 3 `24,4 %`, Sonde 5 `K=1` `56,0 %` |
| **Audit `CIV-01` (OFAT + 2D)** | `tech_specs/audit/v2/sprint_2_civ01/20261125_061824_sprint2_civ01_audit/` | `924` | `47,64 s` | **`0,0 %` flagged** — `6 SEAM_CRITICAL` (dont **`weight_lr`** & `alignment_lr`), `3 FORTE_INFLUENCE`, `1 CANDIDAT_GEL`, entropie `0,962`, `48,15 ms` moy. |
