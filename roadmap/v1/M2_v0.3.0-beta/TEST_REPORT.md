# TEST REPORT — Jalon M2 · v0.3.0-beta

*Save Scumming Natif & Navigation DAG*

| Champ | Valeur |
|---|---|
| Date d'exécution | pytest : 2026-11-14T21:58:21+01:00 · Vitest : 2026-11-14T21:58:33+01:00 |
| Version du jalon | `v0.3.0-beta` (`backend.__version__`, `frontend/package.json`) |
| Spécification | `tech_specs/specs_v1.6.1.md` (v1.6.1 — Clean Baseline, amendements Gate M0 & M1) |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · NVIDIA RTX 4070 Ti SUPER (16 Go) |
| Outils | pytest 9.2.0 · pytest-asyncio 1.5.0 · pytest-cov 7.1.0 · Vitest 3.2.7 (jsdom 26) · @vitest/coverage-v8 3.2.7 |
| Résultat backend | **72 passed in 10.89s** (dont le test réel bge-m3) |
| Résultat frontend | **32 passed (32)** |
| Total | **104 tests — 104 PASS, 0 FAIL, 0 SKIP** |
| Couverture backend (`backend/`) | **96%** (lignes) |
| Couverture frontend (`frontend/src/`) | **95.64 %** lignes · 86.82 % branches · 80.57 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt)
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest -v -p no:cacheprovider --cov=backend --cov-report=term-missing --junitxml=m2_junit.xml

# Frontend (dossier frontend/)
npx vitest run --coverage --reporter=verbose --reporter=json --outputFile.json=m2_vitest.json
```

## 1. Tests exigés par la Definition of Done M2 (10/10)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_lightweight_tree_projection` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.105 |
| 2 | `test_actions_locked_when_sidecar_pending` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.156 |
| 3 | `test_dag_tree_renders_large_tree_and_highlights_active_lineage` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.170 |
| 4 | `test_dag_tree_quick_load_on_click` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.140 |
| 5 | `test_inline_edit_creates_sibling` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.202 |
| 6 | `test_prevent_duplicate_root_node` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.109 |
| 7 | `test_multi_roll_creates_m_sibling_nodes` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.297 |
| 8 | `test_multi_roll_omits_fixed_slot_for_parallel_dispatch` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.103 |
| 9 | `test_json_diff_detects_nested_changes` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.493 |
| 10 | `test_meta_pin_injected_across_branches` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.447 |

> DAG-01 : en plus des deux tests pytest nommés par la fiche, la consigne de sprint demande des « tests Vitest de
> rendu/navigation » ; les deux tests Vitest ci-dessus les portent (rendu de 150 nœuds avec lignée surlignée,
> Quick-Load par clic). `test_actions_locked_when_sidecar_pending` vérifie le verrou sur les **trois** endpoints de
> bifurcation (`/turns/execute`, `/nodes/{id}/fork`, `/turns/multi-roll`).

## 2. Tests complémentaires M2 (cas limites)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_fork_creates_labeled_branch_anchor` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.116 |
| 2 | `test_multi_roll_defaults_to_three_on_cloud` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.093 |
| 3 | `test_multi_roll_locks` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.076 |
| 4 | `test_dag_tree_layout_handles_deep_lineage_without_recursion` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.053 |
| 5 | `test_dag_tree_zoom_pan_and_recenter_on_active_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.106 |
| 6 | `test_dag_tree_locks_actions_for_pending_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.078 |
| 7 | `test_branch_diff_modal_renders_nested_changes` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.333 |
| 8 | `test_pin_fact_from_message_and_toggle_injection` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.278 |
| 9 | `test_pin_uses_text_selected_inside_the_message` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.077 |
| 10 | `test_meta_pins_loaded_with_session` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.039 |
| 11 | `test_message_bubble_inline_edit_creates_sibling` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.243 |
| 12 | `test_replay_edited_input_runs_turn_from_parent` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.118 |
| 13 | `test_root_and_state_override_messages_are_not_editable` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.031 |
| 14 | `test_fork_here_creates_labeled_branch_and_is_locked_when_pending` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.416 |
| 15 | `test_multi_roll_selector_shows_m_candidates_and_explores_choice` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.827 |
| 16 | `test_multi_roll_locked_when_active_node_pending` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.121 |
| 17 | `test_multi_roll_reports_total_failure` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.112 |

