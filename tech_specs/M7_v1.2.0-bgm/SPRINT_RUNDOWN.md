# SPRINT RUNDOWN — Jalon M7 · v1.2.0-bgm

*Moteur BGM adaptatif & forge musicale : résolution sémantique CPU, événements `bgm_cue`, lecteur WebAudio avec
crossfade et auto-ducking, boucles ACE-Step forgées pendant Pause & Forge, portabilité dans l'archive de campagne*

## 1. Résumé exécutif

**Préalables.** M6 a été commité (`5440afd`) et tagué `v1.1.0-themes`. Le document de sprint `specs_bgm_v1.2.0.md`
a été fusionné dans `specs_v1.6.1.md` (§ 5.5, § 8.8, § 9.8), puis archivé ici. Le backlog EXT passe en M8 (v1.3+).

**Réconciliation.** Là où le document de sprint et l'ordre de sprint divergeaient, l'ordre l'a emporté :
- découpage des tickets ;
- chemins `bgm/global/` ;
- ducking à 35 % (300 / 600 ms) ;
- `bgmPlayer.ts` et `BgmBar.tsx` ;
- noms des tests.

La validation Playwright a été ajoutée en 5e ticket (BGM-05), sur arbitrage. ACE-Step v1 3.5B (7,7 Go) a été
téléchargé, sur arbitrage, pour valider la forge réelle.

Les 5 tickets sont livrés dans l'ordre et cochés `[x] Terminé`. **217 tests, 217 PASS, 0 FAIL, 0 SKIP** :
- 129 pytest, dont 3 sur le vrai llama-server et le DoD BGM-01 sur le vrai bge-m3 ;
- 78 Vitest ;
- 10 Playwright dans Chromium.

Couverture : 95 % backend ; 95,6 % des lignes frontend (81,8 % des fonctions, en hausse).

**Essai réel.**
- **Forge :** ACE-Step produit une boucle de 29 s en 9 à 11 s ; le cycle complet de forge prend 25 à 28 s.
- **Tour 1 :** gemma-4 pose la scène, et `bgm_cue` choisit la piste forgée (similarité bge-m3 de 0,80).
- **Tour 2 :** même scène, la piste est conservée par hystérésis.
- Cet essai a révélé un défaut de conception, corrigé : aucune première scène n'était jamais établie (§ 3.6).

| Ticket | Livrable | Preuve |
|---|---|---|
| BGM-01 | `BgmEngine` : bibliothèques globale et de session, embeddings bge-m3 CPU mis en cache, score `0,75 × cos + 0,25 × tension`, seuil, hystérésis ; `GET /sessions/{id}/bgm`, `GET /assets/bgm/{path}` | 2 DoD (dont bge-m3 réel + NVML) + 2 complémentaires |
| BGM-02 | Résolution persistée par le Sidecar, `bgm_cue` après `turn_committed`, `GET /nodes/{id}.bgm` (Quick-Load), report par fork / override, `module_f_bgm` (toggle à chaud, mode pur), `tension_score` du Directeur de Tension | 2 DoD |
| BGM-03 | `bgmPlayer.ts` (double canal `AudioBufferSourceNode`, crossfade 2,5 s, boucle sans coupure, ducking 35 %, autoplay) ; `BgmBar.tsx` ; tour finalisé dès `turn_committed` | 2 DoD Vitest + 1 complémentaire ; WebAudio réel dans Chromium |
| BGM-04 | Forge ACE-Step (`/object_info`, graphe audio, boucle continue, OGG Vorbis CPU, index de session), repli gracieux, section musique de `ForgeModal`, `bgm/` dans l'archive de campagne | 2 DoD + 2 Vitest UI ; forge réelle sur ACE-Step |
| BGM-05 | `e2e/bgm.spec.ts` : `bgm_cue`, lecture, ducking, Quick-Load, thèmes, forge via modale ; 5 captures | 3 scénarios verts ; 7 scénarios existants verts |

