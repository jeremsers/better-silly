# TEST REPORT — Jalon M4 · v0.5.0-rc

*Multimodalité : flux JSONL scénique, TTS CPU, Stage Visual Novel & Asset Factory « Pause & Forge »*

| Champ | Valeur |
|---|---|
| Date d'exécution | pytest : 2026-11-15T19:02:29+01:00 · Vitest : 2026-11-15T18:53:53+01:00 |
| Version du jalon | `v0.5.0-rc` (`backend.__version__`, `pyproject.toml` 0.5.0rc0, `frontend/package.json`) |
| Spécification | `tech_specs/specs_v1.6.1.md` (v1.6.1 — Clean Baseline, amendements Gate M0 → M3) |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · NVIDIA RTX 4070 Ti SUPER (16 Go) |
| Services réels pendant la campagne | llama-server b12032 (CUDA 12.4) · gemma-4-26B-A4B-it IQ4_NL · `--parallel 2 --ctx-size 24576` KV q8_0 `--swa-full` · Kokoro-82M ONNX (CPU) · ComfyUI 0.45 (non sollicité par pytest) |
| Outils | pytest 9.2.0 · pytest-asyncio 1.5.0 · pytest-cov 7.1.0 · Vitest 3.2.7 (jsdom 26) · @vitest/coverage-v8 3.2.7 |
| Résultat backend | **111 passed in 37.05s** (dont 3 tests llama-server réel, 1 test Kokoro réel, 1 test bge-m3 réel, 2 tests de sous-processus réels) |
| Résultat frontend | **62 passed (62)** |
| Total | **173 tests — 173 PASS, 0 FAIL, 0 SKIP** |
| Couverture backend (`backend/`) | **95%** (lignes) |
| Couverture frontend (`frontend/src/`) | **95.65 %** lignes · 87.51 % branches · 78.49 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt) — llama-server réel à l'écoute sur 127.0.0.1:8080
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest -v -p no:cacheprovider --cov=backend --cov-report=term-missing --junitxml=data/m4_junit.xml

# Frontend (dossier frontend/)
npx vitest run --coverage --reporter=verbose --reporter=json --outputFile.json=../data/m4_vitest.json
```

## 1. Tests exigés par la Definition of Done M4 (8 tests nommés, 8 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_jsonl_gbnf_stream_parser` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 2 | `test_jsonl_parser_ignores_markdown_code_fences` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 3 | `test_jsonl_stage_and_dialogue_dispatch` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 4 | `test_tts_cpu_inference_zero_vram` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 1.921 |
| 5 | `test_tts_voice_mapping_per_character` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 0.237 |
| 6 | `test_stage_renders_active_characters_and_fallback_expression` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.070 |
| 7 | `test_pause_and_forge_returns_409_when_sidecar_pending` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.094 |
| 8 | `test_process_lifecycle_manager_sigterm_and_relaunch` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 2.442 |

> MM-03 est une DoD Vitest ; MM-04 combine un vrai sous-processus asyncio (faux llama-server HTTP lancé, arrêté par TerminateProcess, relancé) et l'API `/system/pause-and-forge`. Les essais en environnement réel (gemma-4, Kokoro, ComfyUI) sont consignés en section 4.

