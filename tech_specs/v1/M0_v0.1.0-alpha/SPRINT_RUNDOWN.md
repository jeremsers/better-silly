# SPRINT RUNDOWN — Jalon M0 · v0.1.0-alpha

*Socle d'Infrastructure, Persistance & Bus de Routage* — clôturé le 2026-11-14

## 1. Résumé exécutif

Les 4 tickets du jalon sont livrés et validés : **CORE-01, CORE-02, CORE-03, CORE-04 → `[x] Terminé`**
(statuts mis à jour dans `tech_specs/specs_v1.6.1.md` §8.1).

| Ticket | Livré | Tests DoD |
|---|---|---|
| CORE-01 — Setup FastAPI & Config Manager | App FastAPI, `GET /health`, `POST /config/reload` (2,2 ms mesurés sur serveur réel, cible < 50 ms), validation Pydantic de la matrice, `.env` rechargeable, surveillance mtime | 3/3 ✅ |
| CORE-02 — Couche SQLite & Traversée DAG | Schéma v1.6.1 en WAL, immuabilité des nœuds imposée par triggers SQL, bootstrap atomique du Nœud 0, `get_ancestor_ids` par CTE récursive, `POST /sessions` | 4/4 ✅ |
| CORE-03 — Bus de Routage Modulaire & Fallback | `ProviderRouter.dispatch` → `ModuleEnvelope`, connecteur llama-server (`id_slot`, GBNF, `cache_prompt`), connecteur Cloud compatible OpenAI (OpenAI / OpenRouter / Anthropic / Gemini) avec directive JSONL en queue, bascule automatique | 3/3 ✅ |
| CORE-04 — Isolation Vectorielle LanceDB | `MemoryStore` (bge-m3 ONNX CPU-only, table `episodic_memories` 1024-d), pré-filtrage strict `session_id` + `node_id IN (ancestor_ids)`, court-circuit lignée vide | 2/2 ✅ |

**Bilan de test** : 31 tests passés, 1 ignoré (test opt-in sur le vrai modèle bge-m3), 0 échec ; couverture `backend/`
de 94 %. Smoke test effectué sur un vrai serveur `uvicorn` (health, création de session, reload, 404).

## 2. Arborescence des fichiers créés

```text
better-silly/
├── .env / .env.example          # Variables d'environnement (chemins, URL llama-server, clés API) — .env ignoré par git
├── .gitignore
├── pyproject.toml               # Métadonnées projet + configuration pytest (asyncio auto, pythonpath)
├── requirements.txt             # Runtime : fastapi, pydantic(-settings), httpx, lancedb, onnxruntime (CPU), tokenizers, nvidia-ml-py
├── requirements-dev.txt         # + pytest, pytest-asyncio, pytest-cov, onnx (modèles ONNX jouets de test)
├── config/
│   └── routing_matrix.json      # Matrice de routage §7.5, reprise à l'identique
├── backend/
│   ├── __init__.py              # __version__ = "0.1.0-alpha"
│   ├── main.py                  # create_app() : lifespan (config, DB, routeur, mémoire, watcher), /health, /config/reload, mapping erreurs → HTTP
│   ├── config.py                # Settings (.env), profils de routage (union discriminée), RoutingMatrixConfig, ConfigManager (snapshot atomique)
│   ├── database.py              # DDL v1.6.1 + garde-fous SQL, Database (transactions, bootstrap, nœuds, node_states, CTE)
│   ├── api/
│   │   └── sessions.py          # POST /sessions, GET /sessions/{id}, GET /nodes/{id}/ancestors
│   ├── models/
│   │   ├── dag.py               # NodeType, SidecarStatus, Session/Entity/Node/NodeState, NodeCreate, build_initial_state, find_list_paths
│   │   └── contracts.py         # ModuleRequest, ModuleEnvelope (contrat 1 §7.4), AttemptLog
│   ├── connectors/
│   │   ├── base.py              # ConnectorError (taxonomie), CompletionResult, post_json (erreurs HTTP homogènes)
│   │   ├── llama_cpp.py         # LlamaCppConnector : POST /completion, id_slot, grammar, cache_prompt
│   │   └── cloud_openai.py      # CloudOpenAIConnector : /chat/completions, directives JSON/JSONL en Dynamic-Tail
│   ├── router/
│   │   └── provider_router.py   # ProviderRouter.dispatch : primaire → fallback, enveloppe + métriques + traçabilité des tentatives
│   └── memory/
│       └── memory_store.py      # OnnxEmbedder (CPU-only), MemoryStore (LanceDB, isolation par lignée)
├── tests/
│   ├── conftest.py              # Fixture config_env : matrice + .env isolés dans tmp_path
│   ├── test_config.py           # CORE-01 (7 tests)
│   ├── test_dag.py              # CORE-02 (9 tests)
│   ├── test_router.py           # CORE-03 (11 tests, transport httpx simulé)
│   └── test_memory_store.py     # CORE-04 (5 tests dont 1 opt-in, modèle ONNX jouet généré à la volée)
└── tech_specs/
    ├── specs_v1.6.1.pdf         # Source d'origine (déplacée depuis la racine)
    ├── specs_v1.6.1.md          # Transcription Markdown — document de suivi vivant
    └── M0_v0.1.0-alpha/         # TEST_REPORT.md, SPRINT_RUNDOWN.md
```

