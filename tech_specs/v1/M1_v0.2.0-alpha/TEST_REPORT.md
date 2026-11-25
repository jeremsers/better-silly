# TEST REPORT — Jalon M1 · v0.2.0-alpha

*Boucle Narrative Minimale & Observabilité X-Ray*

| Champ | Valeur |
|---|---|
| Date d'exécution | pytest : 2026-11-14T21:30:45+01:00 · Vitest : 2026-11-14T21:31:32+01:00 |
| Version du jalon | `v0.2.0-alpha` (`backend.__version__`, `frontend/package.json`) |
| Spécification | `tech_specs/specs_v1.6.1.md` (v1.6.1 — Clean Baseline, amendement Gate M0) |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · NVIDIA RTX 4070 Ti SUPER (16 Go) |
| Outils | pytest 9.2.0 · pytest-asyncio 1.5.0 · pytest-cov 7.1.0 · Vitest 3.2.7 (jsdom 26) · @vitest/coverage-v8 3.2.7 |
| Résultat backend | **61 passed in 8.42s** |
| Résultat frontend | **16 passed (16)** |
| Total | **77 tests — 77 PASS, 0 FAIL, 0 SKIP** |
| Couverture backend (`backend/`) | **95%** (lignes) |
| Couverture frontend (`frontend/src/`) | **92.71 %** lignes · 84.46 % branches · 77.14 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt) — inclut le test réel bge-m3 (models/bge-m3-onnx/ présent)
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest -v -p no:cacheprovider --cov=backend --cov-report=term-missing --junitxml=m1_junit.xml

