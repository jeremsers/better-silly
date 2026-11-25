# Spécifications Fonctionnelles — Moteur d'Orchestration Narratif & Expérimental (v2.0.0 — Civilizational Seed)

*Bible vivante des fonctionnalités — Architecture système découplée, graphe de causalité, mémoire épistémique, noyau cognitif neuro-symbolique CPU & protocole d'audit modulaire*

> **Document de suivi (« Bible des fonctionnalités »).** Renommé de `specs_v1.6.1.md` vers `specs_v2.0.0.md` lors du
> passage en version **`v2.0.0-civilizational-seed`** (succédant à `v1.4.0-extensions` / M9). Ce fichier consolide
> l'intégralité des jalons `M0` à `M9` ainsi que l'architecture `v2.0.0` (§ 5.8, § 8.11, § 9.11) alimentée depuis les
> documents de référence `docs/specs_v2.0.0_civilizational_seed.md` et `docs/backlog_v2.0.0.md` (archives figées dans
> `tech_specs/v2.0.0-civilizational-seed/` ; rapports d'audit automatisés classés par version dans `tech_specs/audit/`).
> Les statuts de la Section 8 sont mis à jour (`[ ] À faire` → `[x] Terminé`) au fil des tickets validés.

---

## 1. Vision & Philosophie du Système

### 1.1 Objectif Général

Le système vise à dépasser les limites structurales des interfaces d'exécution monolithiques (ex. SillyTavern,
KoboldAI) en remplaçant la gestion de contexte linéaire par un orchestrateur modulaire à haute granularité. Ce moteur
est conçu spécifiquement pour l'exploration systémique, le branching narratif complexe et l'émergence de comportements
non déterministes guidés par des contraintes explicites.

### 1.2 Changement de Paradigme

Le moteur repose sur une architecture distribuée à agents découplés. La responsabilité narrative est répartie entre
plusieurs instances spécialisées plutôt que confiée à un modèle unique chargé de traiter simultanément l'interprétation
du rôle, le suivi de l'état du monde, la correction syntaxique et le maintien des contraintes applicatives.

- **Agent Narrateur** : Focalisé exclusivement sur le style, la voix littéraire et le dialogue.
- **Agent Critic (Auditeur)** : Dédié au contrôle qualité et au respect des contraintes physiques/comportementales.
- **Sidecar de Cohérence** : Déchargé du flux principal pour la mise à jour asynchrone du World State.
- **Moteur d'Immersion** : Rendu multimodal dédié (génération audio et visuelle réactive).

### 1.3 Target Hardware & Enveloppe d'Exécution

Le moteur est dimensionné pour une exécution locale complète sans dépendance vers des API cloud externes.

- **Cible matérielle principale** : GPU 16 Go VRAM (~15,2 Go réellement exploitables sous environnement Windows, ex.
  NVIDIA RTX 4070 Ti Super).
- **Stratégie de découpage VRAM** :
  - Exécution du modèle unique multi-rôles (LLM Narratif / Critic / World Updater / Sublimator) en quantification GGUF
    (ex. 14B à 26B quantifié Q4_K_M ou IQ4_XS).
  - Empreinte VRAM totale strictement contenue dans **13,8 Go VRAM max** (KV Cache q8_0, `--parallel 2 --ctx-size 24576`,
    soit 12 288 tokens/slot) sur les ~15,2 Go réellement exploitables sous Windows.
  - Exécution des modules secondaires (TTS local, modèles d'embeddings, générateur d'arrière-plans low-step) sur threads
    d'arrière-plan ou déchargement dynamique VRAM/RAM.

> **Amendement acté (Gate Review M4, 2026-11-15).** `--swa-full` est **exclu par défaut** (`LLAMA_SWA_FULL=false`) sur
> GPU 16 Go sous Windows. Mesuré sur RTX 4070 Ti SUPER avec gemma-4-26B-A4B IQ4_NL : l'option porte la VRAM à
> 15,9/16,4 Gio et fait déborder le KV cache en mémoire partagée (préremplissage ≈ 160 tok/s, génération 18 – 29 tok/s,
> tours de 51 à 93 s). Sans elle, l'enveloppe reste contenue (préremplissage 4 200 – 4 500 tok/s, génération ≈ 105
> tok/s, tour complet < 10 s) ; la réutilisation du Prefix Cache est alors partielle sur les couches à fenêtre glissante
> (SWA), ce qui reste nettement plus rapide que le débordement.

### 1.4 Modularité Totale & Agnosticisme de Substrat (Hybride Local / Cloud)

Chaque module fonctionnel (A à F) est conçu comme un composant indépendant doté d'une interface d'entrée/sortie
standardisée (contrats JSON stricts). Tous les modules sont activables ou désactivables à la volée, et routables
indifféremment vers un moteur local (llama-server / Ollama) ou vers un connecteur externe Cloud (API compatibles OpenAI,
Anthropic, Gemini, OpenRouter, etc.).

---

## 2. Architecture de Données : Le Graphe d'États Atomiques (Save Scumming Natif)

### 2.1 Structure en Graphe Orienté Acyclique (DAG) & Découplage de l'État

L'ensemble de la session narrative est stocké sous la forme d'un Directed Acyclic Graph (DAG). Chaque intervention de
l'utilisateur, initiative PNJ ou modification d'état génère un nœud immuable (Snapshot) pointant vers un nœud parent
unique. Les nœuds portent des métadonnées strictes : `node_type` (valeurs : `'turn'`, `'state_override'`,
`'npc_initiative'`) et `sidecar_status` (valeurs : `'pending'`, `'committed'`, `'failed'`). Les nœuds de type
`'state_override'` ainsi que le nœud racine initial reçoivent systématiquement une chaîne vide `""` dans la colonne
`assistant_output`.

Afin d'éviter tout blocage de l'interface utilisateur, l'état du monde et les agendas sont découplés de la table des
nœuds et enregistrés de manière asynchrone dans la table `node_states` (liée en 1:1 à `nodes.node_id`). Le texte validé
est immédiatement écrit dans `nodes`, tandis que le Sidecar (Module E) traite les modifications d'état en arrière-plan,
basculant `sidecar_status` à `'committed'` une fois l'écriture effectuée. Tant que `sidecar_status == 'pending'`, les
actions de Fork et Multi-Roll sont temporairement verrouillées.

| Composant | Description Technique | Rôle dans l'Orchestrateur |
|---|---|---|
| `node_id` | String (UUID v4) | Identifiant unique et immuable du nœud. |
| `parent_id` | String (UUID v4) / Null | Point de rattachement dans le DAG (null pour la racine). |
| `node_type` | String | Type de nœud (`'turn'`, `'state_override'`, `'npc_initiative'`). |
| `sidecar_status` | String | Statut d'écriture de l'état (`'pending'`, `'committed'`, `'failed'`). |
| `branch_label` | String | Tag optionnel d'identification de la branche (ex. `"Test_Trahison"`). |
| Input Brut | String | Saisie utilisateur (peut être nulle si `node_type = 'npc_initiative'`). |
| Input Sublimé | String | Texte enrichi par le Sublimateur de Prompt (Module B). |
| Output Validé | String | Réponse enregistrée de façon immuable dans `nodes`. |
| `node_states` Table | Object (JSON Schema) | Table liée en 1:1 contenant `world_state_json` et `npc_agendas_json` mis à jour par le Sidecar. |
| Metadata (X-Ray) | Object | Prompts assemblés, tokens par bloc, brouillons et logs d'audit du Critic. |

### 2.2 Isolement de la Mémoire Vectorielle (RAG)

Pour éviter la pollution mémorielle (cross-branch contamination) lorsqu'un utilisateur navigue entre plusieurs branches
parallèles du DAG, le moteur vectoriel applique un filtrage strict lors du requêtage RAG.

```text
[Racine: Nœud 0]
      │
      ├─── [Branche A: Nœud 1A] ─── [Nœud 2A] (Filtre Ancestral: 0, 1A, 2A)
      │
      └─── [Branche B: Nœud 1B] ─── [Nœud 2B] (Filtre Ancestral: 0, 1B, 2B)
```

Chaque embedding inséré dans la base vectorielle est associé à l'identifiant du nœud où il a été généré. Lors de la
récupération d'un contexte pertinent pour le nœud courant $N_x$, la recherche vectorielle applique une clause de
filtrage basée sur la liste ordonnée des identifiants d'ancêtres `ancestor_ids` de $N_x$. Les fragments d'informations
appartenant à des branches scissionnaires sont totalement invisibles pour la branche active.

---

## 3. Modules Fonctionnels & Pipeline d'Exécution

```text
                 PIPELINE D'EXÉCUTION DU TOUR NARRATIF

[User Input] ──► [Module B: Sublimateur] ──► [Module C: Assemblage Prompt]
                                                          │
                                                          ▼
[Rendu Visual/Audio] ◄── [Module F: Multimodal] ◄── [Modèle Narratif Principal]
                                                          │
                                                          ▼
                                             [Module D: Critic (Auditeur)]
                                                          │
                                                  (Valide / Corrige)
                                                          │
                                                          ▼
                                             [Module E: World State Updater]
```

### 3.1 Module A — Éditeur d'Entités & d'Agendas

Le module A gère la persistance et la structure des entités peuplant l'univers narratif. Il impose une dissociation
stricte entre la structure comportementale fixe et l'état évolutif.

- **Invariants (Structure Fixe)** : Core personality, traits profonds, registres syntaxiques et lexicaux autorisés,
  lignes rouges éthiques ou comportementales, biais cognitifs structurels.
- **Variables Mutables (Stateful)** : Vecteurs d'état émotionnel (ex : `peur: 0.4`, `colere: 0.1`), niveau de méfiance
  envers l'utilisateur, position géographique actuelle, blessures physiques.
- **Agendas Cachés (PNJ)** : Vecteurs d'intention invisibles pour l'utilisateur. Chaque PNJ tente de faire progresser
  un ou plusieurs objectifs personnels au cours des interactions, garantissant un comportement proactif et une
  résistance logique face aux tentatives de manipulation de l'utilisateur.
- **Forgeur d'Entités (Création assistée par agents)** : Utilisation du pipeline interne (expansion dialectique +
  Critic de conception + branching) à partir d'une graine minimale pour générer des fiches orientées vers l'émergence
  imprévue (injection de fractures internes, biais cognitifs, agendas cachés et variantes de gravité).
- **Externalisation & Import/Export par Prompt-Package (Hand-off SOTA)** : Capacité à exporter en un clic le contexte
  et le schéma JSON strict de n'importe quel module ponctuel (en priorité le Module A pour la création d'entités
  complexes ou le Worldbuilding initial) sous forme de "Prompt-Package autonome" prêt à être copié-collé dans un agent
  SOTA externe (interface web ou API), puis réimporté et validé par schéma dans le moteur local.

### 3.2 Module B — Sublimateur de Prompt (Pre-Processor)

Ce module optionnel intercepte les entrées utilisateur fragmentaires, de type télégraphique ou purement
intentionnelles (ex : *"Je lui demande la clé en menaçant de brûler son magasin"*), pour les transformer en prose
littéraire complexe et immersive.

- **Alignement de Registre** : Analyse le ton de la scène courante et génère une formulation enrichie intégrant
  description d'actions, langage corporel et sous-entendus.
- **Interface de Validation** : L'utilisateur conserve la possibilité de relire, modifier ou rejeter le texte sublimé
  avant d'engager l'exécution de la boucle d'inférence principale.

### 3.3 Module C — Assemblage de Contexte & Directeur de Tension

**Construction Déterministe & Optimisation du Prefix Cache**

Afin de maximiser l'efficacité du Prefix Caching de llama-server, le prompt réorganise ses éléments en plaçant le socle
fixe et semi-statique en tête de contexte, et les directives dynamiques spécifiques au rôle en toute fin :

1. **Socle Préfixe Commun — Univers & Invariants PNJ** : Fiches de personnalité et règles générales de l'univers.
2. **Socle Préfixe Commun — World State JSON** : Contextualisation exacte de l'environnement au tour T-1.
3. **Socle Préfixe Commun — RAG Ancestral & Meta-Pins** : Extraits mémoriels pertinents filtrés par la lignée du nœud.
4. **Socle Préfixe Commun — Historique Récent** : K derniers tours de la branche active.
5. **Directives Dynamic-Tail — Pacing & Directives Systématiques** : Directives de rythme du Directeur de Tension.
6. **Directives Dynamic-Tail — Directive de Rôle** : Tag explicite de rôle en fin de prompt
   (`[ROLE: NARRATOR | CRITIC | SUBLIMATOR | WORLD_UPDATER | PACING]`).
7. **Directives Dynamic-Tail — Input du Tour** : Saisie utilisateur (sublimée ou brute), ou vide en cas d'initiative
   PNJ (`node_type = 'npc_initiative'`).

> **Amendement acté (Gate Review M3, 2026-11-15).** Le Directeur de Tension dispose de son propre rôle `[ROLE: PACING]`, routé
> par le module `module_c_pacing` (Slot 1, grammaire `pacing_directive.gbnf`, verdict
> `{"stagnation": bool, "npc_initiative": bool, "directive": str | null}`). Comme le Critic et le World Updater, il
> reçoit le dernier tour (`candidate_output`) uniquement au Bloc 7 ; sa consigne est injectée au Bloc 5 du tour suivant.

> **Amendement acté (Gate Review M4, 2026-11-15) — Encadrement par le template de chat.** Les prompts envoyés au
> llama-server local (`/completion`) sont automatiquement encadrés par le template de chat du modèle chargé : le
> connecteur l'obtient une seule fois via `POST /apply-template` (message sentinelle,
> `chat_template_kwargs: {"enable_thinking": false}`), le met en cache puis l'applique localement à chaque appel. Le
> préfixe du template étant constant, les Blocs 1 à 4 restent identiques d'un rôle à l'autre et le Prefix Cache est
> préservé. Le template mis en cache est oublié à chaque relance de llama-server (`reset_template()`, Pause & Forge).
> Réglages : `LLAMA_CHAT_TEMPLATE=true`, `LLAMA_ENABLE_THINKING=false`.

**Directeur de Tension (Pacing Controller)**

Un algorithme analyse l'évolution de la scène (nombre de tours sans changement de lieu, stabilité du World State,
niveau d'intensité dramatique). Si la scène stagne, le Directeur de Tension déclenche un tour d'initiative PNJ (avec
`user_raw_input` nul et `node_type = 'npc_initiative'`) ou injecte des instructions silencieuses de rupture
environnementale au modèle narratif.

### 3.4 Module D — Boucle de Rétroaction Synchrone (Critic / Auditeur)

Avant la validation définitive, la génération du Narrateur est soumise à une boucle d'audit synchrone optimiste
assurée par l'agent Critic.

- **Grille d'Évaluation** :
  - *Sycophancy & Out-of-Character* : Le PNJ cède-t-il trop facilement aux exigences de l'utilisateur sans
    justification psychologique ?
  - *Godmoding* : Le modèle a-t-il décrit des actions, pensées ou dialogues à la place de l'utilisateur ?
  - *Cohérence Physique* : Le texte respecte-t-il les contraintes enregistrées dans le World State (ex : utiliser une
    main valide, présence dans la pièce) ?
- **Streaming Optimiste & Rebouclage** : Le Narrateur streame immédiatement sa réponse en direct vers l'UI, affichant
  un badge temporaire "Audit Critic en cours...". La synthèse TTS reste en attente du verdict Critic (~150 ms). En cas
  d'invalidation (`pass: false`), le synthétiseur TTS ne démarre pas et l'UI bascule de manière fluide en affichant une
  notification "Correction de cohérence appliquée", tout en procédant à la réécriture. Le brouillon initial rejeté est
  précieusement conservé dans l'inspecteur X-Ray à des fins d'audit.

### 3.5 Module E — Sidecar de Cohérence (World State Updater)

Une fois le message narratif validé par le Critic et validé à l'écran, le Sidecar de Cohérence (Module E) s'exécute de
façon asynchrone en arrière-plan pendant la lecture de l'utilisateur.

- **Extraction d'Événements** : Analyse le message validé et l'input utilisateur pour extraire les modifications
  factuelles survenues.
- **Mise à Jour JSON Merge Patch (RFC 7396)** : Le Sidecar calcule les modifications du monde sous forme de JSON Merge
  Patch (RFC 7396) validé par Pydantic. L'état résultant est écrit dans la table `node_states`, faisant passer
  `sidecar_status` de `'pending'` à `'committed'`. Si l'utilisateur effectue des modifications manuelles sur des
  entités en cours de partie dans l'éditeur X-Ray, ces surcharges sont enregistrées dans
  `world_state_json.entities_overrides` sans altérer `entities.initial_state_json`.
- **Performance** : En déportant cette tâche lourde d'extraction de données structurées hors du flux d'inférence
  synchrone, le temps de réponse perçu par l'utilisateur reste minimal.

### 3.6 Module F — Multimodalité Légère (Visual Novel & Audio)

Afin de renforcer l'immersion tout en conservant une fluidité maximale :

- **Text-to-Speech (TTS) Dynamique** : Utilisation d'un moteur TTS local CPU. Le flux narratif est segmenté via des
  structures JSONL streamables et synthétisé dès validation du Critic.
- **Pipeline Visual Novel par Prégénération Modulaire de Sprites (Layered / Paper-Doll Assets)** :
  - *Phase Offline ("Asset Factory" via ComfyUI headless)* : Génération préalable d'un squelette/buste détouré sur fond
    transparent avec seed/IP-Adapter verrouillé, d'une matrice d'expressions faciales (neutre, méfiant, agacé, amusé,
    surpris, tendu, hostile), de variantes de tenues et de décors d'ambiance floutés. Zéro consommation VRAM pendant
    le jeu.
  - *Pilotage Temps Réel par Flux JSONL* : La réponse du modèle est structurée sous la forme d'un flux JSONL streamable
    encadré par une grammaire GBNF légère (ex.
    `{"type": "stage"|"narration"|"dialogue", "char": "...", "emotion": "...", "outfit": "...", "pos": "...", "text": "..."}`).
    Chaque ligne JSONL pilote directement la mise en scène et la synthèse vocale.
  - *Rendu UI Agile* : Transitions d'entrée/sortie, assombrissement des interlocuteurs passifs, micro-animation
    verticale des sprites synchronisée sur la lecture TTS, et mécanisme de "Pause & Forge" permettant de régénérer ou
    créer un nouvel asset à la demande lors d'une bascule narrative majeure.

---

## 4. Mécaniques Avancées d'Exploration (Save Scumming Natif)

### 4.1 Fork & Quick-Load Instantané

L'architecture en DAG permet à l'utilisateur de cliquer sur n'importe quel nœud passé dans la vue chronologique pour
initialiser instantanément une nouvelle branche d'exploration. Le système charge le World State JSON exact et la
configuration d'agendas associée à ce nœud précis, évitant les incohérences liées aux annulations de texte classiques.

### 4.2 Multi-Roll Parallèle

Depuis un nœud donné, l'utilisateur peut déclencher un "Multi-Roll". L'orchestrateur lance simultanément $M$
générations parallèles (ex. $M=3$) depuis le même état source. Chaque génération peut appliquer des paramètres
d'inférence distincts (variations de température, ou instructions divergentes du Directeur de Tension). Les $M$
réponses apparaissent sous forme de choix de branches à explorer.

### 4.3 Comparateur de Branches (State Diff)

Le système intègre un outil de comparaison permettant de juxtaposer deux nœuds issus de trajectoires divergentes.
L'outil génère un diff visuel du World State JSON, mettant en évidence les altérations causées par les choix de
l'utilisateur :

```diff
   "relations": {
      "PNJ_Julien": {
-        "mefiance": 0.20,
+        "mefiance": 0.85,
-        "statut": "Allié"
+        "statut": "Hostile"
      }
   }
```

### 4.4 Méta-Extraction (Cross-Branch Knowledge)

Lorsqu'une branche d'exploration secondaire est abandonnée, l'utilisateur peut surligner un fait, une révélation ou
une information découverte dans cette branche et "l'épingler". Le moteur transforme cette information en une donnée de
connaissance méta-session que l'utilisateur peut réinjecter sous forme de mémoire intuitive ou d'indice dans la branche
principale.

