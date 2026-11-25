# TEST REPORT — Jalon M6 · v1.1.0-themes

*Système de thèmes extensible : Design Tokens, matrice `data-theme` × `data-mode`, thèmes classic & JRPG / VN, sélecteur à chaud, thèmes externes*

| Champ | Valeur |
|---|---|
| Date d'exécution | pytest : 2026-11-16 01:43:15 +0100 · Vitest : 2026-11-16 01:43:00 +0100 · Playwright : 2026-11-16 01:44:01 +0100 |
| Version du jalon | `v1.1.0-themes` (`backend.__version__` 1.1.0-themes, `pyproject.toml` 1.1.0, `frontend/package.json` 1.1.0-themes) |
| Spécification | `tech_specs/specs_v1.6.1.md` (§ 5.4, § 8.7, § 9.7) ; document de sprint archivé : `specs_themes_v1.1.0.md` |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · Chromium headless (Playwright 1.56.1) |
| Services réels | llama-server b12032 + gemma-4-26B-A4B-it IQ4_NL pour les 3 tests `test_real_*` (pytest) ; backend FastAPI réel + TTS Kokoro CPU pour Playwright (llama-server et ComfyUI simulés) |
| Résultat backend | **121 passed in 38.71s** |
| Résultat frontend (Vitest) | **73 passed (73)** |
| Résultat navigateur (Playwright) | **7 passed (54.8s)** — 4 scénarios M5 (sélecteurs inchangés) + 3 scénarios thèmes |
| Total | **201 tests — 201 PASS, 0 FAIL, 0 SKIP** |
| Couverture backend (`backend/`) | **95%** (lignes) |
| Couverture frontend (`frontend/src/`) | **95.65 %** lignes · 87.84 % branches · 80.3 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt) — llama-server réel à l'écoute sur 127.0.0.1:8080 (tests test_real_*)
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest -v -p no:cacheprovider --ignore=tests/e2e --cov=backend --cov-report=term-missing --junitxml=data/m6_junit.xml

# Frontend (dossier frontend/)
npx vitest run --coverage --reporter=verbose --reporter=json --outputFile.json=../data/m6_vitest.json
THEMES_AUDIT_DIR=../tech_specs/v1.1.0-themes_ui_audit PLAYWRIGHT_JUNIT_OUTPUT_NAME=../data/m6_pw_junit.xml npx playwright test --reporter=list,junit
```

## 1. Tests exigés par la Definition of Done M6 (8 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_theme_registry_and_persistence` | THEME-01 | `frontend/src/__tests__/themes.test.tsx` | vitest | ✅ PASS | 0.016 |
| 2 | `test_light_dark_mode_toggles_data_mode_attribute` | THEME-01 | `frontend/src/__tests__/themes.test.tsx` | vitest | ✅ PASS | 0.002 |
| 3 | `test_theme_tokens_meet_wcag_aa` | THEME-02 (et THEME-03) | `frontend/src/__tests__/theme_contrast.test.ts` | vitest | ✅ PASS | 0.008 |
| 4 | `test_jrpg_vn_theme_renders_speaker_nameplate_and_vn_stage` | THEME-03 | `frontend/src/__tests__/themes.test.tsx` | vitest | ✅ PASS | 0.950 |
| 5 | `Bascule à chaud thème × mode, sans interrompre le stream SSE ni la lecture TTS` | THEME-04 | `frontend/e2e/themes.spec.ts` | playwright | ✅ PASS | 5.814 |
| 6 | `Audit visuel comparatif 2×2 — classic / jrpg-vn × sombre / clair` | THEME-04 | `frontend/e2e/themes.spec.ts` | playwright | ✅ PASS | 6.280 |
| 7 | `test_custom_theme_endpoint_validates_and_ignores_malformed` | THEME-05 | `tests/test_themes.py` | pytest | ✅ PASS | 0.085 |
| 8 | `test_custom_theme_injected_in_registry` | THEME-05 | `frontend/src/__tests__/themes.test.tsx` | vitest | ✅ PASS | 0.610 |

> THEME-02 exige un contraste WCAG AA et l'absence de régression : `test_theme_tokens_meet_wcag_aa` analyse chaque feuille `styles/themes/*.css` en mode clair et sombre (composition des fonds translucides comprise). THEME-04 exige aussi que les 4 scénarios Playwright de M5 restent verts sans modification de leurs sélecteurs : ils figurent en section 3.

## 2. Tests complémentaires M6 (2 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_theme_package_schema_round_trip` | THEME-05 | `tests/test_themes.py` | pytest | ✅ PASS | 0.001 |
| 2 | `Thème externe data/themes/*.json : chargé, listé, appliqué en clair et en sombre` | THEME-05 (navigateur) | `frontend/e2e/themes.spec.ts` | playwright | ✅ PASS | 0.453 |

## 3. Non-régression M0 → M5 (191 exécutions)

