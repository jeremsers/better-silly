# SPRINT RUNDOWN — Jalon M9 · v1.4.0-extensions

*Assainissement M8, bruitages réactifs, forgeur d'entités interne, Visual Novel plein écran — CLN-01, EXT-01, EXT-02,
UI-01 (M9)*

## 1. Résumé

M9 solde la dette visible de M8, ajoute deux extensions et refond l'écran de jeu :

- **Assainissement (CLN-01).** Un locuteur désigné par l'identifiant de son entité (ou un préfixe d'au moins
  8 caractères) devient son nom partout : flux SSE, texte stocké en SQLite, fil, choix de la voix TTS. Le joueur et
  le narrateur ne sont plus jamais témoins. L'article de tête ne dédouble plus un personnage. Un PNJ localisé ailleurs
  que le décor courant sort des témoins actifs. La barre BGM gagne un sélecteur `[Auto]` / `[Manuel]` persistant.
- **Bruitages réactifs (EXT-01).** Les indications `sfx` du Narrateur sont résolues sur CPU (bge-m3 et couverture
  lexicale) vers une banque de 8 bruitages, joués par un canal WebAudio polyphonique, procédural à défaut de fichier,
  indépendant du ducking BGM. Le module `module_f_sfx` se coupe à chaud et en mode pur.
- **Forgeur interne (EXT-02).** Un pitch suffit : l'Architecte (llama-server, slot 0, grammaire dédiée) propose monde,
  PNJ, agendas et scène d'ouverture ; le Critic de forge valide (pas de tableau, agendas présents, clés normalisées)
  avec une réparation au plus. Le pack est éditable avant injection, appliquée en un seul nœud `state_override`.
- **Visual Novel plein écran (UI-01 M9).** Le thème par défaut `jrpg-vn` occupe tout l'écran : scène 100vw × 100vh,
  boîte de dialogue paginée à badge locuteur, dock (Log, Arbre, Entités, Forge, Campagnes, X-Ray, Audio, Mode),
  modales et tiroirs vitrés. Le mode « Flemme » propose à chaque tour 4 choix sur les axes raison, empathie, audace et
  détour (World Updater, repli déterministe sinon). `classic` garde le layout 3 colonnes.

Le processus backend n'a détenu aucune mémoire GPU pendant l'essai réel. La forge réutilise le modèle déjà chargé.

## 2. Arborescence des changements