---

## 5. Interface Utilisateur & Observabilité (Vue 3 Colonnes)

L'interface de contrôle est divisée en trois panneaux verticaux synchronisés, offrant une transparence totale sur les
opérations de l'orchestrateur.

```text
+-----------------------+----------------------------------+----------------------+
| COLONNE GAUCHE        | COLONNE CENTRALE                 | COLONNE DROITE       |
| (Navigation & DAG)    | (Flux Narratif & Audio/Visuel)   | (Inspecteur X-Ray)   |
|                       |                                  |                      |
| - Arbre interactif    | - Arrière-plan visuel d'ambiance | - Prompt brut réel   |
| - Liste des branches  | - Lecteur TTS & balisage vocal   | - World State JSON   |
| - Gestion Sauvegardes | - Flux des messages (édition)    | - Agendas des PNJ    |
| - Bouton Fork rapide  | - Input & Mode Sublimateur       | - Logs du Critic     |
+-----------------------+----------------------------------+----------------------+
```

### 5.1 Colonne Gauche — Navigation & Graphe de Causalité

- **Visualisation du DAG** : Arbre interactif sous forme de nœuds reliés par des arêtes, affichant la structure des
  branches narratives.
- **Indicateurs d'État** : Identification visuelle du nœud actif, des nœuds racines et des points de bifurcation.
- **Actions Rapides** : Boutons de création de fork, de suppression de branche, et d'épinglage pour la méta-extraction.

> **Amendement acté (Gate Review M2, 2026-11-14).** Aucune suppression physique de nœuds : l'immuabilité stricte du
> DAG prime. La « suppression de branche » est requalifiée en masquage / archivage visuel, repoussé hors MVP.

### 5.2 Colonne Centrale — Flux Narratif Immersion & Édition

- **Rendu d'Ambiance** : Arrière-plan visuel discret (généré dynamiquement) évoluant selon le lieu du World State.
- **Zone d'Échange** : Affichage du dialogue et de la narration avec contrôle de la synthèse vocale (TTS) intégrée au
  fil de lecture.
- **Édition Inline** : Possibilité de modifier directement le texte de n'importe quel message narratif ou utilisateur.
- **Barre d'Input** : Zone de saisie incluant le bouton de bascule vers le Module B (Sublimateur de Prompt) avant
  validation.

### 5.3 Colonne Droite — Inspecteur X-Ray (Observabilité Modulaire)

- **Prompt Viewer** : Visualisation du prompt exact transmis au modèle principal lors du dernier tour (avec coloration
  syntaxique des différents blocs d'assemblage).
- **Éditeur de World State JSON** : Affichage et modification "à chaud" du JSON représentant l'état du monde et les
  variables des entités.
- **Suivi des Agendas PNJ** : Vue détaillée des objectifs cachés des PNJ et de leur niveau d'accomplissement.
- **Logs d'Audit du Critic** : Historique des rejets, notes de correction et tentatives de régénération de la boucle
  synchrone.
- **Panneau de Contrôle des Modules** : Interrupteurs (toggles) permettant d'activer ou de désactiver à la volée chaque
  module de l'orchestrateur (Sublimateur, Critic, Pacing Controller, TTS, Visuals).

### 5.4 Système de Thèmes & Polarité Clair / Sombre (Jalon M6 — v1.1.0-themes)

> **Intégré à l'ouverture du sprint `v1.1.0-themes` (2026-11-16)** depuis `specs_themes_v1.1.0.md` (archivé dans
> `tech_specs/M6_v1.1.0-themes/`). Les valeurs retenues sont celles de l'ordre de sprint (Gate Playwright) lorsqu'elles
> diffèrent du document de sprint : teintes, Stage `44vh`, clé `better-silly.mode`, noms des tests, emplacement du
> sélecteur et chemins des captures. Le support des thèmes externes est conservé en 5e ticket (THEME-05).

**Architecture orthogonale à deux axes.** L'identité du thème (`data-theme` : couleurs d'accent, polices, liserés,
géométrie et mise en scène `layoutMode`) et la polarité de luminance (`data-mode="dark" | "light"`) sont
indépendantes, et portées par `<html>`. Aucun thème n'existe en double (`jrpg-dark` / `jrpg-light` interdits) :
- chaque thème déclare ses tokens **une seule fois** avec `light-dark(<clair>, <sombre>)` ;
- `:root[data-mode]` fixe `color-scheme: light | dark` ;
- les états dérivés (survol, bordures subtiles, fonds translucides) sont calculés par `color-mix(in oklch, …)`.

**Invariants.**
1. Les composants métier n'utilisent que des Design Tokens (`var(--…)`, ou les utilitaires Tailwind qui y sont
   adossés) ; aucune couleur codée en dur.
2. Seules les variantes structurelles s'appuient sur `layoutMode: 'feed' | 'vn'` : la hauteur du Stage, et le
   cartouche de locuteur avec l'indicateur de fin de réplique.
3. Tous les `data-testid`, rôles ARIA et raccourcis existants sont invariants pour toutes les combinaisons
   `(theme, mode)`.
4. Démarrage sans flash (zero-FOUC) : un script inline dans `frontend/index.html` restaure `(theme, mode)` avant le
   premier rendu React, à partir des clés `localStorage` `better-silly.theme` (défaut `classic`) et
   `better-silly.mode` (défaut `dark`).
5. Bascule à chaud instantanée, sans rechargement ni perte du flux SSE ou de la lecture TTS en cours.

**Registre déclaratif** (`frontend/src/themes/registry.ts`) :
`ThemeDefinition { id, label, description, layoutMode: 'feed' | 'vn', accentPreview: [fond, surface, accent],
isCustom? }`. L'état `(theme, mode)` est synchronisé dans `sessionStore` (`setTheme(id)`, `toggleColorMode()`).

**Contrat de tokens** (`frontend/src/styles/tokens.css`, surchargé par `frontend/src/styles/themes/<id>.css`) :

| Catégorie | Variables |
|---|---|
| Surfaces & fonds | `--bg-canvas`, `--bg-panel`, `--bg-elevated`, `--bg-input`, `--bg-overlay`, `--panel-blur` |
| Textes | `--text-primary`, `--text-secondary`, `--text-muted`, `--text-accent`, `--text-on-accent` |
| Typographie | `--font-ui`, `--font-narrative`, `--font-mono` |
| Bordures & relief | `--border-subtle`, `--border-strong`, `--border-accent`, `--radius-panel`, `--radius-card`, `--radius-bubble`, `--shadow-panel`, `--shadow-dialog` |
| Accents & états | `--accent-primary`, `--accent-hover`, `--accent-soft`, `--status-success`, `--status-warning`, `--status-danger`, `--status-danger-soft`, `--status-pending` |
| Inspecteur X-Ray | `--block-1` à `--block-7` |
| Mise en scène VN | `--stage-height`, `--stage-gradient-bottom`, `--stage-caption-bg`, `--stage-caption-text`, `--vn-nameplate-bg`, `--vn-nameplate-border`, `--vn-nameplate-text` |

**Thèmes de base.**
- **`classic`** (« Studio / Orchestrateur », défaut, `layoutMode: 'feed'`) :
  - sombre : ardoise neutre `#0f1117` / `#161922`, accents indigo ;
  - clair : studio lumineux `#f4f5f7` / `#ffffff` ;
  - Stage compact `220px`, bulles alignées (joueur à droite, récit à gauche).
- **`jrpg-vn`** (« Chronique JRPG / Visual Novel », `layoutMode: 'vn'`) :
  - sombre : bleu nuit saphir `#090d1a`, panneaux translucides (`backdrop-filter: blur(12px)`), double bordure et
    liserés or pâle `#e2b857` ;
  - clair : parchemin ivoire `#f6f1e3`, encre sépia `#2b2118`, bordures bronze / or vieilli `#9e7328` ;
  - Stage étendu `44vh` avec fondu dégradé vers le bas ;
  - chaque réplique (`dialogue`) est rendue en boîte VN, avec un **cartouche de nom** en surplomb haut-gauche et un
    indicateur animé de fin de réplique (`▼`) sur le dernier message actif ;
  - le texte narratif utilise `--font-narrative`, une police à empattement littéraire.

**Contrôles UI.** Le sélecteur compact `[Thème ▾] [☀ / ☾]` est placé dans la barre supérieure de l'application
(`Layout3Col`) :
- `data-testid="theme-switcher"` : liste des thèmes enregistrés (nom, description, pastilles `accentPreview`) ;
- `data-testid="color-mode-toggle"`, `aria-label="Basculer mode clair / sombre"`.

**Thèmes externes** (`data/themes/*.json`, THEME-05) :
- `GET /config/themes` expose les paquets valides selon `ThemePackageSchema` ;
- chaque token accepte une valeur CSS directe ou une paire `[clair, sombre]`, compilée en `light-dark()` ;
- un fichier invalide est ignoré et journalisé ;
- côté client, une feuille `:root[data-theme="<id>"]` est injectée dynamiquement et le thème est enregistré dans le
  registre avec `isCustom: true`.

### 5.5 Moteur BGM Adaptatif & Forge Musicale (Jalon M7 — v1.2.0-bgm)

> **Intégré à l'ouverture du sprint `v1.2.0-bgm` (2026-11-16)** depuis `specs_bgm_v1.2.0.md` (archivé dans
> `tech_specs/M7_v1.2.0-bgm/`). Les valeurs retenues sont celles de l'ordre de sprint (Gate M6) lorsqu'elles diffèrent
> du document de sprint : découpage des tickets, chemins des bibliothèques, ducking à 35 % (rampes 300 ms / 600 ms),
> composants `bgmPlayer.ts` / `BgmBar.tsx`, noms des tests. La validation Playwright du document est conservée en 5e
> ticket (BGM-05).

**Objectif.** Le triptyque immersif devient Décor + Sprite + Musique, sans entamer l'enveloppe VRAM du LLM :
- la piste est choisie sur CPU (bge-m3, 0 Mo de VRAM) à chaque changement de scène ou de palier de tension ;
- elle est jouée par un canal WebAudio dédié, avec crossfade, boucle sans coupure et atténuation pendant le TTS ;
- de nouvelles boucles se forgent à la demande pendant Pause & Forge (ComfyUI, ACE-Step).

**Invariants.**
1. Zéro VRAM en jeu : le moteur de résolution réutilise l'instance bge-m3 ONNX CPU de la mémoire RAG.
2. Dégradation gracieuse : aucune piste au-dessus du seuil de similarité, bge-m3 absent ou ComfyUI sans modèle audio
   ⇒ silence, sans bloquer le tour ni lever d'erreur bloquante.
3. Module `module_f_bgm` (profil `local_cpu_onnx`), interrupteur à chaud du panneau de contrôle, coupé en mode pur.
4. Portabilité : les pistes de session voyagent dans l'archive de campagne (MVP-02).

**Bibliothèques.**
- **Globale partagée** : `{ASSETS_DIR}/bgm/global/`, manifeste `index.json`. Fichiers servis par
  `GET /assets/bgm/{path}`, avec contrôle anti-traversée.
- **De session** : `{ASSETS_DIR}/{session_id}/bgm/`, manifeste `index.json`. Fichiers servis par
  `GET /assets/files/{session_id}/bgm/{file}`. Ces pistes sont prioritaires à score égal.

Formats acceptés : `.ogg`, `.wav`, `.mp3`, `.flac`.

**Entrée de manifeste** (`BgmTrackMetadata`) :

```json
{
  "track_id": "bgm_boutique_nuit_pluie",
  "title": "Boutique de Julien — Pluie nocturne",
  "file": "bgm_boutique_nuit_pluie.ogg",
  "tags": "melancholic piano, soft rain ambience, nocturnal shop, calm mystery, instrumental loop",
  "tension_range": [0.0, 0.45],
  "duration_s": 32.0,
  "loopable": true,
  "source": "comfyui_ace_step",
  "seed": 847291
}
```

`file` est relatif au dossier du manifeste ; l'URL servie est calculée à l'exécution.

**Résolution** (`backend/multimodal/bgm_engine.py`, `BgmEngine`).
- **Requête.** La requête est `"{scene.cue} — ambiance {palier}"`, où `scene.cue` vient de
  `sidecar_metadata.scene.cue`. Le palier découle de `tension_score` :
  - `calm` si le score est < 0,35 ;
  - `tense` s'il est < 0,70 ;
  - `climax` au-delà.
- **Score de tension.** `tension_score` (0 → 1) est calculé par le Directeur de Tension à partir de l'ampleur des
  changements d'état récents. Il est exposé dans `pacing.metrics`.
- **Score.** `0,75 × cos(requête, piste) + 0,25 × alignement(tension_score, tension_range)`. Les embeddings des pistes
  (titre et tags) sont mis en cache, puis invalidés à la modification d'un manifeste.
- **Seuil.** `BGM_MIN_SIMILARITY` : sous ce seuil de similarité, aucune piste n'est retenue.
- **Hystérésis.** La piste du nœud parent est conservée si les trois conditions sont réunies : même scène, même
  palier de tension, et score à moins de 0,08 de la meilleure candidate.
- **Persistance.** La résolution est écrite dans `node_states.sidecar_metadata_json.bgm` :
  `{track_id, title, url, match_score, tension_score, tier, reason, scope}`. Elle est reportée, comme la scène, par
  le carry-over, le fork et l'override d'état.

**Événement SSE `bgm_cue`.**
- Il est émis après `turn_committed`, lorsque la piste recommandée change : changement de scène, franchissement de
  palier ou première piste.
- Le Sidecar calcule la résolution. Le `TurnPipeline` attend sa fin (une fois le verrou de session libéré, attente
  bornée par `BGM_CUE_WAIT_S`) avant d'émettre ; en carry-over, l'émission est immédiate.
- Contenu : `{track_id, title, url, loop: true, fade_ms: 2500, tension_score, match_score, reason}`.
- Le frontend finalise le tour dès `turn_committed` et n'attend pas `bgm_cue`.

**Endpoints.**
- `GET /sessions/{id}/bgm?node_id=` : catalogue (session et globale) et piste recommandée pour le nœud.
- `GET /assets/bgm/{path}` : fichiers de la bibliothèque globale.
- `GET /nodes/{id}` : renvoie aussi `bgm`. La résolution est persistée ; à défaut, elle est calculée à la volée.
  C'est ce qui synchronise la musique lors d'un Quick-Load.

**Lecteur** (`frontend/src/utils/bgmPlayer.ts`, `frontend/src/components/feed/BgmBar.tsx`).
- WebAudio à double canal : deux `AudioBufferSourceNode` en boucle, sans coupure, chacun avec son `GainNode`.
- Crossfade de 2,5 s entre les canaux.
- Gain maître = volume utilisateur × ducking. Pendant la lecture TTS, le gain descend à 35 % en 300 ms, puis remonte
  à 100 % en 600 ms à la fin de la réplique.
- Barre compacte dans le fil : lecture / pause, titre, volume indépendant du TTS, bascule de l'auto-ducking. Les
  réglages sont persistés dans `localStorage`.
- Autoplay bloqué par le navigateur : la piste est mise en attente et démarre au premier geste de l'utilisateur.

**Forge musicale** (extension de MM-04).
- Le payload accepte `bgm: {cue, prompt_tags, duration_s, tension_range, seed?}`.
- Le modèle audio est détecté via `GET /object_info/CheckpointLoaderSimple`, à partir de `COMFYUI_AUDIO_CHECKPOINT`
  ou d'un modèle ACE-Step / Stable Audio présent.
- Graphe ACE-Step : `CheckpointLoaderSimple` → `TextEncodeAceStepAudio` (`[inst]`) / `ConditioningZeroOut` →
  `EmptyAceStepLatentAudio` → `ModelSamplingSD3` → `KSampler` → `VAEDecodeAudio` → `SaveAudio`.
- La sortie FLAC est rendue bouclable (fondu enchaîné de la queue vers la tête), puis encodée en OGG Vorbis sur CPU.
  L'entrée est ajoutée à l'index de session, qui est réindexé immédiatement.
- Aucun modèle audio :
  - piste seule demandée ⇒ refus 422 `AUDIO_MODEL_UNAVAILABLE`, sans arrêter le LLM ;
  - forge combinée ⇒ étape `bgm:*` ignorée, avec la raison.
- Le dossier `bgm/` de la session est inclus dans l'archive de campagne (chemins, UUID et SHA-256).

### 5.6 Mémoire Épistémique « Exocortex-Lite » (Jalon M8 — v1.3.0-cognition)

> **Intégré à l'ouverture du sprint `v1.3.0-cognition` (2026-11-16)** depuis
> `specs_v1.3.0_cognition.md`, archivé dans `tech_specs/M8_v1.3.0-cognition/`. Le document de sprint désigne des
> fichiers absents de l'arborescence réelle : ils sont rattachés au code existant (tableau de réconciliation
> ci-dessous). Le backlog EXT est reporté au jalon M9 (§ 8.10).

**Problèmes résolus.**
1. **Fuite épistémique.** Tous les souvenirs de la lignée sont globaux : un PNJ « se souvient » d'une scène où il
   n'était pas (P34 *Double opacité*, P55 *Vérité locale*).
2. **Bruit sémantique.** bge-m3 nu renvoie des similarités de 0,45 à 0,58 sur des textes hors sujet, qui polluent le
   Bloc 3.
3. **Overfitting narratif.**
   - **Écho Bloc 3 / Bloc 4 :** le souvenir du tour T-1 est réinjecté alors qu'il figure déjà dans l'historique.
   - **Radotage :** sans période réfractaire (P38) ni fusion des redondances (P26), un PNJ ressasse la même rancœur.

**Invariants.**
1. **0 Mo de VRAM supplémentaire.** bge-m3, recouvrement lexical, wikilinks, cosinus et défragmentation tournent sur
   CPU / RAM système.
2. **Zéro friction à la création d'entité.** Le contrat de création d'entité (MOD-A1 / MOD-A2) et
   `EntityEditorModal` sont inchangés. Témoins et projections émergent en jeu, via le Contrat 3 du Sidecar.
3. **Immuabilité du DAG (P53).** La défragmentation ne modifie que l'index vectoriel. Une branche ayant bifurqué avant
   le nœud de consolidation voit toujours les souvenirs d'origine.
4. **Bloc 3 ∩ Bloc 4 = ∅.** Un tour présent dans l'historique récent n'est jamais réinjecté en souvenir.

**Témoins & projections colorées (COG-01).**
- Contrat 3 (`WorldUpdate`) : deux champs optionnels.
  - `witnesses: list[str]`, les personnages présents et témoins directs du tour ; `"*"` désigne un événement public.
  - `perspective_notes: dict[str, str]`, une phrase par PNJ présent : sa lecture biaisée de l'événement (D10, P10).
    Elle n'est conservée que si `importance >= 0,65`.
- Le World Updater balise les entités, lieux et objets structurants en `[[Nom]]` dans `episodic_summary`.
- **Présence garantie côté Python.** Le monde n'a pas de champ `active_characters`. La distribution de la scène est
  reconstruite à partir des `stage_cue` de la lignée, selon les règles du Stage MM-03 :
  - `enter` / `update` mettent en scène ;
  - `exit` retire au tour suivant ;
  - les locuteurs `dialogue` du tour sont présents.

  Les témoins du tour N sont l'union des témoins du LLM et des présents pendant N, y compris ceux qui sortent pendant
  N. Les identifiants d'entité sont convertis en noms.
- **Normalisation.** Minuscules, accents retirés, espaces réduits.
- **Témoins actifs d'une requête.** Ce sont les présents à l'issue du nœud de préfixe, sorties exclues.

**Index LanceDB (`episodic_memories`).** Colonnes ajoutées, par migration transparente (`add_columns`) :

| Colonne | Défaut | Rôle |
| --- | --- | --- |
| `witnesses_json` | `'["*"]'` | Témoins normalisés ; `*` = public (souvenirs antérieurs à M8) |
| `perspective_json` | `'{}'` | `{témoin_normalisé: note subjective}` |
| `wikilinks_json` | `'[]'` | Cibles `[[…]]` extraites du résumé et des notes |
| `superseded_by_json` | `'[]'` | Liste JSON des nœuds de consolidation (vide = actif) |

