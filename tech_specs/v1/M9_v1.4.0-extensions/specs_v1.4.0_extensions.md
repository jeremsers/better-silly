# SPÉCIFICATIONS FONCTIONNELLES ET TECHNIQUES — JALON M9 (`v1.4.0-extensions`)

## Assainissement M8 (`CLN-01`), Moteur SFX Réactif (`EXT-01`), Forgeur Multi-Agents (`EXT-02`) & Refonte UI Visual Novel Plein Écran + Mode « Flemme » à 4 Axes (`UI-01`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Version cible** | `v1.4.0-extensions` (Jalon M9) |
| **Socle parent requis** | `v1.3.0-cognition` (Jalon M8 validé — 262 tests au vert) |
| **Budget Matériel & VRAM** | **0 Mo de VRAM supplémentaire** (`bge-m3` SFX sur CPU, `EXT-02` et les 4 choix *Low-Input* utilisent les slots `llama-server` existants sans surallocation). `llama-server` reste dans son enveloppe `~13,65 Gio` VRAM. |
| **Invariants préservés** | Immuabilité du DAG (`nodes`), cloisonnement épistémique M8 (`witnesses`), isolation inter-branches (`CORE-04`), grammaires GBNF strictes, mode pur (`modules.* = false`). |

---

## 1. VISION & PÉRIMÈTRE DU JALON M9

Le jalon M9 fait passer l'application d'une interface web à 3 colonnes à une **véritable expérience Visual Novel plein écran (`100vw × 100vh`)**, tout en consolidant la qualité narrative issue de M8 et en livrant les extensions `EXT-01` et `EXT-02` :

1. **Sprint 1 (`CLN-01`) — Assainissement M8 & Finition Audio M7 :**
   * Résolution déterministe `UUID -> Nom canonique` dans le fil narratif (`FeedPanel`), les événements SSE `dialogue`, la base SQLite et le routage vocal TTS (`tts_engine.py`).
   * Filtrage des alias du joueur (`"joueur"`, `"player"`, `"narrateur"`, etc.) dans `witnesses` et recoupement avec `world_state.entities.<id>.location`.
   * Sélecteur manuel de piste musicale dans `BgmBar` avec bascule `[Manuel]` / `[Auto]`.

2. **Sprint 2 (`EXT-01`) — Moteur SFX Réactif (0 Mo VRAM) & Canal Polyphonique WebAudio :**
   * Index sémantique CPU `bge-m3` (`SfxEngine`) sur `data/audio/sfx/` avec manifeste auto-généré et repli synthétiseur procédural WebAudio (`sfxPlayer.ts`) indépendant de l'auto-ducking BGM.

3. **Sprint 3 (`EXT-02`) — Forgeur d'Entités Multi-Agents Interne :**
   * Orchestrateur de génération en 2 passes (Architecte + Critic Pydantic avec boucle de réparation) exposé sur `POST /api/entities/forge` et intégré comme onglet par défaut dans `PromptPackageModal`.

