# TEST REPORT — Jalon M7 · v1.2.0-bgm

*Moteur BGM adaptatif : résolution sémantique CPU, `bgm_cue`, lecteur WebAudio (crossfade, auto-ducking), forge musicale ACE-Step dans Pause & Forge, export de campagne*

| Champ | Valeur |
|---|---|
| Date d'exécution | pytest : 2026-11-16 05:28:27 +0100 · Vitest : 2026-11-16 05:28:10 +0100 · Playwright : 2026-11-16 05:29:22 +0100 |
| Version du jalon | `v1.2.0-bgm` (`backend.__version__` 1.2.0-bgm, `pyproject.toml` 1.2.0, `frontend/package.json` 1.2.0-bgm) |
| Spécification | `tech_specs/specs_v1.6.1.md` (§ 5.5, § 8.8, § 9.8) ; document de sprint archivé : `specs_bgm_v1.2.0.md` |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · RTX 4070 Ti SUPER 16 Go · Chromium headless (Playwright 1.56.1) |
| Services réels | llama-server b12032 + gemma-4-26B-A4B-it IQ4_NL (3 tests `test_real_*`, essai réel § 4) · bge-m3 ONNX CPU (DoD BGM-01, backend Playwright, essai réel) · Kokoro CPU (Playwright) · ComfyUI 0.45 + ACE-Step v1 3.5B (essai réel § 4) |
| Résultat backend | **129 passed in 48.31s** |
| Résultat frontend (Vitest) | **78 passed (78)** |
| Résultat navigateur (Playwright) | **10 passed (1.2m)** — 3 scénarios BGM + 3 thèmes + 4 MVP |
| Total | **217 tests — 217 PASS, 0 FAIL, 0 SKIP** |
| Couverture backend (`backend/`) | **95%** (lignes) |
| Couverture frontend (`frontend/src/`) | **95.6 %** lignes · 87.73 % branches · 81.81 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt) — llama-server réel sur 127.0.0.1:8080 (tests test_real_*), bge-m3 dans models/
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest -v -p no:cacheprovider --ignore=tests/e2e --cov=backend --cov-report=term-missing --junitxml=data/m7_junit.xml

# Frontend (dossier frontend/)
npx vitest run --coverage --reporter=verbose --reporter=json --outputFile.json=../data/m7_vitest.json
BGM_AUDIT_DIR=../tech_specs/v1.2.0-bgm_ui_audit PLAYWRIGHT_JUNIT_OUTPUT_NAME=../data/m7_pw_junit.xml npx playwright test --reporter=list,junit

# Essai réel (§ 4) — ComfyUI :8188 avec ACE-Step, llama-server configuré dans .env
.venv/Scripts/python tests/e2e/real_bgm_run.py
```

## 1. Tests exigés par la Definition of Done M7 (11 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_bgm_semantic_matching_cpu_zero_vram` | BGM-01 | `tests/test_bgm.py` | pytest | ✅ PASS | 2.945 |
| 2 | `test_bgm_hysteresis_avoids_thrashing` | BGM-01 | `tests/test_bgm.py` | pytest | ✅ PASS | 0.034 |
| 3 | `test_sidecar_emits_bgm_cue_on_scene_change` | BGM-02 | `tests/test_bgm.py` | pytest | ✅ PASS | 0.370 |
| 4 | `test_bgm_respects_module_toggle_and_pure_mode` | BGM-02 | `tests/test_bgm.py` | pytest | ✅ PASS | 0.378 |
| 5 | `test_bgm_player_crossfades_on_cue_change` | BGM-03 | `frontend/src/__tests__/bgm.test.tsx` | vitest | ✅ PASS | 0.083 |
| 6 | `test_bgm_auto_ducking_lowers_volume_during_tts` | BGM-03 | `frontend/src/__tests__/bgm.test.tsx` | vitest | ✅ PASS | 0.627 |
| 7 | `test_forge_bgm_workflow_and_fallback_when_no_audio_model` | BGM-04 | `tests/test_bgm_forge.py` | pytest | ✅ PASS | 0.371 |
| 8 | `test_campaign_export_reimport_includes_bgm_assets` | BGM-04 | `tests/test_bgm_forge.py` | pytest | ✅ PASS | 0.275 |
| 9 | `bgm_cue au changement de scène, lecture WebAudio, auto-ducking pendant le TTS et Quick-Load` | BGM-05 | `frontend/e2e/bgm.spec.ts` | playwright | ✅ PASS | 6.501 |
| 10 | `Barre BGM en classic / jrpg-vn, clair / sombre — captures` | BGM-05 | `frontend/e2e/bgm.spec.ts` | playwright | ✅ PASS | 4.027 |
| 11 | `Forge d'une boucle musicale via la modale Pause & Forge, indexée pour la scène` | BGM-05 | `frontend/e2e/bgm.spec.ts` | playwright | ✅ PASS | 5.348 |

> `test_bgm_semantic_matching_cpu_zero_vram` utilise le vrai bge-m3 (requêtes de scène en français, tags anglais) et vérifie par NVML qu'aucun contexte GPU n'est ouvert. Dans `functional.spec.ts` (M5), seuls le décompte « 7/7 modules optionnels » et la liste des modules coupés en mode pur ont changé, du fait du nouveau module F-BGM ; aucun sélecteur n'a été modifié.

## 2. Tests complémentaires M6 (5 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_bgm_manifest_validation_cache_and_scoring` | BGM-01 | `tests/test_bgm.py` | pytest | ✅ PASS | 0.029 |
| 2 | `test_bgm_endpoints_catalog_active_and_traversal` | BGM-01 | `tests/test_bgm.py` | pytest | ✅ PASS | 0.209 |
| 3 | `test_bgm_cue_event_and_quick_load_drive_the_track` | BGM-02 / BGM-03 (UI) | `frontend/src/__tests__/bgm.test.tsx` | vitest | ✅ PASS | 0.171 |
| 4 | `test_forge_modal_bgm_section_submits_music_loop` | BGM-04 (UI) | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 1.157 |
| 5 | `test_forge_modal_bgm_unavailable_without_audio_model` | BGM-04 (UI) | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.144 |

## 3. Non-régression M0 → M5 (201 exécutions)