Les colonnes historiques (`memory_id`, `summary_text`, `importance_score`, `timestamp`, `vector[1024]`) sont
conservées. Les archives de campagne antérieures sont complétées par les mêmes valeurs par défaut à l'import, et
`superseded_by_json` suit la réallocation des UUID.

**Filtrage épistémique dur.** `search_memories(…, active_witnesses=[…])` ne retient un souvenir de la lignée que si
ses témoins contiennent `*` ou croisent les témoins actifs. `active_perspectives` ne contient que les notes des
personnages présents : Julien ne lit jamais la projection de Mara en son absence.

**Anti-bruit hybride (COG-02, `backend/memory/graph_rag.py`).**
- `extract_wikilinks` : `[[Cible]]`, `[[Cible|Alias]]`, `[[Cible#Section]]`, dédupliqués.
- `tokenize_significant` : tokens d'au moins 3 lettres, hors `STOPWORDS_SIGNIFICANT`. Cette liste couvre le français,
  l'anglais et les mots narratifs ubiquitaires (joueur, tour, scène, dit, répond, regarde…).
- Recouvrement lexical :
  $S_{\text{lex}} = \min\!\left(1, \frac{|T_q \cap T_d| + 2\,|T_q \cap W_d|}{\sqrt{\max(1,|T_q|)\cdot\max(1,|T_d|)}}\right)$.
  $W_d$ réunit les tokens des wikilinks du souvenir et des noms d'entités présentes.
- Score hybride : $S_{\text{hybride}} = 0{,}70\,S_{\text{cos}} + 0{,}30\,S_{\text{lex}} + 0{,}10\,\text{importance}$.
- **Admission Hop 0.** Un souvenir est rejeté dans deux cas :
  - $S_{\text{cos}} < 0{,}62$ sans aucun token significatif partagé avec $T_d \cup W_d$ ;
  - $S_{\text{hybride}} < 0{,}52$.
- **Hop 1.** Un souvenir retenu peut faire remonter au plus `neighbor_k = 1` voisin, qui doit remplir quatre
  conditions :
  - appartenir à la même lignée ;
  - avoir un témoin compatible ;
  - n'être ni évincé ni consolidé ;
  - partager un wikilink rare avec le souvenir retenu, c'est-à-dire présent dans au plus max(2, N/3) souvenirs
    visibles de la lignée.

  Le Bloc 3 est plafonné à `RAG_TOP_K = 3`, Hop 1 compris.
- **Mode de `search_memories`.** Par défaut, il reste une recherche vectorielle filtrée : c'est le contrat CORE-04,
  sur lequel reposent les tests d'isolation de M2. Le pipeline anti-bruit est activé par `hybrid=True`. `recall()`
  l'utilise et renvoie en plus la trace RAG.

**Anti-overfitting (COG-02).**
- **Éviction Bloc 4.** `exclude_node_ids` contient les tours conservés dans l'historique récent et le nœud de
  préfixe. Si le budget de contexte évince des tours anciens, la recherche est refaite en n'excluant que les tours
  effectivement conservés, et le Bloc 3 est recalculé.
- **Cooldown P38.** Les `injected_node_ids` des deux derniers nœuds de la lignée (le nœud de préfixe et son parent)
  subissent une pénalité de −0,25 sur $S_{\text{hybride}}$. Exception : la requête nomme l'un de leurs wikilinks
  ($|T_q \cap W_d| \ge 1$).
- **Trace RAG.** Elle est persistée dans `nodes.rag_trace_json` (migration SQLite v4, idempotente), écrite à
  l'insertion du nœud : la table `nodes` est immuable par trigger, et le RAG est calculé avant que le nœud n'existe.
  - **Contenu :** `injected_node_ids`, `hop0_ids`, `hop1_ids`, `evicted_bloc4_count`, `cooldown_penalized_ids`,
    `defragmented_skipped_count`, ainsi que le détail `memories` (score, cosinus, lexical, hop, wikilinks,
    projections) destiné à l'X-Ray.
  - **Valeur par nœud :** un Multi-Roll partage la trace de son préfixe ; la racine et les overrides d'état valent
    `{}`.
- **Format du Bloc 3.** Ligne `- [Souvenir (Hop 0|1)] <résumé>`, suivie de `  └─ [Projection de <Nom>] : <note>`
  pour chaque personnage présent. Aucun texte parasite si rien ne franchit le seuil.

**Sommeil profond de lignée (COG-03, `backend/memory/defragmenter.py`).** Le défragmenteur s'exécute en fin de
Sidecar, sur CPU, après l'indexation du souvenir du nœud courant. Il compare ce souvenir aux souvenirs actifs de la
même lignée qui partagent un témoin (`*` partage avec tous).
- **Cas A, fusion (P26).** Conditions : cosinus ≥ 0,85 et au moins un token significatif partagé.
  - Le souvenir courant devient la synthèse : résumé nouveau, plus « — Rappel : … » de l'ancien s'il apporte des
    tokens absents, borné à 600 caractères et ré-encodé sur CPU.
  - Témoins, wikilinks et projections sont réunis, la note la plus récente prévalant.
  - $\text{importance} = \min(1, \max(I_{\text{old}}, I_{\text{new}}) + 0{,}05)$.
  - Le nœud courant est ajouté au `superseded_by_json` de l'ancien.
- **Cas B, évolution d'arbitrage (P49, P52, P53).** Conditions :
  - cosinus dans [0,72 ; 0,85[ ;
  - un témoin commun disposant d'une projection dans les deux souvenirs ;
  - importance du nouveau souvenir ≥ 0,70.

  Sa projection devient `[Évolution d'Arbitrage] (Avant : …) -> Maintenant : …`, et l'ancien est marqué consolidé.
- **Masquage.** Un souvenir est masqué si l'un des nœuds de son `superseded_by_json` appartient à la lignée interrogée. Depuis une
  branche antérieure, il redevient actif.
- **Traçabilité.** Le résultat est exposé dans `sidecar_metadata.memory.defrag`.

**Observabilité X-Ray (COG-03).** `GET /nodes/{id}` renvoie `node.rag_trace` et le résultat de défragmentation. Un
onglet « Mémoire » de l'inspecteur affiche la section « Mémoire Épistémique & GraphRAG (M8) » :
- les souvenirs injectés, avec leur badge `Hop 0 (Vecteur + BM25)` / `Hop 1 (Wikilink)`, leur score hybride et leurs
  `[[wikilinks]]` ;
- les projections `[Point de vue de <PNJ>]` et le badge `[Évolution d'Arbitrage]` ;
- les compteurs : évictions Bloc 4, cooldown P38 et souvenirs consolidés.

> **Précisions d'implémentation (livraison M8, 2026-11-16).**
>
> - `GET /nodes/{id}` agrège la télémétrie sous `memory` : `{rag_trace, indexed, epistemic, consolidation}`.
> - Les témoins retenus et les projections conservées sont exposés dans `sidecar_metadata.epistemic`. Le contrat de
>   `sidecar_metadata.memory` reste inchangé, à l'exception de `memory.defrag`.
> - **Défaut révélé par l'essai réel.** gemma-4 désigne parfois un personnage par son identifiant d'entité dans un
>   `stage_cue` (lu au Bloc 1). La reconstruction de la présence (`witnesses.py`) et le Stage (`castFromLineage`)
>   résolvent désormais `id → nom`.
> - La lignée (`/nodes/{id}/lineage`) et les enfants sont renvoyés avec `rag_trace` vidé (allègement du fil).

> **Amendements actés en Gate M8 (2026-11-16).** Quatre choix d'implémentation sont retenus comme contrat :
>
> 1. **Présence dynamique.** La présence des personnages est reconstruite depuis l'historique de mise en scène
>    (`stage_cue`) de la lignée, identifiants d'entité résolus en noms. Elle n'est pas stockée dans un champ
>    `active_characters` du World State.
> 2. **Consolidation multi-branches.** `superseded_by_json` est une liste JSON de nœuds de consolidation. Un même
>    souvenir ancêtre peut être consolidé indépendamment dans des branches parallèles, sans écrasement ; il n'est
>    masqué que dans les lignées qui contiennent l'un de ces nœuds.
> 3. **Mode vectoriel par défaut.** `search_memories` reste une recherche vectorielle filtrée pour la rétrocompatibilité
>    des appels internes. Le filtrage hybride anti-bruit et le cloisonnement épistémique sont activés par paramètre
>    explicite : `hybrid=True` et `active_witnesses`, que le `PromptBuilder` passe via `recall()`.
> 4. **Plafond du Bloc 3.** Le rappel est plafonné à `top_k = 3` souvenirs consolidés (`RAG_TOP_K`, au lieu de 5),
>    pour préserver la densité du contexte.

**Réconciliation document de sprint ↔ code réel.**

| Document de sprint | Implémentation |
| --- | --- |
| `backend/updater/schemas.py` (`WorldStateUpdateOutput`) | `backend/models/contracts.py` (`WorldUpdate`, Contrat 3) + `grammars/json_merge_patch.gbnf` |
| `backend/updater/world_state_updater.py` | `backend/modules/world_updater.py` (prompt du rôle) et `backend/modules/sidecar.py` (fusion des témoins, indexation, défragmentation) |
| `backend/narrative/prompt_builder.py` | `backend/orchestrator/prompt_builder.py` |
| `backend/database/db_manager.py` + `schema.sql` | `backend/database.py` (DDL, `MIGRATIONS`, `SCHEMA_VERSION = 4`) |
| `active_characters` du `world_state_json` | Distribution du Stage reconstruite depuis les `stage_cue` (`backend/memory/witnesses.py`) |
| `Contract 4` (`CharacterBootstrapOutput`) | Création d'entité MOD-A1 / package MOD-A2 : inchangés |
| `frontend/src/components/XRayDrawer.tsx` | `frontend/src/components/xray/XRayPanel.tsx` (onglet « Mémoire ») + `EpistemicMemoryPanel.tsx` |
| `GET /api/sessions/{sid}/nodes/{nid}` | `GET /nodes/{id}` (endpoint X-Ray existant) |
| Colonnes `summary`, `importance` | Colonnes historiques `summary_text`, `importance_score` conservées |
| `superseded_by` = un `node_id` | `superseded_by_json` : liste JSON de `node_id` ; une même source consolidée dans deux branches reste correcte |
| `top_k = 3` | `RAG_TOP_K` passe de 5 à 3 par défaut |

### 5.7 Extensions, Forge Interne & Visual Novel Plein Écran (Jalon M9 — v1.4.0-extensions)

> **Intégré à l'ouverture du sprint `v1.4.0-extensions` (2026-11-16)** depuis `specs_v1.4.0_extensions.md`, archivé
> dans `tech_specs/M9_v1.4.0-extensions/`. Quatre sprints séquentiels : CLN-01 → EXT-01 → EXT-02 → UI-01. Le
> document de sprint désigne des chemins et des contrats absents du code : ils sont rattachés à l'existant (tableau de
> réconciliation en fin de section). L'identifiant `UI-01` du jalon M9 est homonyme du ticket M1 `UI-01` (layout
> 3 colonnes). Il est conservé tel que l'ordre de sprint le nomme, et désigné « UI-01 (M9) » lorsqu'il faut lever
> l'ambiguïté.

**Invariants.**
1. 0 Mo de VRAM supplémentaire : le moteur SFX réutilise l'embedder bge-m3 CPU. Le forgeur et les 4 choix utilisent
   les slots existants de llama-server.
2. DAG immuable, cloisonnement épistémique M8, isolation des branches, grammaires GBNF strictes, mode pur.
3. Aucun tableau mutable dans les `initial_state` produits par le forgeur (RFC 7396).

**CLN-01 — Assainissement M8 et finition audio M7.**
- **Résolution `id → nom`.** `resolve_speaker_name(speaker, entities)` (`backend/memory/witnesses.py`) : un `char`
  égal à l'identifiant d'une entité, ou à un préfixe non ambigu d'au moins 8 caractères d'un identifiant, est remplacé
  par le nom de l'entité. Ailleurs, le texte est inchangé. La résolution s'applique :
  - dans le `TurnPipeline`, à chaque événement `dialogue` et `stage_cue` avant son émission SSE, donc aussi au texte
    persisté (`assistant_output`, événements X-Ray) ;
  - au choix de la voix TTS (`VoiceMapper.for_segment`) ;
  - dans le frontend, à l'affichage des nœuds antérieurs (fil, cartouches VN).
- **Hygiène des témoins.** `PLAYER_ALIASES` (joueur, le joueur, player, the player, user, utilisateur, narrateur,
  narrator, moi, me) est retiré par `normalize_witnesses`.
- **Recoupement de lieu.** `active_witnesses(…, locations, current_location)` écarte un PNJ en scène dont la `location`
  du World State ne partage aucun token significatif avec le décor courant (`scene.cue`). Le recoupement ne s'applique
  que si les deux lieux sont connus.
- **Sélecteur de piste.** `BgmBar` propose une bascule `[Auto]` / `[Manuel]`. En manuel, la piste choisie dans le
  catalogue de session (`GET /sessions/{id}/bgm`) est jouée, et `bgm_cue` comme Quick-Load sont ignorés. Le choix est
  persisté.

**EXT-01 — Moteur SFX réactif.**
- **Banque.** `SFX_DIR` (`data/audio/sfx/`), avec un manifeste `manifest.json` auto-généré s'il est absent. Il compte
  8 entrées procédurales : `door_creak`, `footsteps_stone`, `rain_thunder`, `glass_clink`, `sword_unsheath`,
  `paper_rustle`, `coin_pouch`, `fire_crackle`. Chaque entrée porte `id`, `label`, `filename?`, `procedural_preset`,
  `tags` (français et anglais) et `category`.
- **Résolution** (`SfxEngine.resolve_cue`, `backend/multimodal/sfx_engine.py`). Le score vaut
  0,7 × cos(bge-m3) + 0,3 × S_lex (`graph_rag`), avec un seuil de 0,55. Sans bge-m3, le recouvrement lexical seul est
  utilisé. Les embeddings du catalogue et les requêtes passent par un cache LRU, et un cooldown de 3,0 s s'applique
  par `sfx_id` et par session.
- **Pipeline.** Chaque `sfx_cue` du Narrateur résolu émet un événement SSE `sfx`
  `{sfx_id, label, url, preset, vol, score, cue}`. Il n'est émis que si le module `module_f_sfx` est actif (toggle à
  chaud, coupé en mode pur).
- **Endpoints.** `GET /audio/sfx/catalog` et `GET /audio/sfx/files/{filename}` (anti-traversée).
- **Lecteur** (`frontend/src/utils/sfxPlayer.ts`). Polyphonique, au plus 4 voix simultanées. Il bascule sur un
  synthétiseur procédural WebAudio quand `url` est nul. Son volume et son mode muet sont propres, et il n'agit pas sur
  l'auto-ducking BGM.

**EXT-02 — Forgeur d'entités interne.**
- **Contrat.** `ForgeRequest{session_id, pitch, num_npcs 1..5, tone, apply_immediately, node_id?}`.
- **Passes** (`EntityForger.forge`, `backend/modules/entity_forger.py`) :
  1. **Architecte** : `{world_state, entities[], opening_scene}` sur la route `module_a_forge` (slot 0, grammaire
     `entity_forge.gbnf`) ;
  2. **Critic de forge** : validation Pydantic (`EntityCreate`, aucun tableau dans `initial_state`, au moins un agenda
     par PNJ, clés normalisées), puis une réparation automatique au plus (`max_retries = 1`), où les erreurs sont
     renvoyées à l'Architecte.
- **Application.** `POST /entities/forge` applique la forge atomiquement si `apply_immediately` : entités créées et
  introduites dans un seul nœud `state_override` enfant du nœud courant. Le serveur répond 409 `SIDECAR_PENDING` si ce
  nœud n'est pas encore commité.
- **Interface.** Nouvel onglet par défaut « Forger avec l'IA (Interne) » dans `PromptPackageModal`, avec une
  prévisualisation éditable avant injection. L'onglet « Import / Export JSON (Hand-off externe) » est conservé.

**UI-01 — Visual Novel plein écran et mode « Flemme ».**
- **Contrat 3.** `suggested_choices: [SuggestedChoice{axis, label, text}]`, au plus 4 choix. `axis` prend l'une des
  valeurs `raison`, `empathie`, `audace` ou `detour`. `label` fait de 2 à 4 mots, et `text` est une réplique ou une
  action à la première personne de 140 caractères au plus. Le contrat est mis en place dans `WorldUpdate`, la
  grammaire et la consigne du World Updater.
- **Persistance.** Les choix sont écrits dans `sidecar_metadata.choices`.
- **Exposition.** `GET /nodes/{id}` renvoie `choices` `{source: llm | fallback, items}`, et un événement SSE `choices`
  suit `turn_committed`, après une attente bornée du Sidecar.
- **Repli déterministe** (`backend/modules/choices.py`). Quatre gabarits par axe, construits sur le décor et le PNJ
  présent. Ils servent quand le World Updater est coupé, en mode pur, ou quand le LLM ne couvre pas les 4 axes.
- **Plein écran.** Le thème `jrpg-vn` (`layoutMode: vn`) devient le thème par défaut et affiche une application
  Visual Novel en `100vw × 100vh` (`VnViewport`) :
  - la scène est fixe en arrière-plan ;
  - une boîte de dialogue est ancrée en bas (`max-width: 1120px`), avec nameplate dynamique, pagination `<` / `>` des
    répliques du tour et les actions Lecture, Épingler, Modifier et Fork ici ;
  - un dock regroupe Log, Arbre, Entités, Campagnes, X-Ray, Audio et Mode ;
  - les outils s'ouvrent dans des modales et tiroirs vitrés, fermés par `Esc` ou un clic extérieur.
- **Thème `classic`.** Il conserve le layout 3 colonnes historique.
- **Mode « Flemme ».** `ChoiceOverlay` affiche 4 cartes, une par axe. Un clic sur une carte envoie le tour ; le
  crayon copie le texte dans la saisie libre. Cette saisie reste toujours accessible, avec Sublimer, Initiative PNJ
  et Envoyer. L'interrupteur « Mode Flemme (4 choix) » est persisté.

**Réconciliation document de sprint ↔ code réel.**

| Document de sprint | Implémentation |
| --- | --- |
| Préfixe `/api/…` des endpoints | Routes backend sans préfixe ; `/api` est le proxy Vite du frontend |
| `speaker` des segments `dialogue` | Champ `char` du JSONL (MM-01) |
| `get_voice_for_speaker` (`tts_engine.py`) | `VoiceMapper.for_segment` |
| `extract_active_witnesses(...)` | `active_witnesses(lineage, names, locations, current_location)` |
| `GET /api/audio/bgm/catalog` | `GET /sessions/{id}/bgm` (catalogue existant, M7) |
| `ModulesConfig.sfx_engine: bool` | Module `module_f_sfx` (catalogue + matrice de routage, toggle à chaud, mode pur) : 8 modules optionnels |
| `WorldStateUpdateOutput` | `WorldUpdate` (Contrat 3) |
| `POST /api/entities/forge` | `POST /entities/forge` ; route LLM `module_a_forge` |
| `GET /api/sessions/{id}/nodes/{node_id}` | `GET /nodes/{id}` (`choices`) |
| `frontend/src/components/vn/VnViewport.tsx` | Créé ; `App.tsx` choisit `VnViewport` (`layoutMode: vn`) ou `Layout3Col` |
| VN plein écran « par défaut » | Thème par défaut `jrpg-vn` ; les suites existantes (Vitest, Playwright) épinglent `classic` dans leur environnement |
| « recouvrement lexical » SFX | Couverture de l'indication (part de ses tokens significatifs, hors `SFX_FILLERS`, retrouvés dans label / tags / id) : S_lex (M8) normalise par la longueur du document et pénaliserait les longues listes de tags |

