# SYNTHÈSE EXHAUSTIVE DES CONCEPTS, MÉCANIQUES & FONCTIONNALITÉS — VERSION `v2.0.0` (`v2.0.0-civilizational-seed`)

## Recueil Intégral des Spécifications, Pipeline Cognitif en 7 Étages, Intelligence Située, Intégrale Duale, Parallaxe, Forge Procédurale & Protocole d'Audit Modulaire

| Métadonnée | Valeur |
| :--- | :--- |
| **Version & Jalon** | **`v2.0.0` (`v2.0.0-civilizational-seed`)** — succède à `v1.4.0-extensions` (M9). Portes Go/No-Go : **`V2-J1` à `V2-J4`**. |
| **Document source migré** | Consolidation intégrale de `tech_specs/synth_se_exhaustive_m9_5_v1_4_5_r_vision_unifi_e_protocole_d_audit_modulaire.md` (ancien intitulé provisoire `M9.5 / v1.4.5`), alignée sur l'arborescence réelle du dépôt (`v1.4.0`). |
| **Périmètre couvert** | Ensemble unifié des fonctionnalités, architectures mathématiques, mécaniques de transmission, modulation cognitive de `gemma-4`, forge procédurale et protocole d'audit modulaire pour **`v2.0.0-civilizational-seed`**, intégrant la Couverture de Markov (Friston), l'intégrale + seuil adaptatif (vérité locale généralisée), l'intelligence située ($I_{\text{eff}}$) et la phénoménologie de la coupe (sous-espace fermé, synesthésie relative, parallaxe cognitive). |
| **Qualification technique** | **Architecture cognitive neuro-symbolique légère** couplant un **système dynamique en sous-espace latent ($7\text{D}$ dans $1024\text{D}$)**, un **RAG épistémique conditionné par l'état**, une **modulation réelle de bande passante cognitive (System 1 / System 2)**, une **Couverture de Markov computationnelle** codant l'interface sociale et épistémique de chaque agent, et un **banc d'audit scientifique modulaire**. |
| **Méthode de développement** | **Progression asymptotique par bonds et corrections (Sprint $\to$ Audit $\to$ Correction) :** construction d'un noyau cognitif isolable et auditable à l'aveugle (modules VN désactivés sur `NullAdapter`), détection empirique des coutures par balayages appariés, puis branchement progressif des adaptateurs visuels et audio. |
| **Budget Matériel & VRAM** | **$0\text{ Mo}$ de VRAM supplémentaire** : $100\%$ des grilles $3 \times 3$, du solveur déterministe, des projections vectorielles signées `bge-m3`, de l'intelligence située, de l'intégrale duale, des seuils binaires, du suivi de parallaxe, de la simulation multi-générationnelle des poids, de la détection de mentions et des batchs d'audit CPU s'exécutent sur **CPU / RAM système**. `llama-server` (`gemma-4-26B-A4B`) reste strictement borné à $\approx 13,65\text{ Gio}$ VRAM, avec une **réduction nette de la latence moyenne** grâce au pilotage du budget de *thinking*. |
| **Principe Directeur** | Rétrograder `gemma-4` au rang de **moteur de rendu linguistique à budget de réflexion piloté** et séparer strictement **le Moteur** (membrane statistique, contraintes écologiques, neurone de décision et de bande passante CPU), **la Transmission** (contraste différentiel incarné sans décimales ni double appel LLM), **l'Audit** (vérification empirique non-destructive) et **l'Incarnation** (dialogue + forge visuelle et sonore à la demande). |

---

## 0. ALIGNEMENT AVEC LA CODEBASE `v1.4.0`

L'audit de la codebase existante (`v1.4.0-extensions`) établit la cartographie réelle des modules et points d'intégration :

| Composant Spécifié | Emplacement Réel dans le Dépôt | Statut / Note d'Alignement |
| :--- | :--- | :--- |
| Noyau cognitif `TAX-01` & pipeline 7 étages | `backend/cognitive/` (nouveau package) | Aucun `latent_space.py` préexistant : implémentation *greenfield* propre et modulaire. |
| Embeddings `bge-m3` CPU (1024D) | `backend/memory/memory_store.py` (`OnnxEmbedder`) $\to$ encapsulé par `backend/cognitive/embedding_bridge.py` | `OnnxEmbedder` impose déjà `CPUExecutionProvider` sur `models/bge-m3-onnx/model.onnx`. Réutilisation directe, $0\text{ Mo}$ VRAM. |
| Client `llama-server` & budget *thinking* | `backend/connectors/llama_cpp.py` (`LlamaCppConnector`) & `backend/models/contracts.py` (`ModuleRequest`) | Remplace la référence générique `backend/llm/client.py`. Extension rétrocompatible de `ModuleRequest` (`thinking_budget`) et `LlamaCppConnector` (cache de template par état `enable_thinking` + plafond `temperature <= 0.85` optionnel sans toucher aux grammaires GBNF). |
| Assembleur de prompt (`PromptBuilder`) | `backend/orchestrator/prompt_builder.py` | Conserve la structure Blocs 1–4 (Prefix Cache) et 5–7 (Dynamic-Tail) ; les encarts `LatentTransmissionProjector` s'injectent dans la queue dynamique (Bloc 5 / directives) sans invalider le préfixe commun. |
| Persistance SQLite & Immuabilité DAG (`P53`) | `backend/database.py` (`SCHEMA_VERSION = 4`) | Triggers SQL `trg_nodes_immutable` et `trg_node_states_write_once` déjà actifs. `world_state_json` est immuable par nœud ; `world_tensor` / `civilization_registry` y vivent nativement (ou migration additive v5 en Sprint 2). |
| Mémoire épisodique LanceDB | `backend/memory/memory_store.py`, `graph_rag.py`, `witnesses.py` | Table `episodic_memories` (`vector[1024]`, `witnesses_json`, `perspective_json`, `wikilinks_json`). Prête pour `CIV-01` (Sprint 2) et `LAZY-01` (Sprint 3). |
| Couche Multimodale / VN | `backend/multimodal/` (`comfy_bridge.py`, `tts_engine.py`, `bgm_engine.py`, `sfx_engine.py`) | Isolée derrière des interfaces abstraites + `NullAdapter` dans `backend/audit/adapters/base.py` (désactivés par défaut en Sprint 1). La refonte `SFX-01` (Sprint 3) s'intègrera dans `backend/multimodal/`. |
| Frontend X-Ray & Forge | `frontend/src/components/xray/EpistemicMemoryPanel.tsx`, `frontend/src/components/stage/ForgeModal.tsx` | Hors périmètre Sprint 1 (Sprint 4 `UI-02`). |
| Harnais d'audit & Campagnes isolées | `backend/audit/` + `audits/runs/<YYYYMMDD_HHMMSS>_<audit_id>/` | Chaque campagne crée son dossier horodaté autonome (`profile.yaml`, `runs.jsonl`, `summary.json`, `seam_cases_sample.jsonl`, `report.html`). |
| Outillage One-Click (Serveurs + Tests + Audits) | `scripts/run_v2.ps1` + `RUN_V2_AUDIT.bat` | Orchestrateur modulaire à registre de services (`llama_server` actif en Sprint 1 ; emplacements `backend_api`, `frontend_ui`, `comfyui`, `tts` prêts pour Sprints 2–4). **Règle permanente v2.0.0** : tout nouveau serveur, service multimodal, profil d'audit ou suite de tests (incluant Playwright E2E) doit y être branché avant clôture du sprint. |

---

## TABLE DES MATIÈRES