| # | Test | Ticket d'origine | Fichier | Runner | Statut | Temps (s) |
|---|---|---|---|---|---|---|
| 1 | `test_campaign_export_and_reimport_roundtrip` | MVP-02 | `tests/test_campaign_backup.py` | pytest | ✅ PASS | 0.817 |
| 2 | `test_campaign_import_rejects_corrupt_or_incompatible_archives` | MVP-02 | `tests/test_campaign_backup.py` | pytest | ✅ PASS | 0.569 |
| 3 | `test_config_load_valid` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.090 |
| 4 | `test_config_hot_reload` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.094 |
| 5 | `test_config_watcher_detects_file_change` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.046 |
| 6 | `test_config_invalid_json_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.114 |
| 7 | `test_config_missing_file_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.092 |
| 8 | `test_config_schema_invalid_fallback` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.096 |
| 9 | `test_config_startup_fails_fast_on_invalid_matrix` | CORE-01 | `tests/test_config.py` | pytest | ✅ PASS | 0.023 |
| 10 | `test_critic_optimistic_stream_interruption` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.145 |
| 11 | `test_tts_holds_until_critic_pass` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.394 |
| 12 | `test_rejected_draft_saved_in_xray` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.169 |
| 13 | `test_critic_grammar_enforces_categorized_violations` | MOD-D1 | `tests/test_critic.py` | pytest | ✅ PASS | 0.001 |
| 14 | `test_sqlite_runs_in_wal_mode` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.014 |
| 15 | `test_dag_linear_ancestors` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.045 |
| 16 | `test_node_states_decoupled_commit` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.038 |
| 17 | `test_sidecar_failure_clones_parent_state` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.030 |
| 18 | `test_root_node_uniqueness_constraint` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.027 |
| 19 | `test_missing_parent_raises_integrity_error_mapped_to_404` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.123 |
| 20 | `test_node_type_invariants_enforced_in_sql` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.023 |
| 21 | `test_session_creation_bootstraps_committed_root_node` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.070 |
| 22 | `test_session_bootstrap_is_atomic` | CORE-02 | `tests/test_dag.py` | pytest | ✅ PASS | 0.015 |
| 23 | `test_json_diff_detects_nested_changes` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.535 |
| 24 | `test_meta_pin_injected_across_branches` | DAG-04 | `tests/test_dag_tools.py` | pytest | ✅ PASS | 0.294 |
| 25 | `test_lightweight_tree_projection` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.109 |
| 26 | `test_actions_locked_when_sidecar_pending` | DAG-01 | `tests/test_dag_tree.py` | pytest | ✅ PASS | 0.179 |
| 27 | `test_entity_crud_and_agenda_validation` | MOD-A1 | `tests/test_entities.py` | pytest | ✅ PASS | 0.295 |
| 28 | `test_inline_edit_creates_sibling` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.304 |
| 29 | `test_prevent_duplicate_root_node` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.129 |
| 30 | `test_fork_creates_labeled_branch_anchor` | DAG-02 | `tests/test_fork_edit.py` | pytest | ✅ PASS | 0.142 |
| 31 | `test_handoff_export_contains_schema` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.104 |
| 32 | `test_handoff_import_strips_markdown_and_validates` | MOD-A2 | `tests/test_handoff.py` | pytest | ✅ PASS | 0.159 |
| 33 | `test_lancedb_cpu_embedding_zero_vram` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.159 |
| 34 | `test_rag_strict_branch_isolation` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.156 |
| 35 | `test_rag_empty_lineage_short_circuits` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.032 |
| 36 | `test_real_bge_m3_cpu_embedding` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 2.242 |
| 37 | `test_rag_filter_escapes_quotes` | CORE-04 | `tests/test_memory_store.py` | pytest | ✅ PASS | 0.042 |
| 38 | `test_hot_toggle_all_modules_off_runs_cleanly` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.460 |
| 39 | `test_module_routing_hot_switch_local_cloud_manual` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.242 |
| 40 | `test_router_circuit_breaker_skips_dead_endpoint[False]` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.031 |
| 41 | `test_router_circuit_breaker_skips_dead_endpoint[True]` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.032 |
| 42 | `test_toggle_endpoints_report_breaker_and_reset` | MVP-01 | `tests/test_module_controls.py` | pytest | ✅ PASS | 0.084 |
| 43 | `test_multi_roll_creates_m_sibling_nodes` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.515 |
| 44 | `test_multi_roll_omits_fixed_slot_for_parallel_dispatch` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.197 |
| 45 | `test_multi_roll_defaults_to_three_on_cloud` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.126 |
| 46 | `test_multi_roll_locks` | DAG-03 | `tests/test_multi_roll.py` | pytest | ✅ PASS | 0.109 |
| 47 | `test_process_lifecycle_manager_sigterm_and_relaunch` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 2.448 |
| 48 | `test_lifecycle_adopts_external_llama_server` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.525 |
| 49 | `test_pause_and_forge_returns_409_when_sidecar_pending` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.080 |
| 50 | `test_pause_and_forge_end_to_end_with_fake_comfyui` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 1.305 |
| 51 | `test_sprite_layers_cutout_and_regions` | MM-04 | `tests/test_pause_and_forge.py` | pytest | ✅ PASS | 0.492 |
| 52 | `test_prefix_cache_header_consistency` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.115 |
| 53 | `test_role_directive_placement_at_tail` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.106 |
| 54 | `test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.083 |
| 55 | `test_budget_evicts_only_oldest_history` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.099 |
| 56 | `test_oversized_tail_tightens_history_with_warning` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.079 |
| 57 | `test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.073 |
| 58 | `test_overrides_are_merged_into_effective_world_state` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.072 |
| 59 | `test_llama_server_token_counter_exact_cached_and_fallback` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.008 |
| 60 | `test_token_counter_circuit_breaker_skips_unreachable_server` | ORCH-01 | `tests/test_prompt_builder.py` | pytest | ✅ PASS | 0.007 |
| 61 | `test_real_gbnf_grammars_compile_and_constrain` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 8.885 |
| 62 | `test_jsonl_gbnf_stream_parser_real_llama` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 7.151 |
| 63 | `test_real_prefix_cache_reuse` | MM-01 (llama-server réel) | `tests/test_real_llama.py` | pytest | ✅ PASS | 0.568 |
| 64 | `test_router_local_slot_and_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.028 |
| 65 | `test_router_omits_id_slot_when_slot_is_null` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.023 |
| 66 | `test_router_automatic_fallback_on_timeout` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 67 | `test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.031 |
| 68 | `test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED]` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.027 |
| 69 | `test_router_fallback_on_invalid_gbnf` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.035 |
| 70 | `test_router_null_fallback_returns_error_envelope` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 71 | `test_router_unknown_and_non_llm_modules` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 72 | `test_envelope_metrics_capture` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.071 |
| 73 | `test_cloud_injects_jsonl_directive_at_tail` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.024 |
| 74 | `test_cloud_missing_api_key_falls_back` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.025 |
| 75 | `test_llama_chat_template_fetched_once_and_cached` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.031 |
| 76 | `test_llama_chat_template_falls_back_to_raw_prompt` | CORE-03 | `tests/test_router.py` | pytest | ✅ PASS | 0.031 |
| 77 | `test_stream_local_yields_deltas_then_envelope` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.025 |
| 78 | `test_stream_falls_back_before_first_chunk` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.037 |
| 79 | `test_stream_interruption_midway_does_not_fall_back` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.025 |
| 80 | `test_stream_consumer_close_releases_upstream` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.024 |
| 81 | `test_stream_null_fallback_error_envelope` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.024 |
| 82 | `test_stream_cloud_primary_injects_jsonl_directive` | ORCH-02 | `tests/test_router_stream.py` | pytest | ✅ PASS | 0.024 |
| 83 | `test_sidecar_json_merge_patch_rfc7396` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.168 |
| 84 | `test_sidecar_status_transition_to_committed` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.285 |
| 85 | `test_pacing_directive_injected_in_next_turn` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.207 |
| 86 | `test_merge_patch_rejects_mutable_arrays` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.162 |
| 87 | `test_sidecar_failed_clones_parent_state_in_node_states[timeout]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.693 |
| 88 | `test_sidecar_failed_clones_parent_state_in_node_states[provider_error]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.187 |
| 89 | `test_sidecar_failed_clones_parent_state_in_node_states[invalid_json]` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.192 |
| 90 | `test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.269 |
| 91 | `test_agenda_deltas_accept_entity_qualified_ids` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.001 |
| 92 | `test_scene_cue_carried_across_lineage` | MOD-E1 | `tests/test_sidecar.py` | pytest | ✅ PASS | 0.303 |
| 93 | `test_lineage_projection_keeps_stage_cues_only` | MM-03 (régression Playwright) | `tests/test_stage_projection.py` | pytest | ✅ PASS | 0.178 |
| 94 | `test_state_override_endpoint_persists_entities_overrides` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.129 |
| 95 | `test_state_override_validation` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.118 |
| 96 | `test_apply_merge_patch_rfc7396` | UI-02 | `tests/test_state_override.py` | pytest | ✅ PASS | 0.001 |
| 97 | `test_sublimator_preserves_user_intent_and_stores_both_texts` | MOD-B1 | `tests/test_sublimator.py` | pytest | ✅ PASS | 0.380 |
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
| 109 | `test_jsonl_parser_reference_edge_cases[redundant_stage_cues]` | MM-01 | `tests/test_tag_parser.py` | pytest | ✅ PASS | 0.002 |
| 110 | `test_custom_theme_endpoint_validates_and_ignores_malformed` | THEME-05 | `tests/test_themes.py` | pytest | ✅ PASS | 0.096 |
| 111 | `test_theme_package_schema_round_trip` | THEME-05 | `tests/test_themes.py` | pytest | ✅ PASS | 0.001 |
| 112 | `test_tts_cpu_inference_zero_vram` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 1.882 |
| 113 | `test_tts_voice_mapping_per_character` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 0.230 |
| 114 | `test_tts_text_cleaning` | MM-02 | `tests/test_tts.py` | pytest | ✅ PASS | 0.001 |
| 115 | `test_optimistic_streaming_with_critic_retry` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.240 |
| 116 | `test_npc_initiative_null_input` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.143 |
| 117 | `test_sse_emits_typed_events_without_raw_json_leaks` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.150 |
| 118 | `test_empty_response_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.117 |
| 119 | `test_client_disconnect_rolls_back` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.081 |
| 120 | `test_turn_concurrency_and_state_guards` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.109 |
| 121 | `test_critic_unavailable_or_exhausted_keeps_last_draft` | ORCH-02 | `tests/test_turns.py` | pytest | ✅ PASS | 0.288 |
| 122 | `test_audio_plays_only_after_tts_release` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.225 |
| 123 | `test_audio_never_requested_when_tts_withheld` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.055 |
| 124 | `test_audio_sequences_segments_and_exposes_speaking_character` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.342 |
| 125 | `test_audio_reports_server_refusal` | MM-02 | `frontend/src/__tests__/audio.test.tsx` | vitest | ✅ PASS | 0.092 |
| 126 | `test_campaign_manager_exports_and_imports` | MVP-02 | `frontend/src/__tests__/campaign.test.tsx` | vitest | ✅ PASS | 0.798 |
| 127 | `test_campaign_manager_reports_rejected_archive` | MVP-02 | `frontend/src/__tests__/campaign.test.tsx` | vitest | ✅ PASS | 0.473 |
| 128 | `test_execute_turn_reassembles_sse_frames_across_chunks` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.028 |
| 129 | `test_execute_turn_surfaces_http_errors` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.003 |
| 130 | `test_rest_calls_hit_proxied_backend_paths` | UI-01 | `frontend/src/__tests__/client.test.ts` | vitest | ✅ PASS | 0.001 |
| 131 | `test_live_turn_tts_waits_for_critic_pass` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.217 |
| 132 | `test_live_turn_tts_withheld_after_repeated_rejections` | MOD-D1 | `frontend/src/__tests__/critic.test.tsx` | vitest | ✅ PASS | 0.062 |
| 133 | `test_dag_tree_renders_large_tree_and_highlights_active_lineage` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.277 |
| 134 | `test_dag_tree_layout_handles_deep_lineage_without_recursion` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.125 |
| 135 | `test_dag_tree_zoom_pan_and_recenter_on_active_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.193 |
| 136 | `test_dag_tree_quick_load_on_click` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.252 |
| 137 | `test_dag_tree_locks_actions_for_pending_node` | DAG-01 | `frontend/src/__tests__/dag.test.tsx` | vitest | ✅ PASS | 0.140 |
| 138 | `test_branch_diff_modal_renders_nested_changes` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.716 |
| 139 | `test_pin_fact_from_message_and_toggle_injection` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.426 |
| 140 | `test_pin_uses_text_selected_inside_the_message` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.137 |
| 141 | `test_meta_pins_loaded_with_session` | DAG-04 | `frontend/src/__tests__/diff_pins.test.tsx` | vitest | ✅ PASS | 0.077 |
| 142 | `test_entity_editor_isolates_sections_and_validates_agendas` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 2.003 |
| 143 | `test_entity_editor_soft_delete_and_update` | MOD-A1 | `frontend/src/__tests__/entities.test.tsx` | vitest | ✅ PASS | 0.412 |
| 144 | `test_forge_modal_reports_sidecar_conflict` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.734 |
| 145 | `test_forge_modal_tracks_steps_and_refreshes_stage` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 1.475 |
| 146 | `test_forge_helpers` | MM-04 | `frontend/src/__tests__/forge.test.tsx` | vitest | ✅ PASS | 0.001 |
| 147 | `test_message_bubble_inline_edit_creates_sibling` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.581 |
| 148 | `test_replay_edited_input_runs_turn_from_parent` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.211 |
| 149 | `test_root_and_state_override_messages_are_not_editable` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.135 |
| 150 | `test_fork_here_creates_labeled_branch_and_is_locked_when_pending` | DAG-02 | `frontend/src/__tests__/fork_edit.test.tsx` | vitest | ✅ PASS | 0.547 |
| 151 | `test_prompt_package_export_and_one_click_copy` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 1.092 |
| 152 | `test_prompt_package_import_reports_exact_key_then_succeeds` | MOD-A2 | `frontend/src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 0.487 |
| 153 | `test_layout3col_renders_three_fixed_columns` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.164 |
| 154 | `test_layout3col_switches_visible_panel_on_narrow_screens` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.172 |
| 155 | `test_store_active_node_change_syncs_all_panels` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.278 |
| 156 | `test_store_ignores_stale_selection` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.042 |
| 157 | `test_submit_turn_streams_live_events_then_selects_committed_node` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.527 |
| 158 | `test_parse_sse_frames_keeps_incomplete_tail` | UI-01 | `frontend/src/__tests__/layout.test.tsx` | vitest | ✅ PASS | 0.001 |
| 159 | `test_module_control_panel_hot_toggles_and_routing` | MVP-01 | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 1.402 |
| 160 | `test_pure_mode_hides_stage_audio_and_sublimator` | MVP-01 | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 0.527 |
| 161 | `test_module_panel_reports_errors_and_open_breakers` | MVP-01 | `frontend/src/__tests__/modules.test.tsx` | vitest | ✅ PASS | 0.275 |
| 162 | `test_multi_roll_selector_shows_m_candidates_and_explores_choice` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 1.333 |
| 163 | `test_multi_roll_locked_when_active_node_pending` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.263 |
| 164 | `test_multi_roll_reports_total_failure` | DAG-03 | `frontend/src/__tests__/multi_roll.test.tsx` | vitest | ✅ PASS | 0.233 |
| 165 | `test_pending_node_is_polled_until_sidecar_commits` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.770 |
| 166 | `test_commit_racing_parallel_reads_does_not_leave_actions_locked` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.189 |
| 167 | `test_failed_sidecar_is_reported_in_xray` | MOD-E1 | `frontend/src/__tests__/sidecar.test.tsx` | vitest | ✅ PASS | 0.177 |
| 168 | `test_stage_renders_active_characters_and_fallback_expression` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.057 |
| 169 | `test_stage_expression_image_error_falls_back_to_neutral` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.015 |
| 170 | `test_stage_cues_enter_update_exit_across_lineage` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.002 |
| 171 | `test_stage_follows_lineage_scene_and_tts_speaker` | MM-03 | `frontend/src/__tests__/stage.test.tsx` | vitest | ✅ PASS | 0.398 |
| 172 | `test_input_bar_sublimation_preview_edit_and_send_both_texts` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.588 |
| 173 | `test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.128 |
| 174 | `test_input_bar_sublimator_disabled_bypass` | MOD-B1 | `frontend/src/__tests__/sublimator.test.tsx` | vitest | ✅ PASS | 1.087 |
| 175 | `test_tag_parser_reference_case_gbnf_conforming_stream` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.016 |
| 176 | `test_tag_parser_reference_case_stage_and_dialogue_dispatch` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 177 | `test_tag_parser_reference_case_markdown_code_fences` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 178 | `test_tag_parser_reference_case_crlf_multi_object_and_prose` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 179 | `test_tag_parser_reference_case_truncated_and_malformed` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.001 |
| 180 | `test_tag_parser_reference_case_redundant_stage_cues` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.002 |
| 181 | `test_tag_parser_never_leaks_raw_json_or_fences` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.003 |
| 182 | `test_tag_parser_buffers_until_line_completion` | MM-01 | `frontend/src/__tests__/tagParser.test.ts` | vitest | ✅ PASS | 0.000 |
| 183 | `test_theme_registry_and_persistence` | THEME-01 / 03 / 05 | `frontend/src/__tests__/themes.test.tsx` | vitest | ✅ PASS | 0.015 |
| 184 | `test_light_dark_mode_toggles_data_mode_attribute` | THEME-01 / 03 / 05 | `frontend/src/__tests__/themes.test.tsx` | vitest | ✅ PASS | 0.002 |
| 185 | `test_jrpg_vn_theme_renders_speaker_nameplate_and_vn_stage` | THEME-01 / 03 / 05 | `frontend/src/__tests__/themes.test.tsx` | vitest | ✅ PASS | 0.979 |
| 186 | `test_custom_theme_injected_in_registry` | THEME-01 / 03 / 05 | `frontend/src/__tests__/themes.test.tsx` | vitest | ✅ PASS | 0.636 |
| 187 | `test_theme_tokens_meet_wcag_aa` | THEME-02 | `frontend/src/__tests__/theme_contrast.test.ts` | vitest | ✅ PASS | 0.005 |
| 188 | `test_state_editor_creates_state_override_node` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.699 |
| 189 | `test_entities_overrides_persisted` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.393 |
| 190 | `test_state_editor_blocks_invalid_json_and_highlights_error` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.266 |
| 191 | `test_state_editor_rejects_arrays_and_initial_key_deletion` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.284 |
| 192 | `test_prompt_viewer_colors_blocks_and_counts_tokens` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.031 |
| 193 | `test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.021 |
| 194 | `test_merge_diff_roundtrip_rfc7396` | UI-02 | `frontend/src/__tests__/xray.test.tsx` | vitest | ✅ PASS | 0.001 |
| 195 | `Test 1 — Layout 3 colonnes, tours SSE, DAG, Fork, édition inline et State Diff` | v1.0.0-MVP (Playwright) | `frontend/e2e/functional.spec.ts` | playwright | ✅ PASS | 10.194 |
| 196 | `Test 2 — Stage Visual Novel (calques, assombrissement, décor) et lecteur TTS après validation Critic` | v1.0.0-MVP (Playwright) | `frontend/e2e/functional.spec.ts` | playwright | ✅ PASS | 10.891 |
| 197 | `Test 3 — Panneau Modules : mode pur à chaud, tour sans Sidecar, réactivation` | v1.0.0-MVP (Playwright) | `frontend/e2e/functional.spec.ts` | playwright | ✅ PASS | 6.136 |
| 198 | `Test 4 — Export .zip réel et réimport de la campagne via CampaignManagerModal` | v1.0.0-MVP (Playwright) | `frontend/e2e/functional.spec.ts` | playwright | ✅ PASS | 5.540 |
| 199 | `Bascule à chaud thème × mode, sans interrompre le stream SSE ni la lecture TTS` | THEME-04 / THEME-05 (Playwright) | `frontend/e2e/themes.spec.ts` | playwright | ✅ PASS | 6.782 |
| 200 | `Audit visuel comparatif 2×2 — classic / jrpg-vn × sombre / clair` | THEME-04 / THEME-05 (Playwright) | `frontend/e2e/themes.spec.ts` | playwright | ✅ PASS | 6.321 |
| 201 | `Thème externe data/themes/*.json : chargé, listé, appliqué en clair et en sombre` | THEME-04 / THEME-05 (Playwright) | `frontend/e2e/themes.spec.ts` | playwright | ✅ PASS | 0.462 |

