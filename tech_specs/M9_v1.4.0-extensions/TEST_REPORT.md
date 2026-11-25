# TEST REPORT — Jalon M9 · v1.4.0-extensions

*Assainissement M8 (CLN-01), moteur SFX réactif CPU (EXT-01), forgeur d'entités interne (EXT-02), Visual Novel
plein écran et mode « Flemme » à 4 axes (UI-01 M9)*

| Champ | Valeur |
| --- | --- |
| Date d'exécution | 2026-11-16, entre 19:10 et 19:14 (+0100) pour la campagne finale ; essais réels le même jour, juste avant |
| Version du jalon | `v1.4.0-extensions` (`backend.__version__` 1.4.0-extensions, `pyproject.toml` 1.4.0, `frontend/package.json` 1.4.0-extensions) |
| Spécification | `tech_specs/specs_v1.6.1.md` (§ 5.7, § 8.10, § 9.10) ; document de sprint archivé : `specs_v1.4.0_extensions.md` |
| Environnement | Windows 10 Enterprise LTSC 2021 · Python 3.11.4 · Node.js 20.19.0 · RTX 4070 Ti SUPER 16 Go · Chromium headless (Playwright) |
| Services réels | llama-server b12032 + gemma-4-26B-A4B-it IQ4_NL (3 tests `test_real_*`, dont la compilation de `entity_forge.gbnf` ; essais réels § 4) · bge-m3 ONNX CPU (backend Playwright, essais réels) · Kokoro CPU (Playwright, essais réels) |
| Résultat backend | **194 passed in 55.08s** |
| Résultat frontend (Vitest) | **97 passed (97)** |
| Résultat navigateur (Playwright) | **14 passed (1.8m)** — 3 scénarios VN plein écran + 1 M8 + 3 BGM + 3 thèmes + 4 MVP ; + 1 spec sur moteurs réels (`playwright.real.config.ts`) |
| Total | **305 tests — 305 PASS, 0 FAIL, 0 SKIP** (+ 1 spec Playwright réelle, PASS) |
| Couverture backend (`backend/`) | **95%** (lignes) — `choices.py` 100%, `sfx_engine.py` 95%, `entity_forger.py` 91%, `witnesses.py` 94% |
| Couverture frontend (`frontend/src/`) | **95.65 %** lignes · 87.23 % branches · 83.44 % fonctions |

## Commandes exécutées

```bash
# Backend (racine du dépôt) — llama-server réel sur 127.0.0.1:8080 pour les 3 tests test_real_*, bge-m3 dans models/
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest --ignore=tests/e2e -v -p no:cacheprovider --cov=backend --cov-report=term --junitxml=…

# Suites dédiées des quatre sprints (gates 1 à 4)
.venv/Scripts/python -m pytest tests/test_cln01_cleanup.py tests/test_ext01_sfx.py tests/test_ext02_entity_forger.py tests/test_ui01_choices.py -q

# Frontend (dossier frontend/)
npx vitest run --coverage
VN_AUDIT_DIR=../tech_specs/v1.4.0-extensions_ui_audit npx playwright test --reporter=list

# Essai réel (§ 4) — llama-server configuré dans .env ; lance aussi les captures VN réelles (playwright.real.config.ts)
.venv/Scripts/python tests/e2e/real_extensions_run.py
```

## 1. Tests M9 — backend (pytest, 27 exécutions)

| # | Test | Ticket | Statut | Temps (s) |
| --- | --- | --- | --- | --- |
| 1 | `test_resolve_speaker_name_exact_id_prefix_and_passthrough` | CLN-01 | ✅ PASS | 0.001 |
| 2 | `test_player_aliases_never_count_as_witnesses` | CLN-01 | ✅ PASS | 0.001 |
| 3 | `test_leading_articles_do_not_split_one_character_into_two_witnesses` | CLN-01 | ✅ PASS | 0.001 |
| 4 | `test_voice_mapper_resolves_uuid_and_prefix_speakers` | CLN-01 | ✅ PASS | 0.001 |
| 5 | `test_pipeline_resolves_uuid_speakers_in_sse_sqlite_and_feed` (Gate 1) | CLN-01 | ✅ PASS | 0.166 |
| 6 | `test_prompt_builder_excludes_npc_located_elsewhere` | CLN-01 | ✅ PASS | 0.038 |
| 7 | `test_manifest_is_auto_generated_with_eight_procedural_entries` | EXT-01 | ✅ PASS | 0.004 |
| 8 | `test_resolve_cue_matches_semantically_on_cpu[True]` | EXT-01 | ✅ PASS | 0.009 |
| 9 | `test_resolve_cue_matches_semantically_on_cpu[False]` | EXT-01 | ✅ PASS | 0.007 |
| 10 | `test_cooldown_is_per_sfx_and_per_session` | EXT-01 | ✅ PASS | 0.006 |
| 11 | `test_lru_cache_avoids_re_embedding_and_is_sub_millisecond` | EXT-01 | ✅ PASS | 0.026 |
| 12 | `test_files_in_the_bank_are_served_and_traversal_is_refused` | EXT-01 | ✅ PASS | 0.109 |
| 13 | `test_narrator_sfx_line_emits_resolved_sse_event_unless_module_off[True]` (Gate 2) | EXT-01 | ✅ PASS | 0.153 |
| 14 | `test_narrator_sfx_line_emits_resolved_sse_event_unless_module_off[False]` (Gate 2) | EXT-01 | ✅ PASS | 0.144 |
| 15 | `test_entity_forge_grammar_forbids_arrays_in_states` | EXT-02 | ✅ PASS | 0.001 |
| 16 | `test_critic_normalizes_keys_and_converts_to_contract_4` | EXT-02 | ✅ PASS | 0.001 |
| 17 | `test_critic_rejects_arrays_missing_agendas_count_and_duplicates` | EXT-02 | ✅ PASS | 0.001 |
| 18 | `test_forge_endpoint_generates_a_valid_pack_without_writing` (Gate 3) | EXT-02 | ✅ PASS | 0.095 |
| 19 | `test_forge_repairs_once_then_fails_cleanly` | EXT-02 | ✅ PASS | 0.105 |
| 20 | `test_forge_applies_atomically_in_one_state_override_node` | EXT-02 | ✅ PASS | 0.118 |
| 21 | `test_forge_refuses_a_pending_node_with_409` | EXT-02 | ✅ PASS | 0.093 |
| 22 | `test_real_gbnf_grammars_compile_and_constrain` | EXT-02 (llama-server réel) | ✅ PASS | 13.315 |
| 23 | `test_contract3_suggested_choices_are_optional_cleaned_and_bounded` | UI-01 (M9) | ✅ PASS | 0.001 |
| 24 | `test_grammar_and_instructions_request_four_axis_choices` | UI-01 (M9) | ✅ PASS | 0.001 |
| 25 | `test_fallback_choices_are_deterministic_and_cover_the_four_axes` | UI-01 (M9) | ✅ PASS | 0.001 |
| 26 | `test_sidecar_persists_llm_choices_and_completes_missing_axes` (Gate 4) | UI-01 (M9) | ✅ PASS | 0.235 |
| 27 | `test_pure_mode_streams_fallback_choices_and_root_has_choices` | UI-01 (M9) | ✅ PASS | 0.162 |