> **Précisions d'implémentation (livraison M9, 2026-11-16).**
>
> - **SFX.** Les indications réelles de gemma-4 sont longues et descriptives (« bruit de verre qui s'entrechoque »,
>   « tonnerre sourd »). `SFX_FILLERS` (bruit, son, lointain, sourd, ambiance…) est retiré de l'indication avant la
>   couverture lexicale, et les tags par défaut sont enrichis. Mesure sur bge-m3 réel : 25/26 indications résolues,
>   aucun faux positif sur les 4 indications sans équivalent.
> - **Témoins.** `normalize_name` retire l'article de tête (« L'aubergiste » = « aubergiste ») : défaut révélé par
>   l'essai réel.
> - **Forge.** Le nœud d'introduction est `node_id`, sinon la racine de la session. Monde de départ et accroche sont
>   prévisualisés et tracés dans le nœud (`xray_metadata.entity_forge`). Le World State de la session n'est pas réécrit,
>   seules les entités y entrent (DAG immuable).
> - **SSE `choices`.** Il est émis en fin de flux seulement si les choix sont déjà connus : pas de Sidecar, ou Sidecar
>   terminé pendant l'attente bornée de `bgm_cue`. Sinon, le client les lit au commit (`GET /nodes/{id}`). Le flux ne
>   retient jamais le joueur.
> - **Grammaires.** `entity_forge.gbnf` est compilée sur llama-server réel (`test_real_gbnf_grammars_compile_and_constrain`).
>   Sa règle `char` est identique à celle des grammaires validées (garde-fou unitaire).

### 5.8 Architecture Neuro-Symbolique, Banc d'Audit Modulaire & Outillage One-Click (`v2.0.0-civilizational-seed`)

Le passage en **`v2.0.0-civilizational-seed`** succède à M9 (`v1.4.0-extensions`) en mode asymptotique
(**Sprint → Audit → Correction**, jalons `V2-J1` à `V2-J4`) avec **0 Mo de VRAM supplémentaire** (`llama-server` /
`gemma-4` demeure strictement borné à ≤ 13,65 Gio VRAM). Spécification mathématique complète :
`docs/specs_v2.0.0_civilizational_seed.md` ; backlog détaillé : `docs/backlog_v2.0.0.md`.

1. **Couche Topologique & Solveur contraint (`TAX-01`) :** 3 grilles $3 \times 3$ (`NARRATIVE_GRID`, `SOCIAL_GRID`,
   `ALIGNMENT_GRID` = 27 coordonnées canoniques), règle stricte des 7 axes (1 par ligne narrative/sociale + 1 alignement
   à haute hystérésis $\rho_7 \in [0,85 ; 0,95]$), `WorldProbabilityTensor` ($P_{\text{world}}$, $\Delta P_{\text{zone}}$,
   profils d'éducation de faction), `ConstrainedEntitySolver` (4 règles fermées déterministes + $I_0$ découplé de
   `regle_preuve`) et `SimulationHyperparams` (20 hyperparamètres sérialisables JSON/YAML).
2. **Pipeline cognitif CPU en 7 étages (`backend/cognitive/`) :**
   - Étage 1 : projection signée $s_k^{\text{brut}} = \vec{v}_x \cdot \vec{d}_k \in [-1, +1]$ via `bge-m3` CPU (`OnnxEmbedder`).
   - Étage 2 : intelligence située $I_{\text{eff}}(x, T)$ modulant la bande passante réelle (bruit perceptif $\epsilon_I$,
     $K \in \{1, 2, 3\}$, `top_k` RAG, historique et `thinking_budget` System 1 / System 2 de `gemma-4`, plafond
     `temperature <= 0,85` sans altérer GBNF).
   - Étage 3 : mémoire de travail fermée `ActiveSubspace` $S(T) = \text{Top}_K(w_k |s_k| (1 - f_k))$ + angles morts.
   - Étage 4 : intégrale duale $J_{\text{total}} = (1 - \lambda_{\text{eff}}) J_{\text{global}} + \lambda_{\text{eff}} J_{\text{actif}} \in [-1, +1]$ et détection `hot_dissonance`.
   - Étage 5 : `BinaryGateOperator` ($J_{\text{total}} \gtrless \theta_{\text{eff}}$), marge $\Delta_\theta$ et coût de mensonge social (`lying_friction_cost`).
   - Étage 6 : parallaxe cognitive $\Delta_{\text{parallaxe}}$ par rotation de satiété $f_k$ (coupée si $K = 1$).
   - Étage 7 : mise à jour post-tour immuable (`P53`, zéro mutation des nœuds passés du DAG).
3. **Transmission par synesthésie relative (`LatentTransmissionProjector`) :** contraste différentiel (D4/D6) entre axes
   co-actifs + position (D10 : `++`, `+-`, `--`, `+0`), $\le 45$ tokens, zéro décimale brute, zéro identifiant de grille,
   zéro appel LLM amont.
4. **Genèse civilisationnelle (`CIV-01`, Sprint 2) & Hydratation paresseuse (`LAZY-01` + `SFX-01`, Sprint 3) :**
   genèse en 1 phrase + `seed` (2 appels LLM max, Passe 2 silencieuse CPU < 50 ms sur $G$ générations avec bifurcations
   épistémiques et chroniques LanceDB), pré-seeding de décors aliasés (`loc_<territoire>_<type>_<cycle>_<seed>`),
   hydratation Niveau 1 par mention (`[[wikilinks]]`) et Niveau 2 à la volée (< 1,5 s), garde-fous SFX (vocabulaire
   physique fermé + silence par défaut).
5. **Protocole d'audit scientifique modulaire (`AUDIT-01` / `AUDIT-02`) & Outillage One-Click :**
   `AuditProfile` à double interrupteur (ablations cognitives + adaptateurs VN sur `NullAdapter` par défaut), balayages
   CRN appariés (`OFAT`, `2D`, `LHS`, `Ablation`), reprise sur crash `.jsonl`, triage non-destructif + verrou *Golden Set*
   (FRR ≤ 10 %), détection de coutures (`SEAM_CRITICAL` protégé, politique `freeze` vs `delete`), rapport HTML autonome
   4/5 onglets avec Arène Blind A/B, archivage automatique par version dans `tech_specs/audit/<version>/`, et lanceur
   One-Click pérenne (`scripts/run_v2.ps1` + `RUN_V2_AUDIT.bat`, clause 7 de la DoD transverse).

---

## 6. Architecture d'Interopérabilité, Routage Hybride & Contrats d'Interface

### 6.1 Bus de Routage par Module (Model Routing Matrix)

Le système offre la possibilité d'assigner un profil d'exécution distinct à chaque module fonctionnel. Par exemple, le
Narrateur peut être routé vers un modèle local 26B ou une API Cloud SOTA, tandis que le Critic et le World Updater
s'exécutent sur un slot local rapide contrôlé par grammaire JSON, et le Forgeur d'Entités s'appuie sur des exports
manuels SOTA.

### 6.2 Connecteurs Cloud & Fallback

Le moteur assure le support natif des providers externes (API compatibles OpenAI, Anthropic, Google Gemini) avec une
gestion avancée des clés API, le contrôle des plafonds de coût et de tokens, ainsi qu'un mécanisme de bascule
transparente (fallback) vers le moteur local en cas de rupture de service ou de limite atteinte.

### 6.3 Protocole d'Import/Export Universel (JSON Schema + Prompt-Package)

Un standard d'échange universel permet d'externaliser ponctuellement n'importe quelle tâche complexe (création de
personnage, génération d'arbres d'agendas, refonte de lore, résolution d'une bifurcation complexe) vers un LLM externe
sans dépendance directe d'API, puis d'ingérer de façon sécurisée le résultat JSON dans le graphe DAG avec validation
automatique du schéma.

---

## 7. Architecture Technique & Schémas de Données (v1.6.1 — Clean Baseline)

### 7.1 Stratégie d'Allocation VRAM & Multiplexage (Enveloppe cible : 15,2 Go exploitables)

- **Serveur LLM & Allocation VRAM** : Exécution via llama-server configuré avec `--parallel 2 --ctx-size 24576`
  (octroyant 12 288 tokens de contexte par slot), avec quantification KV cache `--cache-type-k q8_0 --cache-type-v q8_0`
  pour contenir l'empreinte mémoire sous 13,8 Go VRAM.
- **Déport 100 % CPU/RAM des charges non-génératives** : Le moteur d'embeddings (bge-m3 via ONNX Runtime) et la
  synthèse vocale (Kokoro-82M / Piper ONNX) s'exécutent intégralement sur les cœurs CPU sans consommer de VRAM.
- **Ordonnancement temporel par slots** :
  - *Slot 0 (Synchrone)* : Sublimateur (optionnel) ──► Narrateur ──► Critic (sortie contrainte par grammaire GBNF en
    ~50-200 ms).
  - *Slot 1 (Asynchrone séquentiel masqué)* : Exécution séquentielle sur le Slot 1 du World State Updater puis du
    Directeur de Tension / Résumeur pendant la lecture utilisateur (en réutilisant le KV Cache des Blocs 1 à 4).
- **Gestion VRAM du mode "Pause & Forge" (ProcessLifecycleManager)** : Le gestionnaire Python (`asyncio.subprocess`)
  vérifie l'absence de tâche sidecar pendante puis arrête proprement le processus llama-server (TerminateProcess sous
  Windows / SIGTERM sous POSIX) pour libérer 100 % des ~13,8 Go de VRAM avant d'invoquer ComfyUI. Après la génération de
  l'asset, une requête `POST /free` est envoyée à ComfyUI et llama-server est relancé automatiquement.

> **Amendement acté (Gate Review M4, 2026-11-15).**
> - **`--swa-full` exclu par défaut** (voir §1.3) : `LLAMA_SWA_FULL=false`.
> - **Seuil VRAM de la forge** : `FORGE_VRAM_THRESHOLD_GB = 2.0` par défaut, lu en **Gio** (1024³ octets, l'unité
>   affichée « Go » par Windows en français). Le seuil d'origine de 1,5 Go ne laissait aucune marge : LLM arrêté,
>   l'empreinte de base du bureau Windows et des navigateurs mesure 1,15 – 1,50 Gio (un essai réel a été bloqué à
>   1,501 Gio). Le polling pynvml (100 ms, `FORGE_VRAM_TIMEOUT_S = 3.0`) refuse la génération et relance le LLM si le
>   seuil n'est pas atteint (`VRAM_NOT_RELEASED`).
> - **Publication du statut final** : un job de forge ne passe à `done` / `failed` qu'**après** la relance de
>   llama-server **et** un healthcheck `GET /health` en HTTP 200 (le template de chat est alors réinitialisé). Aucun
>   client ne peut donc observer un job terminé alors que le LLM est encore indisponible.
> - **Verrou global `HTTP 409 FORGE_RUNNING`** : pendant une forge active, `POST /turns/execute` et
>   `POST /turns/multi-roll` sont refusés sur **toutes** les sessions (le LLM est arrêté pour l'ensemble du serveur), de
>   même qu'une seconde demande de forge. Le lancement est lui-même refusé (409 `SIDECAR_PENDING` /
>   `SIDECAR_RUNNING` / `TURN_IN_PROGRESS`) si un sidecar est pendant ou qu'un tour est en cours sur n'importe quelle
>   session.

### 7.2 Schéma de Base de Données Relationnelle (SQLite — Graphe DAG)

La persistance du graphe DAG et le découplage de l'état du monde reposent sur SQLite. Le schéma DDL v1.6.1 est défini
comme suit :

```sql
-- Table des sessions d'orchestration
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,                 -- UUID v4
    title TEXT NOT NULL,
    root_node_id TEXT UNIQUE,            -- Point d'entrée unique de la session
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    routing_config_json TEXT NOT NULL    -- Matrice de routage par module
);

-- Table des entités (PNJ & Éléments du monde)
CREATE TABLE entities (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    invariants_json TEXT NOT NULL,       -- Traits fixes & registres
    initial_state_json TEXT NOT NULL,    -- Variables mutables de départ
    initial_agendas_json TEXT NOT NULL,  -- Agendas cachés initiaux
    sprite_manifest_json TEXT,           -- Assets visuels prégénérés
    deleted_at TIMESTAMP                 -- Suppression logique (entité engagée dans des nœuds passés)
);

-- Table des Nœuds (Snapshots textuels immuables du DAG)
CREATE TABLE nodes (
    node_id TEXT PRIMARY KEY,                       -- UUID v4
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    parent_id TEXT REFERENCES nodes(node_id),       -- NULL si racine
    node_type TEXT NOT NULL DEFAULT 'turn',         -- 'turn', 'state_override', 'npc_initiative'
    sidecar_status TEXT NOT NULL DEFAULT 'pending', -- 'pending', 'committed', 'failed'
    branch_label TEXT,                              -- Label de branche optionnel
    user_raw_input TEXT,                            -- Saisie brute utilisateur (NULL si npc_initiative)
    user_sublimated_text TEXT,                      -- Saisie enrichie (Module B)
    assistant_output TEXT NOT NULL,                 -- Output validé ("" pour la racine et 'state_override')
    xray_metadata_json TEXT NOT NULL,               -- Prompts bruts, tokens, logs Critic
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table des États Découplés (Écriture asynchrone 1:1 par le Sidecar)
CREATE TABLE node_states (
    node_id TEXT PRIMARY KEY REFERENCES nodes(node_id) ON DELETE CASCADE,
    world_state_json TEXT NOT NULL,      -- JSON Merge Patch appliqué (RFC 7396)
    npc_agendas_json TEXT NOT NULL,      -- État des agendas PNJ à T
    committed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sidecar_metadata_json TEXT NOT NULL DEFAULT '{}' -- Trace du Sidecar (patch, agendas, consigne, erreur)
);

-- Table de Méta-Extraction (Connaissances trans-branches)
CREATE TABLE meta_pins (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    source_node_id TEXT NOT NULL REFERENCES nodes(node_id),
    extracted_fact TEXT NOT NULL,        -- Fait ou indice épinglé
    is_active_in_prompt BOOLEAN DEFAULT 1 -- Injecté ou non dans le prompt
);

-- Index de performance pour la traversée du DAG
CREATE INDEX idx_nodes_session_parent ON nodes(session_id, parent_id);
```

