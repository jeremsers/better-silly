# TEST REPORT — Jalon M3 · v0.4.0-beta

*Agents de Contrôle, Sublimateur & Agendas Cachés*

| Champ | Valeur |
|---|---|
| Date d'exécution | pytest : 2026-11-15T01:57:32+01:00 · Vitest : 2026-11-15T01:57:54+01:00 |
| Version du jalon | `v0.4.0-beta` (`backend.__version__`, `frontend/package.json`) |
| Spécification | `tech_specs/specs_v1.6.1.md` (v1.6.1 — Clean Baseline, amendements Gate M0, M1 & M2) |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · NVIDIA RTX 4070 Ti SUPER (16 Go) |
| Outils | pytest 9.2.0 · pytest-asyncio 1.5.0 · pytest-cov 7.1.0 · Vitest 3.2.7 (jsdom 26) · @vitest/coverage-v8 3.2.7 |
| Résultat backend | **90 passed in 19.90s** (dont le test réel bge-m3) |
| Résultat frontend | **43 passed (43)** |
| Total | **133 tests — 133 PASS, 0 FAIL, 0 SKIP** |
| Couverture backend (`backend/`) | **96%** (lignes) |
| Couverture frontend (`frontend/src/`) | **95.03 %** lignes · 86.95 % branches · 78.39 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt)
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest -v -p no:cacheprovider --cov=backend --cov-report=term-missing --junitxml=m3_junit.xml

# Frontend (dossier frontend/)
npx vitest run --coverage --reporter=verbose --reporter=json --outputFile.json=m3_vitest.json
```

## 1. Tests exigés par la Definition of Done M3 (13 tests nommés, 15 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_sidecar_json_merge_patch_rfc7396` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.208 |
| 2 | `test_sidecar_status_transition_to_committed` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.253 |
| 3 | `test_merge_patch_rejects_mutable_arrays` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.192 |
| 4 | `test_sidecar_failed_clones_parent_state_in_node_states[timeout]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.750 |
| 5 | `test_sidecar_failed_clones_parent_state_in_node_states[provider_error]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.234 |
| 6 | `test_sidecar_failed_clones_parent_state_in_node_states[invalid_json]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.236 |
| 7 | `test_critic_optimistic_stream_interruption` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.203 |
| 8 | `test_tts_holds_until_critic_pass` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.465 |
| 9 | `test_rejected_draft_saved_in_xray` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.204 |
| 10 | `test_entity_crud_and_agenda_validation` | MOD-A1 | `tests/test_entities.py` | pytest | ✅ PASS | 0.335 |
| 11 | `test_entity_editor_isolates_sections_and_validates_agendas` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 1.715 |
| 12 | `test_entity_editor_soft_delete_and_update` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 0.247 |
| 13 | `test_handoff_export_contains_schema` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.104 |
| 14 | `test_handoff_import_strips_markdown_and_validates` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.166 |
| 15 | `test_sublimator_preserves_user_intent_and_stores_both_texts` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.482 |

> `test_sidecar_failed_clones_parent_state_in_node_states` est paramétré sur trois causes d'échec (timeout, erreur
> provider, JSON invalide). MOD-A1 : la consigne de sprint ajoute des « tests Vitest UI » au test pytest nommé ; les
> deux tests Vitest de l'éditeur sont rattachés à la DoD.

## 2. Tests complémentaires M3

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_critic_grammar_enforces_categorized_violations` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.001 |
| 2 | `test_token_counter_circuit_breaker_skips_unreachable_server` | ORCH-01 (disjoncteur, M3) | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.006 |
| 3 | `test_pacing_directive_injected_in_next_turn` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.264 |
| 4 | `test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.306 |
| 5 | `test_sublimator_helpers` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.001 |
| 6 | `test_live_turn_tts_waits_for_critic_pass` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.180 |
| 7 | `test_live_turn_tts_withheld_after_repeated_rejections` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.070 |
| 8 | `test_prompt_package_export_and_one_click_copy` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 0.952 |
| 9 | `test_prompt_package_import_reports_exact_key_then_succeeds` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 0.331 |
| 10 | `test_pending_node_is_polled_until_sidecar_commits` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.636 |
| 11 | `test_failed_sidecar_is_reported_in_xray` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.161 |
| 12 | `test_input_bar_sublimation_preview_edit_and_send_both_texts` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.364 |
| 13 | `test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.002 |
| 14 | `test_input_bar_sublimator_disabled_bypass` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.028 |