Fichiers : `tests/test_cln01_cleanup.py`, `tests/test_ext01_sfx.py`, `tests/test_ext02_entity_forger.py`,
`tests/test_ui01_choices.py` ; support partagé `tests/cog_support.py` (file `CogLlama.forges` pour l'Architecte).
`test_real_gbnf_grammars_compile_and_constrain` (M1) est étendu : il compile `entity_forge.gbnf` sur llama-server
réel et vérifie qu'aucun tableau n'apparaît dans les `initial_state` générés. Les tests marqués « Gate » reprennent
les critères d'acceptation du document de sprint.

## 2. Tests M9 — frontend (Vitest, 14 exécutions) et navigateur (Playwright, 4 exécutions)

| # | Test | Ticket | Fichier | Runner | Statut | Temps |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `test_bgm_manual_track_selector_overrides_cues_and_persists` | CLN-01 | `src/__tests__/bgm.test.tsx` | vitest | ✅ PASS | 391 ms |
| 2 | `test_feed_resolves_entity_id_speakers_in_old_nodes` | CLN-01 | `src/__tests__/stage.test.tsx` | vitest | ✅ PASS | < 300 ms |
| 3 | `test_sfx_player_procedural_fallback_and_file_playback` | EXT-01 | `src/__tests__/sfx.test.tsx` | vitest | ✅ PASS | < 300 ms |
| 4 | `test_sfx_player_is_polyphonic_up_to_four_voices` | EXT-01 | `src/__tests__/sfx.test.tsx` | vitest | ✅ PASS | < 300 ms |
| 5 | `test_sfx_volume_mute_and_independence_from_bgm_ducking` | EXT-01 | `src/__tests__/sfx.test.tsx` | vitest | ✅ PASS | < 300 ms |
| 6 | `test_sse_sfx_event_plays_without_ducking_and_respects_module_toggle` | EXT-01 (Gate 2) | `src/__tests__/sfx.test.tsx` | vitest | ✅ PASS | < 300 ms |
| 7 | `test_entity_forge_tab_is_default_previews_edits_and_injects` | EXT-02 (Gate 3) | `src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | 730 ms |
| 8 | `test_entity_forge_reports_critic_errors_by_key` | EXT-02 | `src/__tests__/handoff.test.tsx` | vitest | ✅ PASS | < 300 ms |
| 9 | `test_vn_fullscreen_is_the_default_layout_without_permanent_columns` | UI-01 (M9) (Gate 4) | `src/__tests__/vn_ui.test.tsx` | vitest | ✅ PASS | 312 ms |
| 10 | `test_vn_dialog_box_pages_lines_with_dynamic_nameplate` | UI-01 (M9) | `src/__tests__/vn_ui.test.tsx` | vitest | ✅ PASS | 540 ms |
| 11 | `test_vn_dock_opens_glass_modals_and_drawers_closed_by_escape_or_outside_click` | UI-01 (M9) (Gate 4) | `src/__tests__/vn_ui.test.tsx` | vitest | ✅ PASS | 810 ms |
| 12 | `test_vn_dialog_actions_open_edit_and_fork_in_the_log` | UI-01 (M9) | `src/__tests__/vn_ui.test.tsx` | vitest | ✅ PASS | 359 ms |
| 13 | `test_low_input_cards_send_in_one_click_and_pencil_fills_free_input` | UI-01 (M9) (Gate 4) | `src/__tests__/vn_ui.test.tsx` | vitest | ✅ PASS | 586 ms |
| 14 | `test_low_input_waits_for_sidecar_and_takes_streamed_choices` | UI-01 (M9) | `src/__tests__/vn_ui.test.tsx` | vitest | ✅ PASS | < 300 ms |
| 15 | `Lancement en Visual Novel plein écran : scène 100vw × 100vh, boîte de dialogue, aucun panneau permanent` | UI-01 (M9) (Gate 4) | `e2e/vn_fullscreen.spec.ts` | playwright | ✅ PASS | 3.7 s |
| 16 | `Mode « Flemme » : 4 cartes pondérées, envoi en 1 clic, crayon vers la saisie libre et Sublimer` | UI-01 (M9) (Gate 4) | `e2e/vn_fullscreen.spec.ts` | playwright | ✅ PASS | 12.2 s |
| 17 | `Modales et tiroirs vitrés : Log, Arbre, X-Ray, Audio, Entités, Forge, Campagnes — Esc et clic extérieur` | UI-01 (M9) (Gate 4) | `e2e/vn_fullscreen.spec.ts` | playwright | ✅ PASS | 7.4 s |
| 18 | `Session réelle : Visual Novel plein écran, 4 choix du World Updater, X-Ray et Forge` | UI-01 (M9) | `e2e/real/vn.real.spec.ts` | playwright (réel) | ✅ PASS | 5.6 s |

Vitest ne détaille la durée que des tests de plus de 300 ms ; les autres sont notés « < 300 ms ».

## 3. Non-régression et ajustements de tests existants

- **Suites antérieures (M0 à M8) :** 168 tests pytest, 83 Vitest et 11 Playwright, tous verts.
- **Assertions ajustées (ajouts voulus par la spec) :**
  - `test_config` et `test_module_controls` : nouveau module optionnel `module_f_sfx` (8 modules optionnels) ;
  - `test_turns` : `sfx` ajouté aux événements SSE autorisés ;
  - `test_bgm` : les assertions de fin de flux ignorent le nouvel événement `choices` ;
  - `modules.test.tsx` et `functional.spec.ts` (Test 3) : « 8/8 modules optionnels », `module_f_sfx` coupé en mode pur ;
  - `handoff.test.tsx` : la modale s'ouvre sur l'onglet « Forger avec l'IA » ; les tests d'import / export passent
    d'abord sur l'onglet « Import / Export JSON » ;
  - `themes.test.tsx` THEME-03 : `jrpg-vn` rend désormais le VN plein écran (badge locuteur dans la boîte de dialogue) ;
  - `themes.spec.ts` et `bgm.spec.ts` : les captures `jrpg-vn` passent par le dock (`X-Ray`, `Audio`) et le Log ;
  - `cognition.spec.ts` : Mara, localisée ailleurs, n'est plus témoin actif (recoupement de lieu CLN-01).
- **Correction d'un test instable :** `test_router` attendait 30 ms un événement planifié à 20 ms ; la granularité de
  l'horloge Windows (≈ 15,6 ms) le faisait échouer par intermittence. L'attente passe à 40 ms.
- **Infrastructure de test :**
  - thème par défaut `jrpg-vn` : Vitest épingle `classic` dans `src/test/setup.ts` (`setDefaultTheme`), Playwright via
    l'option de fixture `classicLayout` (`e2e/fixtures/app.ts`) ;
  - `mock_engines.py` : `suggested_choices` dans le faux World Updater, indication `sfx` quand le tour parle de porte ;
  - `fixtures.ts` : une ligne `sfx` dans le flux de référence.

## 4. Essais en environnement réel (hors pytest / Vitest / Playwright)

Détail complet : `gate_review_m9.md` § 3 ; données : `real_extensions_results.json` (essai 3, retenu),
`real_extensions_run1_results.json` et `real_extensions_run2_results.json`.

| Contrôle (essai 3, gemma-4 réel) | Résultat |
| --- | --- |
| Forge « Port-Brume » (3 PNJ) | HTTP 200 en 6.9 s, acceptée dès l'Architecte (736 tokens), **0 tableau** dans les `initial_state`, appliquée dans un nœud `state_override` |
| Sondage SFX bge-m3 (10 indications) | **10/10**, CPUExecutionProvider ; à chaud 0,19 à 0,29 ms, à froid ≈ 37 ms (430 ms au tout premier appel) |
| VRAM backend (bge-m3, SFX, forge, choix) | **0.0 Mio dédiés** sur tous les relevés |
| llama-server | 13951.5 → 13979.5 Mio à la 1re inférence (+28), puis plateau |
| Playwright réel (`vn.real.spec.ts`) | code retour 0 · captures `real_01` à `real_04` |

| Tour (essai 3) | Durée | Indications `sfx` → bruitages résolus (score) | Choix | UUID dans le flux / le texte |
| --- | --- | --- | --- | --- |
| T1 | 11.6 s | 3 → `door_creak` 0.66, `rain_thunder` 0.63 | llm · raison / empathie / audace / detour | non |
| T2 | 12.5 s | 2 → `glass_clink` 0.75, `rain_thunder` 0.63 | llm · raison / empathie / audace / detour | non |
| T3 | 21.1 s | 4 → `coin_pouch` 0.56, `rain_thunder` 0.63, `coin_pouch` 0.70, `rain_thunder` 0.63 | llm · raison / empathie / audace / detour | non |

Au tour 3, le Critic a fait réécrire la réponse (`correction_applied`) : la seconde passe, plus de 3 s après la
première, a réémis ses indications, d'où deux résolutions de `coin_pouch` et de `rain_thunder` (cooldown respecté).

Les **essais 1 et 2** ont révélé trois défauts, tous corrigés et couverts par un test : la grammaire
`entity_forge.gbnf` illisible par llama.cpp (essai 1, forge en HTTP 502), le doublon de témoins « L'aubergiste » /
« aubergiste » (essai 1) et le rappel SFX insuffisant sur les indications longues de gemma-4 (essais 1 et 2).

## 5. Sortie console complète — pytest

```text
============================= test session starts =============================
platform win32 -- Python 3.11.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Jijax\projets\better-silly\.venv\Scripts\python.exe
rootdir: c:\Users\Jijax\projets\better-silly
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 194 items

tests/test_bgm.py::test_bgm_semantic_matching_cpu_zero_vram PASSED       [  0%]
tests/test_bgm.py::test_bgm_hysteresis_avoids_thrashing PASSED           [  1%]
tests/test_bgm.py::test_bgm_manifest_validation_cache_and_scoring PASSED [  1%]
tests/test_bgm.py::test_bgm_endpoints_catalog_active_and_traversal PASSED [  2%]
tests/test_bgm.py::test_sidecar_emits_bgm_cue_on_scene_change PASSED     [  2%]
tests/test_bgm.py::test_bgm_respects_module_toggle_and_pure_mode PASSED  [  3%]
tests/test_bgm_forge.py::test_forge_bgm_workflow_and_fallback_when_no_audio_model PASSED [  3%]
tests/test_bgm_forge.py::test_campaign_export_reimport_includes_bgm_assets PASSED [  4%]
tests/test_campaign_backup.py::test_campaign_export_and_reimport_roundtrip PASSED [  4%]
tests/test_campaign_backup.py::test_campaign_import_rejects_corrupt_or_incompatible_archives PASSED [  5%]
tests/test_cln01_cleanup.py::test_resolve_speaker_name_exact_id_prefix_and_passthrough PASSED [  5%]
tests/test_cln01_cleanup.py::test_player_aliases_never_count_as_witnesses PASSED [  6%]
tests/test_cln01_cleanup.py::test_leading_articles_do_not_split_one_character_into_two_witnesses PASSED [  6%]
tests/test_cln01_cleanup.py::test_voice_mapper_resolves_uuid_and_prefix_speakers PASSED [  7%]
tests/test_cln01_cleanup.py::test_pipeline_resolves_uuid_speakers_in_sse_sqlite_and_feed PASSED [  7%]
tests/test_cln01_cleanup.py::test_prompt_builder_excludes_npc_located_elsewhere PASSED [  8%]
tests/test_cog01_epistemic_witnesses.py::test_contract3_new_fields_are_optional_and_backward_compatible PASSED [  8%]
tests/test_cog01_epistemic_witnesses.py::test_entity_creation_contract_is_unchanged PASSED [  9%]
tests/test_cog01_epistemic_witnesses.py::test_world_updater_grammar_and_instructions_declare_witnesses_and_projections PASSED [  9%]
tests/test_cog01_epistemic_witnesses.py::test_normalize_name_folds_case_accents_and_spaces PASSED [ 10%]
tests/test_cog01_epistemic_witnesses.py::test_stage_presence_is_rebuilt_from_stage_cues_and_speakers PASSED [ 10%]
tests/test_cog01_epistemic_witnesses.py::test_stage_cues_naming_entities_by_id_resolve_to_names PASSED [ 11%]
tests/test_cog01_epistemic_witnesses.py::test_lancedb_schema_migrates_transparently_and_legacy_memories_are_public PASSED [ 11%]
tests/test_cog01_epistemic_witnesses.py::test_upgrade_rows_completes_legacy_campaign_memories PASSED [ 12%]
tests/test_cog01_epistemic_witnesses.py::test_add_memory_normalizes_witnesses_and_extracts_wikilinks PASSED [ 12%]
tests/test_cog01_epistemic_witnesses.py::test_memory_lived_by_mara_alone_is_never_returned_to_julien_alone PASSED [ 13%]
tests/test_cog01_epistemic_witnesses.py::test_perspective_note_is_returned_only_to_present_witnesses PASSED [ 13%]
tests/test_cog01_epistemic_witnesses.py::test_sidecar_merges_stage_presence_into_witnesses[0.8-True] PASSED [ 14%]
tests/test_cog01_epistemic_witnesses.py::test_sidecar_merges_stage_presence_into_witnesses[0.5-False] PASSED [ 14%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_tokenize_significant_drops_stopwords_and_ubiquitous_narrative_words PASSED [ 15%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_lexical_overlap_formula_with_wikilink_bonus PASSED [ 15%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_hybrid_score_and_strict_admission_rule PASSED [ 16%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_off_topic_query_returns_no_memory PASSED [ 17%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_shared_significant_token_rescues_a_moderate_cosine PASSED [ 17%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_hop1_wikilink_neighbor_respects_lineage_witnesses_and_rarity PASSED [ 18%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_exclusion_and_cooldown_in_search_memories PASSED [ 18%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_bloc4_nodes_never_reinjected_in_bloc3 PASSED [ 19%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_budget_evicted_turns_become_recallable PASSED [ 19%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_cooldown_reads_traces_of_the_two_last_lineage_nodes PASSED [ 20%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_bloc3_shows_projections_of_present_characters_only PASSED [ 20%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_bloc3_stays_clean_when_nothing_passes_the_guard PASSED [ 21%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_default_top_k_is_three PASSED [ 21%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_rag_trace_column_migration_is_idempotent_and_immutable PASSED [ 22%]
tests/test_cog02_hybrid_rag_antioverfit.py::test_rag_trace_is_persisted_on_every_generated_node PASSED [ 22%]
tests/test_cog03_defragmenter_xray.py::test_cosine_similarity_is_pure_python_and_safe PASSED [ 23%]
tests/test_cog03_defragmenter_xray.py::test_case_a_redundant_memories_are_merged_without_mutating_the_past PASSED [ 23%]
tests/test_cog03_defragmenter_xray.py::test_case_a_guards[no_shared_token] PASSED [ 24%]
tests/test_cog03_defragmenter_xray.py::test_case_a_guards[no_shared_witness] PASSED [ 24%]
tests/test_cog03_defragmenter_xray.py::test_case_a_guards[below_threshold] PASSED [ 25%]
tests/test_cog03_defragmenter_xray.py::test_case_b_arbitration_evolution_is_annotated[0.75-True] PASSED [ 25%]
tests/test_cog03_defragmenter_xray.py::test_case_b_arbitration_evolution_is_annotated[0.65-False] PASSED [ 26%]
tests/test_cog03_defragmenter_xray.py::test_arbitration_chain_does_not_nest_markers PASSED [ 26%]
tests/test_cog03_defragmenter_xray.py::test_memory_consolidated_in_two_branches_stays_correct_in_each PASSED [ 27%]
tests/test_cog03_defragmenter_xray.py::test_sidecar_defragments_and_get_node_exposes_the_memory_trace PASSED [ 27%]
tests/test_cog03_defragmenter_xray.py::test_campaign_reimport_remaps_consolidation_pointers PASSED [ 28%]
tests/test_config.py::test_config_load_valid PASSED                      [ 28%]
tests/test_config.py::test_config_hot_reload PASSED                      [ 29%]
tests/test_config.py::test_config_watcher_detects_file_change PASSED     [ 29%]
tests/test_config.py::test_config_invalid_json_fallback PASSED           [ 30%]
tests/test_config.py::test_config_missing_file_fallback PASSED           [ 30%]
tests/test_config.py::test_config_schema_invalid_fallback PASSED         [ 31%]
tests/test_config.py::test_config_startup_fails_fast_on_invalid_matrix PASSED [ 31%]
tests/test_critic.py::test_critic_optimistic_stream_interruption PASSED  [ 32%]
tests/test_critic.py::test_tts_holds_until_critic_pass PASSED            [ 32%]
tests/test_critic.py::test_rejected_draft_saved_in_xray PASSED           [ 33%]
tests/test_critic.py::test_critic_grammar_enforces_categorized_violations PASSED [ 34%]
tests/test_dag.py::test_sqlite_runs_in_wal_mode PASSED                   [ 34%]
tests/test_dag.py::test_dag_linear_ancestors PASSED                      [ 35%]
tests/test_dag.py::test_node_states_decoupled_commit PASSED              [ 35%]
tests/test_dag.py::test_sidecar_failure_clones_parent_state PASSED       [ 36%]
tests/test_dag.py::test_root_node_uniqueness_constraint PASSED           [ 36%]
tests/test_dag.py::test_missing_parent_raises_integrity_error_mapped_to_404 PASSED [ 37%]
tests/test_dag.py::test_node_type_invariants_enforced_in_sql PASSED      [ 37%]
tests/test_dag.py::test_session_creation_bootstraps_committed_root_node PASSED [ 38%]
tests/test_dag.py::test_session_bootstrap_is_atomic PASSED               [ 38%]
tests/test_dag_tools.py::test_json_diff_detects_nested_changes PASSED    [ 39%]
tests/test_dag_tools.py::test_meta_pin_injected_across_branches PASSED   [ 39%]
tests/test_dag_tree.py::test_lightweight_tree_projection PASSED          [ 40%]
tests/test_dag_tree.py::test_actions_locked_when_sidecar_pending PASSED  [ 40%]
tests/test_entities.py::test_entity_crud_and_agenda_validation PASSED    [ 41%]
tests/test_ext01_sfx.py::test_manifest_is_auto_generated_with_eight_procedural_entries PASSED [ 41%]
tests/test_ext01_sfx.py::test_resolve_cue_matches_semantically_on_cpu[True] PASSED [ 42%]
tests/test_ext01_sfx.py::test_resolve_cue_matches_semantically_on_cpu[False] PASSED [ 42%]
tests/test_ext01_sfx.py::test_cooldown_is_per_sfx_and_per_session PASSED [ 43%]
tests/test_ext01_sfx.py::test_lru_cache_avoids_re_embedding_and_is_sub_millisecond PASSED [ 43%]
tests/test_ext01_sfx.py::test_files_in_the_bank_are_served_and_traversal_is_refused PASSED [ 44%]
tests/test_ext01_sfx.py::test_narrator_sfx_line_emits_resolved_sse_event_unless_module_off[True] PASSED [ 44%]
tests/test_ext01_sfx.py::test_narrator_sfx_line_emits_resolved_sse_event_unless_module_off[False] PASSED [ 45%]
tests/test_ext02_entity_forger.py::test_entity_forge_grammar_forbids_arrays_in_states PASSED [ 45%]
tests/test_ext02_entity_forger.py::test_critic_normalizes_keys_and_converts_to_contract_4 PASSED [ 46%]
tests/test_ext02_entity_forger.py::test_critic_rejects_arrays_missing_agendas_count_and_duplicates PASSED [ 46%]
tests/test_ext02_entity_forger.py::test_forge_endpoint_generates_a_valid_pack_without_writing PASSED [ 47%]
tests/test_ext02_entity_forger.py::test_forge_repairs_once_then_fails_cleanly PASSED [ 47%]
tests/test_ext02_entity_forger.py::test_forge_applies_atomically_in_one_state_override_node PASSED [ 48%]
tests/test_ext02_entity_forger.py::test_forge_refuses_a_pending_node_with_409 PASSED [ 48%]
tests/test_fork_edit.py::test_inline_edit_creates_sibling PASSED         [ 49%]
tests/test_fork_edit.py::test_prevent_duplicate_root_node PASSED         [ 50%]
tests/test_fork_edit.py::test_fork_creates_labeled_branch_anchor PASSED  [ 50%]
tests/test_handoff.py::test_handoff_export_contains_schema PASSED        [ 51%]
tests/test_handoff.py::test_handoff_import_strips_markdown_and_validates PASSED [ 51%]
tests/test_memory_store.py::test_lancedb_cpu_embedding_zero_vram PASSED  [ 52%]
tests/test_memory_store.py::test_rag_strict_branch_isolation PASSED      [ 52%]
tests/test_memory_store.py::test_rag_empty_lineage_short_circuits PASSED [ 53%]
tests/test_memory_store.py::test_real_bge_m3_cpu_embedding PASSED        [ 53%]
tests/test_memory_store.py::test_rag_filter_escapes_quotes PASSED        [ 54%]
tests/test_module_controls.py::test_hot_toggle_all_modules_off_runs_cleanly PASSED [ 54%]
tests/test_module_controls.py::test_module_routing_hot_switch_local_cloud_manual PASSED [ 55%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[False] PASSED [ 55%]
tests/test_module_controls.py::test_router_circuit_breaker_skips_dead_endpoint[True] PASSED [ 56%]
tests/test_module_controls.py::test_toggle_endpoints_report_breaker_and_reset PASSED [ 56%]
tests/test_multi_roll.py::test_multi_roll_creates_m_sibling_nodes PASSED [ 57%]
tests/test_multi_roll.py::test_multi_roll_omits_fixed_slot_for_parallel_dispatch PASSED [ 57%]
tests/test_multi_roll.py::test_multi_roll_defaults_to_three_on_cloud PASSED [ 58%]
tests/test_multi_roll.py::test_multi_roll_locks PASSED                   [ 58%]
tests/test_pause_and_forge.py::test_process_lifecycle_manager_sigterm_and_relaunch PASSED [ 59%]
tests/test_pause_and_forge.py::test_lifecycle_adopts_external_llama_server PASSED [ 59%]
tests/test_pause_and_forge.py::test_pause_and_forge_returns_409_when_sidecar_pending PASSED [ 60%]
tests/test_pause_and_forge.py::test_pause_and_forge_end_to_end_with_fake_comfyui PASSED [ 60%]
tests/test_pause_and_forge.py::test_sprite_layers_cutout_and_regions PASSED [ 61%]
tests/test_prompt_builder.py::test_prefix_cache_header_consistency PASSED [ 61%]
tests/test_prompt_builder.py::test_role_directive_placement_at_tail PASSED [ 62%]
tests/test_prompt_builder.py::test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged PASSED [ 62%]
tests/test_prompt_builder.py::test_budget_evicts_only_oldest_history PASSED [ 63%]
tests/test_prompt_builder.py::test_oversized_tail_tightens_history_with_warning PASSED [ 63%]
tests/test_prompt_builder.py::test_npc_initiative_has_empty_block_7_and_pending_state_is_rejected PASSED [ 64%]
tests/test_prompt_builder.py::test_overrides_are_merged_into_effective_world_state PASSED [ 64%]
tests/test_prompt_builder.py::test_llama_server_token_counter_exact_cached_and_fallback PASSED [ 65%]
tests/test_prompt_builder.py::test_token_counter_circuit_breaker_skips_unreachable_server PASSED [ 65%]
tests/test_real_llama.py::test_real_gbnf_grammars_compile_and_constrain PASSED [ 66%]
tests/test_real_llama.py::test_jsonl_gbnf_stream_parser_real_llama PASSED [ 67%]
tests/test_real_llama.py::test_real_prefix_cache_reuse PASSED            [ 67%]
tests/test_router.py::test_router_local_slot_and_gbnf PASSED             [ 68%]
tests/test_router.py::test_router_omits_id_slot_when_slot_is_null PASSED [ 68%]
tests/test_router.py::test_router_automatic_fallback_on_timeout PASSED   [ 69%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-HTTP_5XX] PASSED [ 69%]
tests/test_router.py::test_router_fallback_on_cloud_5xx_and_429[handler-RATE_LIMITED] PASSED [ 70%]
tests/test_router.py::test_router_fallback_on_invalid_gbnf PASSED        [ 70%]
tests/test_router.py::test_router_null_fallback_returns_error_envelope PASSED [ 71%]
tests/test_router.py::test_router_unknown_and_non_llm_modules PASSED     [ 71%]
tests/test_router.py::test_envelope_metrics_capture PASSED               [ 72%]
tests/test_router.py::test_cloud_injects_jsonl_directive_at_tail PASSED  [ 72%]
tests/test_router.py::test_cloud_missing_api_key_falls_back PASSED       [ 73%]
tests/test_router.py::test_llama_chat_template_fetched_once_and_cached PASSED [ 73%]
tests/test_router.py::test_llama_chat_template_falls_back_to_raw_prompt PASSED [ 74%]
tests/test_router_stream.py::test_stream_local_yields_deltas_then_envelope PASSED [ 74%]
tests/test_router_stream.py::test_stream_falls_back_before_first_chunk PASSED [ 75%]
tests/test_router_stream.py::test_stream_interruption_midway_does_not_fall_back PASSED [ 75%]
tests/test_router_stream.py::test_stream_consumer_close_releases_upstream PASSED [ 76%]
tests/test_router_stream.py::test_stream_null_fallback_error_envelope PASSED [ 76%]
tests/test_router_stream.py::test_stream_cloud_primary_injects_jsonl_directive PASSED [ 77%]
tests/test_sidecar.py::test_sidecar_json_merge_patch_rfc7396 PASSED      [ 77%]
tests/test_sidecar.py::test_sidecar_status_transition_to_committed PASSED [ 78%]
tests/test_sidecar.py::test_pacing_directive_injected_in_next_turn PASSED [ 78%]
tests/test_sidecar.py::test_merge_patch_rejects_mutable_arrays PASSED    [ 79%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[timeout] PASSED [ 79%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[provider_error] PASSED [ 80%]
tests/test_sidecar.py::test_sidecar_failed_clones_parent_state_in_node_states[invalid_json] PASSED [ 80%]
tests/test_sidecar.py::test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater PASSED [ 81%]
tests/test_sidecar.py::test_agenda_deltas_accept_entity_qualified_ids PASSED [ 81%]
tests/test_sidecar.py::test_scene_cue_carried_across_lineage PASSED      [ 82%]
tests/test_stage_projection.py::test_lineage_projection_keeps_stage_cues_only PASSED [ 82%]
tests/test_state_override.py::test_state_override_endpoint_persists_entities_overrides PASSED [ 83%]
tests/test_state_override.py::test_state_override_validation PASSED      [ 84%]
tests/test_state_override.py::test_apply_merge_patch_rfc7396 PASSED      [ 84%]
tests/test_sublimator.py::test_sublimator_preserves_user_intent_and_stores_both_texts PASSED [ 85%]
tests/test_sublimator.py::test_sublimator_helpers PASSED                 [ 85%]
tests/test_tag_parser.py::test_parser_output_is_independent_of_chunking PASSED [ 86%]
tests/test_tag_parser.py::test_parser_emits_nothing_before_line_completion PASSED [ 86%]
tests/test_tag_parser.py::test_parser_salvages_or_drops_malformed_lines PASSED [ 87%]
tests/test_tag_parser.py::test_unknown_objects_without_text_are_dropped PASSED [ 87%]
tests/test_tag_parser.py::test_render_plain_text PASSED                  [ 88%]
tests/test_tag_parser.py::test_jsonl_gbnf_stream_parser PASSED           [ 88%]
tests/test_tag_parser.py::test_jsonl_stage_and_dialogue_dispatch PASSED  [ 89%]
tests/test_tag_parser.py::test_jsonl_parser_ignores_markdown_code_fences PASSED [ 89%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[crlf_multi_object_and_prose] PASSED [ 90%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[truncated_and_malformed] PASSED [ 90%]
tests/test_tag_parser.py::test_jsonl_parser_reference_edge_cases[redundant_stage_cues] PASSED [ 91%]
tests/test_themes.py::test_custom_theme_endpoint_validates_and_ignores_malformed PASSED [ 91%]
tests/test_themes.py::test_theme_package_schema_round_trip PASSED        [ 92%]
tests/test_tts.py::test_tts_cpu_inference_zero_vram PASSED               [ 92%]
tests/test_tts.py::test_tts_voice_mapping_per_character PASSED           [ 93%]
tests/test_tts.py::test_tts_text_cleaning PASSED                         [ 93%]
tests/test_turns.py::test_optimistic_streaming_with_critic_retry PASSED  [ 94%]
tests/test_turns.py::test_npc_initiative_null_input PASSED               [ 94%]
tests/test_turns.py::test_sse_emits_typed_events_without_raw_json_leaks PASSED [ 95%]
tests/test_turns.py::test_empty_response_rolls_back PASSED               [ 95%]
tests/test_turns.py::test_client_disconnect_rolls_back PASSED            [ 96%]
tests/test_turns.py::test_turn_concurrency_and_state_guards PASSED       [ 96%]
tests/test_turns.py::test_critic_unavailable_or_exhausted_keeps_last_draft PASSED [ 97%]
tests/test_ui01_choices.py::test_contract3_suggested_choices_are_optional_cleaned_and_bounded PASSED [ 97%]
tests/test_ui01_choices.py::test_grammar_and_instructions_request_four_axis_choices PASSED [ 98%]
tests/test_ui01_choices.py::test_fallback_choices_are_deterministic_and_cover_the_four_axes PASSED [ 98%]
tests/test_ui01_choices.py::test_sidecar_persists_llm_choices_and_completes_missing_axes PASSED [ 99%]
tests/test_ui01_choices.py::test_pure_mode_streams_fallback_choices_and_root_has_choices PASSED [100%]

- generated xml file: C:\Users\Jijax\AppData\Local\Temp\claude\17bff71918d72d9a\59b99639-99be-4d1d-a2ce-459dd3c7e0c0\scratchpad\m9_junit.xml -
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.4-final-0 _______________

Name                                     Stmts   Miss  Cover
------------------------------------------------------------
backend\__init__.py                          1      0   100%
backend\api\__init__.py                      0      0   100%
backend\api\assets.py                      132      7    95%
backend\api\audio.py                       146      5    97%
backend\api\backup.py                       53      3    94%
backend\api\config.py                       55      0   100%
backend\api\dag_tools.py                    59      0   100%
backend\api\entities.py                    128      4    97%
backend\api\guards.py                       14      0   100%
backend\api\modules.py                      17      0   100%
backend\api\nodes.py                        62      1    98%
backend\api\sessions.py                     31      4    87%
backend\api\turns.py                        85      1    99%
backend\config.py                          387     16    96%
backend\connectors\__init__.py               0      0   100%
backend\connectors\base.py                  72      5    93%
backend\connectors\cloud_openai.py          68      3    96%
backend\connectors\llama_cpp.py             98      7    93%
backend\database.py                        440     28    94%
backend\main.py                            138     22    84%
backend\memory\__init__.py                   0      0   100%
backend\memory\defragmenter.py              84      4    95%
backend\memory\graph_rag.py                 55      0   100%
backend\memory\memory_store.py             288     10    97%
backend\memory\witnesses.py                 85      5    94%
backend\models\__init__.py                   0      0   100%
backend\models\contracts.py                137      5    96%
backend\models\dag.py                      163      2    99%
backend\modules\__init__.py                  0      0   100%
backend\modules\choices.py                  39      0   100%
backend\modules\critic.py                   47      2    96%
backend\modules\entity_forger.py           126     11    91%
backend\modules\pacing_controller.py        63      6    90%
backend\modules\sidecar.py                 173     23    87%
backend\modules\sublimator.py               69      2    97%
backend\modules\world_updater.py           108      0   100%
backend\multimodal\__init__.py               0      0   100%
backend\multimodal\bgm_engine.py           177      1    99%
backend\multimodal\comfy_bridge.py         584     49    92%
backend\multimodal\sfx_engine.py           145      7    95%
backend\multimodal\tag_parser.py            98      4    96%
backend\multimodal\tts_engine.py           136      4    97%
backend\orchestrator\__init__.py             0      0   100%
backend\orchestrator\campaign.py           247     16    94%
backend\orchestrator\handoff.py             90      5    94%
backend\orchestrator\merge_patch.py         21      0   100%
backend\orchestrator\prompt_builder.py     207      2    99%
backend\orchestrator\state_diff.py          38      0   100%
backend\orchestrator\tokens.py              48      2    96%
backend\orchestrator\turn_pipeline.py      317     19    94%
backend\router\__init__.py                   0      0   100%
backend\router\provider_router.py          193      5    97%
backend\themes.py                           83      4    95%
------------------------------------------------------------
TOTAL                                     5807    294    95%
============================ 194 passed in 55.08s =============================
```

## 6. Sortie console complète — Vitest (couverture, codes couleur ANSI retirés)

```text

 RUN  v3.2.7 C:/Users/Jijax/projets/better-silly/frontend
      Coverage enabled with v8

 ✓ src/__tests__/themes.test.tsx (4 tests) 2075ms
   ✓ THEME-03 — thème JRPG / Visual Novel > test_jrpg_vn_theme_renders_speaker_nameplate_and_vn_stage  1491ms
   ✓ THEME-05 — thèmes externes > test_custom_theme_injected_in_registry  568ms
 ✓ src/__tests__/sidecar.test.tsx (3 tests) 1079ms
   ✓ Sidecar (UI) > test_pending_node_is_polled_until_sidecar_commits  720ms
 ✓ src/__tests__/layout.test.tsx (6 tests) 1170ms
   ✓ sessionStore / activeNodeId > test_submit_turn_streams_live_events_then_selects_committed_node  553ms
 ✓ src/__tests__/bgm.test.tsx (4 tests) 1169ms
   ✓ BGM-03 — barre BGM & auto-ducking > test_bgm_auto_ducking_lowers_volume_during_tts  587ms
   ✓ BGM-03 — barre BGM & auto-ducking > test_bgm_manual_track_selector_overrides_cues_and_persists  391ms
 ✓ src/__tests__/campaign.test.tsx (2 tests) 1220ms
   ✓ CampaignManagerModal > test_campaign_manager_exports_and_imports  770ms
   ✓ CampaignManagerModal > test_campaign_manager_reports_rejected_archive  448ms
 ✓ src/__tests__/diff_pins.test.tsx (4 tests) 1357ms
   ✓ BranchDiffModal > test_branch_diff_modal_renders_nested_changes  740ms
   ✓ Méta-pins > test_pin_fact_from_message_and_toggle_injection  416ms
 ✓ src/__tests__/fork_edit.test.tsx (4 tests) 1483ms
   ✓ MessageBubble > test_message_bubble_inline_edit_creates_sibling  572ms
   ✓ MessageBubble > test_fork_here_creates_labeled_branch_and_is_locked_when_pending  522ms
 ✓ src/__tests__/xray.test.tsx (7 tests) 1635ms
   ✓ StateEditor > test_state_editor_creates_state_override_node  693ms
   ✓ StateEditor > test_entities_overrides_persisted  424ms
 ✓ src/__tests__/multi_roll.test.tsx (3 tests) 1665ms
   ✓ MultiRollSelector > test_multi_roll_selector_shows_m_candidates_and_explores_choice  1195ms
 ✓ src/__tests__/modules.test.tsx (3 tests) 2206ms
   ✓ ModuleControlPanel > test_module_control_panel_hot_toggles_and_routing  1398ms
   ✓ ModuleControlPanel > test_pure_mode_hides_stage_audio_and_sublimator  492ms
   ✓ ModuleControlPanel > test_module_panel_reports_errors_and_open_breakers  312ms
 ✓ src/__tests__/entities.test.tsx (2 tests) 2395ms
   ✓ EntityEditorModal > test_entity_editor_isolates_sections_and_validates_agendas  1990ms
   ✓ EntityEditorModal > test_entity_editor_soft_delete_and_update  403ms
 ✓ src/__tests__/vn_ui.test.tsx (6 tests) 2696ms
   ✓ UI-01 — plein écran Visual Novel > test_vn_fullscreen_is_the_default_layout_without_permanent_columns  312ms
   ✓ UI-01 — plein écran Visual Novel > test_vn_dialog_box_pages_lines_with_dynamic_nameplate  540ms
   ✓ UI-01 — plein écran Visual Novel > test_vn_dock_opens_glass_modals_and_drawers_closed_by_escape_or_outside_click  810ms
   ✓ UI-01 — plein écran Visual Novel > test_vn_dialog_actions_open_edit_and_fork_in_the_log  359ms
   ✓ UI-01 — mode « Flemme / Low-Input » > test_low_input_cards_send_in_one_click_and_pencil_fills_free_input  586ms
 ✓ src/__tests__/handoff.test.tsx (4 tests) 2721ms
   ✓ PromptPackageModal > test_prompt_package_export_and_one_click_copy  1172ms
   ✓ PromptPackageModal > test_prompt_package_import_reports_exact_key_then_succeeds  529ms
   ✓ PromptPackageModal > test_entity_forge_tab_is_default_previews_edits_and_injects  730ms
 ✓ src/__tests__/sublimator.test.tsx (3 tests) 3453ms
   ✓ InputBar — Sublimateur > test_input_bar_sublimation_preview_edit_and_send_both_texts  1648ms
   ✓ InputBar — Sublimateur > test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw  1082ms
   ✓ InputBar — Sublimateur > test_input_bar_sublimator_disabled_bypass  721ms
 ✓ src/__tests__/forge.test.tsx (5 tests) 3522ms
   ✓ Pause & Forge > test_forge_modal_reports_sidecar_conflict  729ms
   ✓ Pause & Forge > test_forge_modal_tracks_steps_and_refreshes_stage  1404ms
   ✓ Pause & Forge > test_forge_modal_bgm_section_submits_music_loop  1221ms
 ✓ src/__tests__/tagParser.test.ts (8 tests) 34ms
 ✓ src/__tests__/client.test.ts (3 tests) 42ms
 ✓ src/__tests__/theme_contrast.test.ts (1 test) 14ms
 ✓ src/__tests__/cognition.test.tsx (4 tests) 372ms
 ✓ src/__tests__/sfx.test.tsx (4 tests) 275ms
 ✓ src/__tests__/critic.test.tsx (2 tests) 361ms
 ✓ src/__tests__/stage.test.tsx (6 tests) 628ms
   ✓ Scène Visual Novel > test_stage_follows_lineage_scene_and_tts_speaker  392ms
 ✓ src/__tests__/dag.test.tsx (5 tests) 737ms
 ✓ src/__tests__/audio.test.tsx (4 tests) 867ms
   ✓ Lecteur TTS > test_audio_plays_only_after_tts_release  313ms
   ✓ Lecteur TTS > test_audio_sequences_segments_and_exposes_speaking_character  411ms

 Test Files  24 passed (24)
      Tests  97 passed (97)
   Start at  19:11:48
   Duration  18.68s (transform 1.78s, setup 49.71s, collect 19.35s, tests 33.17s, environment 147.57s, prepare 7.18s)

 % Coverage report from v8
-------------------|---------|----------|---------|---------|-------------------
File               | % Stmts | % Branch | % Funcs | % Lines | Uncovered Line #s 
-------------------|---------|----------|---------|---------|-------------------
All files          |   95.65 |    87.23 |   83.44 |   95.65 |                   
 src               |   89.65 |       90 |     100 |   89.65 |                   
  App.tsx          |   89.65 |       90 |     100 |   89.65 | 31-33             
 src/api           |   67.09 |    76.47 |   26.66 |   67.09 |                   
  client.ts        |   67.09 |    75.75 |      25 |   67.09 | ...48-156,158,162 
  types.ts         |       0 |        0 |       0 |       0 |                   
 src/components    |   94.36 |    89.47 |   88.88 |   94.36 |                   
  Layout3Col.tsx   |     100 |      100 |     100 |     100 |                   
  ...eSwitcher.tsx |   91.75 |    86.66 |   83.33 |   91.75 | 23-24,67-72       
 ...components/dag |   97.93 |    87.31 |      80 |   97.93 |                   
  ...agerModal.tsx |      98 |    70.96 |     100 |      98 | 10-11             
  DagTreeView.tsx  |     100 |    87.69 |   85.71 |     100 | ...25-126,136,173 
  ...tionPanel.tsx |   95.23 |      100 |   61.53 |   95.23 | 89-91,106-108     
 ...nents/entities |   96.75 |       80 |   86.27 |   96.75 |                   
  ...itorModal.tsx |    94.8 |    83.78 |      80 |    94.8 | ...37,274,284-287 
  ...orgePanel.tsx |    97.9 |    68.88 |    90.9 |    97.9 | 14,73,135         
  ...kageModal.tsx |   98.76 |    85.36 |   93.33 |   98.76 | 58,62             
 ...omponents/feed |   96.65 |    92.09 |    92.3 |   96.65 |                   
  AudioPlayer.tsx  |     100 |      100 |   66.66 |     100 |                   
  BgmBar.tsx       |   97.77 |    93.24 |     100 |   97.77 | 18-19,27          
  FeedPanel.tsx    |   91.76 |    73.52 |     100 |   91.76 | 21-23,43,64-66    
  InputBar.tsx     |   98.74 |    92.42 |   93.33 |   98.74 | 63,69             
  ...ageBubble.tsx |   96.86 |       94 |   91.66 |   96.86 | ...16,207,251-253 
  ...lSelector.tsx |     100 |      100 |     100 |     100 |                   
  SfxControls.tsx  |    87.5 |    82.35 |      80 |    87.5 | 9-10,18,46-49     
 ...mponents/stage |   99.02 |    88.29 |      75 |   99.02 |                   
  ...terSprite.tsx |     100 |     92.3 |     100 |     100 | 37-40             
  ForgeModal.tsx   |   98.31 |    81.48 |   71.42 |   98.31 | 152,155,269,276   
  ...ovelStage.tsx |     100 |    97.18 |   77.77 |     100 | 39,43             
 src/components/vn |   95.36 |    92.34 |   86.66 |   95.36 |                   
  ...ceOverlay.tsx |     100 |      100 |     100 |     100 |                   
  LogView.tsx      |     100 |      100 |     100 |     100 |                   
  VnDialogBox.tsx  |   89.72 |    88.42 |   81.81 |   89.72 | 24-32,48,105-109  
  VnOverlays.tsx   |     100 |      100 |     100 |     100 |                   
  VnViewport.tsx   |   97.43 |     92.1 |   77.77 |   97.43 | 51-53             
 ...omponents/xray |   98.19 |    89.19 |   93.47 |   98.19 |                   
  ...DiffModal.tsx |   96.84 |    90.32 |     100 |   96.84 | 93-95             
  ...moryPanel.tsx |     100 |    85.24 |     100 |     100 | ...,95-97,102,136 
  ...PinsPanel.tsx |     100 |      100 |      75 |     100 |                   
  ...trolPanel.tsx |   98.44 |    87.14 |     100 |   98.44 | 71-72             
  PromptViewer.tsx |    96.1 |      100 |     100 |    96.1 | 54-56             
  ...arSummary.tsx |     100 |    94.44 |     100 |     100 | 20                
  StateEditor.tsx  |   96.36 |    82.22 |      75 |   96.36 | 70,114-116        
  XRayPanel.tsx    |     100 |    97.36 |     100 |     100 | 24                
 src/store         |   93.01 |    77.77 |   93.18 |   93.01 |                   
  sessionStore.ts  |   93.01 |    77.77 |   93.18 |   93.01 | ...65-466,483-484 
 src/themes        |   98.42 |    94.44 |     100 |   98.42 |                   
  loader.ts        |     100 |       95 |     100 |     100 | 41                
  registry.ts      |   97.53 |    94.11 |     100 |   97.53 | 86-87             
 src/utils         |   95.85 |    84.78 |      95 |   95.85 |                   
  bgmPlayer.ts     |   92.82 |    82.02 |    92.3 |   92.82 | ...16-218,220-222 
  mergePatch.ts    |   95.91 |    90.47 |     100 |   95.91 | 60-61             
  nodes.ts         |     100 |    90.47 |     100 |     100 | 11,18             
  sfxPlayer.ts     |   95.54 |    73.52 |   90.47 |   95.54 | ...45,156-161,182 
  stage.ts         |   98.78 |     90.1 |     100 |   98.78 | 101               
  tagParser.ts     |   97.12 |       84 |     100 |   97.12 | 48-49,138-139     
  treeLayout.ts    |     100 |      100 |     100 |     100 |                   
-------------------|---------|----------|---------|---------|-------------------
```

## 7. Sortie console complète — Playwright

```text

Running 14 tests using 1 worker

  ok  1 [chromium] › e2e\bgm.spec.ts:43:1 › bgm_cue au changement de scène, lecture WebAudio, auto-ducking pendant le TTS et Quick-Load (5.7s)
  ok  2 [chromium] › e2e\bgm.spec.ts:76:1 › Barre BGM en classic / jrpg-vn, clair / sombre — captures (4.2s)
  ok  3 [chromium] › e2e\bgm.spec.ts:108:1 › Forge d'une boucle musicale via la modale Pause & Forge, indexée pour la scène (5.3s)
  ok  4 [chromium] › e2e\cognition.spec.ts:36:1 › X-Ray « Mémoire » : rappel hors Bloc 4, projections colorées, éviction et cooldown (12.5s)
  ok  5 [chromium] › e2e\functional.spec.ts:25:1 › Test 1 — Layout 3 colonnes, tours SSE, DAG, Fork, édition inline et State Diff (10.1s)
  ok  6 [chromium] › e2e\functional.spec.ts:88:1 › Test 2 — Stage Visual Novel (calques, assombrissement, décor) et lecteur TTS après validation Critic (10.3s)
  ok  7 [chromium] › e2e\functional.spec.ts:139:1 › Test 3 — Panneau Modules : mode pur à chaud, tour sans Sidecar, réactivation (6.1s)
  ok  8 [chromium] › e2e\functional.spec.ts:185:1 › Test 4 — Export .zip réel et réimport de la campagne via CampaignManagerModal (6.0s)
  ok  9 [chromium] › e2e\themes.spec.ts:31:1 › Bascule à chaud thème × mode, sans interrompre le stream SSE ni la lecture TTS (7.0s)
  ok 10 [chromium] › e2e\themes.spec.ts:87:1 › Audit visuel comparatif 2×2 — classic / jrpg-vn × sombre / clair (6.6s)
[WebServer] WARNING:orchestrator.themes:external theme pirate.json ignored: Value error, forbidden characters in token value: 'red; } body { display: none'
[WebServer] WARNING:orchestrator.themes:external theme pirate.json ignored: Value error, forbidden characters in token value: 'red; } body { display: none'
  ok 11 [chromium] › e2e\themes.spec.ts:133:1 › Thème externe data/themes/*.json : chargé, listé, appliqué en clair et en sombre (454ms)
  ok 12 [chromium] › e2e\vn_fullscreen.spec.ts:34:1 › Lancement en Visual Novel plein écran : scène 100vw × 100vh, boîte de dialogue, aucun panneau permanent (3.7s)
  ok 13 [chromium] › e2e\vn_fullscreen.spec.ts:72:1 › Mode « Flemme » : 4 cartes pondérées, envoi en 1 clic, crayon vers la saisie libre et Sublimer (12.2s)
  ok 14 [chromium] › e2e\vn_fullscreen.spec.ts:112:1 › Modales et tiroirs vitrés : Log, Arbre, X-Ray, Audio, Entités, Forge, Campagnes — Esc et clic extérieur (7.4s)

  14 passed (1.8m)
```
