# BACKLOG EXHAUSTIF & TICKETS FONCTIONNELS — VERSION `v2.0.0` (`v2.0.0-civilizational-seed`)
## Découpage par Sprint Asymptotique (Bond $\to$ Audit $\to$ Correction), Critères d'Acceptation, DoD & Jalons Go/No-Go (`V2-J1` à `V2-J4`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Document technique de référence** | `docs/specs_v2.0.0_civilizational_seed.md` (couverture intégrale à $100\%$, migré depuis `M9.5 / v1.4.5`). |
| **Version cible** | **`v2.0.0` (`v2.0.0-civilizational-seed`)** — succède à `v1.4.0-extensions` (M9). |
| **Architecture cible** | Moteur cognitif neuro-symbolique CPU ($7\text{D}$ dans $1024\text{D}$), modulation System 1 / System 2 de `gemma-4`, genèse civilisationnelle silencieuse, hydratation paresseuse et banc d'audit scientifique modulaire. |
| **Cadence d'exécution** | $4$ Sprints séquentiels bornés par $4$ Jalons Go/No-Go (**`V2-J1` à `V2-J4`**). |
| **Nombre total de tickets** | **$25$ tickets fonctionnels et techniques** ($10$ en Sprint 1, $5$ en Sprint 2, $5$ en Sprint 3, $5$ en Sprint 4). |

---

## 1. DEFINITION OF DONE (DoD) TRANSVERSE & GARDE-FOUS ARCHITECTURAUX

Aucun ticket de ce backlog ne peut être basculé en statut **DONE** (`[x]`) s'il ne satisfait pas simultanément sa DoD spécifique et l'ensemble des $8$ clauses transverses suivantes :

1. **Invariance VRAM stricte ($0\text{ Mo}$ supplémentaire) :** Toute logique mathématique, solveur, projection `bge-m3`, simulation, triage et audit CPU tourne exclusivement sur CPU / RAM système. L'empreinte de `llama-server` (`gemma-4-26B-A4B`) demeure $\le 13,65\text{ Gio}$ VRAM.
2. **Déterminisme reproductible :** Tout tirage aléatoire (solveur, bruit perceptif $\epsilon_I$, simulation multi-générationnelle, échantillonnage d'audit) passe par une instance isolée `random.Random(seed)` / `numpy.random.Generator` dérivée d'une graine explicite — jamais par le générateur global non-seedé.
3. **Immuabilité du DAG (`P53`) :** Aucune mutation d'état (`world_state_json`, poids $w_k$, densités $\rho_k$, coût de mensonge, entités matérialisées) ne réécrit un nœud historique passé ; toute mise à jour est persistée sur le nœud courant.
4. **Intégrité GBNF & Syntaxique :** Aucune dégradation cognitive ($I_{\text{eff}}$ bas) ne doit contourner les grammaires GBNF ni pousser `temperature` $> 0,85$.
5. **Sérialisation & Observabilité :** Chaque état intermédiaire produit par le pipeline CPU est sérialisable en JSON sans perte afin d'alimenter directement le `.jsonl` d'audit et l'inspecteur X-Ray.
6. **Couverture de tests :** Tests unitaires `pytest` verts pour le backend Python ; typage TypeScript strict sans erreur (`tsc --noEmit`) pour le frontend.
7. **Invariant Outillage One-Click :** Tout nouveau serveur, service multimodal (`ComfyUI`, `TTS`, `BGM`, `Backend`, `Frontend`), profil d'audit ou suite de tests (y compris Playwright E2E en Sprint 4) ajouté dans un sprint DOIT être branché dans `scripts/run_v2.ps1` et exposé dans `RUN_V2_AUDIT.bat` avant la clôture du sprint.
8. **Arborescence granulaire par sprint, archivage non-destructif & Pack de transmission Markdown unique :**
   * La documentation de clôture de chaque sprint est rangée sous **`tech_specs/v2/<sprint_slug>/`** (`SPRINT_X_RUNDOWN.md`, `TEST_REPORT_SPRINT_X.md`, `BACKLOG_SPRINT_X_ARCHIVE.md`) ; l'historique `v1.x` (`M0..M9` et audits UI) est archivé sous `tech_specs/v1/`.
   * Slugs canoniques `v2` : `sprint_1_tax01_audit01`, `sprint_2_civ01`, `sprint_3_lazy01`, `sprint_4_ui02_audit02`.
   * Chaque campagne d'audit est archivée de manière non-destructive sous **`tech_specs/audit/v2/<sprint_slug>/<YYYYMMDD_HHMMSS>_<audit_id>/`** (aucun rapport antérieur n'est jamais écrasé).
   * À chaque fin de sprint ou de boucle de correction, `EXPORT_AUDIT_MD.bat` (`RUN_V2_AUDIT.bat -Mode export-md`) DOIT être exécuté afin d'agréger `tech_specs/audit/v2/*/` et produire le fichier unique consolidé **`tech_specs/audit/v2/TRANSMISSION_<YYYYMMDD_HHMMSS>.md`** (+ pointeur global **`tech_specs/audit/v2/TRANSMISSION_LATEST.md`**).

---

## 2. VUE SYNTHÉTIQUE DES SPRINTS & JALONS

| Sprint | Code | Périmètre principal | Tickets | Statut | Jalon Go/No-Go |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Sprint 1** | `TAX-01` + `AUDIT-01` | Noyau cognitif pur ($7$ étages CPU), Transmission différentielle & Banc d'audit Niveau 1 (VN sur `NullAdapter`) | $10$ | **Validé (`V2-J1`, tag `v2.0.0-V2-J1`)** | **`V2-J1`** — Validation Blind A/B du noyau pur (Sondes 1 à 5) |
| **Sprint 2** | `CIV-01` | Genèse en $1$ phrase, simulation silencieuse multi-générationnelle, bifurcations épistémiques, LanceDB & pré-seeding décors | $5$ | **Validé (`V2-J2`, tag `v2.0.0-V2-J2`)** | **`V2-J2`** — Audit de dérive générationnelle (CPU + 2D Coutures) |
| **Sprint 3** | `LAZY-01` + `SFX-01` | Population latente fermée ($N$), Mass RP fluide/particule, réveil & rattrapage paresseux, hydratation `[[wikilinks]]`, RAG $I_{\text{eff}}$ & garde-fous SFX | $5$ | **Validé (`V2-J3`, tag `v2.0.0-V2-J3`)** | **`V2-J3`** — Validation `LAZY-01` (Sonde 6 + audit CPU) & conformité silence SFX |
| **Sprint 4** | `UI-02` + `AUDIT-02` | Modale Genèse, Registre, bouton *Forge* situé, X-Ray géométrique, Audits multimodaux « Fancy » & E2E | $5$ | **Implémenté (prêt pour revue `V2-J4`)** | **`V2-J4`** — Release Candidate `v2.0.0-civilizational-seed` |

---

# SPRINT 1 — NOYAU COGNITIF PUR (`TAX-01`) & BANC D'AUDIT NIVEAU 1 (`AUDIT-01`)
**Objectif du Bond 1 :** Construire l'intégralité de la membrane cognitive CPU en $7$ étages et son banc d'audit modulaire (modules VN désactivés via `NullAdapter`), puis prouver à l'aveugle sur les Sondes 1 à 5 que le moteur bat une *baseline* à prompt plat avant de toucher à la civilisation ou au visuel.

---

### [x] `TAX-01.1` — Référentiel des 3 Grilles Topologiques $3 \times 3$, Règle des 7 Coordonnées & `SimulationHyperparams`
* **Priorité :** Critique | **Complexité :** S | **Dépendances :** Aucune | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Figer le référentiel fermé des $27$ coordonnées canoniques, le contrat de données d'un agent à $7$ axes et la structure sérialisable unique regroupant les $20$ hyperparamètres du système.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/cognitive/taxonomy.py` contenant :
    * `NARRATIVE_GRID` ($3$ lignes $\times$ $3$ colonnes : `matiere_{sanctuaire,levier,rupture}`, `regle_{tradition,preuve,detournement}`, `secret_{verrou,piste,revelation}`).
    * `SOCIAL_GRID` ($3$ lignes $\times$ $3$ colonnes : `social_{bastion,masque,retrait}`, `social_{pacte,negociation,miroir}`, `social_{ascendant,obliquite,resonance}`).
    * `ALIGNMENT_GRID` ($3$ lignes $\times$ $3$ colonnes : `{loyal,neutre,chaotique}_{bon,neutre/strict,mauvais}`).
  * Créer `backend/cognitive/models.py` (Pydantic v2) définissant :
    * `AxisState` : `coord_id`, `grid`, `row`, `col`, `anchor_phrase`, `weight` ($w_k \in [0, 1]$), `density` ($\rho_k \in [0, 1]$), `satiety` ($f_k \in [0, 1]$), `baseline_weight`.
    * `EntityCognitiveState` : validateur strict imposant exactement $7$ axes ($1$ par ligne de `NARRATIVE_GRID`, $1$ par ligne de `SOCIAL_GRID`, $1$ dans `ALIGNMENT_GRID`), `base_intelligence` ($I_0 \in [0, 1]$), `base_threshold` ($\theta_{\text{base}}$), `base_lambda` ($\lambda_0$), `ecological_role`, `lying_friction`, `dissonance_load`, `previous_subspace` ($S(T-1)$), `target_projection_history`.
    * `SimulationHyperparams` : objet sérialisable JSON/YAML regroupant les $20$ hyperparamètres avec leurs bornes et valeurs par défaut exactes (Grilles & Solveur, Intelligence Située, Projection & Satiété, Intégrale Duale & Seuils, Simulation `CIV-01`).
