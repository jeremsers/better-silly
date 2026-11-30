# better-silly — Moteur d'Orchestration Narratif

Moteur de jeu de rôle narratif **100 % local**, piloté par un LLM et accompagné d'une équipe d'agents spécialisés
(sublimation des actions, critique de cohérence, mise à jour du monde, direction de la tension). L'interface affiche
chaque partie sous forme de **graphe de branches** : on revient en arrière, on bifurque et on compare les futurs
possibles sans rien perdre. Une couche multimédia locale s'ajoute au récit : voix de synthèse, scène Visual Novel avec
sprites et décors générés, musique d'ambiance adaptative.

Version actuelle : **v1.4.0-extensions**. La spécification de référence est dans
[roadmap/specs_v2.0.0.md](roadmap/specs_v2.0.0.md).

---

## Sommaire

1. [Installation](#1-installation)
   - [Prérequis](#11-prérequis)
   - [Installation automatique](#installation-automatique-recommandée)
   - [Backend Python](#12-backend-python)
   - [Modèles à télécharger](#13-modèles-à-télécharger)
   - [llama-server](#14-llama-server-moteur-de-texte)
   - [ComfyUI (optionnel)](#15-comfyui-optionnel--images-et-musique)
   - [Configuration `.env`](#16-configuration-env)
   - [Frontend](#17-frontend)
   - [Lancement](#18-lancement)
   - [Tests](#19-tests)
2. [Fonctionnement](#2-fonctionnement)
   - [Le récit et son graphe de branches](#21-le-récit-et-son-graphe-de-branches)
   - [L'équipe d'agents](#22-léquipe-dagents)
   - [Mémoire des personnages : qui sait quoi](#23-mémoire-des-personnages--qui-sait-quoi)
   - [Personnages, agendas cachés et Hand-off](#24-personnages-agendas-cachés-et-hand-off)
   - [L'inspecteur X-Ray](#25-linspecteur-x-ray)
   - [Voix, scène et forge d'assets](#26-voix-scène-et-forge-dassets)
   - [Musique d'ambiance adaptative](#27-musique-dambiance-adaptative)
   - [Interface, modules et campagnes](#28-interface-modules-et-campagnes)
3. [Structure du dépôt](#3-structure-du-dépôt)

---

## 1. Installation

### 1.1 Prérequis

| Élément | Version / remarque |
| --- | --- |
| Système | Windows 10/11 (plateforme de référence). Linux devrait fonctionner, mais n'est pas validé. |
| GPU | NVIDIA avec **16 Go de VRAM** recommandés pour le modèle de référence. Les embeddings, la voix et la musique encodée tournent sur CPU. |
| RAM | 32 Go recommandés |
| Python | **3.11+** |
| Node.js | **20+** (pour le frontend) |
| Disque | environ 35 Go (LLM ~13,6 Go, ACE-Step ~7,7 Go, Animagine XL ~6,9 Go, PyTorch ~3 Go, bge-m3 ~2,3 Go, llama.cpp ~0,7 Go, Kokoro ~0,4 Go) |

Les dossiers `models/`, `tools/` et `data/` sont exclus du dépôt (`.gitignore`). L'installeur automatique les remplit.
Vous pouvez aussi les remplir à la main, comme décrit dans les sections 1.2 à 1.7.

### Installation automatique (recommandée)

Après le clonage, double-cliquez sur **`install.bat`**, ou lancez `.\install.ps1` depuis un terminal PowerShell.
L'installeur :

1. vérifie Python 3.11+, Node.js 20+, git et le GPU (VRAM, version CUDA du pilote) ;
2. propose chaque composant à tour de rôle : bge-m3, LLM, llama.cpp, Kokoro, ComfyUI, checkpoint image, ACE-Step,
   Chromium de test. Pour chacun, trois réponses sont possibles :
   - **[O]** installer la version de référence, téléchargée automatiquement ;
   - **[P]** un choix personnalisé : chemin local ou URL d'un autre GGUF, d'un autre checkpoint SDXL, d'un
     `llama-server.exe` existant, d'un ComfyUI déjà installé ailleurs… Pour un LLM personnalisé, il demande aussi le
     budget de contexte ;
   - **[N]** ne pas installer : l'application désactive la fonction correspondante ;

   Un composant déjà présent est conservé sans question. Si la VRAM est insuffisante pour le LLM de référence,
   l'installeur le signale ;
3. affiche le récapitulatif (tailles, espace disque libre) et **demande validation** ;
4. installe l'environnement Python, les dépendances, le frontend et les téléchargements, puis écrit `.env`. Les
   valeurs que vous aviez déjà saisies, comme les clés API, sont conservées.

| Option | Effet |
| --- | --- |
| `-Yes` | Accepte tous les choix par défaut, sans question (installation de référence complète, ~35 Go) |
| `-NoComfy` | Ignore ComfyUI et ses checkpoints : pas de Pause & Forge |

Un téléchargement interrompu reprend là où il s'était arrêté quand on relance le script. Chaque fichier est vérifié à
l'octet près. Pour un modèle Hugging Face soumis à accord, définissez d'abord `HF_TOKEN`.

Lancez ensuite le jeu avec **`start.bat`** (voir § 1.8).

### 1.2 Backend Python

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements-dev.txt   # dépendances d'exécution + pytest
```

`requirements.txt` ne contient que les dépendances d'exécution. `requirements-dev.txt` y ajoute pytest, la couverture
et les outils d'export ONNX.

### 1.3 Modèles à télécharger

L'arborescence attendue dans `models/` :

```text
models/
├── bge-m3-onnx/                          # embeddings de la mémoire (CPU)
│   ├── model.onnx
│   ├── model.onnx_data
│   └── tokenizer.json (+ fichiers de configuration du tokenizer)
├── gemma-4-26B-A4B-it-UD-IQ4_NL.gguf     # LLM de référence (GGUF)
└── tts/
    ├── kokoro-v1.0.onnx                  # synthèse vocale Kokoro-82M (CPU)
    └── voices-v1.0.bin                   # banque de voix Kokoro
```

| Modèle | Rôle | Obligatoire |
| --- | --- | --- |
| **bge-m3** (export ONNX) | Mémoire à long terme et choix de la musique | Oui |
| **LLM GGUF** (gemma-4 26B-A4B IQ4_NL ou équivalent) | Narration et agents | Oui, sauf en usage 100 % Cloud |
| **Kokoro v1.0** ONNX + `voices-v1.0.bin` | Voix des personnages | Non : le module TTS se coupe |

Tout LLM GGUF compatible llama.cpp fonctionne. La configuration de référence (budget de contexte, 2 slots parallèles)
a été calibrée sur gemma-4 26B-A4B pour une carte de 16 Go.

### 1.4 llama-server (moteur de texte)

Le projet est validé avec **llama.cpp build b12032**. Placez le binaire dans `tools/llama.cpp/b12032/`.

Vous avez deux façons de le lancer :

- **Automatiquement par le backend** (recommandé, et **indispensable** pour Pause & Forge, qui arrête puis relance le
  LLM). Renseignez dans `.env` :

  ```ini
  LLAMA_SERVER_EXE=tools/llama.cpp/b12032/llama-server.exe
  LLAMA_MODEL_PATH=models/gemma-4-26B-A4B-it-UD-IQ4_NL.gguf
  LLAMA_SERVER_AUTOSTART=true
  ```

- **À la main**, avec les mêmes paramètres que le backend :

  ```bash
  tools/llama.cpp/b12032/llama-server.exe --model models/gemma-4-26B-A4B-it-UD-IQ4_NL.gguf \
    --ctx-size 24576 --parallel 2 --n-gpu-layers 99 --cont-batching \
    --cache-type-k q8_0 --cache-type-v q8_0 --host 127.0.0.1 --port 8080
  ```

> `--swa-full` est volontairement **désactivé** (`LLAMA_SWA_FULL=false`). Sur un GPU de 16 Go sous Windows, ce mode
> déborde en mémoire partagée et divise la vitesse de lecture du prompt par environ 27.

### 1.5 ComfyUI (optionnel : images et musique)

ComfyUI n'est nécessaire que pour **Pause & Forge** (sprites, décors, boucles musicales). Sans lui, le jeu fonctionne
normalement et la forge apparaît comme indisponible.

1. Clonez ComfyUI dans `tools/ComfyUI` et installez ses dépendances dans le même environnement virtuel :

   ```bash
   git clone https://github.com/comfyanonymous/ComfyUI tools/ComfyUI
   .venv/Scripts/python -m pip install -r tools/ComfyUI/requirements.txt
   ```

   Installez PyTorch CUDA en suivant le README de ComfyUI.
2. Déposez les checkpoints dans `tools/ComfyUI/models/checkpoints/` :
   - `animagine-xl-3.1.safetensors` pour les sprites et les décors (style anime) ;
   - `ace_step_v1_3.5b.safetensors` pour la musique. Récupérez la version *all-in-one* du dépôt Hugging Face
     `Comfy-Org/ACE-Step_ComfyUI_repackaged`.
3. Lancez ComfyUI :

   ```bash
   cd tools/ComfyUI
   ../../.venv/Scripts/python main.py --port 8188
   ```

Le checkpoint musical est détecté tout seul. La variable `COMFYUI_AUDIO_CHECKPOINT` permet d'en imposer un.

### 1.6 Configuration `.env`

```bash
cp .env.example .env
```

Les valeurs par défaut conviennent à l'arborescence décrite ci-dessus. Les réglages principaux :

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `LLAMA_SERVER_URL` | `http://127.0.0.1:8080` | Adresse du moteur de texte local |
| `LLAMA_SERVER_EXE` / `LLAMA_MODEL_PATH` / `LLAMA_SERVER_AUTOSTART` | vide / vide / `false` | Lancement géré par le backend (voir § 1.4) |
| `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | vide | Clés des fournisseurs Cloud (facultatif) |
| `DATABASE_PATH` / `LANCEDB_PATH` | `data/…` | Sauvegardes et mémoire vectorielle |
| `TTS_LANG` / `TTS_NARRATOR_VOICE` | `fr-fr` / `ff_siwis` | Langue et voix du narrateur |
| `COMFYUI_URL` / `COMFYUI_CHECKPOINT` | `:8188` / `animagine-xl-3.1` | Forge d'images |
| `FORGE_VRAM_THRESHOLD_GB` | `2.0` | VRAM résiduelle tolérée avant de lancer une forge |
| `THEMES_DIR` | `data/themes` | Dossier des thèmes externes |
| `BGM_MIN_SIMILARITY` / `BGM_HYSTERESIS` | `0.50` / `0.08` | Sensibilité du choix de la musique |

Le fichier est **rechargé à chaud** : la plupart des réglages s'appliquent sans redémarrage. Il en va de même pour
`config/routing_matrix.json`, qui associe chaque module à un fournisseur local ou Cloud.

### 1.7 Frontend

```bash
cd frontend
npm install
npx playwright install chromium   # uniquement pour les tests navigateur
```

### 1.8 Lancement

**En un clic :** double-cliquez sur **`start.bat`**, ou lancez `.\start.ps1`. Le lanceur :

- démarre ComfyUI, puis le backend, qui lance llama-server ou adopte celui qui tourne déjà, puis le frontend ;
- attend que chaque service réponde et ouvre le navigateur ;
- réutilise tout service déjà lancé, repéré à son port occupé ;
- écrit les journaux dans `data/logs/`.

**Ctrl+C** dans sa fenêtre arrête tout ce qu'il a lancé, llama-server compris. Si un service s'arrête de lui-même, le
lanceur affiche la fin de son journal et arrête les autres.

| Option | Effet |
| --- | --- |
| `-NoComfy` | Sans ComfyUI (pas de Pause & Forge) |
| `-NoLlama` | Sans llama-server local (usage Cloud) |
| `-NoBrowser` | N'ouvre pas le navigateur |
| `-Stop` | Arrête les services d'un lancement précédent, par exemple si la fenêtre a été fermée |

**À la main**, dans l'ordre :

```bash
# 1. (optionnel) ComfyUI, pour la forge
cd tools/ComfyUI && ../../.venv/Scripts/python main.py --port 8188

# 2. Backend : il lance llama-server lui-même si LLAMA_SERVER_AUTOSTART=true
.venv/Scripts/python -m uvicorn backend.main:app --port 8000

# 3. Frontend
cd frontend && npm run dev
```

Ouvrez ensuite **<http://localhost:5173>**. Le serveur de développement relaie `/api` vers le backend sur le port 8000.
La variable `VITE_API_TARGET` permet de viser un autre port.

Pour une version de production du frontend : `npm run build`.

### 1.9 Tests

```bash
# Backend : tests unitaires et d'intégration, moteurs simulés
.venv/Scripts/python -m pytest --ignore=tests/e2e

# Frontend : composants (Vitest)
cd frontend && npm run test

# Navigateur réel (Playwright) : le backend réel et des moteurs simulés démarrent tout seuls
cd frontend && npm run test:e2e

# Banc d'essai sur moteurs réels : llama-server, bge-m3 et Kokoro doivent être disponibles
E2E_REAL=1 .venv/Scripts/python -m pytest tests/e2e -s
```

Les rapports de chaque jalon (commandes exactes, résultats, couverture) se trouvent dans `roadmap/v1/` (historique `M0..M9`) et `roadmap/v2/` (`v2.0/`, `v2.1/`).

---

## 2. Fonctionnement

### 2.1 Le récit et son graphe de branches

**Une partie est un arbre, pas une conversation.** Chaque tour (votre action et la réponse du narrateur) devient un
nœud du graphe (onglet **Arbre** du Visual Novel, ou colonne de gauche de la vue Studio). Un nœud n'est jamais réécrit. Corriger ou rejouer crée toujours une
nouvelle branche, si bien qu'aucune version de l'histoire ne se perd.

- **Narration en direct.** Le texte s'affiche au fil de son écriture. Les répliques des personnages sont séparées de la
  narration, ce qui permet de leur donner une voix et un visage.
- **Quick-Load.** Cliquer sur n'importe quel nœud du graphe y ramène instantanément la partie. L'état du monde, les
  intentions des personnages, la scène affichée et la musique reviennent tels qu'ils étaient à ce moment précis.
- **Fork.** Depuis un nœud passé, on joue une autre action : une nouvelle branche part de là et l'ancienne reste
  intacte.
- **Édition.** Modifier un message ou une réponse crée une variante, sans écraser l'original.
- **Multi-Roll.** Le moteur génère plusieurs suites possibles du même tour en parallèle (2 en local, 3 ou plus en
  Cloud). Vous gardez celle qui vous plaît, et les autres restent explorables.
- **State Diff.** Ce comparateur met deux branches côte à côte et montre ce qui diverge dans l'état du monde : qui
  sait quoi, qui est blessé, quel objet a changé de mains.
- **Méta-pins.** Un fait important repéré dans une branche (un nom, une révélation, une règle du monde) peut être
  épinglé. Il sera alors rappelé au narrateur à chaque tour, quelle que soit la branche suivie.
- **Verrou de cohérence.** Tant que la mise à jour du monde du tour précédent n'est pas terminée, Fork et Multi-Roll
  sont temporairement bloqués. On ne bifurque ainsi jamais depuis un état incomplet.

### 2.2 L'équipe d'agents

Derrière le narrateur, plusieurs agents interviennent à chaque tour. Chacun s'active ou se coupe à chaud dans le
panneau Modules (§ 2.8).

| Agent | Ce qu'il fait pour le joueur |
| --- | --- |
| **Sublimateur** | Réécrit une action brève (« je frappe à la porte ») dans le style littéraire de la scène. Vous relisez et modifiez la proposition avant de l'envoyer, ou vous la contournez. |
| **Narrateur** | Raconte la suite de l'histoire et fait parler les personnages. |
| **Critic** | Relit chaque réponse avant validation. Il rejette les incohérences (contradiction avec le monde établi), le *godmoding* (le narrateur qui décide à votre place) et les personnages qui trahissent leurs intentions. En cas de rejet, la réponse est régénérée et le brouillon refusé reste consultable. La voix attend toujours son verdict avant de parler. |
| **Gestionnaire du monde** | Après chaque tour, note ce qui a changé : lieux, objets, relations, blessures, changement de scène. Il travaille en arrière-plan sans bloquer la partie. |
| **Directeur de Tension** | Mesure le rythme de l'histoire (calme, montée, climax) et glisse au narrateur des consignes pour relancer ou apaiser l'intrigue. Cette tension influence aussi la musique. |
| **Mémoire** | Retrouve dans les tours passés les extraits pertinents pour la situation présente, comme un PNJ croisé il y a longtemps ou une promesse oubliée. Elle ne cherche **que dans la branche en cours** : un événement d'une branche abandonnée ne « fuit » jamais dans une autre. Détails au § 2.3. |

### 2.3 Mémoire des personnages : qui sait quoi

La mémoire ne se contente pas de retrouver ce qui ressemble à la situation : elle respecte **ce que chaque personnage a
réellement vécu**.

- **Témoins.** Chaque souvenir retient les personnages présents au moment des faits. Les présences sont déduites de la
  scène elle-même (entrées, sorties, répliques), même si le gestionnaire du monde en oublie un. Un PNJ ne « se
  souvient » que de ce dont il a été témoin. Exemple : Mara vous confie un secret dans la ruelle, en l'absence de
  Julien. Si vous interrogez ensuite Julien seul dans sa boutique, ce secret ne lui revient jamais. Un événement public
  reste connu de tous.
- **Points de vue.** Pour un événement marquant, chaque PNJ présent en garde sa propre lecture, biaisée par ses
  objectifs. Julien peut y voir une menace pour son commerce là où Mara y voit une occasion. Seuls les personnages en
  scène font remonter leur point de vue : Julien n'a jamais accès à la lecture intime de Mara.
- **Pas de bruit.** Un souvenir n'est rappelé que s'il est vraiment pertinent : proche par le sens, et partageant des
  mots ou des noms avec la situation. Une question anodine (« quelle heure est-il ? ») ne fait remonter aucun souvenir
  parasite. Les entités et objets clés sont reliés entre eux, si bien qu'un souvenir peut en appeler un autre qui lui
  est directement lié.
- **Pas de radotage.** Ce qui vient de se passer figure déjà dans l'historique récent : ce n'est jamais répété sous
  forme de souvenir. Un souvenir qui vient d'être rappelé se met en sommeil pendant deux tours, sauf si vous le nommez
  explicitement. Un PNJ ne ressasse donc pas la même rancœur à chaque réplique.
- **Sommeil profond.** Quand deux souvenirs racontent la même chose, ils fusionnent en un seul, sans perdre de
  détail. Quand un PNJ change d'avis sur un sujet marquant, sa mémoire garde la trace de cette évolution d'arbitrage :
  avant, il pensait ceci ; maintenant, il pense cela. Ce ménage ne vaut que pour la branche où il a lieu : en revenant à
  un point antérieur du graphe, on retrouve les souvenirs d'origine, intacts.

Tout ce travail tourne sur le processeur et ne prend aucune mémoire à la carte graphique. Rien n'est à configurer à la
création d'un personnage : témoins et points de vue apparaissent d'eux-mêmes en jouant.

### 2.4 Personnages, agendas cachés et Hand-off

**L'éditeur d'entités** sépare trois couches pour chaque personnage :

- **Invariants** : ce qui ne change jamais (identité, apparence, caractère profond) ;
- **Variables** : ce qui évolue au fil du jeu (humeur, santé, possessions, relations) ;
- **Agendas cachés** : les objectifs secrets du PNJ (trahir, protéger, fuir…), avec une jauge de progression et un
  seuil de déclenchement.

Les PNJ ne se contentent donc pas de réagir : ils **poursuivent leurs propres buts**. À chaque tour, le gestionnaire
du monde fait avancer ces jauges selon ce qui s'est passé. Quand un seuil est atteint, le personnage passe à l'acte.
Le Critic veille à ce que le narrateur ne fasse jamais agir un personnage contre ses intentions.

**Forger avec l'IA.** À partir d'un simple pitch (« un port pluvieux où une contrebandière veut empoisonner
l'aubergiste qui la fait chanter »), le forgeur intégré compose un monde de départ, les PNJ demandés (apparence, traits
contrastés, état initial, agendas cachés) et une accroche d'ouverture. Un premier agent conçoit le scénario ; un second
le relit selon les règles du jeu (pas de liste là où l'état doit rester modifiable, au moins un agenda par PNJ, pas de
doublon) et le fait corriger une fois si besoin. Vous prévisualisez le résultat et pouvez le retoucher, puis un clic
fait entrer tous les personnages dans la scène d'un seul coup. Tout tourne sur le LLM local.

**Hand-off.** Certaines tâches lourdes dépassent ce qu'un modèle local fait bien : créer un personnage riche, imaginer
un arbre d'intrigues, refondre le lore. Pour celles-ci, un clic exporte un « paquet » de contexte prêt à être collé
dans un assistant externe plus puissant. La réponse se réimporte ensuite dans le jeu, après validation de son format.
Ce mode reste disponible à côté du forgeur intégré.

### 2.5 L'inspecteur X-Ray

L'inspecteur (onglet **X-Ray**, ou colonne de droite de la vue Studio) montre ce que le moteur « pense » :

- le prompt exact envoyé au modèle, découpé en blocs colorés (règles, mémoire, personnages, historique…) avec le nombre
  de tokens de chaque bloc ;
- l'état du monde et les agendas des PNJ au nœud affiché ;
- les verdicts du Critic et les brouillons rejetés ;
- la trace des agents (changements apportés au monde, consigne de rythme, musique choisie) ;
- l'onglet **Mémoire** :
  - les souvenirs rappelés pour ce tour, avec la raison de leur rappel (sens et mots partagés, ou lien vers une entité),
    leur score et les points de vue des personnages présents ;
  - combien de souvenirs ont été écartés parce qu'encore visibles dans l'historique, mis en sommeil ou fusionnés.

L'état peut aussi y être **corrigé à la main** : rendre un objet, soigner un personnage, ajuster une jauge. Ces
corrections créent un nouveau nœud, comme toute autre modification.

### 2.6 Voix, scène et forge d'assets

- **Voix (TTS).** Chaque réplique est lue avec la voix associée à son personnage, et la narration avec la voix du
  narrateur. La synthèse est locale, sur le processeur, et n'occupe pas la carte graphique. Un lecteur permet de mettre
  en pause, de passer une réplique ou de tout arrêter.
- **Scène Visual Novel.** La scène affiche le décor du lieu courant et les sprites des personnages présents, dont
  l'expression suit l'émotion de leur réplique (neutre, méfiant, amusé, tendu…). Un personnage est toujours affiché et
  doublé sous son nom, même si le modèle le désigne par un identifiant technique.
- **Bruitages.** Quand le narrateur évoque un son ponctuel (une porte qui grince, des pas sur les pavés, des verres qui
  trinquent, un feu qui crépite), le moteur choisit le bruitage le plus proche dans sa banque et le joue. La banque est
  locale et extensible : déposez vos propres fichiers et décrivez-les dans `data/audio/sfx/manifest.json`. Sans
  fichier, un bruitage est synthétisé à la volée. Jusqu'à quatre sons peuvent se superposer. Un même bruitage n'est pas
  répété en rafale. Le volume est réglable à part, et les bruitages ne baissent pas la musique.
- **Pause & Forge.** Ce bouton génère les images et la musique manquantes **sur votre propre machine**. Comme le LLM
  et le générateur ne tiennent pas ensemble en mémoire vidéo, le moteur :
  1. met le LLM en pause et libère la carte graphique ;
  2. génère les éléments demandés : sprites (une expression par émotion, fond détouré), décor de la scène, boucle
     musicale ;
  3. relance le LLM et reprend la partie là où elle en était.

  La fenêtre de forge propose d'office les personnages et le décor qui manquent à la scène, et suit chaque étape en
  direct. Une partie de 30 secondes de musique se forge en une dizaine de secondes. Avec le redémarrage du LLM, il faut
  compter environ 30 secondes au total.

### 2.7 Musique d'ambiance adaptative

La musique suit l'histoire **sans intervention**.

- **Choix de la piste.** À chaque changement de scène, le moteur compare la description du lieu aux pistes de la
  bibliothèque (titre et mots-clés) et retient celle qui correspond le mieux. Il tient aussi compte du niveau de
  tension : une même taverne ne sonne pas pareil au calme et pendant une rixe.
- **Stabilité.** Une piste qui convient encore n'est pas remplacée pour un écart minime : la musique ne saute pas d'un
  morceau à l'autre à chaque tour. Elle ne change que lorsque la scène change réellement ou que la tension franchit un
  palier (calme → tendu → climax).
- **Transitions.** Le changement de piste se fait par un fondu enchaîné de 2,5 secondes, et les boucles s'enchaînent
  sans coupure.
- **Auto-ducking.** Quand un personnage parle, la musique baisse automatiquement puis remonte en douceur à la fin de la
  réplique. Ce comportement se désactive dans la barre musique.
- **Navigation.** Revenir à un nœud passé remet la musique qui y jouait. Une scène sans piste adaptée reste
  silencieuse.
- **Bibliothèque.** Elle combine des pistes globales, valables pour toutes les parties, et des pistes de campagne
  forgées avec Pause & Forge à partir de la scène courante et d'un style libre (« piano mélancolique, pluie douce »).
  La barre musique affiche le titre en cours et règle un volume indépendant de celui des voix, conservé d'une session à
  l'autre.
- **Choix manuel.** La barre musique bascule entre **Auto** (la musique suit l'histoire) et **Manuel** : vous
  choisissez alors une piste dans la bibliothèque, et elle reste en place quoi qu'il arrive dans le récit.

### 2.8 Interface, modules et campagnes

- **Visual Novel plein écran.** Au lancement, le jeu occupe tout l'écran, comme un vrai Visual Novel :
  - la scène (décor et personnages) sert de fond ;
  - une boîte de dialogue en bas affiche le tour en cours, réplique par réplique, avec le nom du personnage qui parle.
    Ses flèches feuillettent les répliques, et des boutons permettent d'écouter, d'épingler, de modifier ou de créer
    une branche ;
  - un dock d'onglets donne accès aux outils sans encombrer l'écran : **Log** (tout l'historique, avec recherche),
    **Arbre** (sessions et branches), **Entités**, **Forge**, **Campagnes**, **X-Ray**, **Audio**, et **Mode** pour
    passer en vue Studio. Les outils s'ouvrent dans des fenêtres ou des panneaux translucides, qui se referment avec
    `Échap` ou d'un clic à côté.
- **Mode Flemme (4 choix).** Une case de la barre de saisie fait apparaître, à chaque tour, quatre propositions
  d'action, toujours rangées sur les mêmes axes pour que vous sachiez quoi attendre :
  - **Raison** : observer, questionner, négocier ;
  - **Empathie** : rassurer, chercher un terrain d'entente ;
  - **Audace** : confronter, exiger ;
  - **Détour** : esquiver, bluffer, changer de sujet.

  Un clic sur une carte joue l'action immédiatement. Le crayon (ou un clic droit) la recopie dans la zone de saisie
  pour la retoucher ou la **Sublimer** avant envoi. La saisie libre et l'Initiative PNJ restent toujours accessibles.
  Les propositions viennent du gestionnaire du monde. S'il est coupé, des propositions de secours prennent le relais,
  si bien que le mode Flemme ne tombe jamais en panne.
- **Thèmes.** Chaque thème existe en mode **clair** ou **sombre** :
  - **Chronique JRPG**, le Visual Novel plein écran (par défaut) ;
  - **Classique**, la vue Studio en trois colonnes (graphe, récit, inspecteur), pour qui préfère tout voir à la fois.

  Le choix est mémorisé. Pour ajouter vos propres thèmes, déposez un fichier `.json` dans `data/themes/` : il apparaît
  dans le sélecteur sans modifier le code.
- **Panneau Modules.** Chaque agent et chaque couche multimédia (Sublimateur, Critic, gestionnaire du monde, Directeur
  de Tension, voix, visuels, musique, bruitages) s'active ou se coupe à chaud, en pleine partie. Le **mode pur** coupe d'un coup
  tout ce qui est optionnel pour ne garder que le narrateur : utile pour comparer, ou sur une machine modeste.
- **Local ou Cloud.** Chaque module peut tourner sur le LLM local ou chez un fournisseur Cloud (OpenAI, OpenRouter,
  Anthropic, Gemini), selon vos clés. Si un fournisseur tombe en panne à répétition, le moteur cesse de le solliciter
  quelque temps et bascule sur le fournisseur de secours prévu pour ce module dans la matrice de routage, sans
  interrompre la partie.
- **Campagnes.** Une campagne regroupe son univers, ses personnages, tout son arbre de branches et ses assets. Elle
  s'**exporte en un fichier `.zip`** et se **réimporte** ailleurs : sur une autre machine, ou en double sur la même,
  sans conflit avec l'originale.

---

## 3. Structure du dépôt

```text
backend/        API FastAPI, pipeline des tours, agents, mémoire, multimédia
config/         Matrice de routage des modules (local / Cloud)
grammars/       Grammaires de sortie contrainte du LLM
frontend/       Interface React (Vite, Vitest, Playwright)
tests/          Tests backend (pytest) et banc d'essai sur moteurs réels (tests/e2e)
roadmap/        Feuille de route, spécifications, sprints (v1/, v2/v2.0/, v2/v2.1/) et archives d'audit
models/         Modèles locaux (non versionné)
tools/          llama.cpp, ComfyUI (non versionné)
data/           Sauvegardes, mémoire, assets, thèmes externes (non versionné)
```
