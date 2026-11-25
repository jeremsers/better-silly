# SPRINT RUNDOWN — Jalon M4 · v0.5.0-rc

*Multimodalité : flux JSONL scénique, TTS CPU, Stage Visual Novel & Asset Factory « Pause & Forge »*

## 1. Résumé exécutif

Les quatre tickets de la Section 9.5 sont livrés dans l'ordre imposé (MM-01 → MM-02 → MM-03 → MM-04) et marqués
`[x] Terminé` dans `specs_v1.6.1.md`. **173 tests, 173 PASS, 0 FAIL, 0 SKIP** (111 pytest dont 7 contre des moteurs
réels, 62 Vitest) ; couverture 95 % backend, 95,65 % frontend (lignes). Les 8 tests de la DoD M4 sont verts.

Pour la première fois, tout le pipeline a tourné sur le matériel cible avec de vrais moteurs : gemma-4-26B sous
llama-server b12032, Kokoro-82M sur CPU, ComfyUI 0.45 avec animagine-xl-3.1. Ces essais ont révélé et fait corriger
huit problèmes que les simulations ne pouvaient pas voir (§ 3.5). Le plus important est une décision d'infrastructure :
**`--swa-full` sature la VRAM de la RTX 4070 Ti SUPER une fois le bureau Windows compté ; préremplissage ÷ 27,
génération ÷ 4**. La configuration conforme à l'enveloppe de la spec (sans `--swa-full`) est retenue sur mesures (§ 4.1).

| Ticket | Livrable | Preuve |
|---|---|---|
| MM-01 | Grammaire `narrative_jsonl.gbnf` + `LineBufferedJsonlParser` Python / TypeScript à parité (fixtures partagées) | 3 DoD + 3 tests llama-server réel + 16 cas de parité |
| MM-02 | Kokoro-82M ONNX 100 % CPU, voix par personnage, nettoyage du texte, rendu **à la demande** par segment, lecteur intégré | 2 DoD ; 1re lecture en 1,94 s au lieu de 15,1 s |
| MM-03 | `VisualNovelStage` / `CharacterSprite` : décor flouté, sprites base + tenue + expression, transitions, assombrissement, rebond synchronisé TTS, repli `neutre` | DoD Vitest + 3 tests Vitest + décor reporté par le Sidecar |
| MM-04 | `ProcessLifecycleManager`, `ComfyBridge`, `AssetForge`, `POST /system/pause-and-forge`, modale UI | 2 DoD (vrai sous-processus) + 7 forges réelles, cycle complet en ≈ 101 s |

## 2. Fichiers créés ou modifiés (depuis `v0.4.0-beta`)

