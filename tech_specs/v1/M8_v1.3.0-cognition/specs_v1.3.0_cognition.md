# SPÉCIFICATIONS FONCTIONNELLES ET TECHNIQUES — JALON M8 (`v1.3.0-cognition`)
## Architecture « Exocortex-Lite » : Cloisonnement Épistémique, Projections Colorées, Filtrage Hybride Anti-Overfitting & Défragmentation de Lignée

| Métadonnée | Valeur |
| :--- | :--- |
| **Version cible** | `v1.3.0-cognition` (Jalon M8) |
| **Socle parent requis** | `v1.2.0-bgm` (Jalon M7 validé — 217 tests au vert) |
| **Fondements théoriques** | *Les infinis infinis* (A1–A4, D6, D10, D14, P1, P8, P10, P26, P34, P38, P52, P53, P55) & Moteur *Exocortex v0.5.7* (`graph_rag.py`, `graph_defragmenter.py`, `night_consolidator.py`) |
| **Budget Matériel & VRAM** | **0 Mo de VRAM supplémentaire** (100 % des calculs vectoriels `bge-m3`, BM25 et cosinus exécutés sur CPU / RAM système). `llama-server` (`gemma-4-26B-A4B`) reste strictement dans son enveloppe de `~13,63 Gio` VRAM. |
| **Friction Utilisateur (Création PNJ)** | **Zéro champ supplémentaire** à la création d'entité (`Contract 4` et `EntityEditorModal` inchangés). Les projections subjectives émergent automatiquement en cours de jeu. |

---

## 1. VISION & PROBLÈMES RÉSOLUS

Dans l'architecture actuelle (`v1.2.0-bgm`), la mémoire épisodique (`backend/memory/memory_store.py`) souffre de trois limites structurelles :
1. **Le « Point de vue de nulle part » (Fuite épistémique inter-PNJ) :** Tous les souvenirs de la lignée active (`ancestor_ids`) sont globaux. Si le joueur complote avec Mara dans la rue au Tour 3, Julien dans sa boutique au Tour 10 reçoit ce souvenir dans le Bloc 3 alors qu'il n'était pas présent (violation de la *Double opacité*, Proposition 34, et de la *Vérité locale*, Proposition 55).
2. **Le Bruit Sémantique (`bge-m3` nu) :** Une recherche vectorielle pure sur `bge-m3` produit des scores de similarité compris entre $0,45$ et $0,58$ sur des textes hors sujet. Sans garde-fou lexical (BM25 / recouvrement de tokens significatifs), le Bloc 3 injecte des souvenirs parasites qui polluent le contexte.
3. **L'Overfitting Narratif (« Flandérisation » & Effet d'Écho Bloc 3 / Bloc 4) :**
   * *Double injection :* Le Sidecar indexe le tour $T-1$ dans LanceDB, et dès le tour $T$, `search_memories` remonte ce même tour $T-1$ dans le Bloc 3 alors qu'il figure **déjà mot pour mot dans le Bloc 4 (Historique récent)**. Cette répétition double le poids d'attention du LLM sur les derniers tours.
   * *Radotage :* Sans période réfractaire (*cooldown*, Proposition 38) ni fusion des souvenirs redondants (*Société miniature*, Proposition 26), un PNJ ressort en boucle la même rancœur à chaque réplique.

