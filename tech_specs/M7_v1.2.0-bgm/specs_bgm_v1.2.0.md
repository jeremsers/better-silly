# Spécifications Fonctionnelles & Techniques — Moteur BGM Adaptatif & Forge Musicale (`v1.2.0`)

**Périmètre :** Bande-son dynamique (Background Music) pilotée par la scène et le Directeur de Tension (`PACING`), matching sémantique 100 % CPU via `bge-m3`, mixage WebAudio avec crossfade et auto-ducking TTS, et génération de boucles instrumentales à la demande via ComfyUI (`ACE-Step` / `Stable Audio`) pendant *Pause & Forge*.

**Dépendances amont :** `v1.0.0-MVP` (`MM-02`, `MM-04`, `MOD-E1`, `MVP-02`), `v1.1.0-themes` (`THEME-02`).

---

## 1. Vision & Objectifs Architecturaux

### 1.1 Objectif Général

Compléter le triptyque immersif **Décor + Sprite + Musique** sans jamais entamer l'enveloppe VRAM dédiée au LLM (`<= 13,8 Gio` pour `llama-server`) :

1. **Sélection Temps Réel Zéro-VRAM (`0 Mo VRAM`, `< 15 ms`) :** À chaque changement de scène (`scene_changed`) ou bascule de tension dramatique (`PacingController`), le backend sélectionne automatiquement la piste BGM la plus pertinente dans la bibliothèque locale et de session par similarité cosinus (`bge-m3` sur CPU).
2. **Rendu Audio Fluide & Non-Intrusif :** Le frontend pilote un canal WebAudio dédié avec **crossfade doux (2,5 s)** entre les pistes, mise en boucle sans couture (*gapless loop*), contrôle de volume indépendant du TTS et **auto-ducking** (atténuation automatique de `-10 dB` / `-65 %` du volume BGM pendant la lecture vocale Kokoro-82M).
3. **Forge Musicale à la Demande (*Pause & Forge*) :** Extension du pipeline `AssetForge` (`MM-04`) pour générer des boucles instrumentales sur mesure via ComfyUI (`ACE-Step v1 3.5B` ou `Stable Audio Open`), avec purge VRAM (`POST /free`) avant la relance de `llama-server`.

### 1.2 Invariants Architecturaux

- **Zéro consommation VRAM en jeu :** La recherche sémantique de pistes (`BgmMatcher`) réutilise exclusivement l'instance `bge-m3` ONNX exécutée sur CPU.
- **Portabilité totale (`MVP-02`) :** Les pistes forgées dans une session (`data/assets/{session}/bgm/`) et leur index `bgm_index.json` sont automatiquement embarqués dans les archives `.zip` d'export/import de campagne avec réallocation des chemins et UUID.
- **Mode Pur & Toggle Modulaire (`MVP-01`) :** Ajout du toggle `module_f_bgm` dans `ModuleControlPanel` (`X-Ray -> Modules`). Coupé en Mode Pur ; activable/désactivable à chaud sans rechargement de page.
- **Dégradation gracieuse :** Si aucune piste BGM ne correspond au seuil minimal de similarité ou si ComfyUI ne dispose pas d'un checkpoint audio, le moteur reste silencieux sans bloquer le tour narratif ni lever d'erreur bloquante.

---

## 2. Architecture Technique & Contrats de Données

### 2.1 Indexation & Stockage des Pistes BGM

Deux niveaux de bibliothèques sont fusionnés à la recherche (avec priorité aux pistes forgées spécifiquement pour la session active) :

1. **Banque Globale Partagée (`data/assets/bgm_library/`) :** Pistes d'ambiance génériques pré-installées ou importées par l'utilisateur (`.ogg`, `.wav`, `.mp3`), accompagnées d'un manifeste `library.json`.
2. **Banque de Session (`data/assets/{session_id}/bgm/`) :** Pistes forgées sur mesure via ComfyUI pour les lieux et ambiances de la campagne, indexées dans `data/assets/{session_id}/bgm/index.json`.

**Schéma d'une entrée BGM (`BgmTrackMetadata`) :**

```json
{
  "track_id": "bgm_boutique_nuit_pluie",
  "title": "Boutique de Julien — Pluie Nocturne",
  "file_path": "/assets/files/{session_id}/bgm/bgm_boutique_nuit_pluie.ogg?v=job123",
  "tags": "melancholic piano, soft rain ambience, nocturnal shop, calm mystery, instrumental loop",
  "tension_range": [0.0, 0.45],
  "duration_s": 32.0,
  "loopable": true,
  "source": "comfyui_ace_step",
  "seed": 847291
}
```

### 2.2 Algorithme de Matching Sémantique (`backend/multimodal/bgm_engine.py`)