```text
backend/
├── __init__.py                       version 0.5.0-rc
├── config.py                         + LLAMA_CHAT_TEMPLATE / ENABLE_THINKING, TTS_*, LLAMA_SERVER_EXE / MODEL_PATH /
│                                       AUTOSTART / SWA_FULL / EXTRA_ARGS / LOG / READY_TIMEOUT_S, COMFYUI_*, ASSETS_DIR,
│                                       FORGE_VRAM_THRESHOLD_GB / TIMEOUT_S / GPU_INDEX
├── main.py                           init TTS (désactivé proprement si modèle absent), ProcessLifecycleManager + AssetForge,
│                                       autostart / adoption de llama-server, arrêt propre, /health.llama_process
├── api/
│   ├── audio.py            (nouveau) MM-02 : politique tts_release / withheld côté serveur, plan de synthèse,
│   │                                   GET /audio/nodes/{id}/segments/{i}.wav rendu à la demande (verrou par segment)
│   ├── assets.py           (nouveau) MM-04 : /system/pause-and-forge (409/503/422/202), /system/forge[/{id}],
│   │                                   /system/forge-status, /assets/files/{path} (anti-traversée), /sessions/{id}/decors
│   ├── guards.py                     + forge_guard (409 FORGE_RUNNING)
│   └── turns.py                      tours et Multi-Roll refusés pendant une forge (LLM arrêté)
├── connectors/
│   ├── llama_cpp.py                  template de chat du modèle via /apply-template (mis en cache, repli brut, reset après
│   │                                   relance), enable_thinking=false, finish_reason depuis stop_type (b12032)
│   └── cloud_openai.py               directive JSONL alignée sur le schéma narratif
├── modules/
│   ├── critic.py                     CRITIC_MAX_TOKENS = 512 (verdicts longs jamais tronqués)
│   ├── sidecar.py                    + metadata.scene {cue, node_id} : dernier new_scene_cue reporté le long de la lignée
│   │                                   (succès, carry-over et échec)
│   └── world_updater.py              agenda_id qualifié accepté (entité:agenda, entité.agenda, entité/agenda)
├── multimodal/
│   ├── tag_parser.py                 clôtures Markdown tolérées, dédoublonnage des stage_cue redondants
│   ├── tts_engine.py       (nouveau) KokoroSynthesizer (session ONNX CPU injectée), VoiceMapper, clean_for_tts,
│   │                                   TtsEngine plan / render / cache WAV atomique
│   └── comfy_bridge.py     (nouveau) ProcessLifecycleManager, ComfyBridge, détourage / calques (CPU), AssetForge
└── orchestrator/
    ├── prompt_builder.py             NARRATIVE_JSONL_SCHEMA + consigne de concision (3 à 8 lignes)
    └── turn_pipeline.py              TurnLocks.busy_sessions(), busy_code("forge") = FORGE_RUNNING
config/routing_matrix.json            module_c_narrator.primary.gbnf_grammar = narrative_jsonl.gbnf
grammars/
├── narrative_jsonl.gbnf    (nouveau) 1 à 12 lignes JSONL (narration | dialogue | stage | sfx), émotions fermées
├── critic_verdict.gbnf               pass ⇒ violations [] ; fail ⇒ 1 à 5 violations catégorisées, bornes de longueur
├── json_merge_patch.gbnf             bornes de profondeur / longueur, aucun tableau
└── pacing_directive.gbnf             calm ⇒ false / false / null ; stagnant ⇒ directive bornée
frontend/
├── package.json                      version 0.5.0-rc
└── src/
    ├── api/{client,types}.ts         audio (plan, préchargement), forge, décors, assetUrl, SidecarMetadata.scene
    ├── store/sessionStore.ts         AudioState, autoNarrate, speakingCharacter(), assetsVersion / assetsChanged()
    ├── utils/tagParser.ts  (nouveau) portage TypeScript du parseur JSONL (parité testée sur fixtures communes)
    ├── utils/stage.ts      (nouveau) distribution de scène (enter / update / exit), résolution des calques, repli neutre
    ├── components/feed/
    │   ├── AudioPlayer.tsx (nouveau) lecteur de la colonne centrale, préchargement du segment suivant, lecture auto
    │   ├── FeedPanel.tsx             StagePanel au-dessus du fil
    │   └── MessageBubble.tsx         bouton 🔊 « Écouter »
    ├── components/stage/
    │   ├── VisualNovelStage.tsx (nouveau) décor flouté + sprites ; StagePanel relié au store ; decorFor()
    │   ├── CharacterSprite.tsx  (nouveau) calques base / tenue / expression, silhouette sans manifeste, transitions
    │   └── ForgeModal.tsx       (nouveau) Pause & Forge : cibles, expressions, tenues, décor, suivi des étapes
    ├── index.css                     keyframes sprite-enter / sprite-bounce (désactivées si prefers-reduced-motion)
    └── test/setup.ts                 lecture média simulée (jsdom)
tests/
├── fixtures/jsonl_cases.json (nouveau) cas de référence partagés pytest ↔ Vitest
├── test_tag_parser.py, test_tts.py, test_pause_and_forge.py, test_real_llama.py (nouveaux ou étendus)
├── conftest.py                       grammaires du dépôt, TTS désactivé par défaut, helpers Sidecar
└── test_router.py, test_sidecar.py, …  template de chat, décor reporté, agenda qualifié
requirements.txt                      + kokoro-onnx, psutil, pillow, scipy
.env.example                          + variables MM-02 / MM-04 documentées
tech_specs/specs_v1.6.1.md            MM-01 … MM-04 → [x] Terminé (+ amendements Gate M3 actés en début de jalon)
tech_specs/M4_v0.5.0-rc/              TEST_REPORT.md, SPRINT_RUNDOWN.md, forge_contact_sheet.jpg
```

## 3. Choix techniques & invariants

