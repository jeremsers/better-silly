# TEST REPORT — Jalon M8 · v1.3.0-cognition

*Mémoire épistémique « Exocortex-Lite » : témoins et projections colorées, moteur hybride anti-bruit (lexical +
vecteur + GraphRAG 1-Hop), éviction du Bloc 4, cooldown P38, défragmentation de lignée, observabilité X-Ray*

| Champ | Valeur |
| --- | --- |
| Date d'exécution | 2026-11-16, entre 07:14 et 07:40 (+0100) |
| Version du jalon | `v1.3.0-cognition` (`backend.__version__` 1.3.0-cognition, `pyproject.toml` 1.3.0, `frontend/package.json` 1.3.0-cognition) |
| Spécification | `tech_specs/specs_v1.6.1.md` (§ 5.6, § 8.9, § 9.9) ; document de sprint archivé : `specs_v1.3.0_cognition.md` |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · RTX 4070 Ti SUPER 16 Go · Chromium headless (Playwright) |
| Services réels | llama-server b12032 + gemma-4-26B-A4B-it IQ4_NL (3 tests `test_real_*`, essais réels § 4) · bge-m3 ONNX CPU (backend Playwright, essais réels) · Kokoro CPU (Playwright, essais réels) |
| Résultat backend | **168 passed in 50.29s** |
| Résultat frontend (Vitest) | **83 passed (83)** |
| Résultat navigateur (Playwright) | **11 passed (1.4m)** — 1 scénario M8 + 3 BGM + 3 thèmes + 4 MVP ; + 1 spec sur moteurs réels (`playwright.real.config.ts`) |
| Total | **262 tests — 262 PASS, 0 FAIL, 0 SKIP** (+ 1 spec Playwright réelle, PASS) |
| Couverture backend (`backend/`) | **95 %** (lignes) — `graph_rag.py` 100 %, `memory_store.py` 97 %, `defragmenter.py` 95 %, `witnesses.py` 94 % |
| Couverture frontend (`frontend/src/`) | **95.75 %** lignes · 87.62 % branches · 82.16 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt) — llama-server réel sur 127.0.0.1:8080 pour les 3 tests test_real_*, bge-m3 dans models/
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest --ignore=tests/e2e -v -p no:cacheprovider --cov=backend --cov-report=term

# Suites dédiées des trois sprints (gates 1, 2, 3 ; durées du tableau § 1)
.venv/Scripts/python -m pytest tests/test_cog01_epistemic_witnesses.py tests/test_cog02_hybrid_rag_antioverfit.py tests/test_cog03_defragmenter_xray.py -q --junitxml=…

# Frontend (dossier frontend/)
npx vitest run --coverage
COGNITION_AUDIT_DIR=../tech_specs/v1.3.0-cognition_ui_audit npx playwright test --reporter=list