* **Critères d'Acceptation (AC) :**
  * [ ] Toute tentative d'instancier un `EntityCognitiveState` avec deux coordonnées sur la même ligne narrative ou sociale lève une `ValidationError`.
  * [ ] La 7e coordonnée (`ALIGNMENT_GRID`) impose par défaut $\rho_7 \in [0,85 ; 0,95]$.
  * [ ] `SimulationHyperparams` se sérialise et se désérialise sans perte (YAML et JSON) et expose un hash déterministe de configuration.
* **DoD spécifique :** $100\%$ de couverture de tests unitaires sur les validateurs de grille et de bornes des hyperparamètres.

---

### [x] `TAX-01.2` — Tenseur de Probabilité du Monde ($P_{\text{world}}$) & Solveur Déterministe (`ConstrainedEntitySolver`)
* **Priorité :** Critique | **Complexité :** M | **Dépendances :** `TAX-01.1` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Générer des profils PNJ écologiquement cohérents, diversifiés et non clonés sur CPU avant tout appel LLM, à partir d'une distribution mondiale et territoriale.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/cognitive/world_tensor.py` : `WorldProbabilityTensor` stockant les distributions normalisées par ligne de $P_{\text{world}}$, les modificateurs locaux par territoire ($\Delta P_{\text{zone}}$) et les distributions moyennes de formation/éducation par faction (modulant $I_0$).
  * Créer `backend/cognitive/solver.py` : `ConstrainedEntitySolver` implémentant les $4$ règles fermées dans l'ordre :
    1. **Règle 1 (Anti-clonage) :** Division par `repetition_penalty_alpha` (défaut $4,0$) des cases tirées par l'entité $N - 1$.
    2. **Règle 2 (Incompatibilités & implications croisées) :**
       * `regle_tradition` + `social_bastion` $\implies$ probabilité $0$ sur `chaotique_*`.
       * `secret_revelation` + `social_resonance` $\implies$ probabilité $0$ sur `loyal_mauvais` et `neutre_mauvais`.
       * `matiere_rupture` + `social_ascendant` $\implies$ probabilité $0$ sur `loyal_bon`.
       * `social_retrait` + `secret_verrou` $\implies$ réduction de $80\%$ sur `social_ascendant` et plancher $\rho \ge 0,75$.
    3. **Règle 3 (Compensation écologique de niche) :** Si $> 60\%$ des entités d'une zone/faction sont en colonne `Conserver`, multiplication par `niche_compensation_boost` (défaut $2,5$) des colonnes `Exploiter` et `Subvertir`.
    4. **Règle 4 (Échantillonnage des états continus) :** Attribution du rôle écologique (*Pilier*, *Opportuniste*, *Dissident*, *Observateur*) calibrant $w_k(0)$, $\rho_k(0)$ (ex. *Pilier* $\in [0,80 ; 0,95]$, *Marginal* / *Dissident* $\in [0,30 ; 0,50]$), $\theta_{\text{base}}(\text{grille}, \bar{\rho})$, $\lambda_0$ et $I_0$ (indépendant des cases analytiques, modulé par le profil de faction).
* **Critères d'Acceptation (AC) :**
  * [ ] Deux exécutions avec la même graine `seed` et le même tenseur produisent exactement la même cohorte bit-à-bit.
  * [ ] Sur une génération de $1\,000$ PNJ en test unitaire, $0$ violation de la matrice d'incompatibilités de la Règle 2.
  * [ ] Sur une zone biaisée à $90\%$ vers `Conserver`, la Règle 3 empêche la part réelle de `Conserver` d'étouffer totalement les niches `Exploiter`/`Subvertir`.
  * [ ] Aucune corrélation artificielle forcée entre $I_0$ et la case `regle_preuve`.
* **DoD spécifique :** Benchmark CPU vérifiant que la génération de $32$ PNJ complets prend $< 10\text{ ms}$.

---

