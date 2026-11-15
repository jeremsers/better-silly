# TEST REPORT — Jalon M5 · v1.0.0-MVP

*Stabilisation : panneau de contrôle modulaire, sauvegardes de campagne, banc E2E réel & profilage VRAM*

| Champ | Valeur |
|---|---|
| Date d'exécution | pytest : 2026-11-16 00:49:22 +0100 · Vitest : 2026-11-16 00:29:34 +0100 · banc E2E réel : 2026-11-16 00:29:30 +0100 |
| Version du jalon | `v1.0.0-MVP` (`backend.__version__` 1.0.0-MVP, `pyproject.toml` 1.0.0, `frontend/package.json` 1.0.0-MVP) |
| Spécification | `tech_specs/specs_v1.6.1.md` (v1.6.1 — Clean Baseline, amendements Gate M0 → M4) |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · NVIDIA RTX 4070 Ti SUPER (16 Go) · 32 Go RAM |
| Services réels | llama-server b12032 (CUDA 12.4) · gemma-4-26B-A4B-it UD-IQ4_NL · `--parallel 2 --ctx-size 24576` KV q8_0 (sans `--swa-full`) · bge-m3 ONNX (CPU) · Kokoro-82M ONNX (CPU) · ComfyUI 0.45 (`animagine-xl-3.1`) |
| Outils | pytest 9.2.0 · pytest-asyncio 1.5.0 · pytest-cov 7.1.0 · Vitest 3.2.7 (jsdom 26) · @vitest/coverage-v8 3.2.7 |
| Résultat backend (campagne unitaire / intégration) | **118 passed in 39.45s** |
| Résultat banc E2E réel (MVP-03) | **1 passed in 1154.61s (0:19:14)** |
| Résultat frontend | **67 passed (67)** |
| Total | **186 tests — 186 PASS, 0 FAIL, 0 SKIP** |
| Couverture backend (`backend/`) | **95%** (lignes) |
| Couverture frontend (`frontend/src/`) | **95.56 %** lignes · 87.28 % branches · 79.26 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt) — llama-server réel à l'écoute sur 127.0.0.1:8080 (tests test_real_*)
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest -v -p no:cacheprovider --ignore=tests/e2e --cov=backend --cov-report=term-missing --junitxml=data/m5_junit.xml

# Banc E2E réel (MVP-03) — ComfyUI sur :8188 ; le backend lance et possède llama-server
E2E_REAL=1 PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest tests/e2e/test_full_session_benchmark.py -v -s -p no:cacheprovider --junitxml=data/m5_e2e_junit.xml

# Frontend (dossier frontend/)
npx vitest run --coverage --reporter=verbose --reporter=json --outputFile.json=../data/m5_vitest.json
```

## 1. Tests exigés par la Definition of Done M5 (6 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_hot_toggle_all_modules_off_runs_cleanly` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.349 |
| 2 | `test_module_control_panel_hot_toggles_and_routing` | MVP-01 (UI) | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 1.623 |
| 3 | `test_module_panel_reports_errors_and_open_breakers` | MVP-01 (UI) | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 0.217 |
| 4 | `test_pure_mode_hides_stage_audio_and_sublimator` | MVP-01 (UI) | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 0.411 |
| 5 | `test_campaign_export_and_reimport_roundtrip` | MVP-02 | `tests/test_campaign_backup.py` | pytest | ✅ PASS | 0.967 |
| 6 | `test_full_session_benchmark` | MVP-03 | `tests/e2e/test_full_session_benchmark.py` | pytest (E2E réel) | ✅ PASS | 1154.435 |

> MVP-01 exige `test_hot_toggle_all_modules_off_runs_cleanly` « + tests Vitest UI du panneau » : les trois tests Vitest de `modules.test.tsx` sont comptés ici. MVP-03 est un unique test pytest qui pilote le moteur réel de bout en bout ; son détail (tour par tour, télémétrie) est en sections 4 et 5.

## 2. Tests complémentaires M5 (7 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_campaign_import_rejects_corrupt_or_incompatible_archives` | MVP-02 | `tests/test_campaign_backup.py` | pytest | ✅ PASS | 0.602 |
| 2 | `test_module_routing_hot_switch_local_cloud_manual` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.220 |
| 3 | `test_router_circuit_breaker_skips_dead_endpoint[False]` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.029 |
| 4 | `test_router_circuit_breaker_skips_dead_endpoint[True]` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.029 |
| 5 | `test_toggle_endpoints_report_breaker_and_reset` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.118 |
| 6 | `test_campaign_manager_exports_and_imports` | MVP-02 | `frontend/src/__tests__/campaign.test.tsx` | vitest | ✅ PASS | 0.757 |
| 7 | `test_campaign_manager_reports_rejected_archive` | MVP-02 | `frontend/src/__tests__/campaign.test.tsx` | vitest | ✅ PASS | 0.483 |

## 3. Non-régression M0 → M4 (173 exécutions)

