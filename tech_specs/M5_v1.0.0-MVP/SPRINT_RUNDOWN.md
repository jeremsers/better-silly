# SPRINT RUNDOWN — Jalon M5 · v1.0.0-MVP

*Stabilisation : panneau de contrôle modulaire, sauvegardes de campagne, banc E2E réel & profilage VRAM — release MVP*

## 1. Résumé exécutif

Les trois tickets de la Section 9.6 sont livrés dans l'ordre imposé (MVP-01 → MVP-02 → MVP-03) et marqués
`[x] Terminé` dans `specs_v1.6.1.md`. Les amendements de la Gate M4 ont été reportés dans la spec avant d'ouvrir le
jalon, et M4 a été committé et tagué `v0.5.0-rc` (ae096b4).

**186 tests, 186 PASS, 0 FAIL, 0 SKIP** : 118 pytest (dont 3 sur le vrai llama-server, 1 sur le vrai bge-m3 et
1 sur le vrai Kokoro), 1 banc E2E réel et 67 Vitest. Couverture : 95 % des lignes backend ; 95,56 % des lignes
frontend (87,28 % des branches, 79,26 % des fonctions).

Le banc MVP-03 a tourné **19 minutes sur le matériel cible, avec les vrais moteurs**. Il a enchaîné 52 tours
narratifs et 3 Multi-Rolls sur 3 branches, avec 11 ré-inférences du Critic, le mode pur à chaud et un cycle complet
Pause & Forge sur ComfyUI. Mesures :
- **VRAM :** llama-server à 13,65 Gio dédiés pour un plafond de 14,5 ; **0,11 Gio de mémoire partagée,
  constante** ; génération ≥ 46,8 tok/s (médiane 93).
- **Stockage :** 0 erreur SQLite / LanceDB.
- **Restauration :** **61 nœuds sur 61 relus à l'identique** après redémarrage du backend.
- **RAG :** isolation vérifiée sur 245 souvenirs injectés.
- **Sauvegarde :** export puis réimport de la campagne réelle, 5,6 Mio.

| Ticket | Livrable | Preuve |
|---|---|---|
| MVP-01 | Interrupteurs à chaud B / C-Pacing / D / E / F-TTS / F-Visuals, routage Local / Cloud / Manuel, persistance hors matrice versionnée, mode pur, disjoncteur par endpoint dans `ProviderRouter`, onglet « Modules » de l'X-Ray | DoD pytest + 3 Vitest de la DoD + 4 tests complémentaires ; mode pur et retour à chaud vérifiés sur le moteur réel |
| MVP-02 | Archive `.zip` auto-vérifiée (manifeste + SQLite isolé + souvenirs LanceDB + assets), import validé intégralement avant écriture, réallocation de tous les UUID, annulation complète en cas d'échec, `CampaignManagerModal` | DoD (round-trip exact aux UUID près) + 15 cas de rejet + 2 Vitest ; round-trip de la session réelle du banc |
| MVP-03 | `tests/e2e/test_full_session_benchmark.py` + télémétrie NVML / PDH (`tests/e2e/telemetry.py`) | 1 run réel vert (19 min), résultats tour par tour et télémétrie versionnés |

## 2. Fichiers créés ou modifiés (depuis `v0.5.0-rc`)