> **Amendement acté (Gate Review M3, 2026-11-15).** Deux colonnes complètent le schéma de référence : `entities.deleted_at`
> (suppression logique exigée par MOD-A1, schéma v3) et `node_states.sidecar_metadata_json` (trace du Sidecar écrite
> dans la même transaction que l'état, `nodes` étant immuable — schéma v2). Les bases existantes sont migrées par
> `ALTER TABLE` additifs et idempotents (`PRAGMA user_version`).

> **Amendement acté (Gate Review M4, 2026-11-15) — Contrats de colonnes JSON.**
>
> `entities.sprite_manifest_json` (écrit par Pause & Forge, lu par le Stage ; toutes les clés sont optionnelles côté
> lecture, une expression absente retombe sur `neutre`) :
>
> ```json
> {
>   "base": "/assets/files/{session_id}/{entity_id}/base.png?v={job_id}",
>   "expressions": {
>     "neutre": "/assets/files/{session_id}/{entity_id}/expr_neutre.png?v={job_id}",
>     "méfiant": "…", "agacé": "…", "amusé": "…", "surpris": "…", "tendu": "…", "hostile": "…"
>   },
>   "outfits": { "manteau": "/assets/files/{session_id}/{entity_id}/outfit_manteau.png?v={job_id}" },
>   "default_outfit": "manteau",
>   "seed": 1234567890,
>   "appearance": "1boy, short brown hair, …",
>   "generator": { "checkpoint": "animagine-xl-3.1.safetensors", "job_id": "…" }
> }
> ```
>
> Les calques (PNG RGBA 832×1216) se superposent dans l'ordre `base` → tenue → expression. Le paramètre `?v=` invalide
> le cache navigateur à chaque régénération. Les décors sont indexés hors base, dans
> `{ASSETS_DIR}/{session_id}/decors/index.json` (`{cue: {"url", "prompt", "seed", "job_id"}}`) et servis par
> `GET /sessions/{id}/decors`.
>
> `node_states.sidecar_metadata_json.scene` : `{"cue": str, "node_id": str}`, scène (décor) active au nœud. Elle est
> posée par `new_scene_cue` lorsque `scene_changed` est vrai, sinon reportée telle quelle depuis le parent (y compris
> lorsque le Sidecar échoue et clone l'état T-1). `node_id` désigne le nœud où la scène a été ouverte. Le Stage résout
> le décor par égalité exacte `cue` ↔ clé de l'index des décors.

> **Amendement acté (Gate Review M0, 2026-11-14).** La colonne `assistant_output TEXT NOT NULL`, exigée par la §2.1,
> le backlog CORE-02 et la fiche §9.1 mais absente du DDL d'origine du PDF, fait désormais partie du schéma de
> référence ci-dessus. Le DDL implémenté (`backend/database.py`) ajoute en outre des garde-fous non contradictoires :
> contraintes `CHECK` sur `node_type` / `sidecar_status`, index unique partiel « une seule racine par session »,
> triggers d'immuabilité sur `nodes` (seule la transition `sidecar_status: pending → committed|failed` est autorisée)
> et sur `node_states` (écriture unique), et `PRAGMA user_version` pour la compatibilité d'export (MVP-02).

Résolution de la lignée d'ancêtres (Ancestor IDs) via requête récursive CTE :

```sql
WITH RECURSIVE AncestorTree AS (
    -- Cas de base : Nœud courant sélectionné
    SELECT node_id, parent_id, 0 AS depth
    FROM nodes
    WHERE node_id = :target_node_id

    UNION ALL

    -- Étape récursive : Remontée vers la racine parent par parent
    SELECT n.node_id, n.parent_id, at.depth + 1
    FROM nodes n
    JOIN AncestorTree at ON n.node_id = at.parent_id
)
SELECT node_id FROM AncestorTree ORDER BY depth DESC;
```

### 7.3 Indexation Vectorielle Isolée (LanceDB)

La mémoire épisodique RAG est gérée séparément dans LanceDB pour maintenir des temps de recherche vectorielle
sub-millisecondes.

- **Structure de la table `episodic_memories`** :
  - `memory_id` (string) : Identifiant unique du fragment de mémoire.
  - `session_id` (string) : Référence de session.
  - `node_id` (string) : Identifiant du nœud d'origine de la mémoire.
  - `vector` (vector[1024]) : Embedding dense généré par bge-m3.
  - `summary_text` (string) : Résumé factuel de l'événement mémorisé.
  - `importance_score` (float) : Score de saillance (0.0 à 1.0).
  - `timestamp` (int64) : Horodatage UNIX.
- **Règle d'isolation stricte** : Toute requête RAG de similarité vectorielle applique obligatoirement un filtre de
  clause SQL/Dataframe : `node_id IN (ancestor_ids)`, où `ancestor_ids` provient directement du calcul récursif CTE
  depuis SQLite pour le nœud courant. Les branches narratives scissionnaires restent ainsi hermétiquement isolées.

### 7.4 Contrats d'Interface Modulaires (Enveloppes Extensibles)

L'architecture adopte un découplage strict : chaque module échange via une enveloppe standardisée (`ModuleEnvelope`).
Le Sidecar (Module E) effectue ses mises à jour de World State en utilisant le format JSON Merge Patch (RFC 7396) validé
par Pydantic. En cas d'échec de validation du patch ou de timeout (`sidecar_status == 'failed'`), l'état complet T-1 du
nœud parent est impérativement cloné dans la table `node_states` pour le `node_id` courant T, afin de garantir
l'invariant relationnel 1:1 et d'éviter tout NULL lors des jointures ultérieures. Toutes les collections mutables dans
`world_state_json` (inventaires, états de personnages, quêtes, relations) sont modélisées sous forme de dictionnaires
clé-valeur (`dict`) et jamais de tableaux (`list`), afin d'éviter l'écrasement destructif des tableaux propre à
RFC 7396.

```json
{
  "contract_1_module_envelope": {
    "module_id": "module_d_critic",
    "provider_profile": "local_llama_server_slot_0",
    "status": "success",
    "latency_ms": 142,
    "tokens_used": 85,
    "data": {
      "pass": false,
      "violations": ["Godmoding: L'assistant a fait parler le personnage joueur."],
      "fix_directive": "Reformule la scène en décrivant uniquement les actions et répliques du PNJ Julien."
    }
  },
  "contract_2_critic_verdict": {
    "pass": false,
    "violations": ["Sycophancy: Julien cède la clé sans justification psychologique."],
    "fix_directive": "Julien doit négocier et exiger une contrepartie."
  },
  "contract_3_world_state_merge_patch": {
    "state_merge_patch": {
      "characters": { "julien": { "mefiance": 0.85 } },
      "inventory": { "player": { "cle_ruinee": { "qty": 1 }, "torche": null } }
    },
    "agenda_deltas": [
      { "agenda_id": "agenda_trahison_julien", "progress_delta": 0.25 }
    ],
    "scene_changed": false,
    "new_scene_cue": null,
    "episodic_summary": "Julien a cédé la clé rouillée au joueur sous la menace.",
    "importance": 0.8
  },
  "contract_4_entity_package": {
    "schema_version": "1.6",
    "invariants": {
      "name": "Capitaine Valer",
      "core_traits": ["Rigide", "Observateur", "Rancunier"]
    },
    "mutable_state": {
      "location": "Poste_de_Garde",
      "emotional_vector": { "peur": 0.1, "colere": 0.6 }
    },
    "hidden_agendas": [
      { "id": "agenda_arrestation", "target": "Joueur", "trigger_threshold": 0.8 }
    ],
    "stage_assets": {
      "sprite_manifest_id": "valer_v1_manifest"
    }
  }
}
```

> **Amendement acté (Gate Review M3, 2026-11-15).**
> - **Contrat 2** : chaque violation est préfixée par sa catégorie de la grille du Critic — `Sycophancy`, `OOC`,
>   `Godmoding`, `Coherence`, `Agenda` — au plus 5 violations (`grammars/critic_verdict.gbnf`).
> - **Contrat 3** : deux champs supplémentaires, `episodic_summary` (str | null, résumé factuel indexé dans LanceDB) et
>   `importance` (0.0 → 1.0, saillance du souvenir). `state_merge_patch` n'admet aucun tableau
>   (`grammars/json_merge_patch.gbnf`) et ne peut pas écrire `entities_overrides` (réservé aux éditions X-Ray).

> **Amendement acté (Gate Review M5, 2026-11-16) — Contrat 3, scène.** `scene_changed` n'est `true` que lorsque
> l'action **quitte le lieu courant** (ou que le décor change radicalement) ; un rebondissement dans le même lieu ne
> change pas la scène. `new_scene_cue` est alors un **libellé court de décor réutilisable** — lieu puis moment, 2 à 6
> mots, sans verbe ni action (ex. « Boutique de Julien, nuit ») — limité à **48 caractères** par
> `grammars/json_merge_patch.gbnf` ; sinon `null`. Ce libellé est la clé de l'index des décors du Stage (égalité exacte).

> **Amendement acté (Gate Review M4, 2026-11-15) — Endpoints multimodaux.**
>
> | Endpoint | Rôle | Réponses notables |
> |---|---|---|
> | `POST /system/pause-and-forge` | Lance une forge : `{session_id, characters: [{entity_id, appearance?, expressions[], outfits{nom: description}, seed?}], decors: [{cue, prompt?, seed?}]}` (8 personnages et 8 décors max) | 202 `{job}` ; 409 `FORGE_RUNNING` / `SIDECAR_PENDING` (avec `node_ids`) / `SIDECAR_RUNNING` / `TURN_IN_PROGRESS` ; 404 entité inconnue ; 422 `APPEARANCE_REQUIRED` ; 503 `COMFYUI_UNAVAILABLE` / `LLAMA_RELAUNCH_UNCONFIGURED` |
> | `GET /system/forge` | Liste des jobs de forge (mémoire du processus) | 200 |
> | `GET /system/forge/{job_id}` | Job détaillé : `status` (`queued`/`running`/`done`/`failed`), étapes (`stop_llm`, `wait_vram`, `character:*`, `decor:*`, `comfy_free`, `relaunch_llm`) avec durées, résultats | 200 ; 404 |
> | `GET /system/forge-status` | Disponibilité de ComfyUI, état du processus llama-server, job courant, liste des expressions | 200 |
> | `GET /assets/files/{path}` | Fichier d'asset sous `ASSETS_DIR` (toute traversée de répertoire est refusée) | 200 ; 404 |
> | `GET /sessions/{id}/decors` | Index des décors de la session `{cue: {url, prompt, seed, job_id}}` | 200 |
> | `POST /audio/nodes/{id}/synthesize` | Plan TTS du nœud (segments narration/dialogue, voix par personnage) ; seul le 1er segment est rendu immédiatement | 200 `{segments: [{index, voice, url, duration_s}]}` ; 409 `TTS_WITHHELD` (verdict Critic non validé) ; 503 `TTS_DISABLED` |
> | `GET /audio/nodes/{id}/segments/{i}.wav` | Rendu à la demande d'un segment (WAV mis en cache, verrou par clé) | 200 ; 404 `SEGMENT_NOT_FOUND` ; 409 `TTS_WITHHELD` |
> | `GET /audio/voices` | Voix disponibles et attribution par entité (`invariants.voice` explicite, sinon attribution unique et stable dans la session) | 200 |

### 7.5 Configuration Type llama-server & Matrice de Routage (RTX 4070 Ti Super 16 Go)

Ligne de commande de lancement de llama-server :

```shell
./llama-server \
    --model ./models/narrator_model_q4_k_m.gguf \
    --ctx-size 24576 \
    --n-gpu-layers 99 \
    --parallel 2 \
    --cont-batching \
    --cache-type-k q8_0 \
    --cache-type-v q8_0 \
    --port 8080
```

Exemple de Matrice de Routage des Modules (`routing_matrix.json`) :

```json
{
  "modules": {
    "module_a_forge": {
      "primary": { "type": "sota_manual_export", "provider": "openai_web_ui" },
      "fallback": { "type": "local_llama_server", "slot": 0, "gbnf_grammar": "entity_forge.gbnf" }
    },
    "module_b_sublimator": {
      "primary": { "type": "local_llama_server", "slot": 0, "temperature": 0.7 },
      "fallback": null
    },
    "module_c_narrator": {
      "primary": { "type": "local_llama_server", "slot": 0, "temperature": 0.85 },
      "fallback": { "type": "cloud_api", "provider": "openrouter", "model": "anthropic/claude-3-5-sonnet" }
    },
    "module_c_pacing": {
      "primary": { "type": "local_llama_server", "slot": 1, "temperature": 0.4, "gbnf_grammar": "pacing_directive.gbnf" },
      "fallback": null
    },
    "module_d_critic": {
      "primary": { "type": "local_llama_server", "slot": 0, "temperature": 0.1, "gbnf_grammar": "critic_verdict.gbnf" },
      "fallback": null
    },
    "module_e_world_updater": {
      "primary": { "type": "local_llama_server", "slot": 1, "temperature": 0.0, "gbnf_grammar": "json_merge_patch.gbnf" },
      "fallback": null
    },
    "module_f_tts": {
      "primary": { "type": "local_cpu_onnx", "engine": "kokoro-82m" },
      "fallback": { "type": "local_cpu_onnx", "engine": "piper" }
    }
  }
}
```

---

## 8. Backlog Fonctionnel & Roadmap de Ticketing Granulaire vers le MVP (v1.6.1 — Clean Baseline)

Cette section présente le découpage exhaustif des travaux sous forme de jalons incrémentaux (Milestones M0 à M5) et de
tickets atomiques pour piloter le développement itératif, le versionning strict et le suivi d'avancement jusqu'au MVP
jouable. Le jalon M6 (`v1.1.0-themes`) ouvre les évolutions post-MVP par le système de thèmes, le jalon M7 (`v1.2.0-bgm`)
ajoute la bande-son adaptative ; le jalon M8 (Extensions Immersives) préfigure les évolutions ultérieures, notamment
l'intégration d'un
moteur d'effets sonores environnementaux (SFX réactifs : bruits de pas, galop, chocs d'armes) pilotés dynamiquement par
des balises scéniques.

### 8.1 Jalon M0 — Socle d'Infrastructure, Persistance & Bus de Routage (v0.1.0-alpha)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| CORE-01 | Setup FastAPI & Config Manager | Initialisation du projet FastAPI, chargement dynamique de `routing_matrix.json` et variables `.env` avec support du hot-reload. | [x] Terminé |
| CORE-02 | Couche SQLite & Traversée DAG | Création des tables `sessions`, `entities`, `nodes` (avec `node_type`, `sidecar_status` et `assistant_output=""`), `node_states`, `meta_pins` dans `database.py`. Implémentation du verrouillage de `root_node_id` UNIQUE et du calcul d'ancêtres CTE. La création de session instancie le Nœud 0 racine (committed, state_override, `assistant_output=""`) et son `node_states` initial. | [x] Terminé |
| CORE-03 | Bus de Routage Modulaire & Fallback | `ProviderRouter` avec `ModuleEnvelope`. Connecteur llama-server (support `slot_id`, GBNF, `cache_prompt`), connecteur OpenAI/OpenRouter (injection automatique de directive JSONL sous provider Cloud) et bascule automatique en cas d'échec. | [x] Terminé |
| CORE-04 | Isolation Vectorielle LanceDB | Setup `memory_store.py` avec bge-m3 sur ONNX CPU. Application stricte du pré-filtrage `node_id IN (ancestor_ids)` lors des recherches RAG. | [x] Terminé |

### 8.2 Jalon M1 — Boucle Narrative Minimale & Observabilité X-Ray (v0.2.0-alpha)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| ORCH-01 | Assembleur de Contexte Déterministe | `PromptBuilder` : assemblage optimisé Prefix Cache (Socle commun en tête, directives dynamic-tail en fin) et gestion du budget tokens. | [x] Terminé |
| ORCH-02 | Endpoint Exécution Tour Narratif | `POST /turns/execute` : streaming optimiste SSE intercalant un `LineBufferedJsonlParser`, émettant des événements SSE typés, avec badge Critic et gestion des initiatives PNJ. | [x] Terminé |
| UI-01 | Layout Principal Frontend 3 Colonnes | Squelette React + TypeScript + Tailwind intégrant la structure 3 colonnes (Navigation gauche, Fil central, Inspecteur droit). | [x] Terminé |
| UI-02 | Inspecteur X-Ray v1 (Prompt & State) | Affichage du prompt avec coloration syntaxique des blocs, décompte des tokens, et `StateEditor` créant des nœuds enfant `'state_override'` avec `assistant_output=""`. | [x] Terminé |

### 8.3 Jalon M2 — Save Scumming Natif & Navigation DAG (v0.3.0-beta)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| DAG-01 | Visualisation & Navigation DAG | Projection légère `GET /sessions/{id}/tree` (`node_id`, `parent_id`, `node_type`, `sidecar_status`, extrait 80 car.) et blocage de Fork/Multi-Roll si `sidecar_status == 'pending'`. | [x] Terminé |
| DAG-02 | Mécanique de Fork & Édition Inline | Bifurcation et édition inline générant un nœud frère. Interdiction d'édition en nœud frère sur le nœud racine (`parent_id == None`, levée de HTTP 400). | [x] Terminé |
| DAG-03 | Multi-Roll Parallèle | `POST /turns/multi-roll` (si `sidecar_status != 'pending'`) : omission de `id_slot` (`slot: null`) pour répartition dynamique sur Slots 0 et 1 (M=2 par défaut en local, M=3+ en Cloud). | [x] Terminé |
| DAG-04 | State Diff & Méta-Extraction | Comparateur visuel de diff JSON entre deux nœuds divergents + mécanisme d'épinglage de faits (`meta_pins`) à réinjecter dans le prompt actif. | [x] Terminé |

### 8.4 Jalon M3 — Agents de Contrôle, Sublimateur & Agendas Cachés (v0.4.0-beta)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| MOD-A1 | Éditeur d'Entités & Agendas (Module A) | Interface CRUD isolant Invariants, Variables Mutables et Agendas Cachés des PNJ (avec jauges et seuils d'activation). | [x] Terminé |
| MOD-A2 | Hand-off SOTA (Prompt-Package) | Exportation en un clic du contexte/schéma d'un module pour LLM externe SOTA et réimportation sécurisée validée par Pydantic. | [x] Terminé |
| MOD-B1 | Sublimateur de Prompt (Module B) | Pre-processor enrichissant les saisies brutes utilisateur selon le style littéraire de la scène, avec option de validation/édition UI. | [x] Terminé |
| MOD-D1 | Boucle Critic Synchrone (Module D) | Audit optimiste synchrone sur Slot 0, blocage du TTS en attente du verdict, transition UI sur rejet et archivage des brouillons dans X-Ray. | [x] Terminé |
| MOD-E1 | Sidecar World State & Pacing (E & C) | Sidecar asynchrone sur Slot 1 : calcul JSON Merge Patch (RFC 7396) via `json_merge_patch.gbnf`, écriture `node_states`, `sidecar_status` à `'committed'` et overrides. | [x] Terminé |

### 8.5 Jalon M4 — Multimodalité Agile : TTS CPU & Visual Novel Prégénéré (v0.5.0-rc)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| MM-01 | Parseur de Balises Scéniques | Parseur `LineBufferedJsonlParser` streamable contraint par GBNF (et ignorant les démarcations Markdown ```` ``` ```` en secours) pour émettre des événements SSE typés (`stage_cue`, `text_chunk`, `sfx_cue`, `critic_verdict`). | [x] Terminé |
| MM-02 | Moteur TTS Local CPU | Génération audio réactive via Kokoro-82M / Piper ONNX sur CPU, attribution des voix par PNJ et lecteur intégré dans la colonne centrale. | [x] Terminé |
| MM-03 | Stage Visual Novel & Sprites UI | Affichage des arrière-plans et décors, gestion des sprites modulaires (expressions/tenues), transitions, assombrissement passif et rebond vertical synchronisé sur TTS. | [x] Terminé |
| MM-04 | Asset Factory & Mode Pause & Forge | `ProcessLifecycleManager` Python vérifiant l'absence de `sidecar_status=='pending'` (409 Conflict si actif), puis arrêtant proprement llama-server sous Windows/POSIX, polling pynvml (<1.5 Go VRAM), appel ComfyUI, `POST /free` et relance LLM. | [x] Terminé |

### 8.6 Jalon M5 — Stabilisation, Toggles Modulaires & Release MVP (v1.0.0-MVP)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| MVP-01 | Panneau de Contrôle Modulaire Global | Interrupteurs (toggles) à chaud pour chaque module (B, C, D, E, F) et choix du provider (Local vs Cloud) dans l'Inspecteur X-Ray. | [x] Terminé |
| MVP-02 | Export/Import de Campagne | Exportation et restauration complète de sessions (`.sqlite` + dossier `assets/` + index LanceDB) et gestion des profils de configuration. | [x] Terminé |
| MVP-03 | Tests E2E & Profilage VRAM | Banc d'essai sur 50+ tours continus validant le zéro-spillover VRAM avec multiplexage de slots et bascules Pause & Forge. | [x] Terminé |

### 8.7 Jalon M6 — Système de Thèmes Extensible & Polarité Clair / Sombre (v1.1.0-themes)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| THEME-01 | Design Tokens & Matrice Orthogonale `data-theme` × `data-mode` | `registry.ts`, `tokens.css` (`light-dark()`, `color-mix(in oklch)`), script anti-FOUC `index.html` (`better-silly.theme` / `better-silly.mode`), migration des composants vers les tokens sémantiques. | [x] Terminé |
| THEME-02 | Thème `classic` (Studio — Sombre & Clair) | `themes/classic.css` : ardoise `#0f1117` / `#161922` + indigo, studio clair `#f4f5f7` / `#ffffff`, Stage compact `220px`, bulles alignées ; contraste WCAG AA ; zéro régression Vitest / Playwright. | [x] Terminé |
| THEME-03 | Thème `jrpg-vn` (Chronique JRPG / Visual Novel — Sombre & Clair Grimoire) | `themes/jrpg-vn.css` : saphir `#090d1a` + verre dépoli + liserés or `#e2b857`, parchemin `#f6f1e3` / sépia `#2b2118` / bronze `#9e7328` ; `layoutMode: 'vn'` : Stage `44vh` en fondu, cartouche de nom, indicateur de fin de réplique, `--font-narrative`. | [x] Terminé |
| THEME-04 | Sélecteur UI & Audit Visuel Playwright Comparatif | Sélecteur `[Thème ▾] [☀ / ☾]` dans la barre supérieure ; `e2e/themes.spec.ts` (bascule à chaud + 4 captures 2×2 dans `tech_specs/v1.1.0-themes_ui_audit/`) ; `functional.spec.ts` 100 % vert sans changer de sélecteur. | [x] Terminé |
| THEME-05 | Support des Thèmes Externes (`data/themes/`) | `GET /config/themes` (Pydantic `ThemePackageSchema`, paires `[clair, sombre]` → `light-dark()`, rejet journalisé), `themes/loader.ts` (injection CSS dynamique, enregistrement `isCustom`). | [x] Terminé |

### 8.8 Jalon M7 — Moteur BGM Adaptatif & Forge Musicale (v1.2.0-bgm)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| BGM-01 | Indexation Sémantique CPU & Résolution BGM | `BgmEngine` (bge-m3 CPU, 0 Mo VRAM) : bibliothèques globale et de session, score cosinus + tension, seuil, hystérésis ; `GET /sessions/{id}/bgm`, `GET /assets/bgm/{path}` (anti-traversée). | [x] Terminé |
| BGM-02 | Événements SSE `bgm_cue` & Intégration Pipeline / Sidecar | Résolution persistée par le Sidecar (`sidecar_metadata.bgm`), `bgm_cue` sur changement de scène ou de palier, synchronisation Quick-Load (`GET /nodes/{id}`), module `module_f_bgm` (toggle à chaud, mode pur). | [x] Terminé |
| BGM-03 | Lecteur WebAudio Crossfade & Auto-Ducking | `bgmPlayer.ts` double canal, crossfade 2,5 s, boucle sans coupure, ducking 35 % (300 ms / 600 ms) pendant le TTS ; `BgmBar.tsx` (lecture / pause, titre, volume, ducking), thèmes clair / sombre. | [x] Terminé |
| BGM-04 | Forge Musicale ComfyUI (Pause & Forge) & Export Campagne | Cible `bgm` du Pause & Forge (ACE-Step détecté via `/object_info`, repli gracieux), OGG Vorbis, indexation immédiate ; `ForgeModal` ; `bgm/` dans l'archive de campagne. | [x] Terminé |
| BGM-05 | Validation E2E Playwright & Captures | `e2e/bgm.spec.ts` : `bgm_cue` au changement de scène, barre BGM en `classic` et `jrpg-vn`, forge d'une piste via la modale, 0 erreur console ; captures dans `tech_specs/v1.2.0-bgm_ui_audit/`. | [x] Terminé |

### 8.9 Jalon M8 — Mémoire Épistémique « Exocortex-Lite » (v1.3.0-cognition)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| COG-01 | Cloisonnement Épistémique & Projections Colorées | Contrat 3 `witnesses` / `perspective_notes` (GBNF), fusion déterministe avec la distribution du Stage, colonnes LanceDB migrées, filtrage dur `active_witnesses` ; un souvenir vécu par Mara seule n'est jamais rendu à Julien seul. | [x] Terminé |
| COG-02 | Moteur Hybride BM25 / Vecteur / 1-Hop & Anti-Overfitting | `graph_rag.py` (wikilinks, S_lex, S_hybride, garde-fou 0,62 / 0,52, Hop 1) ; Bloc 3 ∩ Bloc 4 = ∅ ; cooldown P38 −0,25 ; `nodes.rag_trace_json` (migration v4) ; Bloc 3 avec projections des présents. | [x] Terminé |
| COG-03 | Défragmentation de Lignée CPU, Évolution d'Arbitrage & X-Ray | `defragmenter.py` (fusion ≥ 0,85, arbitrage [0,72 ; 0,85[, `superseded_by_json` filtré par lignée) ; `rag_trace` exposé par `GET /nodes/{id}` ; onglet X-Ray « Mémoire » ; Vitest, Playwright, validation réelle llama-server, 0 Mo de VRAM. | [x] Terminé |

Gate M8 validée le 2026-11-16 (tag `v1.3.0-cognition`) ; amendements actés au § 5.6.

### 8.10 Jalon M9 — Extensions, Forge Interne & Visual Novel Plein Écran (v1.4.0-extensions)

| ID Ticket | Titre | Critères d'Acceptation & Sous-tâches | Statut |
|---|---|---|---|
| CLN-01 | Assainissement M8 & Finition Audio M7 | `resolve_speaker_name` (SSE, SQLite, fil, TTS), `PLAYER_ALIASES`, recoupement de lieu des témoins actifs, sélecteur de piste `[Auto]` / `[Manuel]` dans `BgmBar`. | [x] Terminé |
| EXT-01 | Moteur SFX Réactif & Canal Polyphonique WebAudio | `SfxEngine` CPU (manifeste auto-généré, score ≥ 0,55, LRU, cooldown 3 s), SSE `sfx`, module `module_f_sfx` (mode pur), endpoints catalogue / fichiers, `sfxPlayer.ts` polyphonique et procédural, hors ducking. | [x] Terminé |
| EXT-02 | Forgeur d'Entités Multi-Agents Interne | `EntityForger` (Architecte + Critic Pydantic + 1 réparation), `POST /entities/forge` (application atomique, 409), onglet « Forger avec l'IA » éditable. | [x] Terminé |
| UI-01 | Visual Novel Plein Écran & Mode « Flemme » à 4 Axes | `suggested_choices` (Contrat 3, GBNF, repli déterministe) ; `VnViewport` 100vw × 100vh, boîte de dialogue, dock, modales et tiroirs vitrés ; `ChoiceOverlay` ; layout `classic` conservé. | [x] Terminé |

Gate M9 validée et taguée (`v1.4.0-extensions`) ; amendements actés au § 5.7.

### 8.11 Version `v2.0.0-civilizational-seed` — Noyau Neuro-Symbolique, Audit Modulaire, Genèse & Hydratation (`V2-J1` à `V2-J4`)

Backlog complet et DoD transverse à 7 clauses (dont **Invariant Outillage One-Click**) : `docs/backlog_v2.0.0.md`.

| ID Ticket | Sprint / Jalon | Titre | Synthèse des livrables | Statut |
|---|---|---|---|---|
| `TAX-01.1` | S1 / `V2-J1` | 3 Grilles 3×3, Règle des 7 Coords & `SimulationHyperparams` | `backend/cognitive/taxonomy.py`, `models.py` (27 coords, 20 HPs JSON/YAML + hash) | [x] Terminé |
| `TAX-01.2` | S1 / `V2-J1` | Tenseur $P_{\text{world}}$ & `ConstrainedEntitySolver` | `world_tensor.py`, `solver.py` (4 règles fermées, 0 violation / 1 000 PNJ, < 10 ms) | [x] Terminé |
| `TAX-01.3` | S1 / `V2-J1` | Pipeline CPU Étages 1–3 (`bge-m3`, $I_{\text{eff}}$, `ActiveSubspace`) | `embedding_bridge.py`, `pipeline_stages_1_3.py` (projection signée, bruit $\epsilon_I$, $K \in \{1,2,3\}$) | [x] Terminé |
| `TAX-01.4` | S1 / `V2-J1` | Pipeline CPU Étages 4–7 (Intégrale duale, Porte binaire, Parallaxe, DAG) | `pipeline_stages_4_7.py`, `turn_engine.py` (immuabilité `P53`, `TurnCognitiveTrace`) | [x] Terminé |
| `TAX-01.5` | S1 / `V2-J1` | `LatentTransmissionProjector` & Budget *Thinking* `gemma-4` | `transmission.py`, `contracts.py`, `llama_cpp.py` (D4/D6 vs D10, `temp <= 0,85`, GBNF) | [x] Terminé |
| `AUDIT-01.1` | S1 / `V2-J1` | `AuditProfile`, `NullAdapter` VN, Planificateur CRN & `--dry-run` | `backend/audit/profile.py`, `adapters/base.py`, `planner.py`, `cli.py` | [x] Terminé |
| `AUDIT-01.2` | S1 / `V2-J1` | Exécuteur Isolé, Cache `bge-m3`, Reprise `.jsonl` & Sondes 1–5 | `runner.py`, `probes/` (stockage horodaté + archivage `tech_specs/audit/<version>/`) | [x] Terminé |
| `AUDIT-01.3` | S1 / `V2-J1` | Agrégateur Apparié, Détecteur de Coutures & Politique `freeze` | `aggregator.py` (`summary.json`, `seam_cases_sample.jsonl`, synergies 2D) | [x] Terminé |
| `AUDIT-01.4` | S1 / `V2-J1` | Triage Non-Destructif (CPU + LLM-Juge) & *Golden Set* | `triage.py`, `golden_set.py` (verrou FRR > 10 %, `evidence_span` mot pour mot) | [x] Terminé |
| `AUDIT-01.5` | S1 / `V2-J1` | Compilateur HTML Autonome 4 Onglets & Lanceur One-Click | `html_compiler.py` (Arène Blind A/B rideau fermé + export `.json`), `scripts/run_v2.ps1`, `RUN_V2_AUDIT.bat` | [x] Terminé |
| `CIV-01.1` | S2 / `V2-J2` | Passe 1 : Cristallisation Macroscopique en 1 Phrase + `seed` | `backend/civilization/macro_genesis.py`, endpoint `/civilization/generate`, grille 4×4 | [ ] À faire |
| `CIV-01.2` | S2 / `V2-J2` | Passe 2 : Peuplement (24–32 PNJ) & Simulation Silencieuse CPU | `silent_simulator.py` (< 50 ms CPU, bifurcations épistémiques, succession) | [ ] À faire |
| `CIV-01.3` | S2 / `V2-J2` | Chroniques LanceDB & Passe 3 (Atterrissage + `civilization_registry`) | `chronicle_extractor.py`, `landing_pass.py` (≤ 2 appels LLM total) | [ ] À faire |
| `CIV-01.4` | S2 / `V2-J2` | Pré-Seeding Archétypes de Décors, Aliasing & Contrat *Forge* | `backend/forge/location_seeder.py`, `situated_resolver.py` | [ ] À faire |
| `CIV-01.5` | S2 / `V2-J2` | Campagne d'Audit de Dérive Générationnelle (CPU Massif + 2D) | Profils `civ_cpu_ofat_9000.yaml`, `civ_cpu_2d_seams.yaml`, `civ_latin_hypercube.yaml` | [ ] À faire |
| `LAZY-01.1` | S3 / `V2-J3` | Détecteur de Mentions (`[[wikilinks]]`) & RAG Modulé par $I_{\text{eff}}$ | `backend/memory/mention_detector.py`, `epistemic_rag.py` (< 2 ms CPU) | [ ] À faire |
| `LAZY-01.2` | S3 / `V2-J3` | Hydratation Niveau 1 (Mention Indirecte) : Encart Vrais Poids | `lazy_hydrator.py` (`resolve_indirect_mentions`, ≤ 40 tokens, 0 LLM) | [ ] À faire |
| `LAZY-01.3` | S3 / `V2-J3` | Hydratation Niveau 2 (`stage_cue: enter`) : Matérialisation Volée | `lazy_hydrator.py` (`materialize_entity`, Slot 1 + GBNF < 1,5 s, DAG `P53`) | [ ] À faire |
| `LAZY-01.4` | S3 / `V2-J3` | Activation & Calibration Sonde 6 (`lazy_hydration`) | `backend/audit/probes/lazy_hydration.py`, prédicat `lore_encyclopedia_dump` | [ ] À faire |
| `SFX-01.1` | S3 / `V2-J3` | Refonte Audio / SFX (Vocabulaire Physique Fermé & Silence Défaut) | `backend/multimodal/sfx_manifest.json`, `sfx_dispatcher.py` | [ ] À faire |
| `UI-02.1` | S4 / `V2-J4` | Modale « Genèse de Monde (1 Phrase + Seed) » | `frontend/src/components/CivilizationGenesisModal.tsx` | [ ] À faire |
| `UI-02.2` | S4 / `V2-J4` | Registre Civilisationnel & Bouton *Forge* Situé | `CivilizationRegistryPanel.tsx`, intégration `ForgeModal.tsx` | [ ] À faire |
| `UI-02.3` | S4 / `V2-J4` | Cartographie Géométrique X-Ray (`EpistemicMemoryPanel.tsx`) | Mini-plan `ActiveSubspace`, bandeau $I_{\text{eff}}$, jauge duale & parallaxe | [ ] À faire |
| `AUDIT-02.1` | S4 / `V2-J4` | Audits « Fancy » Visuels ComfyUI & Onglet 5 HTML (Visuel) | `comfyui_adapter.py`, `probe_comfy_scene`, `probe_comfy_npc` | [ ] À faire |
| `AUDIT-02.2` | S4 / `V2-J4` | Audits « Fancy » Audio (`TTS`, `BGM/SFX`) & Suite Playwright E2E | `audio_adapter.py`, `probe_tts_voice`, `probe_bgm_sfx`, `v2_civilizational_seed.spec.ts` | [ ] À faire |
---

## 9. Fiches Détaillées des Tickets & Plan de Validation (Definition of Done — v1.6.1 — Clean Baseline)

### 9.1 Jalon M0 — Socle d'Infrastructure, Persistance & Bus de Routage (v0.1.0-alpha)

#### CORE-01 — Setup FastAPI & Config Manager

- **Jalon & Version cible** : M0 (v0.1.0-alpha) | **Dépendances amont** : Aucune.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/main.py`, `backend/config.py`, `config/routing_matrix.json`, `.env`.
  - Initialisation de l'application FastAPI, chargement dynamique et validation Pydantic via `RoutingMatrixConfig` au
    démarrage. Exposition de `GET /health` et `POST /config/reload` pour le rechargement à chaud de la matrice de
    routage sans redémarrage serveur. Latence cible pour `/config/reload` < 50 ms.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Si `routing_matrix.json` est absent ou malformé lors du rechargement, le système conserve la configuration
    précédente valide, émet un log d'erreur explicite et renvoie une réponse HTTP 400 structurée sans planter le serveur
    FastAPI.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Succès des tests pytest : `test_config_load_valid`, `test_config_hot_reload`, `test_config_invalid_json_fallback`.

#### CORE-02 — Couche SQLite & Traversée DAG

- **Jalon & Version cible** : M0 (v0.1.0-alpha) | **Dépendances amont** : CORE-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/database.py`, `backend/models/dag.py`.
  - Initialisation de SQLite en mode WAL. Création DDL des tables `sessions`, `entities`, `nodes` (avec `node_type`,
    `sidecar_status` et `assistant_output TEXT NOT NULL`), `node_states`, `meta_pins`. Contrainte d'unicité sur
    `sessions.root_node_id`. Lors de `POST /sessions`, le système crée atomiquement le Nœud 0 (`parent_id = NULL`,
    `node_type = 'state_override'`, `sidecar_status = 'committed'`, `assistant_output = ""`), le relie à `root_node_id`
    et insère dans `node_states` l'état initial consolidé des entités. Implémentation de `get_ancestor_ids(node_id)` via
    CTE récursive.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - En cas de référence à un `parent_id` inexistant, la méthode lève une `sqlite3.IntegrityError` interceptée en HTTP
    404. Toute tentative de mise à jour sur un nœud existant est proscrite au niveau ORM/SQL pour préserver
    l'immuabilité.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_dag_linear_ancestors`, `test_node_states_decoupled_commit`,
    `test_root_node_uniqueness_constraint`, `test_session_creation_bootstraps_committed_root_node`.

#### CORE-03 — Bus de Routage Modulaire & Fallback

- **Jalon & Version cible** : M0 (v0.1.0-alpha) | **Dépendances amont** : CORE-01, CORE-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/router/provider_router.py`, `backend/connectors/llama_cpp.py`,
    `backend/connectors/cloud_openai.py`.
  - Implémentation de `ProviderRouter.dispatch(module_id, payload)` wrappant chaque sortie dans une `ModuleEnvelope`.
    Gestion native du serveur local llama-server (support des arguments `slot_id`, grammaire GBNF et
    `cache_prompt: true`) et des providers Cloud (OpenAI, Anthropic, Gemini). En mode Cloud (sans GBNF native), le
    connecteur injecte automatiquement une directive stricte de formatage JSONL brut en fin de prompt Dynamic-Tail.
    Bascule automatique vers le provider fallback défini en matrice si le provider primaire échoue.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - En cas de timeout HTTP, d'erreur 500/429 Cloud ou de grammaire GBNF invalide, si `fallback` est non nul, la requête
    bascule de manière transparente. Si `fallback: null`, renvoi d'une `ModuleEnvelope` avec `status = "error"` et
    détails dans le payload.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_router_local_slot_and_gbnf`, `test_router_automatic_fallback_on_timeout`,
    `test_envelope_metrics_capture`.

#### CORE-04 — Isolation Vectorielle LanceDB

- **Jalon & Version cible** : M0 (v0.1.0-alpha) | **Dépendances amont** : CORE-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/memory/memory_store.py`.
  - Chargement du modèle d'embedding bge-m3 sur CPU via ONNX Runtime (empreinte VRAM : 0 Mo). Gestion de la table
    LanceDB `episodic_memories` (dimension 1024). Méthodes `add_memory(session_id, node_id, text, importance)` et
    `search_memories(session_id, ancestor_ids, query, top_k)` appliquant la clause de pré-filtrage stricte
    SQL/Dataframe `node_id IN (ancestor_ids)`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Si la liste `ancestor_ids` est vide ou qu'aucune mémoire n'est indexée pour ces nœuds, la fonction renvoie une liste
    vide immédiate sans exécuter d'inversion matricielle inutile.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_lancedb_cpu_embedding_zero_vram`, `test_rag_strict_branch_isolation` (vérification
    formelle que deux branches scissionnaires ne croisent jamais leurs résultats RAG).

### 9.2 Jalon M1 — Boucle Narrative Minimale & Observabilité X-Ray (v0.2.0-alpha)

#### ORCH-01 — Assembleur de Contexte Déterministe

- **Jalon & Version cible** : M1 (v0.2.0-alpha) | **Dépendances amont** : CORE-02, CORE-04.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/orchestrator/prompt_builder.py`.
  - Classe `PromptBuilder.build(node_id, user_input, role)` ordonnançant le socle commun (Univers, State, RAG,
    Historique) en tête de prompt pour maximiser le Prefix Cache de llama-server, et plaçant les directives dynamic-tail
    et le rôle (`[ROLE:...]`) en toute fin. Lors des appels `[ROLE: CRITIC]` et `[ROLE: WORLD_UPDATER]` au sein d'un
    tour T, le brouillon généré (`candidate_output`) n'est jamais inséré dans le Bloc 4 (Historique), mais injecté
    uniquement dans le Bloc 7 (Dynamic-Tail / Payload) afin de préserver l'exactitude des Blocs 1 à 4.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - En cas de saturation du budget de tokens, les Blocs 1 à 3 (Univers/Invariants, World State JSON, RAG Ancestral &
    Meta-Pins) sont sanctuarisés. Seul l'historique récent (Bloc 4) subit une éviction progressive des tours les plus
    anciens.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Validation des tests : `test_prefix_cache_header_consistency`, `test_role_directive_placement_at_tail`,
    `test_critic_and_updater_keep_prefix_blocks_1_to_4_unchanged`.

#### ORCH-02 — Endpoint Exécution Tour Narratif

- **Jalon & Version cible** : M1 (v0.2.0-alpha) | **Dépendances amont** : CORE-03, ORCH-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/api/turns.py`, `backend/orchestrator/turn_pipeline.py`.
  - Endpoint `POST /turns/execute`. Intercalation d'un `LineBufferedJsonlParser` entre le stream brut llama-server et
    le flux SSE FastAPI : dès qu'une ligne JSONL complète (`\n`) est validée, le backend émet un événement SSE typé
    (`event: stage_cue`, `event: text_chunk`, `event: sfx_cue`, `event: critic_verdict`) pour empêcher toute fuite
    d'accolades ou de clés JSON brutes dans l'UI. Support des initiatives PNJ (`user_raw_input` nul) et bascule UI avec
    notification et conservation du brouillon dans X-Ray en cas d'invalidation Critic.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Si le client se déconnecte en cours de streaming ou si le LLM renvoie une chaîne vide, la transaction SQLite est
    annulée pour empêcher la persistance d'un nœud fragmentaire corrompu.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Succès des tests : `test_optimistic_streaming_with_critic_retry`, `test_npc_initiative_null_input`,
    `test_sse_emits_typed_events_without_raw_json_leaks`.

#### UI-01 — Layout Principal Frontend 3 Colonnes

- **Jalon & Version cible** : M1 (v0.2.0-alpha) | **Dépendances amont** : Aucune.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/App.tsx`, `frontend/src/components/Layout3Col.tsx`, `frontend/src/store/sessionStore.ts`.
  - Mise en place du layout responsive 3 colonnes en React + TypeScript + Tailwind CSS (hauteur fixe 100vh sans scroll
    global). Synchronisation réactive via Zustand/Redux des 3 panneaux sur la variable `activeNodeId`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Le changement de `activeNodeId` doit rafraîchir instantanément et atomiquement la mise en brillance du DAG
    (gauche), la ligne temporelle des messages jusqu'à la racine (centre) et les données X-Ray (droite) sans
    désynchronisation visuelle.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Tests Vitest frontend validant le composant `Layout3Col` et la réactivité du store Zustand sur modification de
    `activeNodeId`.

#### UI-02 — Inspecteur X-Ray v1 (Prompt & State)

- **Jalon & Version cible** : M1 (v0.2.0-alpha) | **Dépendances amont** : UI-01, ORCH-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/components/xray/XRayPanel.tsx`, `frontend/src/components/xray/PromptViewer.tsx`,
    `frontend/src/components/xray/StateEditor.tsx`.
  - Onglets Prompt Viewer et World State. Toute modification manuelle d'état sauvegardée dans `StateEditor` génère un
    nouveau nœud enfant de type `'state_override'` avec `assistant_output = ""` et enregistre les surcharges dans
    `world_state_json.entities_overrides`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - En cas de saisie JSON invalide par l'utilisateur dans le State Editor, l'action "Sauvegarder les modifications" est
    bloquée et les erreurs de syntaxe sont surlignées en rouge.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests Vitest : `test_state_editor_creates_state_override_node`, `test_entities_overrides_persisted`.

### 9.3 Jalon M2 — Save Scumming Natif & Navigation DAG (v0.3.0-beta)

#### DAG-01 — Visualisation & Navigation DAG

- **Jalon & Version cible** : M2 (v0.3.0-beta) | **Dépendances amont** : CORE-02, UI-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/components/dag/DagTreeView.tsx`, `backend/api/sessions.py` (endpoint
    `GET /sessions/{id}/tree`).
  - L'endpoint `GET /sessions/{id}/tree` retourne une projection optimisée (`node_id`, `parent_id`, `node_type`,
    `branch_label`, `sidecar_status`, `created_at`, extrait de 80 caractères). Verrouillage visuel des actions de Fork
    et Multi-Roll si `sidecar_status == 'pending'`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Pour des arbres imposants (>100 nœuds), le composant graphique maintient des performances fluides de zoom/pan avec
    recentrage automatique sur le nœud actif.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_lightweight_tree_projection`, `test_actions_locked_when_sidecar_pending`.

#### DAG-02 — Mécanique de Fork & Édition Inline

- **Jalon & Version cible** : M2 (v0.3.0-beta) | **Dépendances amont** : DAG-01, ORCH-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/api/turns.py` (endpoints `POST /nodes/{id}/fork`, `POST /nodes/{id}/edit-sibling`),
    `frontend/src/components/feed/MessageBubble.tsx`.
  - Option de bifurcation explicite ("Fork ici"). L'édition en ligne d'un message historique utilisateur/assistant ne
    modifie jamais le nœud cible mais génère un nœud frère rattaché au même `parent_id`, créant automatiquement une
    nouvelle branche dans le DAG.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - La tentative d'édition en nœud frère sur le nœud racine (`parent_id == None`) lève une erreur métier HTTP 400
    (*Cannot create sibling of unique root node*), alignée avec `sessions.root_node_id UNIQUE`.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_inline_edit_creates_sibling`, `test_prevent_duplicate_root_node`.

#### DAG-03 — Multi-Roll Parallèle

- **Jalon & Version cible** : M2 (v0.3.0-beta) | **Dépendances amont** : CORE-03, ORCH-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/api/turns.py` (endpoint `POST /turns/multi-roll`),
    `frontend/src/components/feed/MultiRollSelector.tsx`.
  - Exécution parallèle autorisée uniquement lorsque `sidecar_status != 'pending'`. Le routeur omet l'attribut fixe
    `id_slot` (`slot: null`) afin que llama-server répartisse dynamiquement les requêtes sur les Slots 0 et 1, avec M=2
    par défaut en local (et M=3+ sur connecteur Cloud). Génération de M nœuds frères présentés dans un sélecteur de
    carrousel côté front.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Si l'une des M inférences échoue, l'API renvoie les M-1 nœuds valides générés au lieu de bloquer l'ensemble du
    batch.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Validation des tests : `test_multi_roll_creates_m_sibling_nodes`,
    `test_multi_roll_omits_fixed_slot_for_parallel_dispatch`.

#### DAG-04 — State Diff & Méta-Extraction (meta_pins)

- **Jalon & Version cible** : M2 (v0.3.0-beta) | **Dépendances amont** : CORE-02, UI-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/api/dag_tools.py` (endpoints `GET /nodes/diff`, `POST /meta-pins`),
    `frontend/src/components/xray/BranchDiffModal.tsx`.
  - Calcul du diff JSON visuel entre deux nœuds quelconques du DAG. Fonction d'épinglage (méta-extraction) stockant des
    extraits dans la table `meta_pins` et permettant leur injection trans-branche explicite dans le Bloc 3
    (*RAG Ancestral & Meta-Pins*, sanctuarisé) du `PromptBuilder`, conformément à la §3.3 et à ORCH-01.

> **Amendement acté (Gate Review M1, 2026-11-14).** Le texte d'origine indiquait « bloc 4 », en contradiction avec la
> §3.3 et ORCH-01. Le Bloc 3 est retenu comme référence unique : les méta-pins actifs sont donc sanctuarisés et ne sont
> jamais évincés par la gestion du budget de tokens.

- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Gestion des objets JSON profondément imbriqués sans plantage lors du calcul de diff. Les `meta_pins` désactivés par
    l'utilisateur sont ignorés lors de l'assemblage du prompt.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_json_diff_detects_nested_changes`, `test_meta_pin_injected_across_branches`.

### 9.4 Jalon M3 — Agents de Contrôle, Sublimateur & Agendas Cachés (v0.4.0-beta)

#### MOD-A1 — Éditeur d'Entités & Gestionnaire d'Agendas (Module A)

- **Jalon & Version cible** : M3 (v0.4.0-beta) | **Dépendances amont** : CORE-02, UI-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/api/entities.py`, `frontend/src/components/entities/EntityEditorModal.tsx`.
  - Interface et endpoints CRUD sur `entities`. Isolation formelle entre Invariants, Variables Mutables et Agendas
    Cachés des PNJ (objectifs, jauges de progression de 0.0 à 1.0, seuil d'activation).
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - En cas de suppression d'une entité déjà engagée dans des nœuds passés, le système effectue une suppression logique
    (soft delete) pour conserver la lisibilité des nœuds historiques.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Succès du test : `test_entity_crud_and_agenda_validation`.

#### MOD-A2 — Protocole Hand-off SOTA (Prompt-Package)

- **Jalon & Version cible** : M3 (v0.4.0-beta) | **Dépendances amont** : MOD-A1.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/orchestrator/handoff.py`, `frontend/src/components/entities/PromptPackageModal.tsx`.
  - Génération d'un Prompt-Package prêt à l'emploi (instructions littéraires + schéma JSON Pydantic strict). Analyseur
    d'import nettoyant automatiquement les balises Markdown type ```` ```json ```` et injectant les entités
    créées/modifiées dans le Module A.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Si la réponse de l'agent Cloud comporte du texte bavard autour du JSON ou manque de champs obligatoires, le parseur
    isole le JSON par regex et renvoie une erreur détaillée indiquant la clé exacte en défaut.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_handoff_export_contains_schema`, `test_handoff_import_strips_markdown_and_validates`.

#### MOD-B1 — Sublimateur de Prompt (Module B)

- **Jalon & Version cible** : M3 (v0.4.0-beta) | **Dépendances amont** : CORE-03, ORCH-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/modules/sublimator.py`, `frontend/src/components/feed/InputBar.tsx`.
  - Endpoint `POST /modules/sublimate` qui convertit les intentions succinctes de l'utilisateur en prose immersive
    adaptée au ton de la scène. Bouton de prévisualisation/édition dans la barre d'entrée.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Si le Module B est désactivé via toggle, la valeur `user_sublimated_text` reste nulle et `user_raw_input` alimente
    directement le prompt.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage du test : `test_sublimator_preserves_user_intent_and_stores_both_texts`.

#### MOD-D1 — Boucle de Rétroaction Synchrone — Critic (Module D)

- **Jalon & Version cible** : M3 (v0.4.0-beta) | **Dépendances amont** : CORE-03, ORCH-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/modules/critic.py`, `grammars/critic_verdict.gbnf`.
  - Validation du texte produit sur Slot 0 par l'agent Critic sous contrainte GBNF strict (verdict JSON). En cas
    d'invalidation (`pass == false`), ré-inférence silencieuse incorporant les remarques correctives (plafonné à
    `max_retries = 2`). Traçabilité complète des tentatives stockée dans `xray_metadata_json`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - En cas d'échecs répétés au-delà de `max_retries`, la dernière version est retenue et marquée d'un avertissement
    visuel dans l'inspecteur X-Ray.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_critic_optimistic_stream_interruption`, `test_tts_holds_until_critic_pass`,
    `test_rejected_draft_saved_in_xray`.

#### MOD-E1 — Sidecar Asynchrone — World State Updater & Directeur de Tension (Modules E & C)

- **Jalon & Version cible** : M3 (v0.4.0-beta) | **Dépendances amont** : CORE-03, CORE-04, ORCH-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/modules/world_updater.py`, `backend/modules/pacing_controller.py`,
    `grammars/json_merge_patch.gbnf`.
  - Exécution asynchrone non-bloquante en arrière-plan sur le Slot 1 de manière séquentielle (World State Updater puis
    Directeur de Tension / Résumeur) dès la fin du streaming narratif. Génération du patch de mise à jour du World State
    sous format JSON Merge Patch (RFC 7396) via `json_merge_patch.gbnf`, actualisation des Agendas PNJ, indexation
    vectorielle LanceDB et calcul des consignes du Directeur de Tension. En cas d'échec ou timeout
    (`sidecar_status == 'failed'`), l'état T-1 du parent est intégralement cloné dans `node_states` pour le nœud
    courant T.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Protection contre les accès concurrents si l'utilisateur soumet un nouveau tour avant la fin des processus
    asynchrones via un verrou applicatif par session.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_sidecar_json_merge_patch_rfc7396`, `test_sidecar_status_transition_to_committed`,
    `test_merge_patch_rejects_mutable_arrays`, `test_sidecar_failed_clones_parent_state_in_node_states`.

### 9.5 Jalon M4 — Multimodalité Agile : TTS CPU & Visual Novel Prégénéré (v0.5.0-rc)

#### MM-01 — Parseur de Balises Scéniques (`<stage>` et `<speaker>`)

- **Jalon & Version cible** : M4 (v0.5.0-rc) | **Dépendances amont** : ORCH-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/multimodal/tag_parser.py`, `frontend/src/utils/tagParser.ts`.
  - Mise en place du `LineBufferedJsonlParser` intercalé entre le stream brut et le flux SSE FastAPI. Extraction temps
    réel des lignes JSONL complètes pour émettre des événements SSE typés (`event: stage_cue`, `event: text_chunk`,
    `event: sfx_cue`, `event: critic_verdict`). Le parseur filtre et ignore silencieusement les démarcations Markdown
    (```` ```jsonl ````, ```` ```json ````, ```` ``` ````) en cas d'émission par un provider Cloud sans GBNF.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - En présence de balises tronquées ou mal formées générées par le LLM, le parseur réintroduit le texte brut sans
    interrompre le rendu UI.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Validation par les tests : `test_jsonl_gbnf_stream_parser`, `test_jsonl_stage_and_dialogue_dispatch`,
    `test_jsonl_parser_ignores_markdown_code_fences`.

#### MM-02 — Moteur TTS Local CPU (Kokoro-82M / Piper ONNX)

- **Jalon & Version cible** : M4 (v0.5.0-rc) | **Dépendances amont** : MM-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/multimodal/tts_engine.py`, `backend/api/audio.py`.
  - Synthèse vocale exécutée exclusivement sur CPU via Kokoro-82M ou Piper ONNX (0 Mo VRAM). Attribution
    d'identifiants de voix uniques par entité et génération des fichiers audio pré-bufférisés pour la lecture
    synchrone.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Nettoyage préventif des caractères orthographiques spéciaux et balises résiduelles avant soumission au moteur TTS.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests : `test_tts_cpu_inference_zero_vram`, `test_tts_voice_mapping_per_character`.

#### MM-03 — Stage Visual Novel & Sprites UI

- **Jalon & Version cible** : M4 (v0.5.0-rc) | **Dépendances amont** : MM-01, MM-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/components/stage/VisualNovelStage.tsx`,
    `frontend/src/components/stage/CharacterSprite.tsx`.
  - Composant de rendu scénique Visual Novel. Superposition des calques (décors et sprites modulaires base + tenue +
    expression). Assombrissement des personnages inactifs et animations de rebond synchronisées sur la lecture audio
    TTS.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Si une expression demandée est indisponible dans le manifeste du personnage, le composant bascule automatiquement
    sur l'expression neutre par défaut.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Validation par le test Vitest : `test_stage_renders_active_characters_and_fallback_expression`.

#### MM-04 — Pipeline "Asset Factory" & "Pause & Forge"

- **Jalon & Version cible** : M4 (v0.5.0-rc) | **Dépendances amont** : CORE-03, MM-03.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/multimodal/comfy_bridge.py`, `backend/api/assets.py`.
  - Implémentation du `ProcessLifecycleManager` (`asyncio.subprocess`) déclenché sur `POST /system/pause-and-forge`.
    Acquisition préalable du verrou de session (rejet HTTP 409 Conflict si `sidecar_status == 'pending'`). Arrêt propre
    de llama-server (TerminateProcess sous Windows / SIGTERM sous POSIX) avec
    `await asyncio.wait_for(proc.wait(), timeout=5.0)` (`proc.kill()` en secours), polling pynvml (<1.5 Go VRAM), appel
    ComfyUI, `POST /free` et relance automatique de llama-server.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Si le service ComfyUI est inaccessible, notification claire à l'utilisateur sans bloquer l'exécution textuelle de
    l'orchestrateur.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage des tests d'intégration : `test_process_lifecycle_manager_sigterm_and_relaunch`,
    `test_pause_and_forge_returns_409_when_sidecar_pending`.

> **Amendement acté (Gate Review M4, 2026-11-15).** Le seuil pynvml devient **< 2,0 Gio** (`FORGE_VRAM_THRESHOLD_GB =
> 2.0`, voir §7.1). Le statut final du job n'est publié qu'après la relance de llama-server validée par `GET /health`
> en HTTP 200. Pendant une forge active, tout nouveau tour ou Multi-Roll est refusé en `HTTP 409 FORGE_RUNNING` sur
> **toutes** les sessions. Si un llama-server est déjà à l'écoute au démarrage du backend, il est adopté par son port
> (psutil) ; l'arrêt couvre l'arbre de processus complet.

### 9.6 Jalon M5 — Stabilisation, Toggles Modulaires & Release MVP (v1.0.0-MVP)

#### MVP-01 — Panneau de Contrôle Modulaire Global

- **Jalon & Version cible** : M5 (v1.0.0-MVP) | **Dépendances amont** : UI-02, CORE-03.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/components/xray/ModuleControlPanel.tsx`, `backend/api/config.py`.
  - Panneau dans X-Ray permettant l'activation/désactivation à chaud de chaque module (Sublimateur, Pacing, Critic,
    Updater, TTS, Visuals) et la bascule dynamique des profils de routage (Local Slot / Cloud API / Manuel).
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - En désactivant tous les modules optionnels, l'orchestrateur bascule en mode conversationnel ultra-rapide tout en
    conservant la persistance DAG.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage du test : `test_hot_toggle_all_modules_off_runs_cleanly`.