# Essai réel (§ 4) — llama-server configuré dans .env ; lance aussi les captures X-Ray réelles (playwright.real.config.ts)
.venv/Scripts/python tests/e2e/real_cognition_run.py
```

## 1. Tests M8 — backend (pytest, 39 exécutions)

| # | Test | Ticket | Statut | Temps (s) |
| --- | --- | --- | --- | --- |
| 1 | `test_contract3_new_fields_are_optional_and_backward_compatible` | COG-01 | ✅ PASS | 0.001 |
| 2 | `test_entity_creation_contract_is_unchanged` (Gate) | COG-01 | ✅ PASS | 0.000 |
| 3 | `test_world_updater_grammar_and_instructions_declare_witnesses_and_projections` | COG-01 | ✅ PASS | 0.001 |
| 4 | `test_normalize_name_folds_case_accents_and_spaces` | COG-01 | ✅ PASS | 0.000 |
| 5 | `test_stage_presence_is_rebuilt_from_stage_cues_and_speakers` | COG-01 | ✅ PASS | 0.000 |
| 6 | `test_stage_cues_naming_entities_by_id_resolve_to_names` | COG-01 | ✅ PASS | 0.000 |
| 7 | `test_lancedb_schema_migrates_transparently_and_legacy_memories_are_public` | COG-01 | ✅ PASS | 0.081 |
| 8 | `test_upgrade_rows_completes_legacy_campaign_memories` | COG-01 | ✅ PASS | 0.001 |
| 9 | `test_add_memory_normalizes_witnesses_and_extracts_wikilinks` | COG-01 | ✅ PASS | 0.024 |
| 10 | `test_memory_lived_by_mara_alone_is_never_returned_to_julien_alone` (Gate) | COG-01 | ✅ PASS | 0.059 |
| 11 | `test_perspective_note_is_returned_only_to_present_witnesses` (Gate) | COG-01 | ✅ PASS | 0.045 |
| 12 | `test_sidecar_merges_stage_presence_into_witnesses[0.8-True]` | COG-01 | ✅ PASS | 0.170 |
| 13 | `test_sidecar_merges_stage_presence_into_witnesses[0.5-False]` | COG-01 | ✅ PASS | 0.161 |
| 14 | `test_tokenize_significant_drops_stopwords_and_ubiquitous_narrative_words` | COG-02 | ✅ PASS | 0.000 |
| 15 | `test_lexical_overlap_formula_with_wikilink_bonus` | COG-02 | ✅ PASS | 0.000 |
| 16 | `test_hybrid_score_and_strict_admission_rule` | COG-02 | ✅ PASS | 0.000 |
| 17 | `test_off_topic_query_returns_no_memory` (Gate) | COG-02 | ✅ PASS | 0.060 |
| 18 | `test_shared_significant_token_rescues_a_moderate_cosine` | COG-02 | ✅ PASS | 0.035 |
| 19 | `test_hop1_wikilink_neighbor_respects_lineage_witnesses_and_rarity` | COG-02 | ✅ PASS | 0.075 |
| 20 | `test_exclusion_and_cooldown_in_search_memories` | COG-02 | ✅ PASS | 0.067 |
| 21 | `test_bloc4_nodes_never_reinjected_in_bloc3` (Gate) | COG-02 | ✅ PASS | 0.114 |
| 22 | `test_budget_evicted_turns_become_recallable` | COG-02 | ✅ PASS | 0.079 |
| 23 | `test_cooldown_reads_traces_of_the_two_last_lineage_nodes` (Gate) | COG-02 | ✅ PASS | 0.131 |
| 24 | `test_bloc3_shows_projections_of_present_characters_only` | COG-02 | ✅ PASS | 0.074 |
| 25 | `test_bloc3_stays_clean_when_nothing_passes_the_guard` | COG-02 | ✅ PASS | 0.078 |
| 26 | `test_default_top_k_is_three` | COG-02 | ✅ PASS | 0.002 |
| 27 | `test_rag_trace_column_migration_is_idempotent_and_immutable` | COG-02 | ✅ PASS | 0.046 |
| 28 | `test_rag_trace_is_persisted_on_every_generated_node` (Gate) | COG-02 | ✅ PASS | 0.351 |
| 29 | `test_cosine_similarity_is_pure_python_and_safe` | COG-03 | ✅ PASS | 0.001 |
| 30 | `test_case_a_redundant_memories_are_merged_without_mutating_the_past` (Gate) | COG-03 | ✅ PASS | 0.104 |
| 31 | `test_case_a_guards[no_shared_token]` | COG-03 | ✅ PASS | 0.044 |
| 32 | `test_case_a_guards[no_shared_witness]` | COG-03 | ✅ PASS | 0.041 |
| 33 | `test_case_a_guards[below_threshold]` | COG-03 | ✅ PASS | 0.040 |
| 34 | `test_case_b_arbitration_evolution_is_annotated[0.75-True]` (Gate) | COG-03 | ✅ PASS | 0.082 |
| 35 | `test_case_b_arbitration_evolution_is_annotated[0.65-False]` | COG-03 | ✅ PASS | 0.042 |
| 36 | `test_arbitration_chain_does_not_nest_markers` | COG-03 | ✅ PASS | 0.069 |
| 37 | `test_memory_consolidated_in_two_branches_stays_correct_in_each` | COG-03 | ✅ PASS | 0.146 |
| 38 | `test_sidecar_defragments_and_get_node_exposes_the_memory_trace` | COG-03 | ✅ PASS | 0.495 |
| 39 | `test_campaign_reimport_remaps_consolidation_pointers` | COG-03 | ✅ PASS | 0.171 |

Fichiers : `tests/test_cog01_epistemic_witnesses.py`, `tests/test_cog02_hybrid_rag_antioverfit.py`,
`tests/test_cog03_defragmenter_xray.py` ; support partagé `tests/cog_support.py` (embedder CPU contrôlé, vecteurs à
cosinus imposé, llama-server scripté). Les tests marqués « Gate » reprennent mot pour mot les critères d'acceptation
du document de sprint.

## 2. Tests M8 — frontend (Vitest, 5 exécutions) et navigateur (Playwright)

| # | Test | Ticket | Fichier | Runner | Statut | Temps |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `test_xray_memory_panel_renders_trace_badges_projections_and_counters` | COG-03 | `src/__tests__/cognition.test.tsx` | vitest | ✅ PASS | 38 ms |
| 2 | `test_xray_memory_panel_handles_empty_and_missing_traces` | COG-03 | `src/__tests__/cognition.test.tsx` | vitest | ✅ PASS | 6 ms |
| 3 | `test_normalize_name_matches_backend_witness_keys` | COG-01 / COG-03 | `src/__tests__/cognition.test.tsx` | vitest | ✅ PASS | 1 ms |
| 4 | `test_xray_memory_tab_shows_the_selected_node_trace` | COG-03 | `src/__tests__/cognition.test.tsx` | vitest | ✅ PASS | 131 ms |
| 5 | `test_stage_cue_naming_an_entity_by_id_resolves_to_its_name` | COG-01 (défaut réel) | `src/__tests__/stage.test.tsx` | vitest | ✅ PASS | < 1 ms |
| 6 | `X-Ray « Mémoire » : rappel hors Bloc 4, projections colorées, éviction et cooldown` | COG-03 | `e2e/cognition.spec.ts` | playwright | ✅ PASS | 12.7 s |
| 7 | `Session réelle : onglet X-Ray « Mémoire » (isolation épistémique, rappel, cooldown)` | COG-03 | `e2e/real/cognition.real.spec.ts` | playwright (réel) | ✅ PASS | 4.4 s |

## 3. Non-régression et ajustements de tests existants

- **Suites antérieures (M0 à M7) :** 129 tests pytest, 78 Vitest et 10 Playwright, tous verts.
- **Assertions ajustées :**
  - `test_fork_edit::test_fork_creates_labeled_branch_anchor` : le nœud renvoyé expose le champ additif
    `rag_trace: {}` ;
  - `test_campaign_backup::test_campaign_export_and_reimport_roundtrip` : `schema_version` vaut `SCHEMA_VERSION`, soit
    4 depuis la migration COG-02 ;
  - `functional.spec.ts` Test 4 : « 2 souvenirs » exportés au lieu de 0, parce que le faux World Updater indexe
    désormais un souvenir par tour.
- **Doubles de test :** `FakeMemory.add_memory` (`test_sidecar.py`) accepte les nouveaux mots-clés `witnesses` /
  `perspective_notes`.
- **Infrastructure E2E :**
  - le backend Playwright passe à `HISTORY_MAX_TURNS=2` ;
  - le faux World Updater (`mock_engines.py`) produit `episodic_summary`, `witnesses` et `perspective_notes`
    (importance 0,68) ;
  - `playwright.config.ts` ignore `e2e/real/`, réservé aux moteurs réels.

## 4. Essais en environnement réel (hors pytest / Vitest / Playwright)

Détail complet : `gate_review_m8.md` § 3 ; données : `real_cognition_results.json` (essai 2),
`real_cognition_run1_results.json` (essai 1).

| Contrôle (essai 2, gemma-4 réel, 7 tours) | Résultat |
| --- | --- |
| Témoins du secret de Mara (T1) | `["mara"]` |
| Témoins actifs au T4 (Julien seul) | `["julien"]` |
| Secret absent du Bloc 3 au T4 / T1 non injecté | ✅ / ✅ (`unwitnessed_count = 1`) |
| Bloc 3 ∩ Bloc 4 = ∅ | ✅ 7/7 tours (`evicted_bloc4_count` 0, 1, 2, 2, 2, 2, 2) |
| Rappel hors Bloc 4 (T6) | T3 injecté en Hop 0 (S 0,733 · cos 0,547 · lex 1,00) |
| Cooldown P38 (T7) | `cooldown_penalized_ids = [T3]` |
| VRAM backend (bge-m3 + RAG + défragmentation) | **0,0 Mio dédiés** sur tous les relevés |
| llama-server | 13 951,5 → 13 979,5 Mio à la 1re inférence, puis plateau (13 981,5 au T7) |
| `nvidia-smi` (carte entière, bureau compris) | 15 629 → 15 665 Mio (+36 Mio) |

L'**essai 1** a révélé le défaut des `stage_cue` nommés par UUID (corrigé, tests de non-régression ajoutés) et a
exercé en réel les deux cas de défragmentation : arbitrage (cos 0,772) et fusion (cos 0,865).

## 5. Sortie console complète — pytest

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: c:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 168 items

tests/test_bgm.py::test_bgm_semantic_matching_cpu_zero_vram PASSED       [  0%]
tests/test_bgm.py::test_bgm_hysteresis_avoids_thrashing PASSED           [  1%]
tests/test_bgm.py::test_bgm_manifest_validation_cache_and_scoring PASSED [  1%]
tests/test_bgm.py::test_bgm_endpoints_catalog_active_and_traversal PASSED [  2%]
tests/test_bgm.py::test_sidecar_emits_bgm_cue_on_scene_change PASSED     [  2%]
tests/test_bgm.py::test_bgm_respects_module_toggle_and_pure_mode PASSED  [  3%]
tests/test_bgm_forge.py::test_forge_bgm_workflow_and_fallback_when_no_audio_model PASSED [  4%]
tests/test_bgm_forge.py::test_campaign_export_reimport_includes_bgm_assets PASSED [  4%]
tests/test_campaign_backup.py::test_campaign_export_and_reimport_roundtrip PASSED [  5%]
tests/test_campaign_backup.py::test_campaign_import_rejects_corrupt_or_incompatible_archives PASSED [  5%]
tests/test_cog01_epistemic_witnesses.py::test_contract3_new_fields_are_optional_and_backward_compatible PASSED [  6%]
tests/test_cog01_epistemic_witnesses.py::test_entity_creation_contract_is_unchanged PASSED [  7%]
tests/test_cog01_epistemic_witnesses.py::test_world_updater_grammar_and_instructions_declare_witnesses_and_projections PASSED [  7%]
tests/test_cog01_epistemic_witnesses.py::test_normalize_name_folds_case_accents_and_spaces PASSED [  8%]
tests/test_cog01_epistemic_witnesses.py::test_stage_presence_is_rebuilt_from_stage_cues_and_speakers PASSED [  8%]
tests/test_cog01_epistemic_witnesses.py::test_stage_cues_naming_entities_by_id_resolve_to_names PASSED [  9%]
tests/test_cog01_epistemic_witnesses.py::test_lancedb_schema_migrates_transparently_and_legacy_memories_are_public PASSED [ 10%]
tests/test_cog01_epistemic_witnesses.py::test_upgrade_rows_completes_legacy_campaign_memories PASSED [ 10%]
tests/test_cog01_epistemic_witnesses.py::test_add_memory_normalizes_witnesses_and_extracts_wikilinks PASSED [ 11%]
tests/test_cog01_epistemic_witnesses.py::test_memory_lived_by_mara_alone_is_never_returned_to_julien_alone PASSED [ 11%]
tests/test_cog01_epistemic_witnesses.py::test_perspective_note_is_returned_only_to_present_witnesses PASSED [ 12%]
tests/test_cog01_epistemic_witnesses.py::test_sidecar_merges_stage_presence_into_witnesses[0.8-True] PASSED [ 13%]
tests/test_cog01_epistemic_witnesses.py::test_sidecar_merges_stage_presence_into_witnesses[0.5-False] PASSED [ 13%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_tokenize_significant_drops_stopwords_and_ubiquitous_narrative_words PASSED [ 14%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_lexical_overlap_formula_with_wikilink_bonus PASSED [ 14%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_hybrid_score_and_strict_admission_rule PASSED [ 15%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_off_topic_query_returns_no_memory PASSED [ 16%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_shared_significant_token_rescues_a_moderate_cosine PASSED [ 16%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_hop1_wikilink_neighbor_respects_lineage_witnesses_and_rarity PASSED [ 17%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_exclusion_and_cooldown_in_search_memories PASSED [ 17%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_bloc4_nodes_never_reinjected_in_bloc3 PASSED [ 18%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_budget_evicted_turns_become_recallable PASSED [ 19%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_cooldown_reads_traces_of_the_two_last_lineage_nodes PASSED [ 19%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_bloc3_shows_projections_of_present_characters_only PASSED [ 20%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_bloc3_stays_clean_when_nothing_passes_the_guard PASSED [ 20%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_default_top_k_is_three PASSED [ 21%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_rag_trace_column_migration_is_idempotent_and_immutable PASSED [ 22%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_rag_trace_is_persisted_on_every_generated_node PASSED [ 22%]
tests/test_cog03_defragmenter_xray.py::test_cosine_similarity_is_pure_python_and_safe PASSED [ 23%]
tests/test_cog03_defragmenter_xray.py::test_case_a_redundant_memories_are_merged_without_mutating_the_past PASSED [ 23%]
tests/test_cog03_defragmenter_xray.py::test_case_a_guards[no_shared_token] PASSED [ 24%]
tests/test_cog03_defragmenter_xray.py::test_case_a_guards[no_shared_witness] PASSED [ 25%]
tests/test_cog03_defragmenter_xray.py::test_case_a_guards[below_threshold] PASSED [ 25%]
tests/test_cog03_defragmenter_xray.py::test_case_b_arbitration_evolution_is_annotated[0.75-True] PASSED [ 26%]
tests/test_cog03_defragmenter_xray.py::test_case_b_arbitration_evolution_is_annotated[0.65-False] PASSED [ 26%]
tests/test_cog03_defragmenter_xray.py::test_arbitration_chain_does_not_nest_markers PASSED [ 27%]
tests/test_cog03_defragmenter_xray.py::test_memory_consolidated_in_two_branches_stays_correct_in_each PASSED [ 27%]
tests/test_cog03_defragmenter_xray.py::test_sidecar_defragments_and_get_node_exposes_the_memory_trace PASSED [ 28%]
tests/test_cog03_defragmenter_xray.py::test_campaign_reimport_remaps_consolidation_pointers PASSED [ 29%]
tests/test_config.py::test_config_load_valid PASSED                      [ 29%]
tests/test_config.py::test_config_hot_reload PASSED                      [ 30%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [ 30%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [ 31%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [ 32%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [ 32%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [ 33%]
tests/test_critic.py::test_critic_optimistic_stream_interruption PASSED  [ 33%]
tests/test_critic.py::test_tts_holds_until_critic_pass PASSED            [ 34%]
tests/test_critic.py::test_rejected_draft_saved_in_xray PASSED           [ 35%]
tests/test_critic.py::test_critic_grammar_enforces_categorized_violations PASSED [ 35%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 36%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 36%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 37%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 38%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 38%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 39%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 39%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 40%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 41%]
tests/test_dag_tools.py::test_json_diff_detects_nested_changes PASSED    [ 41%]
tests/test_dag_tools.py::test_meta_pin_injected_across_branches PASSED   [ 42%]
tests/test_dag_tree.py::test_lightweight_tree_projection PASSED          [ 42%]
tests/test_dag_tree.py::test_actions_locked_when_sidecar_pending PASSED  [ 43%]
tests/test_entities.py::test_entity_crud_and_agenda_validation PASSED    [ 44%]
tests/test_fork_edit.py::test_inline_edit_creates_sibling PASSED         [ 44%]
tests/test_fork_edit.py::test_prevent_duplicate_root_node PASSED         [ 45%]
tests/test_fork_edit.py::test_fork_creates_labeled_branch_anchor PASSED  [ 45%]
tests/test_handoff.py::test_handoff_export_contains_schema PASSED        [ 46%]
tests/test_handoff.py::test_handoff_import_strips_markdown_and_validates PASSED [ 47%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 47%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 48%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 48%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding PASSED        [ 49%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 50%]
tests/test_module_controls.py::test_hot_toggle_all_modules_off_runs_cleanly PASSED [ 50%]
tests/test_module_controls.py::test_module_routing_hot_switch_local_cloud_manual PASSED [ 51%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[False] PASSED [ 51%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[True] PASSED [ 52%]
tests/test_module_controls.py::test_toggle_endpoints_report_breaker_and_reset PASSED [ 52%]
tests/test_multi_roll.py::test_multi_roll_creates_m_sibling_nodes PASSED [ 53%]
tests/test_multi_roll.py::test_multi_roll_omits_fixed_slot_for_parallel_dispatch PASSED [ 54%]
tests/test_multi_roll.py::test_multi_roll_defaults_to_three_on_cloud PASSED [ 54%]
tests/test_multi_roll.py::test_multi_roll_locks PASSED                   [ 55%]
tests/test_pause_and_forge.py::test_process_lifecycle_manager_sigterm_and_relaunch PASSED [ 55%]
tests/test_pause_and_forge.py::test_lifecycle_adopts_external_llama_server PASSED [ 56%]
tests/test_pause_and_forge.py::test_pause_and_forge_returns_409_when_sidecar_pending PASSED [ 57%]
tests/test_pause_and_forge.py::test_pause_and_forge_end_to_end_with_fake_comfyui PASSED [ 57%]
tests/test_pause_and_forge.py::test_sprite_layers_cutout_and_regions PASSED [ 58%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 58%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 59%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 60%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 60%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 61%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 61%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 62%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 63%]
tests/test_prompt_builder.py::test_token_counter_circuit_breaker_skips_unreachable_server PASSED [ 63%]
tests/test_real_llama.py::test_real_gbnf_grammars_compile_and_constrain PASSED [ 64%]
tests/test_real_llama.py::test_jsonl_gbnf_stream_parser_real_llama PASSED [ 64%]
tests/test_real_llama.py::test_real_prefix_cache_reuse PASSED            [ 65%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 66%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 66%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 67%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 67%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 68%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 69%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 69%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 70%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 70%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 71%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 72%]
tests/test_router.py::test_llama_chat_template_fetched_once_and_cached PASSED [ 72%]
tests/test_router.py::test_llama_chat_template_falls_back_to_raw_prompt PASSED [ 73%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 73%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 74%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 75%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 75%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 76%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 76%]
tests/test_sidecar.py::test_sidecar_json_merge_patch_rfc7396 PASSED      [ 77%]
tests/test_sidecar.py::test_sidecar_status_transition_to_committed PASSED [ 77%]
tests/test_sidecar.py::test_pacing_directive_injected_in_next_turn PASSED [ 78%]
tests/test_sidecar.py::test_merge_patch_rejects_mutable_arrays PASSED    [ 79%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[timeout] PASSED [ 79%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[provider_error] PASSED [ 80%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[invalid_json] PASSED [ 80%]
tests/test_sidecar.py::test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater PASSED [ 81%]
tests/test_sidecar.py::test_agenda_deltas_accept_entity_qualified_ids PASSED [ 82%]
tests/test_sidecar.py::test_scene_cue_carried_across_lineage PASSED      [ 82%]
tests/test_stage_projection.py::test_lineage_projection_keeps_stage_cues_only PASSED [ 83%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 83%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 84%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 85%]
tests/test_sublimator.py::test_sublimator_preserves_user_intent_and_stores_both_texts PASSED [ 85%]
tests/test_sublimator.py::test_sublimator_helpers PASSED                 [ 86%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 86%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 87%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 88%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 88%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 89%]
tests/test_tag_parser.py::test_jsonl_gbnf_stream_parser PASSED           [ 89%]
tests/test_tag_parser.py::test_jsonl_stage_and_dialogue_dispatch PASSED  [ 90%]
tests/test_tag_parser.py::test_jsonl_parser_ignores_markdown_code_fences PASSED [ 91%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose] PASSED [ 91%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[truncated_and_malformed] PASSED [ 92%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[redundant_stage_cues] PASSED [ 92%]
tests/test_themes.py::test_custom_theme_endpoint_validates_and_ignores_malformed PASSED [ 93%]
tests/test_themes.py::test_theme_package_schema_round_trip PASSED        [ 94%]
tests/test_tts.py::test_tts_cpu_inference_zero_vram PASSED               [ 94%]
tests/test_tts.py::test_tts_voice_mapping_per_character PASSED           [ 95%]
tests/test_tts.py::test_tts_text_cleaning PASSED                         [ 95%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 96%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 97%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 97%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 98%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 98%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 99%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [100%]

=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover
------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\assets.py                      132      7    95%
backend\api\audio.py                       134      5    96%
backend\api\backup.py                       53      3    94%
backend\api\config.py                       55      0   100%
backend\api\dag_tools.py                    59      0   100%
backend\api\entities.py                     95      3    97%
backend\api\guards.py                       14      0   100%
backend\api\modules.py                      17      0   100%
backend\api\nodes.py                        61      1    98%
backend\api\sessions.py                     31      4    87%
backend\api\turns.py                        85      1    99%
backend\config.py                          384     16    96%
backend\connectors\__init__.py               0      0   100%
backend\connectors\base.py                  72      5    93%
backend\connectors\cloud_openai.py          68      3    96%
backend\connectors\llama_cpp.py             98      7    93%
backend\database.py                        421     27    94%
backend\main.py                            134     22    84%
backend\memory\__init__.py                   0      0   100%
backend\memory\defragmenter.py              84      4    95%
backend\memory\graph_rag.py                 55      0   100%
backend\memory\memory_store.py             287     10    97%
backend\memory\witnesses.py                 53      3    94%
backend\models\__init__.py                   0      0   100%
backend\models\contracts.py                 82      4    95%
backend\models\dag.py                      163      2    99%
backend\modules\__init__.py                  0      0   100%
backend\modules\critic.py                   47      2    96%
backend\modules\pacing_controller.py        63      6    90%
backend\modules\sidecar.py                 170     23    86%
backend\modules\sublimator.py               69      2    97%
backend\modules\world_updater.py           108      0   100%
backend\multimodal\__init__.py               0      0   100%
backend\multimodal\bgm_engine.py           177      1    99%
backend\multimodal\comfy_bridge.py         584     49    92%
backend\multimodal\tag_parser.py            98      4    96%
backend\multimodal\tts_engine.py           134      4    97%
backend\orchestrator\__init__.py             0      0   100%
backend\orchestrator\campaign.py           247     16    94%
backend\orchestrator\handoff.py             90      5    94%
backend\orchestrator\merge_patch.py         21      0   100%
backend\orchestrator\prompt_builder.py     205      2    99%
backend\orchestrator\state_diff.py          38      0   100%
backend\orchestrator\tokens.py              48      2    96%
backend\orchestrator\turn_pipeline.py      278     14    95%
backend\router\__init__.py                   0      0   100%
backend\router\provider_router.py          193      5    97%
backend\themes.py                           83      4    95%
------------------------------------------------------------
TOTAL                                     5291    266    95%
============================ 168 passed in 50.29s =============================
```