## 3. Non-régression M0 → M2

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_config_load_valid` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.213 |
| 2 | `test_config_hot_reload` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.099 |
| 3 | `test_config_watcher_detects_file_change` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.039 |
| 4 | `test_config_invalid_json_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.117 |
| 5 | `test_config_missing_file_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.095 |
| 6 | `test_config_schema_invalid_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.105 |
| 7 | `test_config_startup_fails_fast_on_invalid_matrix` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.021 |
| 8 | `test_sqlite_runs_in_wal_mode` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.020 |
| 9 | `test_dag_linear_ancestors` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.060 |
| 10 | `test_node_states_decoupled_commit` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.051 |
| 11 | `test_sidecar_failure_clones_parent_state` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.036 |
| 12 | `test_root_node_uniqueness_constraint` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.034 |
| 13 | `test_missing_parent_raises_integrity_error_mapped_to_404` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.126 |
| 14 | `test_node_type_invariants_enforced_in_sql` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.028 |
| 15 | `test_session_creation_bootstraps_committed_root_node` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.076 |
| 16 | `test_session_bootstrap_is_atomic` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.017 |
| 17 | `test_json_diff_detects_nested_changes` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.547 |
| 18 | `test_meta_pin_injected_across_branches` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.308 |
| 19 | `test_lightweight_tree_projection` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.122 |
| 20 | `test_actions_locked_when_sidecar_pending` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.190 |
| 21 | `test_inline_edit_creates_sibling` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.326 |
| 22 | `test_prevent_duplicate_root_node` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.126 |
| 23 | `test_fork_creates_labeled_branch_anchor` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.142 |
| 24 | `test_lancedb_cpu_embedding_zero_vram` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.171 |
| 25 | `test_rag_strict_branch_isolation` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.187 |
| 26 | `test_rag_empty_lineage_short_circuits` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.040 |
| 27 | `test_real_bge_m3_cpu_embedding` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 2.819 |
| 28 | `test_rag_filter_escapes_quotes` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.048 |
| 29 | `test_multi_roll_creates_m_sibling_nodes` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.644 |
| 30 | `test_multi_roll_omits_fixed_slot_for_parallel_dispatch` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.351 |
| 31 | `test_multi_roll_defaults_to_three_on_cloud` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.285 |
| 32 | `test_multi_roll_locks` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.127 |
| 33 | `test_prefix_cache_header_consistency` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.184 |
| 34 | `test_role_directive_placement_at_tail` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.162 |
| 35 | `test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.139 |
| 36 | `test_budget_evicts_only_oldest_history` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.146 |
| 37 | `test_oversized_tail_tightens_history_with_warning` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.135 |
| 38 | `test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.124 |
| 39 | `test_overrides_are_merged_into_effective_world_state` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.124 |
| 40 | `test_llama_server_token_counter_exact_cached_and_fallback` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.006 |
| 41 | `test_router_local_slot_and_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 42 | `test_router_omits_id_slot_when_slot_is_null` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.027 |
| 43 | `test_router_automatic_fallback_on_timeout` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.020 |
| 44 | `test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.025 |
| 45 | `test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 46 | `test_router_fallback_on_invalid_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.032 |
| 47 | `test_router_null_fallback_returns_error_envelope` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.022 |
| 48 | `test_router_unknown_and_non_llm_modules` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.019 |
| 49 | `test_envelope_metrics_capture` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.067 |
| 50 | `test_cloud_injects_jsonl_directive_at_tail` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.021 |
| 51 | `test_cloud_missing_api_key_falls_back` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 52 | `test_stream_local_yields_deltas_then_envelope` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.021 |
| 53 | `test_stream_falls_back_before_first_chunk` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.019 |
| 54 | `test_stream_interruption_midway_does_not_fall_back` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.021 |
| 55 | `test_stream_consumer_close_releases_upstream` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.021 |
| 56 | `test_stream_null_fallback_error_envelope` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.025 |
| 57 | `test_stream_cloud_primary_injects_jsonl_directive` | CORE-03 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.022 |
| 58 | `test_state_override_endpoint_persists_entities_overrides` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.176 |
| 59 | `test_state_override_validation` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.148 |
| 60 | `test_apply_merge_patch_rfc7396` | UI-02 (backend) | `tests/test_state_override.py` | pytest | ✅ PASS | 0.001 |
| 61 | `test_parser_output_is_independent_of_chunking` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 62 | `test_parser_emits_nothing_before_line_completion` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 63 | `test_parser_salvages_or_drops_malformed_lines` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 64 | `test_unknown_objects_without_text_are_dropped` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 65 | `test_render_plain_text` | ORCH-02 (parseur) | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 66 | `test_optimistic_streaming_with_critic_retry` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.189 |
| 67 | `test_npc_initiative_null_input` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.172 |
| 68 | `test_sse_emits_typed_events_without_raw_json_leaks` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.185 |
| 69 | `test_empty_response_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.126 |
| 70 | `test_client_disconnect_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.103 |
| 71 | `test_turn_concurrency_and_state_guards` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.138 |
| 72 | `test_critic_unavailable_or_exhausted_keeps_last_draft` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.351 |
| 73 | `test_execute_turn_reassembles_sse_frames_across_chunks` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.027 |
| 74 | `test_execute_turn_surfaces_http_errors` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.003 |
| 75 | `test_rest_calls_hit_proxied_backend_paths` | UI-01 / ORCH-02 (client SSE) | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.001 |
| 76 | `test_dag_tree_renders_large_tree_and_highlights_active_lineage` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.308 |
| 77 | `test_dag_tree_layout_handles_deep_lineage_without_recursion` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.124 |
| 78 | `test_dag_tree_zoom_pan_and_recenter_on_active_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.159 |
| 79 | `test_dag_tree_quick_load_on_click` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.146 |
| 80 | `test_dag_tree_locks_actions_for_pending_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.078 |
| 81 | `test_branch_diff_modal_renders_nested_changes` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.638 |
| 82 | `test_pin_fact_from_message_and_toggle_injection` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.382 |
| 83 | `test_pin_uses_text_selected_inside_the_message` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.092 |
| 84 | `test_meta_pins_loaded_with_session` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.060 |
| 85 | `test_message_bubble_inline_edit_creates_sibling` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.497 |
| 86 | `test_replay_edited_input_runs_turn_from_parent` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.143 |
| 87 | `test_root_and_state_override_messages_are_not_editable` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.084 |
| 88 | `test_fork_here_creates_labeled_branch_and_is_locked_when_pending` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.504 |
| 89 | `test_layout3col_renders_three_fixed_columns` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.136 |
| 90 | `test_layout3col_switches_visible_panel_on_narrow_screens` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.105 |
| 91 | `test_store_active_node_change_syncs_all_panels` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.239 |
| 92 | `test_store_ignores_stale_selection` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.057 |
| 93 | `test_submit_turn_streams_live_events_then_selects_committed_node` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.420 |
| 94 | `test_parse_sse_frames_keeps_incomplete_tail` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.001 |
| 95 | `test_multi_roll_selector_shows_m_candidates_and_explores_choice` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 1.072 |
| 96 | `test_multi_roll_locked_when_active_node_pending` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.167 |
| 97 | `test_multi_roll_reports_total_failure` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.138 |
| 98 | `test_state_editor_creates_state_override_node` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.567 |
| 99 | `test_entities_overrides_persisted` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.299 |
| 100 | `test_state_editor_blocks_invalid_json_and_highlights_error` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.231 |
| 101 | `test_state_editor_rejects_arrays_and_initial_key_deletion` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.156 |
| 102 | `test_prompt_viewer_colors_blocks_and_counts_tokens` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.036 |
| 103 | `test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.015 |
| 104 | `test_merge_diff_roundtrip_rfc7396` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.002 |

## 4. Sortie console complète — pytest (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: C:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 90 items

tests/test_config.py::test_config_load_valid PASSED                      [  1%]
tests/test_config.py::test_config_hot_reload PASSED                      [  2%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [  3%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [  4%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [  5%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [  6%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [  7%]
tests/test_critic.py::test_critic_optimistic_stream_interruption PASSED  [  8%]
tests/test_critic.py::test_tts_holds_until_critic_pass PASSED            [ 10%]
tests/test_critic.py::test_rejected_draft_saved_in_xray PASSED           [ 11%]
tests/test_critic.py::test_critic_grammar_enforces_categorized_violations PASSED [ 12%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 13%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 14%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 15%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 16%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 17%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 18%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 20%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 21%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 22%]
tests/test_dag_tools.py::test_json_diff_detects_nested_changes PASSED    [ 23%]
tests/test_dag_tools.py::test_meta_pin_injected_across_branches PASSED   [ 24%]
tests/test_dag_tree.py::test_lightweight_tree_projection PASSED          [ 25%]
tests/test_dag_tree.py::test_actions_locked_when_sidecar_pending PASSED  [ 26%]
tests/test_entities.py::test_entity_crud_and_agenda_validation PASSED    [ 27%]
tests/test_fork_edit.py::test_inline_edit_creates_sibling PASSED         [ 28%]
tests/test_fork_edit.py::test_prevent_duplicate_root_node PASSED         [ 30%]
tests/test_fork_edit.py::test_fork_creates_labeled_branch_anchor PASSED  [ 31%]
tests/test_handoff.py::test_handoff_export_contains_schema PASSED        [ 32%]
tests/test_handoff.py::test_handoff_import_strips_markdown_and_validates PASSED [ 33%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 34%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 35%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 36%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding PASSED        [ 37%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 38%]
tests/test_multi_roll.py::test_multi_roll_creates_m_sibling_nodes PASSED [ 40%]
tests/test_multi_roll.py::test_multi_roll_omits_fixed_slot_for_parallel_dispatch PASSED [ 41%]
tests/test_multi_roll.py::test_multi_roll_defaults_to_three_on_cloud PASSED [ 42%]
tests/test_multi_roll.py::test_multi_roll_locks PASSED                   [ 43%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 44%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 45%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 46%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 47%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 48%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 50%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 51%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 52%]
tests/test_prompt_builder.py::test_token_counter_circuit_breaker_skips_unreachable_server PASSED [ 53%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 54%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 55%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 56%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 57%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 58%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 60%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 61%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 62%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 63%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 64%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 65%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 66%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 67%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 68%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 70%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 71%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 72%]
tests/test_sidecar.py::test_sidecar_json_merge_patch_rfc7396 PASSED      [ 73%]
tests/test_sidecar.py::test_sidecar_status_transition_to_committed PASSED [ 74%]
tests/test_sidecar.py::test_pacing_directive_injected_in_next_turn PASSED [ 75%]
tests/test_sidecar.py::test_merge_patch_rejects_mutable_arrays PASSED    [ 76%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[timeout] PASSED [ 77%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[provider_error] PASSED [ 78%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[invalid_json] PASSED [ 80%]
tests/test_sidecar.py::test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater PASSED [ 81%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 82%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 83%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 84%]
tests/test_sublimator.py::test_sublimator_preserves_user_intent_and_stores_both_texts PASSED [ 85%]
tests/test_sublimator.py::test_sublimator_helpers PASSED                 [ 86%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 87%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 88%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 90%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 91%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 92%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 93%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 94%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 95%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 96%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 97%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 98%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [100%]

- generated xml file: C:\Users\Jijax\AppData\Local\Temp\claude\c--Users-Jijax-projets-better-silly\59b99639-99be-4d1d-a2ce-459dd3c7e0c0\scratchpad\m3_junit.xml -
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\dag_tools.py                    59      0   100%
backend\api\entities.py                     95      3    97%   53, 154, 158
backend\api\guards.py                       10      0   100%
backend\api\modules.py                      17      0   100%
backend\api\nodes.py                        51      3    94%   23, 37, 65
backend\api\sessions.py                     31      4    87%   25-28
backend\api\turns.py                        83      1    99%   95
backend\config.py                          189      7    96%   116, 137, 185-186, 230-232
backend\connectors\__init__.py               0      0   100%
backend\connectors\base.py                  67      4    94%   68-69, 91, 95
backend\connectors\cloud_openai.py          67      3    96%   72, 103-104
backend\connectors\llama_cpp.py             70      5    93%   36, 57, 67, 106, 109
backend\database.py                        300     11    96%   281, 410, 454-455, 481-482, 500-502, 593, 596
backend\main.py                             95      7    93%   43-46, 55, 102, 111
backend\memory\__init__.py                   0      0   100%
backend\memory\memory_store.py              96      5    95%   64, 85, 89, 112, 157
backend\models\__init__.py                   0      0   100%
backend\models\contracts.py                 72      4    94%   83-85, 88
backend\models\dag.py                      161      2    99%   144, 146
backend\modules\__init__.py                  0      0   100%
backend\modules\critic.py                   47      2    96%   59-60
backend\modules\pacing_controller.py        58      6    90%   77, 86-87, 90-92
backend\modules\sidecar.py                 103     15    85%   66, 84-88, 94-96, 145, 149-151, 162-163
backend\modules\sublimator.py               69      2    97%   100, 103
backend\modules\world_updater.py            93      0   100%
backend\multimodal\__init__.py               0      0   100%
backend\multimodal\tag_parser.py            88      4    95%   98-99, 110-111
backend\orchestrator\__init__.py             0      0   100%
backend\orchestrator\handoff.py             90      5    94%   79, 168-170, 173
backend\orchestrator\merge_patch.py         21      0   100%
backend\orchestrator\prompt_builder.py     172      2    99%   152, 318
backend\orchestrator\state_diff.py          38      0   100%
backend\orchestrator\tokens.py              48      2    96%   58, 72
backend\orchestrator\turn_pipeline.py      243      9    96%   128-130, 146-147, 159, 199-200, 305, 380
backend\router\__init__.py                   0      0   100%
backend\router\provider_router.py          110      3    97%   62, 132-133
----------------------------------------------------------------------
TOTAL                                     2644    109    96%
============================= 90 passed in 19.90s =============================
```

