# TEST REPORT — Jalon M0 · v0.1.0-alpha

*Socle d'Infrastructure, Persistance & Bus de Routage*

| Champ | Valeur |
|---|---|
| Date d'exécution | 2026-11-14T20:59:07+01:00 |
| Version du jalon | `v0.1.0-alpha` (`backend.__version__ = "0.1.0-alpha"`) |
| Spécification | `tech_specs/specs_v1.6.1.md` (v1.6.1 — Clean Baseline) |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · NVIDIA RTX 4070 Ti SUPER (16 Go) |
| Outils | pytest 9.2.0 · pytest-asyncio 1.5.0 · pytest-cov 7.1.0 |
| Résultat global | **31 passed, 1 skipped in 4.45s** — 0 échec |
| Couverture `backend/` | **94%** (lignes) |

## Commande exécutée

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest -v -p no:cacheprovider --cov=backend --cov-report=term-missing --junitxml=m0_junit.xml
```

> **Vitest** : non applicable à M0 — aucun ticket frontend dans ce jalon (le premier, UI-01, est planifié en M1).

## 1. Tests exigés par la Definition of Done (12/12)

| # | Test | Ticket | Fichier | Statut | Temps (s) |
|---|---|---|---|---|---|
| 1 | `test_config_load_valid` | CORE-01 | `tests/test_config.py` | ✅ PASS | 0.128 |
| 2 | `test_config_hot_reload` | CORE-01 | `tests/test_config.py` | ✅ PASS | 0.053 |
| 3 | `test_config_invalid_json_fallback` | CORE-01 | `tests/test_config.py` | ✅ PASS | 0.061 |
| 4 | `test_dag_linear_ancestors` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.046 |
| 5 | `test_node_states_decoupled_commit` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.038 |
| 6 | `test_root_node_uniqueness_constraint` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.028 |
| 7 | `test_session_creation_bootstraps_committed_root_node` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.061 |
| 8 | `test_lancedb_cpu_embedding_zero_vram` | CORE-04 | `tests/test_memory_store.py` | ✅ PASS | 0.159 |
| 9 | `test_rag_strict_branch_isolation` | CORE-04 | `tests/test_memory_store.py` | ✅ PASS | 0.158 |
| 10 | `test_router_local_slot_and_gbnf` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.022 |
| 11 | `test_router_automatic_fallback_on_timeout` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.016 |
| 12 | `test_envelope_metrics_capture` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.067 |

## 2. Tests complémentaires (cas limites & non-régression)

Tests ajoutés au-delà de la DoD pour couvrir les *Edge Cases* des fiches §9.1 et les invariants transverses.

| # | Test | Ticket | Fichier | Statut | Temps (s) |
|---|---|---|---|---|---|
| 1 | `test_config_watcher_detects_file_change` | CORE-01 | `tests/test_config.py` | ✅ PASS | 0.023 |
| 2 | `test_config_missing_file_fallback` | CORE-01 | `tests/test_config.py` | ✅ PASS | 0.045 |
| 3 | `test_config_schema_invalid_fallback` | CORE-01 | `tests/test_config.py` | ✅ PASS | 0.049 |
| 4 | `test_config_startup_fails_fast_on_invalid_matrix` | CORE-01 | `tests/test_config.py` | ✅ PASS | 0.014 |
| 5 | `test_sqlite_runs_in_wal_mode` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.014 |
| 6 | `test_sidecar_failure_clones_parent_state` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.031 |
| 7 | `test_missing_parent_raises_integrity_error_mapped_to_404` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.086 |
| 8 | `test_node_type_invariants_enforced_in_sql` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.025 |
| 9 | `test_session_bootstrap_is_atomic` | CORE-02 | `tests/test_dag.py` | ✅ PASS | 0.015 |
| 10 | `test_rag_empty_lineage_short_circuits` | CORE-04 | `tests/test_memory_store.py` | ✅ PASS | 0.033 |
| 11 | `test_real_bge_m3_cpu_embedding` | CORE-04 | `tests/test_memory_store.py` | ⏭️ SKIP | 0.001 |
| 12 | `test_rag_filter_escapes_quotes` | CORE-04 | `tests/test_memory_store.py` | ✅ PASS | 0.041 |
| 13 | `test_router_omits_id_slot_when_slot_is_null` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.016 |
| 14 | `test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX]` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.020 |
| 15 | `test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED]` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.019 |
| 16 | `test_router_fallback_on_invalid_gbnf` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.023 |
| 17 | `test_router_null_fallback_returns_error_envelope` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.018 |
| 18 | `test_router_unknown_and_non_llm_modules` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.016 |
| 19 | `test_cloud_injects_jsonl_directive_at_tail` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.017 |
| 20 | `test_cloud_missing_api_key_falls_back` | CORE-03 | `tests/test_router.py` | ✅ PASS | 0.018 |

**Test ignoré** — `test_real_bge_m3_cpu_embedding` est un test *opt-in* qui ne s'exécute que si le vrai modèle
bge-m3 ONNX est présent dans `BGE_M3_MODEL_DIR` (défaut `models/bge-m3-onnx/`). Le contrat CPU-only et l'isolation
RAG sont validés par les tests DoD sur un modèle ONNX jouet au contrat identique (cf. `SPRINT_RUNDOWN.md` §3.4).

## 3. Sortie console complète (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: C:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 32 items

tests/test_config.py::test_config_load_valid PASSED                      [  3%]
tests/test_config.py::test_config_hot_reload PASSED                      [  6%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [  9%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [ 12%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [ 15%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [ 18%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [ 21%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 25%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 28%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 31%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 34%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 37%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 40%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 43%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 46%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 50%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 53%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 56%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 59%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding SKIPPED (...) [ 62%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 65%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 68%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 71%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 75%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 78%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 81%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 84%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 87%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 90%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 93%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 96%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [100%]

- generated xml file: C:\Users\Jijax\AppData\Local\Temp\claude\c--Users-Jijax-projets-better-silly\59b99639-99be-4d1d-a2ce-459dd3c7e0c0\scratchpad\m0_junit.xml -
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                 Stmts   Miss  Cover   Missing
------------------------------------------------------------------
backend\__init__.py                      1      0   100%
backend\api\__init__.py                  0      0   100%
backend\api\sessions.py                 25      4    84%   25-28
backend\config.py                      182      7    96%   108, 129, 177-178, 222-224
backend\connectors\__init__.py           0      0   100%
backend\connectors\base.py              37      4    89%   40-41, 52-53
backend\connectors\cloud_openai.py      43      4    91%   67, 69, 78-79
backend\connectors\llama_cpp.py         53      7    87%   32, 35, 53, 55, 65, 67, 71
backend\database.py                    160      9    94%   303-305, 332-333, 367, 370, 417, 446
backend\main.py                         74      8    89%   32-35, 44, 76-79
backend\memory\__init__.py               0      0   100%
backend\memory\memory_store.py          96      5    95%   64, 85, 89, 112, 157
backend\models\__init__.py               0      0   100%
backend\models\contracts.py             28      0   100%
backend\models\dag.py                  101      2    98%   91, 93
backend\router\__init__.py               0      0   100%
backend\router\provider_router.py       46      0   100%
------------------------------------------------------------------
TOTAL                                  846     50    94%
=========================== short test summary info ===========================
SKIPPED [1] tests\test_memory_store.py:201: vrai modèle bge-m3 ONNX absent (BGE_M3_MODEL_DIR) — test opt-in
======================== 31 passed, 1 skipped in 4.45s ========================
```