## 6. Sortie console complète — Vitest (couverture)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/bgm.test.tsx (3 tests) 948ms
   ✓ BGM-03 — barre BGM & auto-ducking > test_bgm_auto_ducking_lowers_volume_during_tts  695ms
 ✓ src/__tests__/themes.test.tsx (4 tests) 1757ms
   ✓ THEME-03 — thème JRPG / Visual Novel > test_jrpg_vn_theme_renders_speaker_nameplate_and_vn_stage  1078ms
   ✓ THEME-05 — thèmes externes > test_custom_theme_injected_in_registry  651ms
 ✓ src/__tests__/dag.test.tsx (5 tests) 1087ms
   ✓ DagTreeView > test_dag_tree_renders_large_tree_and_highlights_active_lineage  342ms
 ✓ src/__tests__/sidecar.test.tsx (3 tests) 1170ms
   ✓ Sidecar (UI) > test_pending_node_is_polled_until_sidecar_commits  802ms
 ✓ src/__tests__/layout.test.tsx (6 tests) 1184ms
   ✓ sessionStore / activeNodeId > test_store_active_node_change_syncs_all_panels  349ms
   ✓ sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node  470ms
 ✓ src/__tests__/campaign.test.tsx (2 tests) 1325ms
   ✓ CampaignManagerModal > test_campaign_manager_exports_and_imports  826ms
   ✓ CampaignManagerModal > test_campaign_manager_reports_rejected_archive  497ms
 ✓ src/__tests__/diff_pins.test.tsx (4 tests) 1527ms
   ✓ BranchDiffModal > test_branch_diff_modal_renders_nested_changes  771ms
   ✓ Méta-pins > test_pin_fact_from_message_and_toggle_injection  450ms
 ✓ src/__tests__/fork_edit.test.tsx (4 tests) 1532ms
   ✓ MessageBubble > test_message_bubble_inline_edit_creates_sibling  596ms
   ✓ MessageBubble > test_fork_here_creates_labeled_branch_and_is_locked_when_pending  564ms
 ✓ src/__tests__/handoff.test.tsx (2 tests) 1738ms
   ✓ PromptPackageModal > test_prompt_package_export_and_one_click_copy  1155ms
   ✓ PromptPackageModal > test_prompt_package_import_reports_exact_key_then_succeeds  580ms
 ✓ src/__tests__/multi_roll.test.tsx (3 tests) 1816ms
   ✓ MultiRollSelector > test_multi_roll_selector_shows_m_candidates_and_explores_choice  1361ms
 ✓ src/__tests__/xray.test.tsx (7 tests) 1854ms
   ✓ StateEditor > test_state_editor_creates_state_override_node  778ms
   ✓ StateEditor > test_entities_overrides_persisted  425ms
   ✓ StateEditor > test_state_editor_rejects_arrays_and_initial_key_deletion  315ms
 ✓ src/__tests__/modules.test.tsx (3 tests) 2262ms
   ✓ ModuleControlPanel > test_module_control_panel_hot_toggles_and_routing  1406ms
   ✓ ModuleControlPanel > test_pure_mode_hides_stage_audio_and_sublimator  546ms
   ✓ ModuleControlPanel > test_module_panel_reports_errors_and_open_breakers  307ms
 ✓ src/__tests__/entities.test.tsx (2 tests) 2629ms
   ✓ EntityEditorModal > test_entity_editor_isolates_sections_and_validates_agendas  2166ms
   ✓ EntityEditorModal > test_entity_editor_soft_delete_and_update  460ms
 ✓ src/__tests__/client.test.ts (3 tests) 46ms
 ✓ src/__tests__/theme_contrast.test.ts (1 test) 9ms
 ✓ src/__tests__/tagParser.test.ts (8 tests) 40ms
 ✓ src/__tests__/forge.test.tsx (5 tests) 3569ms
   ✓ Pause & Forge > test_forge_modal_reports_sidecar_conflict  756ms
   ✓ Pause & Forge > test_forge_modal_tracks_steps_and_refreshes_stage  1440ms
   ✓ Pause & Forge > test_forge_modal_bgm_section_submits_music_loop  1210ms
 ✓ src/__tests__/sublimator.test.tsx (3 tests) 3684ms
   ✓ InputBar — Sublimateur > test_input_bar_sublimation_preview_edit_and_send_both_texts  1566ms
   ✓ InputBar — Sublimateur > test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw  1061ms
   ✓ InputBar — Sublimateur > test_input_bar_sublimator_disabled_bypass  1056ms
 ✓ src/__tests__/critic.test.tsx (2 tests) 311ms
 ✓ src/__tests__/cognition.test.tsx (4 tests) 336ms
 ✓ src/__tests__/stage.test.tsx (5 tests) 550ms
   ✓ Scène Visual Novel > test_stage_follows_lineage_scene_and_tts_speaker  468ms
 ✓ src/__tests__/audio.test.tsx (4 tests) 823ms
   ✓ Lecteur TTS > test_audio_sequences_segments_and_exposes_speaking_character  412ms

 Test Files  22 passed (22)
      Tests  83 passed (83)
   Start at  07:15:37
   Duration  7.98s (transform 1.27s, setup 9.88s, collect 16.80s, tests 30.20s, environment 28.05s, prepare 5.39s)

 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   95.75 |    87.62 |   82.16 |   95.75 |                   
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
 ...omponents/xray |   98.19 |    89.16 |   93.47 |   98.19 |                   
  ...DiffModal.tsx |   96.84 |    90.32 |     100 |   96.84 | 93-95             
  ...moryPanel.tsx |     100 |    85.24 |     100 |     100 | ...,95-97,102,136 
  ...PinsPanel.tsx |     100 |      100 |      75 |     100 |                   
  ...trolPanel.tsx |   98.44 |    86.95 |     100 |   98.44 | 71-72             
  PromptViewer.tsx |    96.1 |      100 |     100 |    96.1 | 54-56             
  ...arSummary.tsx |     100 |    94.44 |     100 |     100 | 20                
  StateEditor.tsx  |   96.36 |    82.22 |      75 |   96.36 | 70,114-116        
  XRayPanel.tsx    |     100 |    97.36 |     100 |     100 | 24                
 src/store         |   94.39 |    77.69 |   92.68 |   94.39 |                   
  sessionStore.ts  |   94.39 |    77.69 |   92.68 |   94.39 | ...15-416,433-434 
 src/themes        |   98.33 |    94.23 |     100 |   98.33 |                   
  loader.ts        |     100 |       95 |     100 |     100 | 41                
  registry.ts      |   97.29 |    93.75 |     100 |   97.29 | 74-75             
 src/utils         |   95.84 |    87.26 |   96.55 |   95.84 |                   
  bgmPlayer.ts     |   92.82 |     81.6 |    92.3 |   92.82 | ...16-218,220-222 
  mergePatch.ts    |   95.91 |    90.47 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |    90.47 |     100 |     100 | 11,18             
  stage.ts         |   98.78 |     90.1 |     100 |   98.78 | 101               
  tagParser.ts     |   96.72 |    84.84 |     100 |   96.72 | 48-49,138-139     
  treeLayout.ts    |     100 |      100 |     100 |     100 |                   