## 2. Fichiers créés ou modifiés (depuis `v1.1.0-themes`)

```text
backend/
├── multimodal/bgm_engine.py (nouveau) BgmEngine, BgmTrackMetadata, résolution, hystérésis, index de session
├── multimodal/comfy_bridge.py         audio_checkpoint(s) (/object_info), text_to_music (graphe ACE-Step), run(output=…),
│                                        loop_to_ogg (fondu queue -> tête, Vorbis par blocs), BgmJob, étape bgm:<cue>
├── api/audio.py                       GET /sessions/{id}/bgm, GET /assets/bgm/{path}, node_bgm (Quick-Load)
├── api/assets.py                      payload `bgm`, BGM_DISABLED / AUDIO_MODEL_UNAVAILABLE, forge-status.audio_checkpoint,
│                                        /assets/files sert aussi l'audio
├── api/nodes.py                       GET /nodes/{id} -> bgm
├── modules/sidecar.py                 resolve_bgm (après scène + tension), task_for, décor courant transmis au World Updater
├── modules/world_updater.py           directive « décor courant / établir la scène » (correctif de l'essai réel)
├── modules/pacing_controller.py       tension_score dans les métriques
├── orchestrator/turn_pipeline.py      bgm_cue après libération du verrou (attente bornée du Sidecar), carried_scene + bgm
├── config.py                          module_f_bgm (catalogue), BGM_MIN_SIMILARITY, BGM_HYSTERESIS, BGM_CUE_WAIT_S,
│                                        COMFYUI_AUDIO_CHECKPOINT
└── main.py                            BgmEngine sur l'instance bge-m3 du RAG, branché au Sidecar et à la forge
config/routing_matrix.json             + module_f_bgm (local_cpu_onnx, bge-m3)
requirements.txt                       + soundfile (encodage OGG Vorbis)
frontend/src/
├── utils/bgmPlayer.ts       (nouveau) lecteur WebAudio double canal, ducking, autoplay, instance partagée
├── components/feed/BgmBar.tsx (nouveau) barre BGM (lecture / pause, titre, volume, auto-ducking)
├── components/feed/FeedPanel.tsx      barre BGM sous le lecteur TTS
├── components/stage/ForgeModal.tsx    section « Musique d'ambiance (BGM) »
├── store/sessionStore.ts              bgm (bgm_cue + Quick-Load), finalisation du tour dès turn_committed
└── api/types.ts                       BgmCue, NodeDetail.bgm, ForgeRequest.bgm, ForgeStatus.audio_checkpoint
frontend/e2e/bgm.spec.ts     (nouveau) BGM-05 ; e2e/fixtures/audio.ts (WAV procéduraux) ;
frontend/e2e/servers/                  faux ComfyUI audio, cycle de vie neutre, bge-m3 réel côté backend de test
tests/test_bgm.py, tests/test_bgm_forge.py (nouveaux) ; tests/e2e/real_bgm_run.py (essai réel)
tech_specs/M7_v1.2.0-bgm/              spec archivée, TEST_REPORT, SPRINT_RUNDOWN, real_bgm_results.json, ace_step_forged_loop.ogg
tech_specs/v1.2.0-bgm_ui_audit/        01–04 barre BGM (classic / jrpg-vn × sombre / clair), 05 forge musicale
```

## 3. Choix techniques & invariants

### 3.1 Résolution zéro VRAM

`BgmEngine` réutilise l'instance bge-m3 ONNX CPU du RAG : aucune nouvelle session ONNX, aucun contexte GPU, ce que
NVML vérifie dans le DoD. Les embeddings des pistes sont mis en cache par piste et invalidés quand un manifeste
change. Une résolution ne coûte donc que l'embedding de la requête, environ 45 ms sur CPU.

