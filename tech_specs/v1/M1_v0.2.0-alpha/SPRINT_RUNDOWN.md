# SPRINT RUNDOWN — Jalon M1 · v0.2.0-alpha

*Boucle Narrative Minimale & Observabilité X-Ray* — livré le 2026-11-14, en attente de Gate Review (tag non posé)

## 1. Résumé exécutif

Le moteur exécute désormais un **tour narratif complet de bout en bout** :
1. assemblage déterministe du prompt en 7 blocs ;
2. streaming optimiste du Narrateur via SSE typé, sans fuite JSON ;
3. audit par le Critic, avec ré-inférence corrective ;
4. persistance atomique du nœud.

L'interface 3 colonnes permet de naviguer dans la lignée, de jouer des tours, d'inspecter le prompt réel bloc par bloc,
et d'éditer le World State. Chaque édition crée un nœud `state_override`.

| Lot | Livré | Tests |
|---|---|---|
| Arbitrages Gate M0 | Dépôt git + `.gitignore`/`.gitattributes`, commit `824eb3f` tagué `v0.1.0-alpha` ; amendement `assistant_output` acté dans la spec ; bge-m3 officiel (BAAI, 2,27 Go) dans `models/bge-m3-onnx/` | 32e test CORE-04 ✅ sur le vrai modèle (CPU, aucun contexte GPU) |
| Prérequis — streaming (ext. CORE-03) | `stream()` sur les deux connecteurs, `ProviderRouter.stream_dispatch()`, `/tokenize` exact | 6 ✅ |
| ORCH-01 — PromptBuilder | 7 blocs, JSON canonique, budget avec éviction du seul Bloc 4, préfixe partagé par tour | 3/3 DoD ✅ + 5 |
| ORCH-02 — `POST /turns/execute` | Pipeline Narrateur → parseur JSONL → SSE → Critic (≤ 2 ré-inférences) → commit atomique | 3/3 DoD ✅ + 4 (+ 5 parseur) |
| UI-01 — Layout 3 colonnes | React 19 + TS + Tailwind 4 + Zustand 5, 100vh sans scroll global, sélection atomique | 2/2 DoD ✅ + 4 (+ 3 client SSE) |
| UI-02 — X-Ray v1 | PromptViewer (couleur par bloc, tokens exacts/estimés), StateEditor (création d'un nœud `state_override`, erreurs JSON en rouge) + endpoint backend | 2/2 DoD ✅ + 5 Vitest + 3 pytest |

**Bilan** : 77 tests (61 pytest, 16 Vitest), **0 échec, 0 ignoré**. Couverture : backend 95 %, frontend 92,7 % en
lignes. Essai de bout en bout sur serveurs réels (uvicorn + Vite et son proxy `/api`) : santé, création de session,
SSE d'un tour, override d'état.

## 2. Fichiers créés ou modifiés

```text
backend/
├── __init__.py                     # M  version 0.2.0-alpha
├── config.py                       # M  + budget de contexte (12 288/slot), réserves, K historique, top-k RAG, max_retries Critic
├── database.py                     # M  + create_node_with_state (atomique), get_lineage, get_children, list_sessions, list_active_meta_pins
├── main.py                         # M  câblage PromptBuilder / TurnPipeline / TokenCounter, transport HTTP injectable, routeurs nodes & turns
├── api/
│   ├── nodes.py                    # +  GET /sessions, /nodes/{id}, /nodes/{id}/lineage|children ; POST /nodes/{id}/state-override
│   └── turns.py                    # +  POST /turns/execute (StreamingResponse SSE, 404/409 avant ouverture du flux)
├── connectors/
│   ├── base.py                     # M  StreamChunk, raise_for_status, stream_sse_json (fermeture => requête annulée)
│   ├── llama_cpp.py                # M  stream() (SSE /completion), tokenize() (/tokenize, add_special=false)
│   └── cloud_openai.py             # M  stream() (delta OpenAI, usage via stream_options pour OpenAI/OpenRouter)
├── router/provider_router.py       # M  stream_dispatch() : StreamDelta… puis StreamResult ; fallback seulement avant le 1er fragment
├── orchestrator/
│   ├── prompt_builder.py           # +  PromptBuilder / PromptPrefix / AssembledPrompt (ORCH-01)
│   ├── turn_pipeline.py            # +  TurnPipeline, TurnLocks, boucle Critic, persistance (ORCH-02)
│   ├── tokens.py                   # +  LlamaServerTokenCounter (exact + cache LRU) / HeuristicTokenCounter (secours)
│   └── merge_patch.py              # +  apply_merge_patch (RFC 7396), assert_list_free, effective_world_state
├── models/{dag,contracts}.py       # M  MetaPin ; CriticVerdict (contrat 2), extract_json_object
└── multimodal/tag_parser.py        # +  LineBufferedJsonlParser, render_plain_text (anticipe MM-01)
grammars/critic_verdict.gbnf        # +  grammaire préliminaire du verdict (finalisée en MOD-D1)
frontend/
├── package.json, vite.config.ts, tsconfig.json, index.html   # +  Vite 7, proxy /api → :8000, Vitest jsdom + coverage v8
└── src/
    ├── App.tsx, main.tsx, index.css                          # +  composition 3 colonnes, thème clair/sombre, couleurs des 7 blocs
    ├── api/{types,client}.ts                                 # +  contrats TS, client REST, lecteur SSE (TextDecoderStream)
    ├── store/sessionStore.ts                                 # +  store Zustand : activeNodeId, sélection atomique, tour en direct
    ├── components/Layout3Col.tsx                             # +  grille 3 colonnes / sélecteur de panneau sous lg
    ├── components/dag/NavigationPanel.tsx                    # +  sessions, lignée active, suites (vue arbre : DAG-01)
    ├── components/feed/{FeedPanel,InputBar}.tsx              # +  fil jusqu'à la racine, rendu live, badge Critic, initiative PNJ
    ├── components/xray/{XRayPanel,PromptViewer,StateEditor}.tsx  # +  inspecteur X-Ray v1
    ├── utils/{mergePatch,nodes}.ts                           # +  diff/patch RFC 7396, libellés de nœuds
    └── __tests__/ (+ test/setup.ts)                          # +  layout, xray, client — 16 tests
tests/  conftest.py (M, BGE_M3 isolé), test_config.py (M), test_memory_store.py (M, test réel enrichi),
        test_router_stream.py, test_prompt_builder.py, test_turns.py, test_tag_parser.py, test_state_override.py (+)
.gitignore / .gitattributes / .env.example (M)
```

## 3. Choix techniques & invariants

### 3.1 Streaming (prérequis)

- **Bascule sûre** : `stream_dispatch` ne bascule vers le fallback que si le primaire échoue **avant** le premier
  fragment. Après, le texte est déjà à l'écran : l'enveloppe finale passe en `error` avec `interrupted` et
  `partial_text`, et le pipeline n'écrit rien.
- **Annulation réelle de la génération** : un test instrumenté a révélé que la fermeture d'un consommateur ne fermait
  pas la requête HTTP amont (générateurs imbriqués sans `aclosing`). llama-server aurait continué à générer en tâche de
  fond après une déconnexion. Le défaut est corrigé à chaque niveau (connecteurs, routeur, pipeline) et un test le
  vérifie.
- **Métriques** : `ttft_ms`, tokens prompt/complétion (trame finale llama-server ; `usage` Cloud).

### 3.2 PromptBuilder (ORCH-01)

- **JSON canonique** : `json.dumps(sort_keys=True, ensure_ascii=False)` pour tous les états (règle d'or exigée).
  L'état injecté au Bloc 2 est l'**état effectif** (`entities` fusionné avec `entities_overrides`), plus les agendas
  cachés.
- **Préfixe stable entre rôles** : les Blocs 1-4 ne dépendent que du nœud T-1 et de la requête RAG du tour (l'input
  joueur, ou la dernière narration pour une initiative PNJ). Le pipeline calcule ce préfixe une fois
  (`build_prefix`), puis l'assemble pour chaque rôle. Le RAG, qui coûte un embedding CPU, n'est exécuté qu'une fois
  par tour.
- **Budget** : `budget_préfixe = 12 288 − réserve de génération (1 024) − réserve de queue (1 536)`. L'éviction ne
  touche que le Bloc 4, en commençant par les tours les plus anciens. Les Blocs 1-3 sont sanctuarisés : s'ils dépassent
  seuls le budget, `PromptBudgetError` est levée (HTTP 422). La réserve de queue est **fixe** pour que le
  `candidate_output` du Critic ne modifie pas le préfixe. Si une queue la dépasse réellement, l'historique est resserré
  et l'avertissement `PREFIX_DIVERGENCE` apparaît dans X-Ray.
- **Tokens exacts** : décompte par le `/tokenize` du modèle chargé, avec un cache LRU (les tours historiques sont
  immuables). En secours, une heuristique marquée `tokens_exact: false`, affichée « ≈ » dans l'UI.

### 3.3 Tour narratif (ORCH-02)

- **Événements SSE** : `turn_started`, `stage_cue`, `text_chunk`, `sfx_cue`, `critic_verdict`, `correction_applied`,
  `turn_committed`, `error` (avec `id:` séquentiel).
- **Parseur** : il n'émet qu'à la fin de chaque ligne. Il ignore les fences Markdown, découpe plusieurs objets sur une
  même ligne, laisse passer la prose hors JSON, et récupère le champ `text` d'une ligne tronquée. Sinon la ligne est
  ignorée et tracée dans X-Ray (`malformed_lines`), jamais émise brute. Un test vérifie que le résultat est identique
  quel que soit le découpage du stream (caractère par caractère ou d'un bloc).
- **Critic** : sur le Slot 0, contraint par `critic_verdict.gbnf`, avec le même préfixe que le Narrateur pour réutiliser
  le KV cache. En cas de rejet, la directive corrective est injectée au Bloc 5 et le Narrateur relance, jusqu'à 2 fois.
  Au-delà, la dernière version est retenue avec l'avertissement `CRITIC_MAX_RETRIES_EXCEEDED`. Les brouillons rejetés
  sont archivés dans `xray_metadata.drafts_rejected`. Un Critic injoignable ou un verdict illisible n'est pas bloquant
  (statuts `unavailable` / `invalid_verdict`).
- **Annulation** : rien n'est écrit avant la fin du tour. La persistance (nœud, `node_states`, passage à `committed`)
  est une transaction SQLite unique, précédée d'une vérification `request.is_disconnected()`. Déconnexion, réponse vide
  ou échec du provider : aucun nœud.
- **Concurrence** : un `asyncio.Lock` par session. Un tour concurrent reçoit un 409 `TURN_IN_PROGRESS`, et un parent
  sans état un 409 `SIDECAR_PENDING`.
- **`assistant_output`** stocke un texte lisible (narration, et dialogues au format `Char : « … »`) : historique, extraits,
  futur TTS. Les événements structurés de la version retenue sont conservés dans `xray_metadata.events`.

### 3.4 Frontend (UI-01 / UI-02)

- **Synchronisation atomique** : `selectNode()` charge lignée, enfants et détail en parallèle, puis applique un **seul**
  `set()`. Un jeton écarte les réponses obsolètes. Le test vérifie chaque état publié par le store
  (`activeNodeId = bout de lignée = nœud X-Ray`) et l'absence de bascule partielle pendant un chargement lent.
- **100vh** : `h-screen overflow-hidden` à la racine, défilement indépendant par colonne. Sous `lg`, un sélecteur de
  panneau remplace la grille.
- **StateEditor** :
  - il édite l'état effectif ; le patch RFC 7396 minimal est envoyé, puis le backend le fusionne dans
    `entities_overrides` sans jamais toucher `entities` ;
  - l'enregistrement est bloqué en cas de JSON invalide (ligne surlignée en rouge), de tableau, d'entité inconnue ou de
    suppression d'un attribut initial ;
  - le même contrôle existe côté serveur : `UNKNOWN_ENTITY`, `MUTABLE_ARRAY_FORBIDDEN`, `EMPTY_OVERRIDE`.

## 4. Écarts & dettes techniques

| # | Sujet | Détail | Traitement prévu |
|---|---|---|---|
| 1 | **Sidecar absent en M1** | Faute de Module E (MOD-E1, M3), chaque tour **reporte l'état T-1 tel quel** et est committé tout de suite (`xray_metadata.sidecar.mode = "carry_over"`). Le World State n'évolue donc que par les overrides manuels. | M3 / MOD-E1 : passage à `pending`, puis Sidecar asynchrone sur le Slot 1 |
| 2 | **Aucun LLM réel testé** | Pas de llama-server ni de GGUF sur la machine : le contrat llama-server (SSE, `id_slot`, `grammar`, `/tokenize`) est validé contre un serveur simulé. Sans LLM, un tour échoue proprement (`NARRATOR_FAILED`, aucun nœud). | Installer llama-server et un modèle, puis faire un essai réel avant MVP-03 |
| 3 | Template de chat | `/completion` reçoit le prompt brut, sans template d'instruction du modèle. | Avant le premier essai réel : `/apply-template` côté llama-server ou template par profil |
| 4 | Méta-pins : Bloc 3 ou Bloc 4 ? | §3.3 et ORCH-01 les placent au Bloc 3 (sanctuarisé), DAG-04 au Bloc 4. Implémentés au Bloc 3. | À arbitrer avant DAG-04 |
| 5 | Bloc 1 « Univers » | Le schéma n'a pas de champ pour les règles d'univers : le bloc contient le titre de session et les invariants des entités. | Migration `user_version` 2 (ex. `sessions.universe_json`) à planifier |
| 6 | `critic_verdict.gbnf` préliminaire | Grammaire minimale créée par anticipation pour faire tourner la boucle Critic. | Finalisée et testée en MOD-D1 |
| 7 | TTS & badge Critic | Le badge s'affiche, mais le blocage du TTS avant le verdict relève de MOD-D1 et MM-02. | M3 / M4 |
| 8 | `xray_metadata` volumineux | Le prompt complet est stocké pour chaque tour (≈ 50 Ko au plein budget). | Surveiller ; compression ou dédoublonnage du préfixe si nécessaire (MVP-02) |
| 9 | Navigation gauche | Lignée et suites directes seulement : pas encore de vue arborescente. | DAG-01 (M2) |
| 10 | Démarrage backend | Chargement de bge-m3 au démarrage (environ 3 s, ~2,3 Go en RAM) avant de répondre. | Chargement paresseux possible ; acceptable |
| 11 | Héritées de M0 | Plafonds coût/tokens Cloud, routage par session (`routing_config_json`), hot-reload des chemins, absence d'index ANN LanceDB. | Inchangé (voir M0 §4) |

## 5. Prérequis & point d'entrée du jalon M2 (v0.3.0-beta)

```bash
.venv/Scripts/python -m pip install -r requirements-dev.txt && (cd frontend && npm install)
.venv/Scripts/python -m pytest                       # 61 tests (le vrai bge-m3 doit être dans models/bge-m3-onnx/)
(cd frontend && npx vitest run)                      # 16 tests
.venv/Scripts/python -m uvicorn backend.main:app     # API :8000
(cd frontend && npx vite)                            # UI :5173 (proxy /api → :8000)
```

**Ordre recommandé pour M2**

1. **DAG-01** : `GET /sessions/{id}/tree` (projection légère, extrait de 80 caractères) et `DagTreeView`, qui remplace la
   lignée de `NavigationPanel`. Verrouillage de Fork et Multi-Roll si `pending`.
2. **DAG-02** : fork et édition inline en nœud frère. `create_node` et `create_node_with_state` sont prêts ; la racine
   est déjà protégée par l'index unique partiel.
3. **DAG-03** : Multi-Roll. Le profil `slot: null` (sans `id_slot`) existe déjà dans le connecteur et la matrice.
4. **DAG-04** : diff JSON et `meta_pins`. `list_active_meta_pins` et leur injection dans le prompt existent déjà ;
   arbitrer d'abord la dette #4.

Le tag `v0.2.0-alpha` et le commit de clôture M1 attendent la validation de cette Gate Review.