| # | Test | Ticket d'origine | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_campaign_export_and_reimport_roundtrip` | MVP-02 | `tests/test_campaign_backup.py` | pytest | ✅ PASS | 0.890 |
| 2 | `test_campaign_import_rejects_corrupt_or_incompatible_archives` | MVP-02 | `tests/test_campaign_backup.py` | pytest | ✅ PASS | 0.605 |
| 3 | `test_config_load_valid` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.148 |
| 4 | `test_config_hot_reload` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.095 |
| 5 | `test_config_watcher_detects_file_change` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.035 |
| 6 | `test_config_invalid_json_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.114 |
| 7 | `test_config_missing_file_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.090 |
| 8 | `test_config_schema_invalid_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.103 |
| 9 | `test_config_startup_fails_fast_on_invalid_matrix` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.027 |
| 10 | `test_critic_optimistic_stream_interruption` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.155 |
| 11 | `test_tts_holds_until_critic_pass` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.388 |
| 12 | `test_rejected_draft_saved_in_xray` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.173 |
| 13 | `test_critic_grammar_enforces_categorized_violations` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.001 |
| 14 | `test_sqlite_runs_in_wal_mode` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.013 |
| 15 | `test_dag_linear_ancestors` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.046 |
| 16 | `test_node_states_decoupled_commit` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.040 |
| 17 | `test_sidecar_failure_clones_parent_state` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.033 |
| 18 | `test_root_node_uniqueness_constraint` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.029 |
| 19 | `test_missing_parent_raises_integrity_error_mapped_to_404` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.130 |
| 20 | `test_node_type_invariants_enforced_in_sql` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.024 |
| 21 | `test_session_creation_bootstraps_committed_root_node` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.079 |
| 22 | `test_session_bootstrap_is_atomic` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.022 |
| 23 | `test_json_diff_detects_nested_changes` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.538 |
| 24 | `test_meta_pin_injected_across_branches` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.308 |
| 25 | `test_lightweight_tree_projection` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.115 |
| 26 | `test_actions_locked_when_sidecar_pending` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.173 |
| 27 | `test_entity_crud_and_agenda_validation` | MOD-A1 | `tests/test_entities.py` | pytest | ✅ PASS | 0.317 |
| 28 | `test_inline_edit_creates_sibling` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.302 |
| 29 | `test_prevent_duplicate_root_node` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.125 |
| 30 | `test_fork_creates_labeled_branch_anchor` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.137 |
| 31 | `test_handoff_export_contains_schema` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.106 |
| 32 | `test_handoff_import_strips_markdown_and_validates` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.155 |
| 33 | `test_lancedb_cpu_embedding_zero_vram` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.147 |
| 34 | `test_rag_strict_branch_isolation` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.168 |
| 35 | `test_rag_empty_lineage_short_circuits` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.033 |
| 36 | `test_real_bge_m3_cpu_embedding` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 2.264 |
| 37 | `test_rag_filter_escapes_quotes` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.042 |
| 38 | `test_hot_toggle_all_modules_off_runs_cleanly` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.371 |
| 39 | `test_module_routing_hot_switch_local_cloud_manual` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.240 |
| 40 | `test_router_circuit_breaker_skips_dead_endpoint[False]` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.042 |
| 41 | `test_router_circuit_breaker_skips_dead_endpoint[True]` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.033 |
| 42 | `test_toggle_endpoints_report_breaker_and_reset` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.091 |
| 43 | `test_multi_roll_creates_m_sibling_nodes` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.517 |
| 44 | `test_multi_roll_omits_fixed_slot_for_parallel_dispatch` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.192 |
| 45 | `test_multi_roll_defaults_to_three_on_cloud` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.129 |
| 46 | `test_multi_roll_locks` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.110 |
| 47 | `test_process_lifecycle_manager_sigterm_and_relaunch` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 2.406 |
| 48 | `test_lifecycle_adopts_external_llama_server` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.580 |
| 49 | `test_pause_and_forge_returns_409_when_sidecar_pending` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.079 |
| 50 | `test_pause_and_forge_end_to_end_with_fake_comfyui` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 1.288 |
| 51 | `test_sprite_layers_cutout_and_regions` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.488 |
| 52 | `test_prefix_cache_header_consistency` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.109 |
| 53 | `test_role_directive_placement_at_tail` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.098 |
| 54 | `test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.077 |
| 55 | `test_budget_evicts_only_oldest_history` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.092 |
| 56 | `test_oversized_tail_tightens_history_with_warning` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.079 |
| 57 | `test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.073 |
| 58 | `test_overrides_are_merged_into_effective_world_state` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.072 |
| 59 | `test_llama_server_token_counter_exact_cached_and_fallback` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.008 |
| 60 | `test_token_counter_circuit_breaker_skips_unreachable_server` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.007 |
| 61 | `test_real_gbnf_grammars_compile_and_constrain` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 7.497 |
| 62 | `test_jsonl_gbnf_stream_parser_real_llama` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 3.559 |
| 63 | `test_real_prefix_cache_reuse` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 0.572 |
| 64 | `test_router_local_slot_and_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.030 |
| 65 | `test_router_omits_id_slot_when_slot_is_null` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.029 |
| 66 | `test_router_automatic_fallback_on_timeout` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.029 |
| 67 | `test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.033 |
| 68 | `test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.027 |
| 69 | `test_router_fallback_on_invalid_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.038 |
| 70 | `test_router_null_fallback_returns_error_envelope` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.026 |
| 71 | `test_router_unknown_and_non_llm_modules` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.023 |
| 72 | `test_envelope_metrics_capture` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.071 |
| 73 | `test_cloud_injects_jsonl_directive_at_tail` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.025 |
| 74 | `test_cloud_missing_api_key_falls_back` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.032 |
| 75 | `test_llama_chat_template_fetched_once_and_cached` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.032 |
| 76 | `test_llama_chat_template_falls_back_to_raw_prompt` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.029 |
| 77 | `test_stream_local_yields_deltas_then_envelope` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.026 |
| 78 | `test_stream_falls_back_before_first_chunk` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.025 |
| 79 | `test_stream_interruption_midway_does_not_fall_back` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.026 |
| 80 | `test_stream_consumer_close_releases_upstream` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.025 |
| 81 | `test_stream_null_fallback_error_envelope` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.026 |
| 82 | `test_stream_cloud_primary_injects_jsonl_directive` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.024 |
| 83 | `test_sidecar_json_merge_patch_rfc7396` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.173 |
| 84 | `test_sidecar_status_transition_to_committed` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.209 |
| 85 | `test_pacing_directive_injected_in_next_turn` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.223 |
| 86 | `test_merge_patch_rejects_mutable_arrays` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.166 |
| 87 | `test_sidecar_failed_clones_parent_state_in_node_states[timeout]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.684 |
| 88 | `test_sidecar_failed_clones_parent_state_in_node_states[provider_error]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.197 |
| 89 | `test_sidecar_failed_clones_parent_state_in_node_states[invalid_json]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.186 |
| 90 | `test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.278 |
| 91 | `test_agenda_deltas_accept_entity_qualified_ids` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.001 |
| 92 | `test_scene_cue_carried_across_lineage` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.372 |
| 93 | `test_lineage_projection_keeps_stage_cues_only` | MM-03 (régression Playwright) | `tests/test_stage_projection.py` | pytest | ✅ PASS | 0.165 |
| 94 | `test_state_override_endpoint_persists_entities_overrides` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.136 |
| 95 | `test_state_override_validation` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.122 |
| 96 | `test_apply_merge_patch_rfc7396` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.001 |
| 97 | `test_sublimator_preserves_user_intent_and_stores_both_texts` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.391 |
| 98 | `test_sublimator_helpers` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.001 |
| 99 | `test_parser_output_is_independent_of_chunking` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 100 | `test_parser_emits_nothing_before_line_completion` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 101 | `test_parser_salvages_or_drops_malformed_lines` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 102 | `test_unknown_objects_without_text_are_dropped` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 103 | `test_render_plain_text` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 104 | `test_jsonl_gbnf_stream_parser` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 105 | `test_jsonl_stage_and_dialogue_dispatch` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 106 | `test_jsonl_parser_ignores_markdown_code_fences` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 107 | `test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 108 | `test_jsonl_parser_reference_edge_cases[truncated_and_malformed]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.001 |
| 109 | `test_jsonl_parser_reference_edge_cases[redundant_stage_cues]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.003 |
| 110 | `test_tts_cpu_inference_zero_vram` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 2.092 |
| 111 | `test_tts_voice_mapping_per_character` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 0.222 |
| 112 | `test_tts_text_cleaning` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 0.001 |
| 113 | `test_optimistic_streaming_with_critic_retry` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.165 |
| 114 | `test_npc_initiative_null_input` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.145 |
| 115 | `test_sse_emits_typed_events_without_raw_json_leaks` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.156 |
| 116 | `test_empty_response_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.119 |
| 117 | `test_client_disconnect_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.084 |
| 118 | `test_turn_concurrency_and_state_guards` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.110 |
| 119 | `test_critic_unavailable_or_exhausted_keeps_last_draft` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.291 |
| 120 | `test_audio_plays_only_after_tts_release` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.293 |
| 121 | `test_audio_never_requested_when_tts_withheld` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.143 |
| 122 | `test_audio_sequences_segments_and_exposes_speaking_character` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.587 |
| 123 | `test_audio_reports_server_refusal` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.126 |
| 124 | `test_campaign_manager_exports_and_imports` | MVP-02 | `frontend/src/__tests__/campaign.test.tsx` | vitest | ✅ PASS | 0.817 |
| 125 | `test_campaign_manager_reports_rejected_archive` | MVP-02 | `frontend/src/__tests__/campaign.test.tsx` | vitest | ✅ PASS | 0.461 |
| 126 | `test_execute_turn_reassembles_sse_frames_across_chunks` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.029 |
| 127 | `test_execute_turn_surfaces_http_errors` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.005 |
| 128 | `test_rest_calls_hit_proxied_backend_paths` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.001 |
| 129 | `test_live_turn_tts_waits_for_critic_pass` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.182 |
| 130 | `test_live_turn_tts_withheld_after_repeated_rejections` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.050 |
| 131 | `test_dag_tree_renders_large_tree_and_highlights_active_lineage` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.360 |
| 132 | `test_dag_tree_layout_handles_deep_lineage_without_recursion` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.106 |
| 133 | `test_dag_tree_zoom_pan_and_recenter_on_active_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.214 |
| 134 | `test_dag_tree_quick_load_on_click` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.233 |
| 135 | `test_dag_tree_locks_actions_for_pending_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.136 |
| 136 | `test_branch_diff_modal_renders_nested_changes` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.729 |
| 137 | `test_pin_fact_from_message_and_toggle_injection` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.421 |
| 138 | `test_pin_uses_text_selected_inside_the_message` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.118 |
| 139 | `test_meta_pins_loaded_with_session` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.095 |
| 140 | `test_entity_editor_isolates_sections_and_validates_agendas` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 2.049 |
| 141 | `test_entity_editor_soft_delete_and_update` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 0.417 |
| 142 | `test_forge_modal_reports_sidecar_conflict` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.691 |
| 143 | `test_forge_modal_tracks_steps_and_refreshes_stage` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 1.413 |
| 144 | `test_forge_helpers` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.002 |
| 145 | `test_message_bubble_inline_edit_creates_sibling` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.562 |
| 146 | `test_replay_edited_input_runs_turn_from_parent` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.266 |
| 147 | `test_root_and_state_override_messages_are_not_editable` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.114 |
| 148 | `test_fork_here_creates_labeled_branch_and_is_locked_when_pending` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.530 |
| 149 | `test_prompt_package_export_and_one_click_copy` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 1.216 |
| 150 | `test_prompt_package_import_reports_exact_key_then_succeeds` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 0.516 |
| 151 | `test_layout3col_renders_three_fixed_columns` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.169 |
| 152 | `test_layout3col_switches_visible_panel_on_narrow_screens` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.152 |
| 153 | `test_store_active_node_change_syncs_all_panels` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.276 |
| 154 | `test_store_ignores_stale_selection` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.062 |
| 155 | `test_submit_turn_streams_live_events_then_selects_committed_node` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.491 |
| 156 | `test_parse_sse_frames_keeps_incomplete_tail` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.001 |
| 157 | `test_module_control_panel_hot_toggles_and_routing` | MVP-01 | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 1.388 |
| 158 | `test_pure_mode_hides_stage_audio_and_sublimator` | MVP-01 | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 0.509 |
| 159 | `test_module_panel_reports_errors_and_open_breakers` | MVP-01 | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 0.270 |
| 160 | `test_multi_roll_selector_shows_m_candidates_and_explores_choice` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 1.404 |
| 161 | `test_multi_roll_locked_when_active_node_pending` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.277 |
| 162 | `test_multi_roll_reports_total_failure` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.225 |
| 163 | `test_pending_node_is_polled_until_sidecar_commits` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.855 |
| 164 | `test_commit_racing_parallel_reads_does_not_leave_actions_locked` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.195 |
| 165 | `test_failed_sidecar_is_reported_in_xray` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.191 |
| 166 | `test_stage_renders_active_characters_and_fallback_expression` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.057 |
| 167 | `test_stage_expression_image_error_falls_back_to_neutral` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.010 |
| 168 | `test_stage_cues_enter_update_exit_across_lineage` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.004 |
| 169 | `test_stage_follows_lineage_scene_and_tts_speaker` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.318 |
| 170 | `test_input_bar_sublimation_preview_edit_and_send_both_texts` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.627 |
| 171 | `test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 0.973 |
| 172 | `test_input_bar_sublimator_disabled_bypass` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 0.952 |
| 173 | `test_tag_parser_reference_case_gbnf_conforming_stream` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.016 |
| 174 | `test_tag_parser_reference_case_stage_and_dialogue_dispatch` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 175 | `test_tag_parser_reference_case_markdown_code_fences` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 176 | `test_tag_parser_reference_case_crlf_multi_object_and_prose` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 177 | `test_tag_parser_reference_case_truncated_and_malformed` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 178 | `test_tag_parser_reference_case_redundant_stage_cues` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.004 |
| 179 | `test_tag_parser_never_leaks_raw_json_or_fences` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 180 | `test_tag_parser_buffers_until_line_completion` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.000 |
| 181 | `test_state_editor_creates_state_override_node` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.762 |
| 182 | `test_entities_overrides_persisted` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.384 |
| 183 | `test_state_editor_blocks_invalid_json_and_highlights_error` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.307 |
| 184 | `test_state_editor_rejects_arrays_and_initial_key_deletion` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.274 |
| 185 | `test_prompt_viewer_colors_blocks_and_counts_tokens` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.031 |
| 186 | `test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.029 |
| 187 | `test_merge_diff_roundtrip_rfc7396` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.004 |
| 188 | `Test 1 — Layout 3 colonnes, tours SSE, DAG, Fork, édition inline et State Diff` | v1.0.0-MVP (Playwright) | `frontend/e2e/functional.spec.ts` | playwright | ✅ PASS | 10.325 |
| 189 | `Test 2 — Stage Visual Novel (calques, assombrissement, décor) et lecteur TTS après validation Critic` | v1.0.0-MVP (Playwright) | `frontend/e2e/functional.spec.ts` | playwright | ✅ PASS | 12.843 |
| 190 | `Test 3 — Panneau Modules : mode pur à chaud, tour sans Sidecar, réactivation` | v1.0.0-MVP (Playwright) | `frontend/e2e/functional.spec.ts` | playwright | ✅ PASS | 6.105 |
| 191 | `Test 4 — Export .zip réel et réimport de la campagne via CampaignManagerModal` | v1.0.0-MVP (Playwright) | `frontend/e2e/functional.spec.ts` | playwright | ✅ PASS | 5.607 |