## 4. Essais en environnement réel (hors pytest / Vitest / Playwright)

Matériel : RTX 4070 Ti SUPER 16 Go · 32 Go RAM.
- **Moteurs :** llama-server b12032 (gemma-4-26B-A4B-it IQ4_NL, `--parallel 2 --ctx-size 24576`, KV q8_0), bge-m3
  ONNX (CPU), ComfyUI 0.45 avec ACE-Step v1 3.5B (`ace_step_v1_3.5b.safetensors`, 7,7 Go, téléchargé pour ce sprint).
- **Script :** `tests/e2e/real_bgm_run.py`. Le backend tourne sur données isolées (`data/real_bgm/`) et possède
  llama-server.
- **Artefacts versionnés :** `real_bgm_results.json` (second essai) et `ace_step_forged_loop.ogg`, la boucle forgée
  à écouter.

### 4.1 Forge musicale réelle (BGM-04)

| Étape | Essai 1 | Essai 2 | Détail |
|---|---|---|---|
| `stop_llm` | 0,87 s | 0,87 s | TerminateProcess du llama-server possédé par le backend |
| `wait_vram` | 0,03 s | 0,03 s | 1,91 / 1,80 Gio au premier échantillon (seuil 2,0 Gio) |
| `bgm:Boutique de Julien, nuit pluvieuse` | 10,9 s | 8,9 s | ACE-Step, 30 s demandées, 50 pas : boucle de 28,91 s (fondu queue → tête de 1 s), OGG Vorbis 639 Ko / 643 Ko |
| `comfy_free` | 0,00 s | 0,00 s | `POST /free` |
| `relaunch_llm` | 15,4 s | 14,5 s | relance + `/health` 200 |
| **Total** | **28,1 s** | **25,1 s** | statut `succeeded` publié après la relance |