## 3. Choix techniques & implémentation des invariants

### 3.1 Config Manager (CORE-01)

- **Snapshot immuable et remplacement atomique.** `ConfigManager` détient un `ConfigSnapshot` figé (settings +
  matrice + version). `reload()` construit un snapshot candidat complet ; il ne remplace l'actif que si `.env` **et**
  la matrice sont tous deux valides. Un dispatch en cours conserve la matrice lue au début de son appel.
- **Erreurs structurées.** Fichier absent, JSON malformé ou schéma invalide → `ConfigError` typée
  (`CONFIG_FILE_NOT_FOUND`, `CONFIG_INVALID_JSON`, `CONFIG_SCHEMA_INVALID`, `ENV_INVALID`), journalisée en `ERROR`,
  renvoyée en HTTP 400 `{"status": "error", "error": {...}, "active_config_version": ...}`. Le serveur reste disponible.
- **Fail-fast au démarrage.** Une configuration invalide au boot lève une exception : on ne démarre jamais sans matrice
  valide.
- **Hot-reload passif** en plus de l'endpoint : une tâche asyncio surveille les mtimes de `routing_matrix.json` et
  `.env` (`CONFIG_WATCH_INTERVAL_S`, 2 s par défaut, 0 = désactivé). Un fichier cassé n'est signalé qu'une seule fois.
- **Version** = sha256 tronqué du contenu de la matrice, exposée par `/health` pour l'observabilité.
- **Validation stricte** (`extra="forbid"`) : `slot` est borné à `[0, 1]`, ce qui découle de `--parallel 2`
  (`LLAMA_SERVER_PARALLEL_SLOTS`). `slot: null` est accepté et signifie « répartition dynamique » (prévu pour DAG-03).

### 3.2 Persistance SQLite & DAG (CORE-02)

- **WAL** activé à l'initialisation (`journal_mode=WAL`, `synchronous=NORMAL`) ; une connexion par opération,
  `foreign_keys=ON`, `busy_timeout` à 5 s, transactions explicites `BEGIN IMMEDIATE` (prêtes pour l'écrivain concurrent
  du Sidecar en M3).
- **Immuabilité imposée en SQL, pas seulement côté ORM** :
  - `trg_nodes_immutable` refuse toute modification d'une colonne de contenu d'un nœud ;
  - `trg_nodes_sidecar_transition` n'autorise que `pending → committed | failed` ;
  - `trg_nodes_sidecar_requires_state` interdit de quitter `pending` sans ligne `node_states`, ce qui garantit
    l'invariant 1:1 au niveau base ;
  - `trg_node_states_write_once` : `node_states` est en écriture unique (un override crée un nouveau nœud).
- **Racine unique** : `sessions.root_node_id UNIQUE` (spec), complété par un index unique partiel
  `nodes(session_id) WHERE parent_id IS NULL` et par le trigger `trg_sessions_root_guard` (root verrouillé une fois posé,
  et ne pouvant désigner que la racine de sa propre session). Les deux contrôles sont fusionnés dans un seul trigger pour que l'ordre d'évaluation soit déterministe.