```text
backend/
├── __init__.py                       version 1.0.0-MVP
├── config.py                         MVP-01 : ModuleRoute.enabled, profil local_comfyui, catalogue des modules
│                                       (MODULE_CATALOG / OPTIONAL_MODULES), surcouche ModuleControls (apply_controls,
│                                       ConfigManager.patch_modules : validation, persistance atomique, version
│                                       « matrice+surcharges »), MODULE_CONTROLS_PATH, CLOUD_DEFAULT_*,
│                                       ROUTER_BREAKER_COOLDOWN_S ; FORGE_VRAM_THRESHOLD_GB = 2.0 (Gate M4)
├── main.py                           routeurs config + backup ; relance llama => template oublié + disjoncteur réarmé ;
│                                       moteur TTS chargé même si F-TTS est coupé ; /health.modules_enabled
├── database.py                       MVP-02 : SNAPSHOT_COLUMNS, export_session_rows / import_session_rows (ordre
│                                       topologique, statuts et horodatages d'origine), validate_snapshot (invariants
│                                       du DAG), write_snapshot_db / read_snapshot_db (base isolée, migrée si ancienne)
├── api/
│   ├── config.py           (nouveau) MVP-01 : GET/PATCH /config/modules, POST /config/breakers/reset
│   ├── backup.py           (nouveau) MVP-02 : GET /sessions/{id}/export, POST /sessions/import (corps application/zip)
│   ├── assets.py                     503 VISUALS_DISABLED si F-Visuals coupé
│   ├── audio.py                      503 TTS_DISABLED (interrupteur) / TTS_UNAVAILABLE (moteur absent)
│   ├── turns.py, nodes.py            Fork et state_override reportent la scène courante (correctif M4)
├── connectors/base.py                ConnectorError.connect_failure (ConnectError / ConnectTimeout)
├── router/provider_router.py         CircuitBreakers par endpoint (ouvert / semi-ouvert), CIRCUIT_OPEN en 0 ms,
│                                       MODULE_DISABLED pour un module coupé
├── memory/memory_store.py            open_table, export_session_rows, import_rows, delete_session_rows
├── modules/
│   ├── sidecar.py                    `needed` (E ou C-Pacing actif) ; Directeur de Tension seul sans World Updater
│   ├── pacing_controller.py          `enabled` ; C-Pacing coupé => métriques suivies, aucune consigne
│   ├── critic.py, sublimator.py      lecture de l'interrupteur (is_enabled)
├── orchestrator/
│   ├── campaign.py         (nouveau) MVP-02 : build_archive / read_archive / import_archive, Manifest, remap des UUID
│   ├── turn_pipeline.py              mode pur : nœud + état T-1 (scène comprise) écrits ensemble, committed d'emblée ;
│   │                                   carried_scene
│   └── prompt_builder.py             consigne World Updater : scene_changed / new_scene_cue (libellé court)
config/routing_matrix.json            + module_f_visuals (local_comfyui)
grammars/json_merge_patch.gbnf        new_scene_cue ≤ 48 caractères
frontend/src/
├── components/xray/ModuleControlPanel.tsx  (nouveau) interrupteurs, routage, éditeur Cloud, disjoncteurs, mode pur
├── components/xray/XRayPanel.tsx     onglet « Modules »
├── components/dag/CampaignManagerModal.tsx (nouveau) export (téléchargement) / import (validation, ouverture)
├── components/dag/NavigationPanel.tsx bouton « 💾 Campagnes »
├── components/feed/{AudioPlayer,InputBar,MessageBubble}.tsx  masqués / désactivés selon F-TTS et B
├── components/stage/VisualNovelStage.tsx  Stage masqué si F-Visuals coupé
├── store/sessionStore.ts             modules, loadModules / updateModules / resetBreakers, moduleEnabled(),
│                                       addImportedSession ; lecture TTS automatique soumise à F-TTS
├── api/{client,types}.ts             getModules / patchModules / resetBreakers, exportSession / importSession
└── App.tsx                           chargement des interrupteurs au démarrage
tests/
├── test_module_controls.py (nouveau) DoD MVP-01 + routage + disjoncteur (dispatch et stream) + endpoints
├── test_campaign_backup.py (nouveau) DoD MVP-02 + rejets d'archives + annulation sur échec
├── e2e/test_full_session_benchmark.py (nouveau) DoD MVP-03 (E2E_REAL=1)
├── e2e/telemetry.py        (nouveau) NVML + compteurs PDH « GPU Process Memory » via ctypes (aucune dépendance)
├── conftest.py                       MODULE_CONTROLS_PATH et ASSETS_DIR isolés
frontend/src/__tests__/{modules,campaign}.test.tsx (nouveaux) ; fixtures.ts : modulesConfig()
tech_specs/specs_v1.6.1.md            amendements Gate M4 ; notes d'implémentation MVP-01 / MVP-02 ; statuts M5
tech_specs/M5_v1.0.0-MVP/             TEST_REPORT.md, SPRINT_RUNDOWN.md, benchmark_results.json, vram_telemetry.csv
```

## 3. Choix techniques & invariants

### 3.1 MVP-01 — Panneau de contrôle modulaire

