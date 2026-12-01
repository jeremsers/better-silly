# SPRINT 3 — PACK UNIQUE CONSOLIDÉ (RUNDOWN, TESTS, AUDIT & LOGS) — `sprint_3_exocortex_compiler`

> Dossier unifié auto-portant (`roadmap/v2/v2.1/<sprint>/output/`). Un seul fichier suffit pour l'audit humain ou IA.

| Métadonnée | Valeur |
| :--- | :--- |
| **Sprint** | `Sprint 3` (`sprint_3_exocortex_compiler`) |
| **Dossier de sortie** | `roadmap/v2/v2.1/sprint_3_exocortex_compiler/output` |
| **Généré le** | `2026-12-01 03:26:05` |
| **Branche / Commit Git** | `main` @ `2032627` (27 fichier(s) modifié(s)) |
| **Campagnes d'audit agrégées** | `1` |
| **Invariants** | `0 Mo VRAM` CPU · Déterminisme CRN · `SCHEMA_VERSION == 4` (`P53`) |

---

## 1. Rundown du Sprint (`SPRINT_3_RUNDOWN.md`)

# SPRINT 3 RUNDOWN (`v2.1.0`) — GREFFE EXOCORTEX (`M2`) & COMPILATEUR DE CONTEXTE TOPOLOGIQUE (`M3` → Jalon `V2.1-J3`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Version & Jalon** | `v2.1.0-unified-cognition` — Candidat Porte **`V2.1-J3`** (succède au tag `v2.1.0-V2.1-J2` / `2032627`) |
| **Date** | 2026-12-01 |
| **Tickets couverts** | `EXO-01.1`, `EXO-01.2`, `EXO-01.3`, `AUDIT-03.2` |
| **Budget VRAM** | **`0 Mo`** (tests `packages/` `22/22`, verticale `exocortex` `7/7`, non-régression backend `262/262`, Sonde 10 sous **`bge-m3` ONNX CPU réel**) |
| **Invariants** | `0 Mo VRAM` CPU · Isolation stricte `apps/exocortex` ↔ `apps/rpg_engine` (`0` violation AST) · `data/exocortex/` vs `data/rpg/` · Déterminisme **CRN** (`SHA-256` prouvé) · **`SCHEMA_VERSION == 4`** (`P53`) |

---

## 1. Phase 0 — Clôture Git du Jalon `V2.1-J2`

* Commit `2032627` (`feat(v2.1.0): validate V2.1-J2 (bivalent core, Halford isomorphism, PSY-01 delta/pain & bge-m3 audit)`).
* Tag annoté **`v2.1.0-V2.1-J2`** posé et poussé sur `origin` (`main` + tags).

---

## 2. Phase 1 — Greffe Exocortex (`M2` — `EXO-01.1`)

* **Contrats partagés (`packages/schemas/exocortex.py`) :** `EdgeType` (`contredit`, `depend_de`, `prolonge`, `bloque`), `ObsidianNote`, `KnowledgeEdge`, `GraphNeighbor`, `ProjectAxisSpec`, `CompiledContextItem`, `CompiledContextResult`.
* **Couche topologie mutualisée (`packages/memory_topology/`) :**
  * `obsidian_io.py` : lecture/écriture atomique Markdown Obsidian (frontmatter YAML + H1 + `[[wikilinks]]`).
  * `sqlite_graph.py` : graphe SQLite WAL typé (`PRAGMA foreign_keys = ON`, parcours BFS `1–2` sauts, `find_counter_edges` ciblé sur `contredit` / `bloque`).
  * `lancedb_store.py` : index vectoriel `LanceNoteStore` branché sur le bridge unique `bge-m3` ONNX CPU (`0 Mo` VRAM).
* **Verticale métier isolée (`apps/exocortex/`) :**
  * `config.py` : isolation physique stricte sous `data/exocortex/` (séparé de `data/rpg/`).
  * `collectors/` : `ObsidianVaultCollector` (sync incrémentale SHA-256 + adaptateur `watchdog` optionnel) & `LocalTelemetryCollector` (JSONL append-only).
  * `distiller/` : `NoteDistiller` mutualisant le **`LlamaCppConnector`** unique de `packages/llm_runtime/` (budget additif + split `<\|channel>thought`) avec fallback CPU hors-ligne déterministe.
  * `ui/` : `dashboard.py` (modèle de vue headless / Streamlit testable à `0 Mo` VRAM).
* **Garde-fou AST (`scripts/check_boundaries.py`) :** **`0` violation** (`65` fichiers `packages/`, `30` fichiers `apps/`).
* **Tests :** `tests/apps/test_exocortex_runtime.py` (`3/3 PASS`).