- **Cohérence inter-sessions** : `trg_nodes_parent_same_session` empêche de rattacher un nœud à un parent d'une autre
  session.
- **Invariants par type en `CHECK`** : `state_override ⇒ assistant_output = ''` et `npc_initiative ⇒ user_raw_input IS NULL` ;
  `json_valid()` sur toutes les colonnes JSON.
- **Bootstrap atomique** (`POST /sessions`) : session, entités, Nœud 0 (`state_override`, `committed`,
  `assistant_output=""`), `node_states` initial et liaison de `root_node_id` sont écrits dans **une seule** transaction.
  Le test `test_session_bootstrap_is_atomic` injecte une panne et vérifie que les 4 tables restent vides.
- **État consolidé du Nœud 0** : `world_state = {"entities": {<entity_id>: {...initial_state, "name"}}, "entities_overrides": {}}`
  et `npc_agendas = {<entity_id>: {<agenda_id>: {...}}}`. Toutes les collections mutables sont des dictionnaires ;
  `initial_state` / `initial_agendas` contenant un tableau sont rejetés en 422 (`find_list_paths`, invariant RFC 7396).
  Les `invariants` (structure fixe) peuvent contenir des listes (ex. `core_traits`).
- **Échec Sidecar déjà outillé** : `fail_node_state()` clone l'état T-1 du parent dans `node_states` puis passe le nœud
  en `failed` (§7.4). Il sera consommé par MOD-E1.
- **`parent_id` inexistant** : la `sqlite3.IntegrityError` (clé étrangère) est convertie en `ParentNodeNotFoundError`,
  que le gestionnaire d'exceptions mappe en **HTTP 404** ; `InvalidStateTransitionError` → 409.

### 3.3 Bus de routage (CORE-03)

- **Enveloppe** `ModuleEnvelope` : champs du contrat 1 (`module_id`, `provider_profile`, `status`, `latency_ms`,
  `tokens_used`, `data`), plus des extensions : `tokens_prompt`, `fallback_used`, `attempts[]` (profil, statut, latence et
  erreur de chaque tentative, prévu pour l'inspecteur X-Ray). `tokens_used` correspond aux tokens **générés**, comme
  l'exemple du contrat (85 pour un verdict Critic).
- **llama-server** : `POST /completion` avec `prompt` brut (prompt exact affichable dans X-Ray), `cache_prompt: true`,
  `id_slot` issu du profil (omis si `slot: null`), `grammar` = contenu du fichier GBNF. Les grammaires sont lues depuis
  `GRAMMARS_DIR`, mises en cache par mtime et vérifiées statiquement (présence de `root ::=`) avant tout appel réseau.
- **Taxonomie d'erreurs** (`ConnectorError.code`) : `TIMEOUT`, `UNAVAILABLE`, `RATE_LIMITED` (429), `HTTP_5XX`,
  `INVALID_GRAMMAR` (fichier absent ou invalide, ou HTTP 400 mentionnant la grammaire), `HTTP_4XX`, `BAD_RESPONSE`,
  `MISSING_API_KEY`, `UNSUPPORTED_PROVIDER`. **Toute** erreur de connecteur déclenche la bascule si un fallback existe ;
  sinon l'enveloppe revient en `status="error"` avec `data.error` détaillé.
- **Cloud** : un connecteur unique compatible OpenAI `/chat/completions`, avec des URLs de base par provider
  (OpenAI, OpenRouter, Anthropic et Gemini via leurs couches de compatibilité OpenAI ; `base_url` est surchargeable par
  profil). Faute de GBNF côté Cloud, une directive stricte JSON ou JSONL est **ajoutée en toute fin** du prompt
  utilisateur (Dynamic-Tail) quand `output_format ∈ {json, jsonl}`.
- **Hot-reload des connecteurs** : ils lisent `Settings` à chaque appel (URL llama-server, clés, timeout), ce qui suit les
  rechargements de `.env` sans redémarrage. Un `httpx.AsyncClient` partagé est fermé proprement à l'arrêt.
- **Profils non-LLM** (`local_cpu_onnx`, `sota_manual_export`) : refusés par le routeur LLM avec `UNSUPPORTED_PROVIDER`.
  Ils seront servis par leurs moteurs dédiés (TTS en M4, hand-off en M3).

### 3.4 Mémoire vectorielle isolée (CORE-04)

- **0 Mo VRAM par construction** : `onnxruntime` CPU (et non `onnxruntime-gpu`), session créée avec
  `providers=["CPUExecutionProvider"]` seulement, et vérification à l'exécution (`RuntimeError` si un autre provider
  apparaît).
