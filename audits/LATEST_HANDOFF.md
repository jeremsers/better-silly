# LATEST HANDOFF — MONOREPO UNIFIED COGNITION (`v2.1.0` — `rpg_engine` & `exocortex`)

> Export universel auto-portant (`<= 150 Ko`, `0` dépendance externe, `0 Mo` VRAM CPU).

| Métadonnée Workspace | Valeur |
| :--- | :--- |
| **Généré le** | `2026-12-01 03:26:08` |
| **Branche / Commit Git** | `main` @ `2032627` (30 fichier(s) modifié(s)) |
| **Packages partagés** | `packages/schemas`, `cognitive_core`, `memory_topology`, `llm_runtime`, `audit_harness` |
| **Verticales isolées** | `apps/rpg_engine` (`data/rpg/`) · `apps/exocortex` (`data/exocortex/`) |
| **Campagnes archivées (`v2`)** | `16` (`rpg_engine`: `15`, `exocortex`: `1`) |
| **Invariants globaux** | `0 Mo VRAM` CPU · Déterminisme CRN · `SCHEMA_VERSION == 4` (`P53`) · `0` violation AST |

---

## 1. Synthèse des Campagnes Récentes (`rpg_engine` & `exocortex`)

| Verticale | Sprint | Campagne | Type | Embedder | Runs | Flaggés | Déterminisme SHA-256 |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `rpg_engine` | `sprint_1_tax01_audit01` | `20261130_044401_sprint1_gemma4_blind_ab` | `cognitive_probes` | `bge_m3` | 80 | 0 (0.0 %) | `n/a` |
| `rpg_engine` | `sprint_2_bivalence_psychologie` | `20261201_024647_v21_sprint2_psy_audit_bge_m3` | `cognitive_probes` | `bge_m3` | 320 | 0 (0.0 %) | `df2a31313617` |
| `rpg_engine` | `sprint_2_civ01` | `20261125_064921_sprint2_civ01_audit` | `civ_simulation` | `mock` | 924 | 0 (0.0 %) | `n/a` |
| `exocortex` | `sprint_3_exocortex_compiler` | `20261201_032100_v21_sprint3_exocortex_audit_bge_m3` | `exocortex_topology` | `bge_m3` | 16 | 0 (0.0 %) | `36936fbfd260` |
| `rpg_engine` | `sprint_3_lazy01` | `20261130_044242_sprint3_lazy01_audit_bge_m3` | `lazy_lifecycle` | `bge_m3` | 456 | 0 (0.0 %) | `n/a` |
| `rpg_engine` | `sprint_4_ui02_audit02` | `20261130_054953_sprint4_audit02_blind_and_multimodal` | `audit02_suite` | `mock` | 48 | 0 (0.0 %) | `n/a` |

---

## 2. Dernière Campagne `apps/exocortex` (Compilateur Topologique `AMPLIFICATION`)

## Campagne : `20261201_032100_v21_sprint3_exocortex_audit_bge_m3` (`sprint_3_exocortex_compiler`) — v21_sprint3_exocortex_audit [CPU (bge_m3)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `bge_m3` | **Runs :** `16` (passés `16`, flaggés `0` = **0.0 %**) | **Zones de couture :** `16` (100.0 %)
- **Seeds appariées (8) :** `[101, 202, 303, 404, 505, 606, 707, 808]`
- **Anomalies numériques :** Aucune (`[]`).

### Ablations & Blind A/B

| Variante | Runs | `flagged_rate` | `mean_j_total` | `mean_i_eff` | `max_ΔP` | `framing_flip` | `hot_diss` | `lying` | `k_shift` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `context_compiler_amplification` | 8 | **0.0 %** | 0.500 | 1.000 | 0.214 | 0.0 % | 100.0 % | 0.0 % | 0.0 % |
| `flat_rag_baseline` | 8 | **0.0 %** | -0.500 | 0.000 | 0.000 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |

### Santé Exocortex — Compilateur de Contexte Topologique vs RAG Plat (`Sonde 10`)

