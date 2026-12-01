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