- **Mesure VRAM sous Windows** : sous WDDM, NVML ne renseigne pas `usedGpuMemory` par processus (constaté : 0/46
  processus renseignés). Un test « 0 octet » aurait donc toujours réussi. Le test vérifie à la place que le PID du
  processus de test **n'apparaît pas** parmi les processus détenant un contexte GPU (23 visibles lors de la vérification manuelle), après
  embeddings et recherche. C'est le critère qui distingue réellement un usage GPU d'un usage CPU sur cette plateforme.
- **Modèle de test** : un modèle ONNX jouet au contrat bge-m3 (entrées `input_ids` / `attention_mask`, sortie
  `[batch, 1024]`) et un tokenizer `tokenizers` réel sont générés à la volée. Le vrai chemin
  `onnxruntime → tokenizers → LanceDB` est donc exécuté sans télécharger les ~2,2 Go de bge-m3.
  `OnnxEmbedder` accepte les deux formes d'export (vecteur poolé 2-D `dense_vecs` / `sentence_embedding`, ou 3-D
  `last_hidden_state` avec pooling CLS) et normalise en L2.
- **Isolation** : chaque recherche est pré-filtrée (`prefilter=True`) par `session_id = … AND node_id IN (ancestor_ids)`,
  avec `ancestor_ids` issus de la CTE SQLite. Le test DoD construit un vrai DAG en Y dans SQLite, place dans la branche B
  une mémoire **identique à la requête**, et vérifie formellement que A et B ne partagent que les mémoires de la lignée
  commune (racine, n1). Une mémoire d'une autre session portant le même `node_id` reste invisible.