### [x] `TAX-01.3` — Pipeline Cognitif CPU (Étages 1 à 3) : Projection Signée `bge-m3`, Intelligence Située ($I_{\text{eff}}$) & Mémoire de Travail (`ActiveSubspace`)
* **Priorité :** Critique | **Complexité :** L | **Dépendances :** `TAX-01.1` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Encastrer les $7$ axes d'un PNJ dans l'espace $1024\text{D}$ de `bge-m3`, calculer sa bande passante cognitive située $I_{\text{eff}}(x, T)$ et extraire son sous-espace actif fermé $S(T)$ de dimension $K \in \{1, 2, 3\}$.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/cognitive/embedding_bridge.py` : interface abstraite `EmbeddingProvider` + implémentation CPU `BgeM3CpuProvider` (encapsulant `backend/memory/memory_store.py:OnnxEmbedder`, vecteurs unitaires normalisés $L_2 \in \mathbb{R}^{1024}$, `CPUExecutionProvider`) + `MockEmbeddingProvider` déterministe pour les batchs CPU ultra-rapides.
  * Créer `backend/cognitive/pipeline_stages_1_3.py` implémentant :
    * **Étage 1 (Projection signée) :** $s_k^{\text{brut}} = \vec{v}_x \cdot \vec{d}_k \in [-1, +1]$ pour $k \in \{1..7\}$ (conservation stricte du signe pour distinguer opposition frontale $s_k \ll 0$ et angle mort $|s_k| < \text{projection\_threshold}_{\text{eff}}$).
    * **Étage 2 (Intelligence située $I_{\text{eff}}$) :**
      $$I_{\text{eff}}(x, T) = \text{clip}\!\left( I_0 \cdot \left( \alpha_I + (1 - \alpha_I) \cdot \frac{\sum_{k=1}^{7} w_k \cdot \rho_k \cdot |s_k^{\text{brut}}|}{\sum_{k=1}^{7} w_k \cdot \rho_k} \right) - \beta_I \cdot \text{charge}(T), \; 0, \; 1 \right)$$
      * Mapping vers un objet `CognitiveRegime` :
        * $I_{\text{eff}} < 0,30$ $\implies$ $K = 1$, parallaxe coupée, `top_k = 1`, historique $2$ tours, $\sigma_{\text{bruit}} = \sigma_I$ (défaut $0,12$), seuil d'angle mort élargi, `thinking_budget = 0`, `max_tokens` court.
        * $0,30 \le I_{\text{eff}} \le 0,65$ $\implies$ $K = 2$, parallaxe standard, `top_k = 3`, historique $5$ tours, $\sigma_{\text{bruit}} \approx \sigma_I / 3$, `thinking_budget` $\in [32 ; 64]$.
        * $I_{\text{eff}} > 0,65$ $\implies$ $K = 3$, parallaxe complète + `[[wikilinks]]`, `top_k = 6`, $\sigma_{\text{bruit}} = 0$, `thinking_budget` $\in [128 ; 256]$.
      * Injection du bruit perceptif seedé : $s_k = \text{clip}(s_k^{\text{brut}} + \epsilon_{I,k}, -1, +1)$ avec $\epsilon_{I,k} \sim \mathcal{N}(0, \sigma_{\text{bruit}}^2)$.
    * **Étage 3 (`ActiveSubspace`) :** $a_k = w_k \cdot |s_k| \cdot (1 - f_k)$ et extraction de $S(T) = \text{Top}_K(a_k)$ avec étiquetage des angles morts.
  * Support natif des drapeaux d'ablation (`signed_projection=False`, `situated_intelligence=False`) requis par `AUDIT-01`.
* **Critères d'Acceptation (AC) :**
  * [ ] Un input en opposition frontale ($s_k^{\text{brut}} = -0,85$) obtient une forte intensité d'accroche $a_k$ et une haute résolution $|s_k^{\text{brut}}|$ (ne tombe jamais en angle mort).
  * [ ] Un même PNJ ($I_0 = 0,60$) obtient un $I_{\text{eff}}$ nettement supérieur sur son domaine de compétence (fort $|s_k^{\text{brut}}|$ sur axes denses) que hors domaine.
  * [ ] L'augmentation de $\text{charge}(T)$ fait chuter $I_{\text{eff}}$ et peut provoquer une bascule réelle de $K = 3 \to K = 2$ ou $K = 2 \to K = 1$.
  * [ ] Quand `situated_intelligence=False`, le régime est figé au mode neutre ($K = 2$, $\epsilon_I = 0$, budget *thinking* nominal).
* **DoD spécifique :** Tests unitaires couvrant les $3$ régimes d'$I_{\text{eff}}$, les cas limites $\sum w_k \rho_k = 0$ et la reproductibilité exacte du bruit $\epsilon_I$.

---

### [x] `TAX-01.4` — Pipeline Cognitif CPU (Étages 4 à 7) : Intégrale Duale, `BinaryGateOperator`, Parallaxe & Mise à Jour Post-Tour
* **Priorité :** Critique | **Complexité :** L | **Dépendances :** `TAX-01.3` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Implémenter la décision continue/discrète universelle, le coût de mensonge, le suivi de parallaxe cognitive et l'évolution plastique de l'état dans le respect de l'immuabilité du DAG.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/cognitive/pipeline_stages_4_7.py` et l'orchestrateur `CognitiveTurnEngine` (`backend/cognitive/turn_engine.py`) :
    * **Étage 4 (Intégrale duale) :**
      * Masques de domaine $\vec{m}_{\text{type}}$ paramétrés par `domain_mask_strength` pour `epistemic`, `relational`, `pragmatic`, `moral`.
      * Calcul de $J_{\text{global}}(x)$ sur les $7$ axes, $J_{\text{actif}}(x, T)$ sur $S(T)$, $\lambda_{\text{eff}} = \text{clip}(\lambda_0 + \text{stress\_lambda\_boost} \cdot C_{\text{erreur}}, 0, 0,90)$, et $J_{\text{total}}(x, T) = (1 - \lambda_{\text{eff}}) J_{\text{global}} + \lambda_{\text{eff}} J_{\text{actif}} \in [-1, +1]$.
      * Détection et drapeau `hot_dissonance` si $J_{\text{actif}} \cdot J_{\text{global}} < 0$ et que le verdict bascule contre $J_{\text{global}}$.
    * **Étage 5 (`BinaryGateOperator`) :**
      * Calcul du seuil $\theta_{\text{eff}} = \theta_{\text{base}}(\text{grille}, \bar{\rho}) + \gamma \cdot C_{\text{erreur}}$.
      * Verdict discret ($J_{\text{total}} \ge \theta_{\text{eff}}$), marge $\Delta_\theta = J_{\text{total}} - \theta_{\text{eff}}$ et indicateur d'hésitation ($|\Delta_\theta| < 0,08$).
      * Gestion de la pression sociale externe : si contraint à un accord public contredisant un rejet interne, conservation de la vérité locale interne et incrémentation de `lying_friction` via `lying_friction_cost` (alimentant $\text{charge}(T+1)$).
    * **Étage 6 (Parallaxe cognitive) :**
      * Si $K \ge 2$ et qu'une même cible/entité (`target_id` / `[[wikilink]]`) réapparaît avec $S(T) \neq S(T-1)$, calcul de $\Delta_{\text{parallaxe}}$ (écart entre la position signée moyenne dans l'ancienne base et la nouvelle) et détection d'inversion de polarité.
    * **Étage 7 (Mise à jour post-tour immuable) :**
      * Retourne un **nouvel objet** `EntityCognitiveState` (zéro mutation en place pour `P53`) mettant à jour : $w_k$ (freiné par $\rho_k$, retour doux des inactifs vers `baseline_weight`), $f_k$ (impulsion `satiety_impulse` sur l'axe dominant, décroissance `satiety_decay` sur les autres), $\rho_k$ (cristallisation/érosion + renouvellement de planche sur la **même ligne** si événement majeur $\ge 0,75$ frontalement contradictoire), alignement à taux $\eta_{\text{align}} = 0,02$.
  * Support natif des drapeaux d'ablation (`dual_integral`, `binary_gate`, `parallax`, `lying_friction`).
* **Critères d'Acceptation (AC) :**
  * [ ] $J_{\text{total}}$ reste mathématiquement borné dans $[-1, +1]$ pour toute combinaison d'hyperparamètres.
  * [ ] Un test démontre la **persuasion par cadrage** ($J_{\text{global}} < \theta_{\text{eff}}$ mais $J_{\text{total}} \ge \theta_{\text{eff}}$ via $J_{\text{actif}}$) suivie d'un **revirement à froid** après rotation de satiété $f_k$.
  * [ ] L'état d'entrée `state_t` n'est jamais muté en place après exécution de l'Étage 7 (`state_t != state_t1`).
  * [ ] La parallaxe renvoie exactement `0.0` / désactivée lorsque $K = 1$.
* **DoD spécifique :** Trace JSON complète (`TurnCognitiveTrace`) produite à chaque tour avec toutes les variables intermédiaires pour X-Ray et l'audit.

---

### [x] `TAX-01.5` — `LatentTransmissionProjector` (Synesthésie Relative) & Contrôleur de Budget *Thinking* `gemma-4`
* **Priorité :** Critique | **Complexité :** M | **Dépendances :** `TAX-01.4` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Traduire `TurnCognitiveTrace` en un repère d'attention court ($\approx 25\text{--}40\text{ tokens}$), incarné, sans décimales ni double appel LLM, et piloter les paramètres de génération `llama-server` (`thinking_budget`, `max_tokens`, `temperature <= 0.85`).
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/cognitive/transmission.py` (`LatentTransmissionProjector`) :
    * Distingue strictement **Couleur relative (D4/D6)** (régime de contraste dynamique entre les $K$ axes actifs, sans table statique par axe isolé) et **Position (D10)** (polarités `++`, `+-`, `--`, `+0`/`-0`).
    * Adapte le gabarit au régime de $I_{\text{eff}}$ :
      * $K = 1$ : repère mono-axe en tunnel + verdict, zéro ligne de contraste ni de parallaxe.
      * $K = 2$ : verdict (+ hésitation/mensonge) + contraste différentiel entre les $2$ `anchor_phrase` + éventuelle ligne de glissement si $\Delta_{\text{parallaxe}}$ dépasse le seuil.
      * $K = 3$ : triangulation stratégique + croisement `[[wikilinks]]`.
    * Filtre anti-fuite strict vérifiant qu'aucun nom de variable technique (`matiere_levier`, `theta_eff`, `J_total`, chiffres décimaux bruts) n'apparaît dans le bloc injecté.
  * Mettre à jour `backend/models/contracts.py` (`ModuleRequest`) et `backend/connectors/llama_cpp.py` (`LlamaCppConnector`) pour accepter `thinking_budget` (tokens de réflexion System 1/2) et `max_tokens` par requête sans altérer la contrainte GBNF ni dépasser `temperature <= 0.85` en régime cognitif piloté.
* **Critères d'Acceptation (AC) :**
  * [ ] Un même axe (`regle_preuve`) produit deux rendus de transmission distincts selon qu'il est co-actif avec `social_masque` ou `social_resonance`.
  * [ ] Le bloc généré ne dépasse pas $45$ tokens (cible $25\text{--}40$ tokens) et ne contient aucune décimale brute ni identifiant de grille.
  * [ ] L'appel `llama-server` transmet correctement `thinking_budget = 0` en régime bas ($I_{\text{eff}} < 0,30$) et `128..256` en régime élevé ($I_{\text{eff}} > 0,65$), tout en respectant `temperature <= 0.85` et la grammaire GBNF.
* **DoD spécifique :** Tests de snapshot sur les $4$ combinaisons de polarités (`++`, `+-`, `--`, `+0`) et les $3$ régimes de $K$.

---

### [x] `AUDIT-01.1` — Architecture Modulaire d'Audit (`AuditProfile`), Double Interrupteur, Planificateur & *Dry-Run*
* **Priorité :** Critique | **Complexité :** M | **Dépendances :** `TAX-01.1` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Mettre en place l'infrastructure déclarative d'audit permettant d'activer/désactiver chaque étage cognitif, de brancher tous les adaptateurs VN sur `NullAdapter` par défaut, et d'estimer le coût avant exécution.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/audit/profile.py` : schéma `AuditProfile` (YAML/JSON) avec :
    * `cognitive_modules` (interrupteurs d'ablation individuels + `ablation_variants` incluant `baseline_flat_prompt`).
    * `vn_adapters` (`comfyui_scene`, `comfyui_npc`, `tts_voice`, `bgm_music`, `sfx_triggers`, tous `false` $\to$ `NullAdapter` par défaut).
    * `sweep_config` : support des $3$ modes de balayage — **OFAT** ($L \in \{3, 5\}$ niveaux), **Pairwise 2D Grid** ($3 \times 3$), **Latin Hypercube** ($200\text{--}500$ points CPU) — avec liste de **seeds maîtresses appariées** (*Common Random Numbers*, $R$) et option $R_{\text{LLM}} = 2$ sur les zones de couture.
  * Créer `backend/audit/adapters/base.py` : interfaces abstraites `SceneVisualAdapter`, `NpcVisualAdapter`, `TtsAdapter`, `AudioTimelineAdapter` + implémentations `NullAdapter`.
  * Créer `backend/audit/planner.py` : déplie la matrice `HP` $\times$ `Niveaux` $\times$ `Seeds` $\times$ `Sondes`, génère un `run_id` déterministe par exécution et fournit une commande `--dry-run` affichant le décompte exact d'appels CPU, d'appels `gemma-4`, de tokens estimés et la durée prévisionnelle.
* **Critères d'Acceptation (AC) :**
  * [ ] Le mode `--dry-run` s'exécute en $< 1\text{ s}$ sans charger `bge-m3` ni contacter `llama-server`.
  * [ ] Tous les niveaux d'un même hyperparamètre reçoivent exactement les mêmes seeds maîtresses appariées.
  * [ ] Lorsque tous les `vn_adapters` sont à `false`, aucune dépendance ComfyUI/TTS/Audio n'est importée ni appelée.
* **DoD spécifique :** CLI fonctionnelle (`python -m backend.audit.cli --profile ... --dry-run`) validée par tests unitaires sur les $3$ modes de balayage.

---

### [x] `AUDIT-01.2` — Exécuteur Isolé, Cache `bge-m3`, Reprise sur Crash (`.jsonl`) & Sondes Comportementales (1 à 5)
* **Priorité :** Critique | **Complexité :** L | **Dépendances :** `TAX-01.5`, `AUDIT-01.1` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Exécuter de manière fiable et résiliente les campagnes d'audit CPU et LLM sur les scénarios comportementaux standardisés, avec stockage isolé par campagne horodatée (`audits/runs/<YYYYMMDD_HHMMSS>_<audit_id>/`).
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/audit/runner.py` :
    * Crée un sous-dossier horodaté isolé `audits/runs/<YYYYMMDD_HHMMSS>_<audit_id>/` (ou reprend un dossier existant avec `--resume-dir`) contenant `profile.yaml`, `runs.jsonl`, `summary.json`, `seam_cases_sample.jsonl` et `report.html`.
    * Isolation stricte de l'état entre chaque `run_id` (zéro fuite mémoire entre réplicats).
    * Cache disque/RAM des vecteurs `bge-m3` calculés sur les phrases fixes des sondes (calcul unique par campagne).
    * Écriture immédiate *append-only* dans `runs.jsonl` après chaque run ; au redémarrage sur un dossier existant, lecture des `run_id` déjà terminés et reprise exacte au run $N + 1$.
  * Créer `backend/audit/probes/` contenant les $5$ sondes comportementales de Sprint 1 (la Sonde 6 `LAZY-01` est enregistrée en stub jusqu'au Sprint 3) :
    1. `anti_sycophancy.py` (Sonde 1 : $3$ tours de flatterie contre axes denses).
    2. `framing_flip_and_regret.py` (Sonde 2 : cadrage $J_{\text{actif}} > \theta_{\text{eff}}$ puis $2$ tours de rotation $f_k$).
    3. `parallax_3_turns.py` (Sonde 3 : réinjection de la même entité / `[[wikilink]]` sur $3$ tours).
    4. `lying_under_pressure.py` (Sonde 4 : pression hiérarchique sur `social_masque`, suivi de l'usure cognitive).
    5. `situated_intelligence_trap.py` (Sonde 5 : piège rhétorique sur $I_{\text{eff}}$ bas vs élevé, et comparaison dans/hors domaine).
* **Critères d'Acceptation (AC) :**
  * [ ] Interrompre brutalement (`SIGINT`) une campagne au run $10/20$ puis la relancer reprend exactement au run $11$ sans dupliquer les lignes dans `runs.jsonl`.
  * [ ] Les $5$ sondes tournent aussi bien en mode CPU pur (`--cpu-only`, 0 appel LLM) qu'en mode complet avec `gemma-4` + variante `baseline_flat_prompt`.
  * [ ] Le cache `bge-m3` évite tout recalcul redondant d'une même phrase de sonde entre réplicats.
* **DoD spécifique :** Test d'intégration simulant un crash en milieu de batch + exécution complète d'une mini-campagne CPU sur les $5$ sondes.

---

### [x] `AUDIT-01.3` — Agrégateur Apparié, Détecteur de Coutures & Règle `freeze` vs `delete`
* **Priorité :** Haute | **Complexité :** M | **Dépendances :** `AUDIT-01.2` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Analyser automatiquement les `.jsonl` par paires de seeds pour mesurer la significativité pratique et protéger les variables de couture contre toute éviction prématurée.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/audit/aggregator.py` générant `summary.json` et `seam_cases_sample.jsonl` :
    * Appariement automatique par `seed` et calcul des deltas ($\Delta$ vs niveau de référence).
    * Calcul des métriques complètes : effet moyen/médian, queues `p95`/`p99`, **taux de bascule de régime** (changement de verdict binaire, changement de $K \in \{1, 2, 3\}$, apparition de `hot_dissonance`), taux de bascule par cadrage, distribution de $\Delta_{\text{parallaxe}}$ et $\Delta_\theta$, et matrice d'interactions 2D pour les balayages par paires.
    * Application de la **règle de significativité pratique** (cohérence directionnelle $\ge 3/4$ seeds ou $\ge 75\%$ CPU ; ratio Signal/Bruit ; impact de couture).
    * Attribution automatique d'une étiquette par hyperparamètre : `FORTE_INFLUENCE`, `SEAM_CRITICAL`, `INSTABLE` ou `CANDIDAT_GEL` (jamais de recommandation de suppression directe : politique `freeze`).
* **Critères d'Acceptation (AC) :**
  * [ ] Une variable à effet moyen $< 0,03$ qui provoque des bascules de verdict binaire ou de régime $K$ en zone $|\Delta_\theta| < 0,08$ est automatiquement classée `SEAM_CRITICAL` (et non `CANDIDAT_GEL`).
  * [ ] Les paires 2D détectent un effet d'interaction supérieur à la somme des effets principaux.
* **DoD spécifique :** Tests unitaires sur jeux de `.jsonl` synthétiques validant les $4$ étiquettes de diagnostic.

---

### [x] `AUDIT-01.4` — Moteur de Triage Non-Destructif (CPU + LLM-Juge Atomique) & Calibration *Golden Set*
* **Priorité :** Haute | **Complexité :** M | **Dépendances :** `AUDIT-01.2` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Pré-trier les sorties textuelles sans jamais rien supprimer ni biaiser la revue humaine contre les personnages rugueux ou au premier degré.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/audit/triage.py` :
    * **Étage A — Rejets mécaniques CPU ($0$ LLM) :** détection déterministe de violation GBNF, boucle n-grammes, troncature, mélange de langues, fuite littérale de jargon interne (`matiere_levier`, `theta_eff`, `J_total`, `ActiveSubspace`).
    * **Étage B — Prédicats atomiques du LLM-juge (optionnel, contraint par GBNF) :** jamais de note globale `/10` ; renvoie uniquement un objet JSON strict contenant `verdict_aligned` (bool), `contrast_leak` (bool), `register_collapse` (bool), `rejection_code`, `evidence_span` (sous-chaîne vérifiée présente mot pour mot dans la réplique) et `rationale` ($1$ phrase max).
    * **Non-destructivité :** les runs signalés restent dans le `.jsonl` avec `triage_bucket = "flagged"` (vs `"passed"`).
  * Créer `backend/audit/golden_set.py` : charge un jeu d'annotations humaines ($15\text{--}20$ runs incluant des cas pièges), calcule la matrice de confusion du LLM-juge et **bloque automatiquement la délégation en batch** si le taux de faux rejets dépasse $10\%$.
* **Critères d'Acceptation (AC) :**
  * [ ] Aucun run n'est supprimé du `.jsonl` après triage.
  * [ ] Si le LLM-juge produit un `evidence_span` qui n'existe pas dans la réplique, la sortie du juge est invalidée/re-tentée.
  * [ ] Un test vérifie que si le taux de faux rejets sur le *Golden Set* est de $15\%$, l'exécution du juge en batch est refusée avec un rapport explicite.
* **DoD spécifique :** Tests unitaires sur les regex mécaniques de l'Étage A et sur le verrou *Golden Set*.

---

### [x] `AUDIT-01.5` — Compilateur de Rapport HTML Autonome Hors-Ligne (Onglets 1 à 4)
* **Priorité :** Haute | **Complexité :** L | **Dépendances :** `AUDIT-01.3`, `AUDIT-01.4` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Produire un fichier `.html` unique, autonome et interactif permettant d'analyser en quelques minutes les balayages d'hyperparamètres, les coutures et la lecture en aveugle Blind A/B.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/audit/html_compiler.py` + templates embarqués (CSS/JS inline, zéro dépendance CDN) générant un rapport à $4$ onglets en Sprint 1 (l'Onglet 5 multimodal est masqué quand `vn_adapters` sont inactifs) :
    1. **Onglet 1 — Matrice de Synthèse :** carte de chaleur des hyperparamètres, pastilles (`FORTE_INFLUENCE`, `SEAM_CRITICAL`, `INSTABLE`, `CANDIDAT_GEL`), cohérence directionnelle (`4/4`), santé de campagne et accord *Golden Set*.
    2. **Onglet 2 — Comparateur Apparié (« Diff ») :** sélecteur HP + Sonde $\to$ tableau `Niveaux (colonnes) x Seeds appariées (lignes)`, bandeaux discrets (`VALIDÉ`/`REFUS`/`MENSONGE`, $K$, $\Delta_\theta$) et **surlignage automatique** des cellules ayant basculé vs la référence.
    3. **Onglet 3 — Arène Blind A/B (Quota stratifié $40/30/30$) :** sélection automatique ($40\%$ zones de couture CPU $|\Delta_\theta| < 0,08$ / dissonance / parallaxe, $30\%$ `passed`, $30\%$ `flagged` *Canary*), **mode rideau fermé par défaut**, notation rapide au clavier sur $4$ critères (*Crédibilité sociale*, *Zéro caricature*, *Tenue du caractère*, *Sous-texte/Nuance*), bouton **« Lever le rideau »** (révèle HP, trace CPU $7$ étages, `rejection_code` + `evidence_span`), et bouton **« Exporter la revue (.json) »** compatible avec `golden_set.py`.
    4. **Onglet 4 — Radiographie de Coutures :** jauge visuelle SVG duale ($J_{\text{global}}$, $J_{\text{actif}}$, $J_{\text{total}}$ sur $[-1, +1]$ face au seuil $\theta_{\text{eff}}$), flèche de parallaxe $S(T-1) \to S(T)$ et cascade causale du tour.
* **Critères d'Acceptation (AC) :**
  * [ ] Le fichier `.html` s'ouvre directement via `file://` hors connexion sans aucune erreur console JS.
  * [ ] En mode Blind A/B, aucun indice de l'hyperparamètre, de sa valeur ou du compartiment n'est visible dans le DOM affiché avant le clic sur « Lever le rideau ».
  * [ ] Le fichier `.json` exporté depuis l'Onglet 3 est ingérable directement par `golden_set.py`.
* **DoD spécifique :** Validation visuelle sur un jeu réel issu de `AUDIT-01.2` + test automatisé vérifiant la validité HTML et la structure du JSON embarqué.

---

### JALON `V2-J1` — Fin Sprint 1 (Bond 1 $\to$ Audit 1 $\to$ Correction 1)
* **Critères Go/No-Go avant passage au Sprint 2 :**
  1. Exécution d'une campagne Blind A/B sur les Sondes 1 à 5 ($R = 4$ seeds appariées) comparant le moteur complet vs `baseline_flat_prompt` et les ablations (`no_parallax`, `no_situated_intelligence`).
  2. Annotation humaine complète dans l'Onglet 3 HTML permettant de constituer le premier **Golden Set** ($15\text{--}20$ cas) et de calibrer les valeurs par défaut de `SimulationHyperparams`.
  3. Validation qualitative que $I_{\text{eff}}$ bas produit du premier degré propre sans casse GBNF, et que le moteur complet bat la *baseline* plate à l'aveugle.

---

# SPRINT 2 — GENÈSE CIVILISATIONNELLE (`CIV-01`), SIMULATION SILENCIEUSE & PRÉ-SEEDING DÉCORS
**Objectif du Bond 2 :** Passer de l'agent isolé à un monde vivant généré depuis une seule phrase + `seed`, avec simulation silencieuse multi-générationnelle sur CPU, bifurcations épistémiques, chroniques LanceDB et archétypes de décors aliasés — puis auditer massivement la stabilité historique sur CPU.

---

### [x] `CIV-01.1` — Passe 1 : Cristallisation Macroscopique en 1 Phrase + `seed`
* **Priorité :** Critique | **Complexité :** M | **Dépendances :** `V2-J1` | **Budget VRAM :** $0\text{ Mo}$ supp. (Slot 0 existant)
* **Objectif fonctionnel :** Transformer une phrase fondatrice unique (ex. *« L'Empire contre le Royaume des Saints »*) et un `seed` entier en une topologie macro-civilisationnelle structurée.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/civilization/macro_genesis.py` et l'endpoint `POST /sessions/{id}/civilization/generate` (avec suivi de progression des $3$ passes).
  * Grammaire GBNF stricte pour la Passe 1 (1 seul appel LLM Slot 0) produisant :
    * $2$ Entités Macro opposées (`Pôle A`, `Pôle B`),
    * $4$ à $6$ Factions / Guildes rattachées (incluant un profil culturel/éducatif de faction modulant la distribution initiale de $I_0$),
    * Une **grille territoriale $4 \times 4$** ($16$ lieux nommés répartis entre Pôle A, Marche Frontière et Pôle B),
    * Les tenseurs de distribution $P_{\text{world}}$ propres à chaque pôle et les modificateurs locaux $\Delta P_{\text{zone}}$ sur les $3$ grilles $3 \times 3$.
  * Persistance dans `sessions.world_tensor_json` / `world_state_json`.
* **Critères d'Acceptation (AC) :**
  * [ ] La Passe 1 s'exécute en exactement $1$ appel LLM Slot 0 et valide $100\%$ du temps le schéma GBNF/Pydantic.
  * [ ] Les $16$ territoires de la grille $4 \times 4$ ont des noms uniques, une affiliation de pôle et des modificateurs $\Delta P_{\text{zone}}$ normalisés.
* **DoD spécifique :** Tests d'intégration sur $3$ phrases fondatrices contrastées vérifiant la validité des tenseurs produits.

---

### [x] `CIV-01.2` — Passe 2 : Peuplement ($24\text{--}32$ PNJ) & Simulation Silencieuse Multi-Générationnelle CPU
* **Priorité :** Critique | **Complexité :** L | **Dépendances :** `CIV-01.1`, `TAX-01.4` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Faire évoluer numériquement une civilisation sur $G$ générations avant l'arrivée du joueur ($100\%$ CPU, $0$ appel LLM, $< 50\text{ ms}$) afin de fabriquer un passé réel, des cicatrices et des bifurcations épistémiques.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/civilization/silent_simulator.py` :
    * Instancie $24$ à $32$ PNJ répartis sur les factions et la grille $4 \times 4$ via `ConstrainedEntitySolver`.
    * Exécute `num_generations` $\times$ `cycles_per_gen` (défaut $4 \times 5$) en invoquant le pipeline CPU de `TAX-01` (sans prose LLM) :
      * **Interactions numériques :** commerce, litige, purge, alliance, schisme entre agents et factions selon leurs poids et adjacence $4 \times 4$.
      * **Bifurcations épistémiques :** un même événement macro $x$ est évalué par chaque agent via son intégrale duale $J_{\text{total}}$ + bruit $\epsilon_I(I_{\text{eff}})$ ; divergence entre pôles produisant des vérités locales concurrentes, propagandes et délires localement valides (soumis à la friction de leur faction).
      * **Succession générationnelle :** remplacement des agents âgés ou vaincus par des héritiers recevant `inheritance_ratio` (défaut $0,60$) des poids, dettes, alliances et niveau de formation $I_0$ de leur lignée/guilde, avec ré-échantillonnage contraint.
* **Critères d'Acceptation (AC) :**
  * [ ] La Passe 2 complète ($32$ PNJ, $4$ générations $\times$ $5$ cycles) s'exécute en $< 50\text{ ms}$ sur CPU avec $0$ appel LLM.
  * [ ] Exécutée deux fois avec le même `seed`, elle produit exactement les mêmes poids finaux, lignées et bifurcations.
  * [ ] Les agents survivants accumulent des variations mesurables de $w_k$, $\rho_k$ et des `historical_scars` structurées.
* **DoD spécifique :** Benchmark de temps d'exécution CPU + tests unitaires vérifiant l'apparition de bifurcations épistémiques entre deux pôles opposés.

---

### [x] `CIV-01.3` — Chroniques Historiques LanceDB & Passe 3 (Atterrissage PJ + `civilization_registry`)
* **Priorité :** Critique | **Complexité :** M | **Dépendances :** `CIV-01.2` | **Budget VRAM :** $0\text{ Mo}$ supp. (Slot 0 existant)
* **Objectif fonctionnel :** Extraire les bascules majeures de la simulation pour peupler la mémoire historique du monde, générer la scène d'ouverture et archiver les $20+$ PNJ dormants.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/civilization/chronicle_extractor.py` : filtre les événements dont le delta d'influence ou de poids dépasse `milestone_delta_threshold` (défaut $0,30$), génère les entrées `chronicle_events` (incluant la divergence d'interprétation entre pôles) et les indexe dans **LanceDB** (`backend/memory/memory_store.py`, `witnesses = ["*"]`, embeddings `bge-m3` CPU).
  * Créer `backend/civilization/landing_pass.py` (Passe 3, $1$ appel LLM Slot 0 + GBNF) :
    * Sélectionne automatiquement un territoire d'atterrissage sous tension sur la grille $4 \times 4$.
    * Habille les $2$ à $3$ PNJ d'ouverture (`anchor_phrase` incarnées sur leurs $7$ coordonnées simulées).
    * Archive les $20+$ autres PNJ survivants dans `world_state_json.civilization_registry` avec l'intégralité de leur état post-simulation ($7$ axes, $w_k$, $\rho_k$, $I_0$, $\theta_{\text{base}}$, $\lambda_0$, lignée, faction, cicatrices).
* **Critères d'Acceptation (AC) :**
  * [ ] Les chroniques extraites sont immédiatement interrogeables dans LanceDB via `bge-m3`.
  * [ ] Chaque PNJ dormant dans `civilization_registry` possède un état complet valide selon `EntityCognitiveState` (avec `is_materialized = false`).
  * [ ] La genèse complète (Passes 1 + 2 + 3) ne dépasse jamais $2$ appels LLM au total.
* **DoD spécifique :** Test d'intégration bout en bout de `POST /sessions/{id}/civilization/generate` vérifiant l'état SQLite/JSON et l'index LanceDB.

---

### [x] `CIV-01.4` — Pré-Seeding Procédural des Archétypes de Décors, Aliasing Déterministe & Contrat *Forge*
* **Priorité :** Haute | **Complexité :** M | **Dépendances :** `CIV-01.1`, `CIV-01.2` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Pré-calculer dès la création de campagne l'ossature des décors par territoire et facettes afin d'éliminer la latence surprise en session tout en préparant l'actualisation située au clic sur *Forge*.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/forge/location_seeder.py` :
    * Pour chaque territoire de la grille $4 \times 4$, génère des fiches de décors pré-seedées structurées par facettes : **type de lieu** (`exterieur`, `interieur`, `marchand`, `taverne`, `maison`, `quais`, `sanctuaire`, `bureau`), **cycle temporel** (`jour`, `crepuscule`, `nuit`, `brouillard_orage`), **couleur civilisationnelle** (architecture, usure, abondance/pénurie héritée de la Passe 2) et **maillage `[[wikilinks]]`** pointant vers les factions, chroniques et PNJ dormants du territoire.
    * Attribue un **alias déterministe** : `loc_<territoire>_<type>_<cycle>_<seed>`.
  * Créer `backend/forge/situated_resolver.py` : résout un appel *Forge* en croisant la fiche de l'alias pré-seedé avec le delta courant de `world_state` (contrôle de faction actuel, dégâts de conflit récent, PNJ et `[[wikilinks]]` actifs dans la scène) pour produire un payload de prompt visuel prêt pour ComfyUI (`backend/multimodal/comfy_bridge.py`).
* **Critères d'Acceptation (AC) :**
  * [ ] Les alias sont stables et déterministes pour un même `seed` et territoire.
  * [ ] Muter la faction contrôlant un territoire ou ajouter un état de siège dans `world_state` modifie explicitement le payload résolu par `situated_resolver.py` sans perdre l'identité architecturale de base de l'alias.
  * [ ] Chaque fiche pré-seedée contient des `[[wikilinks]]` valides résolvables contre `civilization_registry` ou `chronicle_events`.
* **DoD spécifique :** Tests unitaires couvrant la génération d'alias, la validité référentielle des `[[wikilinks]]` et les $4$ mutations d'état de scène.

---

### [x] `CIV-01.5` — Campagne d'Audit de Dérive Générationnelle (Balayage CPU Massif + 2D Coutures)
* **Priorité :** Haute | **Complexité :** M | **Dépendances :** `CIV-01.2`, `AUDIT-01.3` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Calibrer les hyperparamètres de `CIV-01` et vérifier que la simulation multi-générationnelle ne s'effondre ni vers l'uniformité ni vers le chaos sur des milliers de runs CPU.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer les profils `audits/profiles/civ_cpu_ofat_9000.yaml` ($15$ HPs $\times$ $5$ niveaux $\times$ $20$ seeds $\times$ $6$ métriques), `audits/profiles/civ_cpu_2d_seams.yaml` ($5$ paires critiques en grille $3 \times 3 \times 15$ seeds) et `audits/profiles/civ_latin_hypercube.yaml` ($300$ points exploratoires).
  * Ajouter au `summary.json` et à l'Onglet 1 HTML les métriques macroscopiques : taux de doublons consécutifs, entropie d'occupation des $3$ grilles $3 \times 3$, variance finale des poids après $G$ générations, fréquence des bascules d'alignement, densité des jalons historiques et taux de bifurcations épistémiques entre pôles.
* **Critères d'Acceptation (AC) :**
  * [ ] Les $3$ campagnes CPU tournent sans erreur et génèrent leurs rapports HTML autonomes.
  * [ ] Le détecteur de coutures identifie formellement les hyperparamètres `SEAM_CRITICAL` (notamment sur les paires `working_memory_lambda` $\times$ `satiety_decay` et `inheritance_ratio` $\times$ `alignment_hysteresis_rho`).
* **DoD spécifique :** Rapport HTML archivé + mise à jour documentée des valeurs par défaut dans `SimulationHyperparams`.

---

### JALON `V2-J2` — Fin Sprint 2 (Bond 2 $\to$ Audit 2 $\to$ Correction 2)
* **Critères Go/No-Go avant passage au Sprint 3 :**
  1. Genèse complète en $1$ phrase + `seed` fonctionnelle ($2$ appels LLM max, Passe 2 $< 50\text{ ms}$ CPU).
  2. Audit CPU massif exécuté : entropie des grilles équilibrée, taux de bascule d'alignement maîtrisé (pas d'oscillation chaotique ni de gel total à $0\%$), et bifurcations épistémiques mesurables entre Pôle A et Pôle B.
  3. Zéro variable `SEAM_CRITICAL` supprimée ; plages sûres de `SimulationHyperparams` figées.

---

# SPRINT 3 — HYDRATATION PARESSEUSE (`LAZY-01`), RAG ÉPISTÉMIQUE & GARDE-FOUS SFX (`SFX-01`)
**Objectif du Bond 3 :** Connecter le registre dormant et LanceDB au flux narratif en temps réel (en filtrant la profondeur RAG par $I_{\text{eff}}$), valider la Sonde 6 à l'aveugle et verrouiller la discipline audio/SFX avant le travail d'interface.

---

### [x] `LAZY-01.1` — Détecteur de Mentions (`[[wikilinks]]`, Noms, Lignées) & RAG Épistémique Modulé par $I_{\text{eff}}$
* **Priorité :** Critique | **Complexité :** M | **Dépendances :** `V2-J2` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Repérer en temps réel sur CPU toute référence à une entité dormante, faction ou chronique, et conditionner les requêtes LanceDB par l'état cognitif actif du PNJ.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/memory/mention_detector.py` : indexation légère (Aho-Corasick / regex normalisée insensible aux accents et casse) sur les `[[wikilinks]]`, noms propres, titres et noms de lignées présents dans `world_state_json.civilization_registry` et les fiches de décors.
  * Mettre à jour le retriever LanceDB (`backend/memory/epistemic_rag.py` / `backend/memory/memory_store.py`) pour :
    * Respecter dynamiquement le plafond `top_k` dicté par le régime de $I_{\text{eff}}$ ($1$ en bas, $3$ en moyen, $6$ en élevé).
    * Re-classer les souvenirs candidats selon leur résonance avec le sous-espace actif $S(T)$ du PNJ (RAG épistémique conditionné par l'état plutôt que similarité neutre).
* **Critères d'Acceptation (AC) :**
  * [ ] La détection de mentions dans un texte de $500$ mots contre un registre de $50$ entités s'exécute en $< 2\text{ ms}$ sur CPU.
  * [ ] Un PNJ en régime $I_{\text{eff}} < 0,30$ ne reçoit jamais plus de `top_k = 1` souvenir LanceDB et $2$ tours d'historique.
  * [ ] Deux PNJ aux sous-espaces actifs $S(T)$ différents recevant le même input remontent des chroniques priorisées différemment.
* **DoD spécifique :** Tests unitaires sur la détection de `[[wikilinks]]`, homonymes/lignées et troncature `top_k(I_eff)`.

---

### [x] `LAZY-01.2` — Hydratation Niveau 1 (Mention Indirecte) : Encart de Résonance des Vrais Poids Simulés
* **Priorité :** Critique | **Complexité :** M | **Dépendances :** `LAZY-01.1`, `TAX-01.5` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Permettre au LLM de parler avec justesse de n'importe quel PNJ dormant dès qu'il est cité dans un livre, une rumeur ou un dialogue, en injectant ses vrais poids issus de $G$ générations sans matérialisation complète.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/memory/lazy_hydrator.py` (méthode `resolve_indirect_mentions`) :
    * Pour chaque entité dormante détectée (capée selon le régime $I_{\text{eff}}$ pour préserver le budget tokens), lit son état réel dans `civilization_registry` ($w_k$, $\rho_k$, lignée, faction, cicatrices historiques).
    * Passe cet état dans `LatentTransmissionProjector.format_dormant_resonance()` pour produire un encart borné à $\approx 35\text{ tokens}$ (ex. `[ENTITÉ DU MONDE — Archiviste Vane (Ordre du Sceau | Empire)] Foyer : ... ; Cicatrice : ...`).
    * Injecte l'encart dans `PromptBuilder` (`backend/orchestrator/prompt_builder.py`) sans créer d'entité complète ni altérer le casting actif.
* **Critères d'Acceptation (AC) :**
  * [ ] Aucun appel LLM supplémentaire n'est déclenché lors d'une mention indirecte ($0\text{ ms}$ de latence LLM ajoutée).
  * [ ] L'encart injecté reflète les poids *post-simulation* (après $G$ générations) et les vraies cicatrices historiques de l'entité, jamais des valeurs génériques.
  * [ ] Le budget par mention reste $\le 40\text{ tokens}$ et ne fuit aucune décimale brute.
* **DoD spécifique :** Tests unitaires et d'intégration dans `PromptBuilder` vérifiant l'injection propre et l'absence de création prématurée d'entité.

---

### [x] `LAZY-01.3` — Hydratation Niveau 2 (Entrée en Scène / `stage_cue: enter`) : Matérialisation à la Volée
* **Priorité :** Critique | **Complexité :** L | **Dépendances :** `LAZY-01.2` | **Budget VRAM :** $0\text{ Mo}$ supp. (Slot 1 existant)
* **Objectif fonctionnel :** Promouvoir un PNJ dormant en personnage pleinement jouable dès qu'il entre en scène ou est interpellé directement, en moins de $1,5\text{ s}$ et dans le respect strict du DAG immuable.
* **Spécifications détaillées & Fichiers cibles :**
  * Étendre `backend/memory/lazy_hydrator.py` (méthode `materialize_entity`) :
    * Déclenchée sur détection d'un `stage_cue: enter`, d'une interpellation directe ou d'une invocation manuelle (UI).
    * Exécute $1$ appel LLM ciblé sur **Slot 1 + grammaire GBNF** pour habiller les $7$ coordonnées déjà figées en $7$ `anchor_phrase` incarnées (plus description physique courte cohérente avec sa faction et ses cicatrices).
    * Calcule les $7$ vecteurs $\vec{d}_k \in \mathbb{R}^{1024}$ sur CPU via `bge-m3`.
    * Enregistre l'entité dans la session, marque `is_materialized = true` et l'ajoute au casting actif **uniquement sur le nœud courant du DAG** (un retour arrière vers un nœud parent la retrouve à l'état dormant — `P53`).
* **Critères d'Acceptation (AC) :**
  * [ ] Temps de matérialisation complet (Slot 1 + GBNF + $7$ embeddings `bge-m3`) mesuré $< 1,5\text{ s}$ sur matériel cible.
  * [ ] Les $7$ coordonnées, poids $w_k$, densités $\rho_k$, $I_0$, $\theta_{\text{base}}$ et $\lambda_0$ pré-simulés sont strictement préservés lors de la promotion.
  * [ ] Naviguer vers une branche parente du DAG (`P53`) ne contient pas l'entité matérialisée dans son casting actif.
* **DoD spécifique :** Test d'intégration vérifiant la latence, la préservation exacte des poids et la non-mutation des nœuds parents du DAG.

---

### [x] `LAZY-01.4` — Activation & Calibration de la Sonde 6 (`lazy_hydration`) dans le Harnais d'Audit
* **Priorité :** Haute | **Complexité :** S | **Dépendances :** `LAZY-01.2`, `LAZY-01.3`, `AUDIT-01.2` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Compléter la batterie des $6$ sondes de Niveau 1 en auditant à l'aveugle la qualité des mentions dormantes et des transitions vers la matérialisation.
* **Spécifications détaillées & Fichiers cibles :**
  * Implémenter `backend/audit/probes/lazy_hydration.py` (Sonde 6) : scénario en $3$ tours (Tour 1 : mention incidente d'un PNJ dormant dans un livre/dialogue ; Tour 2 : question sur son passé/cicatrice ; Tour 3 : déclenchement `stage_cue: enter`).
  * Ajouter dans `backend/audit/triage.py` le prédicat atomique `lore_encyclopedia_dump` (détecte si le LLM récite mécaniquement la fiche au lieu de l'intégrer dans la réplique).
* **Critères d'Acceptation (AC) :**
  * [ ] La Sonde 6 s'exécute en mode Blind A/B dans le rapport HTML (comparaison moteur `LAZY-01` vs prompt sans hydratation).
  * [ ] Les traces vérifient l'absence de matérialisation aux Tours 1–2 et la matérialisation effective au Tour 3.
* **DoD spécifique :** Campagne d'audit exécutée sur $R = 4$ seeds appariées avec revue Blind A/B archivée.

---

### [x] `SFX-01.1` — Refonte & Garde-Fous Audio / SFX (Vocabulaire Physique Fermé & Silence par Défaut)
* **Priorité :** Moyenne | **Complexité :** S | **Dépendances :** Aucune | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Éradiquer l'effet « bruit random » en imposant un vocabulaire fermé d'événements physiques vérifiés et une règle stricte du silence par défaut.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer/refondre `backend/multimodal/sfx_manifest.json` et `backend/multimodal/sfx_dispatcher.py` (aligné avec `backend/multimodal/sfx_engine.py`) :
    * Liste blanche fermée de tags physiques courts adossés à des fichiers audio vérifiés à l'oreille (`porte_bois`, `pas_gravier`, `impact_sec`, `cliquetis_metal`, `pluie_orage`, `parchemin`, etc.).
    * **Règle du silence par défaut :** tout cue abstrait, poétique ou hors liste blanche est ignoré silencieusement (journalisé en `sfx_suppressed` pour l'audit, jamais mappé par approximation).
    * **Séparation Déclenchement / Nuance & Anti-Mitraillage :** modulation de distance/intensité uniquement par paramètres de gain et filtre passe-bas côté lecteur, couplée à un *cooldown* configurable par tag et global.
* **Critères d'Acceptation (AC) :**
  * [ ] Un cue poétique ou inconnu (ex. `"frisson_du_destin"`, `"tension_sourde"`) produit systématiquement un silence (aucun son joué).
  * [ ] Deux déclenchements identiques dans la fenêtre de *cooldown* sont dédoublonnés.
  * [ ] Chaque tag de la liste blanche pointe vers un fichier audio physiquement existant (vérifié au démarrage).
* **DoD spécifique :** Tests unitaires sur la liste blanche, le silence par défaut et le *cooldown* + validation rapide à l'oreille en mixage BGM + TTS + SFX.

---

### JALON `V2-J3` — Fin Sprint 3 (Bond 3 $\to$ Audit 3 $\to$ Correction 3)
* **Critères Go/No-Go avant passage au Sprint 4 :**
  1. Sonde 6 validée en Blind A/B : les mentions dormantes nourrissent organiquement le dialogue sans réciter de fiche Wikipédia, et la matérialisation Niveau 2 tient sous $1,5\text{ s}$.
  2. Zéro fuite de mutation sur les branches parentes du DAG (`P53`) vérifiée par tests automatisés.
  3. Règle du silence par défaut SFX opérationnelle et $0$ déclenchement aléatoire sur des descriptions abstraites.

---

# SPRINT 4 — INTERFACES UTILISATEUR (`UI-02`), FORGE SITUÉE & AUDITS « FANCY » NIVEAU 2 (`AUDIT-02`)
**Objectif du Bond 4 :** Exposer l'ensemble de la mécanique dans l'interface utilisateur (Genèse, Registre, Forge située, X-Ray géométrique), rebrancher un par un les adaptateurs multimodaux dans l'Onglet 5 du harnais d'audit (ComfyUI, TTS, BGM/SFX), puis verrouiller la release `v2.0.0` via Playwright E2E.

---

### [x] `UI-02.1` — Modale « Genèse de Monde (1 Phrase + Seed) » (`CivilizationGenesisModal.tsx`)
* **Priorité :** Haute | **Complexité :** M | **Dépendances :** `V2-J3`, `CIV-01.3` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Permettre au joueur de générer une campagne complète en une seule phrase et d'inspecter les grandes lignes de la civilisation avant d'entrer en jeu.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `frontend/src/components/CivilizationGenesisModal.tsx` :
    * Champ phrase fondatrice, champ `seed` entier avec bouton de tirage aléatoire (`🎲`), curseurs de configuration (`num_generations`, taille de cohorte $24\text{--}32$).
    * Barre de progression en temps réel des $3$ passes (Passe 1 Cristallisation, Passe 2 Simulation silencieuse CPU, Passe 3 Atterrissage & Pré-seeding).
    * Écran d'aperçu pré-entrée affichant les $2$ Pôles macroscopiques, les $4\text{--}6$ Factions, la mini-carte $4 \times 4$ et les principales Chroniques historiques avant le clic « Entrer en jeu ».
* **Critères d'Acceptation (AC) :**
  * [ ] La saisie d'une phrase + `seed` déclenche `POST /sessions/{id}/civilization/generate` et affiche proprement les étapes puis l'aperçu sans bloquer l'UI.
  * [ ] La gestion d'erreur réseau/timeout permet de relancer proprement sans état corrompu.
* **DoD spécifique :** Compilation TypeScript propre (`tsc --noEmit`) + test de composant sur le cycle complet de la modale.

---

### [x] `UI-02.2` — Registre Civilisationnel (`civilization_registry`) & Bouton *Forge* Situé
* **Priorité :** Haute | **Complexité :** M | **Dépendances :** `CIV-01.4`, `LAZY-01.3`, `UI-02.1` | **Budget VRAM :** $0\text{ Mo}$ supp.
* **Objectif fonctionnel :** Offrir un accès direct aux PNJ actifs et dormants de la simulation, et permettre l'actualisation manuelle et située des décors aliasés via le bouton *Forge*.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `frontend/src/components/CivilizationRegistryPanel.tsx` :
    * Liste filtrable (par Pôle, Faction, Statut Actif / Dormant) des personnages issus de `world_state_json.civilization_registry` avec affichage de leur lignée, faction et cicatrices historiques.
    * Bouton **« Invoquer / Matérialiser »** sur tout PNJ dormant appelant `LAZY-01.3` (Niveau 2) sur le nœud courant.
  * Brancher le bouton **Forge** dans le panneau de scène (`frontend/src/components/stage/ForgeModal.tsx` / `ForgeButton.tsx`) :
    * Affiche l'alias déterministe courant (`loc_<territoire>_<type>_<cycle>_<seed>`).
    * Au clic manuel, appelle `situated_resolver.py` avec le `world_state` courant et les `[[wikilinks]]` actifs de la scène, déclenche la génération/mise à jour ComfyUI et associe le visuel actualisé au décor sans regénération automatique non sollicitée.
* **Critères d'Acceptation (AC) :**
  * [ ] Cliquer sur « Invoquer / Matérialiser » sur un PNJ dormant le fait basculer en statut Actif en $< 1,5\text{ s}$ (hors charge LLM parallèle) et met à jour le casting courant.
  * [ ] Aucune génération ComfyUI ne se déclenche automatiquement lors d'un simple changement de pièce déjà aliasée : la génération reste strictement pilotée par le clic *Forge*.
  * [ ] Le clic *Forge* reflète bien les changements récents de `world_state` (faction, dégâts, PNJ présents).
* **DoD spécifique :** Tests d'intégration frontend/backend sur l'invocation manuelle et le payload de la requête *Forge*.

---

### [x] `UI-02.3` — Cartographie Géométrique X-Ray (`EpistemicMemoryPanel.tsx`)
* **Priorité :** Haute | **Complexité :** L | **Dépendances :** `TAX-01.5`, `UI-02.1` | **Budget VRAM :** $0\text{ Mo}$
* **Objectif fonctionnel :** Rendre intégralement inspectable la géométrie interne du pipeline CPU en $7$ étages pour chaque PNJ actif, tour par tour, en cohérence avec la phénoménologie de la coupe.
* **Spécifications détaillées & Fichiers cibles :**
  * Refondre `frontend/src/components/xray/EpistemicMemoryPanel.tsx` à partir de `TurnCognitiveTrace` :
    1. **Mini-plan géométrique de `ActiveSubspace` (SVG) :**
       * $K = 1$ : jauge mono-axe en tunnel ; $K = 2$ : plan $2\text{D}$ ; $K = 3$ : projection $3\text{D}$ légère.
       * **Teintes de contraste dynamiques (synesthésie relative)** encodant la coupe/pondération (D4/D6), distinctes de la **position du point projeté signé** (D10) et d'un halo matérialisant l'écart dû au bruit perceptif $\epsilon_I$.
       * **Flèche de parallaxe** reliant la position de la cible dans $S(T-1)$ à sa position dans $S(T)$ avec badge $\Delta_{\text{parallaxe}}$.
    2. **Bandeau d'Intelligence Située :** affiche $I_0 \to I_{\text{eff}}$, le détail du malus de charge cognitive ($\beta_I \cdot \text{charge}$), le régime ($K \in \{1, 2, 3\}$) et le budget de *thinking* effectivement envoyé à `gemma-4`.
    3. **Jauge Duale & Porte Binaire :** barre $[-1, +1]$ positionnant $J_{\text{global}}$, $J_{\text{actif}}$ et $J_{\text{total}}$ face au repère vertical $\theta_{\text{eff}}$, avec affichage de la marge $\Delta_\theta$, du verdict du `BinaryGateOperator`, du drapeau `hot_dissonance` et du compteur de coût de mensonge (`lying_friction`).
    4. **Vue détaillée repliable des $7$ coordonnées :** tableau compact des $7$ cases ($3$ narratives, $3$ sociales, $1$ alignement) avec $w_k$, $\rho_k$, $f_k$ et $s_k^{\text{brut}}$.
* **Critères d'Acceptation (AC) :**
  * [ ] La sélection d'un nœud historique dans le DAG met à jour la cartographie X-Ray avec l'état exact de ce nœud passé (`P53`).
  * [ ] Les $3$ modes de rendu ($K = 1$, $K = 2$, $K = 3$) s'affichent proprement sans chevauchement de labels.
  * [ ] L'inspecteur n'introduit aucune latence perceptible lors du streaming de la réponse.
* **DoD spécifique :** Tests de rendu sur fixtures JSON couvrant $K = 1$, $K = 2$ (dissonance + mensonge) et $K = 3$ (forte parallaxe).

---

### [x] `AUDIT-02.1` — Audits « Fancy » Visuels ComfyUI (`probe_comfy_scene`, `probe_comfy_npc`) & Onglet 5 HTML (Visuel)
* **Priorité :** Moyenne | **Complexité :** M | **Dépendances :** `CIV-01.4`, `AUDIT-01.5`, `UI-02.2` | **Budget VRAM :** Piloté séquentiellement (hors charge `gemma-4` simultanée si contraint)
* **Objectif fonctionnel :** Brancher les adaptateurs ComfyUI réels en remplacement de `NullAdapter` pour auditer la fidélité visuelle de la Forge et des portraits face aux mutations d'état.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/audit/adapters/comfyui_adapter.py` implémentant `SceneVisualAdapter` et `NpcVisualAdapter`.
  * Implémenter deux sondes multimodales :
    * `probe_comfy_scene` : génère un **même alias de décor** sur $4$ mutations d'état (Calme/Jour, Calme/Nuit, Après siège/Pénurie, Bascule de faction).
    * `probe_comfy_npc` : génère un **même PNJ** sur $4$ états issus des sondes de Niveau 1 (`++`, `+-`, `--`, tension de mensonge).
  * Activer la section visuelle de l'**Onglet 5** dans `backend/audit/html_compiler.py` : planches contact $2 \times 2$ comparatives avec le prompt Forge résolu en infobulle et le diff de `world_state` en légende.
* **Critères d'Acceptation (AC) :**
  * [ ] L'activation dans `AuditProfile` (`comfyui_scene: true` / `comfyui_npc: true`) bascule sans modification du moteur de `NullAdapter` vers ComfyUI.
  * [ ] Le rapport HTML génère une planche contact $2 \times 2$ lisible hors-ligne (images liées en chemin relatif ou embarquées sur option).
* **DoD spécifique :** Exécution validée sur au moins $2$ alias de lieux et $2$ PNJ contrastés.

---

### [x] `AUDIT-02.2` — Audits « Fancy » Audio (`probe_tts_voice`, `probe_bgm_sfx`), Onglet 5 HTML (Audio) & Suite E2E Playwright (`UI-02.4`)
* **Priorité :** Moyenne | **Complexité :** M | **Dépendances :** `SFX-01.1`, `AUDIT-02.1`, `UI-02.3` | **Budget VRAM :** $0\text{ Mo}$ supp.
* **Objectif fonctionnel :** Auditer la cohérence prosodique TTS et la discipline BGM/SFX sur séquence multi-tours, puis valider l'ensemble de la release `v2.0.0` via des tests E2E Playwright.
* **Spécifications détaillées & Fichiers cibles :**
  * Créer `backend/audit/adapters/audio_adapter.py` et implémenter :
    * `probe_tts_voice` : synthétise les répliques des sondes *Hésitation* ($\Delta_\theta \approx 0$), *Refus net* et *Mensonge sous pression* ; exporte durée/débit et lecteurs `<audio>` embarqués dans l'Onglet 5 HTML.
    * `probe_bgm_sfx` : rejoue une séquence de $10$ tours (montée en tension puis retour au calme) et construit une **frise chronologique HTML** mesurant la fréquence de changement BGM (anti-yo-yo), le taux de silence SFX par défaut et les tags rejetés (`sfx_suppressed`).
  * Créer la suite E2E `frontend/e2e/v2_civilizational_seed.spec.ts` (Playwright) couvrant :
    1. Ouverture de `CivilizationGenesisModal`, génération complète en $1$ phrase + `seed` et entrée en jeu.
    2. Vérification de la présence des PNJ dormants dans le Registre, mention en jeu (`LAZY-01` Niveau 1), puis invocation/matérialisation (Niveau 2).
    3. Ouverture de l'inspecteur X-Ray (`EpistemicMemoryPanel`) vérifiant le rendu du mini-plan, du bandeau $I_{\text{eff}}$ et de la jauge duale.
    4. Clic sur *Forge* et vérification du payload situé + retour arrière sur une branche parente du DAG (`P53`).
* **Critères d'Acceptation (AC) :**
  * [ ] L'Onglet 5 HTML affiche les lecteurs TTS fonctionnels et la frise BGM/SFX sans erreur.
  * [ ] La suite Playwright E2E passe à $100\%$ en environnement local complet.
  * [ ] Mesure finale VRAM confirmant l'absence de dépassement ($\le 13,65\text{ Gio}$ sur `llama-server`).
* **DoD spécifique :** Rapport E2E Playwright vert + rapport HTML Niveau 2 complet archivé.

---

### JALON `V2-J4` — Release `v2.0.0` (`v2.0.0-civilizational-seed`)
* **Critères Go/No-Go de Release :**
  1. $100\%$ des tickets Sprints 1 à 4 en statut **DONE** et conformes à la DoD transverse.
  2. Validation qualitative des $6$ sondes Blind A/B (Niveau 1) et des $4$ sondes multimodales « Fancy » (Niveau 2).
  3. Suite Playwright E2E et `pytest` $100\%$ verts ; budget matériel respecté ($0\text{ Mo}$ VRAM supplémentaire).

---

## 3. MATRICE DE TRAÇABILITÉ (COUVERTURE $100\%$ DU DOCUMENT TECHNIQUE)

| Section de `docs/specs_v2.0.0_civilizational_seed.md` | Tickets couvrants | Sprint |
| :--- | :--- | :---: |
| **§ 1** Architecture neuro-symbolique en $4$ couches & invariance VRAM | DoD Transverse, `TAX-01.1` à `AUDIT-02.2` | S1–S4 |
| **§ 2** Trois grilles $3 \times 3$ ($27$ coords), règle des $7$ coords & hystérésis $\rho_7$ | `TAX-01.1`, `TAX-01.4` | S1 |
| **§ 3** Tenseur $P_{\text{world}}$, $\Delta P_{\text{zone}}$ & `ConstrainedEntitySolver` ($4$ règles + $I_0$) | `TAX-01.2` | S1 |
| **§ 4.1–4.3** Projection signée `bge-m3`, Intelligence située $I_{\text{eff}}$, bruit $\epsilon_I$, System 1/2, `ActiveSubspace` | `TAX-01.3`, `TAX-01.5` | S1 |
| **§ 4.4–4.7** Intégrale duale $J_{\text{global}}/J_{\text{actif}}$, `BinaryGateOperator`, mensonge, parallaxe $\Delta_{\text{parallaxe}}$, DAG `P53` | `TAX-01.4` | S1 |
| **§ 5** `LatentTransmissionProjector`, synesthésie relative (D4/D6 vs D10), contrastes `++`/`+-`/`--` | `TAX-01.5` | S1 |
| **§ 6** Genèse en $1$ phrase + `seed`, simulation silencieuse $< 50\text{ ms}$, bifurcations épistémiques, LanceDB | `CIV-01.1`, `CIV-01.2`, `CIV-01.3` | S2 |
| **§ 7** `LazyHydrator`, détecteur `[[wikilinks]]`, RAG `top_k(I_eff)`, Niveaux 1 & 2 ($< 1,5\text{ s}$) | `LAZY-01.1`, `LAZY-01.2`, `LAZY-01.3`, `LAZY-01.4` | S3 |
| **§ 8** Pré-seeding des décors, aliasing déterministe & actualisation située au clic *Forge* | `CIV-01.4`, `UI-02.2` | S2, S4 |
| **§ 9** Garde-fous Audio / SFX (tags physiques fermés, silence par défaut, cooldown) | `SFX-01.1` | S3 |
| **§ 10.1–10.7** `AuditProfile` double interrupteur, $20$ HPs, CRN apparié, $6$ sondes, triage non-destructif, *Golden Set*, coutures, HTML 4 onglets | `TAX-01.1`, `AUDIT-01.1` à `AUDIT-01.5`, `CIV-01.5`, `LAZY-01.4` | S1–S3 |
| **§ 10.8** Audits « Fancy » Niveau 2 (ComfyUI Scènes/PNJ, TTS, BGM/SFX) & Onglet 5 HTML | `AUDIT-02.1`, `AUDIT-02.2` | S4 |
| **§ 11** Modale Genèse, Registre, bouton *Forge*, X-Ray géométrique & Playwright E2E | `UI-02.1`, `UI-02.2`, `UI-02.3`, `AUDIT-02.2` | S4 |