**Étalonnage bge-m3** (requêtes françaises, tags anglais) :
- correspondances pertinentes : 0,58 à 0,75 ;
- textes sans rapport : 0,45 à 0,58.

Le seuil par défaut `BGM_MIN_SIMILARITY = 0,50` écarte les bibliothèques hors sujet ; c'est le classement, complété
par l'alignement de tension, qui choisit. Sans scène établie, le moteur reste silencieux.

### 3.2 `bgm_cue` sans pénaliser l'interface

La scène et la tension ne sont connues qu'après le Sidecar. Une fois le verrou de session libéré, le `TurnPipeline`
attend le Sidecar du nœud (attente bornée par `BGM_CUE_WAIT_S`) puis émet `bgm_cue` si la piste change.

Le frontend termine le tour dès `turn_committed` : saisie, TTS et navigation ne sont pas retardés. Si bge-m3 est
absent ou le module coupé, le flux se ferme aussitôt.

La résolution est persistée dans `sidecar_metadata.bgm` et reportée par le carry-over, le fork et l'override, comme la
scène. `GET /nodes/{id}` la renvoie, ou la calcule à la volée pour les anciens nœuds : c'est ce qui synchronise la
musique en Quick-Load.

### 3.3 Hystérésis

La piste du parent est gardée si la scène et le palier de tension sont identiques, et si elle reste à moins de 0,08
de la meilleure candidate. Un changement de scène ou de palier (calm < 0,35 ≤ tense < 0,70 ≤ climax) relance la
résolution.

`tension_score` est désormais calculé par le Directeur de Tension, à partir de l'ampleur des changements d'état
récents, avec un poids accru pour le dernier tour.

### 3.4 Lecteur WebAudio

- **Boucle sans coupure :** deux canaux `AudioBufferSourceNode` en boucle, sur la piste entière décodée en mémoire.
- **Crossfade :** rampes linéaires de 2,5 s, puis arrêt de l'ancien canal.
- **Gain maître :** volume × ducking ; atténuation à 35 % en 300 ms, retour en 600 ms.
- **Autoplay :** un geste utilisateur débloque la piste en attente.
- **Robustesse :** une piste illisible ou l'absence de WebAudio laissent la musique en cours, ou le silence, sans
  exception.

### 3.5 Forge musicale

- **Détection du modèle :** via `/object_info/CheckpointLoaderSimple`, avec `COMFYUI_AUDIO_CHECKPOINT` prioritaire.
- **Graphe :** celui du modèle de référence ACE-Step de ComfyUI (`[inst]`, 50 pas, cfg 5, shift 5).
- **Post-traitement CPU :** la queue de la piste est fondue dans la tête (1 s), puis la piste est encodée en Vorbis
  par blocs (libsndfile plante sur un unique grand bloc Vorbis).
- **Sans modèle audio :** une forge musicale seule est refusée en 422 avant d'arrêter le LLM ; combinée à d'autres
  cibles, l'étape musicale est ignorée et sa raison est indiquée.
- **Archive de campagne :** le dossier `bgm/` de la session y figure déjà (SHA-256, réécriture des UUID), et l'index
  stocke des noms de fichiers relatifs.

### 3.6 Correctifs révélés pendant le sprint

| # | Constat | Correctif |
|---|---|---|
| 1 | **Essai réel** : aucune scène n'était jamais établie quand le joueur restait dans le lieu de départ. La consigne Gate M5 « scene_changed seulement si l'action quitte le lieu » et l'absence de décor courant dans le prompt l'empêchaient. Conséquence : ni décor ni musique | Directive « décor courant » au World Updater : sans décor, établir la scène ; test de non-régression |
| 2 | `/assets/files` ne servait que les images | Types MIME audio |
| 3 | Encodage Vorbis d'un bloc de 30 s : arrêt brutal de Python (libsndfile) | Écriture par blocs de 8 192 trames |
| 4 | Sans bge-m3, chaque tour attendait inutilement le Sidecar avant de fermer le flux | Attente uniquement si une résolution est possible |