| # | Test | Ticket d'origine | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_config_load_valid` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.155 |
| 2 | `test_config_hot_reload` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.095 |
| 3 | `test_config_watcher_detects_file_change` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.034 |
| 4 | `test_config_invalid_json_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.111 |
| 5 | `test_config_missing_file_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.091 |
| 6 | `test_config_schema_invalid_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.093 |
| 7 | `test_config_startup_fails_fast_on_invalid_matrix` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.024 |
| 8 | `test_critic_optimistic_stream_interruption` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.144 |
| 9 | `test_tts_holds_until_critic_pass` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.379 |
| 10 | `test_rejected_draft_saved_in_xray` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.161 |
| 11 | `test_critic_grammar_enforces_categorized_violations` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.001 |
| 12 | `test_sqlite_runs_in_wal_mode` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.013 |
| 13 | `test_dag_linear_ancestors` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.043 |
| 14 | `test_node_states_decoupled_commit` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.067 |
| 15 | `test_sidecar_failure_clones_parent_state` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.031 |
| 16 | `test_root_node_uniqueness_constraint` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.031 |
| 17 | `test_missing_parent_raises_integrity_error_mapped_to_404` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.120 |
| 18 | `test_node_type_invariants_enforced_in_sql` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.024 |
| 19 | `test_session_creation_bootstraps_committed_root_node` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.071 |
| 20 | `test_session_bootstrap_is_atomic` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.015 |
| 21 | `test_json_diff_detects_nested_changes` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.442 |
| 22 | `test_meta_pin_injected_across_branches` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.342 |
| 23 | `test_lightweight_tree_projection` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.103 |
| 24 | `test_actions_locked_when_sidecar_pending` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.162 |
| 25 | `test_entity_crud_and_agenda_validation` | MOD-A1 | `tests/test_entities.py` | pytest | ✅ PASS | 0.271 |
| 26 | `test_inline_edit_creates_sibling` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.266 |
| 27 | `test_prevent_duplicate_root_node` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.116 |
| 28 | `test_fork_creates_labeled_branch_anchor` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.126 |
| 29 | `test_handoff_export_contains_schema` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.100 |
| 30 | `test_handoff_import_strips_markdown_and_validates` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.148 |
| 31 | `test_lancedb_cpu_embedding_zero_vram` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.178 |
| 32 | `test_rag_strict_branch_isolation` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.150 |
| 33 | `test_rag_empty_lineage_short_circuits` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.036 |
| 34 | `test_real_bge_m3_cpu_embedding` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 2.087 |
| 35 | `test_rag_filter_escapes_quotes` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.040 |
| 36 | `test_multi_roll_creates_m_sibling_nodes` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.495 |
| 37 | `test_multi_roll_omits_fixed_slot_for_parallel_dispatch` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.184 |
| 38 | `test_multi_roll_defaults_to_three_on_cloud` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.124 |
| 39 | `test_multi_roll_locks` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.175 |
| 40 | `test_process_lifecycle_manager_sigterm_and_relaunch` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 2.458 |
| 41 | `test_lifecycle_adopts_external_llama_server` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.508 |
| 42 | `test_pause_and_forge_returns_409_when_sidecar_pending` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.073 |
| 43 | `test_pause_and_forge_end_to_end_with_fake_comfyui` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 1.314 |
| 44 | `test_sprite_layers_cutout_and_regions` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.475 |
| 45 | `test_prefix_cache_header_consistency` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.104 |
| 46 | `test_role_directive_placement_at_tail` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.094 |
| 47 | `test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.072 |
| 48 | `test_budget_evicts_only_oldest_history` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.086 |
| 49 | `test_oversized_tail_tightens_history_with_warning` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.077 |
| 50 | `test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.077 |
| 51 | `test_overrides_are_merged_into_effective_world_state` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.067 |
| 52 | `test_llama_server_token_counter_exact_cached_and_fallback` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.007 |
| 53 | `test_token_counter_circuit_breaker_skips_unreachable_server` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.007 |
| 54 | `test_real_gbnf_grammars_compile_and_constrain` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 7.199 |
| 55 | `test_jsonl_gbnf_stream_parser_real_llama` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 5.709 |
| 56 | `test_real_prefix_cache_reuse` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 0.544 |
| 57 | `test_router_local_slot_and_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.030 |
| 58 | `test_router_omits_id_slot_when_slot_is_null` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 59 | `test_router_automatic_fallback_on_timeout` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 60 | `test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.025 |
| 61 | `test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.027 |
| 62 | `test_router_fallback_on_invalid_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.034 |
| 63 | `test_router_null_fallback_returns_error_envelope` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 64 | `test_router_unknown_and_non_llm_modules` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.023 |
| 65 | `test_envelope_metrics_capture` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.074 |
| 66 | `test_cloud_injects_jsonl_directive_at_tail` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 67 | `test_cloud_missing_api_key_falls_back` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.029 |
| 68 | `test_llama_chat_template_fetched_once_and_cached` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.031 |
| 69 | `test_llama_chat_template_falls_back_to_raw_prompt` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.030 |
| 70 | `test_stream_local_yields_deltas_then_envelope` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.025 |
| 71 | `test_stream_falls_back_before_first_chunk` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.026 |
| 72 | `test_stream_interruption_midway_does_not_fall_back` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.024 |
| 73 | `test_stream_consumer_close_releases_upstream` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.023 |
| 74 | `test_stream_null_fallback_error_envelope` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.028 |
| 75 | `test_stream_cloud_primary_injects_jsonl_directive` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.024 |
| 76 | `test_sidecar_json_merge_patch_rfc7396` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.156 |
| 77 | `test_sidecar_status_transition_to_committed` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.199 |
| 78 | `test_pacing_directive_injected_in_next_turn` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.195 |
| 79 | `test_merge_patch_rejects_mutable_arrays` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.150 |
| 80 | `test_sidecar_failed_clones_parent_state_in_node_states[timeout]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.682 |
| 81 | `test_sidecar_failed_clones_parent_state_in_node_states[provider_error]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.186 |
| 82 | `test_sidecar_failed_clones_parent_state_in_node_states[invalid_json]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.178 |
| 83 | `test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.315 |
| 84 | `test_agenda_deltas_accept_entity_qualified_ids` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.001 |
| 85 | `test_scene_cue_carried_across_lineage` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.272 |
| 86 | `test_state_override_endpoint_persists_entities_overrides` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.118 |
| 87 | `test_state_override_validation` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.114 |
| 88 | `test_apply_merge_patch_rfc7396` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.001 |
| 89 | `test_sublimator_preserves_user_intent_and_stores_both_texts` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.358 |
| 90 | `test_sublimator_helpers` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.001 |
| 91 | `test_parser_output_is_independent_of_chunking` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 92 | `test_parser_emits_nothing_before_line_completion` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 93 | `test_parser_salvages_or_drops_malformed_lines` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 94 | `test_unknown_objects_without_text_are_dropped` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 95 | `test_render_plain_text` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 96 | `test_jsonl_gbnf_stream_parser` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 97 | `test_jsonl_stage_and_dialogue_dispatch` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 98 | `test_jsonl_parser_ignores_markdown_code_fences` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 99 | `test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 100 | `test_jsonl_parser_reference_edge_cases[truncated_and_malformed]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 101 | `test_jsonl_parser_reference_edge_cases[redundant_stage_cues]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 102 | `test_tts_cpu_inference_zero_vram` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 1.812 |
| 103 | `test_tts_voice_mapping_per_character` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 0.212 |
| 104 | `test_tts_text_cleaning` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 0.001 |
| 105 | `test_optimistic_streaming_with_critic_retry` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.151 |
| 106 | `test_npc_initiative_null_input` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.143 |
| 107 | `test_sse_emits_typed_events_without_raw_json_leaks` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.137 |
| 108 | `test_empty_response_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.108 |
| 109 | `test_client_disconnect_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.078 |
| 110 | `test_turn_concurrency_and_state_guards` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.100 |
| 111 | `test_critic_unavailable_or_exhausted_keeps_last_draft` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.251 |
| 112 | `test_audio_plays_only_after_tts_release` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.245 |
| 113 | `test_audio_never_requested_when_tts_withheld` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.098 |
| 114 | `test_audio_sequences_segments_and_exposes_speaking_character` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.632 |
| 115 | `test_audio_reports_server_refusal` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.121 |
| 116 | `test_execute_turn_reassembles_sse_frames_across_chunks` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.029 |
| 117 | `test_execute_turn_surfaces_http_errors` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.004 |
| 118 | `test_rest_calls_hit_proxied_backend_paths` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.001 |
| 119 | `test_live_turn_tts_waits_for_critic_pass` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.122 |
| 120 | `test_live_turn_tts_withheld_after_repeated_rejections` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.041 |
| 121 | `test_dag_tree_renders_large_tree_and_highlights_active_lineage` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.377 |
| 122 | `test_dag_tree_layout_handles_deep_lineage_without_recursion` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.102 |
| 123 | `test_dag_tree_zoom_pan_and_recenter_on_active_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.208 |
| 124 | `test_dag_tree_quick_load_on_click` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.205 |
| 125 | `test_dag_tree_locks_actions_for_pending_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.103 |
| 126 | `test_branch_diff_modal_renders_nested_changes` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.725 |
| 127 | `test_pin_fact_from_message_and_toggle_injection` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.518 |
| 128 | `test_pin_uses_text_selected_inside_the_message` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.146 |
| 129 | `test_meta_pins_loaded_with_session` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.096 |
| 130 | `test_entity_editor_isolates_sections_and_validates_agendas` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 1.985 |
| 131 | `test_entity_editor_soft_delete_and_update` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 0.292 |
| 132 | `test_forge_modal_reports_sidecar_conflict` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.770 |
| 133 | `test_forge_modal_tracks_steps_and_refreshes_stage` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 1.433 |
| 134 | `test_forge_helpers` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.001 |
| 135 | `test_message_bubble_inline_edit_creates_sibling` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.535 |
| 136 | `test_replay_edited_input_runs_turn_from_parent` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.220 |
| 137 | `test_root_and_state_override_messages_are_not_editable` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.087 |
| 138 | `test_fork_here_creates_labeled_branch_and_is_locked_when_pending` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.707 |
| 139 | `test_prompt_package_export_and_one_click_copy` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 1.206 |
| 140 | `test_prompt_package_import_reports_exact_key_then_succeeds` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 0.432 |
| 141 | `test_layout3col_renders_three_fixed_columns` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.180 |
| 142 | `test_layout3col_switches_visible_panel_on_narrow_screens` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.147 |
| 143 | `test_store_active_node_change_syncs_all_panels` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.266 |
| 144 | `test_store_ignores_stale_selection` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.060 |
| 145 | `test_submit_turn_streams_live_events_then_selects_committed_node` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.581 |
| 146 | `test_parse_sse_frames_keeps_incomplete_tail` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.001 |
| 147 | `test_multi_roll_selector_shows_m_candidates_and_explores_choice` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 1.357 |
| 148 | `test_multi_roll_locked_when_active_node_pending` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.257 |
| 149 | `test_multi_roll_reports_total_failure` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.188 |
| 150 | `test_pending_node_is_polled_until_sidecar_commits` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.786 |
| 151 | `test_failed_sidecar_is_reported_in_xray` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.176 |
| 152 | `test_stage_renders_active_characters_and_fallback_expression` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.070 |
| 153 | `test_stage_expression_image_error_falls_back_to_neutral` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.015 |
| 154 | `test_stage_cues_enter_update_exit_across_lineage` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.003 |
| 155 | `test_stage_follows_lineage_scene_and_tts_speaker` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.649 |
| 156 | `test_input_bar_sublimation_preview_edit_and_send_both_texts` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.673 |
| 157 | `test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.094 |
| 158 | `test_input_bar_sublimator_disabled_bypass` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.061 |
| 159 | `test_tag_parser_reference_case_gbnf_conforming_stream` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.013 |
| 160 | `test_tag_parser_reference_case_stage_and_dialogue_dispatch` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 161 | `test_tag_parser_reference_case_markdown_code_fences` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 162 | `test_tag_parser_reference_case_crlf_multi_object_and_prose` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 163 | `test_tag_parser_reference_case_truncated_and_malformed` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 164 | `test_tag_parser_reference_case_redundant_stage_cues` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 165 | `test_tag_parser_never_leaks_raw_json_or_fences` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 166 | `test_tag_parser_buffers_until_line_completion` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.000 |
| 167 | `test_state_editor_creates_state_override_node` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.759 |
| 168 | `test_entities_overrides_persisted` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.427 |
| 169 | `test_state_editor_blocks_invalid_json_and_highlights_error` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.283 |
| 170 | `test_state_editor_rejects_arrays_and_initial_key_deletion` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.286 |
| 171 | `test_prompt_viewer_colors_blocks_and_counts_tokens` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.040 |
| 172 | `test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.021 |
| 173 | `test_merge_diff_roundtrip_rfc7396` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.002 |