```text
backend/
├── __init__.py                     version 1.4.0-extensions
├── config.py                       sfx_dir, sfx_min_score, sfx_cooldown_s ; ModuleSpec module_f_sfx (optionnel)
├── database.py                     create_and_introduce_entities : entités + nœud state_override en une transaction
├── main.py                         app.state.sfx (SfxEngine), app.state.entity_forger
├── api/
│   ├── audio.py                    GET /audio/sfx/catalog, GET /audio/sfx/files/{filename} (anti-traversée)
│   ├── entities.py                 POST /entities/forge (aperçu, réparation, application atomique, 409 si pending)
│   └── nodes.py                    GET /nodes/{id} : champ choices
├── models/contracts.py             ForgeRequest, ForgedAgenda, ForgedNpc, ForgePackage ; AXES, SuggestedChoice,
│                                   clean_choices, WorldUpdate.suggested_choices (Contrat 3, optionnel)
├── memory/witnesses.py             PLAYER_ALIASES, resolve_speaker_name, article de tête retiré, recoupement de lieu
├── modules/
│   ├── choices.py           (new)  modèles par axe, fallback_choices, complete_choices, node_choices
│   ├── entity_forger.py     (new)  normalize_key, criticize, to_entity_creates, prompts Architecte / réparation,
│   │                               EntityForger.forge, ForgeError
│   ├── sidecar.py                  sidecar_metadata.choices (choix LLM complétés par axe)
│   └── world_updater.py            UPDATER_MAX_TOKENS 768 → 1280 (4 choix ≈ 250 tokens)
├── multimodal/
│   ├── sfx_engine.py        (new)  manifeste auto-généré, SfxEngine.resolve_cue (score, seuil, LRU, cooldown)
│   └── tts_engine.py               VoiceMapper : locuteur par identifiant ou préfixe
└── orchestrator/
    ├── prompt_builder.py           lieux et décor passés à active_witnesses ; consigne suggested_choices
    └── turn_pipeline.py            resolve_speakers, sfx_event (SSE sfx), _choices_event (SSE choices)
config/routing_matrix.json          module_f_sfx
grammars/
├── entity_forge.gbnf        (new)  pack de forge, états sans tableau ; règle char identique aux grammaires validées
└── json_merge_patch.gbnf           suggested_choices : 0 à 4 objets {axis, label, text}
frontend/
├── index.html                      anti-FOUC : jrpg-vn / layout vn par défaut
├── src/
│   ├── App.tsx                     VnViewport (layout vn) ou Layout3Col (classic)
│   ├── api/                        client : sessionBgm, forgeEntities ; types : BGM, forge, choix, SSE sfx / choices
│   ├── store/sessionStore.ts       lowInput (persistant), draftRequest, SSE sfx / choices, thème appliqué au reset
│   ├── themes/registry.ts          DEFAULT_THEME = "jrpg-vn", defaultTheme(), setDefaultTheme()
│   ├── utils/
│   │   ├── sfxPlayer.ts     (new)  4 voix, fichiers ou synthèse procédurale, volume / muet, hors ducking
│   │   └── tagParser.ts            resolveSpeakerName
│   ├── components/
│   │   ├── vn/              (new)  VnViewport, VnDialogBox, ChoiceOverlay, LogView, VnOverlays
│   │   ├── entities/               EntityForgePanel (new) ; PromptPackageModal : onglets Forge (défaut) / Hand-off
│   │   ├── feed/                   BgmBar (sélecteur), SfxControls (new), InputBar (variante vn, mode Flemme),
│   │   │                           MessageBubble / FeedPanel (noms résolus)
│   │   └── stage/VisualNovelStage.tsx  prop fullscreen
│   └── styles/vn.css        (new)  plein écran, boîte de dialogue, dock, cartes de choix, verre dépoli
├── e2e/
│   ├── vn_fullscreen.spec.ts (new) plein écran, mode Flemme, modales et tiroirs (+ captures)
│   ├── real/vn.real.spec.ts  (new) session réelle
│   ├── fixtures/app.ts             options classicLayout / layoutPin
│   └── servers/mock_engines.py     suggested_choices, indication sfx
tests/
├── test_cln01_cleanup.py    (new)  6 tests
├── test_ext01_sfx.py        (new)  8 exécutions
├── test_ext02_entity_forger.py (new) 7 tests
├── test_ui01_choices.py     (new)  5 tests
├── e2e/real_extensions_run.py (new) essai réel (forge, 3 tours, sondage SFX, VRAM, Playwright réel)
└── cog_support.py, conftest.py     file de forges scriptées, SFX_DIR
README.md                           forge, bruitages, BGM manuel, VN plein écran, mode Flemme, thèmes
```

## 3. Mise en œuvre des invariants

| Invariant | Mécanisme |
| --- | --- |
| 0 Mo de VRAM | `SfxEngine` réutilise l'embedder bge-m3 partagé (`CPUExecutionProvider`) ; choix de repli, résolution des noms et Critic de forge en pur Python ; la forge passe par llama-server déjà chargé. Mesure réelle : 0,0 Mio dédiés au backend. |
| DAG immuable | La forge appliquée crée un unique nœud `state_override` enfant (entités et état dans la même transaction) ; aucun nœud existant n'est modifié ; refus 409 `SIDECAR_PENDING` avant tout appel LLM. Les choix sont écrits dans `sidecar_metadata` au commit du Sidecar, comme les autres métadonnées. |
| RFC 7396 | `entity_forge.gbnf` : `state-value` n'admet aucun tableau ; `criticize` rejette tout tableau sous `initial_state` par sa clé exacte (`entities.0.initial_state.inventaire`) et déclenche une réparation. |
| Isolation M8 | Les filtres ne font que retirer des témoins (alias joueur, lieu en désaccord) ou fusionner des variantes d'un même nom ; la règle de visibilité M8 (`matches`) est inchangée. |
| Rétrocompatibilité | `suggested_choices` optionnel dans le Contrat 3 ; `EntityCreate` (Contrat 4) inchangé, la forge s'y convertit ; layout `classic` conservé ; nouveaux événements SSE ignorés par les anciens clients. |