- **VRAM pendant la forge :** ComfyUI culmine à 7,5 Gio dédiés (ACE-Step). Hors forge, llama-server culmine à
  13,63 Gio dédiés, avec 0,17 Gio de mémoire partagée. La carte entière, bureau compris, culmine à 15,48 Gio.
- **Détection :** `GET /system/forge-status` renvoie `audio_checkpoint = ace_step_v1_3.5b.safetensors`, détecté via
  `/object_info/CheckpointLoaderSimple`.

### 4.2 Résolution `bgm_cue` sur tours réels (BGM-01 / BGM-02)

| Tour (gemma-4 réel) | Durée du flux | Scène posée par le World Updater | Fin du flux SSE | Piste |
|---|---|---|---|---|
| « J'entre dans la boutique de Julien par une nuit pluvieuse… » | 10,4 s | « Boutique de Julien, nuit » | `tts_release`, `turn_committed`, **`bgm_cue`** | piste forgée, raison `initial`, similarité bge-m3 0,80, score 0,85 |
| « Je m'approche du comptoir et je salue Julien à voix basse. » | 19,8 s | inchangée | `critic_verdict`, `tts_release`, `turn_committed` (aucun `bgm_cue`) | même piste, raison `hysteresis` |

La durée du flux inclut l'attente du Sidecar pour `bgm_cue`. Le frontend finalise pourtant le tour dès
`turn_committed`. Le 2e tour compte une ré-inférence Critic.