## 5. Sortie console complète — Vitest (non tronquée, codes couleur ANSI retirés)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_reassembles_sse_frames_across_chunks 27ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_surfaces_http_errors 3ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_rest_calls_hit_proxied_backend_paths 1ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_renders_three_fixed_columns 136ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_switches_visible_panel_on_narrow_screens 105ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_waits_for_critic_pass 180ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_withheld_after_repeated_rejections 70ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_renders_large_tree_and_highlights_active_lineage 308ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_layout_handles_deep_lineage_without_recursion 124ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_active_node_change_syncs_all_panels 239ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_ignores_stale_selection 57ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_message_bubble_inline_edit_creates_sibling 497ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_zoom_pan_and_recenter_on_active_node 159ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_creates_state_override_node 567ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_replay_edited_input_runs_turn_from_parent 143ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_pending_node_is_polled_until_sidecar_commits 636ms
 ✓ src/__tests__/diff_pins.test.tsx > BranchDiffModal > test_branch_diff_modal_renders_nested_changes 638ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_quick_load_on_click 146ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_root_and_state_override_messages_are_not_editable 84ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_failed_sidecar_is_reported_in_xray 161ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_locks_actions_for_pending_node 78ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_entities_overrides_persisted 299ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_export_and_one_click_copy 952ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node 420ms
 ✓ src/__tests__/layout.test.tsx > parseSseFrames > test_parse_sse_frames_keeps_incomplete_tail 1ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_fact_from_message_and_toggle_injection 382ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_uses_text_selected_inside_the_message 92ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_selector_shows_m_candidates_and_explores_choice 1072ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_blocks_invalid_json_and_highlights_error 231ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_meta_pins_loaded_with_session 60ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_fork_here_creates_labeled_branch_and_is_locked_when_pending 504ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_locked_when_active_node_pending 167ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_import_reports_exact_key_then_succeeds 331ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_rejects_arrays_and_initial_key_deletion 156ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_colors_blocks_and_counts_tokens 36ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt 15ms
 ✓ src/__tests__/xray.test.tsx > mergePatch utils > test_merge_diff_roundtrip_rfc7396 2ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_preview_edit_and_send_both_texts 1364ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_reports_total_failure 138ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_isolates_sections_and_validates_agendas 1715ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_soft_delete_and_update 247ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw 1002ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimator_disabled_bypass 1028ms

 Test Files  12 passed (12)
      Tests  43 passed (43)
   Start at  01:58:11
   Duration  20.87s (transform 1.55s, setup 51.70s, collect 10.64s, tests 14.60s, environment 132.94s, prepare 6.21s)

