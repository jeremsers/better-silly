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