> **Amendement acté (Gate Review M5, 2026-11-16).**
> - **API** : `GET /config/modules` renvoie, par module, `enabled`, `mode` (`local` | `cloud` | `manual`),
>   `available_modes`, profils `primary` / `fallback` effectifs, `overridden`, état du disjoncteur, ainsi que
>   `pure_mode` et `config_version`. `PATCH /config/modules` accepte
>   `{"modules": {id: {"enabled"?, "mode"?, "cloud"?: {"provider", "model"}}}, "reset"?: bool}` (404
>   `UNKNOWN_MODULE`, 422 `MODULE_NOT_TOGGLEABLE` pour le Narrateur et le Forgeur, 422 `MODE_NOT_AVAILABLE`,
>   rejet atomique). `POST /config/breakers/reset` réarme les disjoncteurs.
> - **Persistance** : les surcharges sont écrites dans `MODULE_CONTROLS_PATH` (`data/module_controls.json`), hors de
>   la matrice versionnée ; elles survivent au hot-reload de `routing_matrix.json` et au redémarrage. La matrice
>   effective = matrice versionnée + surcharges ; `ModuleRoute.enabled` (défaut `true`) est aussi accepté dans le
>   fichier. Bascule de mode : le profil choisi passe en primaire, l'ancien primaire LLM devient le fallback.
> - **F-Visuals** : nouveau module `module_f_visuals` (profil `local_comfyui`), coupé => `POST /system/pause-and-forge`
>   en 503 `VISUALS_DISABLED` et Stage masqué. F-TTS coupé => routes audio en 503 `TTS_DISABLED` (moteur absent :
>   `TTS_UNAVAILABLE`).
> - **Mode pur** : World Updater et Directeur de Tension coupés => aucun Sidecar ; le nœud et son état T-1
>   (`carry_over`, scène comprise) sont écrits dans la même transaction, `committed` d'emblée (Fork / Multi-Roll
>   immédiatement libres). C-Pacing coupé seul : métriques suivies, aucune consigne injectée.
> - **Disjoncteur** : par endpoint (`local_llama_server` commun aux deux slots, `cloud_api_{provider}`), ouvert au
>   premier échec de *connexion* (`connect_failure`), `ROUTER_BREAKER_COOLDOWN_S = 15` ; profil sauté en 0 ms
>   (`CIRCUIT_OPEN`), un appel d'essai à l'échéance ; réarmé à chaque relance de llama-server par le
>   `ProcessLifecycleManager`.

