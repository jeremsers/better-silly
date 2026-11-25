# TEST REPORT — Version `v2.0.0` (`v2.0.0-civilizational-seed`) · Sprint 1 (`V2-J1`)

*Noyau cognitif CPU 7 étages (`TAX-01`), Transmission différentielle (`LatentTransmissionProjector`), Banc d'audit modulaire (`AUDIT-01`) & Lanceur One-Click (`scripts/run_v2.ps1`)*

| Champ | Valeur |
| :--- | :--- |
| **Date d'exécution** | 2026-11-25 (Sprint 1 + Boucle Correction 1 clôturée à 05:36 +0100) |
| **Version du jalon** | `v2.0.0-civilizational-seed` — Sprint 1 + Correction 1 (`V2-J1` débloqué) |
| **Spécifications archivées** | `tech_specs/v2.0.0-civilizational-seed/specs_v2.0.0_civilizational_seed.md` & `backlog_v2.0.0_archive.md` (sources vivantes dans `docs/`) |
| **Environnement** | Windows · Python 3.11.4 · pytest 9.2.0 · pytest-cov 7.1.0 · Pydantic 2.14.3 · NumPy 2.4.6 · ONNX Runtime (`CPUExecutionProvider`) |
| **Services réels (Passe 2)** | `llama-server` b12032 + `gemma-4-26B-A4B-it-UD-IQ4_NL.gguf` (port `127.0.0.1:8080`) · `bge-m3` ONNX CPU (`models/bge-m3-onnx`) |
| **Tests Sprint 1 (`v2.0.0`)** | **23 passed, 0 failed, 0 skipped** en 2,98 s |
| **Couverture nouveaux modules** | **92 %** sur `backend/cognitive/` + `backend/audit/` (2 423 statements, 197 manquants) |
| **Non-régression backend complète** | **214 passed, 0 failed** en 41,02 s (incluant M0–M9, `test_router.py`, `test_router_stream.py`) |
| **Outillage One-Click (`run_v2.ps1`)** | `dry-run` (exit `0`), `pytest` (exit `0`), `audit-cpu` `mock`/`bge_m3` (exit `0`), `audit-gemma4` (exit `0`) |
| **Invariance VRAM (Sprint 1 CPU)** | **0 Mo VRAM supplémentaire** (confirmé sur `pytest`, `dry-run`, `audit-cpu mock` et `audit-cpu bge_m3`) |

---

## 1. Commandes exécutées

```powershell
# Tests Sprint 1 avec couverture détaillée
.\.venv\Scripts\python.exe -m pytest tests/test_v2_tax01_taxonomy_and_solver.py tests/test_v2_tax01_pipeline_and_transmission.py tests/test_v2_audit01_harness.py --cov=backend.cognitive --cov=backend.audit --cov-report=term-missing

# Non-régression backend complète (via lanceur One-Click)
.\RUN_V2_AUDIT.bat -Mode pytest

# Dry-run de tous les profils & self-check du registre de services / cleanup
.\RUN_V2_AUDIT.bat -Mode dry-run
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run_v2.ps1 -Mode self-check

# Campagne CPU de calibration (5 520 runs, 0 Mo VRAM)
.\RUN_V2_AUDIT.bat -Mode audit-cpu

# Passe 2 qualitative réelle sur gemma-4 + bge-m3 (80 runs / 240 tours)
.\RUN_V2_AUDIT.bat -Mode audit-gemma4
```

---

## 2. Tests Sprint 1 (`pytest`, 21 exécutions — 100 % PASS)

| # | Fichier | Test | Tickets | Statut |
| :---: | :--- | :--- | :--- | :---: |
| 1 | `test_v2_tax01_taxonomy_and_solver.py` | `test_taxonomy_has_27_canonical_coordinates` | `TAX-01.1` | PASS |
| 2 | `test_v2_tax01_taxonomy_and_solver.py` | `test_entity_cognitive_state_enforces_7_axes_and_unique_rows` | `TAX-01.1` | PASS |
| 3 | `test_v2_tax01_taxonomy_and_solver.py` | `test_simulation_hyperparams_roundtrip_yaml_json_and_hash` | `TAX-01.1` | PASS |
| 4 | `test_v2_tax01_taxonomy_and_solver.py` | `test_solver_determinism_bit_for_bit` | `TAX-01.2` | PASS |
| 5 | `test_v2_tax01_taxonomy_and_solver.py` | `test_solver_zero_incompatibility_violations_over_1000_npcs` | `TAX-01.2` | PASS |
| 6 | `test_v2_tax01_taxonomy_and_solver.py` | `test_solver_niche_compensation_on_90_percent_conserver_zone` | `TAX-01.2` | PASS |
| 7 | `test_v2_tax01_taxonomy_and_solver.py` | `test_solver_i0_not_artificially_coupled_to_regle_preuve` | `TAX-01.2` | PASS |
| 8 | `test_v2_tax01_taxonomy_and_solver.py` | `test_solver_cpu_benchmark_32_npcs_under_10ms` | `TAX-01.2` | PASS |
| 9 | `test_v2_tax01_pipeline_and_transmission.py` | `test_stage1_frontal_opposition_is_strong_activation_not_blind_spot` | `TAX-01.3` | PASS |
| 10 | `test_v2_tax01_pipeline_and_transmission.py` | `test_stage2_situated_intelligence_in_vs_out_domain_and_load_shift` | `TAX-01.3` | PASS |
| 11 | `test_v2_tax01_pipeline_and_transmission.py` | `test_stage2_noise_reproducibility_on_same_seed` | `TAX-01.3` | PASS |
| 12 | `test_v2_tax01_pipeline_and_transmission.py` | `test_stage4_to_7_framing_flip_cold_reversal_immutability_and_parallax` | `TAX-01.4` | PASS |
| 13 | `test_v2_tax01_pipeline_and_transmission.py` | `test_transmission_relative_color_polarities_regimes_and_no_leaks` | `TAX-01.5` | PASS |
| 14 | `test_v2_tax01_pipeline_and_transmission.py` | `test_stage7_plank_replacement_and_lying_friction_accumulation` | `TAX-01.4` | PASS |
| 15 | `test_v2_tax01_pipeline_and_transmission.py` | `test_llama_cpp_connector_thinking_budget_and_gbnf_guard` | `TAX-01.5` | PASS |
| 16 | `test_v2_audit01_harness.py` | `test_planner_dry_run_under_1s_and_paired_seeds_across_modes` | `AUDIT-01.1` | PASS |
| 17 | `test_v2_audit01_harness.py` | `test_runner_crash_resume_isolation_determinism_and_cache` | `AUDIT-01.2` | PASS |
| 18 | `test_v2_audit01_harness.py` | `test_aggregator_classifies_all_four_labels_and_2d_synergy` | `AUDIT-01.3` | PASS |
| 19 | `test_v2_audit01_harness.py` | `test_triage_non_destructive_atomic_judge_and_golden_set_gate` | `AUDIT-01.4` | PASS |
| 20 | `test_v2_audit01_harness.py` | `test_html_report_standalone_blind_curtain_and_golden_set_compatibility` | `AUDIT-01.5` | PASS |
| 21 | `test_v2_audit01_harness.py` | `test_cli_end_to_end_all_5_probes_and_compile_only` | `AUDIT-01.1–01.5` | PASS |