- **Surcouche, pas réécriture** : `routing_matrix.json` reste versionné et intact ; les bascules sont persistées dans
  `data/module_controls.json`. Matrice effective = matrice + surcharges, recalculée à chaque `PATCH` (remplacement
  atomique du snapshot, comme le hot-reload) et à chaque rechargement du fichier. Une surcharge devenue invalide
  (module retiré de la matrice) est ignorée et journalisée, jamais fatale. Une valeur identique à la matrice efface
  la surcharge.
- **Bascule de routage** : le profil choisi passe en primaire et l'ancien primaire LLM devient le fallback ; le mode
  `cloud` sans profil déclaré synthétise `CLOUD_DEFAULT_PROVIDER / MODEL`, le mode `local` le slot et la grammaire
  par défaut du module. « Manuel » n'est proposé que si la matrice déclare un export SOTA (`module_a_forge`).
- **Mode pur** : sans World Updater ni Directeur de Tension, aucun Sidecar n'est planifié ; le nœud est écrit avec
  l'état T-1 (`carry_over`, scène comprise) dans **la même transaction**, `committed` d'emblée. L'immuabilité du DAG
  et l'invariant 1:1 `node_states` sont donc préservés, et Fork / Multi-Roll sont libres immédiatement. Gain mesuré
  sur le moteur réel : plus aucune attente de Sidecar (0,01 s au lieu de 6,4 s en médiane) et plus d'audit Critic.
  La durée de la narration elle-même reste celle du LLM (8 à 10 s sur un long contexte).
- **Disjoncteur** : seul un échec de *connexion* (`ConnectError`, `ConnectTimeout`) l'ouvre ; une erreur HTTP prouve
  que l'endpoint répond et le referme. Clé par endpoint (les deux slots partagent `local_llama_server`). Pendant le
  délai de 15 s, le profil est sauté en 0 ms (`CIRCUIT_OPEN`) et la bascule vers le fallback est immédiate. Un seul
  appel d'essai est ensuite autorisé, puis le disjoncteur se referme ou se rouvre. La relance de llama-server par le
  `ProcessLifecycleManager` le réarme.

### 3.2 MVP-02 — Sauvegardes de campagne