Lorsqu'un nœud est commité (ou chargé par Quick-Load dans le DAG), `BgmEngine.resolve_for_node(session_id, node_id)` calcule la piste optimale :

1. **Construction de la requête contextuelle :**
   - `scene_cue` actif (issu de `node_states.sidecar_metadata_json.scene.cue`, ex. `"Boutique de Julien, nuit pluvieuse"`).
   - `tension_label` issu du `PacingController` (`"calm"` si score `< 0.35`, `"tense"` si `0.35 <= score < 0.70`, `"climax"` si `score >= 0.70`).
   - Requête textuelle assemblée : `"{scene_cue} — ambiance {tension_label}"`.
2. **Scoring hybride CPU (`bge-m3` + tension) :**
   - Embeddings `bge-m3` pré-calculés et mis en cache en mémoire au chargement de `index.json` / `library.json` (`< 2 ms` pour 200 pistes).
   - Score final : `0.75 * cosine_similarity(query_vec, track_vec) + 0.25 * tension_alignment(pacing_score, track.tension_range)`.
   - **Hystérésis anti-yoyo :** Si la piste actuellement jouée sur le nœud parent `T-1` reste à moins de `0.08` point de la meilleure candidate et que `scene_changed == false`, la piste courante est conservée pour éviter des changements musicaux intempestifs entre deux répliques d'une même scène.

### 2.3 Événement SSE & Contrats API

- **Nouvel événement SSE (`bgm_cue`) :** Émis après `turn_committed` (ou lors de la mise à jour asynchrone Sidecar si `scene_changed == true`) :
  ```json
  {
    "track_id": "bgm_boutique_nuit_pluie",
    "title": "Boutique de Julien — Pluie Nocturne",
    "url": "/assets/files/{session_id}/bgm/bgm_boutique_nuit_pluie.ogg?v=job123",
    "loop": true,
    "fade_ms": 2500,
    "tension_score": 0.28,
    "match_score": 0.84
  }
  ```
- **Endpoints REST (`backend/api/audio.py` & `backend/api/assets.py`) :**
  - `GET /sessions/{id}/bgm` : Liste les pistes BGM disponibles (session + bibliothèque globale) et retourne la piste active pour un `node_id` donné (`?node_id=...`).
  - `POST /system/pause-and-forge` (extension du payload) : Ajout du champ optionnel `bgm: { "cue": "Boutique de Julien, nuit pluvieuse", "prompt_tags": "melancholic piano, soft rain, nocturnal, instrumental", "duration_s": 30, "tension_range": [0.0, 0.45] }`.

### 2.4 Workflow ComfyUI Audio (`ACE-Step` / `Stable Audio`)

- **Détection automatique du checkpoint audio :** Au lancement d'un job de forge contenant une cible `bgm`, `ComfyBridge` interroge `GET /object_info/CheckpointLoaderSimple` sur ComfyUI pour sélectionner le modèle audio configuré (`COMFYUI_AUDIO_CHECKPOINT`, ex. `ace_step_v1_3.5b.safetensors` ou `stable-audio-open-1.0.safetensors`).
- **Pipeline headless :**
  1. Arrêt de `llama-server` et vérification `pynvml` (`< FORGE_VRAM_THRESHOLD_GB`, `2,0 Gio`).
  2. Exécution du graphe audio ComfyUI (`EmptyLatentAudio` → `KSampler` 25 steps → `VAEDecodeAudio` → `SaveAudio` FLAC/WAV), converti en `.ogg` (Vorbis qualité 6, `44.1 kHz` stéréo) sur CPU via `soundfile` / `ffmpeg` pour un poids léger (`~400 Ko` pour 30 s).
  3. Calcul immédiat de l'embedding `bge-m3` sur CPU et écriture atomique dans `data/assets/{session}/bgm/index.json`.
  4. `POST /free` sur ComfyUI + relance et healthcheck `HTTP 200` de `llama-server`.

---

## 3. Spécifications Interface Utilisateur (`BgmPlayer` & Intégration Stage)

### 3.1 Moteur WebAudio (`frontend/src/utils/bgmMixer.ts`)

- **Double lecteur (`Deck A` / `Deck B`) :** Deux nœuds `HTMLAudioElement` connectés à un `AudioContext` avec deux `GainNode` indépendants permettant un **crossfade exponentiel sans clic (`2,5 s`)** lors d'un changement de piste.
- **Auto-Ducking synchronisé sur Kokoro TTS :**
  - Écoute l'état `audio.isPlaying` du `sessionStore` : dès qu'un segment TTS démarre, le gain maître BGM rampe en `300 ms` vers `0.35 * userBgmVolume`.
  - Dès que la lecture TTS s'achève (ou est mise en pause), le gain maître remonte en `800 ms` vers `1.0 * userBgmVolume`.