## 2. Tests complémentaires M4 (32 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_lifecycle_adopts_external_llama_server` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.506 |
| 2 | `test_pause_and_forge_end_to_end_with_fake_comfyui` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 1.320 |
| 3 | `test_sprite_layers_cutout_and_regions` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.485 |
| 4 | `test_real_gbnf_grammars_compile_and_constrain` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 8.260 |
| 5 | `test_jsonl_gbnf_stream_parser_real_llama` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 3.163 |
| 6 | `test_real_prefix_cache_reuse` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 0.533 |
| 7 | `test_llama_chat_template_fetched_once_and_cached` | MM-01 (template de chat) | `tests/test_router.py` | pytest | ✅ PASS | 0.030 |
| 8 | `test_llama_chat_template_falls_back_to_raw_prompt` | MM-01 (template de chat) | `tests/test_router.py` | pytest | ✅ PASS | 0.029 |
| 9 | `test_agenda_deltas_accept_entity_qualified_ids` | MOD-E1 (correctif révélé par le LLM réel) | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.001 |
| 10 | `test_scene_cue_carried_across_lineage` | MM-03 (décor) / MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.324 |
| 11 | `test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 12 | `test_jsonl_parser_reference_edge_cases[truncated_and_malformed]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 13 | `test_jsonl_parser_reference_edge_cases[redundant_stage_cues]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 14 | `test_tts_text_cleaning` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 0.001 |
| 15 | `test_audio_plays_only_after_tts_release` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.222 |
| 16 | `test_audio_never_requested_when_tts_withheld` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.118 |
| 17 | `test_audio_sequences_segments_and_exposes_speaking_character` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.528 |
| 18 | `test_audio_reports_server_refusal` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.162 |
| 19 | `test_forge_modal_reports_sidecar_conflict` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.716 |
| 20 | `test_forge_modal_tracks_steps_and_refreshes_stage` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 1.418 |
| 21 | `test_forge_helpers` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.001 |
| 22 | `test_stage_expression_image_error_falls_back_to_neutral` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.018 |
| 23 | `test_stage_cues_enter_update_exit_across_lineage` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.003 |
| 24 | `test_stage_follows_lineage_scene_and_tts_speaker` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.624 |
| 25 | `test_tag_parser_reference_case_gbnf_conforming_stream` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.015 |
| 26 | `test_tag_parser_reference_case_stage_and_dialogue_dispatch` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 27 | `test_tag_parser_reference_case_markdown_code_fences` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 28 | `test_tag_parser_reference_case_crlf_multi_object_and_prose` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 29 | `test_tag_parser_reference_case_truncated_and_malformed` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 30 | `test_tag_parser_reference_case_redundant_stage_cues` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 31 | `test_tag_parser_never_leaks_raw_json_or_fences` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.003 |
| 32 | `test_tag_parser_buffers_until_line_completion` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |

## 3. Non-régression M0 → M3 (133 exécutions)

| # | Test | Ticket d'origine | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_config_load_valid` | CORE-02 | `tests/test_config.py` | pytest | ✅ PASS | 0.105 |
| 2 | `test_config_hot_reload` | CORE-02 | `tests/test_config.py` | pytest | ✅ PASS | 0.093 |
| 3 | `test_config_watcher_detects_file_change` | CORE-02 | `tests/test_config.py` | pytest | ✅ PASS | 0.032 |
| 4 | `test_config_invalid_json_fallback` | CORE-02 | `tests/test_config.py` | pytest | ✅ PASS | 0.107 |
| 5 | `test_config_missing_file_fallback` | CORE-02 | `tests/test_config.py` | pytest | ✅ PASS | 0.089 |
| 6 | `test_config_schema_invalid_fallback` | CORE-02 | `tests/test_config.py` | pytest | ✅ PASS | 0.090 |
| 7 | `test_config_startup_fails_fast_on_invalid_matrix` | CORE-02 | `tests/test_config.py` | pytest | ✅ PASS | 0.020 |
| 8 | `test_critic_optimistic_stream_interruption` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.159 |
| 9 | `test_tts_holds_until_critic_pass` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.460 |
| 10 | `test_rejected_draft_saved_in_xray` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.182 |
| 11 | `test_critic_grammar_enforces_categorized_violations` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.001 |
| 12 | `test_sqlite_runs_in_wal_mode` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.025 |
| 13 | `test_dag_linear_ancestors` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.079 |
| 14 | `test_node_states_decoupled_commit` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.056 |
| 15 | `test_sidecar_failure_clones_parent_state` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.051 |
| 16 | `test_root_node_uniqueness_constraint` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.050 |
| 17 | `test_missing_parent_raises_integrity_error_mapped_to_404` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.138 |
| 18 | `test_node_type_invariants_enforced_in_sql` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.043 |
| 19 | `test_session_creation_bootstraps_committed_root_node` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.079 |
| 20 | `test_session_bootstrap_is_atomic` | CORE-01 / DAG | `tests/test_dag.py` | pytest | ✅ PASS | 0.021 |
| 21 | `test_json_diff_detects_nested_changes` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.468 |
| 22 | `test_meta_pin_injected_across_branches` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.325 |
| 23 | `test_lightweight_tree_projection` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.139 |
| 24 | `test_actions_locked_when_sidecar_pending` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.208 |
| 25 | `test_entity_crud_and_agenda_validation` | MOD-A1 | `tests/test_entities.py` | pytest | ✅ PASS | 0.325 |
| 26 | `test_inline_edit_creates_sibling` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.323 |
| 27 | `test_prevent_duplicate_root_node` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.147 |
| 28 | `test_fork_creates_labeled_branch_anchor` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.219 |
| 29 | `test_handoff_export_contains_schema` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.113 |
| 30 | `test_handoff_import_strips_markdown_and_validates` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.169 |
| 31 | `test_lancedb_cpu_embedding_zero_vram` | CORE-03 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.140 |
| 32 | `test_rag_strict_branch_isolation` | CORE-03 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.233 |
| 33 | `test_rag_empty_lineage_short_circuits` | CORE-03 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.038 |
| 34 | `test_real_bge_m3_cpu_embedding` | CORE-03 | `tests/test_memory_store.py` | pytest | ✅ PASS | 2.203 |
| 35 | `test_rag_filter_escapes_quotes` | CORE-03 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.040 |
| 36 | `test_multi_roll_creates_m_sibling_nodes` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.587 |
| 37 | `test_multi_roll_omits_fixed_slot_for_parallel_dispatch` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.225 |
| 38 | `test_multi_roll_defaults_to_three_on_cloud` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.181 |
| 39 | `test_multi_roll_locks` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.120 |
| 40 | `test_prefix_cache_header_consistency` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.149 |
| 41 | `test_role_directive_placement_at_tail` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.153 |
| 42 | `test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.127 |
| 43 | `test_budget_evicts_only_oldest_history` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.126 |
| 44 | `test_oversized_tail_tightens_history_with_warning` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.118 |
| 45 | `test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.126 |
| 46 | `test_overrides_are_merged_into_effective_world_state` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.115 |
| 47 | `test_llama_server_token_counter_exact_cached_and_fallback` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.009 |
| 48 | `test_token_counter_circuit_breaker_skips_unreachable_server` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.007 |
| 49 | `test_router_local_slot_and_gbnf` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.027 |
| 50 | `test_router_omits_id_slot_when_slot_is_null` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.021 |
| 51 | `test_router_automatic_fallback_on_timeout` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.022 |
| 52 | `test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX]` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 53 | `test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED]` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 54 | `test_router_fallback_on_invalid_gbnf` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.033 |
| 55 | `test_router_null_fallback_returns_error_envelope` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.025 |
| 56 | `test_router_unknown_and_non_llm_modules` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.022 |
| 57 | `test_envelope_metrics_capture` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.064 |
| 58 | `test_cloud_injects_jsonl_directive_at_tail` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.022 |
| 59 | `test_cloud_missing_api_key_falls_back` | CORE-02 | `tests/test_router.py` | pytest | ✅ PASS | 0.023 |
| 60 | `test_stream_local_yields_deltas_then_envelope` | ORCH-02 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.022 |
| 61 | `test_stream_falls_back_before_first_chunk` | ORCH-02 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.024 |
| 62 | `test_stream_interruption_midway_does_not_fall_back` | ORCH-02 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.025 |
| 63 | `test_stream_consumer_close_releases_upstream` | ORCH-02 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.022 |
| 64 | `test_stream_null_fallback_error_envelope` | ORCH-02 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.022 |
| 65 | `test_stream_cloud_primary_injects_jsonl_directive` | ORCH-02 (streaming) | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.023 |
| 66 | `test_sidecar_json_merge_patch_rfc7396` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.183 |
| 67 | `test_sidecar_status_transition_to_committed` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.296 |
| 68 | `test_pacing_directive_injected_in_next_turn` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.223 |
| 69 | `test_merge_patch_rejects_mutable_arrays` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.176 |
| 70 | `test_sidecar_failed_clones_parent_state_in_node_states[timeout]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.743 |
| 71 | `test_sidecar_failed_clones_parent_state_in_node_states[provider_error]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.206 |
| 72 | `test_sidecar_failed_clones_parent_state_in_node_states[invalid_json]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.214 |
| 73 | `test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.275 |
| 74 | `test_state_override_endpoint_persists_entities_overrides` | UI-02 / DAG-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.137 |
| 75 | `test_state_override_validation` | UI-02 / DAG-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.134 |
| 76 | `test_apply_merge_patch_rfc7396` | UI-02 / DAG-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.001 |
| 77 | `test_sublimator_preserves_user_intent_and_stores_both_texts` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.415 |
| 78 | `test_sublimator_helpers` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.001 |
| 79 | `test_parser_output_is_independent_of_chunking` | ORCH-02 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 80 | `test_parser_emits_nothing_before_line_completion` | ORCH-02 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 81 | `test_parser_salvages_or_drops_malformed_lines` | ORCH-02 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 82 | `test_unknown_objects_without_text_are_dropped` | ORCH-02 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 83 | `test_render_plain_text` | ORCH-02 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 84 | `test_optimistic_streaming_with_critic_retry` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.171 |
| 85 | `test_npc_initiative_null_input` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.162 |
| 86 | `test_sse_emits_typed_events_without_raw_json_leaks` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.176 |
| 87 | `test_empty_response_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.122 |
| 88 | `test_client_disconnect_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.090 |
| 89 | `test_turn_concurrency_and_state_guards` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.118 |
| 90 | `test_critic_unavailable_or_exhausted_keeps_last_draft` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.376 |
| 91 | `test_execute_turn_reassembles_sse_frames_across_chunks` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.029 |
| 92 | `test_execute_turn_surfaces_http_errors` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.004 |
| 93 | `test_rest_calls_hit_proxied_backend_paths` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.001 |
| 94 | `test_live_turn_tts_waits_for_critic_pass` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.243 |
| 95 | `test_live_turn_tts_withheld_after_repeated_rejections` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.076 |
| 96 | `test_dag_tree_renders_large_tree_and_highlights_active_lineage` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.341 |
| 97 | `test_dag_tree_layout_handles_deep_lineage_without_recursion` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.091 |
| 98 | `test_dag_tree_zoom_pan_and_recenter_on_active_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.189 |
| 99 | `test_dag_tree_quick_load_on_click` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.185 |
| 100 | `test_dag_tree_locks_actions_for_pending_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.121 |
| 101 | `test_branch_diff_modal_renders_nested_changes` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.712 |
| 102 | `test_pin_fact_from_message_and_toggle_injection` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.434 |
| 103 | `test_pin_uses_text_selected_inside_the_message` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.108 |
| 104 | `test_meta_pins_loaded_with_session` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.066 |
| 105 | `test_entity_editor_isolates_sections_and_validates_agendas` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 1.777 |
| 106 | `test_entity_editor_soft_delete_and_update` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 0.266 |
| 107 | `test_message_bubble_inline_edit_creates_sibling` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.592 |
| 108 | `test_replay_edited_input_runs_turn_from_parent` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.213 |
| 109 | `test_root_and_state_override_messages_are_not_editable` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.088 |
| 110 | `test_fork_here_creates_labeled_branch_and_is_locked_when_pending` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.524 |
| 111 | `test_prompt_package_export_and_one_click_copy` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 1.085 |
| 112 | `test_prompt_package_import_reports_exact_key_then_succeeds` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 0.347 |
| 113 | `test_layout3col_renders_three_fixed_columns` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.164 |
| 114 | `test_layout3col_switches_visible_panel_on_narrow_screens` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.122 |
| 115 | `test_store_active_node_change_syncs_all_panels` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.237 |
| 116 | `test_store_ignores_stale_selection` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.046 |
| 117 | `test_submit_turn_streams_live_events_then_selects_committed_node` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.520 |
| 118 | `test_parse_sse_frames_keeps_incomplete_tail` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.001 |
| 119 | `test_multi_roll_selector_shows_m_candidates_and_explores_choice` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 1.261 |
| 120 | `test_multi_roll_locked_when_active_node_pending` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.166 |
| 121 | `test_multi_roll_reports_total_failure` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.139 |
| 122 | `test_pending_node_is_polled_until_sidecar_commits` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.748 |
| 123 | `test_failed_sidecar_is_reported_in_xray` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.207 |
| 124 | `test_input_bar_sublimation_preview_edit_and_send_both_texts` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.469 |
| 125 | `test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.020 |
| 126 | `test_input_bar_sublimator_disabled_bypass` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.065 |
| 127 | `test_state_editor_creates_state_override_node` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.659 |
| 128 | `test_entities_overrides_persisted` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.414 |
| 129 | `test_state_editor_blocks_invalid_json_and_highlights_error` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.229 |
| 130 | `test_state_editor_rejects_arrays_and_initial_key_deletion` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.182 |
| 131 | `test_prompt_viewer_colors_blocks_and_counts_tokens` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.021 |
| 132 | `test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.011 |
| 133 | `test_merge_diff_roundtrip_rfc7396` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.001 |