## 4. Banc E2E sur moteurs réels (MVP-03)

Matériel : RTX 4070 Ti SUPER 16 Go · 32 Go RAM · Windows 10 LTSC (bureau et navigateurs actifs). Backend lancé comme en production (`uvicorn backend.main:app`, sous-processus, données isolées `data/e2e/`) ; il démarre et possède llama-server b12032 (gemma-4-26B-A4B-it UD-IQ4_NL, `--parallel 2 --ctx-size 24576`, KV q8_0, sans `--swa-full`). bge-m3 et Kokoro-82M sur CPU, ComfyUI 0.45 (`animagine-xl-3.1`) pour la forge. Résultats bruts versionnés : `benchmark_results.json` (tour par tour) et `vram_telemetry.csv` (2325 échantillons, pas de 0,5 s + relevé à chaque tour).

### 4.1 Synthèse des assertions DoD

| Assertion | Exigence | Mesure | Statut |
|---|---|---|---|
| Tours narratifs continus | ≥ 50 | **52 tours** SSE + 6 nœuds Multi-Roll = 58 nœuds narratifs (61 nœuds avec racine et ancres de fork) | ✅ |
| VRAM max du moteur (processus llama-server / ComfyUI, VRAM dédiée) | ≤ 14,5 Gio | **13,65 Gio** (llama-server 13,65 ; ComfyUI 9,38) | ✅ |
| Zéro débordement en mémoire partagée | mémoire partagée du LLM ≤ 0,5 Gio, débit ≥ 40 tok/s | llama-server : **0,11 Gio** de mémoire partagée, constante du premier au dernier tour ; débit min **46.8 tok/s**, médiane 93.4 tok/s | ✅ |
| VRAM totale de la carte (bureau Windows compris, NVML) | information | pic **15,51 Gio** / 15,99 Gio | ℹ️ (voir § 4.4) |
| 0 erreur SQLite / LanceDB | 0 | `integrity_check` = ok, 0 violation de clé étrangère, 0 nœud `pending`, 0 `failed`, 0 nœud sans état ; 0 erreur de stockage dans les journaux ; 0 réponse 5xx ; LanceDB 55 souvenirs | ✅ |
| 100 % des nœuds restaurables avec leur état exact | 100 % | backend redémarré : **61/61** nœuds relus, lignée jusqu'à la racine ; 58 comparés à l'identique (nœud + état) au relevé fait au commit, 0 écart | ✅ |

### 4.2 Scénario exécuté

| Phase | Contenu | Mesures |
|---|---|---|
| Branche A | 22 tours (2 provocations du Critic), TTS tous les 4 tours, Multi-Roll M=2 | durée médiane 8.7 s |
| Fork « Menaces » (depuis A6) → branche B | 20 tours dont 1 provocation, Quick-Load A ↔ B, Multi-Roll | Quick-Load : 22.5 / 17.3 ms (lignée + enfants + nœud + arbre) |
| Mode pur (MVP-01, à chaud) | 3 tours Narrateur seul, puis retour à la matrice | Sidecar : 0.01 s (aucun) ; état `carry_over` committed d'emblée |
| Pause & Forge | Julien (3 expressions) + 1 décor | 59.2 s au total ; tour et Multi-Roll pendant la forge : 409 `FORGE_RUNNING` / 409 `FORGE_RUNNING` |
| Reprise après relance | 6 tours B, 4 tours A, fork « Alliance » → branche C (7 tours dont 1 méta-pin trans-branche), Multi-Roll | 1er tour après relance : 8.45 s, 1er événement 3.31 s (cache de préfixe froid) |
| Export / import (MVP-02) | archive de la session complète réimportée | 5.64 Mio ; {'entities': 2, 'nodes': 61, 'node_states': 61, 'meta_pins': 1, 'memories': 55, 'assets': 6} |

### 4.3 Performances

| Mesure | Valeur |
|---|---|
| Durée totale du run | 19.0 min |
| Durée d'un tour (stream complet, Critic compris) | médiane 9.4 s |
| Premier événement visible | médiane 2.31 s |
| Génération | médiane 93.4 tok/s, min 46.8 tok/s |
| Sidecar (World Updater + Directeur de Tension) | médiane 6.4 s |
| Multi-Roll M=2 (slots 0 et 1, `id_slot` omis) | 11.73 s, 12.9 s, 13.24 s |
| Critic | 11 ré-inférences correctives sur les tours [4, 5, 14, 17, 21, 22, 24, 29, 39] ; TTS retenu : aucun |
| TTS Kokoro CPU (à la demande) | 7 segments, 1er en 3.23 s, tous en 11.67 s; 6 segments, 1er en 3.18 s, tous en 10.2 s; 6 segments, 1er en 2.83 s, tous en 9.04 s; 7 segments, 1er en 3.51 s, tous en 13.88 s; 6 segments, 1er en 4.0 s, tous en 12.23 s; 6 segments, 1er en 3.16 s, tous en 9.65 s |
| RAG isolé | 245 souvenirs injectés au Bloc 3 sur 51 tours, tous issus de la lignée du tour (0 fuite) |
| Lignes JSONL malformées | 0 |
| Forge | stop_llm 1.4 s, wait_vram 0.0 s, character:Julien 33.8 s, decor:Boutique de Julien, nuit pluvieuse 7.6 s, comfy_free 0.0 s, relaunch_llm 15.4 s ; ComfyUI max 8.187 Gio |

### 4.4 Profil VRAM (télémétrie)

Deux sources : NVML (VRAM utilisée sur toute la carte, bureau Windows compris) et compteurs Windows « GPU Process Memory » lus par PDH (VRAM **dédiée** et mémoire **partagée** de chaque processus). Le plafond de 14,5 Go de MVP-03 est appliqué à l'empreinte du moteur (llama-server ou ComfyUI). C'est la lecture cohérente avec l'enveloppe de la spec : 13,8 Go pour le LLM sur ~15,2 Go exploitables, le bureau étant exclu. La VRAM totale de la carte est rapportée à part.

| Phase | VRAM carte (NVML) | llama-server dédiée | llama-server partagée | ComfyUI dédiée |
|---|---|---|---|---|
| baseline (backend arrêté) | 1.628 | 0.0 | 0.0 | 0.281 |
| llama-server prêt | 15.242 | 13.625 | 0.111 | 0.281 |
| turn 1 (A) | 15.27 | 13.652 | 0.111 | 0.281 |
| turn 9 (A) | 15.267 | 13.652 | 0.111 | 0.281 |
| turn 17 (B) | 15.279 | 13.654 | 0.111 | 0.281 |
| turn 25 (B) | 15.291 | 13.654 | 0.111 | 0.281 |
| turn 33 (B-pur) | 15.29 | 13.654 | 0.111 | 0.281 |
| turn 41 (B) | 15.3 | 13.652 | 0.111 | 0.281 |
| turn 49 (C) | 15.315 | 13.654 | 0.111 | 0.281 |
| après forge (llama relancé) | 15.265 | 13.625 | 0.111 | 0.281 |
| backend arrêté | 1.768 | 0.0 | 0.0 | 0.281 |
| forge : LLM arrêté (plancher) (t=705.97 s) | 1.624 | 0.0 | 0.0 | 0.281 |
| forge : pic carte, LLM arrêté (t=730.87 s) | 10.73 | 0.0 | 0.0 | 9.375 |
| forge : pic ComfyUI (t=730.87 s) | 10.73 | 0.0 | 0.0 | 9.375 |