#### MVP-02 — Gestionnaire de Sauvegardes & Export de Campagne

- **Jalon & Version cible** : M5 (v1.0.0-MVP) | **Dépendances amont** : CORE-02, CORE-04.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/api/backup.py`, `frontend/src/components/dag/CampaignManagerModal.tsx`.
  - Export/Import d'une archive `.zip` contenant le dump SQLite de session, les assets du répertoire `assets/` et la
    table LanceDB. Ré-allocation propre des identifiants en cas de conflit d'importation.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Validation préalable du manifeste avant extraction. Rejet et alerte si le fichier d'archive est corrompu ou issu
    d'une version de schéma incompatible.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Passage du test : `test_campaign_export_and_reimport_roundtrip`.

> **Amendement acté (Gate Review M5, 2026-11-16).**
> - **Archive** (`better-silly-campaign`, `format_version 1`) : `manifest.json` (version de l'application,
>   `schema_version` = `PRAGMA user_version`, session, décomptes, `embedding: {model: bge-m3, dim: 1024}`, SHA-256 et
>   taille de chaque fichier), `session.sqlite` (base isolée : même DDL, triggers et user_version, mode `DELETE`),
>   `memories.arrow` (souvenirs `episodic_memories` de la session, vecteurs compris, Arrow IPC) et `assets/…`
>   (contenu de `{ASSETS_DIR}/{session_id}/`).
> - **Export** : `GET /sessions/{id}/export` (`application/zip`, `Content-Disposition`) ; 409 `SIDECAR_PENDING`
>   tant qu'un nœud de la session est `pending`.
> - **Import** : `POST /sessions/import`, archive en corps brut `application/zip` (aucune dépendance multipart).
>   Validation intégrale avant toute écriture : zip lisible et CRC (400 `ARCHIVE_CORRUPT`), chemins sûrs (400
>   `UNSAFE_PATH`), manifeste (400 `MANIFEST_MISSING`, 422 `MANIFEST_INVALID`), format / schéma / dimension
>   d'embedding (422 `UNSUPPORTED_FORMAT` / `SCHEMA_INCOMPATIBLE` / `EMBEDDING_INCOMPATIBLE`), fichiers en trop ou
>   manquants et empreintes (400 `ARCHIVE_TAMPERED` / `ARCHIVE_INCOMPLETE` / `CHECKSUM_MISMATCH`), `integrity_check`
>   SQLite et invariants du DAG (racine unique, parents présents, aucun nœud `pending`, 1:1 `node_states`, décomptes
>   = manifeste : 422 `ARCHIVE_INCONSISTENT`). Les schémas plus anciens sont migrés (ALTER additifs).
> - **Réallocation** : **tous** les UUID de la session (session, nœuds, entités, méta-pins, souvenirs) sont
>   réalloués à chaque import, par substitution exacte dans toutes les colonnes (identifiants, JSON d'état, X-Ray,
>   manifestes de sprites) et dans les chemins / index d'assets ; une archive est donc réimportable sans conflit.
>   Titre homonyme => suffixe ` (import N)`. Écritures dans l'ordre assets → LanceDB → transaction SQLite, avec
>   annulation complète en cas d'échec. Réponse 201 : session, décomptes et table `id_map` ancien → nouveau.

#### MVP-03 — Tests d'Intégration E2E & Profilage VRAM

- **Jalon & Version cible** : M5 (v1.0.0-MVP) | **Dépendances amont** : Tous les tickets M0 à M4.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `tests/e2e/test_full_session_benchmark.py`.
  - Scénario de test E2E automatisé simulant 50 tours continus (incorporant forks, multi-rolls, validation Critic,
    updates World State, TTS CPU et cycle Pause & Forge). Mesures télémétriques de la VRAM via pynvml.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Détection immédiate de toute dérive mémoire (memory leak) ou dépassement du seuil de 14,5 Go VRAM au cours du
    benchmark.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Assertions obligatoires : VRAM max <= 14.5 Go sur tout le run, 0 erreur SQLite/LanceDB, 100 % des nœuds
    parfaitement restaurables.

> **Amendement acté (Gate Review M5, 2026-11-16) — Métrique VRAM.** L'assertion VRAM porte sur le **moteur** :
> **VRAM dédiée max du processus `llama-server` / `ComfyUI` <= 14,5 Gio** et **mémoire partagée du moteur
> <= 0,5 Gio** (zéro débordement), mesurées en continu par les compteurs Windows « GPU Process Memory » (PDH) en
> complément de pynvml. La VRAM globale de la carte (NVML, bureau Windows compris) est relevée à titre informatif.
> Le débit de génération (>= 40 tok/s) sert de témoin indépendant du débordement. Banc :
> `E2E_REAL=1 pytest tests/e2e/test_full_session_benchmark.py` (données isolées `data/e2e/`).

### 9.7 Jalon M6 — Système de Thèmes Extensible & Polarité Clair / Sombre (v1.1.0-themes)

Architecture et contrats : § 5.4.

#### THEME-01 — Architecture Design Tokens & Matrice Orthogonale `data-theme` × `data-mode`

- **Jalon & Version cible** : M6 (v1.1.0-themes) | **Dépendances amont** : UI-01, UI-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/themes/registry.ts`, `frontend/src/styles/tokens.css`, `frontend/index.html`,
    `frontend/src/index.css`, `frontend/src/store/sessionStore.ts`, composants (`Layout3Col`, `NavigationPanel`,
    `FeedPanel`, `InputBar`, `XRayPanel`, `PromptViewer`, `StateEditor`, modales).
  - Variables CSS sémantiques sur `html[data-theme][data-mode]` (`light-dark()`, `color-mix(in oklch, …)`) ;
    utilitaires Tailwind adossés aux tokens ; suppression des couleurs codées en dur ; script inline anti-FOUC.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Une valeur `localStorage` inconnue ou un stockage inaccessible (navigation privée) retombe sur
    `classic` / `dark`, sans erreur.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Tests Vitest : `test_theme_registry_and_persistence`, `test_light_dark_mode_toggles_data_mode_attribute`.