## 4. Écarts & dettes

- **Bibliothèque globale vide par défaut :** aucune piste n'est fournie. La musique vient de la forge ACE-Step ou de
  fichiers déposés dans `data/assets/bgm/global/` avec leur `index.json`.
- **Licences :** les pistes ACE-Step sont générées localement ; la licence du modèle est à vérifier pour un usage
  public.
- **Spillover :** la VRAM de la forge musicale (7,5 Gio) est inférieure à celle de SDXL, mais ACE-Step se charge
  après SDXL quand les cibles sont combinées. `POST /free` est appelé à la fin de la forge, pas entre les modèles.
- **Durée du flux SSE :** elle inclut l'attente du Sidecar (10,4 s au 1er tour réel), ce qui n'a aucun effet sur
  l'interface. Un client qui attend la fin du flux (scripts, API) attend donc la musique.
- **Seuil de similarité :** l'écart entre correspondances et textes sans rapport est étroit avec bge-m3 (§ 3.1).
- **Sélecteur manuel de piste :** il est prévu par le document de sprint, mais absent de l'ordre ; non livré.
- **Pas d'essai réel de 50 tours avec musique :** le banc MVP-03 n'a pas été rejoué. L'essai réel couvre la forge et
  deux tours.

## 5. Guide : ajouter de la musique

**Bibliothèque globale.** Déposer les fichiers (`.ogg`, `.wav`, `.mp3`, `.flac`) dans `data/assets/bgm/global/`,
avec un `index.json` :

```json
{"tracks": [
  {"track_id": "taverne_port", "title": "Taverne du Port", "file": "taverne_port.ogg",
   "tags": "lively tavern fiddle, festive crowd, warm hearth, cheerful folk", "tension_range": [0.0, 0.5]},
  {"track_id": "combat_lames", "title": "Fracas des lames", "file": "combat.ogg",
   "tags": "epic battle drums, brass, intense sword fight, climax", "tension_range": [0.7, 1.0]}
]}
```

Le manifeste est relu dès qu'il change. Les tags (de préférence en anglais, descriptifs) et la plage de tension guident
le choix.

**Forge.** Ouvrir 🎨 Pause & Forge, cocher « Forger une boucle musicale pour la scène », puis saisir les tags, la durée
et la tension. Il faut ComfyUI avec `ace_step_v1_3.5b.safetensors` dans `models/checkpoints/` (dépôt Hugging Face
Comfy-Org/ACE-Step_ComfyUI_repackaged).

**Réglages.**
- `BGM_MIN_SIMILARITY` et `BGM_HYSTERESIS` : sensibilité du choix de piste ;
- `BGM_CUE_WAIT_S` : attente maximale du Sidecar pour émettre `bgm_cue` ;
- `COMFYUI_AUDIO_CHECKPOINT` : choix explicite du modèle audio ;
- module `module_f_bgm` : coupure à chaud depuis X-Ray, onglet « Modules ».

## 6. Captures de contrôle

Dossier `tech_specs/v1.2.0-bgm_ui_audit/` :
- `01_bgm_classic_dark.png` à `04_bgm_jrpg_vn_light.png` : barre BGM (♪, lecture, titre de la piste, volume,
  auto-ducking) dans les 4 combinaisons de thème ;
- `05_forge_bgm.png` : forge musicale terminée (étape « Musique — Boutique de Julien, nuit », puis relance).

Dans `tech_specs/M7_v1.2.0-bgm/`, `ace_step_forged_loop.ogg` est la boucle produite par l'essai réel, à écouter.

## 7. Suite

Le jalon M8 (backlog v1.3+) reste à engager. Il contient EXT-01, moteur SFX réactif (qui peut réutiliser `BgmEngine`
pour la recherche sémantique et le lecteur WebAudio pour un canal SFX), et EXT-02, forgeur d'entités multi-agents.
