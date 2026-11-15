# SPRINT RUNDOWN — Jalon M3 · v0.4.0-beta

*Agents de Contrôle, Sublimateur & Agendas Cachés* — livré le 2026-11-15, en attente de Gate Review (tag non posé)

## 1. Résumé exécutif

Le moteur est désormais **vivant** : chaque tour fait évoluer le World State et les agendas cachés. Le cycle est le
suivant :
- le texte est écrit immédiatement, avec le statut `pending` ;
- un Sidecar asynchrone sur le Slot 1 calcule un JSON Merge Patch, met à jour les jauges d'agendas, indexe un
  souvenir épisodique et prépare la consigne du Directeur de Tension pour le tour suivant ;
- puis il commite l'état, ou clone l'état T-1 en cas d'échec.

Le Critic est isolé dans son module, avec une grammaire de verdict catégorisée et un signal TTS explicite. L'auteur
dispose d'un éditeur d'entités et d'agendas, d'un protocole Hand-off SOTA, et d'un Sublimateur avec prévisualisation
éditable.

| Lot | Livré | Tests |
|---|---|---|
| Arbitrages Gate M2 | Option (b) : `v0.1.0-alpha` (`2057ee5`) et `v0.2.0-alpha` (`e27b8cc`) reconstruits avec `backend/models/`, chaque tag rejoué avec succès ; M2 commité + `v0.3.0-beta` (`329a9a9`) ; amendement « aucune suppression physique » dans la spec (§5.1) | Suites M0 / M1 rejouées depuis les commits reconstruits |
| MOD-E1 — Sidecar & Directeur de Tension | Cycle `pending → committed / failed`, World Updater (Slot 1, `json_merge_patch.gbnf`), agendas, RAG, Directeur de Tension, verrou de session, reprise au démarrage, schéma v2 | 4 DoD ✅ (6 exécutions) + 2 pytest + 2 Vitest |
| MOD-D1 — Critic | `modules/critic.py`, grammaire finale catégorisée, `tts_release` / `tts_withheld`, brouillons rejetés enrichis dans X-Ray | 3 DoD ✅ + 1 pytest + 2 Vitest |
| MOD-A1 — Entités & agendas | CRUD + introduction en scène + soft delete (schéma v3), `HiddenAgenda` typé, `EntityEditorModal` | 1 DoD pytest + 2 DoD Vitest ✅ |
| MOD-A2 — Hand-off SOTA | Contrat 4 strict (`EntityPackage`), Prompt-Package avec JSON Schema embarqué, import tolérant avec erreurs par clé, `PromptPackageModal` | 2 DoD ✅ + 2 Vitest |
| MOD-B1 — Sublimateur | `POST /modules/sublimate`, garde d'intention, double persistance, contournement si désactivé, prévisualisation éditable dans `InputBar` | 1 DoD ✅ + 1 pytest + 3 Vitest |

**Bilan** : 133 tests (90 pytest, 43 Vitest), **0 échec, 0 ignoré**. Couverture : backend 96 %, frontend 95,0 % en
lignes. Essai réel sur serveurs : migration de la vraie base v1 → v3, entités, Hand-off, Sublimateur et Sidecar en
échec réel (refus de connexion) avec l'état T-1 cloné. Cet essai a révélé un défaut de performance, corrigé (§3.6).

## 2. Fichiers créés ou modifiés