- **Archive auto-vérifiée** : SHA-256 et taille de chaque fichier dans le manifeste. Tout fichier en trop, manquant
  ou altéré est rejeté, de même que tout chemin non sûr (`..`, absolu, `\`) et toute archive trop volumineuse.
- **SQLite isolé plutôt que dump SQL** : même DDL, mêmes triggers, même `user_version`, mode `DELETE` (fichier
  autonome). À l'import, la base est relue, soumise à `integrity_check` puis migrée si son schéma est plus ancien.
- **Réallocation systématique des UUID** : chaque import crée une session neuve. La substitution exacte d'un UUID
  par un autre est sûre, et elle couvre aussi les références cachées dans le JSON : clés `entities` du World State,
  `entities_overrides`, `scene.node_id`, `fork.source_node_id`, URL des sprites et index des décors. Le round-trip
  est vérifié **ligne à ligne** : les lignes importées sont égales aux lignes d'origine après substitution.
- **Atomicité** : la validation complète précède toute écriture. Les écritures se font ensuite dans l'ordre assets
  (dossier neuf) → LanceDB → transaction SQLite, avec annulation des deux premières en cas d'échec.
- **Import en corps brut** `application/zip` : aucune dépendance `python-multipart`.

### 3.3 MVP-03 — Banc E2E & profilage

- **Conditions de production** : uvicorn en sous-processus, HTTP réel et SSE consommé au fil de l'eau. Le backend
  lance et possède llama-server. Les données sont isolées dans `data/e2e/` (base de l'utilisateur intacte).
- **Télémétrie à deux sources** : NVML pour la VRAM de toute la carte, et PDH (`pdh.dll` via ctypes) pour la VRAM
  *dédiée* et la mémoire *partagée* de chaque processus moteur. Échantillonnage toutes les 0,5 s pendant tout le
  run, plus un relevé figé à chaque tour. La mémoire partagée de llama-server prouve directement l'absence de
  débordement ; le débit sert de témoin indépendant (un débordement le fait tomber à 18–29 tok/s, mesuré en M4).
- **Restaurabilité** : chaque nœud est relevé (`GET /nodes/{id}`) à son commit. À la fin, le backend est relancé
  (sans LLM) et chaque nœud est relu et comparé à l'identique ; sa lignée doit remonter à la racine.
- **Isolation RAG** : chaque souvenir réellement injecté au Bloc 3 d'un tour (texte du X-Ray) doit provenir, d'après
  LanceDB, d'un nœud de la lignée de ce tour.
- Le banc est ignoré hors `E2E_REAL=1` : il n'alourdit pas la campagne normale, et le SKIP reste visible si on le
  lance sans moteurs.

### 3.4 Correctifs révélés pendant le jalon

| # | Constat | Correctif |
|---|---|---|
| 1 | Fork et override d'état créaient un nœud sans `metadata.scene` : la branche perdait son décor (régression M4) | `carried_scene` reporté par `/fork` et `/state-override` |
| 2 | Le World Updater de gemma-4 produisait des phrases d'action tronquées comme `new_scene_cue` (5 « scènes » distinctes, aucun décor réutilisable) | Consigne du rôle (libellé « lieu, moment » de 2 à 6 mots, changement de scène seulement si l'action quitte le lieu) + grammaire ≤ 48 caractères ; run final : 1 changement de scène en 52 tours, libellé court |
| 3 | `with sqlite3.connect()` ne ferme pas la connexion : le fichier temporaire restait verrouillé sous Windows | `contextlib.closing` |
| 4 | Export non déterministe (ordre des `node_states`) | Ordre topologique pour les nœuds, ordre des nœuds pour les états, `rowid` pour le reste |
| 5 | Calendrier du scénario E2E trop court (49 tours sur 50) | Branche C allongée + tour méta-pin |

## 4. Décisions à arbitrer en Gate M5

### 4.1 Lecture du plafond « VRAM max ≤ 14,5 Go » (MVP-03)

Le banc l'applique à **l'empreinte du moteur** : la VRAM dédiée du processus llama-server, ou de ComfyUI pendant la
forge. Mesure : **13,65 Gio**. C'est la seule lecture compatible avec l'enveloppe de la spec, qui prévoit 13,8 Go
pour le LLM sur ~15,2 Go exploitables, le bureau étant exclu.

La VRAM de **toute la carte** (NVML, bureau Windows et navigateurs compris) culmine à **15,51 Gio sur 15,99**. Elle
dépasse donc 14,5 dès que le LLM est chargé, avec ou sans ce projet, parce que le bureau occupe déjà 1,4 à 1,8 Gio
au repos.

La preuve du zéro débordement repose sur la mémoire partagée de llama-server (0,11 Gio, constante) et sur le débit
(≥ 46,8 tok/s). **Amendement proposé** : « VRAM max du moteur (processus llama-server / ComfyUI) ≤ 14,5 Gio, mémoire
partagée du moteur ≤ 0,5 Gio », avec la VRAM totale de la carte rapportée à titre d'information.

### 4.2 Contrats MVP-01 / MVP-02 à acter

Les « Notes d'implémentation (M5) » de la spec (§ 9.6) sont à promouvoir en amendements actés :
- endpoints et codes d'erreur ;
- `module_f_visuals` et le profil `local_comfyui` ;
- `MODULE_CONTROLS_PATH` ;
- sémantique du mode pur ;
- disjoncteur ;
- format d'archive `better-silly-campaign` v1 ;
- réallocation systématique des UUID à l'import.

### 4.3 Contrat 3 (§ 7.4) — sémantique de `new_scene_cue`

Il s'agit d'acter la consigne et la limite de 48 caractères : `scene_changed` n'est vrai que si l'action quitte le
lieu, et `new_scene_cue` est un libellé de décor réutilisable. C'est le contrat implicite du Stage (MM-03), qui
associe le décor au cue par égalité exacte.

## 5. Écarts & dettes techniques

- **« Gestion des profils de configuration »** (libellé de MVP-02 en § 8.6) : seules les surcharges persistées du
  panneau existent. Il n'y a ni profils nommés enregistrables / rechargeables, ni export de la configuration dans
  l'archive (la matrice de la session y figure via `routing_config_json`).
- **Mode pur** : il supprime l'attente du Sidecar et l'audit, mais la narration d'un long contexte (≈ 9 800 tokens)
  prend toujours 8 à 10 s. Un « conversationnel ultra-rapide » plus franc demanderait aussi de réduire l'historique
  (Bloc 4) en mode pur.
- **Tours 40 et 41 du banc** : ralentissement passager (47 à 57 tok/s, premier événement à 14–17 s) sans aucune
  variation de VRAM, cause extérieure non attribuée. À surveiller.
- **Banc E2E hors CI** : il exige le matériel et les moteurs ; il n'est pas joué par la campagne normale.
- Dettes héritées de M4, toujours ouvertes :
  - Piper non branché (Kokoro seul) ;
  - apparence des personnages saisie par l'utilisateur ;
  - détourage heuristique ;
  - jobs de forge en mémoire ;
  - association exacte du décor au cue (désormais plus fiable grâce au § 3.4-2) ;
  - couverture des fonctions frontend à 79 % ;
  - pas de configuration ESLint ;
  - pas de README à la racine (le guide ci-dessous en tient lieu).
- Aucune vérification visuelle par navigateur automatisé (aucun outil disponible) : un passage manuel sur le panneau
  « Modules » et la modale « Campagnes » est recommandé.

## 6. Guide de démarrage (v1.0.0-MVP)

Prérequis : Windows 10/11 · GPU NVIDIA 16 Go · Python 3.11 · Node.js 20.

```bash
# 1. Dépendances
python -m venv .venv && .venv/Scripts/pip install -r requirements-dev.txt
cd frontend && npm install && cd ..

# 2. Modèles (dossier models/, non versionné)
#    models/gemma-4-26B-A4B-it-UD-IQ4_NL.gguf          (LLM, llama-server)
#    models/bge-m3-onnx/model.onnx (+ tokenizer.json)  (RAG, CPU)
#    models/tts/kokoro-v1.0.onnx + voices-v1.0.bin      (TTS, CPU)
#    tools/llama.cpp/b12032/llama-server.exe            (binaire CUDA, non versionné)
#    tools/ComfyUI/ + models/checkpoints/animagine-xl-3.1.safetensors (Asset Factory, facultatif)

# 3. Configuration
cp .env.example .env   # renseigner LLAMA_SERVER_EXE, LLAMA_MODEL_PATH, LLAMA_SERVER_AUTOSTART=true,
                       # LLAMA_SWA_FULL=false, FORGE_VRAM_THRESHOLD_GB=2.0, clés Cloud éventuelles

# 4. ComfyUI (facultatif : Pause & Forge)
cd tools/ComfyUI && ../../.venv/Scripts/python main.py --port 8188

# 5. Backend (démarre et possède llama-server ; adopte un llama-server déjà lancé sur le port)
.venv/Scripts/python -m uvicorn backend.main:app --port 8000

# 6. Frontend (proxy /api -> :8000)
cd frontend && npm run dev     # http://localhost:5173

# Tests
.venv/Scripts/python -m pytest --ignore=tests/e2e                    # campagne normale
E2E_REAL=1 .venv/Scripts/python -m pytest tests/e2e -s              # banc réel (≈ 20 min, ComfyUI requis)
cd frontend && npx vitest run
```

Dans l'interface :
- **colonne gauche** : sessions, DAG, entités, Hand-off et 💾 Campagnes ;
- **colonne centrale** : Stage, fil narratif, TTS et saisie (✨ Sublimer, Multi-Roll) ;
- **colonne droite** : X-Ray, avec les onglets Prompt, World State, Méta-Pins et Modules.

## 7. Après le MVP — point d'entrée du jalon M6 (v1.1+, backlog futur)

M6 n'est pas engagé :
- **EXT-01** (moteur SFX réactif) s'appuiera sur le type `sfx` déjà prévu par le parseur JSONL (`sfx_cue`) et sur
  bge-m3 CPU pour la recherche sémantique dans une banque locale ;
- **EXT-02** (forgeur d'entités multi-agents) réutilisera le Critic et la validation Pydantic du Hand-off.

Avant tout cela, je recommande :
- d'acter les amendements du § 4 ;
- de poser le tag `v1.0.0-MVP` après validation ;
- de faire un passage manuel dans l'UI réelle (panneau « Modules », « Campagnes », Stage après forge).