#### THEME-02 — Thème `classic` (Orchestrateur / Studio — Sombre & Clair)

- **Jalon & Version cible** : M6 (v1.1.0-themes) | **Dépendances amont** : THEME-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/styles/themes/classic.css`.
  - Mode sombre ardoise neutre (`#0f1117` / `#161922`, accents indigo), mode clair studio lumineux (`#f4f5f7` /
    `#ffffff`), Stage compact (`220px`), bulles de chat alignées.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Contraste WCAG AA (≥ 4,5:1) des textes principal, secondaire et atténué sur les fonds canvas / panneau, et du
    texte sur accent, dans les deux modes.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Test Vitest de contraste `test_theme_tokens_meet_wcag_aa` ; aucune régression Vitest et Playwright.

#### THEME-03 — Thème `jrpg-vn` (Chronique JRPG / Visual Novel — Sombre & Clair Grimoire)

- **Jalon & Version cible** : M6 (v1.1.0-themes) | **Dépendances amont** : THEME-01, MM-03.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/styles/themes/jrpg-vn.css`, `frontend/src/components/feed/MessageBubble.tsx`,
    `frontend/src/components/stage/VisualNovelStage.tsx`.
  - Sombre : saphir `#090d1a`, panneaux translucides `backdrop-filter: blur(12px)`, double bordure et liserés or pâle
    `#e2b857`. Clair : parchemin `#f6f1e3`, encre sépia `#2b2118`, bordures bronze `#9e7328`. `layoutMode: 'vn'` :
    Stage `44vh` avec fondu dégradé, cartouche de nom en surplomb pour chaque réplique, indicateur de fin de réplique
    animé, `--font-narrative`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Une ligne de narration sans locuteur reste en prose (pas de cartouche) ; `prefers-reduced-motion` coupe
    l'animation de l'indicateur.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Test Vitest : `test_jrpg_vn_theme_renders_speaker_nameplate_and_vn_stage`.

#### THEME-04 — Sélecteur UI Header & Audit Visuel Playwright Comparatif

- **Jalon & Version cible** : M6 (v1.1.0-themes) | **Dépendances amont** : THEME-02, THEME-03.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/components/ThemeSwitcher.tsx`, `frontend/src/components/Layout3Col.tsx`,
    `frontend/e2e/themes.spec.ts`.
  - Sélecteur `[Thème ▾] [☀ / ☾]` dans la barre supérieure, bascule à chaud des thèmes et des modes.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Bascule sans rechargement ni perte d'état (session, nœud actif, lecture TTS).
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `e2e/themes.spec.ts` vert, 4 captures `01_classic_dark.png`, `02_classic_light.png`, `03_jrpg_vn_dark.png`,
    `04_jrpg_vn_light.png` dans `tech_specs/v1.1.0-themes_ui_audit/`, 0 erreur console ; les 4 scénarios de
    `functional.spec.ts` restent verts sans modification de leurs sélecteurs.

#### THEME-05 — Support des Thèmes Externes (`data/themes/`)

- **Jalon & Version cible** : M6 (v1.1.0-themes) | **Dépendances amont** : THEME-01, CORE-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/api/config.py`, `backend/config.py`, `frontend/src/themes/loader.ts`.
  - `GET /config/themes` : scan de `THEMES_DIR` (`data/themes/*.json`, ignoré s'il est vide ou absent), validation
    Pydantic `ThemePackageSchema`, tokens `str | [clair, sombre]` (paires compilées en `light-dark()`). Côté client :
    injection d'une feuille `:root[data-theme="<id>"]` et enregistrement dans le registre (`isCustom: true`).
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Fichier JSON malformé, schéma invalide, identifiant en collision avec un thème intégré ou valeur de token
    dangereuse (injection CSS) : paquet ignoré et journalisé, les autres thèmes restent servis.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Tests : `test_custom_theme_endpoint_validates_and_ignores_malformed` (pytest), `test_custom_theme_injected_in_registry`
    (Vitest).

### 9.8 Jalon M7 — Moteur BGM Adaptatif & Forge Musicale (v1.2.0-bgm)

Architecture et contrats : § 5.5.

#### BGM-01 — Indexation Sémantique CPU & Résolution BGM

- **Jalon & Version cible** : M7 (v1.2.0-bgm) | **Dépendances amont** : CORE-04, MOD-E1.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/multimodal/bgm_engine.py`, `backend/api/audio.py`, `backend/config.py`.
  - `BgmEngine` réutilisant l'instance bge-m3 ONNX CPU ; manifestes `index.json` (bibliothèque globale
    `{ASSETS_DIR}/bgm/global/` et `{ASSETS_DIR}/{session}/bgm/`) ; `resolve_bgm(session_id, scene_cue, tension_score)`
    combinant similarité cosinus et alignement de tension, avec seuil minimal et hystérésis.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Manifeste malformé ou fichier audio manquant : entrée ignorée et journalisée. Aucune piste au-dessus du seuil :
    résolution nulle (silence).
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Tests pytest : `test_bgm_semantic_matching_cpu_zero_vram`, `test_bgm_hysteresis_avoids_thrashing`.

#### BGM-02 — Événements SSE `bgm_cue` & Intégration Pipeline / Sidecar

- **Jalon & Version cible** : M7 (v1.2.0-bgm) | **Dépendances amont** : BGM-01, ORCH-02, MVP-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/modules/sidecar.py`, `backend/orchestrator/turn_pipeline.py`, `backend/api/nodes.py`,
    `config/routing_matrix.json`, `ModuleControlPanel`.
  - Résolution persistée dans `sidecar_metadata.bgm` ; événement SSE `bgm_cue` lorsque la piste recommandée change ;
    `GET /nodes/{id}` renvoie `bgm` (Quick-Load) ; module `module_f_bgm`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Module coupé (ou mode pur) : aucune résolution, aucun `bgm_cue`, flux SSE inchangé.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Tests pytest : `test_sidecar_emits_bgm_cue_on_scene_change`, `test_bgm_respects_module_toggle_and_pure_mode`.

#### BGM-03 — Lecteur WebAudio Crossfade & Auto-Ducking

- **Jalon & Version cible** : M7 (v1.2.0-bgm) | **Dépendances amont** : BGM-02, MM-02, THEME-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/src/utils/bgmPlayer.ts`, `frontend/src/components/feed/BgmBar.tsx`,
    `frontend/src/store/sessionStore.ts`.
  - Double canal WebAudio, crossfade 2,5 s, boucle sans coupure ; ducking à 35 % (300 ms) pendant le TTS, retour à
    100 % (600 ms) ; barre compacte : lecture / pause, titre, volume, bascule du ducking.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Autoplay refusé : piste en attente, démarrage au premier geste, aucune exception non capturée.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Tests Vitest : `test_bgm_player_crossfades_on_cue_change`, `test_bgm_auto_ducking_lowers_volume_during_tts`.

#### BGM-04 — Forge Musicale ComfyUI dans Pause & Forge & Export Campagne

- **Jalon & Version cible** : M7 (v1.2.0-bgm) | **Dépendances amont** : MM-04, MVP-02, BGM-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/multimodal/comfy_bridge.py`, `backend/api/assets.py`, `backend/orchestrator/campaign.py`,
    `frontend/src/components/stage/ForgeModal.tsx`.
  - Cible `bgm` du Pause & Forge (LLM arrêté, VRAM < 2,0 Gio) : modèle audio détecté via `/object_info`, graphe
    ACE-Step, boucle rendue continue, OGG Vorbis CPU, index de session mis à jour ; `bgm/` dans l'archive de campagne.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Aucun modèle audio : refus 422 `AUDIO_MODEL_UNAVAILABLE` si la musique est la seule cible, étape ignorée sinon.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - Tests : `test_forge_bgm_workflow_and_fallback_when_no_audio_model`, `test_campaign_export_reimport_includes_bgm_assets`.

#### BGM-05 — Validation E2E Playwright & Captures

- **Jalon & Version cible** : M7 (v1.2.0-bgm) | **Dépendances amont** : BGM-03, BGM-04, THEME-04.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `frontend/e2e/bgm.spec.ts`.
  - Parcours navigateur : `bgm_cue` au changement de scène, barre BGM en `classic` et `jrpg-vn`, forge d'une piste
    via la modale Forge, 0 erreur console.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `e2e/bgm.spec.ts` vert ; suites Playwright existantes vertes ; captures dans `tech_specs/v1.2.0-bgm_ui_audit/`.

### 9.9 Jalon M8 — Mémoire Épistémique « Exocortex-Lite » (v1.3.0-cognition)

Architecture, formules, réconciliation et amendements actés en Gate M8 : § 5.6. Les trois sprints sont séquentiels ; chacun se clôt par sa suite
pytest dédiée et la suite de non-régression complète à 100 % avant d'ouvrir le suivant.

#### COG-01 — Cloisonnement Épistémique (`witnesses`) & Projections Colorées Émergentes

- **Jalon & Version cible** : M8 (v1.3.0-cognition) | **Dépendances amont** : CORE-04, MOD-E1, MM-01, MM-03.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/models/contracts.py`, `grammars/json_merge_patch.gbnf`, `backend/orchestrator/prompt_builder.py`
    (consigne du rôle WORLD_UPDATER), `backend/memory/witnesses.py`, `backend/memory/memory_store.py`,
    `backend/modules/sidecar.py`, `backend/orchestrator/campaign.py`.
  - Contrat 3 étendu (`witnesses`, `perspective_notes` ; projections retenues si importance ≥ 0,65) ; témoins fusionnés
    avec la distribution du Stage ; migration LanceDB (`witnesses_json`, `perspective_json`, `wikilinks_json`,
    `superseded_by_json`) ; `add_memory(…, witnesses, perspective_notes, superseded_by)` ; `search_memories(…,
    active_witnesses)` et `active_perspectives` limitées aux présents.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Souvenirs antérieurs à M8 : publics (`*`). Archive de campagne v1.2 sans colonnes M8 : complétée à l'import.
  - Sortie LLM sans `witnesses` : les présents du Stage sont tout de même témoins.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `tests/test_cog01_epistemic_witnesses.py` vert ; suite de non-régression complète verte (Gate 1).

#### COG-02 — Moteur Anti-Bruit Hybride (BM25 + Vecteur + GraphRAG 1-Hop) & Anti-Overfitting

- **Jalon & Version cible** : M8 (v1.3.0-cognition) | **Dépendances amont** : COG-01, ORCH-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/memory/graph_rag.py`, `backend/memory/memory_store.py`, `backend/orchestrator/prompt_builder.py`,
    `backend/orchestrator/turn_pipeline.py`, `backend/database.py`, `backend/models/dag.py`, `backend/config.py`.
  - Score hybride et garde-fou ; Hop 1 sous isolation de lignée ; `exclude_node_ids` (Bloc 4 + nœud de préfixe) ;
    cooldown P38 ; `nodes.rag_trace_json` (SQLite v4) écrit à l'insertion ; Bloc 3 compact avec projections.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Requête hors sujet : 0 souvenir et Bloc 3 « (aucun) ». Rappel explicite d'un wikilink : le cooldown est levé.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `tests/test_cog02_hybrid_rag_antioverfit.py` vert ; suite de non-régression complète verte (Gate 2).

#### COG-03 — « Sommeil Profond » de Lignée (Défragmentation CPU & Évolution d'Arbitrage) + X-Ray

- **Jalon & Version cible** : M8 (v1.3.0-cognition) | **Dépendances amont** : COG-02, UI-02.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/memory/defragmenter.py`, `backend/modules/sidecar.py`, `backend/api/nodes.py`,
    `frontend/src/components/xray/XRayPanel.tsx`, `frontend/src/components/xray/EpistemicMemoryPanel.tsx`,
    `frontend/src/api/types.ts`.
  - `cosine_similarity` pur Python ; `LineageDefragmenter.consolidate_branch_memories` (Cas A fusion, Cas B
    arbitrage) ; `superseded_by_json` filtré par lignée ; trace et défragmentation exposées en X-Ray.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Une branche antérieure au nœud de consolidation voit toujours le souvenir d'origine. Défragmentation en échec :
    journalisée, sans invalider l'état du monde.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `tests/test_cog03_defragmenter_xray.py`, tests Vitest de l'X-Ray, `frontend/e2e/cognition.spec.ts` verts ;
    validation réelle sur llama-server (gemma-4-26B-A4B, 2 slots) : isolation entre deux PNJ, éviction Bloc 4,
    cooldown, dérive VRAM nulle (`nvidia-smi`), captures X-Ray ; rapport `tech_specs/M8_v1.3.0-cognition/gate_review_m8.md`.

### 9.10 Jalon M9 — Extensions, Forge Interne & Visual Novel Plein Écran (v1.4.0-extensions)

Architecture et réconciliation : § 5.7. Quatre sprints séquentiels ; chacun se clôt par sa suite dédiée et la
non-régression complète à 100 % (Gates 1 à 4).

#### CLN-01 — Résolution UUID Fil / TTS, Hygiène des Témoins & Sélecteur Manuel BGM

- **Jalon & Version cible** : M9 (v1.4.0-extensions) | **Dépendances amont** : COG-01, MM-02, BGM-03.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/memory/witnesses.py`, `backend/orchestrator/turn_pipeline.py`, `backend/multimodal/tts_engine.py`,
    `backend/orchestrator/prompt_builder.py`, `frontend/src/utils/tagParser.ts`, `frontend/src/components/feed/MessageBubble.tsx`,
    `frontend/src/components/feed/BgmBar.tsx`, `frontend/src/store/sessionStore.ts`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Un identifiant inconnu ou un nom libre (« Garde ») reste inchangé. Lieux inconnus : aucun recoupement.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `tests/test_cln01_cleanup.py` ; Vitest `bgm.test.tsx`, `stage.test.tsx` ; non-régression complète (Gate 1).

#### EXT-01 — Moteur SFX Réactif (Bruitages Environnementaux)

- **Jalon & Version cible** : M9 (v1.4.0-extensions) | **Dépendances amont** : MM-01, BGM-01, MVP-01, CLN-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/multimodal/sfx_engine.py`, `backend/orchestrator/turn_pipeline.py`, `backend/api/audio.py`,
    `backend/config.py`, `config/routing_matrix.json`, `frontend/src/utils/sfxPlayer.ts`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Aucun bruitage au-dessus du seuil : l'événement est ignoré silencieusement, sans altérer le TTS ni la BGM.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `tests/test_ext01_sfx.py` ; Vitest `sfx.test.tsx` ; non-régression complète (Gate 2).

#### EXT-02 — Forgeur d'Entités Multi-Agents Interne

- **Jalon & Version cible** : M9 (v1.4.0-extensions) | **Dépendances amont** : MOD-A1, MOD-A2, MOD-D1.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/modules/entity_forger.py`, `backend/models/contracts.py`, `grammars/entity_forge.gbnf`,
    `backend/api/entities.py`, `backend/database.py`, `frontend/src/components/entities/PromptPackageModal.tsx`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - Échec après réparation : 422 `FORGE_INVALID` avec les erreurs Pydantic, rien n'est écrit. Sidecar `pending` : 409.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `tests/test_ext02_entity_forger.py` ; Vitest `handoff.test.tsx` ; non-régression complète (Gate 3).

#### UI-01 — Visual Novel Plein Écran & Mode « Flemme / Low-Input » à 4 Axes

- **Jalon & Version cible** : M9 (v1.4.0-extensions) | **Dépendances amont** : MOD-E1, MM-03, THEME-01, CLN-01.
- **Spécification Technique & Fichiers Cibles** :
  - Fichiers : `backend/models/contracts.py`, `grammars/json_merge_patch.gbnf`, `backend/orchestrator/prompt_builder.py`,
    `backend/modules/sidecar.py`, `backend/modules/choices.py`, `backend/api/nodes.py`, `frontend/src/components/vn/*`,
    `frontend/src/App.tsx`, `frontend/src/themes/registry.ts`, `frontend/src/components/feed/InputBar.tsx`.
- **Attendus Fonctionnels & Gestion des Cas Limites (Edge Cases)** :
  - World Updater coupé, mode pur ou choix LLM incomplets : repli déterministe ; le mode Flemme reste utilisable.
- **Definition of Done (DoD) & Tests Unitaires / Intégration Requis** :
  - `tests/test_ui01_choices.py`, Vitest `vn_ui.test.tsx`, Playwright `e2e/vn_fullscreen.spec.ts`, essai réel sur
    llama-server ; captures dans `tech_specs/v1.4.0-extensions_ui_audit/` ; rapport
    `tech_specs/M9_v1.4.0-extensions/gate_review_m9.md` (Gate 4).

### 9.11 Version `v2.0.0-civilizational-seed` (Sprints 1 à 4 — Jalons `V2-J1` à `V2-J4`)

Architecture détaillée au § 5.8 et dans `docs/specs_v2.0.0_civilizational_seed.md` ; fiches complètes des 25 tickets,
critères d'acceptation et DoD transverse à 7 clauses (incluant l'Invariant Outillage One-Click `scripts/run_v2.ps1` +
`RUN_V2_AUDIT.bat`) dans `docs/backlog_v2.0.0.md`.

- **Sprint 1 (`V2-J1` — `TAX-01.1` à `TAX-01.5`, `AUDIT-01.1` à `AUDIT-01.5`) :** implémenté et validé (`21 passed`,
  couverture 93 %, non-régression `212 passed`, campagne CPU 5 520 runs en 9,64 s, Passe 2 `gemma-4` 80 runs). Archive :
  `tech_specs/v2.0.0-civilizational-seed/SPRINT_1_RUNDOWN.md`, `TEST_REPORT_SPRINT_1.md` et
  `tech_specs/audit/v2.0.0-civilizational-seed/`. En attente de la boucle Correction 1 (`<|channel>thought`, calibrage
  $I_{\text{eff}}$ / Sonde 1) et du premier *Golden Set* humain pour sceller `V2-J1`.
- **Sprint 2 (`V2-J2` — `CIV-01.1` à `CIV-01.5`) :** genèse 1 phrase + `seed`, simulation silencieuse CPU < 50 ms,
  chroniques LanceDB, pré-seeding décors aliasés et audit CPU massif.
- **Sprint 3 (`V2-J3` — `LAZY-01.1` à `LAZY-01.4`, `SFX-01.1`) :** détection `[[wikilinks]]`, RAG modulé par
  $I_{\text{eff}}$, hydratation Niveaux 1 & 2 (< 1,5 s), Sonde 6 et garde-fous SFX silence par défaut.
- **Sprint 4 (`V2-J4` — `UI-02.1` à `UI-02.3`, `AUDIT-02.1`, `AUDIT-02.2`) :** Modale Genèse, Registre, *Forge* située,
  X-Ray géométrique, audits multimodaux « Fancy » (ComfyUI, TTS, BGM/SFX) et suite E2E Playwright.