---

## 3. Couverture par module (`backend/cognitive/` & `backend/audit/`)

| Module | Statements | Manquants | Couverture |
| :--- | :---: | :---: | :---: |
| `backend/cognitive/pipeline_stages_1_3.py` | 92 | 0 | **100 %** |
| `backend/cognitive/turn_engine.py` | 25 | 0 | **100 %** |
| `backend/cognitive/pipeline_stages_4_7.py` | 151 | 2 | **99 %** |
| `backend/cognitive/taxonomy.py` | 34 | 1 | **97 %** |
| `backend/cognitive/models.py` | 243 | 12 | **95 %** |
| `backend/cognitive/solver.py` | 133 | 7 | **95 %** |
| `backend/cognitive/transmission.py` | 143 | 9 | **94 %** |
| `backend/cognitive/world_tensor.py` | 73 | 11 | **85 %** |
| `backend/cognitive/embedding_bridge.py` | 131 | 26 | **80 %** |
| `backend/audit/probes/` (6 sondes) | 147 | 3 | **98 %** |
| `backend/audit/planner.py` | 118 | 4 | **97 %** |
| `backend/audit/html_compiler.py` | 90 | 4 | **96 %** |
| `backend/audit/aggregator.py` | 287 | 15 | **95 %** |
| `backend/audit/golden_set.py` | 70 | 5 | **93 %** |
| `backend/audit/profile.py` | 78 | 6 | **92 %** |
| `backend/audit/adapters/base.py` | 48 | 5 | **90 %** |
| `backend/audit/cli.py` | 68 | 7 | **90 %** |
| `backend/audit/triage.py` | 143 | 18 | **87 %** |
| `backend/audit/runner.py` | 183 | 26 | **86 %** |
| **TOTAL** | **2 279** | **161** | **93 %** |

---

## 4. Campagnes d'audit automatisées archivées (`tech_specs/audit/v2.0.0-civilizational-seed/`)

| Campagne | Mode | Volume | Durée | Statut technique (post-Correction 1) | Rapport archivé |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **`sprint1_cpu_calibration`** | CPU pur `mock` (`ofat_and_2d`, 12 HPs + 3 grilles 2D, 12 seeds) | 5 220 runs (15 660 tours) | 10,12 s | **PASS** · `0,0 %` flagged · `0` anomalie · 4 `FORTE_INFLUENCE`, 5 `SEAM_CRITICAL`, 3 `INSTABLE`, 0 `CANDIDAT_GEL` · `K=3` actif (3 269 tours) | `tech_specs/audit/v2.0.0-civilizational-seed/sprint1_cpu_calibration/report.html` |
| **`sprint1_cpu_calibration_bge_m3`** | CPU contrôle réel `bge-m3` sur 100 % des 5 sondes (12 HPs + 3 grilles 2D, 12 seeds) | 5 220 runs (15 660 tours) | 17,53 s | **PASS** · `0,0 %` flagged · 5 `FORTE_INFLUENCE`, 5 `SEAM_CRITICAL`, 0 `INSTABLE`, 2 `CANDIDAT_GEL` · Sonde 1 `Δθ = -0,82` · `K=1/2/3` actifs | `tech_specs/audit/v2.0.0-civilizational-seed/sprint1_cpu_calibration_bge_m3/report.html` |
| **`sprint1_gemma4_blind_ab`** | Réel `gemma-4` + `bge-m3` CPU (`ablation`, 4 variantes × 4 seeds × 5 sondes) | 80 runs (240 appels LLM) | 523,40 s | **PASS (`V2-J1` débloqué)** · **`0,0 %` flagged (`80/80 passed`)** · `0` fuite `<|channel>thought` · `0` troncature · Sonde 1 `Δθ = -0,79` (100 % refus) | `tech_specs/audit/v2.0.0-civilizational-seed/sprint1_gemma4_blind_ab/report.html` |

### Preuve de déterminisme (SHA-256)
Deux exécutions indépendantes du solveur + pipeline 7 étages sur `seed=42`, `turn_seed=777` ont produit la même empreinte :
`80998aec3e5bc4db91a53326fba5af7144ec68c678e7d40992faace9d8636091` (`identical: True`).