## 4. Essais en environnement réel (hors pytest/Vitest)

Matériel : RTX 4070 Ti SUPER 16 Go · 32 Go RAM. Services : llama-server b12032 CUDA 12.4 (gemma-4-26B-A4B-it IQ4_NL,
`--parallel 2 --ctx-size 24576`, KV q8_0), Kokoro-82M ONNX (CPU), ComfyUI 0.45 (`animagine-xl-3.1`). Journaux bruts :
`data/real_forge_run1.log` … `data/real_forge_run7.log` (non versionnés).

### 4.1 MM-01 — Flux JSONL sous GBNF (llama-server réel)

| Mesure | Résultat |
|---|---|
| Compilation des 4 grammaires par llama.cpp | ✅ (après correctif : corps de règles multi-lignes entre parenthèses) |
| Sortie Narrateur sous `narrative_jsonl.gbnf` | 100 % des lignes JSON valides, `malformed = []`, 3 à 8 lignes par tour |
| `test_real_*` (3 tests) | 6 exécutions consécutives sur 6 vertes (configuration recommandée) |
| Premier événement visible (tour à chaud) | 0,9 – 1,2 s ; tour complet 5,5 – 9,7 s ; Sidecar +2,3 – 3,3 s |

### 4.2 MM-02 — TTS Kokoro CPU, rendu à la demande