# Frontend (dossier frontend/)
npx vitest run --coverage --reporter=verbose --reporter=json --outputFile.json=m1_vitest.json
```

## 1. Tests exigés par la Definition of Done M1 (10/10)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_prefix_cache_header_consistency` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.105 |
| 2 | `test_role_directive_placement_at_tail` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.089 |
| 3 | `test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.071 |
| 4 | `test_optimistic_streaming_with_critic_retry` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.095 |
| 5 | `test_npc_initiative_null_input` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.076 |
| 6 | `test_sse_emits_typed_events_without_raw_json_leaks` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.081 |
| 7 | `test_layout3col_renders_three_fixed_columns` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.082 |
| 8 | `test_store_active_node_change_syncs_all_panels` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.134 |
| 9 | `test_state_editor_creates_state_override_node` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.287 |
| 10 | `test_entities_overrides_persisted` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.259 |

> UI-01 : la fiche exige des « tests Vitest validant le composant `Layout3Col` et la réactivité du store Zustand sur
> modification de `activeNodeId` » sans les nommer ; les deux tests ci-dessus portent ces deux exigences.

## 2. Arbitrages Gate M0 & prérequis streaming

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_real_bge_m3_cpu_embedding` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 2.125 |
| 2 | `test_stream_local_yields_deltas_then_envelope` | CORE-03 (ext. streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.015 |
| 3 | `test_stream_falls_back_before_first_chunk` | CORE-03 (ext. streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.017 |
| 4 | `test_stream_interruption_midway_does_not_fall_back` | CORE-03 (ext. streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.016 |
| 5 | `test_stream_consumer_close_releases_upstream` | CORE-03 (ext. streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.016 |
| 6 | `test_stream_null_fallback_error_envelope` | CORE-03 (ext. streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.021 |
| 7 | `test_stream_cloud_primary_injects_jsonl_directive` | CORE-03 (ext. streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.016 |

## 3. Tests complémentaires backend (cas limites & non-régression M0)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_config_load_valid` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.140 |
| 2 | `test_config_hot_reload` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.063 |
| 3 | `test_config_watcher_detects_file_change` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.025 |
| 4 | `test_config_invalid_json_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.072 |
| 5 | `test_config_missing_file_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.049 |
| 6 | `test_config_schema_invalid_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.062 |
| 7 | `test_config_startup_fails_fast_on_invalid_matrix` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.019 |
| 8 | `test_sqlite_runs_in_wal_mode` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.013 |
| 9 | `test_dag_linear_ancestors` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.041 |
| 10 | `test_node_states_decoupled_commit` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.038 |
| 11 | `test_sidecar_failure_clones_parent_state` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.031 |
| 12 | `test_root_node_uniqueness_constraint` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.029 |
| 13 | `test_missing_parent_raises_integrity_error_mapped_to_404` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.085 |
| 14 | `test_node_type_invariants_enforced_in_sql` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.028 |
| 15 | `test_session_creation_bootstraps_committed_root_node` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.069 |
| 16 | `test_session_bootstrap_is_atomic` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.015 |
| 17 | `test_lancedb_cpu_embedding_zero_vram` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.167 |
| 18 | `test_rag_strict_branch_isolation` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.181 |
| 19 | `test_rag_empty_lineage_short_circuits` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.034 |
| 20 | `test_rag_filter_escapes_quotes` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.048 |
| 21 | `test_budget_evicts_only_oldest_history` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.082 |
| 22 | `test_oversized_tail_tightens_history_with_warning` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.071 |
| 23 | `test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.073 |
| 24 | `test_overrides_are_merged_into_effective_world_state` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.069 |
| 25 | `test_llama_server_token_counter_exact_cached_and_fallback` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.006 |
| 26 | `test_router_local_slot_and_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.025 |
| 27 | `test_router_omits_id_slot_when_slot_is_null` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.016 |
| 28 | `test_router_automatic_fallback_on_timeout` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.017 |
| 29 | `test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.019 |
| 30 | `test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.018 |
| 31 | `test_router_fallback_on_invalid_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.032 |
| 32 | `test_router_null_fallback_returns_error_envelope` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.018 |
| 33 | `test_router_unknown_and_non_llm_modules` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.015 |
| 34 | `test_envelope_metrics_capture` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.069 |
| 35 | `test_cloud_injects_jsonl_directive_at_tail` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.020 |
| 36 | `test_cloud_missing_api_key_falls_back` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.023 |
| 37 | `test_state_override_endpoint_persists_entities_overrides` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.093 |
| 38 | `test_state_override_validation` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.081 |
| 39 | `test_apply_merge_patch_rfc7396` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.001 |
| 40 | `test_parser_output_is_independent_of_chunking` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 41 | `test_parser_emits_nothing_before_line_completion` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 42 | `test_parser_salvages_or_drops_malformed_lines` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 43 | `test_unknown_objects_without_text_are_dropped` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 44 | `test_render_plain_text` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 45 | `test_empty_response_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.080 |
| 46 | `test_client_disconnect_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.064 |
| 47 | `test_turn_concurrency_and_state_guards` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.070 |
| 48 | `test_critic_unavailable_or_exhausted_keeps_last_draft` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.153 |

## 4. Tests complémentaires frontend

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_execute_turn_reassembles_sse_frames_across_chunks` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.019 |
| 2 | `test_execute_turn_surfaces_http_errors` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.003 |
| 3 | `test_rest_calls_hit_proxied_backend_paths` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.001 |
| 4 | `test_layout3col_switches_visible_panel_on_narrow_screens` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.067 |
| 5 | `test_store_ignores_stale_selection` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.044 |
| 6 | `test_submit_turn_streams_live_events_then_selects_committed_node` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.371 |
| 7 | `test_parse_sse_frames_keeps_incomplete_tail` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.000 |
| 8 | `test_state_editor_blocks_invalid_json_and_highlights_error` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.123 |
| 9 | `test_state_editor_rejects_arrays_and_initial_key_deletion` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.111 |
| 10 | `test_prompt_viewer_colors_blocks_and_counts_tokens` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.013 |
| 11 | `test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.007 |
| 12 | `test_merge_diff_roundtrip_rfc7396` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.001 |

## 5. Sortie console complète — pytest (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: C:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 61 items

tests/test_config.py::test_config_load_valid PASSED                      [  1%]
tests/test_config.py::test_config_hot_reload PASSED                      [  3%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [  4%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [  6%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [  8%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [  9%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [ 11%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 13%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 14%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 16%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 18%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 19%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 21%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 22%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 24%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 26%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 27%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 29%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 31%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding PASSED        [ 32%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 34%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 36%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 37%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 39%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 40%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 42%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 44%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 45%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 47%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 49%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 50%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 52%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 54%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 55%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 57%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 59%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 60%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 62%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 63%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 65%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 67%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 68%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 70%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 72%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 73%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 75%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 77%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 78%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 80%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 81%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 83%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 85%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 86%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 88%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 90%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 91%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 93%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 95%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 96%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 98%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [100%]

- generated xml file: C:\Users\Jijax\AppData\Local\Temp\claude\c--Users-Jijax-projets-better-silly\59b99639-99be-4d1d-a2ce-459dd3c7e0c0\scratchpad\m1_junit.xml -
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\nodes.py                        51      3    94%   23, 37, 65
backend\api\sessions.py                     25      4    84%   25-28
backend\api\turns.py                        25      0   100%
backend\config.py                          188      7    96%   115, 136, 184-185, 229-231
backend\connectors\__init__.py               0      0   100%
backend\connectors\base.py                  67      4    94%   68-69, 91, 95
backend\connectors\cloud_openai.py          67      4    94%   70, 72, 103-104
backend\connectors\llama_cpp.py             70      5    93%   36, 56, 66, 105, 108
backend\database.py                        193      9    95%   338-339, 364-365, 383-385, 419, 422
backend\main.py                             85      9    89%   35-38, 47, 85, 91-94
backend\memory\__init__.py                   0      0   100%
backend\memory\memory_store.py              96      5    95%   64, 85, 89, 112, 157
backend\models\__init__.py                   0      0   100%
backend\models\contracts.py                 49      4    92%   47-49, 52
backend\models\dag.py                      107      2    98%   91, 93
backend\multimodal\__init__.py               0      0   100%
backend\multimodal\tag_parser.py            88      4    95%   98-99, 110-111
backend\orchestrator\__init__.py             0      0   100%
backend\orchestrator\merge_patch.py         21      0   100%
backend\orchestrator\prompt_builder.py     171      3    98%   138, 218, 304
backend\orchestrator\tokens.py              37      2    95%   43, 54
backend\orchestrator\turn_pipeline.py      138      8    94%   86-87, 94, 133-134, 145, 172-173
backend\router\__init__.py                   0      0   100%
backend\router\provider_router.py          110      3    97%   62, 132-133
----------------------------------------------------------------------
TOTAL                                     1589     76    95%
============================= 61 passed in 8.42s ==============================
```

## 6. Sortie console complète — Vitest (non tronquée, codes couleur ANSI retirés)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_reassembles_sse_frames_across_chunks 19ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_surfaces_http_errors 3ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_rest_calls_hit_proxied_backend_paths 1ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_renders_three_fixed_columns 82ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_switches_visible_panel_on_narrow_screens 67ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_active_node_change_syncs_all_panels 134ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_ignores_stale_selection 44ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_creates_state_override_node 287ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_entities_overrides_persisted 259ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node 371ms
 ✓ src/__tests__/layout.test.tsx > parseSseFrames > test_parse_sse_frames_keeps_incomplete_tail 0ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_blocks_invalid_json_and_highlights_error 123ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_rejects_arrays_and_initial_key_deletion 111ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_colors_blocks_and_counts_tokens 13ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt 7ms
 ✓ src/__tests__/xray.test.tsx > mergePatch utils > test_merge_diff_roundtrip_rfc7396 1ms

 Test Files  3 passed (3)
      Tests  16 passed (16)
   Start at  21:31:33
   Duration  2.36s (transform 198ms, setup 595ms, collect 745ms, tests 1.53s, environment 1.65s, prepare 380ms)

JSON report written to C:/Users/Jijax/AppData/Local/Temp/claude/c--Users-Jijax-projets-better-silly/59b99639-99be-4d1d-a2ce-459dd3c7e0c0/scratchpad/m1_vitest.json
 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   92.71 |    84.46 |   77.14 |   92.71 |                   
 src               |   85.71 |       80 |     100 |   85.71 |                   
  App.tsx          |   85.71 |       80 |     100 |   85.71 | 20-22             
 src/api           |   98.57 |    79.16 |   66.66 |   98.57 |                   
  client.ts        |   98.57 |    78.26 |   63.63 |   98.57 | 43                
  types.ts         |       0 |        0 |       0 |       0 |                   
 src/components    |     100 |      100 |     100 |     100 |                   
  Layout3Col.tsx   |     100 |      100 |     100 |     100 |                   
 ...components/dag |   90.19 |     90.9 |   28.57 |   90.19 |                   
  ...tionPanel.tsx |   90.19 |     90.9 |   28.57 |   90.19 | ...55,62-64,70-72 
 ...omponents/feed |   91.61 |    83.67 |   84.61 |   91.61 |                   
  FeedPanel.tsx    |   90.19 |    79.41 |     100 |   90.19 | ...62-63,71,87-89 
  InputBar.tsx     |   94.33 |    93.33 |   66.66 |   94.33 | 22-24             
 ...omponents/xray |   96.47 |    87.83 |   83.33 |   96.47 |                   
  PromptViewer.tsx |    96.1 |      100 |     100 |    96.1 | 54-56             
  StateEditor.tsx  |   96.36 |    81.81 |      75 |   96.36 | 70,114-116        
  XRayPanel.tsx    |    97.5 |    94.11 |     100 |    97.5 | 46                
 src/store         |   81.73 |       68 |   72.72 |   81.73 |                   
  sessionStore.ts  |   81.73 |       68 |   72.72 |   81.73 | ...32-133,137-138 
 src/utils         |   97.01 |    85.96 |     100 |   97.01 |                   
  mergePatch.ts    |   95.91 |       90 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |    76.47 |     100 |     100 | 5,11,18           
-------------------|---------|----------|---------|---------|-------------------
```
