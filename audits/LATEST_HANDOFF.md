# LATEST HANDOFF — MONOREPO UNIFIED COGNITION (`v2.1.0` — `rpg_engine` & `exocortex`)

> Export universel auto-portant (`<= 150 Ko`, `0` dépendance externe, `0 Mo` VRAM CPU).

| Métadonnée Workspace | Valeur |
| :--- | :--- |
| **Généré le** | `2026-12-01 04:08:11` |
| **Branche / Commit Git** | `main` @ `f09024b` (32 fichier(s) modifié(s)) |
| **Packages partagés** | `packages/schemas`, `cognitive_core`, `memory_topology`, `llm_runtime`, `audit_harness` |
| **Verticales isolées** | `apps/rpg_engine` (`data/rpg/`) · `apps/exocortex` (`data/exocortex/`) |
| **Campagnes archivées (`v2`)** | `17` (`rpg_engine`: `16`, `exocortex`: `1`) |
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
| `rpg_engine` | `sprint_4_activation_steering` | `20261201_034902_v21_sprint4_steering_blind_ab` | `cognitive_probes` | `bge_m3` | 24 | 0 (0.0 %) | `0cb108090902` |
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

## Campagne : `20261201_034902_v21_sprint4_steering_blind_ab` (`sprint_4_activation_steering`) — v21_sprint4_steering_blind_ab [LLM gemma-4 + bge_m3]

- **Mode :** LLM réel (`gemma-4`) | **Embedder :** `bge_m3` | **Runs :** `24` (passés `24`, flaggés `0` = **0.0 %**) | **Zones de couture :** `20` (83.3 %)
- **Seeds appariées (3) :** `[101, 202, 303]`
- **Anomalies numériques :** Aucune (`[]`).

### Revue Humaine Blind A/B (Rideau Fermé — Anti-Spoil Actif)

_Les étiquettes de variantes, scores comparatifs et extraits appariés sont strictement masqués jusqu'à la fin de la revue humaine sur `BLIND_AB_HUMAN_REVIEW.md` et `report.html` (Onglet 3)._

| Contrôle Blind A/B & Hygiène LLM | Valeur |
| :--- | :--- |
| **Duels aveugles générés** | `12` (`6` Volet A + `6` Volet B) |
| **Équilibre Gauche/Droite (`L/R`)** | `0.50` (`Volet A=0.50`, `Volet B=0.50`) |
| **Fuites d'anonymisation (`verify_blind_anonymization`)** | **`0`** |
| **Empreinte SHA-256 paquet aveugle** | `e61a8d0fb2f9d53f` |
| **Hygiène LLM (`78` tours)** | Fuites thought: **`0`** · Vides: **`0`** · Non clos: **`0`** · Troncatures: **`0`** · GBNF: **`0`** |
| **Artefact Humain (100 % aveugle)** | `BLIND_AB_HUMAN_REVIEW.md` & `report.html` (Onglet 3) |
| **Clé Scellée Séparée** | `blind_ab_sealed_key.json` |