```text
backend/modules/
├── sidecar.py              # +  SidecarRunner : ordonnancement, verrou « sidecar », timeout, échec => clonage T-1, reprise au démarrage
├── world_updater.py        # +  WorldStateUpdater, apply_world_update (RFC 7396, libération d'overrides, agendas)
├── pacing_controller.py    # +  PacingController : métriques de stagnation, consigne LLM (Slot 1) ou algorithmique
├── critic.py               # +  Critic.audit (grille 5 catégories), CriticAudit, fix_directive
└── sublimator.py           # +  Sublimator, garde d'intention (intent_coverage), clean_prose
backend/orchestrator/
├── turn_pipeline.py        # M  nœud écrit en pending + Sidecar ; Critic extrait ; tts_release / tts_withheld ;
│                           #    consigne du Directeur au Bloc 5 ; TurnLocks.hold / busy (owner) ; neutralisation du Module B désactivé
├── prompt_builder.py       # M  rôle PACING ; instructions Critic (grille) et World Updater (contrat étendu)
├── handoff.py              # +  EntityPackage (contrat 4), build_entity_prompt_package, parse_entity_package
└── tokens.py               # M  disjoncteur du compteur llama-server (§3.6)
backend/api/
├── entities.py             # +  CRUD /entities, /introduce, /handoff/export, /handoff/import
├── modules.py              # +  POST /modules/sublimate
└── turns.py                # M  codes 409 SIDECAR_RUNNING / TURN_IN_PROGRESS ; edit-sibling via le Sidecar (async)
backend/models/{dag,contracts}.py  # M  HiddenAgenda, EntityUpdate, deleted_at, sidecar_metadata ; WorldUpdate, AgendaDelta
backend/database.py         # M  schéma v3 (migrations additives), CRUD entités, soft delete, list_pending_node_ids
backend/main.py, config.py  # M  SidecarRunner, Sublimator, routeurs ; sidecar_timeout_s
grammars/                   # json_merge_patch.gbnf (+), pacing_directive.gbnf (+), critic_verdict.gbnf (M, final)
config/routing_matrix.json  # M  + module_c_pacing (Slot 1)
frontend/src/
├── components/entities/{EntityEditorModal,PromptPackageModal}.tsx  # +
├── components/xray/SidecarSummary.tsx                              # +  statut, erreur, patch et consigne du Sidecar
├── components/feed/{InputBar,FeedPanel}.tsx                        # M  Sublimateur ; badge TTS
├── components/{dag/NavigationPanel,xray/XRayPanel}.tsx             # M  boutons Entités / Hand-off ; résumé Sidecar
├── store/sessionStore.ts                                           # M  relecture des nœuds pending, état TTS, texte sublimé
└── api/{client,types}.ts, __tests__/*                              # M/+ 5 nouveaux fichiers de tests
tests/  test_sidecar, test_critic, test_entities, test_handoff, test_sublimator (+) ; conftest (helpers Sidecar), tests M1/M2 adaptés (M)
```

## 3. Choix techniques & invariants

### 3.1 MOD-E1 — Sidecar

- **Cycle de vie** : le nœud narratif (tour, Multi-Roll, frère édité) est inséré en `pending`, puis
  `SidecarRunner.schedule()` lance une tâche asyncio. Celle-ci attend le **verrou de session** (`owner="sidecar"`),
  ce qui sérialise tours, rolls et Sidecars d'une même session. Pendant ce temps, une nouvelle requête reçoit un 409
  `SIDECAR_RUNNING`, et toute action depuis le nœud `pending` un 409 `SIDECAR_PENDING`.
- **Étapes sur le Slot 1, toutes avec le même préfixe Blocs 1-4 que le tour** :
  1. World Updater (`json_merge_patch.gbnf`) ;
  2. fusion RFC 7396 sur l'état T-1 ;
  3. jauges d'agendas, bornées dans [0 ; 1] et marquées `triggered` au seuil ;
  4. indexation LanceDB de `episodic_summary` ;
  5. Directeur de Tension, consulté seulement en cas de stagnation ;
  6. `commit_node_state` en une seule transaction.
- **Échec** (timeout via `sidecar_timeout_s`, provider, patch invalide, exception) : `fail_node_state` clone
  intégralement l'état T-1 et passe le nœud en `failed`. `node_states` n'est jamais NULL. Un nœud `failed` n'est pas
  verrouillé : on peut continuer à jouer depuis lui.
- **Aucun tableau mutable, garanti deux fois** :
  - la règle `patch-value` de la grammaire n'a aucune alternative tableau ;
  - `WorldUpdate` revalide en Pydantic, et refuse aussi `entities_overrides`, réservé aux éditions X-Ray.
- **Overrides X-Ray** : un chemin modifié par le récit libère la surcharge correspondante (tracé dans
  `overrides_released`) ; sinon elle masquerait indéfiniment l'évolution narrative.