- **Gestion de l'autoplay navigateur :** Si l'utilisateur n'a pas encore interagi avec la page, la piste est mise en file d'attente et démarre proprement au premier clic/envoi de message sans lever d'exception `NotAllowedError` non capturée.

### 3.2 Composant UI (`frontend/src/components/stage/BgmJukebox.tsx`)

- **Intégration dans le Stage Visual Novel (`VisualNovelStage.tsx`) :**
  - Badge musical discret dans le bandeau supérieur du Stage (à côté du libellé de décor `Boutique de Julien, nuit`) affichant une icône note animée, le titre de la piste en cours, un bouton Mute/Play, un curseur de volume BGM (`0–100 %`, persisté dans `localStorage`), et un sélecteur rapide permettant de forcer manuellement une piste de la bibliothèque.
  - **Adaptation au thème JRPG / VN (`v1.1.0`) :** Cartouche translucide à liseré doré (`var(--vn-nameplate-bg)`, `var(--border-accent)`).
- **Intégration dans `ForgeModal.tsx` :**
  - Section **« Forger une musique d'ambiance (BGM) »** pré-remplie avec le `scene.cue` actif, permettant de lancer la génération musicale seule ou combinée avec un personnage et un décor dans un seul arrêt VRAM de `llama-server`.

---

## 4. Plan de Ticketing du Sprint (`v1.2.0-bgm`)

| ID Ticket | Titre | Fichiers Cibles | Critères d'Acceptation & Tests Requis (DoD) | Statut |
| :--- | :--- | :--- | :--- | :--- |
| **BGM-01** | Moteur de Matching Sémantique BGM CPU & Indexation | `backend/multimodal/bgm_engine.py`, `backend/api/audio.py`, `backend/config.py`, `backend/modules/sidecar.py` | Indexation `library.json` + `data/assets/{session}/bgm/index.json` via `bge-m3` sur CPU (`0 Mo VRAM`), scoring hybride (similarité + tension `PACING`), hystérésis anti-yoyo, émission SSE `bgm_cue` et toggle `module_f_bgm`. Tests pytest : `test_bgm_semantic_matching_zero_vram`, `test_bgm_hysteresis_prevents_yoyo_on_same_scene`. | `[ ] À faire` |
| **BGM-02** | Mixeur WebAudio Crossfade, Auto-Ducking & Jukebox UI | `frontend/src/utils/bgmMixer.ts`, `frontend/src/components/stage/BgmJukebox.tsx`, `frontend/src/components/stage/VisualNovelStage.tsx`, `frontend/src/store/sessionStore.ts` | Double deck WebAudio avec crossfade `2,5 s`, auto-ducking `-65 %` pendant la lecture TTS Kokoro, contrôle volume `localStorage`, masquage si `module_f_bgm` coupé. Tests Vitest : `test_bgm_mixer_crossfades_and_ducks_during_tts`, `test_bgm_jukebox_renders_active_track_and_respects_toggle`. | `[ ] À faire` |
| **BGM-03** | Forge Musicale ComfyUI (`Pause & Forge` Audio) & Export Campagne | `backend/multimodal/comfy_bridge.py`, `backend/api/assets.py`, `backend/orchestrator/campaign.py`, `frontend/src/components/stage/ForgeModal.tsx` | Support de la cible `bgm` dans `POST /system/pause-and-forge` (workflow audio ComfyUI, encodage `.ogg`, indexation `bge-m3`, `POST /free`, relance LLM), inclusion du dossier `bgm/` dans l'export/import `.zip` de campagne (`MVP-02`), et formulaire BGM dans `ForgeModal`. Tests pytest : `test_pause_and_forge_generates_and_indexes_bgm_track`, `test_campaign_backup_preserves_forged_bgm_assets`. | `[ ] À faire` |
| **BGM-04** | Validation E2E Playwright & Captures Visuelles | `frontend/e2e/bgm.spec.ts` | Parcours Playwright vérifiant le déclenchement d'un `bgm_cue` au changement de scène, la mise à jour du Jukebox dans le Stage (thèmes `classic` et `jrpg-vn`), la forge d'une piste audio via la modale Forge et l'absence d'erreur console. Capture archivée dans `tech_specs/v1.2.0-bgm/`. | `[ ] À faire` |

---

## 5. Livrables de Clôture de Sprint

À l'issue de la validation des 4 tickets :
1. Fusionner les évolutions dans `tech_specs/specs_v1.6.1.md` et archiver `specs_bgm_v1.2.0.md` dans `tech_specs/M7_v1.2.0-bgm/`.
2. Générer `TEST_REPORT.md`, `SPRINT_RUNDOWN.md` et les captures visuelles dans `tech_specs/M7_v1.2.0-bgm/`.
3. Poser le tag Git **`v1.2.0-bgm`** après validation en Gate Review.