### 3.1 MM-01 — Flux JSONL scénique

- Le Narrateur local est contraint par `narrative_jsonl.gbnf`. Chaque ligne est un objet complet : `narration`,
  `dialogue {char, emotion?, text}`, `stage {char, action?, emotion?, outfit?, pos?}` ou `sfx {cue, vol?}`.
  Les émotions forment l'énum fermé de la matrice d'expressions (`neutre`, `méfiant`, `agacé`, `amusé`, `surpris`,
  `tendu`, `hostile`) : ce que le LLM peut demander, le Stage sait l'afficher.
- `LineBufferedJsonlParser` reste avant le SSE (invariant) : il tamponne jusqu'au `\n`, tolère CRLF, prose parasite,
  clôtures Markdown, objets multiples et lignes tronquées (comptées dans `malformed`), et ignore les `stage_cue`
  identiques au précédent pour le même personnage. Le portage TypeScript est testé à parité sur les mêmes fixtures,
  découpées de cinq façons (caractère, blocs de 7 et 64, tokens aléatoires, flux entier).
- llama.cpp n'accepte une règle GBNF sur plusieurs lignes que si son corps est entre parenthèses : les quatre
  grammaires ont été corrigées, et leur compilation est prouvée par un test réel.
- Le prompt est encadré par le template de chat du modèle (`/apply-template`, une seule fois puis mis en cache, repli
  sur le prompt brut, `reset_template()` après relance). `enable_thinking=false` évite les canaux de « réflexion »
  non grammaticaux.

### 3.2 MM-02 — TTS local CPU

- Kokoro-82M via `kokoro-onnx` : la session `onnxruntime` est créée par nous avec `CPUExecutionProvider` seul et
  injectée (`Kokoro.from_session`). On obtient ainsi 0 Mo de VRAM par construction, vérifié par NVML dans la DoD.
  Sortie : WAV 24 kHz mono, cache disque à clé = hash(texte nettoyé, voix, vitesse, langue), écriture atomique.
- `VoiceMapper` : `invariants.voice` (chaîne ou `{id, speed}`) est prioritaire ; à défaut, une voix unique est
  attribuée par ordre de création depuis un pool de 12 voix (attribution stable d'une partie à l'autre). La narration
  et les personnages hors distribution prennent la voix du narrateur (`ff_siwis`). Une voix invalide repasse en
  attribution automatique.
- La consommation de `tts_release` est stricte, des deux côtés. Côté serveur, 409 `TTS_WITHHELD` si le Critic a retenu
  le TTS ou si la variante de Multi-Roll a été rejetée. Côté UI, la lecture automatique n'a lieu qu'après
  `turn_committed` avec `tts === "released"`.
- **Rendu à la demande** (refonte après mesure réelle) : `POST /synthesize` renvoie le plan complet et ne synthétise
  que le premier segment ; chaque segment suivant est rendu à son `GET`, préchargé par le lecteur pendant la lecture
  du courant. Un verrou par segment évite les doubles rendus.

### 3.3 MM-03 — Stage Visual Novel

- **Distribution de scène** (`castFromLineage`) : réduction des `stage_cue` de la lignée (racine → nœud actif), puis
  des événements du tour en cours. Un `update` sur un personnage absent vaut entrée. Une position n'accueille qu'un
  personnage : l'occupant cède sa place. Une sortie (`exit`) du dernier tour reste visible le temps de la transition,
  puis disparaît au tour suivant.
- **Calques** : `base` (buste détouré) + `outfits[tenue]` (calque du corps) + `expressions[émotion]` (calque de la
  tête). Si l'expression est absente du manifeste ou si son image ne charge pas, le sprite bascule sur `neutre`, puis
  sur la première expression disponible. Sans manifeste, une silhouette avec l'initiale du personnage s'affiche.
- **Interlocuteur actif** : la voix TTS en cours (`speakingCharacter`) a priorité ; à défaut, c'est le dernier
  dialogue du tour en streaming. Les autres sprites sont assombris (`brightness-50 saturate-50`). Pendant la narration,
  personne n'est assombri. Le rebond vertical (`sprite-bounce`) suit strictement la lecture TTS.