- **Défense en profondeur** : un résultat hors lignée lève `RuntimeError("RAG isolation breach")` au lieu d'être renvoyé.
  Les identifiants sont échappés (test d'injection `x') OR (1=1`).
- **Court-circuit** : lignée vide, ou aucune mémoire indexée pour cette lignée (`count_rows(filtre)`), donne `[]`
  sans embedding de la requête ni recherche (vérifié par un embedder espion).
- **Démarrage dégradé** : si `BGE_M3_MODEL_DIR/model.onnx` est absent, la mémoire RAG est désactivée avec un warning
  (`/health` → `"rag_memory": "disabled"`) ; le reste du moteur fonctionne.

### 3.5 Enveloppe VRAM & concurrence

M0 ne charge aucun modèle sur GPU : SQLite, LanceDB et embeddings sont 100 % CPU/RAM. L'enveloppe de 13,8 Go concerne le
processus llama-server (`--parallel 2 --ctx-size 24576`, KV `q8_0`), lancé hors du backend à ce stade. Son pilotage
(`ProcessLifecycleManager`) est prévu en MM-04 et sa mesure en MVP-03. Le multiplexage par slot est en revanche déjà
encodé dans la matrice et le connecteur : Slot 0 pour le flux synchrone, Slot 1 pour le Sidecar, `null` pour la
répartition dynamique.

## 4. Écarts & dettes techniques identifiés

| # | Sujet | Détail | Traitement prévu |
|---|---|---|---|
| 1 | Incohérence de spec : `assistant_output` | Le DDL §7.2 omet la colonne exigée par §2.1 / CORE-02. Elle est ajoutée (`TEXT NOT NULL`), ainsi que les garde-fous non contradictoires (§3.2). Annoté dans `specs_v1.6.1.md`. | Résolu — à confirmer |
| 2 | `slot_id` (CORE-03) vs `id_slot` (DAG-03) | Le paramètre réel de llama-server, `id_slot`, est utilisé ; la matrice garde le champ `slot`. | Résolu |
| 3 | `created_at` en précision milliseconde | Défaut `strftime('%Y-%m-%d %H:%M:%f','now')` au lieu de `CURRENT_TIMESTAMP` (seconde), pour un ordre stable des nœuds frères dans l'arbre (DAG-01). | Résolu — écart mineur |
| 4 | `xray_metadata_json` immuable | Les logs du Sidecar (MOD-E1), produits **après** l'insertion du nœud, ne pourront pas y être ajoutés. | M3 : colonne `sidecar_metadata_json` dans `node_states` (migration `user_version` 2) |
| 5 | Streaming | Les connecteurs sont en mode complet (`stream: false`). | **M1 / ORCH-02** : ajouter `stream()` (SSE llama-server et Cloud) en amont du `LineBufferedJsonlParser` |
| 6 | Vrai modèle bge-m3 | Non téléchargé ni validé ; test opt-in prêt (`test_real_bge_m3_cpu_embedding`). Troncature à 512 tokens (bge-m3 supporte 8192, coût CPU). | Provisionner `models/bge-m3-onnx/` (`model.onnx` + `tokenizer.json`) avant ORCH-01 |
| 7 | Grammaires GBNF | `critic_verdict.gbnf`, `json_merge_patch.gbnf` et `entity_forge.gbnf` ne sont pas encore créées (livrables MOD-D1, MOD-E1, EXT-02) ; les routes qui les référencent renvoient `INVALID_GRAMMAR`, puis fallback ou erreur. | M3 |
| 8 | Cloud : plafonds coût/tokens (§6.2), retries/backoff | Non implémentés ; Anthropic et Gemini passent par leurs endpoints compatibles OpenAI, pas par les API natives. | M5 (MVP-01) ou au besoin |
| 9 | Routage par session | `sessions.routing_config_json` est persisté, mais le routeur lit la matrice globale. | M1 / M5 : `dispatch(..., session_id)` |
| 10 | Hot-reload partiel | `DATABASE_PATH`, `LANCEDB_PATH` et `BGE_M3_MODEL_DIR` exigent un redémarrage ; seuls la matrice et les autres réglages sont dynamiques. | Accepté |
| 11 | Verrou applicatif par session | Seul le helper `has_pending_sidecar()` existe ; le verrou asyncio par session et le 409 sont à câbler. | DAG-01 / MOD-E1 / MM-04 |
| 12 | LanceDB | Recherche exhaustive sans index ANN (suffisante en dessous d'environ 100 k vecteurs) ; aucune purge des mémoires à la suppression de branche. | MVP-02 / au besoin |
| 13 | Versionning | Le dossier n'est pas un dépôt git : pas de commit ni de tag `v0.1.0-alpha`. | À décider (proposition : `git init` + tag par jalon) |

## 5. Prérequis & point d'entrée du jalon M1 (v0.2.0-alpha)

### Environnement

```bash
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest                      # suite complète
.venv/Scripts/python -m uvicorn backend.main:app    # API sur :8000
```

- Node.js 20.19 / npm 11.4 sont déjà présents, ce qui suffit pour le frontend (Vite + React + TypeScript + Tailwind +
  Zustand + Vitest).
- Optionnel pour les tests manuels : un llama-server local sur `:8080` (les tests automatisés le simulent) et le modèle
  bge-m3 ONNX (dette #6).

### Ordre recommandé

1. **ORCH-01 — PromptBuilder** (dépendances CORE-02 ✔, CORE-04 ✔) : lit `node_states` (Bloc 2), `MemoryStore` avec
   `get_ancestor_ids` (Bloc 3) et la lignée de nœuds (Bloc 4) ; directives Dynamic-Tail et `[ROLE:…]` en fin ;
   `candidate_output` uniquement dans le Bloc 7.
2. **UI-01** peut démarrer en parallèle (aucune dépendance amont).
3. **ORCH-02** : commence par la dette #5 (streaming des connecteurs), puis `LineBufferedJsonlParser` et
   `POST /turns/execute`.
4. **UI-02** en dernier (dépend d'UI-01 et d'ORCH-01).