## 4. Paramètres retenus

| Paramètre | Valeur | Origine |
| --- | --- | --- |
| Score SFX | 0,7 × cosinus + 0,3 × couverture de l'indication | spec (« hybride ») + interprétation |
| Seuil SFX | 0,55 | spec |
| Cooldown SFX | 3 s par session et par bruitage | spec |
| Cache LRU des requêtes SFX | 256 entrées ; 0,19 à 0,29 ms à chaud (réel) | spec (< 0,5 ms) |
| `SFX_FILLERS` | bruit, son, lointain, sourd, ambiance… exclus de la couverture | essais réels |
| Polyphonie | 4 voix, la plus ancienne coupée au-delà | spec |
| Forge | 1 à 5 PNJ (2 par défaut), 1 réparation, 2 048 tokens, slot 0, température 0,7 (`module_a_forge`) | spec + borne |
| Choix | 4 axes ; label ≤ 40 caractères, texte ≤ 140 ; axes manquants complétés par le repli | spec + borne |
| World Updater | `UPDATER_MAX_TOKENS` 768 → 1 280 | mesure (4 choix ≈ 250 tokens) |
| Préfixe d'identifiant résolu | ≥ 8 caractères, non ambigu | interprétation |
| Persistance UI | `better-silly.low-input`, `better-silly.bgm.mode`, `better-silly.bgm.manual-track` (localStorage) | interprétation |

## 5. Dette technique

1. **SFX ambigus.** « bruit de bottes militaires sur le bois » n'est pas résolu (pas ou bois). Piste : un bruitage
   `footsteps_wood`, ou des fichiers de banque aux tags plus riches.
2. **SSE `choices` conditionnel.** Émis seulement si les choix sont connus avant la fin du flux ; sinon lus au commit.
   Piste : un événement tardif sur le canal de polling du Sidecar.
3. **Recoupement de lieu.** Il fait confiance à `location` du World State : un lieu périmé écarte à tort un PNJ en
   scène. Piste : ne recouper que si la `location` a été mise à jour dans les N derniers tours.
4. **Témoin `*`.** gemma-4 ajoute parfois le marqueur public aux témoins. À filtrer côté Sidecar si `*` doit rester
   réservé aux souvenirs antérieurs à M8.
5. **Tests épinglés sur `classic`.** Vitest (`setDefaultTheme`) et Playwright (`classicLayout`) épinglent le layout
   historique ; un nouveau test VN doit le désactiver explicitement.
6. **Backend E2E.** `HISTORY_MAX_TURNS=2` reste global au backend Playwright (hérité de M8).
7. **Identifiant UI-01 homonyme** du ticket M1 ; à renommer pour des identifiants uniques.

## 6. Point d'entrée du jalon suivant

- Backlog M10 : à définir par le prochain ordre de sprint (aucun ticket ouvert au § 8 après M9).
- Candidats issus de M9 : points 1 à 4 de la dette (bruitages ambigus, `choices` tardifs, fraîcheur du lieu,
  témoin `*`).
- Outils : `tests/e2e/real_extensions_run.py` rejoue l'essai réel (forge, 3 tours, sondage SFX, VRAM, captures) ;
  `CogLlama.forges` (`tests/cog_support.py`) scripte l'Architecte pour tout nouveau test de forge.