## 3. Non-régression M0 & M1

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_config_load_valid` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.155 |
| 2 | `test_config_hot_reload` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.065 |
| 3 | `test_config_watcher_detects_file_change` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.027 |
| 4 | `test_config_invalid_json_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.074 |
| 5 | `test_config_missing_file_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.062 |
| 6 | `test_config_schema_invalid_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.064 |
| 7 | `test_config_startup_fails_fast_on_invalid_matrix` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.016 |
| 8 | `test_sqlite_runs_in_wal_mode` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.014 |
| 9 | `test_dag_linear_ancestors` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.047 |
| 10 | `test_node_states_decoupled_commit` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.044 |
| 11 | `test_sidecar_failure_clones_parent_state` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.032 |
| 12 | `test_root_node_uniqueness_constraint` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.029 |
| 13 | `test_missing_parent_raises_integrity_error_mapped_to_404` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.099 |
| 14 | `test_node_type_invariants_enforced_in_sql` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.024 |
| 15 | `test_session_creation_bootstraps_committed_root_node` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.066 |
| 16 | `test_session_bootstrap_is_atomic` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.015 |
| 17 | `test_lancedb_cpu_embedding_zero_vram` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.148 |
| 18 | `test_rag_strict_branch_isolation` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.165 |
| 19 | `test_rag_empty_lineage_short_circuits` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.034 |
| 20 | `test_real_bge_m3_cpu_embedding` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 2.217 |
| 21 | `test_rag_filter_escapes_quotes` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.048 |
| 22 | `test_prefix_cache_header_consistency` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.111 |
| 23 | `test_role_directive_placement_at_tail` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.090 |
| 24 | `test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.073 |
| 25 | `test_budget_evicts_only_oldest_history` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.089 |
| 26 | `test_oversized_tail_tightens_history_with_warning` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.075 |
| 27 | `test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.070 |
| 28 | `test_overrides_are_merged_into_effective_world_state` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.065 |
| 29 | `test_llama_server_token_counter_exact_cached_and_fallback` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.005 |
| 30 | `test_router_local_slot_and_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.019 |
| 31 | `test_router_omits_id_slot_when_slot_is_null` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.017 |
| 32 | `test_router_automatic_fallback_on_timeout` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.016 |
| 33 | `test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.019 |
| 34 | `test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.020 |
| 35 | `test_router_fallback_on_invalid_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.031 |
| 36 | `test_router_null_fallback_returns_error_envelope` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.018 |
| 37 | `test_router_unknown_and_non_llm_modules` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.016 |
| 38 | `test_envelope_metrics_capture` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.063 |
| 39 | `test_cloud_injects_jsonl_directive_at_tail` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.017 |
| 40 | `test_cloud_missing_api_key_falls_back` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.018 |
| 41 | `test_stream_local_yields_deltas_then_envelope` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.016 |
| 42 | `test_stream_falls_back_before_first_chunk` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.017 |
| 43 | `test_stream_interruption_midway_does_not_fall_back` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.016 |
| 44 | `test_stream_consumer_close_releases_upstream` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.017 |
| 45 | `test_stream_null_fallback_error_envelope` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.016 |
| 46 | `test_stream_cloud_primary_injects_jsonl_directive` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.017 |
| 47 | `test_state_override_endpoint_persists_entities_overrides` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.095 |
| 48 | `test_state_override_validation` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.085 |
| 49 | `test_apply_merge_patch_rfc7396` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.001 |
| 50 | `test_parser_output_is_independent_of_chunking` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 51 | `test_parser_emits_nothing_before_line_completion` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 52 | `test_parser_salvages_or_drops_malformed_lines` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 53 | `test_unknown_objects_without_text_are_dropped` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 54 | `test_render_plain_text` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 55 | `test_optimistic_streaming_with_critic_retry` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.107 |
| 56 | `test_npc_initiative_null_input` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.085 |
| 57 | `test_sse_emits_typed_events_without_raw_json_leaks` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.089 |
| 58 | `test_empty_response_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.081 |
| 59 | `test_client_disconnect_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.068 |
| 60 | `test_turn_concurrency_and_state_guards` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.078 |
| 61 | `test_critic_unavailable_or_exhausted_keeps_last_draft` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.169 |
| 62 | `test_execute_turn_reassembles_sse_frames_across_chunks` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.025 |
| 63 | `test_execute_turn_surfaces_http_errors` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.005 |
| 64 | `test_rest_calls_hit_proxied_backend_paths` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.002 |
| 65 | `test_layout3col_renders_three_fixed_columns` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.100 |
| 66 | `test_layout3col_switches_visible_panel_on_narrow_screens` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.083 |
| 67 | `test_store_active_node_change_syncs_all_panels` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.148 |
| 68 | `test_store_ignores_stale_selection` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.044 |
| 69 | `test_submit_turn_streams_live_events_then_selects_committed_node` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.390 |
| 70 | `test_parse_sse_frames_keeps_incomplete_tail` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.000 |
| 71 | `test_state_editor_creates_state_override_node` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.318 |
| 72 | `test_entities_overrides_persisted` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.246 |
| 73 | `test_state_editor_blocks_invalid_json_and_highlights_error` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.153 |
| 74 | `test_state_editor_rejects_arrays_and_initial_key_deletion` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.133 |
| 75 | `test_prompt_viewer_colors_blocks_and_counts_tokens` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.017 |
| 76 | `test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.010 |
| 77 | `test_merge_diff_roundtrip_rfc7396` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.001 |

## 4. Sortie console complète — pytest (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: C:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 72 items

tests/test_config.py::test_config_load_valid PASSED                      [  1%]
tests/test_config.py::test_config_hot_reload PASSED                      [  2%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [  4%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [  5%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [  6%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [  8%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [  9%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 11%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 12%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 13%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 15%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 16%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 18%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 19%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 20%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 22%]
tests/test_dag_tools.py::test_json_diff_detects_nested_changes PASSED    [ 23%]
tests/test_dag_tools.py::test_meta_pin_injected_across_branches PASSED   [ 25%]
tests/test_dag_tree.py::test_lightweight_tree_projection PASSED          [ 26%]
tests/test_dag_tree.py::test_actions_locked_when_sidecar_pending PASSED  [ 27%]
tests/test_fork_edit.py::test_inline_edit_creates_sibling PASSED         [ 29%]
tests/test_fork_edit.py::test_prevent_duplicate_root_node PASSED         [ 30%]
tests/test_fork_edit.py::test_fork_creates_labeled_branch_anchor PASSED  [ 31%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 33%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 34%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 36%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding PASSED        [ 37%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 38%]
tests/test_multi_roll.py::test_multi_roll_creates_m_sibling_nodes PASSED [ 40%]
tests/test_multi_roll.py::test_multi_roll_omits_fixed_slot_for_parallel_dispatch PASSED [ 41%]
tests/test_multi_roll.py::test_multi_roll_defaults_to_three_on_cloud PASSED [ 43%]
tests/test_multi_roll.py::test_multi_roll_locks PASSED                   [ 44%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 45%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 47%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 48%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 50%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 51%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 52%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 54%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 55%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 56%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 58%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 59%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 61%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 62%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 63%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 65%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 66%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 68%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 69%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 70%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 72%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 73%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 75%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 76%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 77%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 79%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 80%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 81%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 83%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 84%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 86%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 87%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 88%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 90%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 91%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 93%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 94%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 95%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 97%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 98%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [100%]

- generated xml file: C:\Users\Jijax\AppData\Local\Temp\claude\c--Users-Jijax-projets-better-silly\59b99639-99be-4d1d-a2ce-459dd3c7e0c0\scratchpad\m2_junit.xml -
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\dag_tools.py                    59      0   100%
backend\api\guards.py                       10      0   100%
backend\api\nodes.py                        51      3    94%   23, 37, 65
backend\api\sessions.py                     31      4    87%   25-28
backend\api\turns.py                        82      1    99%   95
backend\config.py                          188      7    96%   115, 136, 184-185, 229-231
backend\connectors\__init__.py               0      0   100%
backend\connectors\base.py                  67      4    94%   68-69, 91, 95
backend\connectors\cloud_openai.py          67      3    96%   72, 103-104
backend\connectors\llama_cpp.py             70      5    93%   36, 57, 67, 106, 109
backend\database.py                        232      9    96%   350-351, 376-377, 395-397, 482, 485
backend\main.py                             85      9    89%   35-38, 47, 85, 91-94
backend\memory\__init__.py                   0      0   100%
backend\memory\memory_store.py              96      5    95%   64, 85, 89, 112, 157
backend\models\__init__.py                   0      0   100%
backend\models\contracts.py                 50      4    92%   49-51, 54
backend\models\dag.py                      126      2    98%   91, 93
backend\multimodal\__init__.py               0      0   100%
backend\multimodal\tag_parser.py            88      4    95%   98-99, 110-111
backend\orchestrator\__init__.py             0      0   100%
backend\orchestrator\merge_patch.py         21      0   100%
backend\orchestrator\prompt_builder.py     171      2    99%   138, 304
backend\orchestrator\state_diff.py          38      0   100%
backend\orchestrator\tokens.py              37      2    95%   43, 54
backend\orchestrator\turn_pipeline.py      214     10    95%   111-112, 119, 158-159, 170, 197-198, 276, 342
backend\router\__init__.py                   0      0   100%
backend\router\provider_router.py          110      3    97%   62, 132-133
----------------------------------------------------------------------
TOTAL                                     1894     77    96%
============================= 72 passed in 10.89s =============================
```