-------------------|---------|----------|---------|---------|-------------------
```

## 7. Sortie console complète — Playwright

```text

Running 11 tests using 1 worker

  ok  1 [chromium] › e2e\bgm.spec.ts:43:1 › bgm_cue au changement de scène, lecture WebAudio, auto-ducking pendant le TTS et Quick-Load (6.8s)
  ok  2 [chromium] › e2e\bgm.spec.ts:76:1 › Barre BGM en classic / jrpg-vn, clair / sombre — captures (4.1s)
  ok  3 [chromium] › e2e\bgm.spec.ts:103:1 › Forge d'une boucle musicale via la modale Pause & Forge, indexée pour la scène (5.5s)
  ok  4 [chromium] › e2e\cognition.spec.ts:36:1 › X-Ray « Mémoire » : rappel hors Bloc 4, projections colorées, éviction et cooldown (12.7s)
  ok  5 [chromium] › e2e\functional.spec.ts:25:1 › Test 1 — Layout 3 colonnes, tours SSE, DAG, Fork, édition inline et State Diff (10.7s)
  ok  6 [chromium] › e2e\functional.spec.ts:88:1 › Test 2 — Stage Visual Novel (calques, assombrissement, décor) et lecteur TTS après validation Critic (10.9s)
  ok  7 [chromium] › e2e\functional.spec.ts:139:1 › Test 3 — Panneau Modules : mode pur à chaud, tour sans Sidecar, réactivation (6.2s)
  ok  8 [chromium] › e2e\functional.spec.ts:185:1 › Test 4 — Export .zip réel et réimport de la campagne via CampaignManagerModal (6.0s)
  ok  9 [chromium] › e2e\themes.spec.ts:31:1 › Bascule à chaud thème × mode, sans interrompre le stream SSE ni la lecture TTS (6.9s)
  ok 10 [chromium] › e2e\themes.spec.ts:82:1 › Audit visuel comparatif 2×2 — classic / jrpg-vn × sombre / clair (6.6s)
[WebServer] WARNING:orchestrator.themes:external theme pirate.json ignored: Value error, forbidden characters in token value: 'red; } body { display: none'
[WebServer] WARNING:orchestrator.themes:external theme pirate.json ignored: Value error, forbidden characters in token value: 'red; } body { display: none'
  ok 11 [chromium] › e2e\themes.spec.ts:120:1 › Thème externe data/themes/*.json : chargé, listé, appliqué en clair et en sombre (489ms)

  11 passed (1.4m)
```