| Variante (ablation CRN) | Runs | Contradictions cachées (2 sauts) | Suspension couture (`SeamHold`) | Dissonance à chaud | Latence moy. (ms) | Latence max (ms) | 0 fuite technique |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ContextCompiler` (`AMPLIFICATION`)** | 8 | **100.0 %** | **100.0 %** | 100.0 % | 0.86 | 3.08 | 100.0 % |
| `RAG plat` (cosinus LanceDB seul) | 8 | 0.0 % | 0.0 % | 0.0 % | 0.23 | 1.19 | 100.0 % |

- **Gain détection contradictions cachées (2 sauts) :** **`+100.0 %`** | **SHA-256 déterminisme CRN :** `36936fbfd26077967ca680f49bd12817dda60e4241aa0367dc1036422206adc1`

### Échantillon de Zones de Couture (4 / 8 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `808` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `404` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `303` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `606` | near_threshold_margin, hot_dissonance | `` | `` |  |

---

## 3. Dernière Campagne `apps/rpg_engine` (Noyau Cognitif & Psychologie `v2.1`)

## Campagne : `20261201_024647_v21_sprint2_psy_audit_bge_m3` (`sprint_2_bivalence_psychologie`) — v21_sprint2_psy_audit [CPU (bge_m3)]

- **Mode :** CPU pur (0 Mo VRAM) | **Embedder :** `bge_m3` | **Runs :** `320` (passés `320`, flaggés `0` = **0.0 %**) | **Zones de couture :** `280` (87.5 %)
- **Seeds appariées (8) :** `[101, 202, 303, 404, 505, 606, 707, 808]`
- **Diagnostics OFAT :** `{'FORTE_INFLUENCE': 2, 'SEAM_CRITICAL': 2}`
- **Anomalies numériques :** Aucune (`[]`).

### Diagnostics OFAT Appariés

| Hyperparamètre | Diagnostic | Effet moy. | `p95` / `p99` | Bascules | Coutures | Cohérence | SNR | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `epistemic_pain_threshold` | **FORTE_INFLUENCE** | 0.0722 | 0.250 / 0.250 | 20.3 % | 10 | `16/16` (100.0 %) | 2.55 | — |
| `expectation_ema_alpha` | **SEAM_CRITICAL** | 0.0210 | 0.025 / 0.333 | 6.2 % | 4 | `10/16` (62.5 %) | 1.70 | — |
| `satiety_pain_inhibition` | **FORTE_INFLUENCE** | 0.0729 | 0.250 / 0.250 | 21.9 % | 10 | `16/16` (100.0 %) | 2.16 | — |
| `update_shock_threshold` | **SEAM_CRITICAL** | 0.0259 | 0.055 / 0.158 | 15.6 % | 7 | `8/16` (50.0 %) | 1.77 | — |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `satiety_inhibition_pain` | 160 | 0.35 / 0.41 / 0.44 | -0.72 / **-0.67** / -0.62 | 0.47 | 0.0 % | 0.0 % | 0.0 % | 75.0 % | `K=2:460 K=3:180` |
| `update_delta_shock` | 160 | 0.17 / 0.32 / 0.40 | -0.43 / **-0.36** / -0.31 | 0.80 | 100.0 % | 0.0 % | 0.0 % | 100.0 % | `K=1:214 K=2:166 K=3:100` |

### Échantillon de Zones de Couture (4 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `update_delta_shock` | `expectation_ema_alpha`=`extreme_low` | `101` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : loyauté envers le pacte ; c |
| `update_delta_shock` | `epistemic_pain_threshold`=`low` | `202` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : sécurité du ravitaillement  |
| `update_delta_shock` | `expectation_ema_alpha`=`extreme_high` | `101` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe de blocage face à une atteinte à : loyauté envers le pacte. |
| `update_delta_shock` | `satiety_pain_inhibition`=`extreme_low` | `404` | k_regime_shift, parallax_inversion, framing_flip_and_regret | `3→2→1` | `✓✗✗` | [Posture interne de Capitaine Orlan — Refus ferme] Réaction directe prudente autour de : sécurité du ravitaillement ; choc inatten |