4. **Sprint 4 (`UI-01`) — Immersion Visual Novel Plein Écran & Mode « Flemme / Low-Input » à 4 Axes :**
   * **Scène Plein Écran (`100vw × 100vh`) :** En mode Visual Novel (`jrpg-vn`, activé par défaut), le décor et les personnages occupent 100 % du viewport. Tous les panneaux techniques (Arbre DAG, Inspecteur X-Ray, Historique complet *Log*, Entités/Forge, Campagnes, Modules/Audio) sont escamotés derrière des **modales/tiroirs vitrés (*glassmorphism* / *paper-craft* selon le thème)** accessibles depuis un dock compact ancré à la boîte de dialogue (façon Ren'Py / *EDDA Cafe*). *(Le layout 3 colonnes `classic` reste sélectionnable dans le sélecteur de thème pour préserver 100 % des tests existants).*
   * **Mode « Flemme » (*Low-Input*) à 4 Axes Prévisibles + Saisie Libre Sublimable en 1 Clic :**
     * À chaque tour, le Sidecar (`Contract 3`) génère **4 suggestions d'action/dialogue courtes** pondérées sur **4 axes psychologiques invariants et prévisibles** (`[Raison]`, `[Empathie]`, `[Audace]`, `[Détour]`).
     * En mode *Low-Input*, ces 4 choix s'affichent sous forme de cartes centrées translucides au-dessus de la boîte de dialogue (style VN classique) : un clic envoie immédiatement l'action, un clic droit / icône crayon la copie dans la zone de saisie pour retouche.
     * La **saisie texte libre** reste toujours accessible en bas de la boîte de dialogue avec son bouton **« Sublimer » en 1 clic** et le bouton **« Initiative PNJ »**.

---

## 2. DÉCOUPAGE EN 4 SPRINTS SÉQUENTIELS

L'implémentation **doit** respecter l'ordre strict **Sprint 1 $\rightarrow$ Sprint 2 $\rightarrow$ Sprint 3 $\rightarrow$ Sprint 4**, avec validation des tests à chaque porte (*Gate 1* à *Gate 4*).

---

### SPRINT 1 — Ticket `CLN-01` : Résolution UUID Fil/TTS, Hygiène des Témoins & Sélecteur Manuel BGM

#### 1.1 Objectif
Éliminer toute fuite d'UUID dans le texte narratif et le choix des voix TTS, nettoyer le bruit `"joueur"` dans les témoins M8, et offrir un sélecteur manuel de piste dans la barre BGM.

#### 1.2 Spécifications Techniques

1. **Résolution `id -> nom` dans le Pipeline Narratif et le TTS (`backend/orchestrator/turn_pipeline.py` & `backend/multimodal/tts_engine.py`) :**
   * Créer un helper partagé `resolve_speaker_name(speaker: str, entities: Dict[str, Any]) -> str` (dans `backend/memory/witnesses.py`) :
     * Si `speaker` correspond exactement (insensible à la casse) à une clé `entity_id` de `entities` (ou au préfixe d'un UUID valide présent dans `entities`), retourner `entities[entity_id]["name"]`.
     * Sinon retourner `speaker` inchangé.
   * Appliquer cette résolution :
     1. À la volée dans `turn_pipeline.py` avant l'émission des événements SSE `dialogue` et avant la construction du texte canonique persisté dans `nodes.assistant_output`.
     2. Dans `tts_engine.py` lors de la sélection de la voix d'un personnage (`get_voice_for_speaker`).
     3. Côté frontend (`frontend/src/utils/tagParser.ts` et `MessageBubble.tsx`), résoudre également `speaker` via la map `entities` du store pour la rétrocompatibilité avec les anciens nœuds.

2. **Hygiène des Témoins & Recoupement Lieu (`backend/memory/witnesses.py` & `backend/modules/sidecar.py`) :**
   * Définir `PLAYER_ALIASES = {"joueur", "le joueur", "player", "the player", "user", "utilisateur", "narrateur", "narrator", "moi", "me"}` et les filtrer dans `normalize_witnesses(...)`.
   * Ajouter le recoupement optionnel `entity_locations` vs `current_location` dans `extract_active_witnesses(...)` pour exclure un PNJ localisé ailleurs dans `world_state`.

3. **Sélecteur Manuel de Piste dans `BgmBar` (`frontend/src/components/feed/BgmBar.tsx` & `frontend/src/store/sessionStore.ts`) :**
   * Ajouter un sélecteur de piste alimenté par `GET /api/audio/bgm/catalog` avec bascule `[Manuel]` / `[Auto]`.

#### 1.3 Critères d'Acceptation du Sprint 1 (Gate 1)
* Un segment `{"type": "dialogue", "speaker": "<uuid_julien>", "text": "..."}` est converti en `"Julien"` dans le flux SSE, en base SQLite, dans le fil UI et utilise la voix TTS de Julien.
* `"joueur"` n'apparaît plus dans `witnesses` et un PNJ localisé dans un autre lieu est exclu de `active_witnesses`.
* Tests `tests/test_cln01_cleanup.py` + Vitest `bgm.test.tsx` / `stage.test.tsx` au vert.

---

### SPRINT 2 — Ticket `EXT-01` : Moteur SFX Réactif (0 Mo VRAM) & Canal Polyphonique WebAudio

#### 2.1 Objectif
Donner vie aux indications sonores ponctuelles (`sfx_cue`) émises par le Narrateur grâce à un index sémantique CPU `bge-m3` sur `data/audio/sfx/` et un lecteur WebAudio dédié indépendant de l'auto-ducking BGM.

#### 2.2 Spécifications Techniques

1. **Catalogue & Index Sémantique CPU `SfxEngine` (`backend/multimodal/sfx_engine.py`) :**
   * Créer `backend/multimodal/sfx_engine.py` (**0 Mo VRAM**, `ONNXRuntime CPUExecutionProvider` via l'embedder partagé) avec manifeste `data/audio/sfx/manifest.json` auto-généré (`door_creak`, `footsteps_stone`, `rain_thunder`, `glass_clink`, `sword_unsheath`, `paper_rustle`, `coin_pouch`, `fire_crackle`).
   * Chaque entrée décrit `id`, `label`, `filename` (optionnel), `procedural_preset`, `tags`, `category`.
   * **Résolution Hybride CPU (`resolve_cue(cue_text: str) -> Optional[SfxMatch]`) :** combine similarité cosinus `bge-m3` et recouvrement lexical (seuil `score >= 0.55`), cache LRU `< 0.5 ms`, et cooldown anti-spam de `3.0 s` par `sfx_id`.

2. **Intégration Pipeline SSE & Endpoints API (`backend/orchestrator/turn_pipeline.py`, `backend/api/audio.py`, `backend/config.py`) :**
   * Toggle `sfx_engine: bool = True` dans `ModulesConfig` (respectant le mode pur).
   * Émission d'événements SSE `event: sfx` et exposition de `GET /api/audio/sfx/catalog` et `GET /api/audio/sfx/files/{filename}` (sécurisé contre le path-traversal).

3. **Lecteur WebAudio Polyphonique & Synthétiseur Procédural (`frontend/src/utils/sfxPlayer.ts`) :**
   * Lecture polyphonique (jusqu'à 4 effets simultanés) avec repli procédural WebAudio zéro-dépendance si `url` est `null`, sans déclencher l'auto-ducking BGM. Contrôle de volume/mute dédié.

#### 2.3 Critères d'Acceptation du Sprint 2 (Gate 2)
* Un objet JSONL `{"type": "sfx", "cue": "porte en bois qui grince"}` déclenche un événement SSE `sfx` résolu sur CPU (`0 Mo VRAM`) et joué sans baisser la BGM.
* En mode pur (`sfx_engine = False`), aucun événement `sfx` n'est émis.
* Tests `tests/test_ext01_sfx.py` + Vitest `sfx.test.tsx` au vert.

---

### SPRINT 3 — Ticket `EXT-02` : Forgeur d'Entités Multi-Agents Interne (Co-création Assistée)

#### 3.1 Objectif
Générer et prévisualiser un scénario complet (monde, lieux, PNJ avec traits et agendas cachés, accroche narrative) directement depuis l'interface en un clic à partir d'un simple pitch.

#### 3.2 Spécifications Techniques

1. **Orchestrateur de Forge Multi-Agents (`backend/modules/entity_forger.py` & `backend/models/contracts.py`) :**
   * Contrat `ForgeRequest` (`pitch`, `num_npcs: 1..5`, `tone`, `apply_immediately`) et `EntityForger.forge(...)` en 2 passes sur `ProviderRouter` :
     * **Passe 1 (Architecte) :** Génère `world_state` initial, `num_npcs` entités (`name`, `appearance`, `traits`, `initial_state` plat sans tableaux mutables, `hidden_agendas`) et scène d'ouverture.
     * **Passe 2 (Critic de Forge & Réparation) :** Valide l'absence de tableaux mutables (RFC 7396), la présence des agendas et la normalisation des clés, avec boucle de réparation automatique (`max_retries = 1`) en cas d'erreur Pydantic.
   * Application atomique dans la session si `apply_immediately=True`.

2. **Endpoint API & Onglet UI (`backend/api/entities.py` & `frontend/src/components/entities/PromptPackageModal.tsx`) :**
   * `POST /api/entities/forge` (retourne `409` si Sidecar `pending` et `apply_immediately=True`).
   * Nouvel onglet par défaut **« Forger avec l'IA (Interne) »** dans `PromptPackageModal.tsx` avec prévisualisation interactive éditable avant injection, conservant l'onglet **« Import / Export JSON (Hand-off externe) »**.

#### 3.3 Critères d'Acceptation du Sprint 3 (Gate 3)
* `POST /api/entities/forge` génère un pack valide conforme à `Contract 4` sans tableaux mutables dans `initial_state`.
* L'UI permet de forger depuis un pitch, d'ajuster et d'injecter en un clic.
* Tests `tests/test_ext02_entity_forger.py` + Vitest `handoff.test.tsx` au vert.

---

### SPRINT 4 — Ticket `UI-01` : Immersion Visual Novel Plein Écran (`100vw × 100vh`) & Mode « Flemme / Low-Input » à 4 Axes

#### 4.1 Objectif
Transformer l'interface principale en une véritable application Visual Novel plein écran débarrassée de l'aspect « site web à 3 colonnes », et doter le joueur d'un **mode « Flemme » (*Low-Input*)** proposant à chaque tour **4 choix de dialogue/action pondérés sur 4 axes prévisibles**, tout en conservant la saisie libre et la sublimation en 1 clic.

#### 4.2 Spécifications Techniques

1. **Les 4 Axes Prévisibles du Mode « Flemme / Low-Input » (`Contract 3` & `Sidecar`) :**
   * Afin d'offrir au joueur un repère immédiat et cohérent à chaque tour (tout en interagissant organiquement avec la cognition M8 des PNJ), chaque tour génère exactement **4 options** ancrées sur ces 4 axes invariants :
     1. **`raison` (`Raison & Prudence`) :** Observer, négocier rationnellement, poser une question précise, temporiser.
     2. **`empathie` (`Empathie & Lien`) :** Apaiser, rassurer, chercher un terrain d'entente, faire appel à la confiance (*auctoritas*).
     3. **`audace` (`Audace & Pression`) :** Confronter, exiger, intimider, agir sans détour (*potestas* — augmente le coût de performance des PNJ réticents).
     4. **`detour` (`Détour & Ruse`) :** Esquiver, bluffer, changer de sujet, dissimuler ses intentions.
   * **Extension Rétrocompatible du `Contract 3` (`backend/models/contracts.py`, `grammars/json_merge_patch.gbnf`, `backend/modules/world_updater.py`) :**
     * Ajouter le modèle `SuggestedChoice(axis: Literal["raison", "empathie", "audace", "detour"], label: str, text: str)` (où `label` est une étiquette courte de 2 à 4 mots, ex. *« Négocier calmement »*, et `text` est la réplique/action prête à envoyer à la première personne, $\le 140$ caractères).
     * Ajouter `suggested_choices: List[SuggestedChoice] = Field(default_factory=list)` dans `WorldStateUpdateOutput` (`Contract 3`) et dans `grammars/json_merge_patch.gbnf` (tableau optionnel de 0 à 4 objets `{axis, label, text}`).
     * Persister `suggested_choices` dans les métadonnées du nœud (`sidecar_metadata` / exposé dans `GET /api/sessions/{id}/nodes/{node_id}` et dans le flux de fin de tour).
     * Fournir un repli déterministe léger côté Python si le Sidecar est désactivé ou en mode pur afin que le bouton *Low-Input* reste toujours fonctionnel.

2. **Architecture Visual Novel Plein Écran (`100vw × 100vh`) (`frontend/src/components/vn/VnViewport.tsx` & `frontend/src/App.tsx`) :**
   * **Mode par défaut (`jrpg-vn` plein écran) :**
     * La scène `VisualNovelStage` occupe **`100vw × 100vh`** en arrière-plan (`position: fixed; inset: 0`), avec transitions fluides de décor, éclairage atmosphérique et sprites de personnages nets (sans effet de flou parasite ni bandes grises de site web).
     * **Boîte de Dialogue VN Ancrée en Bas (Inspirée des moodboards) :**
       * Cartouche semi-transparente haute lisibilité centrée en bas de l'écran (`max-width: 1120px`), surmontée d'un **badge locuteur (*Nameplate*)** coloré dynamiquement par personnage (ou *Narration* pour les descriptions).
       * Affichage du tour actif en lecture fluide, avec bouton **`<` / `>`** pour feuilleter les répliques du tour, bouton **Lecture TTS**, **Épingler**, **Modifier** et **Fork ici**.
       * **Dock d'Actions VN Intégré (façon Ren'Py : `Log`, `Arbre`, `Entités`, `Campagnes`, `X-Ray`, `Audio`, `Mode`) :** Boutons compacts et stylisés ancrés sur le bord supérieur/latéral de la boîte de dialogue.
     * **Modales & Tiroirs Escamotables Polish :**
       * **`Log` (Historique complet) :** Ouvre une modale vitrée centrée affichant tout le fil de discussion de la lignée (avec recherche, lecture audio et actions de fork/édition) — zéro encombrement permanent sur l'écran de jeu !
       * **`Arbre DAG` :** Ouvre le graphe d'embranchements (`DagTreeView`) dans un tiroir latéral vitré escamotable (`Esc` ou clic extérieur pour fermer).
       * **`X-Ray` :** Ouvre l'inspecteur (Prompt, World State, Mémoire Épistémique M8, Méta-Pins, Modules) dans un tiroir latéral vitré escamotable.
       * **`Entités & Forge` / `Campagnes` :** Modales centrées avec finition cohérente avec le thème actif.
     * **Rétrocompatibilité `classic` :** Le sélecteur de thème (`ThemeSwitcher`) conserve le mode `classic` (layout 3 colonnes historique) afin que tous les tests Playwright existants continuent de passer sans régression, tandis que le mode par défaut au lancement est l'expérience **VN Plein Écran**.

3. **Panneau de Choix « Mode Flemme / Low-Input » & Barre de Saisie Hybride (`frontend/src/components/vn/ChoiceOverlay.tsx` & `InputBar.tsx`) :**
   * Un interrupteur persistant **`Mode Flemme (4 choix)`** dans la barre d'entrée permet d'afficher/masquer les 4 cartes de choix centrées sur la scène (au-dessus de la boîte de dialogue, façon capture moodboard #1).
   * Chaque carte affiche :
     * Le **badge d'axe coloré** (`Raison`, `Empathie`, `Audace`, `Détour`) + son titre court,
     * Le texte de la réplique proposée,
     * **Clic principal :** Envoie immédiatement le tour (`submitTurn(choice.text)`).
     * **Bouton « Éditer » (icône crayon) :** Copie le texte du choix dans le champ de saisie libre juste en dessous pour permettre au joueur de le personnaliser ou de le **Sublimer en 1 clic** avant envoi.
   * Juste sous les choix (ou seul lorsque le mode Flemme est replié), la **barre de saisie compacte** conserve le champ texte libre, le bouton **« Sublimer » (1 clic)**, le bouton **« Initiative PNJ »** et **« Envoyer »**.

#### 4.3 Critères d'Acceptation du Sprint 4 (Gate 4)
* Au chargement de l'application, la scène Visual Novel couvre 100 % du viewport (`100vw × 100vh`) sans colonnes latérales permanentes visibles ; tous les outils (`Log`, `Arbre`, `X-Ray`, `Entités/Forge`, `Campagnes`) s'ouvrent dans des modales/tiroirs escamotables.
* Le Sidecar génère les 4 choix pondérés sur les axes `raison`, `empathie`, `audace` et `detour` (validés par la grammaire GBNF et Pydantic).
* En mode *Low-Input*, cliquer sur l'une des 4 cartes déclenche immédiatement le tour ; cliquer sur l'icône d'édition pré-remplit la zone de saisie libre où le bouton **Sublimer** reste opérationnel en 1 clic.
* Tests `tests/test_ui01_choices.py` + Vitest `vn_ui.test.tsx` + E2E Playwright (`e2e/vn_fullscreen.spec.ts`) avec captures d'écran auditant le rendu plein écran, les 4 choix et les modales polish.

---

## 3. PROMPT D'EXÉCUTION UNIQUE POUR L'AGENT CODEUR

Copie-colle le bloc ci-dessous pour lancer l'implémentation complète des 4 sprints de **M9 (`v1.4.0-extensions`)** en une seule passe :

```