JSON report written to C:/Users/Jijax/AppData/Local/Temp/claude/c--Users-Jijax-projets-better-silly/59b99639-99be-4d1d-a2ce-459dd3c7e0c0/scratchpad/m3_vitest.json
 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   95.03 |    86.95 |   78.39 |   95.03 |                   
 src               |   85.71 |       80 |     100 |   85.71 |                   
  App.tsx          |   85.71 |       80 |     100 |   85.71 | 20-22             
 src/api           |   71.66 |    79.16 |   27.58 |   71.66 |                   
  client.ts        |   71.66 |    78.26 |      25 |   71.66 | ...95-106,108-111 
  types.ts         |       0 |        0 |       0 |       0 |                   
 src/components    |     100 |      100 |     100 |     100 |                   
  Layout3Col.tsx   |     100 |      100 |     100 |     100 |                   
 ...components/dag |   96.75 |    90.81 |      72 |   96.75 |                   
  DagTreeView.tsx  |     100 |    87.69 |   85.71 |     100 | ...25-126,136,173 
  ...tionPanel.tsx |   92.24 |    96.96 |   54.54 |   92.24 | 79-81,88-90,96-98 
 ...nents/entities |   96.19 |    83.33 |   84.21 |   96.19 |                   
  ...itorModal.tsx |    94.8 |    83.78 |      80 |    94.8 | ...37,274,284-287 
  ...kageModal.tsx |   98.61 |    82.35 |    92.3 |   98.61 | 52,56             
 ...omponents/feed |   96.48 |    90.58 |   90.47 |   96.48 |                   
  FeedPanel.tsx    |      90 |    80.76 |     100 |      90 | 11-13,31,52-54    
  InputBar.tsx     |   98.56 |       90 |   85.71 |   98.56 | 46,52             
  ...ageBubble.tsx |   96.13 |    91.78 |   90.47 |   96.13 | 57-59,150,194-196 
  ...lSelector.tsx |     100 |      100 |     100 |     100 |                   
 ...omponents/xray |   97.58 |    91.44 |   88.46 |   97.58 |                   
  ...DiffModal.tsx |   96.84 |    90.32 |     100 |   96.84 | 93-95             
  ...PinsPanel.tsx |     100 |      100 |      75 |     100 |                   
  PromptViewer.tsx |    96.1 |      100 |     100 |    96.1 | 54-56             
  ...arSummary.tsx |     100 |    94.44 |     100 |     100 | 20                
  StateEditor.tsx  |   96.36 |    82.22 |      75 |   96.36 | 70,114-116        
  XRayPanel.tsx    |     100 |    97.05 |     100 |     100 | 22                
 src/store         |      94 |    67.56 |    91.3 |      94 |                   
  sessionStore.ts  |      94 |    67.56 |    91.3 |      94 | ...01-202,246-247 
 src/utils         |   98.27 |    90.54 |     100 |   98.27 |                   
  mergePatch.ts    |   95.91 |    90.47 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |    83.33 |     100 |     100 | 5,11,18           
  treeLayout.ts    |     100 |      100 |     100 |     100 |                   
-------------------|---------|----------|---------|---------|-------------------
```