### Principes Directeurs de la Solution « Exocortex-Lite »
* **Zéro lourdeur de configuration :** Créer un personnage ou un monde ne demande aucun paramètre mathématique supplémentaire.
* **Cloisonnement épistémique dur (`witnesses`) :** Un PNJ actif sur scène ne peut se remémorer que les événements dont il a été témoin (`witnesses`), accompagnés de sa **projection colorée** (sa coupe subjective de l'événement, D10, P10) lorsque l'événement est marquant ($\text{importance} \ge 0,65$).
* **Anti-Bruit Hybride (Vecteur + Lexical + Graphe 1-Hop) :** Un souvenir ne passe dans le Bloc 3 que s'il valide un score hybride combinant similarité cosinus `bge-m3`, recouvrement lexical hors *stopwords* (issu de `night_consolidator.py`) et rebond `[[wikilinks]]` à 1 saut (issu de `graph_rag.py`). En dessous du seuil, le Bloc 3 reste vide.
* **Anti-Overfitting Mécanique :**
  1. **Éviction de la fenêtre récente :** Exclusion stricte de tous les `node_id` déjà présents dans le Bloc 4.
  2. **Période réfractaire (Cooldown P38) :** Pénalisation des souvenirs déjà injectés lors des 2 tours précédents de la branche.
  3. **Sommeil Profond de Lignée (P26, P52, P53) :** Fusion CPU sans perte des souvenirs redondants ($\cos \ge 0,85$ + tokens partagés) et annotation d'`[Évolution d'Arbitrage]` en cas de bascule de posture ($\cos \in [0,72 ; 0,85[$), dans le strict respect de l'immuabilité du DAG.

---

## 2. DÉCOUPAGE EN 3 SPRINTS SÉQUENTIELS (3 TICKETS COMPLETS)

L'implémentation **doit** respecter l'ordre séquentiel strict **Sprint 1 $\rightarrow$ Sprint 2 $\rightarrow$ Sprint 3**, avec validation des tests à la fin de chaque sprint avant d'entamer le suivant.

---

### SPRINT 1 — Ticket `COG-01` : Cloisonnement Épistémique (`witnesses`) & Projections Colorées Émergentes (`Contract 3` & LanceDB)

#### 1.1 Objectif
Doter chaque souvenir épisodique d'une liste de témoins (`witnesses`) et de projections subjectives par PNJ (`perspective_notes`), sans modifier le formulaire de création de personnage (`Contract 4`), et verrouiller le filtrage épistémique dans LanceDB.

#### 1.2 Spécifications Techniques

1. **Extension Rétrocompatible du `Contract 3` (`backend/updater/schemas.py` & `backend/updater/world_state_updater.py`) :**
   * Dans `WorldStateUpdateOutput` (`backend/updater/schemas.py`), ajouter deux champs avec valeurs par défaut (garantissant 100 % de rétrocompatibilité avec les tests existants) :
     * `witnesses: List[str] = Field(default_factory=list, description="Liste des identifiants ou noms canoniques des personnages présents et témoins directs de ce tour.")`
     * `perspective_notes: Dict[str, str] = Field(default_factory=dict, description="Dictionnaire {nom_personnage: coupe_subjective_1_phrase}. Renseigné uniquement si importance >= 0.65 pour traduire comment chaque PNJ présent interprète ou rationalise l'événement selon ses propres intérêts (P10, P52).")`
   * Dans `WorldStateUpdater` (`backend/updater/world_state_updater.py`) :
     * Mettre à jour le prompt système du Sidecar (Slot 1) pour lui demander :
       1. D'entourer les entités, lieux ou objets clés de doubles crochets `[[Nom]]` dans `episodic_summary` lorsqu'ils sont structurants.
       2. De renseigner `witnesses` avec les personnages présents dans la scène.
       3. Si et seulement si `importance_score >= 0.65`, de rédiger dans `perspective_notes` une phrase concise par PNJ présent résumant sa *projection colorée* (sa lecture biaisée par ses objectifs/traits).
     * **Garantie déterministe côté Python :** Lors de la réception de la sortie du Sidecar, fusionner systématiquement `witnesses` avec la liste `active_characters` présente dans le `world_state_json` du nœud (normalisée en minuscules sans accents) pour garantir qu'aucun personnage présent sur le *Stage* ne soit oublié même si le LLM l'omet.

2. **Mise à Niveau de la Table Vectorielle LanceDB (`backend/memory/memory_store.py`) :**
   * Faire évoluer le schéma PyArrow de la table `episodic_memories` (avec migration automatique transparente si la table existante sur disque n'a pas les nouvelles colonnes) :
     * `node_id` (`pa.string()`)
     * `session_id` (`pa.string()`)
     * `summary` (`pa.string()`)
     * `importance` (`pa.float32()`)
     * `witnesses_json` (`pa.string()`, défaut `'["*"]'` pour les souvenirs globaux ou hérités) : liste JSON normalisée des identifiants/noms de témoins.
     * `perspective_json` (`pa.string()`, défaut `'{}'`) : dictionnaire JSON `{nom_normalise: note_subjective}`.
     * `wikilinks_json` (`pa.string()`, défaut `'[]'`) : liste JSON des cibles `[[...]]` extraites du résumé et des notes.
     * `superseded_by` (`pa.string()`, défaut `""`) : `node_id` du souvenir consolidé si ce souvenir a été fusionné lors d'une défragmentation de lignée (vide si actif).
     * `vector` (`pa.list_(pa.float32(), 1024)`)
   * Mettre à jour `add_memory(...)` pour accepter `witnesses: Optional[List[str]] = None`, `perspective_notes: Optional[Dict[str, str]] = None`, `superseded_by: str = ""` et extraire automatiquement les `[[wikilinks]]`.

3. **Filtrage Épistémique Dur par Témoins (`search_memories` dans `backend/memory/memory_store.py`) :**
   * Ajouter le paramètre optionnel `active_witnesses: Optional[List[str]] = None` à `search_memories(...)`.
   * Si `active_witnesses` est fourni et non vide :
     * Un souvenir de la lignée (`node_id IN ancestor_ids`) n'est retenu que si sa liste `witnesses_json` contient `"*"` (événement public/monde) **OU** possède une intersection non vide avec `active_witnesses` (comparaison normalisée insensible à la casse et aux accents).
     * Lorsqu'un témoin actif possède une entrée dans `perspective_json`, enrichir l'objet retourné avec `active_perspectives: Dict[str, str]` limité aux seuls personnages présents sur la scène courante (respect de la *Double opacité*, P34 : Julien ne voit pas la note subjective interne de Mara si Mara n'est pas là, et le résumé injecté distingue la trace publique de la projection des personnages présents).

#### 1.3 Critères d'Acceptation du Sprint 1 (Gate 1)
* Aucun champ obligatoire ajouté à `Contract 4` (`CharacterBootstrapOutput`) ni à `EntityEditorModal`.
* Un souvenir vécu uniquement par `["mara"]` au Tour 2 n'est **jamais** retourné par `search_memories(..., active_witnesses=["julien"])` au Tour 8 lorsque Julien est seul en scène.
* Un souvenir avec `importance = 0.80` vécu par `["julien"]` retourne bien sa `perspective_notes["julien"]`.
* Tous les tests unitaires existants + nouveaux tests `tests/test_cog01_epistemic_witnesses.py` passent à 100 %.

---

### SPRINT 2 — Ticket `COG-02` : Moteur Anti-Bruit (Hybride BM25 + Vecteur + GraphRAG 1-Hop) & Anti-Overfitting (Éviction Bloc 4 + Cooldown Réfractaire)

#### 2.1 Objectif
Éliminer le bruit sémantique de `bge-m3` et empêcher l'overfitting narratif (double injection avec le Bloc 4 et répétition en boucle des mêmes souvenirs).

#### 2.2 Spécifications Techniques

1. **Module d'Extraction `[[wikilinks]]` & Scoring Hybride CPU (`backend/memory/graph_rag.py`) :**
   * Créer `backend/memory/graph_rag.py` en portant les utilitaires éprouvés de l'Exocortex (0 Mo VRAM, pur Python) :
     * `extract_wikilinks(text: str) -> List[str]` : extrait les cibles `[[Cible]]`, `[[Cible|Alias]]`, `[[Cible#Section]]` dédupliquées.
     * `STOPWORDS_SIGNIFICANT` (français/anglais + mots narratifs ubiquitaires : *joueur, tour, scène, dit, répond, regarde, vers, dans, avec...*) et `tokenize_significant(text: str) -> Set[str]`.
     * `compute_lexical_overlap(query_tokens: Set[str], doc_text: str, doc_wikilinks: List[str]) -> float` : calcule le ratio de recouvrement lexical entre la requête (input joueur + décor) et le souvenir, avec un bonus $\times 2$ si un token correspond à un `[[wikilink]]` ou au nom d'une entité active :
       $$S_{\text{lex}}(q, d) = \min\left(1.0, \frac{|T_q \cap T_d| + 2 \cdot |T_q \cap W_d|}{\sqrt{\max(1, |T_q|) \cdot \max(1, |T_d|)}}\right)$$
     * **Score Hybride & Garde-Fou Anti-Bruit :**
       Pour chaque candidat issu de LanceDB, calculer la similarité cosinus réelle $S_{\text{cos}} \in [-1, 1]$ entre le vecteur requête et le vecteur du souvenir. Le score hybride vaut :
       $$S_{\text{hybride}} = 0.70 \cdot S_{\text{cos}} + 0.30 \cdot S_{\text{lex}} + 0.10 \cdot \text{importance}$$
       **Règle d'admission stricte (Anti-Pollution) :** Un souvenir Hop 0 est **rejeté** si :
       * $S_{\text{cos}} < 0.62$ **ET** $|T_q \cap (T_d \cup W_d)| == 0$ (aucun token significatif partagé et similarité cosinus dans la zone de bruit de `bge-m3`).
       * OU si $S_{\text{hybride}} < 0.52$.
     * **Traversée de Graphe 1-Hop (`Hop 1` sous isolation DAG) :**
       Si un souvenir primaire retenu en `Hop 0` partage un `[[wikilink]]` d'entité ou d'objet rare avec un autre souvenir de la même lignée (`node_id IN ancestor_ids`, témoin compatible, non évincé) qui n'était pas dans le top vectoriel direct, remonter au maximum `neighbor_k = 1` souvenir voisin lié par graphe (`hop = 1`).

2. **Éviction Stricte de la Fenêtre Récente du Bloc 4 (`exclude_node_ids`) :**
   * Dans `search_memories(...)` (`backend/memory/memory_store.py`) et dans `PromptBuilder.build_prompt(...)` (`backend/narrative/prompt_builder.py`) :
     * Passer explicitement `exclude_node_ids: Set[str]` contenant tous les `node_id` des tours déjà injectés dans le **Bloc 4 (Historique Récent des $K$ derniers tours)** ainsi que le `node_id` courant.
     * **Invariant absolu :** $\text{Bloc 3 (RAG)} \cap \text{Bloc 4 (Historique récent)} = \emptyset$. Un tour récent déjà visible dans le dialogue ne doit jamais être réinjecté sous forme de résumé dans le Bloc 3.

3. **Période Réfractaire Anti-Radotage (Cooldown Proposition 38 & Traçabilité SQLite) :**
   * Dans `backend/database/db_manager.py` (et `schema.sql`), ajouter sur la table `nodes` la colonne `rag_trace_json TEXT NOT NULL DEFAULT '{}'` (via migration `ALTER TABLE nodes ADD COLUMN rag_trace_json TEXT NOT NULL DEFAULT '{}'` idempotente au démarrage).
   * Ce champ stocke pour chaque nœud généré la trace exacte du RAG utilisé :
     ```json
     {
       "injected_node_ids": ["node_12", "node_04"],
       "hop0_ids": ["node_12"],
       "hop1_ids": ["node_04"],
       "evicted_bloc4_count": 4,
       "cooldown_penalized_ids": ["node_08"],
       "defragmented_skipped_count": 1
     }
     ```
   * **Mécanisme de Cooldown (P38) :** Avant d'exécuter `search_memories` pour un nouveau tour, récupérer les `injected_node_ids` des **2 derniers nœuds parents** de la branche (`recent_injected_ids`).
   * Dans `search_memories(..., cooldown_node_ids=recent_injected_ids)` :
     * Tout souvenir dont le `node_id` figure dans `cooldown_node_ids` subit une pénalité de récence $\Delta_{\text{cooldown}} = -0.25$ sur son $S_{\text{hybride}}$ (il retourne en dormance), **sauf** si la requête actuelle du joueur nomme explicitement l'un de ses `[[wikilinks]]` spécifiques ($|T_q \cap W_d| \ge 1$).

4. **Formatage Épuré du Bloc 3 dans `PromptBuilder` (`backend/narrative/prompt_builder.py`) :**
   * Si aucun souvenir ne franchit le seuil anti-bruit, le Bloc 3 n'injecte aucun texte parasite.
   * Pour chaque souvenir retenu (plafonné à `top_k = 3` au total), formater de manière compacte :
     * `- [Souvenir (Hop 0|1)] <summary>`
     * Si `active_perspectives` contient une note pour un PNJ présent sur scène : `\n  └─ [Projection de <Nom>] : <note_subjective>`

#### 2.3 Critères d'Acceptation du Sprint 2 (Gate 2)
* Les `node_id` présents dans le Bloc 4 (les $K$ derniers tours) n'apparaissent **jamais** dans le Bloc 3.
* Une requête totalement hors sujet (ex. *« Quelle heure est-il ? »*) face à des souvenirs portant sur autre chose retourne `0` souvenir (le garde-fou lexical + cosinus bloque le bruit `0.45–0.58` de `bge-m3`).
* Un souvenir injecté au tour $T-1$ est pénalisé au tour $T$ (`cooldown_penalized_ids`) et cède sa place, sauf rappel lexical explicite.
* La colonne `nodes.rag_trace_json` est persistée en base SQLite à chaque tour.
* Tous les tests existants + `tests/test_cog02_hybrid_rag_antioverfit.py` passent à 100 %.

---

### SPRINT 3 — Ticket `COG-03` : « Sommeil Profond » de Lignée (Défragmentation CPU & Évolution d'Arbitrage) + Observabilité X-Ray

#### 3.1 Objectif
Empêcher la saturation des 3 slots du RAG sur les longues sessions en fusionnant les souvenirs redondants d'une même branche (*Société miniature*, P26) et en traçant les bascules de croyances (`[Évolution d'Arbitrage]`, P52/P53) sans jamais muter les nœuds passés du DAG, puis exposer toute la télémétrie épistémique dans le tiroir **X-Ray**.

#### 3.2 Spécifications Techniques

1. **Moteur de Défragmentation de Lignée 100 % CPU (`backend/memory/defragmenter.py`) :**
   * Porter la fonction `cosine_similarity(v1: List[float], v2: List[float]) -> float` en pur Python (`math.sqrt`, 0 Mo VRAM) depuis `graph_defragmenter.py` de l'Exocortex.
   * Implémenter `LineageDefragmenter.consolidate_branch_memories(session_id: str, current_node_id: str, ancestor_ids: List[str], new_memory: Dict[str, Any]) -> Dict[str, Any]` appelé à la fin du Sidecar (`MOD-E1`) lorsqu'un nouveau souvenir est indexé :
     * Compare le vecteur et les tokens significatifs du nouveau souvenir (`current_node_id`) avec les souvenirs actifs précédents de la **même lignée** (`node_id IN ancestor_ids` et `superseded_by == ""`) partageant au moins un témoin (`witnesses`).
     * **Cas A — Fusion par Suréchantillonnage (Redondance, Proposition 26) :**
       Si un souvenir ancêtre $M_{\text{old}}$ présente $\cos(v_{\text{new}}, v_{\text{old}}) \ge 0.85$ **ET** partage au moins $1$ token significatif hors stopwords avec $M_{\text{new}}$ :
       * Consolider la synthèse sans appel LLM supplémentaire (assemblage déterministe concis des deux résumés s'ils apportent un détail complémentaire, union des `witnesses`, des `wikilinks` et mise à jour des `perspective_notes`, $\text{importance} = \min(1.0, \max(I_{\text{old}}, I_{\text{new}}) + 0.05)$).
       * **Immuabilité du DAG (Proposition 53) :** Pour qu'un embranchement (*fork*) partant d'un nœud antérieur à `current_node_id` conserve son souvenir d'origine intact, marquer $M_{\text{old}}$ avec `superseded_by = current_node_id`. Lors d'une recherche `search_memories(..., ancestor_ids=...)`, un souvenir dont `superseded_by` appartient lui-même à `ancestor_ids` est masqué au profit du souvenir consolidé `current_node_id` ; mais si l'on remonte le temps sur une branche où `current_node_id` n'est pas dans `ancestor_ids`, $M_{\text{old}}$ redevient automatiquement actif !
     * **Cas B — Annotation d'Évolution d'Arbitrage (Bascule de posture, Propositions 49, 52 & 53) :**
       Si $0.72 \le \cos(v_{\text{new}}, v_{\text{old}}) < 0.85$, que les deux souvenirs partagent un même témoin PNJ avec une `perspective_note` dans les deux cas, et que $\text{importance}_{\text{new}} \ge 0.70$ :
       * Enrichir automatiquement la `perspective_note` du nouveau souvenir sous la forme :
         `[Évolution d'Arbitrage] (Avant : <ancienne_note>) -> Maintenant : <nouvelle_note>`
       * Marquer $M_{\text{old}}$ avec `superseded_by = current_node_id` pour que le PNJ garde la mémoire de son évolution sans saturer deux slots distincts du RAG.

2. **Exposition API & Observabilité dans le Tiroir X-Ray (`backend/api/` & `frontend/src/components/XRayDrawer.tsx`) :**
   * Inclure `rag_trace` (parsé depuis `nodes.rag_trace_json`) et les détails des souvenirs actifs/consolidés dans la réponse de `GET /api/sessions/{session_id}/nodes/{node_id}` (ou l'endpoint X-Ray existant).
   * Dans `frontend/src/components/XRayDrawer.tsx`, ajouter une section dédiée **« Mémoire Épistémique & GraphRAG (M8) »** affichant clairement :
     * Les souvenirs injectés au tour sélectionné avec leur badge `Hop 0 (Vecteur + BM25)` ou `Hop 1 (Wikilink)`, leur score hybride et les `[[wikilinks]]` détectés.
     * Les **Projections Colorées** actives par témoin (`[Point de vue de <PNJ>]`) et les éventuels badges `[Évolution d'Arbitrage]`.
     * Les compteurs anti-overfitting : nombre de nœuds récents évincés (Bloc 4), souvenirs en période réfractaire (*Cooldown P38*) et souvenirs consolidés par défragmentation de lignée.

#### 3.3 Critères d'Acceptation du Sprint 3 (Gate 3)
* Deux souvenirs redondants ($\cos \ge 0.85$ + token partagé) sur la même lignée sont consolidés via `superseded_by = current_node_id` : `search_memories` en aval ne retourne qu'une seule entrée consolidée, tandis qu'une requête depuis un embranchement antérieur voit toujours le souvenir original intact (immuabilité DAG P53).
* Une bascule marquante ($\cos \in [0.72, 0.85[$, $\text{importance} \ge 0.70$) génère bien le marqueur `[Évolution d'Arbitrage]` et consolide le slot.
* Le tiroir `XRayDrawer` affiche la trace RAG complète dans l'UI.
* Validation E2E réelle (Playwright + Vitest + pytest + `llama-server` réel) avec captures d'écran et mesures VRAM prouvant `0 Mo` de surcoût GPU.

---