- **Décor** : le Sidecar reporte `metadata.scene = {cue, node_id}` de nœud en nœud (y compris en carry-over et en
  échec, puisque l'état T-1 est cloné). Le Stage résout le cue dans le registre des décors générés (correspondance
  exacte, insensible à la casse) et le floute en CSS. Tant que le Sidecar écrit, le décor précédent reste affiché.

### 3.4 MM-04 — Asset Factory & Pause & Forge

- **Garde d'entrée** (avant tout arrêt) :
  - 409 `SIDECAR_PENDING` si *un* nœud est `pending`, toutes sessions confondues (un Sidecar en cours perdrait son LLM) ;
  - 409 `FORGE_RUNNING` / `SIDECAR_RUNNING` / `TURN_IN_PROGRESS` si une session est occupée ;
  - 422 `APPEARANCE_REQUIRED` s'il manque la description visuelle ;
  - 503 `COMFYUI_UNAVAILABLE` si ComfyUI est injoignable — **le LLM n'est alors jamais arrêté**, le récit continue ;
  - 503 `LLAMA_RELAUNCH_UNCONFIGURED` si la relance n'est pas configurée.
- **Job asynchrone** (202) : le verrou de la session est tenu pendant toute la forge, et tout nouveau tour est refusé
  (409 `FORGE_RUNNING`). Étapes :
  1. `stop_llm` ;
  2. `wait_vram` ;
  3. `character:*` puis `decor:*` ;
  4. `comfy_free` et `relaunch_llm`, exécutés **toujours**, même en cas d'échec.

  Le statut final n'est publié qu'après la relance (correctif de l'essai réel n° 1).
- **Arrêt** : `TerminateProcess` sous Windows, `SIGTERM` sous POSIX, puis
  `await asyncio.wait_for(proc.wait(), timeout=5.0)` et `proc.kill()` en secours. L'arbre de processus est traité
  (lanceurs comme le `python.exe` de venv). Un llama-server lancé hors du backend est **adopté** : retrouvé par son
  port d'écoute (psutil), arrêté, puis relancé par le backend, qui en devient propriétaire. Repli `Popen` si la boucle
  d'événements ne gère pas les sous-processus.
- **VRAM** : polling pynvml toutes les 100 ms, au plus 3 s, jusqu'à passer sous le seuil (§ 4.2).
- **Génération** : graine verrouillée par entité (hash de son id).
  - Buste txt2img 832×1216 sur fond chroma vert.
  - Expressions : inpainting masqué de la **tête** à partir du buste (`SetLatentNoiseMask`, denoise 0,6).
  - Tenues : inpainting du **corps** (denoise 0,85).
  - Décors : txt2img 1216×832.

  Les calques sont recadrés à l'identique et superposables : `layer_from` = pixels générés × région × silhouette.
  On obtient un vrai paper-doll sans IP-Adapter, et les raccords au cou sont invisibles sur les sept expressions.
- **Détourage CPU** (Pillow + SciPy), mis au point sur les sorties réelles :
  - couleur de fond = mode quantifié du bord, robuste aux cheveux qui touchent le cadre ;
  - fond vert saturé : retiré globalement, ses ombres rattachées depuis tous les bords ;
  - fond terne : amorce par le haut et la moitié haute des côtés, pour protéger les vêtements clairs coupés par le bas
    du cadre ;
  - enclaves de fond quasi pur entre les mèches, fermeture morphologique bornée, suppression des îlots ;
  - liseré à opacité douce et couleur décontaminée.
- **Stockage** : `data/assets/{session}/{entité}/base.png | expr_*.png | outfit_*.png` et
  `data/assets/{session}/decors/*.png` + `index.json`. Les URL sont versionnées `?v={job_id}`, cache immuable.
  Le manifeste est écrit sur l'entité (`entities.sprite_manifest_json`).

### 3.5 Correctifs révélés par les essais réels

| # | Symptôme réel | Correctif |
|---|---|---|
| 1 | Grammaires refusées par llama.cpp (« expecting name ») | Corps multi-lignes entre parenthèses |
| 2 | Verdict du Critic tronqué, `pass: true` avec violations | Alternatives pass / fail dans la grammaire, bornes de longueur, 512 tokens |
| 3 | Narrateur bavard (11 s), `stage` répétés en boucle | Consigne de concision, `line{1,12}`, dédoublonnage des `stage_cue` |
| 4 | `finish_reason` absent avec b12032 | Lecture de `stop_type` (limit / eos / word) |
| 5 | `agenda_id` qualifié (`julien:vendre_cle`) rejeté | `_resolve_agenda` |
| 6 | 15 s d'attente avant la première lecture TTS | Rendu à la demande + préchargement (1,94 s) |
| 7 | Forge marquée terminée avant la relance du LLM (409 au tour suivant) | Statut final publié après `relaunch_llm` + test de non-régression |
| 8 | Détourage : taches entre mèches, chemise blanche rognée, franges vertes | Chroma-key + détourage adaptatif (§ 3.4) |

## 4. Décisions à arbitrer en Gate M4 (amendements proposés)

> **Arbitrage (Gate Review M4 validée, 2026-11-15).** Les trois propositions ci-dessous sont actées dans
> `specs_v1.6.1.md` (§ 1.3, § 3.3, § 7.1, § 7.2, § 7.4, MM-04) : `--swa-full` exclu par défaut, seuil
> `FORGE_VRAM_THRESHOLD_GB = 2.0` Gio (défaut du code et de `.env.example` alignés), statut final publié après le
> healthcheck HTTP 200 du llama-server relancé, verrou global `409 FORGE_RUNNING`, contrats `sprite_manifest_json`,
> `metadata.scene` et endpoints assets / audio / forge.

### 4.1 `--swa-full` : **à exclure** (recommandation ferme)

| Configuration llama-server | VRAM totale (bureau compris) | Préremplissage | Génération | Tour complet |
|---|---|---|---|---|
| `--swa-full` | 15,9 / 16,4 Gio (saturée) | ≈ 160 tok/s | 18 – 29 tok/s | 51 – 93 s |
| défaut (spec) | ≈ 15,1 Gio, dont llama-server ≈ 13,7 Gio | **4 200 – 4 500 tok/s** | **≈ 105 tok/s** | **5,5 – 9,7 s** |

`--swa-full` garantit une réutilisation quasi totale du cache de préfixe sur l'attention glissante de Gemma, mais ajoute
≈ 0,8 Gio. Avec le bureau (1,15 – 1,50 Gio), la carte déborde dans la mémoire partagée de Windows. Le gain de cache
mesuré plus tôt avec cette option l'avait été sur un GPU en débordement. Sans elle, la réutilisation est partielle
(≈ 40 %), mais un préremplissage complet de 1 700 tokens ne coûte que 0,38 s. `LLAMA_SWA_FULL=false` est le défaut ;
l'option reste disponible pour une carte de plus de 16 Go. `test_real_prefix_cache_reuse` vérifie désormais une
réutilisation non nulle.

### 4.2 Seuil VRAM du Pause & Forge (§ MM-04 : « < 1,5 Go »)

- Le seuil « 1,5 Go » est **lu en Gio**, l'unité qu'affiche Windows en français. En octets SI, l'essai 1 échouait
  pour 6 Mo.
- Le plancher réel de cette machine, llama arrêté, varie de **1,15 à 1,50 Gio** (bureau, navigateurs, contexte CUDA de
  ComfyUI). Avec 1,5 Gio, l'essai 4 a été bloqué à 1,501 Gio. La garde s'est comportée correctement : aucune
  génération, `/free`, relance du LLM.
- **Proposition d'amendement** : seuil par défaut à **2,0 Gio**, ou critère relatif (« VRAM libérée ≥ empreinte du
  LLM »). En attendant, le défaut reste 1,5 comme dans la spec, et le `.env` local est à `FORGE_VRAM_THRESHOLD_GB=2.0`.