## 5. Sortie console complète — Vitest (non tronquée, codes couleur ANSI retirés)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_reassembles_sse_frames_across_chunks 25ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_surfaces_http_errors 5ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_rest_calls_hit_proxied_backend_paths 2ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_renders_three_fixed_columns 100ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_switches_visible_panel_on_narrow_screens 83ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_renders_large_tree_and_highlights_active_lineage 170ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_layout_handles_deep_lineage_without_recursion 53ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_message_bubble_inline_edit_creates_sibling 243ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_creates_state_override_node 318ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_zoom_pan_and_recenter_on_active_node 106ms
 ✓ src/__tests__/diff_pins.test.tsx > BranchDiffModal > test_branch_diff_modal_renders_nested_changes 333ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_active_node_change_syncs_all_panels 148ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_ignores_stale_selection 44ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_replay_edited_input_runs_turn_from_parent 118ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_root_and_state_override_messages_are_not_editable 31ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_quick_load_on_click 140ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_locks_actions_for_pending_node 78ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_entities_overrides_persisted 246ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_fact_from_message_and_toggle_injection 278ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_uses_text_selected_inside_the_message 77ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_meta_pins_loaded_with_session 39ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node 390ms
 ✓ src/__tests__/layout.test.tsx > parseSseFrames > test_parse_sse_frames_keeps_incomplete_tail 0ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_blocks_invalid_json_and_highlights_error 153ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_fork_here_creates_labeled_branch_and_is_locked_when_pending 416ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_selector_shows_m_candidates_and_explores_choice 827ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_rejects_arrays_and_initial_key_deletion 133ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_colors_blocks_and_counts_tokens 17ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt 10ms
 ✓ src/__tests__/xray.test.tsx > mergePatch utils > test_merge_diff_roundtrip_rfc7396 1ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_locked_when_active_node_pending 121ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_reports_total_failure 112ms

 Test Files  7 passed (7)
      Tests  32 passed (32)
   Start at  21:58:34
   Duration  3.15s (transform 436ms, setup 1.89s, collect 2.99s, tests 4.83s, environment 5.37s, prepare 1.17s)