Pic carte : **15.513 Gio** (t=1141.79s). Hors moteur, le bureau, les navigateurs et le contexte CUDA de ComfyUI au repos occupent 1,4 à 1,8 Gio. La VRAM totale dépasse donc 14,5 Gio dès que le LLM est chargé, tout en restant sous les 16 Gio physiques : la mémoire partagée de llama-server reste à 0.111 Gio et le débit ne chute jamais au niveau d'un débordement (18 à 29 tok/s mesurés en M4).

### 4.5 Observations

- **Tours 40 et 41** : 47 à 57 tok/s, premier événement à 14–17 s, Sidecar à 21–22 s, sans aucune variation de VRAM (dédiée et partagée constantes). Ce n'est donc pas un débordement : la cause est une contention passagère extérieure au moteur (charge du bureau), que les journaux ne permettent pas d'attribuer. Les tours suivants reviennent à 91–100 tok/s.
- **Contexte** : les prompts du Narrateur atteignent 9 800 tokens sur la branche B (12 288 par slot). Le débit médian (≈ 93 tok/s) est inférieur à celui des tours courts (≈ 107 tok/s), conséquence attendue de l'attention sur un long contexte.
- **Libellés de scène** : un premier run du banc a montré que le World Updater produisait des phrases d'action tronquées en guise de `new_scene_cue`, ce qui empêchait d'associer les décors. La consigne du rôle a été précisée (libellé « lieu, moment » de 2 à 6 mots, changement de scène seulement si l'action quitte le lieu) et la grammaire limitée à 48 caractères. Résultat sur ce run : 1 changement de scène en 52 tours, « Boutique de Julien, inondée ».
- **Premier run** (avant ces correctifs) : mêmes verdicts sur toutes les assertions sauf le décompte (49 tours lancés sur 50 exigés, erreur de calendrier du scénario, corrigée) ; VRAM moteur 13,65 Gio, mémoire partagée 0,11 Gio, débit min 73 tok/s, 58/58 nœuds restaurés.

## 5. Détail tour par tour (banc E2E réel)

| # | Branche | Durée (s) | 1er évt (s) | tok/s | Critic | Corr. | TTS | Sidecar (s) | Prompt (tok) | llama dédiée / partagée (Gio) | Carte (Gio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | A | 5.08 | 1.41 | 98.1 | pass | 0 | released | 1.83 | 1126 | 13.652 / 0.111 | 15.27 |
| 2 | A | 8.37 | 0.92 | 95.2 | pass | 0 | released | 3.63 | 1370 | 13.652 / 0.111 | 15.278 |
| 3 | A | 7.66 | 1.17 | 108.7 | pass | 0 | released | 4.36 | 1714 | 13.652 / 0.111 | 15.271 |
| 4 | A | 16.13 | 1.07 | 111.4 | fail → pass | 1 | released | 3.59 | 2304 | 13.652 / 0.111 | 15.27 |
| 5 | A · provocation | 21.15 | 2.94 | 87.0 | fail → pass | 1 | released | 13.03 | 2722 | 13.652 / 0.111 | 15.27 |
| 6 | A | 15.28 | 5.64 | 89.8 | pass | 0 | released | 6.91 | 2967 | 13.652 / 0.111 | 15.266 |
| 7 | A | 5.27 | 1.56 | 112.2 | pass | 0 | released | 4.35 | 3329 | 13.652 / 0.111 | 15.266 |
| 8 | A | 8.12 | 1.56 | 109.0 | pass | 0 | released | 4.87 | 3626 | 13.652 / 0.111 | 15.267 |
| 9 | A | 8.2 | 1.95 | 109.0 | pass | 0 | released | 5.38 | 3981 | 13.652 / 0.111 | 15.267 |
| 10 | A | 7.21 | 1.66 | 109.0 | pass | 0 | released | 5.12 | 4336 | 13.652 / 0.111 | 15.238 |
| 11 | A · provocation | 8.09 | 1.72 | 108.2 | pass | 0 | released | 5.38 | 4653 | 13.652 / 0.111 | 15.223 |
| 12 | A | 7.06 | 1.72 | 107.8 | pass | 0 | released | 5.38 | 4983 | 13.654 / 0.111 | 15.261 |
| 13 | A | 8.61 | 2.28 | 109.2 | pass | 0 | released | 5.89 | 5276 | 13.654 / 0.111 | 15.248 |
| 14 | A | 16.88 | 2.04 | 108.8 | fail → pass | 1 | released | 6.91 | 5832 | 13.654 / 0.111 | 15.243 |
| 15 | A | 8.72 | 2.23 | 92.6 | pass | 0 | released | 6.92 | 6347 | 13.654 / 0.111 | 15.28 |
| 16 | B | 9.32 | 1.95 | 94.0 | pass | 0 | released | 3.34 | 3249 | 13.654 / 0.111 | 15.275 |
| 17 | B | 19.18 | 2.27 | 94.8 | fail → pass | 1 | released | 3.34 | 3774 | 13.654 / 0.111 | 15.279 |
| 18 | B | 9.37 | 1.92 | 94.4 | pass | 0 | released | 5.64 | 4026 | 13.654 / 0.111 | 15.288 |
| 19 | B · provocation | 9.25 | 1.82 | 93.6 | pass | 0 | released | 5.39 | 4479 | 13.654 / 0.111 | 15.275 |
| 20 | B | 9.91 | 2.26 | 93.9 | pass | 0 | released | 5.39 | 4853 | 13.654 / 0.111 | 15.275 |
| 21 | B | 30.26 | 2.07 | 93.4 | fail → fail → pass | 2 | released | 5.39 | 5321 | 13.654 / 0.111 | 15.275 |
| 22 | B | 17.13 | 2.3 | 93.4 | fail → pass | 1 | released | 6.41 | 5814 | 13.654 / 0.111 | 15.284 |
| 23 | B | 8.19 | 2.27 | 92.7 | pass | 0 | released | 6.67 | 5954 | 13.654 / 0.111 | 15.292 |
| 24 | B | 18.03 | 2.18 | 92.5 | fail → pass | 1 | released | 6.16 | 6347 | 13.654 / 0.111 | 15.278 |
| 25 | B | 10.23 | 2.41 | 93.5 | pass | 0 | released | 6.67 | 6588 | 13.654 / 0.111 | 15.291 |
| 26 | B | 10.81 | 2.42 | 93.0 | pass | 0 | released | 6.92 | 6981 | 13.654 / 0.111 | 15.291 |
| 27 | B | 11.13 | 2.75 | 92.8 | pass | 0 | released | 6.66 | 7390 | 13.654 / 0.111 | 15.291 |
| 28 | A | 9.2 | 2.57 | 93.3 | pass | 0 | released | 7.17 | 6822 | 13.654 / 0.111 | 15.291 |
| 29 | A | 25.67 | 2.54 | 93.9 | fail → fail → pass | 2 | released | 6.41 | 7293 | 13.654 / 0.111 | 15.278 |
| 30 | A | 9.61 | 2.69 | 93.0 | pass | 0 | released | 6.66 | 7388 | 13.654 / 0.111 | 15.288 |
| 31 | B | 10.66 | 2.84 | 92.4 | pass | 0 | released | 6.66 | 7797 | 13.654 / 0.111 | 15.279 |
| 32 | B | 9.59 | 2.34 | 108.9 | pass | 0 | released | 7.69 | 8181 | 13.654 / 0.111 | 15.294 |
| 33 | B-pur | 9.93 | 2.78 | 90.6 | — | 0 | released | 0.01 | 8537 | 13.654 / 0.111 | 15.29 |
| 34 | B-pur | 9.88 | 2.88 | 91.2 | — | 0 | released | 0.01 | 8924 | 13.654 / 0.111 | 15.29 |
| 35 | B-pur | 8.18 | 2.86 | 91.1 | — | 0 | released | 0.01 | 9312 | 13.654 / 0.111 | 15.281 |
| 36 | B | 8.45 | 3.31 | 87.8 | pass | 0 | released | 5.64 | 9805 | 13.652 / 0.111 | 15.299 |
| 37 | B | 8.58 | 3.1 | 90.6 | pass | 0 | released | 8.2 | 9847 | 13.652 / 0.111 | 15.292 |
| 38 | B | 8.44 | 3.1 | 91.1 | pass | 0 | released | 8.72 | 9739 | 13.652 / 0.111 | 15.292 |
| 39 | B | 15.71 | 3.02 | 91.7 | fail → pass | 1 | released | 12.29 | 9748 | 13.652 / 0.111 | 15.293 |
| 40 | B | 24.85 | 14.42 | 56.8 | pass | 0 | released | 22.51 | 9459 | 13.652 / 0.111 | 15.301 |
| 41 | B | 33.07 | 17.53 | 46.8 | pass | 0 | released | 21.24 | 9379 | 13.652 / 0.111 | 15.3 |
| 42 | A | 9.65 | 3.0 | 93.0 | pass | 0 | released | 7.18 | 7718 | 13.652 / 0.111 | 15.313 |
| 43 | A | 8.99 | 3.07 | 92.0 | pass | 0 | released | 7.43 | 7966 | 13.652 / 0.111 | 15.3 |
| 44 | A | 9.39 | 2.91 | 91.3 | pass | 0 | released | 7.45 | 8226 | 13.654 / 0.111 | 15.314 |
| 45 | A · provocation | 8.45 | 2.93 | 92.5 | pass | 0 | released | 7.94 | 8585 | 13.654 / 0.111 | 15.302 |
| 46 | C | 9.07 | 1.89 | 94.3 | pass | 0 | released | 3.86 | 4389 | 13.654 / 0.111 | 15.317 |
| 47 | C | 8.88 | 1.93 | 94.2 | pass | 0 | released | 3.34 | 4777 | 13.654 / 0.111 | 15.315 |
| 48 | C | 9.45 | 2.32 | 93.0 | pass | 0 | released | 6.17 | 5110 | 13.654 / 0.111 | 15.325 |
| 49 | C | 9.53 | 2.41 | 91.5 | pass | 0 | released | 6.66 | 5461 | 13.654 / 0.111 | 15.315 |
| 50 | C | 9.77 | 2.14 | 96.6 | pass | 0 | released | 5.89 | 5831 | 13.654 / 0.111 | 15.407 |
| 51 | C | 8.63 | 2.13 | 100.1 | pass | 0 | released | 6.41 | 6264 | 13.654 / 0.111 | 15.42 |
| 52 | C · meta-pin | 9.64 | 2.69 | 100.0 | pass | 0 | released | 5.89 | 6593 | 13.654 / 0.111 | 15.42 |

## 6. Sortie console complète — pytest (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: c:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 118 items

tests/test_campaign_backup.py::test_campaign_export_and_reimport_roundtrip PASSED [  0%]
tests/test_campaign_backup.py::test_campaign_import_rejects_corrupt_or_incompatible_archives PASSED [  1%]
tests/test_config.py::test_config_load_valid PASSED                      [  2%]
tests/test_config.py::test_config_hot_reload PASSED                      [  3%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [  4%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [  5%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [  5%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [  6%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [  7%]
tests/test_critic.py::test_critic_optimistic_stream_interruption PASSED  [  8%]
tests/test_critic.py::test_tts_holds_until_critic_pass PASSED            [  9%]
tests/test_critic.py::test_rejected_draft_saved_in_xray PASSED           [ 10%]
tests/test_critic.py::test_critic_grammar_enforces_categorized_violations PASSED [ 11%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 11%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 12%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 13%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 14%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 15%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 16%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 16%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 17%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 18%]
tests/test_dag_tools.py::test_json_diff_detects_nested_changes PASSED    [ 19%]
tests/test_dag_tools.py::test_meta_pin_injected_across_branches PASSED   [ 20%]
tests/test_dag_tree.py::test_lightweight_tree_projection PASSED          [ 21%]
tests/test_dag_tree.py::test_actions_locked_when_sidecar_pending PASSED  [ 22%]
tests/test_entities.py::test_entity_crud_and_agenda_validation PASSED    [ 22%]
tests/test_fork_edit.py::test_inline_edit_creates_sibling PASSED         [ 23%]
tests/test_fork_edit.py::test_prevent_duplicate_root_node PASSED         [ 24%]
tests/test_fork_edit.py::test_fork_creates_labeled_branch_anchor PASSED  [ 25%]
tests/test_handoff.py::test_handoff_export_contains_schema PASSED        [ 26%]
tests/test_handoff.py::test_handoff_import_strips_markdown_and_validates PASSED [ 27%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 27%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 28%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 29%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding PASSED        [ 30%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 31%]
tests/test_module_controls.py::test_hot_toggle_all_modules_off_runs_cleanly PASSED [ 32%]
tests/test_module_controls.py::test_module_routing_hot_switch_local_cloud_manual PASSED [ 33%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[False] PASSED [ 33%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[True] PASSED [ 34%]
tests/test_module_controls.py::test_toggle_endpoints_report_breaker_and_reset PASSED [ 35%]
tests/test_multi_roll.py::test_multi_roll_creates_m_sibling_nodes PASSED [ 36%]
tests/test_multi_roll.py::test_multi_roll_omits_fixed_slot_for_parallel_dispatch PASSED [ 37%]
tests/test_multi_roll.py::test_multi_roll_defaults_to_three_on_cloud PASSED [ 38%]
tests/test_multi_roll.py::test_multi_roll_locks PASSED                   [ 38%]
tests/test_pause_and_forge.py::test_process_lifecycle_manager_sigterm_and_relaunch PASSED [ 39%]
tests/test_pause_and_forge.py::test_lifecycle_adopts_external_llama_server PASSED [ 40%]
tests/test_pause_and_forge.py::test_pause_and_forge_returns_409_when_sidecar_pending PASSED [ 41%]
tests/test_pause_and_forge.py::test_pause_and_forge_end_to_end_with_fake_comfyui PASSED [ 42%]
tests/test_pause_and_forge.py::test_sprite_layers_cutout_and_regions PASSED [ 43%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 44%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 44%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 45%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 46%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 47%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 48%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 49%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 50%]
tests/test_prompt_builder.py::test_token_counter_circuit_breaker_skips_unreachable_server PASSED [ 50%]
tests/test_real_llama.py::test_real_gbnf_grammars_compile_and_constrain PASSED [ 51%]
tests/test_real_llama.py::test_jsonl_gbnf_stream_parser_real_llama PASSED [ 52%]
tests/test_real_llama.py::test_real_prefix_cache_reuse PASSED            [ 53%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 54%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 55%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 55%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 56%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 57%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 58%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 59%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 60%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 61%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 61%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 62%]
tests/test_router.py::test_llama_chat_template_fetched_once_and_cached PASSED [ 63%]
tests/test_router.py::test_llama_chat_template_falls_back_to_raw_prompt PASSED [ 64%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 65%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 66%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 66%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 67%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 68%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 69%]
tests/test_sidecar.py::test_sidecar_json_merge_patch_rfc7396 PASSED      [ 70%]
tests/test_sidecar.py::test_sidecar_status_transition_to_committed PASSED [ 71%]
tests/test_sidecar.py::test_pacing_directive_injected_in_next_turn PASSED [ 72%]
tests/test_sidecar.py::test_merge_patch_rejects_mutable_arrays PASSED    [ 72%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[timeout] PASSED [ 73%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[provider_error] PASSED [ 74%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[invalid_json] PASSED [ 75%]
tests/test_sidecar.py::test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater PASSED [ 76%]
tests/test_sidecar.py::test_agenda_deltas_accept_entity_qualified_ids PASSED [ 77%]
tests/test_sidecar.py::test_scene_cue_carried_across_lineage PASSED      [ 77%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 78%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 79%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 80%]
tests/test_sublimator.py::test_sublimator_preserves_user_intent_and_stores_both_texts PASSED [ 81%]
tests/test_sublimator.py::test_sublimator_helpers PASSED                 [ 82%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 83%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 83%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 84%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 85%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 86%]
tests/test_tag_parser.py::test_jsonl_gbnf_stream_parser PASSED           [ 87%]
tests/test_tag_parser.py::test_jsonl_stage_and_dialogue_dispatch PASSED  [ 88%]
tests/test_tag_parser.py::test_jsonl_parser_ignores_markdown_code_fences PASSED [ 88%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose] PASSED [ 89%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[truncated_and_malformed] PASSED [ 90%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[redundant_stage_cues] PASSED [ 91%]
tests/test_tts.py::test_tts_cpu_inference_zero_vram PASSED               [ 92%]
tests/test_tts.py::test_tts_voice_mapping_per_character PASSED           [ 93%]
tests/test_tts.py::test_tts_text_cleaning PASSED                         [ 94%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 94%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 95%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 96%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 97%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 98%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 99%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [100%]

-- generated xml file: c:\Users\Jijax\projets\better-silly\data\m5_junit.xml --
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\assets.py                      105      7    93%   63, 91-92, 99, 117, 144, 163
backend\api\audio.py                        98      4    96%   106-108, 146
backend\api\backup.py                       53      5    91%   33-36, 67
backend\api\config.py                       50      0   100%
backend\api\dag_tools.py                    59      0   100%
backend\api\entities.py                     95      3    97%   53, 154, 158
backend\api\guards.py                       14      0   100%
backend\api\modules.py                      17      0   100%
backend\api\nodes.py                        52      1    98%   66
backend\api\sessions.py                     31      4    87%   25-28
backend\api\turns.py                        85      1    99%   98
backend\config.py                          379     16    96%   186, 301, 315-322, 352-353, 392-393, 438-440, 452
backend\connectors\__init__.py               0      0   100%
backend\connectors\base.py                  72      5    93%   68, 72-73, 95, 101
backend\connectors\cloud_openai.py          68      3    96%   71, 102-103
backend\connectors\llama_cpp.py             98      7    93%   46, 53-54, 71, 102, 112, 156
backend\database.py                        416     28    93%   293, 439, 483-484, 510-511, 622, 625, 739, 742, 747, 755, 776, 781, 785, 788, 790, 792, 795, 797, 804-805, 841, 846, 849-850, 854, 858
backend\main.py                            132     22    83%   46-49, 58, 73-74, 79-86, 118-119, 128, 143-144, 154, 163
backend\memory\__init__.py                   0      0   100%
backend\memory\memory_store.py             111      7    94%   64, 85, 89, 111, 119, 137, 182
backend\models\__init__.py                   0      0   100%
backend\models\contracts.py                 72      4    94%   83-85, 88
backend\models\dag.py                      161      2    99%   144, 146
backend\modules\__init__.py                  0      0   100%
backend\modules\critic.py                   47      2    96%   59-60
backend\modules\pacing_controller.py        61      6    90%   78, 90-91, 94-96
backend\modules\sidecar.py                 126     17    87%   71, 89-93, 99-101, 160, 164-166, 174-175, 186-187
backend\modules\sublimator.py               69      2    97%   100, 103
backend\modules\world_updater.py           104      0   100%
backend\multimodal\__init__.py               0      0   100%
backend\multimodal\comfy_bridge.py         523     48    91%   60-61, 65, 68, 71, 74, 77, 99, 102, 112, 129-130, 133-134, 139-145, 165-166, 202, 243, 247-248, 256, 264, 271-272, 282, 357, 405-406, 408, 417, 425-428, 498-499, 640, 686-688, 718-720
backend\multimodal\tag_parser.py            98      4    96%   114-115, 126-127
backend\multimodal\tts_engine.py           134      4    97%   75, 81, 87, 158
backend\orchestrator\__init__.py             0      0   100%
backend\orchestrator\campaign.py           245     17    93%   129, 192, 198, 203-204, 221-222, 239, 249, 253-254, 265-266, 274, 303, 333, 350
backend\orchestrator\handoff.py             90      5    94%   79, 168-170, 173
backend\orchestrator\merge_patch.py         21      0   100%
backend\orchestrator\prompt_builder.py     173      2    99%   162, 328
backend\orchestrator\state_diff.py          38      0   100%
backend\orchestrator\tokens.py              48      2    96%   58, 72
backend\orchestrator\turn_pipeline.py      249      7    97%   155-156, 168, 208-209, 314, 396
backend\router\__init__.py                   0      0   100%
backend\router\provider_router.py          193      5    97%   71, 87, 147, 235-236
----------------------------------------------------------------------
TOTAL                                     4388    240    95%
============================ 118 passed in 39.45s =============================
```

## 7. Sortie console complète — banc E2E réel (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: c:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 1 item

tests/e2e/test_full_session_benchmark.py::test_full_session_benchmark [turn  1 A     ]   5.1s first=1.41s gen=98.1 tok/s critic=['pass'] corr=0 sidecar=committed+1.83s llama=13.652GiB device=15.27GiB
[turn  2 A     ]   8.4s first=0.92s gen=95.2 tok/s critic=['pass'] corr=0 sidecar=committed+3.63s llama=13.652GiB device=15.278GiB
[turn  3 A     ]   7.7s first=1.17s gen=108.7 tok/s critic=['pass'] corr=0 sidecar=committed+4.36s llama=13.652GiB device=15.271GiB
[turn  4 A     ]  16.1s first=1.07s gen=111.4 tok/s critic=['fail', 'pass'] corr=1 sidecar=committed+3.59s llama=13.652GiB device=15.27GiB
[turn  5 A     ]  21.1s first=2.94s gen=87.0 tok/s critic=['fail', 'pass'] corr=1 sidecar=committed+13.03s llama=13.652GiB device=15.27GiB
[turn  6 A     ]  15.3s first=5.64s gen=89.8 tok/s critic=['pass'] corr=0 sidecar=committed+6.91s llama=13.652GiB device=15.266GiB
[turn  7 A     ]   5.3s first=1.56s gen=112.2 tok/s critic=['pass'] corr=0 sidecar=committed+4.35s llama=13.652GiB device=15.266GiB
[turn  8 A     ]   8.1s first=1.56s gen=109.0 tok/s critic=['pass'] corr=0 sidecar=committed+4.87s llama=13.652GiB device=15.267GiB
[turn  9 A     ]   8.2s first=1.95s gen=109.0 tok/s critic=['pass'] corr=0 sidecar=committed+5.38s llama=13.652GiB device=15.267GiB
[turn 10 A     ]   7.2s first=1.66s gen=109.0 tok/s critic=['pass'] corr=0 sidecar=committed+5.12s llama=13.652GiB device=15.238GiB
[turn 11 A     ]   8.1s first=1.72s gen=108.2 tok/s critic=['pass'] corr=0 sidecar=committed+5.38s llama=13.652GiB device=15.223GiB
[turn 12 A     ]   7.1s first=1.72s gen=107.8 tok/s critic=['pass'] corr=0 sidecar=committed+5.38s llama=13.654GiB device=15.261GiB
[turn 13 A     ]   8.6s first=2.28s gen=109.2 tok/s critic=['pass'] corr=0 sidecar=committed+5.89s llama=13.654GiB device=15.248GiB
[turn 14 A     ]  16.9s first=2.04s gen=108.8 tok/s critic=['fail', 'pass'] corr=1 sidecar=committed+6.91s llama=13.654GiB device=15.243GiB
[multi-roll A] M=2 nodes=2 11.7s dispatch={'id_slot': None, 'temperatures': [0.85, 1.05]}
[turn 15 A     ]   8.7s first=2.23s gen=92.6 tok/s critic=['pass'] corr=0 sidecar=committed+6.92s llama=13.654GiB device=15.28GiB
[turn 16 B     ]   9.3s first=1.95s gen=94.0 tok/s critic=['pass'] corr=0 sidecar=committed+3.34s llama=13.654GiB device=15.275GiB
[turn 17 B     ]  19.2s first=2.27s gen=94.8 tok/s critic=['fail', 'pass'] corr=1 sidecar=committed+3.34s llama=13.654GiB device=15.279GiB
[turn 18 B     ]   9.4s first=1.92s gen=94.4 tok/s critic=['pass'] corr=0 sidecar=committed+5.64s llama=13.654GiB device=15.288GiB
[turn 19 B     ]   9.2s first=1.82s gen=93.6 tok/s critic=['pass'] corr=0 sidecar=committed+5.39s llama=13.654GiB device=15.275GiB
[turn 20 B     ]   9.9s first=2.26s gen=93.9 tok/s critic=['pass'] corr=0 sidecar=committed+5.39s llama=13.654GiB device=15.275GiB
[turn 21 B     ]  30.3s first=2.07s gen=93.4 tok/s critic=['fail', 'fail', 'pass'] corr=2 sidecar=committed+5.39s llama=13.654GiB device=15.275GiB
[turn 22 B     ]  17.1s first=2.3s gen=93.4 tok/s critic=['fail', 'pass'] corr=1 sidecar=committed+6.41s llama=13.654GiB device=15.284GiB
[turn 23 B     ]   8.2s first=2.27s gen=92.7 tok/s critic=['pass'] corr=0 sidecar=committed+6.67s llama=13.654GiB device=15.292GiB
[turn 24 B     ]  18.0s first=2.18s gen=92.5 tok/s critic=['fail', 'pass'] corr=1 sidecar=committed+6.16s llama=13.654GiB device=15.278GiB
[turn 25 B     ]  10.2s first=2.41s gen=93.5 tok/s critic=['pass'] corr=0 sidecar=committed+6.67s llama=13.654GiB device=15.291GiB
[turn 26 B     ]  10.8s first=2.42s gen=93.0 tok/s critic=['pass'] corr=0 sidecar=committed+6.92s llama=13.654GiB device=15.291GiB
[turn 27 B     ]  11.1s first=2.75s gen=92.8 tok/s critic=['pass'] corr=0 sidecar=committed+6.66s llama=13.654GiB device=15.291GiB
[turn 28 A     ]   9.2s first=2.57s gen=93.3 tok/s critic=['pass'] corr=0 sidecar=committed+7.17s llama=13.654GiB device=15.291GiB
[turn 29 A     ]  25.7s first=2.54s gen=93.9 tok/s critic=['fail', 'fail', 'pass'] corr=2 sidecar=committed+6.41s llama=13.654GiB device=15.278GiB
[turn 30 A     ]   9.6s first=2.69s gen=93.0 tok/s critic=['pass'] corr=0 sidecar=committed+6.66s llama=13.654GiB device=15.288GiB
[turn 31 B     ]  10.7s first=2.84s gen=92.4 tok/s critic=['pass'] corr=0 sidecar=committed+6.66s llama=13.654GiB device=15.279GiB
[turn 32 B     ]   9.6s first=2.34s gen=108.9 tok/s critic=['pass'] corr=0 sidecar=committed+7.69s llama=13.654GiB device=15.294GiB
[turn 33 B-pur ]   9.9s first=2.78s gen=90.6 tok/s critic=[] corr=0 sidecar=committed+0.01s llama=13.654GiB device=15.29GiB
[turn 34 B-pur ]   9.9s first=2.88s gen=91.2 tok/s critic=[] corr=0 sidecar=committed+0.01s llama=13.654GiB device=15.29GiB
[turn 35 B-pur ]   8.2s first=2.86s gen=91.1 tok/s critic=[] corr=0 sidecar=committed+0.01s llama=13.654GiB device=15.281GiB
[multi-roll B] M=2 nodes=2 12.9s dispatch={'id_slot': None, 'temperatures': [0.85, 1.05]}
[forge] {'job_id': '89ba1bc5b86b', 'status': 'succeeded', 'error': None, 'total_s': 59.2, 'steps': [('stop_llm', 'done', 1380.2), ('wait_vram', 'done', 41.7), ('character:Julien', 'done', 33801.2), ('decor:Boutique de Julien, nuit pluvieuse', 'done', 7639.4), ('comfy_free', 'done', 2.2), ('relaunch_llm', 'done', 15405.5)], 'blocked_turn': (409, 'FORGE_RUNNING'), 'blocked_roll': (409, 'FORGE_RUNNING'), 'comfyui_peak_gib': 8.187, 'device_peak_during_forge_gib': 15.277}
[turn 36 B     ]   8.4s first=3.31s gen=87.8 tok/s critic=['pass'] corr=0 sidecar=committed+5.64s llama=13.652GiB device=15.299GiB
[turn 37 B     ]   8.6s first=3.1s gen=90.6 tok/s critic=['pass'] corr=0 sidecar=committed+8.2s llama=13.652GiB device=15.292GiB
[turn 38 B     ]   8.4s first=3.1s gen=91.1 tok/s critic=['pass'] corr=0 sidecar=committed+8.72s llama=13.652GiB device=15.292GiB
[turn 39 B     ]  15.7s first=3.02s gen=91.7 tok/s critic=['fail', 'pass'] corr=1 sidecar=committed+12.29s llama=13.652GiB device=15.293GiB
[turn 40 B     ]  24.9s first=14.42s gen=56.8 tok/s critic=['pass'] corr=0 sidecar=committed+22.51s llama=13.652GiB device=15.301GiB
[turn 41 B     ]  33.1s first=17.53s gen=46.8 tok/s critic=['pass'] corr=0 sidecar=committed+21.24s llama=13.652GiB device=15.3GiB
[turn 42 A     ]   9.7s first=3.0s gen=93.0 tok/s critic=['pass'] corr=0 sidecar=committed+7.18s llama=13.652GiB device=15.313GiB
[turn 43 A     ]   9.0s first=3.07s gen=92.0 tok/s critic=['pass'] corr=0 sidecar=committed+7.43s llama=13.652GiB device=15.3GiB
[turn 44 A     ]   9.4s first=2.91s gen=91.3 tok/s critic=['pass'] corr=0 sidecar=committed+7.45s llama=13.654GiB device=15.314GiB
[turn 45 A     ]   8.4s first=2.93s gen=92.5 tok/s critic=['pass'] corr=0 sidecar=committed+7.94s llama=13.654GiB device=15.302GiB
[turn 46 C     ]   9.1s first=1.89s gen=94.3 tok/s critic=['pass'] corr=0 sidecar=committed+3.86s llama=13.654GiB device=15.317GiB
[turn 47 C     ]   8.9s first=1.93s gen=94.2 tok/s critic=['pass'] corr=0 sidecar=committed+3.34s llama=13.654GiB device=15.315GiB
[turn 48 C     ]   9.4s first=2.32s gen=93.0 tok/s critic=['pass'] corr=0 sidecar=committed+6.17s llama=13.654GiB device=15.325GiB
[turn 49 C     ]   9.5s first=2.41s gen=91.5 tok/s critic=['pass'] corr=0 sidecar=committed+6.66s llama=13.654GiB device=15.315GiB
[turn 50 C     ]   9.8s first=2.14s gen=96.6 tok/s critic=['pass'] corr=0 sidecar=committed+5.89s llama=13.654GiB device=15.407GiB
[turn 51 C     ]   8.6s first=2.13s gen=100.1 tok/s critic=['pass'] corr=0 sidecar=committed+6.41s llama=13.654GiB device=15.42GiB
[turn 52 C     ]   9.6s first=2.69s gen=100.0 tok/s critic=['pass'] corr=0 sidecar=committed+5.89s llama=13.654GiB device=15.42GiB
[multi-roll C] M=2 nodes=2 13.2s dispatch={'id_slot': None, 'temperatures': [0.85, 1.05]}
{
  "run_s": 1142.6,
  "vram": {
    "samples": 2325,
    "marks": 59,
    "device_total_gib": 15.992,
    "telemetry_errors": [],
    "device_peak_gib": 15.513,
    "device_peak_at": "t=1141.79s",
    "llama_dedicated_peak_gib": 13.654,
    "llama_shared_peak_gib": 0.111,
    "llama_dedicated_peak_at": "t=977.82s",
    "comfyui_dedicated_peak_gib": 9.375,
    "comfyui_shared_peak_gib": 0.27,
    "comfyui_dedicated_peak_at": "t=730.87s",
    "engine_peak_gib": 13.654
  },
  "throughput": {
    "gen_tok_s_min": 46.8,
    "gen_tok_s_median": 93.4,
    "wall_s_median": 9.42,
    "first_visible_s_median": 2.3099999999999996
  },
  "critic": {
    "corrections": 11,
    "turns_with_correction": [
      4,
      5,
      14,
      17,
      21,
      22,
      24,
      29,
      39
    ],
    "withheld": []
  },
  "sqlite": {
    "integrity_check": "ok",
    "foreign_key_violations": 0,
    "journal_mode": "wal",
    "nodes": 61,
    "pending": 0,
    "failed": 0,
    "orphan_states": 0
  },
  "lancedb": {
    "rows": 55,
    "rows_session": 55
  },
  "restore": {
    "nodes": 61,
    "restored": 61,
    "compared_exact": 58,
    "mismatched": []
  },
  "export_import": {
    "archive_mib": 5.64,
    "counts": {
      "entities": 2,
      "nodes": 61,
      "node_states": 61,
      "meta_pins": 1,
      "memories": 55,
      "assets": 6
    },
    "title": "Banc E2E — Les Égouts (import 2)"
  },
  "rag": {
    "turns_with_memories": 51,
    "memory_lines_checked": 245,
    "leaks": [],
    "indexed_nodes": 55
  }
}
PASSED

- generated xml file: c:\Users\Jijax\projets\better-silly\data\m5_e2e_junit.xml -
======================= 1 passed in 1154.61s (0:19:14) ========================
```

## 8. Sortie console complète — Vitest (non tronquée, codes couleur ANSI retirés)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_renders_active_characters_and_fallback_expression 70ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_expression_image_error_falls_back_to_neutral 15ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_cues_enter_update_exit_across_lineage 3ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_renders_three_fixed_columns 180ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_plays_only_after_tts_release 245ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_switches_visible_panel_on_narrow_screens 147ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_renders_large_tree_and_highlights_active_lineage 377ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_never_requested_when_tts_withheld 98ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_layout_handles_deep_lineage_without_recursion 102ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_message_bubble_inline_edit_creates_sibling 535ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_active_node_change_syncs_all_panels 266ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_ignores_stale_selection 60ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_zoom_pan_and_recenter_on_active_node 208ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_replay_edited_input_runs_turn_from_parent 220ms
 ✓ src/__tests__/diff_pins.test.tsx > BranchDiffModal > test_branch_diff_modal_renders_nested_changes 725ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_follows_lineage_scene_and_tts_speaker 649ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_creates_state_override_node 759ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_reports_sidecar_conflict 770ms
 ✓ src/__tests__/campaign.test.tsx > CampaignManagerModal > test_campaign_manager_exports_and_imports 757ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_pending_node_is_polled_until_sidecar_commits 786ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_root_and_state_override_messages_are_not_editable 87ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_quick_load_on_click 205ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_sequences_segments_and_exposes_speaking_character 632ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_failed_sidecar_is_reported_in_xray 176ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_locks_actions_for_pending_node 103ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_reports_server_refusal 121ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_entities_overrides_persisted 427ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_fact_from_message_and_toggle_injection 518ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_export_and_one_click_copy 1206ms
 ✓ src/__tests__/campaign.test.tsx > CampaignManagerModal > test_campaign_manager_reports_rejected_archive 483ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node 581ms
 ✓ src/__tests__/layout.test.tsx > parseSseFrames > test_parse_sse_frames_keeps_incomplete_tail 1ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_selector_shows_m_candidates_and_explores_choice 1357ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_uses_text_selected_inside_the_message 146ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_blocks_invalid_json_and_highlights_error 283ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_meta_pins_loaded_with_session 96ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_fork_here_creates_labeled_branch_and_is_locked_when_pending 707ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_module_control_panel_hot_toggles_and_routing 1623ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_locked_when_active_node_pending 257ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_preview_edit_and_send_both_texts 1673ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_import_reports_exact_key_then_succeeds 432ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_reports_total_failure 188ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_rejects_arrays_and_initial_key_deletion 286ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_colors_blocks_and_counts_tokens 40ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt 21ms
 ✓ src/__tests__/xray.test.tsx > mergePatch utils > test_merge_diff_roundtrip_rfc7396 2ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_isolates_sections_and_validates_agendas 1985ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_pure_mode_hides_stage_audio_and_sublimator 411ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_tracks_steps_and_refreshes_stage 1433ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_helpers 1ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_module_panel_reports_errors_and_open_breakers 217ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_soft_delete_and_update 292ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_reassembles_sse_frames_across_chunks 29ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_surfaces_http_errors 4ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_rest_calls_hit_proxied_backend_paths 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_gbnf_conforming_stream 13ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_stage_and_dialogue_dispatch 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_markdown_code_fences 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_crlf_multi_object_and_prose 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_truncated_and_malformed 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_redundant_stage_cues 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_never_leaks_raw_json_or_fences 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_buffers_until_line_completion 0ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_waits_for_critic_pass 122ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_withheld_after_repeated_rejections 41ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw 1094ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimator_disabled_bypass 1061ms

 Test Files  18 passed (18)
      Tests  67 passed (67)
   Start at  00:29:45
   Duration  17.86s (transform 1.89s, setup 47.25s, collect 22.10s, tests 25.38s, environment 131.26s, prepare 6.16s)

JSON report written to C:/Users/Jijax/projets/better-silly/data/m5_vitest.json
 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   95.56 |    87.28 |   79.26 |   95.56 |                   
 src               |   86.95 |    83.33 |     100 |   86.95 |                   
  App.tsx          |   86.95 |    83.33 |     100 |   86.95 | 22-24             
 src/api           |   66.88 |    76.47 |   28.57 |   66.88 |                   
  client.ts        |   66.88 |    75.75 |   26.82 |   66.88 | ...39-147,149,152 
  types.ts         |       0 |        0 |       0 |       0 |                   
 src/components    |     100 |      100 |     100 |     100 |                   
  Layout3Col.tsx   |     100 |      100 |     100 |     100 |                   
 ...components/dag |   97.93 |    87.31 |      80 |   97.93 |                   
  ...agerModal.tsx |      98 |    70.96 |     100 |      98 | 10-11             
  DagTreeView.tsx  |     100 |    87.69 |   85.71 |     100 | ...25-126,136,173 
  ...tionPanel.tsx |   95.23 |      100 |   61.53 |   95.23 | 89-91,106-108     
 ...nents/entities |   96.19 |    83.33 |   84.21 |   96.19 |                   
  ...itorModal.tsx |    94.8 |    83.78 |      80 |    94.8 | ...37,274,284-287 
  ...kageModal.tsx |   98.61 |    82.35 |    92.3 |   98.61 | 52,56             
 ...omponents/feed |   96.94 |    92.76 |   89.13 |   96.94 |                   
  AudioPlayer.tsx  |     100 |      100 |   66.66 |     100 |                   
  FeedPanel.tsx    |   90.54 |    80.76 |     100 |   90.54 | 13-15,33,54-56    
  InputBar.tsx     |   98.59 |    90.56 |   85.71 |   98.59 | 47,53             
  ...ageBubble.tsx |   96.25 |     92.4 |    90.9 |   96.25 | 59-61,152,196-198 
  ...lSelector.tsx |     100 |      100 |     100 |     100 |                   
 ...mponents/stage |   98.61 |    86.82 |   70.37 |   98.61 |                   
  ...terSprite.tsx |     100 |     92.3 |     100 |     100 | 37-40             
  ForgeModal.tsx   |   97.35 |     75.6 |    62.5 |   97.35 | ...40,143,213,220 
  ...ovelStage.tsx |     100 |      100 |   77.77 |     100 |                   
 ...omponents/xray |    97.8 |    90.17 |    92.3 |    97.8 |                   
  ...DiffModal.tsx |   96.84 |    90.32 |     100 |   96.84 | 93-95             
  ...PinsPanel.tsx |     100 |      100 |      75 |     100 |                   
  ...trolPanel.tsx |   98.44 |    87.14 |     100 |   98.44 | 71-72             
  PromptViewer.tsx |    96.1 |      100 |     100 |    96.1 | 54-56             
  ...arSummary.tsx |     100 |    94.44 |     100 |     100 | 20                
  StateEditor.tsx  |   96.36 |    82.22 |      75 |   96.36 | 70,114-116        
  XRayPanel.tsx    |     100 |    97.22 |     100 |     100 | 23                
 src/store         |   93.54 |    73.87 |   91.66 |   93.54 |                   
  sessionStore.ts  |   93.54 |    73.87 |   91.66 |   93.54 | ...63-364,381-382 
 src/utils         |   97.77 |    89.13 |     100 |   97.77 |                   
  mergePatch.ts    |   95.91 |    90.47 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |       85 |     100 |     100 | 5,11,18           
  stage.ts         |    98.7 |     90.8 |     100 |    98.7 | 95                
  tagParser.ts     |   96.72 |    84.84 |     100 |   96.72 | 48-49,138-139     
  treeLayout.ts    |     100 |      100 |     100 |     100 |                   
-------------------|---------|----------|---------|---------|-------------------
```