### 4.3 Contrats à inscrire dans la spec

- **§ 7.2 / 7.4 — `sprite_manifest_json`** :

  ```json
  {
    "base": "/assets/files/{session}/{entity}/base.png?v={job}",
    "expressions": {"neutre": "…", "méfiant": "…"},
    "outfits": {"manteau": "…"},
    "default_outfit": "manteau",
    "seed": 123,
    "appearance": "…",
    "generator": {"checkpoint": "…", "job_id": "…"}
  }
  ```

  Les URL sont relatives à l'API.
- **§ 7.2 — `node_states.sidecar_metadata_json.scene`** : `{cue, node_id}`, décor courant reporté le long de la
  lignée.
- **§ 6 / API** :
  - `POST /system/pause-and-forge` (202 + job ; 409 / 422 / 503) ;
  - `GET /system/forge[/{job_id}]`, `GET /system/forge-status` ;
  - `GET /assets/files/{path}`, `GET /sessions/{id}/decors` ;
  - `POST /audio/nodes/{id}/synthesize`, `GET /audio/nodes/{id}/segments/{i}.wav`, `GET /audio/voices`.
- **§ 3.3 / connecteur local** : prompt encadré par le template de chat du modèle (`/apply-template`),
  `enable_thinking=false`.
- **Invariant ajouté** : pendant une forge, tours et Multi-Roll sont refusés (409 `FORGE_RUNNING`) sur toutes les
  sessions, puisque le LLM est arrêté.