---

## 3. Phase 2 — Compilateur de Contexte Topologique & Handoff Universel (`M3` — `EXO-01.2` & `EXO-01.3`)

### `EXO-01.2` — `ContextCompiler` (`CognitiveMode = "AMPLIFICATION"`)
* **`apps/exocortex/context_compiler/compiler.py` :**
  * Instancie `packages/cognitive_core` en mode **`AMPLIFICATION`** ($\sigma_I = 0$, plafond de Halford strict **$K \le 3$**, anti-fermeture `SeamHoldDirective`).
  * Projection typée `BIPOLAR` / `UNIDIRECTIONAL` sur les axes analytiques de projets (vecteurs d'ancres pré-cachés).
  * Retrieval hybride LanceDB (`bge-m3` CPU) + extension `1–2` sauts sur `SQLiteKnowledgeGraph` avec **contre-arête forcée** priorisée sur la note dominante (`contredit` / `bloque` à distance `<= 2` sauts).
  * Détection de **dissonance à chaud** inter-notes, **parallaxe inter-sessions** ($\Delta P$), et bloc **`[Contexte compilé]`** compact garanti `0` décimale brute et `0` fuite technique.
  * Latence mesurée cache `bge-m3` chaud : **`0,86 ms` moyenne / `3,08 ms` max** (cible `< 50 ms`).
* **Tests :** `tests/apps/test_context_compiler.py` (`2/2 PASS`, incluant détection `3/3` de contradictions à 2 sauts sous `bge-m3` réel).

### `EXO-01.3` — Handoff Universel `audits/LATEST_HANDOFF.md` & `RUN_WORKSPACE.bat`
* **`packages/audit_harness/md_exporter.py` :** ajout de `export_universal_handoff(...)` produisant **`audits/LATEST_HANDOFF.md`** (`<= 150 Ko`, `0` dépendance externe, `0` violation `validate_markdown_tables`) couvrant `apps/rpg_engine` et `apps/exocortex`, synchronisé automatiquement lors de l'export unifié de sprint.
* **`RUN_WORKSPACE.bat` & `scripts/run_v2.ps1` (UTF-8 BOM préservé) :** point d'entrée One-Click couvrant `boundaries`, `pytest`, `exocortex`, `e2e`, `dry-run`, `audit-v21-s2`, `audit-v21-s3`, `handoff` et `export-md`.
* **Tests :** `tests/packages/test_handoff_export.py` (`2/2 PASS`).

---

## 4. Phase 3 — Sonde 10 & Campagne d'Audit Exocortex (`AUDIT-03.2`)

* **Sonde 10 (`packages/audit_harness/probes/exocortex_topology_probe.py`) :** corpus synthétique déterministe (11 notes Obsidian Markdown + 6 arêtes SQLite typées formant 3 chaînes de contradictions/blocages cachés à 2 sauts + 2 requêtes en zone de couture).
* **Profil & Exécuteur :** `audits/profiles/v21_sprint3_exocortex_audit.yaml` (`audit_kind: exocortex_topology`, `bge_m3` ONNX CPU réel, 8 seeds CRN, ablation appariée `context_compiler_amplification` vs `flat_rag_baseline`), exécuté via `apps/exocortex/audit_executors.py` (`0` violation AST) et `-Mode audit-v21-s3`.
* **Résultats campagne (`20261201_032100_v21_sprint3_exocortex_audit_bge_m3`) :**
  * **`16 / 16` PASS (`0,0 %` flagged, `0` anomalie numérique, `4,48 s`, `0 Mo` VRAM)**.
  * **Contradictions cachées à 2 sauts :** **`100,0 %`** (`ContextCompiler`) vs **`0,0 %`** (`RAG plat`) — gain **`+100,0 %`** (cible `>= 90 %`).
  * **Suspension de clôture en zone de couture (`SeamHoldDirective`) :** **`100,0 %`** vs **`0,0 %`** (cible `100 %`).
  * **Latence CPU (cache `bge-m3` chaud) :** **`0,86 ms` moy. / `3,08 ms` max** (cible `< 50 ms`).
  * **Déterminisme CRN prouvé bit-pour-bit par SHA-256 sur 2 runs isolés :** `36936fbfd26077967ca680f49bd12817dda60e4241aa0367dc1036422206adc1`.

---

## 5. Statut de Clôture

Aucun commit ni tag `V2.1-J3` posé — prêt pour revue humaine à partir du fichier unique `output/SPRINT_3_ALL_LOGS_AND_AUDIT.md` et du handoff universel `audits/LATEST_HANDOFF.md`.

---

## 2. Rapport de Tests & Couverture (`TEST_REPORT_SPRINT_3.md`)

# TEST REPORT — SPRINT 3 (`v2.1.0`) — GREFFE EXOCORTEX & COMPILATEUR TOPOLOGIQUE (`V2.1-J3`)

| Indicateur | Valeur |
| :--- | :--- |
| **Date d'exécution** | 2026-12-01 |
| **Frontières AST (`scripts/check_boundaries.py`)** | **`0` violation** (`65` fichiers `packages/`, `30` fichiers `apps/`) |
| **Suite `tests/packages/`** | **`22 / 22` PASS** (`5,13 s`, `0 Mo` VRAM) |
| **Suite dédiée `apps/exocortex/` (`-Mode exocortex`)** | **`7 / 7` PASS** (`6,56 s`, `0 Mo` VRAM, incluant `bge-m3` réel) |
| **Suite `v2.0.0 / v2.1` + couverture** | **`63 / 63` PASS** (`32,04 s`, `0 Mo` VRAM) |
| **Couverture `packages/cognitive_core/`** | **`95,2 %`** (`979 / 1028` statements — `>= 90 %` maintenu) |
| **Non-régression backend complète** | **`262 / 262` PASS** (`63,00 s`, `0` échec, `0 Mo` VRAM) |
| **Profils `dry-run`** | **`10 / 10` profils YAML VALIDÉS** (dont `v21_sprint3_exocortex_audit.yaml`) |
| **Campagne `v21_sprint3_exocortex_audit` (`bge-m3` réel)** | **`16 / 16` PASS (`0,0 %` flagged, `0` anomalie, `4,48 s`, `0 Mo` VRAM)** |
| **Déterminisme CRN (`SHA-256` sur 2 runs isolés)** | **`MATCH = True`** (`36936fbfd26077967ca680f49bd12817dda60e4241aa0367dc1036422206adc1`) |
| **Invariant schéma SQLite** | **`SCHEMA_VERSION == 4`** (`P53` immuable, isolation `data/exocortex/` vs `data/rpg/`) |

---

## 1. Nouveaux Tests Sprint 3 (`apps/exocortex/` & `packages/`)

| Fichier de test | Ticket | Tests | Statut |
| :--- | :--- | :--- | :--- |
| `tests/apps/test_exocortex_runtime.py` | `EXO-01.1` | `3` | **PASS** (isolation `data/exocortex/` vs `data/rpg/`, 0 violation AST, Obsidian IO + SQLite Graph + LanceDB + télémétrie, `LlamaCppConnector` partagé + budget additif + split `thought`) |
| `tests/apps/test_context_compiler.py` | `EXO-01.2` | `2` | **PASS** (`AMPLIFICATION`, $K \le 3$, latence `< 50 ms`, contre-arête 2 sauts sous `bge-m3` réel, `SeamHoldDirective`, parallaxe $\Delta P$, `0` fuite technique) |
| `tests/packages/test_handoff_export.py` | `EXO-01.3` | `2` | **PASS** (`audits/LATEST_HANDOFF.md <= 150 Ko`, `0` violation Markdown, couverture `rpg_engine` + `exocortex`, `RUN_WORKSPACE.bat` & UTF-8 BOM `run_v2.ps1`) |

---

## 2. Ablation Appariée CRN — Sonde 10 (`exocortex_topology_probe`, `bge-m3` ONNX CPU Réel)

| Variante (`8` seeds appariées CRN) | Runs | Contradictions cachées (2 sauts) | Suspension couture (`SeamHold`) | Dissonance à chaud | Parallaxe $\Delta P$ moy. | Latence moy. / max (ms) | `0` fuite technique | Flaggés |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ContextCompiler` (`AMPLIFICATION`)** | `8` | **`100,0 %`** | **`100,0 %`** | **`100,0 %`** | `0.214` | **`0.86` / `3.08`** | **`100,0 %`** | **`0,0 %`** |
| `RAG plat` (cosinus LanceDB seul) | `8` | `0,0 %` | `0,0 %` | `0,0 %` | `0.000` | `0.23` / `1.19` | `100,0 %` | `0,0 %` |
| **Écart (`ContextCompiler` − `RAG plat`)** | — | **`+100,0 %`** | **`+100,0 %`** | **`+100,0 %`** | **`+0.214`** | `< 50 ms` OK | — | **`0` régression** |

---

## 3. Audits Automatisés, Métriques OFAT/Sondes, Coutures & Extraits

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

---