- **Directeur de Tension** : score = 60 % d'immobilité (tours sans changement de scène) + 40 % de calme (ampleur des
  derniers patchs). Au-dessus de 0,6, un appel LLM sous `pacing_directive.gbnf` ; sinon, ou en cas d'échec, une
  consigne algorithmique. Cette consigne est injectée au **Bloc 5** du tour suivant, donc hors du préfixe.
- **Schéma v2** : `node_states.sidecar_metadata_json`, écrit dans la même transaction que l'état (latences, patch,
  agendas, mémoire, consigne, erreur). C'est la dette M0 n° 4, résolue. Les migrations sont **additives et
  idempotentes**, vérifiées sur la vraie base d'essai v1.
- **Résilience** : à l'arrêt, les Sidecars sont annulés et les nœuds restent `pending` ; au démarrage,
  `recover_pending()` les relance. Si `module_e_world_updater` est absent de la matrice, l'état T-1 est reporté et le
  nœud commité (`mode: carry_over`).
- **Interface** : le nœud actif `pending` est relu toutes les secondes jusqu'à sa finalisation, et l'onglet World
  State affiche le résumé du Sidecar.

### 3.2 MOD-D1 — Critic

- **Grammaire finale** : chaque violation est préfixée par sa catégorie (`Sycophancy`, `OOC`, `Godmoding`,
  `Coherence`, `Agenda`), avec au plus 5 violations. L'instruction de rôle détaille la grille, y compris le respect des
  agendas cachés.
- **Signal TTS** :
  - `tts_release` n'est émis qu'après `pass == true`, et ne porte que les segments de la version validée ;
  - après `max_retries` rejets, c'est `tts_withheld` : un brouillon rejeté n'est **jamais** vocalisé ;
  - un Critic injoignable ou illisible ne fige pas le récit, et libère le TTS avec la raison tracée.
- **Interruption optimiste** : `correction_applied` porte `discarded_attempt`, et l'UI remplace le brouillon affiché.
  Les brouillons rejetés sont archivés avec texte, violations, directive, profil, latence, tokens et événements ; le
  X-Ray indique aussi `final_status` et l'état TTS.

### 3.3 MOD-A1 — Entités & agendas

- **Agenda typé** (`objective`, `target`, `progress` dans [0 ; 1], `threshold` dans [0 ; 1] avec l'alias contrat 4
  `trigger_threshold`, `triggered`) ; champs inconnus et identifiants invalides refusés. Les invariants admettent les
  listes, car c'est une structure fixe ; l'état mutable, non.
- **Définition ≠ état joué** : les états de nœud sont immuables, donc créer ou modifier une entité ne touche que la
  table `entities`. « Introduire en scène » crée un nœud `state_override` qui ajoute l'état initial et les agendas.
- **Soft delete** (schéma v3, `deleted_at`) : une entité **engagée** (présente dans l'état d'au moins un nœud, détecté
  par `json_extract`) est archivée. Elle reste lisible, mais n'est plus éditable, plus introduite, et sort du Bloc 1.
  Une entité jamais introduite est supprimée physiquement.

### 3.4 MOD-A2 — Hand-off SOTA

- **Contrat 4 strict** (`extra="forbid"`, `schema_version` = 1.6). Son JSON Schema Pydantic est embarqué tel quel dans
  le Prompt-Package, avec la graine, la distribution existante, l'état effectif du nœud actif et les consignes
  d'émergence (fractures internes, biais cognitifs, agendas cachés, variantes de gravité).
- **Import tolérant** : blocs balisés prioritaires, puis premier objet JSON valide dans le texte (un objet parasite hors
  bloc est ignoré). Les erreurs donnent la **clé exacte** (`invariants.name`,
  `hidden_agendas.0.trigger_threshold`, …). La liste d'agendas du contrat est convertie en dictionnaire. L'import
  peut créer ou mettre à jour une entité, et l'introduire en scène.

### 3.5 MOD-B1 — Sublimateur

- Slot 0, avec **le même préfixe que le tour Narrateur qui suivra** : le cache est réchauffé, pas pollué. La saisie
  brute n'entre qu'au Bloc 7, et la réponse est nettoyée (balises, guillemets, préambule « Voici… »).
- **Garde d'intention** : couverture des termes porteurs de la saisie brute dans la prose (racines de 5 lettres,
  accents neutralisés, mots-outils exclus). En dessous de 60 %, l'UI avertit et liste les termes absents, sans bloquer.