| Mesure | Avant (synthèse du nœud entier) | Après (plan + 1er segment, suivant préchargé) |
|---|---|---|
| Attente avant la première lecture | 15,1 s (7 segments, 48,8 s d'audio) | **1,94 s** |
| Rendu d'un segment suivant | — | 1,2 – 2,2 s pour 4 – 8 s d'audio (toujours en avance sur la lecture) |
| VRAM utilisée par le TTS | 0 Mo (session onnxruntime `CPUExecutionProvider` uniquement, vérifié par NVML dans `test_tts_cpu_inference_zero_vram`) | idem |

### 4.3 MM-04 — Pause & Forge réel (7 essais)

| Essai | Configuration | Résultat | Enseignement |
|---|---|---|---|
| 1 | `--swa-full`, seuil 1,5 × 10⁹ o | ❌ `VRAM_NOT_RELEASED` (1,506 × 10⁹ o) | Plancher VRAM du bureau Windows ≈ 1,4 Gio : seuil lu en Gio. **Bug trouvé** : statut final publié avant la relance du LLM (409 au tour suivant) → corrigé + test de non-régression |
| 2 – 3 | `--swa-full`, seuil 1,5 Gio | ✅ 103 s | Détourage sur fond blanc insuffisant (taches entre mèches, chemise rognée) → chroma-key + matte doux |
| — | `--swa-full` après relance | ⚠️ tours de 51 à 93 s | **VRAM saturée (15,9/16,4 Gio)** : préremplissage ≈ 160 tok/s, génération 18 – 29 tok/s |
| — | **défaut (sans `--swa-full`)** | ✅ | Préremplissage **4 200 – 4 500 tok/s**, génération **≈ 105 tok/s** : `--swa-full` faisait déborder en mémoire partagée |
| 4 | défaut, seuil 1,5 Gio | ❌ `VRAM_NOT_RELEASED` (1,501 Gio) — garde correcte : aucune génération, `/free` + relance en 6,7 s, tour suivant 0,89 s | Plancher du bureau variable (1,15 – 1,50 Gio) |
| 5 – 7 | défaut, `FORGE_VRAM_THRESHOLD_GB=2.0` (`.env` local) | ✅ 100,5 – 102,1 s | Configuration retenue |

Déroulé de l'essai 7 (configuration retenue) :

| Étape | Durée | Détail |
|---|---|---|
| `stop_llm` | 1,0 s | TerminateProcess du llama-server adopté (pid trouvé par son port), code 15 |
| `wait_vram` | 0,04 s | 1,49 Gio au premier échantillon (< 2,0 Gio) |
| `character:Julien` | 77,7 s | buste txt2img + 7 calques d'expression (inpainting tête) + 1 tenue (inpainting corps), graine verrouillée |
| `decor:Boutique de Julien, crépuscule` | 8,1 s | txt2img paysage 1216×832 |
| `comfy_free` | 0,0 s | `POST /free` (`unload_models`, `free_memory`) |
| `relaunch_llm` | 14,7 s | relance + `/health` 200, template de chat oublié (`reset_template`) |
| **Total** | **102,1 s** | tour pendant la forge : **409 `FORGE_RUNNING`** ; tour après relance : 1er événement 1,00 s, total 5,8 s |

VRAM pendant la forge : max 15,14 Gio (SDXL + VAE), min 1,49 Gio. Planche contact des calques générés (base + tenue +
expression superposés sur damier, et composition sur décor flouté) : `forge_contact_sheet.jpg`.


## 5. Sortie console complète — pytest (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: c:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 111 items

tests/test_config.py::test_config_load_valid PASSED                      [  0%]
tests/test_config.py::test_config_hot_reload PASSED                      [  1%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [  2%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [  3%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [  4%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [  5%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [  6%]
tests/test_critic.py::test_critic_optimistic_stream_interruption PASSED  [  7%]
tests/test_critic.py::test_tts_holds_until_critic_pass PASSED            [  8%]
tests/test_critic.py::test_rejected_draft_saved_in_xray PASSED           [  9%]
tests/test_critic.py::test_critic_grammar_enforces_categorized_violations PASSED [  9%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 10%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 11%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 12%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 13%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 14%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 15%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 16%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 17%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 18%]
tests/test_dag_tools.py::test_json_diff_detects_nested_changes PASSED    [ 18%]
tests/test_dag_tools.py::test_meta_pin_injected_across_branches PASSED   [ 19%]
tests/test_dag_tree.py::test_lightweight_tree_projection PASSED          [ 20%]
tests/test_dag_tree.py::test_actions_locked_when_sidecar_pending PASSED  [ 21%]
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
tests/test_multi_roll.py::test_multi_roll_creates_m_sibling_nodes PASSED [ 32%]
tests/test_multi_roll.py::test_multi_roll_omits_fixed_slot_for_parallel_dispatch PASSED [ 33%]
tests/test_multi_roll.py::test_multi_roll_defaults_to_three_on_cloud PASSED [ 34%]
tests/test_multi_roll.py::test_multi_roll_locks PASSED                   [ 35%]
tests/test_pause_and_forge.py::test_process_lifecycle_manager_sigterm_and_relaunch PASSED [ 36%]
tests/test_pause_and_forge.py::test_lifecycle_adopts_external_llama_server PASSED [ 36%]
tests/test_pause_and_forge.py::test_pause_and_forge_returns_409_when_sidecar_pending PASSED [ 37%]
tests/test_pause_and_forge.py::test_pause_and_forge_end_to_end_with_fake_comfyui PASSED [ 38%]
tests/test_pause_and_forge.py::test_sprite_layers_cutout_and_regions PASSED [ 39%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 40%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 41%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 42%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 43%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 44%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 45%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 45%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 46%]
tests/test_prompt_builder.py::test_token_counter_circuit_breaker_skips_unreachable_server PASSED [ 47%]
tests/test_real_llama.py::test_real_gbnf_grammars_compile_and_constrain PASSED [ 48%]
tests/test_real_llama.py::test_jsonl_gbnf_stream_parser_real_llama PASSED [ 49%]
tests/test_real_llama.py::test_real_prefix_cache_reuse PASSED            [ 50%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 51%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 52%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 53%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 54%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 54%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 55%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 56%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 57%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 58%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 59%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 60%]
tests/test_router.py::test_llama_chat_template_fetched_once_and_cached PASSED [ 61%]
tests/test_router.py::test_llama_chat_template_falls_back_to_raw_prompt PASSED [ 62%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 63%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 63%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 64%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 65%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 66%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 67%]
tests/test_sidecar.py::test_sidecar_json_merge_patch_rfc7396 PASSED      [ 68%]
tests/test_sidecar.py::test_sidecar_status_transition_to_committed PASSED [ 69%]
tests/test_sidecar.py::test_pacing_directive_injected_in_next_turn PASSED [ 70%]
tests/test_sidecar.py::test_merge_patch_rejects_mutable_arrays PASSED    [ 71%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[timeout] PASSED [ 72%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[provider_error] PASSED [ 72%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[invalid_json] PASSED [ 73%]
tests/test_sidecar.py::test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater PASSED [ 74%]
tests/test_sidecar.py::test_agenda_deltas_accept_entity_qualified_ids PASSED [ 75%]
tests/test_sidecar.py::test_scene_cue_carried_across_lineage PASSED      [ 76%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 77%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 78%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 79%]
tests/test_sublimator.py::test_sublimator_preserves_user_intent_and_stores_both_texts PASSED [ 80%]
tests/test_sublimator.py::test_sublimator_helpers PASSED                 [ 81%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 81%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 82%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 83%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 84%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 85%]
tests/test_tag_parser.py::test_jsonl_gbnf_stream_parser PASSED           [ 86%]
tests/test_tag_parser.py::test_jsonl_stage_and_dialogue_dispatch PASSED  [ 87%]
tests/test_tag_parser.py::test_jsonl_parser_ignores_markdown_code_fences PASSED [ 88%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose] PASSED [ 89%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[truncated_and_malformed] PASSED [ 90%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[redundant_stage_cues] PASSED [ 90%]
tests/test_tts.py::test_tts_cpu_inference_zero_vram PASSED               [ 91%]
tests/test_tts.py::test_tts_voice_mapping_per_character PASSED           [ 92%]
tests/test_tts.py::test_tts_text_cleaning PASSED                         [ 93%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 94%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 95%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 96%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 97%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 98%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 99%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [100%]

-- generated xml file: c:\Users\Jijax\projets\better-silly\data\m4_junit.xml --
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\assets.py                      102      7    93%   63, 86-87, 94, 112, 139, 158
backend\api\audio.py                        95      4    96%   101-103, 141
backend\api\dag_tools.py                    59      0   100%
backend\api\entities.py                     95      3    97%   53, 154, 158
backend\api\guards.py                       14      0   100%
backend\api\modules.py                      17      0   100%
backend\api\nodes.py                        51      3    94%   23, 37, 65
backend\api\sessions.py                     31      4    87%   25-28
backend\api\turns.py                        85      1    99%   96
backend\config.py                          211      7    97%   141, 162, 210-211, 255-257
backend\connectors\__init__.py               0      0   100%
backend\connectors\base.py                  67      4    94%   68-69, 91, 95
backend\connectors\cloud_openai.py          68      3    96%   71, 102-103
backend\connectors\llama_cpp.py             98      7    93%   46, 53-54, 71, 102, 112, 156
backend\database.py                        300     11    96%   281, 410, 454-455, 481-482, 500-502, 593, 596
backend\main.py                            128     20    84%   46-49, 58, 70-71, 76-83, 119, 134-135, 145, 154
backend\memory\__init__.py                   0      0   100%
backend\memory\memory_store.py              96      5    95%   64, 85, 89, 112, 157
backend\models\__init__.py                   0      0   100%
backend\models\contracts.py                 72      4    94%   83-85, 88
backend\models\dag.py                      161      2    99%   144, 146
backend\modules\__init__.py                  0      0   100%
backend\modules\critic.py                   47      2    96%   59-60
backend\modules\pacing_controller.py        58      6    90%   77, 86-87, 90-92
backend\modules\sidecar.py                 118     17    86%   66, 84-88, 94-96, 147, 151-153, 161-162, 173-174
backend\modules\sublimator.py               69      2    97%   100, 103
backend\modules\world_updater.py           104      0   100%
backend\multimodal\__init__.py               0      0   100%
backend\multimodal\comfy_bridge.py         523     48    91%   60-61, 65, 68, 71, 74, 77, 99, 102, 112, 129-130, 133-134, 139-145, 165-166, 202, 243, 247-248, 256, 264, 271-272, 282, 357, 405-406, 408, 417, 425-428, 498-499, 640, 686-688, 718-720
backend\multimodal\tag_parser.py            98      4    96%   114-115, 126-127
backend\multimodal\tts_engine.py           134      4    97%   75, 81, 87, 158
backend\orchestrator\__init__.py             0      0   100%
backend\orchestrator\handoff.py             90      5    94%   79, 168-170, 173
backend\orchestrator\merge_patch.py         21      0   100%
backend\orchestrator\prompt_builder.py     173      2    99%   159, 325
backend\orchestrator\state_diff.py          38      0   100%
backend\orchestrator\tokens.py              48      2    96%   58, 72
backend\orchestrator\turn_pipeline.py      245      9    96%   132-134, 150-151, 163, 203-204, 309, 384
backend\router\__init__.py                   0      0   100%
backend\router\provider_router.py          110      3    97%   62, 132-133
----------------------------------------------------------------------
TOTAL                                     3627    189    95%
============================ 111 passed in 37.05s =============================
```

## 6. Sortie console complète — Vitest (non tronquée, codes couleur ANSI retirés)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_gbnf_conforming_stream 15ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_stage_and_dialogue_dispatch 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_markdown_code_fences 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_crlf_multi_object_and_prose 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_truncated_and_malformed 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_redundant_stage_cues 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_never_leaks_raw_json_or_fences 3ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_buffers_until_line_completion 1ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_renders_active_characters_and_fallback_expression 70ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_expression_image_error_falls_back_to_neutral 18ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_cues_enter_update_exit_across_lineage 3ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_renders_three_fixed_columns 164ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_waits_for_critic_pass 243ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_plays_only_after_tts_release 222ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_switches_visible_panel_on_narrow_screens 122ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_renders_large_tree_and_highlights_active_lineage 341ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_withheld_after_repeated_rejections 76ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_never_requested_when_tts_withheld 118ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_layout_handles_deep_lineage_without_recursion 91ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_active_node_change_syncs_all_panels 237ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_ignores_stale_selection 46ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_message_bubble_inline_edit_creates_sibling 592ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_zoom_pan_and_recenter_on_active_node 189ms
 ✓ src/__tests__/diff_pins.test.tsx > BranchDiffModal > test_branch_diff_modal_renders_nested_changes 712ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_reports_sidecar_conflict 716ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_creates_state_override_node 659ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_follows_lineage_scene_and_tts_speaker 624ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_quick_load_on_click 185ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_replay_edited_input_runs_turn_from_parent 213ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_root_and_state_override_messages_are_not_editable 88ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_pending_node_is_polled_until_sidecar_commits 748ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_sequences_segments_and_exposes_speaking_character 528ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_locks_actions_for_pending_node 121ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_failed_sidecar_is_reported_in_xray 207ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_reports_server_refusal 162ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_export_and_one_click_copy 1085ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node 520ms
 ✓ src/__tests__/layout.test.tsx > parseSseFrames > test_parse_sse_frames_keeps_incomplete_tail 1ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_reassembles_sse_frames_across_chunks 29ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_surfaces_http_errors 4ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_rest_calls_hit_proxied_backend_paths 1ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_entities_overrides_persisted 414ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_fact_from_message_and_toggle_injection 434ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_selector_shows_m_candidates_and_explores_choice 1261ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_uses_text_selected_inside_the_message 108ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_meta_pins_loaded_with_session 66ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_blocks_invalid_json_and_highlights_error 229ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_fork_here_creates_labeled_branch_and_is_locked_when_pending 524ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_import_reports_exact_key_then_succeeds 347ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_locked_when_active_node_pending 166ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_preview_edit_and_send_both_texts 1469ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_rejects_arrays_and_initial_key_deletion 182ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_colors_blocks_and_counts_tokens 21ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt 11ms
 ✓ src/__tests__/xray.test.tsx > mergePatch utils > test_merge_diff_roundtrip_rfc7396 1ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_reports_total_failure 139ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_isolates_sections_and_validates_agendas 1777ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_soft_delete_and_update 266ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_tracks_steps_and_refreshes_stage 1418ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_helpers 1ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw 1020ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimator_disabled_bypass 1065ms

 Test Files  16 passed (16)
      Tests  62 passed (62)
   Start at  18:53:55
   Duration  8.04s (transform 1.46s, setup 12.26s, collect 14.24s, tests 20.11s, environment 30.28s, prepare 3.71s)

JSON report written to C:/Users/Jijax/projets/better-silly/data/m4_vitest.json
 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   95.65 |    87.51 |   78.49 |   95.65 |                   
 src               |   85.71 |       80 |     100 |   85.71 |                   
  App.tsx          |   85.71 |       80 |     100 |   85.71 | 20-22             
 src/api           |   71.11 |    76.47 |   32.43 |   71.11 |                   
  client.ts        |   71.11 |    75.75 |   30.55 |   71.11 | ...17-120,126,133 
  types.ts         |       0 |        0 |       0 |       0 |                   
 src/components    |     100 |      100 |     100 |     100 |                   
  Layout3Col.tsx   |     100 |      100 |     100 |     100 |                   
 ...components/dag |   96.75 |    90.81 |      72 |   96.75 |                   
  DagTreeView.tsx  |     100 |    87.69 |   85.71 |     100 | ...25-126,136,173 
  ...tionPanel.tsx |   92.24 |    96.96 |   54.54 |   92.24 | 79-81,88-90,96-98 
 ...nents/entities |   96.19 |    83.33 |   84.21 |   96.19 |                   
  ...itorModal.tsx |    94.8 |    83.78 |      80 |    94.8 | ...37,274,284-287 
  ...kageModal.tsx |   98.61 |    82.35 |    92.3 |   98.61 | 52,56             
 ...omponents/feed |    96.9 |    92.48 |   89.13 |    96.9 |                   
  AudioPlayer.tsx  |     100 |      100 |   66.66 |     100 |                   
  FeedPanel.tsx    |   90.54 |    80.76 |     100 |   90.54 | 13-15,33,54-56    
  InputBar.tsx     |   98.56 |       90 |   85.71 |   98.56 | 46,52             
  ...ageBubble.tsx |   96.23 |     92.2 |    90.9 |   96.23 | 58-60,151,195-197 
  ...lSelector.tsx |     100 |      100 |     100 |     100 |                   
 ...mponents/stage |   98.61 |    86.66 |   70.37 |   98.61 |                   
  ...terSprite.tsx |     100 |     92.3 |     100 |     100 | 37-40             
  ForgeModal.tsx   |   97.35 |     75.6 |    62.5 |   97.35 | ...40,143,213,220 
  ...ovelStage.tsx |     100 |      100 |   77.77 |     100 |                   
 ...omponents/xray |   97.58 |    91.44 |   88.46 |   97.58 |                   
  ...DiffModal.tsx |   96.84 |    90.32 |     100 |   96.84 | 93-95             
  ...PinsPanel.tsx |     100 |      100 |      75 |     100 |                   
  PromptViewer.tsx |    96.1 |      100 |     100 |    96.1 | 54-56             
  ...arSummary.tsx |     100 |    94.44 |     100 |     100 | 20                
  StateEditor.tsx  |   96.36 |    82.22 |      75 |   96.36 | 70,114-116        
  XRayPanel.tsx    |     100 |    97.05 |     100 |     100 | 22                
 src/store         |   94.21 |    72.34 |      90 |   94.21 |                   
  sessionStore.ts  |   94.21 |    72.34 |      90 |   94.21 | ...82-283,335-336 
 src/utils         |   97.77 |    89.03 |     100 |   97.77 |                   
  mergePatch.ts    |   95.91 |    90.47 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |    83.33 |     100 |     100 | 5,11,18           
  stage.ts         |    98.7 |     90.8 |     100 |    98.7 | 95                
  tagParser.ts     |   96.72 |    84.84 |     100 |   96.72 | 48-49,138-139     
  treeLayout.ts    |     100 |      100 |     100 |     100 |                   
-------------------|---------|----------|---------|---------|-------------------
```