## 5. Écarts & dettes techniques

1. **Piper non implémenté** : seul Kokoro-82M est branché (derrière le protocole `SpeechSynthesizer`, Piper s'ajoute
   sans toucher au reste). Kokoro couvre le français (`ff_siwis`) et 54 voix.
2. **Description visuelle fournie par l'utilisateur** (`appearance` ou `invariants.appearance`, tags anglais
   recommandés). Il n'y a pas de traduction automatique FR → tags, car le LLM est précisément arrêté pendant la forge.
   Piste : préparer les prompts avec le LLM *avant* l'arrêt.
3. **Détourage heuristique** : de petites poches vert pâle peuvent subsister dans les coins bas, entre bras et cadre
   (masquées par l'ancrage bas du Stage). Piste : nœud ComfyUI `RemoveBackground` (BiRefNet) quand un modèle de
   détourage est installé.
4. **Paper-doll à frontière fixe** : tête = 42 % supérieurs de la silhouette. Une tenue plus étroite que la base laisse
   voir la base aux bords ; il n'y a ni IP-Adapter, ni pose variable.
5. **Jobs de forge en mémoire** : perdus au redémarrage du backend (les assets écrits restent sur disque). Une seule
   forge à la fois.
6. **Décor = correspondance exacte du `new_scene_cue`** : un cue reformulé par le World Updater ne retrouve pas le
   décor. Piste : correspondance sémantique via bge-m3.
7. **Contrôle visuel du Stage** : la planche contact compose les calques réels comme `CharacterSprite`, mais aucun
   outil d'automatisation de navigateur n'était disponible pour une capture de l'UI en conditions réelles. **Une
   vérification visuelle manuelle est recommandée à la gate** (`npm run dev`, session « Forge — essai réel »).
8. **Mémoire système** : llama-server occupe ≈ 17 Go de working set (mmap du GGUF) ; il restait ≈ 1,4 Go de RAM libre
   pendant les essais.
9. Couverture des fonctions frontend : 78 % (gestionnaires d'UI non exercés) ; pas de configuration ESLint dans le
   dépôt.
10. Dettes M3 toujours ouvertes : voir `tech_specs/M3_v0.4.0-beta/SPRINT_RUNDOWN.md` § 4.

## 6. Prérequis & point d'entrée du jalon M5 (v1.0.0-MVP)

- **Prérequis** : arbitrages § 4.1 et § 4.2, inscription des contrats § 4.3, puis commit + tag `v0.5.0-rc`.
- **Environnement local** :
  - `.env` avec `LLAMA_SERVER_EXE=tools/llama.cpp/b12032/llama-server.exe`,
    `LLAMA_MODEL_PATH=models/gemma-4-26B-A4B-it-UD-IQ4_NL.gguf`, `LLAMA_SWA_FULL=false`,
    `FORGE_VRAM_THRESHOLD_GB=2.0` ;
  - ComfyUI sur `:8188` avec `animagine-xl-3.1.safetensors` ;
  - modèles Kokoro dans `models/tts/`.
- **Entrée M5** :
  - **MVP-01**, panneau de contrôle modulaire global : les bascules s'appuieront sur la matrice de routage et sur les
    nouveaux modules (`module_f_tts`, Stage, forge) ;
  - **MVP-02**, export / import de campagne : le dossier `data/assets/{session}/` et les manifestes d'entités sont
    désormais à inclure dans l'archive.
