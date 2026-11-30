# SPRINT 3 (`v2.1.0`) — GREFFE EXOCORTEX (`M2`) & COMPILATEUR DE CONTEXTE TOPOLOGIQUE (`M3` → Jalon `V2.1-J3`)

* **Source :** [../specs_and_backlog_v2.1.0_unified_cognition.md](../specs_and_backlog_v2.1.0_unified_cognition.md) (Partie I § 2.1, § 2.3 & § 5.2, Partie II Sprint 3)
* **Dossier de sortie unifié :** [`output/`](output/) (`SPRINT_3_RUNDOWN.md`, `TEST_REPORT_SPRINT_3.md`, audits, `SPRINT_3_ALL_LOGS_AND_AUDIT.md`)
* **Pré-requis :** Porte `V2.1-J2` validée (`CognitiveMode.AMPLIFICATION` + `SeamHoldDirective` + `UNIDIRECTIONAL` opérationnels).
* **Porte Go/No-Go `V2.1-J3` :** `ContextCompiler` supérieur au RAG plat sur la Sonde 10 sous `bge-m3` réel (`>= 90 %` détection contradictions cachées à 2 sauts), isolation stricte `data/exocortex/` vs `data/rpg/`, `LATEST_HANDOFF.md` validé (`<= 150 Ko`).

---

## `EXO-01.1` — Import de `cerveau-deux` dans `apps/exocortex` & Mutualisation Runtime
* **Statut :** `[ ]` À faire
* **Objectif :** Migrer les collecteurs (Obsidian `watchdog`, télémétrie locale), le distillateur et l'interface Streamlit dans `apps/exocortex/`, en mutualisant l'inférence via `packages/llm_runtime` et les embeddings/stockages via `packages/memory_topology`, avec isolation physique complète sous `data/exocortex/`.
* **Fichiers cibles :**
  * `apps/exocortex/{collectors,distiller,ui}/`
  * `packages/memory_topology/` (Obsidian IO, SQLite Graph, LanceDB)
  * `tests/apps/test_exocortex_runtime.py`
* **Invariants techniques :** Isolation stricte `apps/exocortex` ↔ `apps/rpg_engine` vérifiée par `scripts/check_boundaries.py` ; isolation physique `data/exocortex/` vs `data/rpg/` ; un seul `LlamaCppConnector` et un seul bridge `bge-m3` CPU partagés (`0 Mo` VRAM supp.).
* **Critères d'acceptation :**
  * [ ] `scripts/check_boundaries.py` 100 % vert.
  * [ ] Un seul client `llama-server` (budget additif + split `thought`/`reply`) et un seul bridge `bge-m3` CPU utilisés par les deux verticales.
* **Sondes / Audits associés :** `check_boundaries.py` + tests d'intégration `tests/apps/test_exocortex_runtime.py`.

---

## `EXO-01.2` — Implémentation du `ContextCompiler` (`AMPLIFICATION`)
* **Statut :** `[ ]` À faire
* **Objectif :** Créer `apps/exocortex/context_compiler/` instanciant `packages/cognitive_core` en mode **`AMPLIFICATION`** : ancres bipolaires/unidirectionnelles sur les axes de projets, extension *Graph RAG* SQLite à 1–2 sauts avec **contre-arête forcée** (`contredit` / `bloque`), détection de dissonance à chaud inter-notes, suivi de parallaxe inter-sessions ($\Delta P$) et sortie compacte `[Contexte compilé]` bornée sous plafond Halford ($K \le 3$).
* **Fichiers cibles :**
  * `apps/exocortex/context_compiler/`
  * `packages/memory_topology/sqlite_graph.py`
  * `tests/apps/test_context_compiler.py`
* **Invariants techniques :** Temps de compilation CPU `< 50 ms` (cache `bge-m3` chaud, `0 Mo` VRAM) ; plafond Halford $K \le 3$ ; anti-fermeture sémantique en zone de couture (`SeamHoldDirective`).
* **Critères d'acceptation :**
  * [ ] Latence CPU `< 50 ms` mesurée sur corpus de test.
  * [ ] Remontée vérifiée d'au moins 1 contre-arête SQLite (`contredit`/`bloque` à `<= 2` sauts) invisible au seul cosinus LanceDB.
  * [ ] Bloc `[Contexte compilé]` sérialisable et sans fuite de jargon technique brut.
* **Sondes / Audits associés :** **Sonde 10** (`exocortex_topology_probe`).

---

## `EXO-01.3` — Export `LATEST_HANDOFF.md` Universel & `RUN_WORKSPACE.bat`
* **Statut :** `[ ]` À faire
* **Objectif :** Unifier l'exporteur de transmission (`packages/audit_harness/md_exporter.py`) pour produire un handoff universel `audits/LATEST_HANDOFF.md` (`<= 150 Ko`, zéro dépendance externe) couvrant `rpg_engine` et `exocortex` (tout en maintenant le dossier unifié `output/` par sprint), et livrer le lanceur One-Click `RUN_WORKSPACE.bat`.
* **Fichiers cibles :**
  * `packages/audit_harness/md_exporter.py`
  * `RUN_WORKSPACE.bat`, `scripts/run_v2.ps1`
  * `tests/packages/test_handoff_export.py`
* **Invariants techniques :** `0 Mo` VRAM, taille `<= 150 Ko`, zéro dépendance externe, compatibilité UTF-8 BOM PowerShell 5.1.
* **Critères d'acceptation :**
  * [ ] Export `LATEST_HANDOFF.md` généré en 1 clic, taille `<= 150 Ko`.
  * [ ] `RUN_WORKSPACE.bat` couvre les modes `rpg_engine`, `exocortex`, `packages`, audits et `export-md`.
* **Sondes / Audits associés :** Self-check du lanceur + validation de taille et de structure Markdown.

---

## `AUDIT-03.2` — Sonde 10 (`exocortex_topology_probe`) & Campagne d'Audit Exocortex
* **Statut :** `[ ]` À faire
* **Objectif :** Construire un corpus synthétique déterministe de notes Obsidian + graphe SQLite contenant des contradictions cachées à 2 sauts et des zones de couture ambiguës, implémenter la Sonde 10 (`exocortex_topology_probe`) et exécuter le profil `audits/profiles/v21_sprint3_exocortex_audit.yaml` sous `bge-m3` réel (ablation `ContextCompiler` vs RAG plat).
* **Fichiers cibles :**
  * `packages/audit_harness/probes/exocortex_topology_probe.py`
  * `audits/profiles/v21_sprint3_exocortex_audit.yaml`
  * `scripts/run_v2.ps1`
* **Invariants techniques :** `0 Mo` VRAM, déterminisme CRN par SHA-256, archivage complet dans `roadmap/v2/v2.1/sprint_3_exocortex_compiler/output/`.
* **Critères d'acceptation :**
  * [ ] Taux de détection de contradiction cachée `>= 90 %` (supérieur au RAG plat en ablation appariée).
  * [ ] `100 %` de suspension de clôture (`SeamHoldDirective`) sur les requêtes en zone de couture.
  * [ ] `SPRINT_3_ALL_LOGS_AND_AUDIT.md` généré et synchronisé avec `TRANSMISSION_LATEST.md`.
* **Sondes / Audits associés :** **Sonde 10** (`exocortex_topology_probe`) en ablation appariée sous `bge-m3` réel.
