# FICHIER DE TRANSMISSION D'AUDIT — `20261201_032100_v21_sprint3_exocortex_audit`

- **Généré le :** `2026-12-01 03:21:05`
- **Dossier source :** `audits\runs\20261201_032100_v21_sprint3_exocortex_audit`

---
## Campagne : `20261201_032100_v21_sprint3_exocortex_audit` — v21_sprint3_exocortex_audit [CPU (bge_m3)]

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

### Échantillon de Zones de Couture (8 / 8 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `808` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `404` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `303` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `606` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `202` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `707` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `101` | near_threshold_margin, hot_dissonance | `` | `` |  |
| `exocortex_topology_probe` | `ablation_suite`=`context_compiler_amplification` | `505` | near_threshold_margin, hot_dissonance | `` | `` |  |