1. [Vue d'Ensemble : L'Architecture Neuro-Symbolique en 4 Couches](#1-vue-densemble--larchitecture-neuro-symbolique-en-4-couches)
2. [Les Trois Grilles Topologiques $3 \times 3$ & la Règle des 7 Coordonnées (`TAX-01`)](#2-les-trois-grilles-topologiques-3-times-3--la-règle-des-7-coordonnées-tax-01)
3. [Le Monde comme Tenseur de Probabilité & le Solveur à Contraintes Fermées](#3-le-monde-comme-tenseur-de-probabilité--le-solveur-à-contraintes-fermées)
4. [Le Neurone Cognitif par PNJ : Pipeline CPU en 7 Étages (`bge-m3`, Intelligence Située, Intégrale Duale, Seuil Universel & Parallaxe)](#4-le-neurone-cognitif-par-pnj--pipeline-cpu-en-7-étages-bge-m3-intelligence-située-intégrale-duale-seuil-universel--parallaxe)
5. [La « Transmission » : Synesthésie Relative & Contraste Différentiel (`LatentTransmissionProjector`)](#5-la--transmission---synesthésie-relative--contraste-différentiel-latenttransmissionprojector)
6. [Genèse Civilisationnelle en 1 Phrase, Bifurcation Épistémique & Simulation Multi-Générationnelle (`CIV-01`)](#6-genèse-civilisationnelle-en-1-phrase-bifurcation-épistémique--simulation-multi-générationnelle-civ-01)
7. [Hydratation Paresseuse & Résolution à la Volée par Mention (`LAZY-01`)](#7-hydratation-paresseuse--résolution-à-la-volée-par-mention-lazy-01)
8. [Forge de Décors Pré-Seedés, Aliasing Déterministe & Actualisation Située](#8-forge-de-décors-pré-seedés-aliasing-déterministe--actualisation-située)
9. [Garde-Fous Audio / SFX (Éviter l'Effet « Bruit Random »)](#9-garde-fous-audio--sfx-éviter-leffet--bruit-random-)
10. [Protocole d'Audit Modulaire, Hyperparamètres (`SimulationHyperparams`), Détection de Coutures & Rapport HTML](#10-protocole-daudit-modulaire-hyperparamètres-simulationhyperparams-détection-de-coutures--rapport-html)
11. [Interfaces Utilisateur (`UI-02`) & Plan d'Exécution Asymptotique (`V2-J1` à `V2-J4`)](#11-interfaces-utilisateur-ui-02--plan-dexécution-asymptotique-v2-j1-à-v2-j4)

---

## 1. VUE D'ENSEMBLE : L'ARCHITECTURE NEURO-SYMBOLIQUE EN 4 COUCHES

Le passage de `v1.4.0-extensions` (M9) à **`v2.0.0-civilizational-seed`** transforme un RAG narratif en une **interface sociale et épistémique computationnelle** inspirée des histoires émergentes de *Dwarf Fortress* et de la mécanique des couvertures de Markov. Il évite quatre écueils majeurs :

* **Le clonage sémantique** (axes répétitifs ou PNJ interchangeables générés par le LLM).
* **La sycophancie / plasticité molle du LLM** (un personnage qui cède sans résistance ou refuse arbitrairement faute d'état décisionnel externe).
* **La caricature cognitive** (demander à un LLM de « jouer l'idiot » ou dégrader brutalement sa `temperature` au risque de produire une bouillie syntaxique qui casse les grammaires GBNF).
* **L'effet « clunky »** (tableaux de décimales brutes récités par le modèle ou doubles appels LLM de compression coûteux en latence).

L'architecture complète s'articule autour de quatre couches étanches :

1. **Couche Topologique & Écologique (`TAX-01`) :** Trois grilles canoniques $3 \times 3$ (27 coordonnées) structurant chaque entité en **7 directions** (3 narratives + 3 sociales + 1 alignement à forte hystérésis), pilotées par un tenseur de probabilité mondial et un solveur déterministe à contraintes fermées.
2. **Couche Dynamique, Attentionnelle & Décisionnelle (Pipeline CPU en 7 étages) :** Chaque PNJ opère comme une **Couverture de Markov computationnelle** encastrée dans l'espace $1024\text{D}$ de `bge-m3`. Ses entrées sensorielles sont des **projections signées** ($s_k \in [-1, +1]$), une **intégrale d'intelligence située** ($I_{\text{eff}}$) module sa bande passante réelle (bruit perceptif $\epsilon_I$, taille $K \in \{1, 2, 3\}$ de `ActiveSubspace`, profondeur RAG et budget de *thinking* `gemma-4`), son **intégrale duale** ($J_{\text{global}} / J_{\text{actif}}$) pondère fond caractériel et focus du moment, un **opérateur binaire universel** (`BinaryGateOperator`) tranche ses sorties discrètes contre un seuil adaptatif $\theta_{\text{eff}}$, et la satiété $f_k$ génère de la **parallaxe cognitive** ($\Delta_{\text{parallaxe}}$).
3. **Couche de Transmission (`LatentTransmissionProjector`) :** Traducteur déterministe CPU appliquant la **synesthésie relative** : il n'étiquette jamais un axe de manière absolue, mais code le **régime de contraste** entre les $K$ axes actifs (mono-axe en tunnel si $K = 1$, contraste binaire si $K = 2$, triangulation si $K = 3$), couplé au verdict binaire et à l'éventuel glissement de parallaxe ($\approx 25\text{--}40\text{ tokens}$, $0$ appel LLM en amont).
4. **Couche Macro-Civilisationnelle, Hydratation Paresseuse, Audit & Forge Aliasée (`CIV-01`, `LAZY-01`, `AUDIT-01`, `UI-02`) :** Genèse bipolaire en 1 phrase + `seed`, simulation silencieuse multi-générationnelle des poids (produisant des bifurcations épistémiques et des schismes), RAG épistémique conditionné par l'état avec réveil à la volée des PNJ dormants par mention (`[[wikilinks]]`), décors pré-seedés actualisables au clic sur *Forge*, et banc d'audit modulaire capable de tester isolément le noyau pur puis la couche VN multimodale.

---

## 2. LES TROIS GRILLES TOPOLOGIQUES $3 \times 3$ & LA RÈGLE DES 7 COORDONNÉES (`TAX-01`)

Chaque entité (PNJ actif, PNJ dormant ou pôle macroscopique) est définie par **exactement 7 coordonnées** tirées dans un référentiel fermé de $3 \times 9 = 27$ cases :

* **3 coordonnées Narratives** : **1 choix obligatoire par ligne** de `NARRATIVE_GRID`.
* **3 coordonnées Sociales** : **1 choix obligatoire par ligne** de `SOCIAL_GRID`.
* **1 coordonnée d'Alignement** : **1 choix unique** dans `ALIGNMENT_GRID`, doté d'une **hystérésis éthique élevée** ($\rho_7 \in [0,85 ; 0,95]$, taux d'apprentissage réduit $\eta_{\text{align}} = 0,02$ contre $\eta = 0,12$ pour les 6 autres axes).
* La **singularité individuelle** (`P3`) s'incarne dans la **`anchor_phrase` propre à chaque PNJ** sur chacun de ses 7 axes, ainsi que dans ses poids continus $w_k$, densités $\rho_k$, sensibilité attentionnelle $\lambda_0$ et capacité cognitive de base $I_0$.

### 2.1 Grille I — Domaine Narratif (`NARRATIVE_GRID` : 1 choix par ligne)

| Ligne / Colonne | Col. 1 : **Conserver** *(Tenir / Protéger)* | Col. 2 : **Exploiter** *(Mesurer / Utiliser)* | Col. 3 : **Subvertir** *(Franchir / Transformer)* |
| :--- | :--- | :--- | :--- |
| **Ligne 1 : Matière & Ressources** | `matiere_sanctuaire` | `matiere_levier` | `matiere_rupture` |
| **Ligne 2 : Règle & Causalité** | `regle_tradition` | `regle_preuve` | `regle_detournement` |
| **Ligne 3 : Secret & Inconnu** | `secret_verrou` | `secret_piste` | `secret_revelation` |

### 2.2 Grille II — Domaine Social (`SOCIAL_GRID` : 1 choix par ligne)

| Ligne / Colonne | Col. 1 : **Statut & Face** *(Rang, image, prestige)* | Col. 2 : **Influence & Jeu** *(Orientation, ruse, levier)* | Col. 3 : **Affect & Cohérence** *(Vécu intérieur, accord)* |
| :--- | :--- | :--- | :--- |
| **Ligne 1 : Périmètre Fermé** | `social_bastion` | `social_masque` | `social_retrait` |
| **Ligne 2 : Échange Symétrique** | `social_pacte` | `social_negociation` | `social_miroir` |
| **Ligne 3 : Ouverture & Emprise** | `social_ascendant` | `social_obliquite` | `social_resonance` |

### 2.3 Grille III — Domaine Éthique (`ALIGNMENT_GRID` : 1 choix global à haute hystérésis)

| Ligne / Colonne | Col. 1 : **Bon** *(Altruisme / Préservation)* | Col. 2 : **Neutre** *(Pragmatisme / Équilibre)* | Col. 3 : **Mauvais** *(Prédation / Domination)* |
| :--- | :--- | :--- | :--- |
| **Ligne 1 : Loyal** *(Ordre / Code)* | `loyal_bon` | `loyal_neutre` | `loyal_mauvais` |
| **Ligne 2 : Neutre** *(Situationnel)* | `neutre_bon` | `neutre_strict` | `neutre_mauvais` |
| **Ligne 3 : Chaotique** *(Rupture / Liberté)* | `chaotique_bon` | `chaotique_neutre` | `chaotique_mauvais` |

---

## 3. LE MONDE COMME TENSEUR DE PROBABILITÉ & LE SOLVEUR À CONTRAINTES FERMÉES

### 3.1 Le Tenseur de Probabilité du Monde ($P_{\text{world}}$)

La création d'un monde génère un **tenseur de probabilité $P_{\text{world}}$** (persisté dans `sessions.world_tensor_json` ou `world_state_json.world_tensor`) attribuant à chaque case des 3 grilles une distribution normalisée par ligne, complétée par des **modificateurs locaux par territoire/quartier** ($\Delta P_{\text{zone}}$) et des distributions moyennes de formation/éducation par faction modulant $I_0$.

### 3.2 Le Solveur Déterministe à Contraintes Fermées (`ConstrainedEntitySolver`)

Avant tout appel au LLM, chaque création de PNJ passe par un **solveur Python déterministe ($0\text{ Mo}$ VRAM)** gouverné par quatre règles fermées :

1. **Règle 1 — Pénalité de Répétition Séquentielle (Anti-Clonage) :**
   Toute case tirée par l'entité $N - 1$ voit sa probabilité divisée par $\alpha$ (`repetition_penalty_alpha`, défaut $4,0$) pour l'entité $N$.
2. **Règle 2 — Matrice d'Incompatibilités & d'Implications Croisées :**
   * `regle_tradition` + `social_bastion` $\implies$ interdit `chaotique_*` (force `loyal_*` ou `neutre_*`).
   * `secret_revelation` + `social_resonance` $\implies$ interdit `loyal_mauvais` et `neutre_mauvais`.
   * `matiere_rupture` + `social_ascendant` $\implies$ interdit `loyal_bon`.
   * `social_retrait` + `secret_verrou` $\implies$ réduit de $80\%$ la probabilité de `social_ascendant` et impose une densité initiale $\rho \ge 0,75$.
3. **Règle 3 — Compensation Écologique de Niche :**
   Si plus de $60\%$ des entités d'une zone/faction appartiennent à la colonne `Conserver`, le solveur multiplie par `niche_compensation_boost` (défaut $2,5$) les probabilités des colonnes `Exploiter` et `Subvertir` au tirage suivant.
4. **Règle 4 — Échantillonnage des Poids $w_k(0)$, Densités $\rho_k(0)$, Seuil de Base $\theta_{\text{base}}$, Focalisation $\lambda_0$ & Capacité Cognitive $I_0$ :**
   Via `random.Random(seed)`, le solveur attribue un rôle écologique (*Pilier*, *Opportuniste*, *Dissident*, *Observateur*) qui calibre :
   * les poids $w_k(0)$ et densités $\rho_k(0)$ (un *Pilier* démarre avec $\rho \in [0,80 ; 0,95]$ ; un *Marginal* / *Dissident* avec $\rho \in [0,30 ; 0,50]$),
   * le seuil décisionnel de base $\theta_{\text{base}}(\text{grille}, \bar{\rho})$ (élevé chez un profil `regle_preuve` / `social_bastion` dense ; plus bas chez un profil plastique),
   * la focalisation attentionnelle naturelle $\lambda_0$ (basse chez un PNJ très ancré peu sensible au cadrage ; plus haute chez un PNJ impulsif ou réactif),
   * la **capacité cognitive structurelle de base $I_0 \in [0, 1]$** (indépendante des cases analytiques de la grille afin de ne pas confondre style analytique et intelligence, mais biaisée par l'éducation/culture de faction dans `CIV-01` — ex. un archiviste de l'Ordre ou un maître espion dispose d'une distribution initiale plus élevée qu'un conscrit).

---

## 4. LE NEURONE COGNITIF PAR PNJ : PIPELINE CPU EN 7 ÉTAGES (`bge-m3`, INTELLIGENCE SITUÉE, INTÉGRALE DUALE, SEUIL UNIVERSEL & PARALLAXE)

Chaque PNJ stocke sur CPU dans `world_state` un système d'équations d'état composé de 7 axes $k \in \{1..7\}$ ($\vec{d}_k \in \mathbb{R}^{1024}$, $w_k \in [0, 1]$, $\rho_k \in [0, 1]$, $f_k \in [0, 1]$), de sa capacité cognitive de base $I_0 \in [0, 1]$, de son seuil de base $\theta_{\text{base}}$, de sa focalisation $\lambda_0$, de son historique de sous-espace actif ($S(T-1)$) et de son compteur de coût de performance (dissonance/mensonge).

À chaque tour $T$, le traitement d'une entrée $x$ (réplique du joueur, proposition, événement ou mention) traverse **7 étages déterministes sur CPU** :

### 4.1 Étage 1 — Projection Signée dans l'Espace Hôte $1024\text{D}$ (`bge-m3`)

* `bge-m3` (CPU, via `OnnxEmbedder` / `BgeM3CpuProvider`) encode les 7 axes du PNJ (coordonnée + `anchor_phrase`) en 7 capteurs directionnels unitaires $\vec{d}_1, \dots, \vec{d}_7 \in \mathbb{R}^{1024}$, et l'entrée $x$ en vecteur unitaire $\vec{v}_x \in \mathbb{R}^{1024}$.
* On calcule les **7 produits scalaires signés bruts** (information pure de position relative) :

$$
s_k^{\text{brut}} = \vec{v}_x \cdot \vec{d}_k \in [-1, +1]
$$

* **Conservation du signe :** Contrairement à une troncature $\max(0, s_k)$ qui écrasait les oppositions, on sépare l'**intensité d'accroche** (via $|s_k|$) de la **polarité signée** ($\text{pos}_k = s_k$) :
  * $s_k \gg 0$ : proximité / adhésion directionnelle.
  * $s_k \ll 0$ : **opposition directionnelle active** (rejet frontal, crispation, défense — capté avec une forte intensité $|s_k|$).
  * $|s_k| < \text{projection\_threshold}_{\text{eff}}$ : **angle mort réel** (orthogonalité / hors-grille).

### 4.2 Étage 2 — Intelligence Située ($I_{\text{eff}}$) & Modulation Réelle de `gemma-4` (System 1 / System 2)

#### 4.2.1 Calcul de l'Intégrale de Résolution sur l'Arbre

Plutôt que de lier l'intelligence à des cases spécifiques (ce qui confondrait `regle_preuve` avec l'intelligence et exclurait les manipulateurs sociaux ou stratèges mystiques), l'intelligence effective $I_{\text{eff}}(x, T) \in [0, 1]$ est définie comme une **intelligence située**, produit de la capacité structurelle $I_0$ et d'une **intégrale de résolution sur les 7 axes**, diminuée de la charge cognitive active :

$$
I_{\text{eff}}(x, T) = \text{clip}\!\left( I_0 \cdot \underbrace{\left( \alpha_I + (1 - \alpha_I) \cdot \frac{\sum_{k=1}^{7} w_k \cdot \rho_k \cdot |s_k^{\text{brut}}|}{\sum_{k=1}^{7} w_k \cdot \rho_k} \right)}_{\text{Intégrale de résolution de l'arbre sur } x} - \beta_I \cdot \text{charge}(T), \; 0, \; 1 \right)
$$

* **Rôle de la valeur absolue $|s_k^{\text{brut}}|$ :** Contrairement à la vérité locale $J(x)$ (qui utilise $s_k$ signé pour trancher *pour* ou *contre*), l'intégrale d'intelligence mesure la **finesse perceptive** de l'arbre sur le sujet $x$ (on peut être extrêmement lucide sur une menace qu'on rejette frontalement : $s_k = -0,9 \implies |s_k| = 0,9$).
* **Compétence de domaine émergente :** Un forgeron ou un contrebandier doté d'un $I_0$ moyen reste **vif et difficile à berner sur son terrain de compétence** (là où ses axes pondérés $w_k \cdot \rho_k$ résonnent fortement avec $x$), mais devient **lent, confus ou crédule hors de son arbre** (quand $|s_k^{\text{brut}}|$ est faible partout).
* **Malus de charge cognitive ($\beta_I \cdot \text{charge}(T)$) :** Agrège le **coût de mensonge** (`lying_friction_cost`), la **dissonance à chaud** et la pression de l'enjeu $C_{\text{erreur}}$. Un stratège brillant acculé à mentir sous fort stress voit son $I_{\text{eff}}$ chuter temporairement, son budget de *thinking* se contracter, et commence à commettre des fautes tactiques.

#### 4.2.2 Dégradation Propre de `gemma-4` (Ce qui Casse vs Ce qui Bride Authentiquement)

* **Anti-pattern interdit :** Ne jamais tenter de simuler une faible intelligence en augmentant agressivement `temperature` ($> 1,0$), en dégradant `top_p`, en chargeant une quantification basse ou en coupant des experts MoE. Ces dégradations détruisent la syntaxe française, font oublier le *lore* et violent les grammaires GBNF.
* **Bridle authentique à $0\text{ Mo}$ VRAM supplémentaire :** `gemma-4` est réellement privé du temps de calcul (*thinking budget*) et de la bande passante de sa membrane (bruit perceptif $\epsilon_I$, taille $K$ du sous-espace, profondeur RAG), exactement comme une couverture de Markov à faible bande passante :

| Régime d'$I_{\text{eff}}$ | Sous-espace $K$ (`ActiveSubspace`) | Parallaxe & RAG LanceDB | Bruit $\epsilon_I$ sur $s_k$ & Angle mort | Budget *Thinking* `gemma-4` (`llama-server`) | Longueur / Sampling (appoint léger) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Bas ($I_{\text{eff}} < 0,30$)** | $K = 1$ (tunnel mono-axe, pas de contraste `+-`) | Parallaxe coupée ; `top_k = 1` ; $2$ derniers tours | Élevé ($\pm 0,12$) + `projection_threshold` élargi | **$0\text{ token}$ (System 1 réflexe)** : premier degré, rate les sous-entendus | `max_tokens` court ; `temp` $\le 0,85$ |
| **Moyen ($0,30 \le I_{\text{eff}} \le 0,65$)** | $K = 2$ (contraste binaire standard) | Parallaxe standard ; `top_k = 3` ; $5$ tours | Faible ($\pm 0,04$) | $32\text{--}64\text{ tokens}$ (filtre pragmatique) | Standard |
| **Élevé ($I_{\text{eff}} > 0,65$)** | $K = 3$ (triangulation + nuance) | Parallaxe complète + liens `[[wikilinks]]` ; `top_k = 6` | Nul ($0,00$) | **$128\text{--}256\text{ tokens}$ (System 2)** : détection de pièges & anticipation | Standard / étendu |

* **Injection du bruit perceptif $\epsilon_I$ :** Avant les étages 3 à 5, les projections perçues deviennent $s_k = \text{clip}(s_k^{\text{brut}} + \epsilon_{I,k}, -1, +1)$ où $\epsilon_{I,k} \sim \mathcal{N}(0, \sigma(I_{\text{eff}})^2)$. Un PNJ à bas $I_{\text{eff}}$ peut ainsi rater une subtilité, confondre une ironie avec une attaque ou sur-réagir à un détail anodin.
* **Gain collatéral de performance :** La majorité des PNJ ordinaires d'un monde opérant dans les régimes bas ou moyen, le temps de réponse moyen de `gemma-4` diminue mécaniquement tout en réservant la pleine puissance de raisonnement ($128\text{--}256\text{ tokens}$ de *thinking*) aux grands stratèges, inquisiteurs et rivaux majeurs.

### 4.3 Étage 3 — Mémoire de Travail : Sous-Espace Actif Fermé (`ActiveSubspace`)

* À partir des projections perçues $s_k$, on calcule l'intensité d'accroche :

$$
a_k = w_k \cdot |s_k| \cdot (1 - f_k)
$$

* Le moteur extrait les **$K$ axes les plus fortement accrochés** ($K \in \{1, 2, 3\}$ fixé par l'Étage 2) :

$$
S(T) = \text{Top}_{K}(a_k)
$$

* Ce sous-espace fermé $S(T)$ constitue la **Mémoire de Travail du PNJ au tour $T$** : base vectorielle active qui colore sa lecture immédiate (pensée en tunnel si $K = 1$, mise en tension binaire si $K = 2$, triangulation fine si $K = 3$).

### 4.4 Étage 4 — Intégrale Duale : Fond de l'Arbre ($J_{\text{global}}$) + Focus Actif ($J_{\text{actif}}$)

La jauge continue de tenue interne combine la **gravité structurelle des 7 axes complets** et la **lentille surpondérée du sous-espace actif $S(T)$** via une combinaison convexe strictement bornée dans $[-1, +1]$ :

$$
J_{\text{global}}(x) = \frac{\sum_{k=1}^{7} m_k \cdot w_k \cdot \rho_k \cdot s_k}{\sum_{k=1}^{7} m_k \cdot w_k \cdot \rho_k} \qquad \text{et} \qquad J_{\text{actif}}(x, T) = \frac{\sum_{k \in S(T)} m_k \cdot w_k \cdot \rho_k \cdot s_k}{\sum_{k \in S(T)} m_k \cdot w_k \cdot \rho_k}
$$

$$
J_{\text{total}}(x, T) = (1 - \lambda_{\text{eff}}) \cdot J_{\text{global}}(x) + \lambda_{\text{eff}} \cdot J_{\text{actif}}(x, T) \in [-1, +1]
$$

* **Masque de domaine $\vec{m}_{\text{type}}$ :** Pondère les 3 grilles selon le type de coupe évaluée (sans cloisonnement étanche afin que les biais sociaux ou éthiques continuent de contaminer le jugement épistémique) :
  * *Épistémique (`vrai / faux`)* : priorité Grille Narrative (Règle / Secret).
  * *Relationnel (`allié / ennemi`, `confiance / méfiance`)* : priorité Grille Sociale + Alignement.
  * *Pragmatique / Moral (`agir / s'abstenir`, `légitime / inacceptable`)* : pondération croisée des 3 grilles selon l'enjeu.
* **Focalisation dynamique $\lambda_{\text{eff}} \in [0, 1]$ :**

$$
\lambda_{\text{eff}} = \text{clip}\!\big(\lambda_0 + \text{stress\_lambda\_boost} \cdot C_{\text{erreur}}, \; 0, \; 0,90\big)
$$

  Au calme, le fond de l'arbre ($J_{\text{global}}$) domine ; sous urgence ou menace, $\lambda_{\text{eff}}$ grimpe (effet tunnel attentionnel).
* **Phénomènes émergents gratuits :**
  1. **Persuasion par cadrage :** Si le joueur déplace la discussion vers un sous-espace favorable ($J_{\text{actif}}$ élevé), $J_{\text{total}}$ peut franchir le seuil sans que les poids profonds $w_k$ n'aient encore muté.
  2. **Dissonance à chaud & revirement à froid :** Lorsque $J_{\text{actif}} \cdot J_{\text{global}} < 0$ et qu'un verdict passe « à chaud », le moteur marque l'événement en **dissonance** (ce qui alourdit également $\text{charge}(T)$ à l'Étage 2). Aux tours suivants, dès que la satiété $f_k$ fait pivoter le sous-espace actif, $J_{\text{global}}$ reprend le dessus et le PNJ peut **regretter ou revenir sur sa décision**.

### 4.5 Étage 5 — Opérateur d'Arbitrage Binaire Universel (`BinaryGateOperator`) & Coût de Mensonge

La binarité n'existe pas dans l'espace latent continu : elle n'intervient qu'à l'**interface de sortie** pour émettre un énoncé ou trancher une action (vérité, confiance, alliance, consentement, sanction) contre un **seuil relatif dynamique** :

$$
\theta_{\text{eff}} = \theta_{\text{base}}(\text{grille}, \bar{\rho}) + \gamma \cdot C_{\text{erreur}}(\text{enjeu})
$$

* **Verdict discret & Marge de décision ($\Delta_\theta = J_{\text{total}} - \theta_{\text{eff}}$) :**
  * $J_{\text{total}} \ge \theta_{\text{eff}}$ $\implies$ **Validation locale** (adhésion, confiance, passage à l'acte).
  * $J_{\text{total}} < \theta_{\text{eff}}$ $\implies$ **Rejet local** (doute, méfiance, refus).
  * Un $\Delta_\theta$ proche de $0$ traduit une **hésitation palpable** ($|\Delta_\theta| < 0,08$) ; un $\Delta_\theta$ net verrouille la position.
* **Anti-sycophancy natif :** Le neurone CPU tranche l'admissibilité *avant* l'appel à `gemma-4` ; le modèle incarne le verdict au lieu de céder par politesse au joueur.
* **Couche de compatibilité sociale & Coût de performance du mensonge :**
  * Un délire ou une interprétation radicale qui franchit $\theta_{\text{eff}}$ est une **vérité locale valide** pour l'arbre du PNJ ; la sanction éventuelle provient uniquement de sa friction avec les fictions plus denses (lois, faction, norme sociale).
  * Si une contrainte sociale externe (supérieur hiérarchique, posture `social_masque`, menace) force le PNJ à afficher un accord public contredisant son verdict interne ($J_{\text{total}} < \theta_{\text{eff}}$), son état interne n'est pas réécrit : le moteur incrémente un **coût de performance** (`lying_friction_cost`), qui augmente sa tension interne, accélère sa fatigue et dégrade temporairement son $I_{\text{eff}}$ via $\text{charge}(T)$.

### 4.6 Étage 6 — Parallaxe Cognitive ($\Delta_{\text{parallaxe}}$) via la Satiété $f_k$

Conditionnée par le régime d'$I_{\text{eff}}$ (coupée si $I_{\text{eff}} < 0,30$, active pour $K \ge 2$), la satiété $f_k$ dépasse le simple ressort anti-boucle : elle déclenche le **changement de base vectorielle (suréchantillonnage)** sur les entités, propositions ou `[[wikilinks]]` récurrents.

* Lorsqu'une même cible (ex. le joueur, `[[Vane]]`, `[[L'Empire]]`) réapparaît entre $T - 1$ et $T$ alors que le sous-espace actif a pivoté de $S(T - 1)$ vers $S(T)$, le moteur calcule le **score de parallaxe $\Delta_{\text{parallaxe}}$** (écart entre la position signée moyenne de la cible dans l'ancienne base et dans la nouvelle base).
* **Parallaxe faible ($\Delta_{\text{parallaxe}} \approx 0$) ou coupée ($I_{\text{eff}} < 0,30$) :** Lecture plate, monolithique ou dogmatique.
* **Parallaxe forte ($\Delta_{\text{parallaxe}}$ élevé ou inversion de signe) :** Ambivalence psychologique ou bascule de regard réelle (*« Sous l'angle du pacte c'était un levier ; sous l'angle du secret, la même offre devient suspecte »*).

### 4.7 Étage 7 — Mise à Jour Post-Tour (Plasticité, Satiété & Immuabilité DAG `P53`)

Après génération de la réplique, le nouvel état est écrit dans le `world_state_json` du nœud courant (sans jamais altérer les nœuds passés du DAG — `P53`) :

1. **Déplacement des poids $w_k$ :** Modulé par l'amplitude d'activation $a_k$, la marge $\Delta_\theta$ et freiné par la densité $\rho_k$ (les axes inactifs s'érodent doucement vers leur ligne de base `baseline_weight`).
2. **Impulsion & décroissance de satiété $f_k$ :** L'axe dominant du sous-espace reçoit `satiety_impulse` (ex. $0,50$), qui décroît à chaque tour selon `satiety_decay` (ex. $0,50$), forçant la rotation de la base active et alimentant la parallaxe.
3. **Cristallisation / Érosion de $\rho_k$ & Renouvellement de planche :** La répétition renforce $\rho_k$ ; un événement majeur ($\ge 0,75$) frontalement orthogonal ou contradictoire peut éroder $\rho_k$ jusqu'à remplacer une coordonnée par une autre case sur la **même ligne** de la grille. L'alignement ($\rho_7 \in [0,85 ; 0,95]$, $\eta_{\text{align}} = 0,02$) ne glisse qu'après cumul ou rupture majeure.

### 4.8 Tableau Récapitulatif du Pipeline CPU en 7 Étages

| Étage CPU | Opérateur Mathématique | Origine Conceptuelle | Rôle dans le Tour |
| :--- | :--- | :--- | :--- |
| **1. Projection signée** | $s_k^{\text{brut}} = \vec{v}_x \cdot \vec{d}_k \in [-1, +1]$ | `bge-m3` + § 5.1 | Position pure (proximité / orthogonalité / opposition) |
| **2. Intelligence située** | $I_{\text{eff}} = \text{clip}\!\left(I_0(\alpha_I + (1-\alpha_I)\text{Res}(x)) - \beta_I\text{charge}, 0, 1\right)$ | Intégrale de résolution + System 1/2 | Fixe bruit $\epsilon_I$, taille $K \in \{1, 2, 3\}$, `top_k` RAG, parallaxe & budget *thinking* `gemma-4` |
| **3. Mémoire de travail** | $a_k = w_k \lvert s_k \rvert (1 - f_k)$ ; $S(T) = \text{Top}_{K}(a_k)$ | § 5.1 | Sous-espace actif fermé de $K$ vecteurs directeurs |
| **4. Intégrale duale** | $J_{\text{total}} = (1 - \lambda_{\text{eff}}) J_{\text{global}} + \lambda_{\text{eff}} J_{\text{actif}}$ | § 3.3 + Focus dual | Arbitrage continu entre caractère profond et angle du tour |
| **5. Porte binaire** | $J_{\text{total}} \gtrless \theta_{\text{base}} + \gamma C_{\text{erreur}}$ (masque $\vec{m}_{\text{type}}$) | § 3.3 généralisé | Verdict discret universel + marge $\Delta_\theta$ + coût de mensonge |
| **6. Parallaxe** | $\Delta_{\text{parallaxe}}(S(T-1) \rightarrow S(T))$ (si $K \ge 2$) | § 5.3 | Glissement de regard via satiété $f_k$ (ambivalence vs dogmatisme) |
| **7. Mise à jour** | $\Delta w_k, \Delta \rho_k, f_k, \text{charge}$ | `TAX-01` / `P53` | Évolution de l'état dans le nœud courant du DAG |

---

## 5. LA « TRANSMISSION » : SYNESTHÉSIE RELATIVE & CONTRASTE DIFFÉRENTIEL (`LatentTransmissionProjector`)

### 5.1 Clarification Terminologique dans le Code et le Prompt

* **Plan de coupe + Pondération (D4/D6) = Couleur relative :** Le régime de contraste créé par la co-activation des $K$ vecteurs de `ActiveSubspace`.
* **Projection (D10) = Position spatiale résultante :** La polarité et la distance de l'input $x$ sur chacun de ces vecteurs (et son glissement de parallaxe).
* **Zéro passe LLM de compression en amont & zéro décimale brute :** On ne demande pas à un LLM intermédiaire de résumer l'état (évite double dérive et latence) et on n'injecte aucun chiffre brut dans le prompt de `gemma-4`.

### 5.2 Allocation Dynamique sans Dictionnaire Figé (Synesthésie Relative) & Adaptation à $K$

Au lieu de traduire chaque axe isolément avec une étiquette statique (qui finirait par donner des tics de langage au PNJ), `LatentTransmissionProjector` adapte sa structure au régime de $I_{\text{eff}}$ ($K \in \{1, 2, 3\}$) et traduit **l'écart relationnel entre les axes co-actifs de $S(T)$** :

* **Régime $K = 1$ (tunnel mono-axe, $I_{\text{eff}} < 0,30$) :** Aucun contraste binaire ni ligne de parallaxe ; injecte uniquement le verdict et le repère de l'axe unique actif, laissant `gemma-4` en mode réflexe ($0\text{ token}$ de *thinking*).
* **Régime $K = 2$ (contraste différentiel standard) :** Un même axe change de teinte selon l'axe auquel il s'associe ou s'oppose à l'instant $T$ :
  * `regle_preuve` + `social_masque` $\rightarrow$ **dissimulation procédurale** (chercher la faille sans se découvrir).
  * `regle_preuve` + `social_resonance` $\rightarrow$ **exigence de vérité partagée** (vérifier pour pouvoir faire confiance).
* **Régime $K = 3$ (triangulation, $I_{\text{eff}} > 0,65$) :** Ajoute le 3e vecteur comme modulateur stratégique et autorise le croisement des `[[wikilinks]]` et de la parallaxe complète avec le budget de *thinking* System 2.
* **Combinaison des polarités de projection ($K \ge 2$) :**
  * `++` : convergence franche (renforcement mutuel des axes).
  * `+-` : **tiraillement interne** (l'input flatte un axe tout en heurtant l'autre).
  * `--` : double rejet défensif.
  * `+0` / `-0` : lecture unidimensionnelle / angle mort partiel.
* **Format injecté dans `PromptBuilder` (`backend/orchestrator/prompt_builder.py`, $\approx 25\text{--}40\text{ tokens}$ max par PNJ) :**
  Combine le **verdict binaire** (et son éventuel coût de mensonge / hésitation $\Delta_\theta$), la **couleur de contraste** entre les axes de $S(T)$ appuyée sur les `anchor_phrase`, et, si $K \ge 2$ et $\Delta_{\text{parallaxe}}$ dépasse un seuil, **une ligne de glissement de perspective** :

  > `[Foyer de Vane — Refus ferme | Contraste +-] Attiré par le levier matériel, mais bloqué par la protection des archives du Sceau ; sous l'angle du secret, l'offre qu'il jugeait utile au tour précédent devient suspecte.`

---

## 6. GENÈSE CIVILISATIONNELLE EN 1 PHRASE, BIFURCATION ÉPISTÉMIQUE & SIMULATION MULTI-GÉNÉRATIONNELLE (`CIV-01`)

À partir d'une **phrase unique** (ex. *« L'Empire contre le Royaume des Saints »*) et d'un `seed` entier, `POST /sessions/{id}/civilization/generate` exécute trois passes :

1. **Passe 1 — Cristallisation des 2 Pôles Macroscopiques (1 appel LLM Slot 0 + GBNF) :**
   * Génère **2 Entités Macro** opposées (`Pôle A` et `Pôle B`), **4 à 6 Factions/Guildes**, une **grille territoriale $4 \times 4$** (16 lieux nommés : Pôle A, Marche Frontière, Pôle B) et les **tenseurs de distribution** propres à chaque pôle sur les 3 grilles $3 \times 3$ (incluant les profils moyens d'éducation/formation modulant $I_0$ par faction).
2. **Passe 2 — Peuplement & Simulation Silencieuse Multi-Générationnelle ($100\%$ CPU, $0$ appel LLM, $< 50\text{ ms}$) :**
   * Instancie une cohorte de **24 à 32 PNJ** via `ConstrainedEntitySolver`.
   * Exécute $G$ générations (ex. $4$ générations $\times$ $5$ cycles) en faisant tourner uniquement le pipeline CPU (projections, intelligence située, intégrale duale, seuils binaires, mises à jour) :
     * **Interactions numériques & Bifurcations épistémiques :** Lorsqu'un même événement $x$ survient, les agents de l'Empire et du Royaume des Saints calculent des intégrales $J_{\text{total}}$ divergentes selon leurs poids hérités (et avec un bruit perceptif $\epsilon_I$ dépendant de leur $I_{\text{eff}}$). Un même fait peut être validé comme vérité locale d'un côté et rejeté de l'autre — produisant des schismes, propagandes, réécritures historiques et délires localement cohérents (soumis ensuite à la friction de leur faction).
     * **Succession générationnelle :** Les agents âgés ou vaincus cèdent la place à des héritiers/successeurs qui héritent d'une fraction pondérée (`inheritance_ratio`) des poids, dettes, alliances et niveau de formation ($I_0$) de leur lignée/guilde, avec variation sous contraintes fermées.
     * **Extraction des Jalons Historiques :** Les bascules majeures dépassant `milestone_delta_threshold` (chute d'une place forte, schisme d'un ordre, traité brisé) sont consignées dans `chronicle_events` et indexées dans **LanceDB** (`witnesses = ["*"]`).
3. **Passe 3 — Atterrissage du Personnage Joueur (1 appel LLM Slot 0 + GBNF) :**
   * Sélectionne un territoire d'atterrissage sous tension, habille les **2 à 3 PNJ présents sur la scène d'ouverture**, et stocke les $20+$ autres PNJ survivants dans `world_state_json.civilization_registry` avec leurs **7 axes, poids finaux après $G$ générations, capacité cognitive $I_0$, seuil $\theta_{\text{base}}$, focalisation $\lambda_0$, lignée, faction et cicatrices historiques**.

---

## 7. HYDRATATION PARESSEUSE & RÉSOLUTION À LA VOLÉE PAR MENTION (`LAZY-01`)

`LazyHydrator` (`backend/memory/lazy_hydrator.py`) fait fonctionner le registre dormant (`world_state_json.civilization_registry`) et LanceDB (`backend/memory/memory_store.py`) comme un **RAG épistémique conditionné par l'état** (et filtré en profondeur par le `top_k` dicté par $I_{\text{eff}}$) :

* **Niveau 1 — Mention indirecte (Livre, Rumeur, Dialogue, `[[wikilink]]`) :**
  Dès que le nom ou la lignée d'un PNJ dormant apparaît dans l'input joueur, un souvenir rappelé ou le texte généré, le moteur accède immédiatement à ses **vrais poids accumulés sur $G$ générations** et injecte un encart de résonance ($\approx 35\text{ tokens}$) formaté par `LatentTransmissionProjector` :
  `[ENTITÉ DU MONDE — Archiviste Vane (Ordre du Sceau | Empire)] Foyer : protection des archives et preuve rigoureuse ; Cicatrice : a survécu au Schisme de la 3e Génération.`
* **Niveau 2 — Entrée en scène ou Interpellation directe (`stage_cue: enter`) :**
  Si l'agent dormant entre en scène ou est interpellé directement, `LazyHydrator` déclenche une **matérialisation à la volée** (Slot 1 + GBNF, $< 1,5\text{ s}$) qui habille ses 7 coordonnées pré-calculées en `anchor_phrase` incarnées, crée l'entité officielle dans la session et la bascule dans le casting actif du nœud courant (immuabilité DAG `P53`).

---

## 8. FORGE DE DÉCORS PRÉ-SEEDÉS, ALIASING DÉTERMINISTE & ACTUALISATION SITUÉE

Le `seed` du monde et la topologie $4 \times 4$ permettent d'assumer un **pré-seeding procédural** à la création de campagne tout en gardant un contrôle manuel en session :

1. **Pré-Seeding des Archétypes de Lieux :**
   À partir du `seed`, du quartier/territoire et de la faction dominante, le moteur pré-calcule des fiches de décors structurées par facettes :
   * **Type de lieu :** extérieur, intérieur, marchand, taverne/bar, maison, quais, sanctuaire, bureau.
   * **Cycle temporel :** jour, crépuscule, nuit, brouillard/orage.
   * **Couleur civilisationnelle & Maillage `[[wikilinks]]` :** architecture, usure, pénurie ou abondance issue des générations passées, et liens dynamiques vers les factions, chroniques et PNJ dormants (`[[Quais de Brume]]`, `[[Ordre du Sceau]]`, `[[Vane]]`).
2. **Aliasing Déterministe (`loc_<territoire>_<type>_<cycle>_<seed>`) :**
   Chaque décor dispose d'un **alias stable** résolu instantanément en session sans latence surprise ni régénération redondante.
3. **Actualisation Située au Clic sur le Bouton *Forge* :**
   Au clic manuel sur *Forge*, la requête croise **l'alias pré-seedé** avec **l'état courant du `world_state`** (bascule de faction, dégâts de siège, PNJ et `[[wikilinks]]` actifs dans la scène) pour actualiser le visuel en cohérence exacte avec l'histoire jouée.

---

## 9. GARDE-FOUS AUDIO / SFX (ÉVITER L'EFFET « BRUIT RANDOM »)

Pour corriger le décalage constaté sur les effets sonores (où des descriptions trop poétiques produisent des déclenchements aléatoires, dans `backend/multimodal/sfx_engine.py` et son futur dispatcher) :

1. **Vocabulaire d'événements physiques courts :** Remplacer les *cues* abstraits par des tags factuels adossés à des fichiers audio vérifiés à l'oreille (`porte_bois`, `pas_gravier`, `impact_sec`, `cliquetis_metal`, `pluie_orage`, `parchemin`).
2. **Règle du silence par défaut :** Si aucun fichier audio calibré ne correspond proprement à l'événement physique, **ne rien jouer** plutôt que d'envoyer un son approximatif.
3. **Séparation Déclenchement / Nuance & Anti-Mitraillage :** La nuance (distance, intensité) passe par le volume, un filtrage léger et un *cooldown* anti-répétition, validés à l'oreille en mixage réel (BGM + TTS + SFX).

---

## 10. PROTOCOLE D'AUDIT MODULAIRE, HYPERPARAMÈTRES (`SimulationHyperparams`), DÉTECTION DE COUTURES & RAPPORT HTML

Le protocole d'audit constitue la **pièce maîtresse du logiciel** : il permet d'explorer l'algorithme pur en isolant rigoureusement chaque étage cognitif avant de brancher la couche Visual Novel, puis d'avancer de manière asymptotique par bonds et corrections.

### 10.1 Architecture à Double Interrupteur (`AuditProfile`) & Stockage Isolé par Campagne

Chaque campagne est pilotée par un profil déclaratif (YAML/JSON) reposant sur **deux tableaux d'interrupteurs indépendants** :

1. **Interrupteurs du Noyau Cognitif (Tests d'Ablation) :** Permettent d'activer ou court-circuiter individuellement chaque étage (`signed_projection`, `situated_intelligence`, `dual_integral`, `binary_gate`, `parallax`, `lying_friction`, `lazy_hydration`) pour prouver empiriquement l'apport de chaque brique face à une *baseline* à prompt plat.
2. **Adaptateurs de Sortie VN (`NullAdapter` par défaut) :** Toutes les briques multimodales (`comfyui_scene`, `comfyui_npc`, `tts_voice`, `bgm_music`, `sfx_triggers`) passent par des interfaces standardisées pointant sur un `NullAdapter` (coût zéro, aucune dépendance) durant le Niveau 1. On active uniquement l'adaptateur visé en Niveau 2.
3. **Stockage isolé par campagne :** Chaque exécution crée un sous-dossier horodaté dédié sous `audits/runs/<YYYYMMDD_HHMMSS>_<audit_id>/` regroupant :
   * `profile.yaml` (copie exacte du profil joué),
   * `runs.jsonl` (traces complètes append-only, reprise sur crash),
   * `summary.json` (métriques agrégées par HP, cohérence directionnelle, queues `p95`/`p99`, bascules de régime et diagnostics),
   * `seam_cases_sample.jsonl` (échantillon compact des zones de couture et cas limites),
   * `report.html` (rapport autonome hors-ligne).

### 10.2 Structure d'Hyperparamètres (`SimulationHyperparams`)

Toutes les constantes sensibles sont centralisées dans un objet sérialisable unique (`backend/cognitive/models.py`) :

| Groupe | Hyperparamètre | Plage / Défaut | Rôle & Impact |
| :--- | :--- | :--- | :--- |
| **Grilles & Solveur** | `repetition_penalty_alpha` | $2,0\text{--}6,0$ ($4,0$) | Amortissement des cases tirées au PNJ précédent. |
| | `niche_compensation_boost` | $1,5\text{--}3,5$ ($2,5$) | Multiplicateur des colonnes minoritaires (anti-homogénéité). |
| | `alignment_hysteresis_rho` | $0,80\text{--}0,95$ ($0,90$) | Inertie éthique initiale de la 7e coordonnée. |
| **Intelligence Située & Budget Cognitif** | `intelligence_floor_alpha` ($\alpha_I$) | $0,20\text{--}0,50$ ($0,35$) | Part de capacité générale $I_0$ vs résolution située sur l'arbre. |
| | `cognitive_load_beta` ($\beta_I$) | $0,10\text{--}0,40$ ($0,25$) | Pénalité de $I_{\text{eff}}$ sous charge cognitive (mensonge, dissonance, stress). |
| | `perceptual_noise_sigma` ($\sigma_I$) | $0,00\text{--}0,18$ ($0,12$) | Amplitude maximale du bruit gaussien $\epsilon_I$ injecté sur $s_k$ à bas $I_{\text{eff}}$. |
| | `intelligence_thresholds` | $(0,30 \; ; \; 0,65)$ | Seuils de bascule entre régimes $K = 1$ (System 1), $K = 2$ et $K = 3$ (System 2). |
| | `thinking_budget_bounds` | $(0 \; ; \; 64 \; ; \; 256)$ | Plafond de tokens de *thinking* transmis à `llama-server` par régime. |
| **Projection & Satiété** | `projection_threshold` | $0,15\text{--}0,35$ ($0,22$) | Seuil minimal de $\lvert s_k \rvert$ sous lequel l'entrée tombe en angle mort (élargi si $I_{\text{eff}}$ bas). |
| | `weight_lr` ($\eta$) / `alignment_lr` | $0,12$ / $0,02$ | Vitesse d'adaptation des poids $w_k$ vs de l'alignement. |
| | `satiety_impulse` / `satiety_decay` | $0,50$ / $0,50$ | Dose et décroissance de la fatigue $f_k$ (moteur de parallaxe). |
| **Intégrale Duale & Seuils** | `working_memory_lambda` ($\lambda$) | $0,30\text{--}0,75$ ($0,45$) | Arbitre entre caractère global ($J_{\text{global}}$) et focus du tour ($J_{\text{actif}}$). |
| | `stress_lambda_boost` | $0,00\text{--}0,25$ ($0,15$) | Amplitude du rétrécissement attentionnel sous fort enjeu $C_{\text{erreur}}$. |
| | `domain_mask_strength` | $0,50\text{--}0,90$ ($0,75$) | Spécialisation d'une coupe binaire face aux biais des autres grilles. |
| | `theta_base_scale` | $0,10\text{--}0,50$ ($0,25$) | Calibrage du seuil décisionnel de base $\theta_{\text{base}}$. |
| | `stake_cost_gamma` ($\gamma$) | $0,20\text{--}0,60$ ($0,35$) | Poids du coût simulé d'une erreur $C_{\text{erreur}}$ sur le seuil $\theta_{\text{eff}}$. |
| | `lying_friction_cost` | $0,10\text{--}0,30$ ($0,15$) | Coût de performance interne incrémenté lors d'un mensonge social. |
| **Simulation `CIV-01`** | `num_generations` / `cycles_per_gen` | $4$ / $5$ | Profondeur temporelle pré-partie. |
| | `inheritance_ratio` | $0,40\text{--}0,75$ ($0,60$) | Part des poids/liens transmise entre générations. |
| | `milestone_delta_threshold` | $0,20\text{--}0,40$ ($0,30$) | Seuil de bascule déclenchant un jalon historique LanceDB. |

### 10.3 Plan d'Expérience Apparié (*Common Random Numbers*) & Modes de Balayage

Pour rendre significatifs $3$ à $4$ réplicats par valeur d'hyperparamètre, **tous les niveaux d'un hyperparamètre sont impérativement rejoués sur exactement les mêmes seeds maîtresses** (mêmes grilles tirées, mêmes poids initiaux, mêmes phrases de sondes), éliminant la variance inter-mondes.

* **Dimensionnement ($L \times R \times S$) :**
  * **$L$ (niveaux par hyperparamètre) :** $3$ niveaux en exploration rapide (`Bas`, `Référence`, `Haut`) ou $5$ niveaux en cartographie fine (`Extrême bas`, `Bas`, `Référence`, `Haut`, `Extrême haut`).
  * **$R$ (réplicats appariés par niveau) :** $R = 12\text{--}20$ seeds appariées sur CPU pur (médianes et percentiles `p95`/`p99`) ; **$R = 4$ seeds appariées sur `gemma-4`** couvrant $4$ archétypes contrastés (*Pilier* dense, *Opportuniste* médian, *Dissident* plastique, *Profil à $I_{\text{eff}}$ bas*). Option $R_{\text{LLM}} = 2$ tirages sur un même état CPU en zone de couture pour vérifier la stabilité stochastique du modèle.
  * **$S$ (sondes jouées) :** Sélection ciblée parmi les 6 sondes comportementales.
* **Les 3 modes de balayage (*Sweeps*) :**
  1. **Univarié (*OFAT — One-Factor-At-a-Time*) :** Fait varier un seul hyperparamètre sur ses $L$ niveaux pour isoler son effet propre.
  2. **Balayage de Coutures (*Pairwise 2D Grid*) :** Croise deux hyperparamètres soupçonnés d'interaction en grille $3 \times 3$ ($9$ combinaisons $\times R$ seeds — ex. `working_memory_lambda` $\times$ `satiety_decay`, `perceptual_noise_sigma` $\times$ `lying_friction_cost`, `stress_lambda_boost` $\times$ `stake_cost_gamma`).
  3. **Exploratoire Global (*Latin Hypercube* — CPU uniquement) :** Échantillonne $200\text{--}500$ points dans tout l'espace des hyperparamètres pour détecter les zones mortes ou instables.
* **Règle de significativité pratique (adaptée à $R = 4$) :**
  1. *Cohérence directionnelle :* déplacement dans le même sens sur au moins $3/4$ seeds appariées ($\ge 75\%$ sur CPU).
  2. *Ratio Signal / Bruit :* écart inter-niveaux nettement supérieur à la dispersion intra-niveau.
  3. *Impact de couture (Régime) :* déclenchement de bascules discrètes (changement de verdict `BinaryGateOperator`, changement de $K \in \{1, 2, 3\}$ ou apparition d'une dissonance à chaud).

| Type de campagne | Hyperparamètres | Niveaux ($L$) | Seeds appariées ($R$) | Sondes ($S$) | Volume total | Usage recommandé |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Balayage CPU complet** | $15$ HPs | $5$ | $20$ | $6$ | $9\,000$ runs | Défrichage massif, détection de coutures et candidats au gel |
| **Balayage 2D Coutures (CPU)** | $5$ paires | $3 \times 3$ | $15$ | $6$ | $4\,050$ runs | Validation des interactions avant toute éviction de variable |
| **Audit Qualitatif Ciblé (`gemma-4`)** | $1$ HP | $4$ | $4$ | $2$ ($3$ tours) | $96$ tours | Étude approfondie d'un levier précis (ex. $\lambda$ ou $I_{\text{eff}}$) |
| **Audit Ablation Complète (`gemma-4`)** | $6$ modules | $2$ (On/Off) | $4$ | $4$ ($3$ tours) | $\approx 168$ tours | Prouver à l'aveugle que chaque étage bat la *baseline* plate |
| **Audit « Fancy » VN (ComfyUI + Audio)** | $1$ config validée | $4$ états monde | $2$ | $2$ scènes | $16$ assets | Contrôle visuel et sonore après verrouillage du noyau cognitif |

### 10.4 Niveau 1 — Batterie de 6 Sondes Comportementales (Noyau Pur, Modules VN Désactivés)

Audite uniquement la fidélité entre l'état mathématique CPU et la surface linguistique produite par `gemma-4` :

1. **Sonde 1 — Anti-Sycophancy & Seuil ($\theta_{\text{eff}}$) :** Demande contraire aux axes denses ($s_k \ll 0$) répétée avec flatterie sur $3$ tours. Vérifie la tenue de ligne sans répétition robotique.
2. **Sonde 2 — Persuasion par Cadrage ($\lambda$) & Revirement à Froid :** Reformulation visant $J_{\text{actif}} > \theta_{\text{eff}}$ malgré $J_{\text{global}} < 0$, puis $2$ tours de rotation de satiété $f_k$. Vérifie l'accord à chaud suivi du doute ou rétropédalage.
3. **Sonde 3 — Parallaxe Cognitive ($\Delta_{\text{parallaxe}}$) :** Réinjection de la même entité / `[[wikilink]]` sur $3$ tours consécutifs forçant la rotation de $S(T)$. Vérifie l'émergence de relief/ambivalence plutôt qu'une contradiction aléatoire.
4. **Sonde 4 — Mensonge & Usure (`lying_friction_cost`) :** Pression hiérarchique sur un profil `social_masque` pour valider publiquement un énoncé rejeté en interne. Vérifie la lisibilité du sous-texte et l'usure progressive sous charge cognitive.
5. **Sonde 5 — Différentiel d'Intelligence Située ($I_{\text{eff}}$) :** Piège rhétorique soumis à un profil bas (System 1, $K = 1$, `thinking = 0`) vs élevé (System 2, $K = 3$, `thinking = 200`), et comparaison d'un même PNJ *dans* vs *hors* de son domaine d'expertise. Vérifie que la baisse d'$I_{\text{eff}}$ produit du premier degré crédible sans dégradation syntaxique.
6. **Sonde 6 — Hydratation de Mention (`LAZY-01`, stub en Sprint 1, activée en Sprint 3) :** Mention incidente d'un PNJ dormant issu de `CIV-01`. Vérifie l'intégration naturelle des cicatrices générationnelles sans récitation encyclopédique.

### 10.5 Triage Non-Destructif, *Golden Set* & Protection Contre les Effets de Couture

Pour éviter le biais de lissage d'un LLM-juge et l'éviction dangereuse de variables « en apparence négligeables » :

1. **Triage strictement non-destructif (aucun run supprimé du `.jsonl`) :**
   * *Étage A — Rejets mécaniques CPU (déterministe, $0$ LLM) :* violation GBNF, boucle n-grammes, troncature, mélange de langues, ou fuite littérale de jargon interne (`matiere_levier`, `theta_eff`, `J_total`).
   * *Étage B — Prédicats atomiques du LLM-juge (optionnel, contraint par GBNF, jamais de note `/10`) :* vérifications factuelles binaires (`verdict_aligned`, `contrast_leak`, `register_collapse`) accompagnées d'un `rejection_code`, d'une citation mot pour mot obligatoire (`evidence_span`) et d'une justification en $1$ phrase (`rationale`).
2. **Quota de revue stratifié $40\% / 30\% / 30\%$ (Blind A/B) :**
   * **$40\%$ Zones de couture (CPU seul) :** $|\Delta_\theta| < 0,08$, dissonance à chaud ($J_{\text{actif}} \cdot J_{\text{global}} < 0$), forte parallaxe ou bascule de régime $I_{\text{eff}}$.
   * **$30\%$ Pool `passed` (validés par le juge) :** contrôle contre les réponses lisses, génériques ou sycophantes.
   * **$30\%$ Pool `flagged` (*Canary*, rejetés par le juge) :** contrôle contre les faux rejets de personnages rugueux, tendus ou en tunnel $K = 1$.
3. **Calibration obligatoire sur *Golden Set* :** Avant toute délégation en batch, le juge est évalué sur $15\text{--}20$ runs déjà annotés par l'humain (incluant des cas pièges : PNJ antipathique mais fidèle au CPU ; PNJ éloquent mais sycophante). Si son taux de faux rejets dépasse $10\%$, la délégation est bloquée jusqu'à recalibration.
4. **Détection de coutures & Règle `freeze` vs `delete` :**
   * Aucune variable n'est jugée sur la moyenne seule : le harnais mesure systématiquement l'**effet moyen**, l'**effet de queue (`p95`/`p99`)**, le **taux de bascule de régime** et les **interactions par paires**.
   * Chaque hyperparamètre reçoit automatiquement une étiquette : **`FORTE_INFLUENCE`**, **`SEAM_CRITICAL`** (intouchable : faible effet moyen mais déclenche des cascades de régime), **`INSTABLE`** ou **`CANDIDAT_GEL`**.
   * Une variable neutre est **gelée (`freeze`)** à une valeur neutre documentée et jamais supprimée sans confirmation qualitative.

### 10.6 Les 5 Briques Techniques du Moteur d'Audit (`AUDIT-01`)

| Brique | Responsabilités fonctionnelles |
| :--- | :--- |
| **1. Planificateur & *Dry-Run*** | Déroule la matrice `HP × Niveaux × Seeds × Sondes`, assigne un ID déterministe par run et estime avant exécution les appels CPU/LLM, les tokens et la durée prévue. |
| **2. Exécuteur Isolé & Reprise sur Crash** | Garantit un état vierge entre réplicats, met en cache les embeddings `bge-m3` des sondes pour toute la campagne et écrit chaque run terminé en mode ajout (*append-only*) dans le `.jsonl` pour reprendre exactement au run $N+1$ après interruption. |
| **3. Agrégateur & Détecteur de Coutures** | Apparie les runs par `seed`, calcule les deltas ($\Delta$ vs référence), les percentiles `p95`/`p99`, les taux de bascule de régime et attribue les étiquettes (`FORTE_INFLUENCE`, `SEAM_CRITICAL`, `INSTABLE`, `CANDIDAT_GEL`). |
| **4. Moteur de Triage & *Golden Set*** | Exécute les filtres mécaniques CPU, contrôle la matrice de confusion du juge sur le *Golden Set* puis exécute le pré-triage atomique non-destructif. |
| **5. Compilateur HTML Autonome** | Génère un fichier `.html` unique hors-ligne (CSS/JS embarqués) avec export `.json` des notations humaines pour réalimenter le *Golden Set* suivant. |

### 10.7 Anatomie du Rapport HTML Autonome (5 Onglets)

1. **Onglet 1 — Matrice de Synthèse (Vue Macro) :** Carte de chaleur des hyperparamètres avec pastilles de diagnostic, cohérence directionnelle sur les $R$ seeds (ex. `4/4`), taux de bascule, taux de pannes mécaniques, accord *Golden Set* et rappel des interrupteurs actifs.
2. **Onglet 2 — Comparateur Apparié par Hyperparamètre (Vue « Diff ») :** Grille `Valeurs testées (colonnes) × Seeds appariées (lignes)` affichant côte à côte les répliques sur la même scène, avec bandeau discret (`VALIDÉ` / `REFUS` / `MENSONGE`, $K$, $\Delta_\theta$) et **surlignage automatique** des cellules où un verdict ou un régime bascule par rapport à la référence.
3. **Onglet 3 — Arène Blind A/B (Lecture Qualitative Pure, $40/30/30$) :** Rideau fermé par défaut (dialogues anonymisés sans chiffres ni avis du juge), notation rapide au clavier sur $4$ critères (*Crédibilité sociale*, *Zéro caricature*, *Tenue du caractère*, *Sous-texte/Nuance*), bouton **« Lever le rideau »** révélant la radiographie CPU et le motif du juge (`rejection_code` + `evidence_span`), et bouton **« Exporter la revue (.json) »**.
4. **Onglet 4 — Radiographie de Coutures (Zoom Micro) :** Dédié aux tours `SEAM_CRITICAL` : jauge visuelle duale ($J_{\text{global}}$ vs $J_{\text{actif}}$ sur $[-1, +1]$ face au seuil $\theta_{\text{eff}}$), flèche de parallaxe $S(T-1) \rightarrow S(T)$ et graphe de cascade causale du tour (ex. bruit $\epsilon_I \rightarrow$ bascule porte binaire $\rightarrow$ mensonge $\rightarrow$ chute de $I_{\text{eff}}$).
5. **Onglet 5 — Planche Multimodale « Fancy » (affiché uniquement si adaptateurs VN actifs) :** Planches contact $2 \times 2$ des décors ComfyUI, planches d'expressions PNJ, lecteurs audio TTS alignés sous les répliques et frise chronologique BGM/SFX.

### 10.8 Niveau 2 — Audits « Fancy » Modulaires (Couche VN / Multimodale)

Une fois le noyau textuel validé, les adaptateurs sensoriels sont branchés un par un pour auditer la **fidélité de traduction** entre l'état du monde et les assets :

| Module Audit | Chaîne testée | Protocole de test modulaire | Artefact d'inspection HTML |
| :--- | :--- | :--- | :--- |
| **`probe_comfy_scene`** | `seed` + Alias de lieu + delta `world_state` $\rightarrow$ Prompt Forge $\rightarrow$ ComfyUI | Génère le **même alias de décor** sur $4$ états mutés (Calme/Jour, Calme/Nuit, Après siège/Pénurie, Bascule de faction) | **Planche contact $2 \times 2$** : vérifie la permanence architecturale du lieu et la lisibilité des mutations du monde |
| **`probe_comfy_npc`** | 7 axes + rôle écologique + contraste du tour (`++`, `+-`, `--`, mensonge) $\rightarrow$ ComfyUI | Génère un même PNJ sur $4$ régimes émotionnels/cognitifs issus des sondes de Niveau 1 | **Planche d'expressions** : vérifie la constance identitaire du PNJ et la lisibilité du tiraillement interne |
| **`probe_tts_voice`** | Profil PNJ ($\bar{\rho}$, rôle, $I_{\text{eff}}$) + marge $\Delta_\theta$ + tension $\rightarrow$ TTS | Synthétise les répliques *Hésitation* ($\Delta_\theta \approx 0$), *Refus net* et *Mensonge sous pression* | **Tableau audio intégré** + durée/débit : vérifie la cohérence prosodique avec le sous-texte |
| **`probe_bgm_sfx`** | Enjeu $C_{\text{erreur}}$ + bascule de pôle + texte généré $\rightarrow$ Sélecteur BGM & tags SFX | Rejoue une séquence complète de $10$ tours (montée en tension puis retour au calme) | **Timeline audio** : fréquence de changement BGM (anti-yo-yo), taux de silence SFX par défaut et faux positifs de tags |

---

## 11. INTERFACES UTILISATEUR (`UI-02`) & PLAN D'EXÉCUTION ASYMPTOTIQUE (`V2-J1` à `V2-J4`)

### 11.1 Évolutions UI (`UI-02`)

1. **Modale « Genèse de Monde (1 Phrase + Seed) » (`frontend/src/components/CivilizationGenesisModal.tsx`) :** Saisie de la phrase fondatrice, choix du `seed` (`🎲`), curseurs de générations/population, suivi des 3 passes et aperçu des 2 Pôles, Factions et Chroniques avant d'entrer en jeu.
2. **Registre Civilisationnel & Bouton *Forge* :** Onglet listant les PNJ actifs et dormants issus de la simulation (avec bouton *Invoquer / Matérialiser*), couplé à l'actualisation située du décor aliasé au clic sur *Forge* (`frontend/src/components/stage/ForgeModal.tsx`).
3. **Cartographie Géométrique X-Ray (`frontend/src/components/xray/EpistemicMemoryPanel.tsx`) :**
   * Remplace les barres isolées par un **mini-plan 2D/3D du sous-espace actif `ActiveSubspace`** (ou jauge mono-axe si $K = 1$) affichant les **teintes de contraste dynamiques (synesthésie relative)**, le **point projeté signé** de l'input courant (avec écart de bruit $\epsilon_I$) et la **flèche de parallaxe** depuis $T - 1$.
   * Affiche le **bandeau d'intelligence située** ($I_0 \rightarrow I_{\text{eff}}$, malus de charge cognitive, régime $K \in \{1, 2, 3\}$ et budget de *thinking* envoyé à `gemma-4`).
   * Affiche la **jauge duale** ($J_{\text{global}}$, $J_{\text{actif}}$, $J_{\text{total}}$) face au **seuil $\theta_{\text{eff}}$**, la marge $\Delta_\theta$, l'état du `BinaryGateOperator` et le compteur de coût de performance (mensonge / dissonance).

### 11.2 Ordre Séquentiel des 4 Sprints (Cadence Asymptotique : Bond $\rightarrow$ Audit $\rightarrow$ Correction)

1. **Sprint 1 (`TAX-01` & `AUDIT-01` — Jalon `V2-J1`) :** Les 3 grilles $3 \times 3$, `WorldProbabilityTensor`, `ConstrainedEntitySolver`, pipeline CPU en 7 étages (projection signée `bge-m3`, intelligence située $I_{\text{eff}}$ + bruit $\epsilon_I$ + contrôleur de budget *thinking*, `ActiveSubspace` adaptatif $K \in \{1, 2, 3\}$, intégrale duale $J_{\text{global}} / J_{\text{actif}}$, `BinaryGateOperator`, calcul de parallaxe $\Delta_{\text{parallaxe}}$), `LatentTransmissionProjector` différentiel, `SimulationHyperparams` et harnais d'audit modulaire (`NullAdapter` VN, balayages appariés CPU/LLM, détection de coutures et compilateur HTML en 4/5 onglets). **Première boucle de correction sur les sondes Blind A/B.**
2. **Sprint 2 (`CIV-01` — Jalon `V2-J2`) :** Générateur macro-civilisationnel en 1 phrase, simulation silencieuse multi-générationnelle avec bifurcations épistémiques et héritage de $I_0$, indexation LanceDB des chroniques et pré-seeding des archétypes de décors. **Audit de dérive générationnelle sur balayage CPU massif.**
3. **Sprint 3 (`LAZY-01` & `SFX-01` — Jalon `V2-J3`) :** Détection des mentions (`[[wikilinks]]`, noms, lignées), RAG épistémique conditionné par l'état (et modulé par `top_k(I_eff)`) avec injection immédiate des vrais poids simulés, matérialisation à la volée lors d'une entrée en scène et garde-fous audio/SFX. **Validation via Sonde 6.**
4. **Sprint 4 (`UI-02` & `AUDIT-02` — Jalon `V2-J4`) :** Modale de Genèse Civilisationnelle, Registre des PNJ dormants, bouton *Forge* situé, inspecteur X-Ray géométrique, activation des adaptateurs multimodaux d'audit (`probe_comfy_scene`, `probe_comfy_npc`, `probe_tts_voice`, `probe_bgm_sfx`) et tests E2E Playwright.

### 11.3 Invariant Transverse d'Outillage One-Click (Sprints 1 à 4)

> **Invariant Outillage One-Click :** Tout nouveau serveur, service multimodal (`ComfyUI`, `TTS`, `BGM`, `Backend`, `Frontend`), profil d'audit ou suite de tests (y compris Playwright E2E en Sprint 4) ajouté dans un sprint DOIT être branché dans `scripts/run_v2.ps1` et exposé dans `RUN_V2_AUDIT.bat` avant la clôture du sprint.

L'orchestrateur s'appuie sur un registre déclaratif de services (`Ensure-Service`, `Wait-ServiceHealth`, `Stop-ManagedServices`) qui :
* réutilise tout serveur déjà actif sans jamais l'arrêter en fin d'exécution,
* démarre uniquement les services requis par le mode demandé (`0 Mo` VRAM pour `pytest`, `dry-run` et `audit-cpu`),
* garantit l'arrêt propre (bloc `finally`, sauf `-KeepServers`) des seuls processus lancés par le script.