### 4.3 Défaut révélé par le premier essai réel et corrigé

Au premier essai, la scène restait `null`, donc aucune musique. La consigne du World Updater (Gate M5 : « scene_changed
seulement si l'action quitte le lieu ») ne permettait jamais d'**établir** une première scène, puisque le joueur entrait
dans le lieu de départ. Le World Updater ignorait d'ailleurs le décor courant.

Correctif : une directive « décor courant » est désormais placée au Bloc 5 du World Updater :
- *Décor courant : « … »* ;
- ou, si aucun décor n'est établi, *pose scene_changed = true avec le libellé du lieu*.

Le second essai valide la chaîne complète. Un test de non-régression vérifie le contenu de la directive au 1er et au
2e tour.


## 5. Sortie console complète — pytest (non tronquée)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: C:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 129 items

tests/test_bgm.py::test_bgm_semantic_matching_cpu_zero_vram PASSED       [  0%]
tests/test_bgm.py::test_bgm_hysteresis_avoids_thrashing PASSED           [  1%]
tests/test_bgm.py::test_bgm_manifest_validation_cache_and_scoring PASSED [  2%]
tests/test_bgm.py::test_bgm_endpoints_catalog_active_and_traversal PASSED [  3%]
tests/test_bgm.py::test_sidecar_emits_bgm_cue_on_scene_change PASSED     [  3%]
tests/test_bgm.py::test_bgm_respects_module_toggle_and_pure_mode PASSED  [  4%]
tests/test_bgm_forge.py::test_forge_bgm_workflow_and_fallback_when_no_audio_model PASSED [  5%]
tests/test_bgm_forge.py::test_campaign_export_reimport_includes_bgm_assets PASSED [  6%]
tests/test_campaign_backup.py::test_campaign_export_and_reimport_roundtrip PASSED [  6%]
tests/test_campaign_backup.py::test_campaign_import_rejects_corrupt_or_incompatible_archives PASSED [  7%]
tests/test_config.py::test_config_load_valid PASSED                      [  8%]
tests/test_config.py::test_config_hot_reload PASSED                      [  9%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [ 10%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [ 10%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [ 11%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [ 12%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [ 13%]
tests/test_critic.py::test_critic_optimistic_stream_interruption PASSED  [ 13%]
tests/test_critic.py::test_tts_holds_until_critic_pass PASSED            [ 14%]
tests/test_critic.py::test_rejected_draft_saved_in_xray PASSED           [ 15%]
tests/test_critic.py::test_critic_grammar_enforces_categorized_violations PASSED [ 16%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 17%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 17%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 18%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 19%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 20%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 20%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 21%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 22%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 23%]
tests/test_dag_tools.py::test_json_diff_detects_nested_changes PASSED    [ 24%]
tests/test_dag_tools.py::test_meta_pin_injected_across_branches PASSED   [ 24%]
tests/test_dag_tree.py::test_lightweight_tree_projection PASSED          [ 25%]
tests/test_dag_tree.py::test_actions_locked_when_sidecar_pending PASSED  [ 26%]
tests/test_entities.py::test_entity_crud_and_agenda_validation PASSED    [ 27%]
tests/test_fork_edit.py::test_inline_edit_creates_sibling PASSED         [ 27%]
tests/test_fork_edit.py::test_prevent_duplicate_root_node PASSED         [ 28%]
tests/test_fork_edit.py::test_fork_creates_labeled_branch_anchor PASSED  [ 29%]
tests/test_handoff.py::test_handoff_export_contains_schema PASSED        [ 30%]
tests/test_handoff.py::test_handoff_import_strips_markdown_and_validates PASSED [ 31%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 31%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 32%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 33%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding PASSED        [ 34%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 34%]
tests/test_module_controls.py::test_hot_toggle_all_modules_off_runs_cleanly PASSED [ 35%]
tests/test_module_controls.py::test_module_routing_hot_switch_local_cloud_manual PASSED [ 36%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[False] PASSED [ 37%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[True] PASSED [ 37%]
tests/test_module_controls.py::test_toggle_endpoints_report_breaker_and_reset PASSED [ 38%]
tests/test_multi_roll.py::test_multi_roll_creates_m_sibling_nodes PASSED [ 39%]
tests/test_multi_roll.py::test_multi_roll_omits_fixed_slot_for_parallel_dispatch PASSED [ 40%]
tests/test_multi_roll.py::test_multi_roll_defaults_to_three_on_cloud PASSED [ 41%]
tests/test_multi_roll.py::test_multi_roll_locks PASSED                   [ 41%]
tests/test_pause_and_forge.py::test_process_lifecycle_manager_sigterm_and_relaunch PASSED [ 42%]
tests/test_pause_and_forge.py::test_lifecycle_adopts_external_llama_server PASSED [ 43%]
tests/test_pause_and_forge.py::test_pause_and_forge_returns_409_when_sidecar_pending PASSED [ 44%]
tests/test_pause_and_forge.py::test_pause_and_forge_end_to_end_with_fake_comfyui PASSED [ 44%]
tests/test_pause_and_forge.py::test_sprite_layers_cutout_and_regions PASSED [ 45%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 46%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 47%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 48%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 48%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 49%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 50%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 51%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 51%]
tests/test_prompt_builder.py::test_token_counter_circuit_breaker_skips_unreachable_server PASSED [ 52%]
tests/test_real_llama.py::test_real_gbnf_grammars_compile_and_constrain PASSED [ 53%]
tests/test_real_llama.py::test_jsonl_gbnf_stream_parser_real_llama PASSED [ 54%]
tests/test_real_llama.py::test_real_prefix_cache_reuse PASSED            [ 55%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 55%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 56%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 57%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 58%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 58%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 59%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 60%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 61%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 62%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 62%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 63%]
tests/test_router.py::test_llama_chat_template_fetched_once_and_cached PASSED [ 64%]
tests/test_router.py::test_llama_chat_template_falls_back_to_raw_prompt PASSED [ 65%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 65%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 66%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 67%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 68%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 68%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 69%]
tests/test_sidecar.py::test_sidecar_json_merge_patch_rfc7396 PASSED      [ 70%]
tests/test_sidecar.py::test_sidecar_status_transition_to_committed PASSED [ 71%]
tests/test_sidecar.py::test_pacing_directive_injected_in_next_turn PASSED [ 72%]
tests/test_sidecar.py::test_merge_patch_rejects_mutable_arrays PASSED    [ 72%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[timeout] PASSED [ 73%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[provider_error] PASSED [ 74%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[invalid_json] PASSED [ 75%]
tests/test_sidecar.py::test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater PASSED [ 75%]
tests/test_sidecar.py::test_agenda_deltas_accept_entity_qualified_ids PASSED [ 76%]
tests/test_sidecar.py::test_scene_cue_carried_across_lineage PASSED      [ 77%]
tests/test_stage_projection.py::test_lineage_projection_keeps_stage_cues_only PASSED [ 78%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 79%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 79%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 80%]
tests/test_sublimator.py::test_sublimator_preserves_user_intent_and_stores_both_texts PASSED [ 81%]
tests/test_sublimator.py::test_sublimator_helpers PASSED                 [ 82%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 82%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 83%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 84%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 85%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 86%]
tests/test_tag_parser.py::test_jsonl_gbnf_stream_parser PASSED           [ 86%]
tests/test_tag_parser.py::test_jsonl_stage_and_dialogue_dispatch PASSED  [ 87%]
tests/test_tag_parser.py::test_jsonl_parser_ignores_markdown_code_fences PASSED [ 88%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose] PASSED [ 89%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[truncated_and_malformed] PASSED [ 89%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[redundant_stage_cues] PASSED [ 90%]
tests/test_themes.py::test_custom_theme_endpoint_validates_and_ignores_malformed PASSED [ 91%]
tests/test_themes.py::test_theme_package_schema_round_trip PASSED        [ 92%]
tests/test_tts.py::test_tts_cpu_inference_zero_vram PASSED               [ 93%]
tests/test_tts.py::test_tts_voice_mapping_per_character PASSED           [ 93%]
tests/test_tts.py::test_tts_text_cleaning PASSED                         [ 94%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 95%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 96%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 96%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 97%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 98%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 99%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [100%]

-- generated xml file: C:\Users\Jijax\projets\better-silly\data\m7_junit.xml --
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover   Missing
----------------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\assets.py                      132      7    95%   69, 119-120, 127, 156, 183, 203
backend\api\audio.py                       134      5    96%   107-109, 147, 185
backend\api\backup.py                       53      3    94%   35-36, 67
backend\api\config.py                       55      0   100%
backend\api\dag_tools.py                    59      0   100%
backend\api\entities.py                     95      3    97%   53, 154, 158
backend\api\guards.py                       14      0   100%
backend\api\modules.py                      17      0   100%
backend\api\nodes.py                        57      1    98%   80
backend\api\sessions.py                     31      4    87%   25-28
backend\api\turns.py                        85      1    99%   98
backend\config.py                          384     16    96%   193, 309, 323-330, 360-361, 400-401, 446-448, 460
backend\connectors\__init__.py               0      0   100%
backend\connectors\base.py                  72      5    93%   68, 72-73, 95, 101
backend\connectors\cloud_openai.py          68      3    96%   71, 102-103
backend\connectors\llama_cpp.py             98      7    93%   46, 53-54, 71, 102, 112, 156
backend\database.py                        416     28    93%   293, 439, 483-484, 510-511, 622, 625, 739, 742, 747, 755, 776, 781, 785, 788, 790, 792, 795, 797, 804-805, 841, 846, 849-850, 854, 858
backend\main.py                            134     22    84%   47-50, 59, 74-75, 80-87, 123-124, 134, 149-150, 160, 169
backend\memory\__init__.py                   0      0   100%
backend\memory\memory_store.py             111      5    95%   64, 85, 89, 137, 182
backend\models\__init__.py                   0      0   100%
backend\models\contracts.py                 72      4    94%   83-85, 88
backend\models\dag.py                      161      2    99%   144, 146
backend\modules\__init__.py                  0      0   100%
backend\modules\critic.py                   47      2    96%   59-60
backend\modules\pacing_controller.py        63      6    90%   82, 94-95, 98-100
backend\modules\sidecar.py                 146     20    86%   80-82, 92, 110-114, 120-122, 186, 190-192, 200-201, 212-213
backend\modules\sublimator.py               69      2    97%   100, 103
backend\modules\world_updater.py           108      0   100%
backend\multimodal\__init__.py               0      0   100%
backend\multimodal\bgm_engine.py           177      1    99%   47
backend\multimodal\comfy_bridge.py         584     49    92%   61-62, 66, 69, 72, 75, 78, 100, 103, 113, 130-131, 134-135, 140-146, 166-167, 203, 244, 248-249, 257, 265, 272-273, 283, 361, 421, 447-448, 450, 459, 467-470, 565-566, 720, 769-771, 808-810
backend\multimodal\tag_parser.py            98      4    96%   114-115, 126-127
backend\multimodal\tts_engine.py           134      4    97%   75, 81, 87, 158
backend\orchestrator\__init__.py             0      0   100%
backend\orchestrator\campaign.py           245     17    93%   129, 192, 198, 203-204, 221-222, 239, 249, 253-254, 265-266, 274, 303, 333, 350
backend\orchestrator\handoff.py             90      5    94%   79, 168-170, 173
backend\orchestrator\merge_patch.py         21      0   100%
backend\orchestrator\prompt_builder.py     173      2    99%   162, 328
backend\orchestrator\state_diff.py          38      0   100%
backend\orchestrator\tokens.py              48      2    96%   58, 72
backend\orchestrator\turn_pipeline.py      278     14    95%   161-162, 175-177, 195-199, 245-246, 351, 432
backend\router\__init__.py                   0      0   100%
backend\router\provider_router.py          193      5    97%   71, 87, 147, 235-236
backend\themes.py                           83      4    95%   34, 71, 104-105
----------------------------------------------------------------------
TOTAL                                     4844    253    95%
============================ 129 passed in 48.31s =============================
```

## 6. Sortie console complète — Playwright (non tronquée, journaux des serveurs de test retirés)

```text

Running 10 tests using 1 worker

  ok  1 [chromium] › e2e\bgm.spec.ts:43:1 › bgm_cue au changement de scène, lecture WebAudio, auto-ducking pendant le TTS et Quick-Load (6.5s)
  ok  2 [chromium] › e2e\bgm.spec.ts:76:1 › Barre BGM en classic / jrpg-vn, clair / sombre — captures (4.0s)
  ok  3 [chromium] › e2e\bgm.spec.ts:103:1 › Forge d'une boucle musicale via la modale Pause & Forge, indexée pour la scène (5.3s)
  ok  4 [chromium] › e2e\functional.spec.ts:25:1 › Test 1 — Layout 3 colonnes, tours SSE, DAG, Fork, édition inline et State Diff (10.2s)
  ok  5 [chromium] › e2e\functional.spec.ts:88:1 › Test 2 — Stage Visual Novel (calques, assombrissement, décor) et lecteur TTS après validation Critic (10.9s)
  ok  6 [chromium] › e2e\functional.spec.ts:139:1 › Test 3 — Panneau Modules : mode pur à chaud, tour sans Sidecar, réactivation (6.1s)
  ok  7 [chromium] › e2e\functional.spec.ts:185:1 › Test 4 — Export .zip réel et réimport de la campagne via CampaignManagerModal (5.5s)
  ok  8 [chromium] › e2e\themes.spec.ts:31:1 › Bascule à chaud thème × mode, sans interrompre le stream SSE ni la lecture TTS (6.8s)
  ok  9 [chromium] › e2e\themes.spec.ts:82:1 › Audit visuel comparatif 2×2 — classic / jrpg-vn × sombre / clair (6.3s)
  ok 10 [chromium] › e2e\themes.spec.ts:120:1 › Thème externe data/themes/*.json : chargé, listé, appliqué en clair et en sombre (462ms)

  10 passed (1.2m)
```

## 7. Sortie console complète — Vitest (non tronquée, codes couleur ANSI retirés)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/themes.test.tsx > THEME-01 — registre & polarité > test_theme_registry_and_persistence 15ms
 ✓ src/__tests__/themes.test.tsx > THEME-01 — registre & polarité > test_light_dark_mode_toggles_data_mode_attribute 2ms
 ✓ src/__tests__/bgm.test.tsx > BGM-03 — lecteur WebAudio > test_bgm_player_crossfades_on_cue_change 83ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_renders_three_fixed_columns 164ms
 ✓ src/__tests__/themes.test.tsx > THEME-03 — thème JRPG / Visual Novel > test_jrpg_vn_theme_renders_speaker_nameplate_and_vn_stage 979ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_renders_large_tree_and_highlights_active_lineage 277ms
 ✓ src/__tests__/layout.test.tsx > Layout3Col > test_layout3col_switches_visible_panel_on_narrow_screens 172ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_layout_handles_deep_lineage_without_recursion 125ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_message_bubble_inline_edit_creates_sibling 581ms
 ✓ src/__tests__/dag.test.tsx > DagTreeView > test_dag_tree_zoom_pan_and_recenter_on_active_node 193ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_active_node_change_syncs_all_panels 278ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_store_ignores_stale_selection 42ms
 ✓ src/__tests__/diff_pins.test.tsx > BranchDiffModal > test_branch_diff_modal_renders_nested_changes 716ms
 ✓ src/__tests__/bgm.test.tsx > BGM-03 — barre BGM & auto-ducking > test_bgm_auto_ducking_lowers_volume_during_tts 627ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_reports_sidecar_conflict 734ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_replay_edited_input_runs_turn_from_parent 211ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_creates_state_override_node 699ms
 ✓ src/__tests__/campaign.test.tsx > CampaignManagerModal > test_campaign_manager_exports_and_imports 798ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_quick_load_on_click 252ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_pending_node_is_polled_until_sidecar_commits 770ms
 ✓ src/__tests__/bgm.test.tsx > BGM-03 — barre BGM & auto-ducking > test_bgm_cue_event_and_quick_load_drive_the_track 171ms
 ✓ src/__tests__/themes.test.tsx > THEME-05 — thèmes externes > test_custom_theme_injected_in_registry 636ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_root_and_state_override_messages_are_not_editable 135ms
 ✓ src/__tests__/dag.test.tsx > Navigation DAG dans l'application > test_dag_tree_locks_actions_for_pending_node 140ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_commit_racing_parallel_reads_does_not_leave_actions_locked 189ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_fact_from_message_and_toggle_injection 426ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_export_and_one_click_copy 1092ms
 ✓ src/__tests__/sidecar.test.tsx > Sidecar (UI) > test_failed_sidecar_is_reported_in_xray 177ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_entities_overrides_persisted 393ms
 ✓ src/__tests__/layout.test.tsx > sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node 527ms
 ✓ src/__tests__/layout.test.tsx > parseSseFrames > test_parse_sse_frames_keeps_incomplete_tail 1ms
 ✓ src/__tests__/campaign.test.tsx > CampaignManagerModal > test_campaign_manager_reports_rejected_archive 473ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_blocks_invalid_json_and_highlights_error 266ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_pin_uses_text_selected_inside_the_message 137ms
 ✓ src/__tests__/diff_pins.test.tsx > Méta-pins > test_meta_pins_loaded_with_session 77ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_module_control_panel_hot_toggles_and_routing 1402ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_selector_shows_m_candidates_and_explores_choice 1333ms
 ✓ src/__tests__/fork_edit.test.tsx > MessageBubble > test_fork_here_creates_labeled_branch_and_is_locked_when_pending 547ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_preview_edit_and_send_both_texts 1588ms
 ✓ src/__tests__/handoff.test.tsx > PromptPackageModal > test_prompt_package_import_reports_exact_key_then_succeeds 487ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_locked_when_active_node_pending 263ms
 ✓ src/__tests__/xray.test.tsx > StateEditor > test_state_editor_rejects_arrays_and_initial_key_deletion 284ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_colors_blocks_and_counts_tokens 31ms
 ✓ src/__tests__/xray.test.tsx > PromptViewer > test_prompt_viewer_marks_estimates_and_handles_nodes_without_prompt 21ms
 ✓ src/__tests__/xray.test.tsx > mergePatch utils > test_merge_diff_roundtrip_rfc7396 1ms
 ✓ src/__tests__/multi_roll.test.tsx > MultiRollSelector > test_multi_roll_reports_total_failure 233ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_pure_mode_hides_stage_audio_and_sublimator 527ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_isolates_sections_and_validates_agendas 2003ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_tracks_steps_and_refreshes_stage 1475ms
 ✓ src/__tests__/modules.test.tsx > ModuleControlPanel > test_module_panel_reports_errors_and_open_breakers 275ms
 ✓ src/__tests__/entities.test.tsx > EntityEditorModal > test_entity_editor_soft_delete_and_update 412ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw 1128ms
 ✓ src/__tests__/theme_contrast.test.ts > THEME-02 / THEME-03 — contraste WCAG AA > test_theme_tokens_meet_wcag_aa 5ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_gbnf_conforming_stream 16ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_stage_and_dialogue_dispatch 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_markdown_code_fences 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_crlf_multi_object_and_prose 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_truncated_and_malformed 1ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_reference_case_redundant_stage_cues 2ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_never_leaks_raw_json_or_fences 3ms
 ✓ src/__tests__/tagParser.test.ts > tagParser.ts — cas de référence partagés avec le backend > test_tag_parser_buffers_until_line_completion 0ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_reassembles_sse_frames_across_chunks 28ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_execute_turn_surfaces_http_errors 3ms
 ✓ src/__tests__/client.test.ts > api.executeTurn > test_rest_calls_hit_proxied_backend_paths 1ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_renders_active_characters_and_fallback_expression 57ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_expression_image_error_falls_back_to_neutral 15ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_cues_enter_update_exit_across_lineage 2ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_bgm_section_submits_music_loop 1157ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_waits_for_critic_pass 217ms
 ✓ src/__tests__/critic.test.tsx > Signal TTS du Critic > test_live_turn_tts_withheld_after_repeated_rejections 62ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_plays_only_after_tts_release 225ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_never_requested_when_tts_withheld 55ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_modal_bgm_unavailable_without_audio_model 144ms
 ✓ src/__tests__/forge.test.tsx > Pause & Forge > test_forge_helpers 1ms
 ✓ src/__tests__/stage.test.tsx > Scène Visual Novel > test_stage_follows_lineage_scene_and_tts_speaker 398ms
 ✓ src/__tests__/sublimator.test.tsx > InputBar — Sublimateur > test_input_bar_sublimator_disabled_bypass 1087ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_sequences_segments_and_exposes_speaking_character 342ms
 ✓ src/__tests__/audio.test.tsx > Lecteur TTS > test_audio_reports_server_refusal 92ms

 Test Files  21 passed (21)
      Tests  78 passed (78)
   Start at  05:28:12
   Duration  9.30s (transform 1.64s, setup 14.38s, collect 16.10s, tests 28.53s, environment 44.53s, prepare 5.58s)

JSON report written to C:/Users/Jijax/projets/better-silly/data/m7_vitest.json
 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |    95.6 |    87.73 |   81.81 |    95.6 |                   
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
 ...omponents/feed |   97.05 |    92.33 |   90.74 |   97.05 |                   
  AudioPlayer.tsx  |     100 |      100 |   66.66 |     100 |                   
  BgmBar.tsx       |   96.51 |     90.9 |     100 |   96.51 | 13-14,22          
  FeedPanel.tsx    |   91.25 |    79.41 |     100 |   91.25 | 16-18,38,59-61    
  InputBar.tsx     |   98.59 |    90.56 |   85.71 |   98.59 | 47,53             
  ...ageBubble.tsx |   96.77 |    93.54 |   91.66 |   96.77 | ...07,198,242-244 
  ...lSelector.tsx |     100 |      100 |     100 |     100 |                   
 ...mponents/stage |   99.02 |     88.6 |      75 |   99.02 |                   
  ...terSprite.tsx |     100 |     92.3 |     100 |     100 | 37-40             
  ForgeModal.tsx   |   98.31 |    81.48 |   71.42 |   98.31 | 152,155,269,276   
  ...ovelStage.tsx |     100 |      100 |   77.77 |     100 |                   
 ...omponents/xray |    97.8 |    90.13 |    92.3 |    97.8 |                   
  ...DiffModal.tsx |   96.84 |    90.32 |     100 |   96.84 | 93-95             
  ...PinsPanel.tsx |     100 |      100 |      75 |     100 |                   
  ...trolPanel.tsx |   98.44 |    86.95 |     100 |   98.44 | 71-72             
  PromptViewer.tsx |    96.1 |      100 |     100 |    96.1 | 54-56             
  ...arSummary.tsx |     100 |    94.44 |     100 |     100 | 20                
  StateEditor.tsx  |   96.36 |    82.22 |      75 |   96.36 | 70,114-116        
  XRayPanel.tsx    |     100 |    97.22 |     100 |     100 | 23                
 src/store         |   94.39 |    77.69 |   92.68 |   94.39 |                   
  sessionStore.ts  |   94.39 |    77.69 |   92.68 |   94.39 | ...15-416,433-434 
 src/themes        |   98.33 |    94.23 |     100 |   98.33 |                   
  loader.ts        |     100 |       95 |     100 |     100 | 41                
  registry.ts      |   97.29 |    93.75 |     100 |   97.29 | 74-75             
 src/utils         |    95.8 |    87.42 |   96.55 |    95.8 |                   
  bgmPlayer.ts     |   92.82 |     81.6 |    92.3 |   92.82 | ...16-218,220-222 
  mergePatch.ts    |   95.91 |    90.47 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |    90.47 |     100 |     100 | 11,18             
  stage.ts         |    98.7 |     90.8 |     100 |    98.7 | 95                
  tagParser.ts     |   96.72 |    84.84 |     100 |   96.72 | 48-49,138-139     
  treeLayout.ts    |     100 |      100 |     100 |     100 |                   
-------------------|---------|----------|---------|---------|-------------------
```