JSON report written to C:/Users/Jijax/AppData/Local/Temp/claude/c--Users-Jijax-projets-better-silly/59b99639-99be-4d1d-a2ce-459dd3c7e0c0/scratchpad/m2_vitest.json
 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   95.64 |    86.82 |   80.57 |   95.64 |                   
 src               |   85.71 |       80 |     100 |   85.71 |                   
  App.tsx          |   85.71 |       80 |     100 |   85.71 | 20-22             
 src/api           |   91.76 |    79.16 |   38.09 |   91.76 |                   
  client.ts        |   91.76 |    78.26 |      35 |   91.76 | ...62,64,66,69,71 
  types.ts         |       0 |        0 |       0 |       0 |                   
 src/components    |     100 |      100 |     100 |     100 |                   
  Layout3Col.tsx   |     100 |      100 |     100 |     100 |                   
 ...components/dag |   96.42 |    90.42 |   76.19 |   96.42 |                   
  DagTreeView.tsx  |     100 |    87.69 |   85.71 |     100 | ...25-126,136,173 
  ...tionPanel.tsx |    90.1 |    96.55 |   57.14 |    90.1 | 54-56,63-65,71-73 
 ...omponents/feed |   94.98 |    90.84 |   88.57 |   94.98 |                   
  FeedPanel.tsx    |   86.36 |    71.42 |     100 |   86.36 | ...22-23,31,47-49 
  InputBar.tsx     |   95.52 |    96.29 |   71.42 |   95.52 | 25-27             
  ...ageBubble.tsx |   96.13 |    91.78 |   90.47 |   96.13 | 57-59,150,194-196 
  ...lSelector.tsx |     100 |      100 |     100 |     100 |                   
 ...omponents/xray |    97.1 |    90.07 |      88 |    97.1 |                   
  ...DiffModal.tsx |   96.84 |    90.32 |     100 |   96.84 | 93-95             
  ...PinsPanel.tsx |     100 |      100 |      75 |     100 |                   
  PromptViewer.tsx |    96.1 |      100 |     100 |    96.1 | 54-56             
  StateEditor.tsx  |   96.36 |    81.81 |      75 |   96.36 | 70,114-116        
  XRayPanel.tsx    |   98.41 |    93.75 |     100 |   98.41 | 68                
 src/store         |   93.06 |    63.49 |   90.47 |   93.06 |                   
  sessionStore.ts  |   93.06 |    63.49 |   90.47 |   93.06 | ...67-168,212-213 
 src/utils         |   98.27 |    90.27 |     100 |   98.27 |                   
  mergePatch.ts    |   95.91 |       90 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |    83.33 |     100 |     100 | 5,11,18           
  treeLayout.ts    |     100 |      100 |     100 |     100 |                   
-------------------|---------|----------|---------|---------|-------------------
```