## 4. Audit visuel comparatif (THEME-04)

Captures générées par `e2e/themes.spec.ts` (viewport 1600×1000, même session : 2 tours, Julien avec sprites paper-doll, Mara en silhouette, décor), dans `tech_specs/v1.1.0-themes_ui_audit/` :

| Capture | Thème × mode | Vérifications automatiques |
|---|---|---|
| `01_classic_dark.png` | classic × sombre | `data-layout=feed`, Stage 220 px, 0 cartouche, fond de luminance < 0,2 |
| `02_classic_light.png` | classic × clair | idem, fond de luminance > 0,8 |
| `03_jrpg_vn_dark.png` | jrpg-vn × sombre | `data-layout=vn`, Stage 44vh (440 px), 2 cartouches de nom, 1 indicateur ▼ |
| `04_jrpg_vn_light.png` | jrpg-vn × clair | idem en parchemin |

Dans les 4 cas, les mêmes `data-testid` sont visibles, et l'application ne produit ni erreur JavaScript, ni `console.error`, ni réponse 5xx.

## 5. Sortie console complète — pytest (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: C:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 121 items

tests/test_campaign_backup.py::test_campaign_export_and_reimport_roundtrip PASSED [  0%]
tests/test_campaign_backup.py::test_campaign_import_rejects_corrupt_or_incompatible_archives PASSED [  1%]
tests/test_config.py::test_config_load_valid PASSED                      [  2%]
tests/test_config.py::test_config_hot_reload PASSED                      [  3%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [  4%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [  4%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [  5%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [  6%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [  7%]
tests/test_critic.py::test_critic_optimistic_stream_interruption PASSED  [  8%]
tests/test_critic.py::test_tts_holds_until_critic_pass PASSED            [  9%]
tests/test_critic.py::test_rejected_draft_saved_in_xray PASSED           [  9%]
tests/test_critic.py::test_critic_grammar_enforces_categorized_violations PASSED [ 10%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 11%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 12%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 13%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 14%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 14%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 15%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 16%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 17%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 18%]
tests/test_dag_tools.py::test_json_diff_detects_nested_changes PASSED    [ 19%]
tests/test_dag_tools.py::test_meta_pin_injected_across_branches PASSED   [ 19%]
tests/test_dag_tree.py::test_lightweight_tree_projection PASSED          [ 20%]
tests/test_dag_tree.py::test_actions_locked_when_sidecar_pending PASSED  [ 21%]
tests/test_entities.py::test_entity_crud_and_agenda_validation PASSED    [ 22%]
tests/test_fork_edit.py::test_inline_edit_creates_sibling PASSED         [ 23%]
tests/test_fork_edit.py::test_prevent_duplicate_root_node PASSED         [ 23%]
tests/test_fork_edit.py::test_fork_creates_labeled_branch_anchor PASSED  [ 24%]
tests/test_handoff.py::test_handoff_export_contains_schema PASSED        [ 25%]
tests/test_handoff.py::test_handoff_import_strips_markdown_and_validates PASSED [ 26%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 27%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 28%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 28%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding PASSED        [ 29%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 30%]
tests/test_module_controls.py::test_hot_toggle_all_modules_off_runs_cleanly PASSED [ 31%]
tests/test_module_controls.py::test_module_routing_hot_switch_local_cloud_manual PASSED [ 32%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[False] PASSED [ 33%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[True] PASSED [ 33%]
tests/test_module_controls.py::test_toggle_endpoints_report_breaker_and_reset PASSED [ 34%]
tests/test_multi_roll.py::test_multi_roll_creates_m_sibling_nodes PASSED [ 35%]
tests/test_multi_roll.py::test_multi_roll_omits_fixed_slot_for_parallel_dispatch PASSED [ 36%]
tests/test_multi_roll.py::test_multi_roll_defaults_to_three_on_cloud PASSED [ 37%]
tests/test_multi_roll.py::test_multi_roll_locks PASSED                   [ 38%]
tests/test_pause_and_forge.py::test_process_lifecycle_manager_sigterm_and_relaunch PASSED [ 38%]
tests/test_pause_and_forge.py::test_lifecycle_adopts_external_llama_server PASSED [ 39%]
tests/test_pause_and_forge.py::test_pause_and_forge_returns_409_when_sidecar_pending PASSED [ 40%]
tests/test_pause_and_forge.py::test_pause_and_forge_end_to_end_with_fake_comfyui PASSED [ 41%]
tests/test_pause_and_forge.py::test_sprite_layers_cutout_and_regions PASSED [ 42%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 42%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 43%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 44%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 45%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 46%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 47%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 47%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 48%]
tests/test_prompt_builder.py::test_token_counter_circuit_breaker_skips_unreachable_server PASSED [ 49%]
tests/test_real_llama.py::test_real_gbnf_grammars_compile_and_constrain PASSED [ 50%]
tests/test_real_llama.py::test_jsonl_gbnf_stream_parser_real_llama PASSED [ 51%]
tests/test_real_llama.py::test_real_prefix_cache_reuse PASSED            [ 52%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 52%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 53%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 54%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 55%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 56%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 57%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 57%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 58%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 59%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 60%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 61%]
tests/test_router.py::test_llama_chat_template_fetched_once_and_cached PASSED [ 61%]
tests/test_router.py::test_llama_chat_template_falls_back_to_raw_prompt PASSED [ 62%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 63%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 64%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 65%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 66%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 66%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 67%]
tests/test_sidecar.py::test_sidecar_json_merge_patch_rfc7396 PASSED      [ 68%]
tests/test_sidecar.py::test_sidecar_status_transition_to_committed PASSED [ 69%]
tests/test_sidecar.py::test_pacing_directive_injected_in_next_turn PASSED [ 70%]
tests/test_sidecar.py::test_merge_patch_rejects_mutable_arrays PASSED    [ 71%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[timeout] PASSED [ 71%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[provider_error] PASSED [ 72%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[invalid_json] PASSED [ 73%]
tests/test_sidecar.py::test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater PASSED [ 74%]
tests/test_sidecar.py::test_agenda_deltas_accept_entity_qualified_ids PASSED [ 75%]
tests/test_sidecar.py::test_scene_cue_carried_across_lineage PASSED      [ 76%]
tests/test_stage_projection.py::test_lineage_projection_keeps_stage_cues_only PASSED [ 76%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 77%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 78%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 79%]
tests/test_sublimator.py::test_sublimator_preserves_user_intent_and_stores_both_texts PASSED [ 80%]
tests/test_sublimator.py::test_sublimator_helpers PASSED                 [ 80%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 81%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 82%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 83%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 84%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 85%]
tests/test_tag_parser.py::test_jsonl_gbnf_stream_parser PASSED           [ 85%]
tests/test_tag_parser.py::test_jsonl_stage_and_dialogue_dispatch PASSED  [ 86%]
tests/test_tag_parser.py::test_jsonl_parser_ignores_markdown_code_fences PASSED [ 87%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose] PASSED [ 88%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[truncated_and_malformed] PASSED [ 89%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[redundant_stage_cues] PASSED [ 90%]
tests/test_themes.py::test_custom_theme_endpoint_validates_and_ignores_malformed PASSED [ 90%]
tests/test_themes.py::test_theme_package_schema_round_trip PASSED        [ 91%]
tests/test_tts.py::test_tts_cpu_inference_zero_vram PASSED               [ 92%]
tests/test_tts.py::test_tts_voice_mapping_per_character PASSED           [ 93%]
tests/test_tts.py::test_tts_text_cleaning PASSED                         [ 94%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 95%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 95%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 96%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 97%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 98%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 99%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [100%]

-- generated xml file: C:\Users\Jijax\projets\better-silly\data\m6_junit.xml --
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\assets.py                      105      7    93%   63, 91-92, 99, 117, 144, 163
backend\api\audio.py                        98      4    96%   106-108, 146
backend\api\backup.py                       53      5    91%   33-36, 67
backend\api\config.py                       55      0   100%
backend\api\dag_tools.py                    59      0   100%
backend\api\entities.py                     95      3    97%   53, 154, 158
backend\api\guards.py                       14      0   100%
backend\api\modules.py                      17      0   100%
backend\api\nodes.py                        56      1    98%   77
backend\api\sessions.py                     31      4    87%   25-28
backend\api\turns.py                        85      1    99%   98
backend\config.py                          380     16    96%   188, 303, 317-324, 354-355, 394-395, 440-442, 454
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
backend\themes.py                           83      4    95%   34, 71, 104-105
----------------------------------------------------------------------
TOTAL                                     4481    244    95%
============================ 121 passed in 38.71s =============================
```

## 6. Sortie console complète — Playwright (non tronquée, journaux des serveurs de test retirés)

```text

Running 7 tests using 1 worker

  ok 1 [chromium] › e2e\functional.spec.ts:25:1 › Test 1 — Layout 3 colonnes, tours SSE, DAG, Fork, édition inline et State Diff (10.3s)
  ok 2 [chromium] › e2e\functional.spec.ts:88:1 › Test 2 — Stage Visual Novel (calques, assombrissement, décor) et lecteur TTS après validation Critic (12.8s)
  ok 3 [chromium] › e2e\functional.spec.ts:139:1 › Test 3 — Panneau Modules : mode pur à chaud, tour sans Sidecar, réactivation (6.1s)
  ok 4 [chromium] › e2e\functional.spec.ts:185:1 › Test 4 — Export .zip réel et réimport de la campagne via CampaignManagerModal (5.6s)
  ok 5 [chromium] › e2e\themes.spec.ts:31:1 › Bascule à chaud thème × mode, sans interrompre le stream SSE ni la lecture TTS (5.8s)
  ok 6 [chromium] › e2e\themes.spec.ts:82:1 › Audit visuel comparatif 2×2 — classic / jrpg-vn × sombre / clair (6.3s)
  ok 7 [chromium] › e2e\themes.spec.ts:120:1 › Thème externe data/themes/*.json : chargé, listé, appliqué en clair et en sombre (453ms)

  7 passed (54.8s)
```

## 7. Sortie console complète — Vitest (non tronquée, codes couleur ANSI retirés)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/themes.test.tsx > THEME-01 — registre & polarité > test_theme_registry_and_persistence 16ms
 ✓ src/__tests__/themes.test.tsx > THEME-01 — registre & polarité > test_light_dark_mode_toggles_data_mode_attribute 2ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_renders_three_fixed_columns 169ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_plays_only_after_tts_release 293ms
 ✓ src/__tests__/themes.test.tsx > THEME-03 — thème JRPG / Visual Novel > test_jrpg_vn_theme_renders_speaker_nameplate_and_vn_stage 950ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_switches_visible_panel_on_narrow_screens 152ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_renders_large_tree_and_highlights_active_lineage 360ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_never_requested_when_tts_withheld 143ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_layout_handles_deep_lineage_without_recursion 106ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_message_bubble_inline_edit_creates_sibling 562ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_active_node_change_syncs_all_panels 276ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_ignores_stale_selection 62ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_zoom_pan_and_recenter_on_active_node 214ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_reports_sidecar_conflict 691ms
 ✓ src/__tests__/diff_pins.test.tsx > BranchDiffModal > test_branch_diff_modal_renders_nested_changes 729ms
 ✓ src/__tests__/campaign.test.tsx > CampaignManagerModal > test_campaign_manager_exports_and_imports 817ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_replay_edited_input_runs_turn_from_parent 266ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_creates_state_override_node 762ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_pending_node_is_polled_until_sidecar_commits 855ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_quick_load_on_click 233ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_root_and_state_override_messages_are_not_editable 114ms
 ✓ src/__tests__/themes.test.tsx > THEME-05 — thèmes externes > test_custom_theme_injected_in_registry 610ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_sequences_segments_and_exposes_speaking_character 587ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_commit_racing_parallel_reads_does_not_leave_actions_locked 195ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_locks_actions_for_pending_node 136ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_entities_overrides_persisted 384ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_fact_from_message_and_toggle_injection 421ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_reports_server_refusal 126ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node 491ms
 ✓ src/__tests__/layout.test.tsx > parseSseFrames > test_parse_sse_frames_keeps_incomplete_tail 1ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_uses_text_selected_inside_the_message 118ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_export_and_one_click_copy 1216ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_failed_sidecar_is_reported_in_xray 191ms
 ✓ src/__tests__/campaign.test.tsx > CampaignManagerModal > test_campaign_manager_reports_rejected_archive 461ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_module_control_panel_hot_toggles_and_routing 1388ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_meta_pins_loaded_with_session 95ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_blocks_invalid_json_and_highlights_error 307ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_selector_shows_m_candidates_and_explores_choice 1404ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_fork_here_creates_labeled_branch_and_is_locked_when_pending 530ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_preview_edit_and_send_both_texts 1627ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_locked_when_active_node_pending 277ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_import_reports_exact_key_then_succeeds 516ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_rejects_arrays_and_initial_key_deletion 274ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_colors_blocks_and_counts_tokens 31ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt 29ms
 ✓ src/__tests__/xray.test.tsx > mergePatch utils > test_merge_diff_roundtrip_rfc7396 4ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_pure_mode_hides_stage_audio_and_sublimator 509ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_reports_total_failure 225ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_isolates_sections_and_validates_agendas 2049ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_tracks_steps_and_refreshes_stage 1413ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_helpers 2ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_module_panel_reports_errors_and_open_breakers 270ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_soft_delete_and_update 417ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw 973ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_reassembles_sse_frames_across_chunks 29ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_surfaces_http_errors 5ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_rest_calls_hit_proxied_backend_paths 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_gbnf_conforming_stream 16ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_stage_and_dialogue_dispatch 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_markdown_code_fences 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_crlf_multi_object_and_prose 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_truncated_and_malformed 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_redundant_stage_cues 4ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_never_leaks_raw_json_or_fences 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_buffers_until_line_completion 0ms
 ✓ src/__tests__/theme_contrast.test.ts > THEME-02 / THEME-03 — contraste WCAG AA > test_theme_tokens_meet_wcag_aa 8ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_renders_active_characters_and_fallback_expression 57ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_expression_image_error_falls_back_to_neutral 10ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_cues_enter_update_exit_across_lineage 4ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_waits_for_critic_pass 182ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_withheld_after_repeated_rejections 50ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_follows_lineage_scene_and_tts_speaker 318ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimator_disabled_bypass 952ms

 Test Files  20 passed (20)
      Tests  73 passed (73)
   Start at  01:43:02
   Duration  7.42s (transform 2.06s, setup 9.05s, collect 15.86s, tests 26.74s, environment 26.24s, prepare 5.42s)

JSON report written to C:/Users/Jijax/projets/better-silly/data/m6_vitest.json
 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   95.65 |    87.84 |    80.3 |   95.65 |                   
 src               |   88.46 |    85.71 |     100 |   88.46 |                   
  App.tsx          |   88.46 |    85.71 |     100 |   88.46 | 26-28             
 src/api           |    67.1 |    76.47 |    27.9 |    67.1 |                   
  client.ts        |    67.1 |    75.75 |   26.19 |    67.1 | ...40-148,150,154 
  types.ts         |       0 |        0 |       0 |       0 |                   
 src/components    |   94.36 |    89.47 |   88.88 |   94.36 |                   
  Layout3Col.tsx   |     100 |      100 |     100 |     100 |                   
  ...eSwitcher.tsx |   91.75 |    86.66 |   83.33 |   91.75 | 23-24,67-72       
 ...components/dag |   97.93 |    87.31 |      80 |   97.93 |                   
  ...agerModal.tsx |      98 |    70.96 |     100 |      98 | 10-11             
  DagTreeView.tsx  |     100 |    87.69 |   85.71 |     100 | ...25-126,136,173 
  ...tionPanel.tsx |   95.23 |      100 |   61.53 |   95.23 | 89-91,106-108     
 ...nents/entities |   96.19 |    83.33 |   84.21 |   96.19 |                   
  ...itorModal.tsx |    94.8 |    83.78 |      80 |    94.8 | ...37,274,284-287 
  ...kageModal.tsx |   98.61 |    82.35 |    92.3 |   98.61 | 52,56             
 ...omponents/feed |   97.12 |    92.59 |   89.58 |   97.12 |                   
  AudioPlayer.tsx  |     100 |      100 |   66.66 |     100 |                   
  FeedPanel.tsx    |   91.02 |    79.41 |     100 |   91.02 | 15-17,37,58-60    
  InputBar.tsx     |   98.59 |    90.56 |   85.71 |   98.59 | 47,53             
  ...ageBubble.tsx |   96.77 |    93.54 |   91.66 |   96.77 | ...07,198,242-244 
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
 src/store         |   94.19 |    77.16 |    92.5 |   94.19 |                   
  sessionStore.ts  |   94.19 |    77.16 |    92.5 |   94.19 | ...98-399,416-417 
 src/themes        |   98.33 |    94.23 |     100 |   98.33 |                   
  loader.ts        |     100 |       95 |     100 |     100 | 41                
  registry.ts      |   97.29 |    93.75 |     100 |   97.29 | 74-75             
 src/utils         |   97.77 |    89.65 |     100 |   97.77 |                   
  mergePatch.ts    |   95.91 |    90.47 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |     90.9 |     100 |     100 | 11,18             
  stage.ts         |    98.7 |     90.8 |     100 |    98.7 | 95                
  tagParser.ts     |   96.72 |    84.84 |     100 |   96.72 | 48-49,138-139     
  treeLayout.ts    |     100 |      100 |     100 |     100 |                   
-------------------|---------|----------|---------|---------|-------------------
```