- **Module désactivé** : `/modules/sublimate` répond `enabled: false` sans appel LLM, et le pipeline **force**
  `user_sublimated_text = null` même si un client l'envoie. Sinon, les deux textes sont persistés et la version
  sublimée alimente le Bloc 7 puis l'historique.

### 3.6 Correctif révélé par l'essai réel : disjoncteur du compteur de tokens

Sans LLM, un Sidecar mettait **18,2 s** à échouer. Sous Windows, une connexion refusée coûte 2,08 s, et le compteur de
tokens retentait `/tokenize` pour chaque bloc et chaque tour d'historique. `LlamaServerTokenCounter` dispose désormais
d'un disjoncteur : après un échec, il passe directement à l'heuristique pendant 30 s, puis retente. Le Sidecar en
échec réel passe à **2,1 s**, soit le seul appel légitime. Un test dédié, avec horloge injectée, couvre ce
comportement.

## 4. Écarts & dettes techniques

| # | Sujet | Détail | Traitement proposé |
|---|---|---|---|
| 1 | **Extensions de schéma à confirmer** | v2 : `node_states.sidecar_metadata_json` ; v3 : `entities.deleted_at`. Ajouts nécessaires (immuabilité de `nodes`, soft delete exigé par MOD-A1), comparables à l'amendement `assistant_output`. | **Arbitrage** : acter dans le DDL §7.2 |
| 2 | **Extensions de contrats et de rôles** | Rôle `[ROLE: PACING]` et module `module_c_pacing` ; contrat 3 étendu (`episodic_summary`, `importance`) ; violations catégorisées du contrat 2. | **Arbitrage** : acter dans §3.3, §7.4 et §7.5 |
| 3 | Toujours aucun LLM réel | Grammaires GBNF (patch, verdict, rythme) validées structurellement, mais jamais compilées par un vrai llama-server ; calibration du Directeur de Tension non éprouvée. | Essai réel indispensable avant M4 / MVP-03 |
| 4 | Disjoncteur au niveau du routeur | Le compteur est protégé, mais chaque appel de génération repaie 2 s quand llama-server est arrêté (Sublimateur : 4,1 s). | Disjoncteur par profil dans `ProviderRouter` (MVP-01) |
| 5 | TTS | Le signal `tts_release` existe, mais aucun moteur ne le consomme encore. | MM-02 (M4) |
| 6 | Sidecar et Multi-Roll | Les M nœuds d'un roll passent chacun par le Sidecar, en série (verrou de session) : coût proportionnel à M sur le Slot 1. | Option : ne calculer l'état que de la variante choisie |
| 7 | Polling côté UI | Relecture du nœud `pending` toutes les secondes. | Flux SSE de statut Sidecar si besoin |
| 8 | Héritées | Template de chat, plafonds de coût Cloud, routage par session, champ « Univers », taille de `xray_metadata`. | Inchangé |

## 5. Prérequis & point d'entrée du jalon M4 (v0.5.0-rc)

```bash
.venv/Scripts/python -m pytest                     # 90 tests (vrai bge-m3 requis)
(cd frontend && npx vitest run)                    # 43 tests
.venv/Scripts/python -m uvicorn backend.main:app   # API :8000 (migre automatiquement toute base v1/v2 vers v3)
(cd frontend && npx vite)                          # UI :5173
```

**Points d'entrée M4** :
- **MM-01** : `LineBufferedJsonlParser` existe depuis M1 ; il reste à le valider sous GBNF JSONL et à ajouter
  `tagParser.ts`.
- **MM-02** : brancher Kokoro-82M ou Piper (ONNX, CPU) sur `tts_release.segments`.
- **MM-03** : la scène Visual Novel peut consommer `stage_cue` et `new_scene_cue` (métadonnées Sidecar).
- **MM-04** : le verrou `pending` / 409 existe déjà ; il reste le `ProcessLifecycleManager`.

Un llama-server réel et des modèles TTS ONNX sont désormais nécessaires pour valider M4 au-delà des simulations.

Le tag `v0.4.0-beta` et le commit de clôture M3 attendent la validation de cette Gate Review.
