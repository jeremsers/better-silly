# GATE REVIEW M8 — `v1.3.0-cognition`

*Architecture « Exocortex-Lite » : cloisonnement épistémique, projections colorées, filtrage hybride anti-overfitting
et défragmentation de lignée*

| Champ | Valeur |
| --- | --- |
| Date | 2026-11-16 |
| Socle | `v1.2.0-bgm` (8f53fd8) |
| Version livrée | `1.3.0-cognition` (`backend.__version__`, `frontend/package.json`) · `pyproject.toml` 1.3.0 |
| Document de sprint | `specs_v1.3.0_cognition.md` (archivé ici), fusionné dans `tech_specs/specs_v1.6.1.md` (§ 5.6, § 8.9, § 9.9) |
| Tickets | COG-01 · COG-02 · COG-03 : `[x] Terminé` |
| Résultat global | **pytest 168/168 · Vitest 83/83 · Playwright 11/11 (+1 spec sur moteurs réels) — 0 échec, 0 test ignoré** |
| Statut | **Livré, en attente de validation de gate.** Rien n'est commité ni tagué. |

Rapports associés : [TEST_REPORT.md](TEST_REPORT.md) (commandes, tableaux, sorties console complètes) ·
[SPRINT_RUNDOWN.md](SPRINT_RUNDOWN.md) (fichiers, invariants, dette technique).

---

## 1. Synthèse

| Invariant non négociable | Verdict | Preuve |
| --- | --- | --- |
| Découpage strict en 3 sprints séquentiels, gate pytest entre chaque | ✅ | Gate 1 : 138 réussis · Gate 2 : 153 · Gate 3 : 168 (§ 2) |
| Zéro friction à la création d'entité (Contrat 4 / `EntityEditorModal`) | ✅ | `EntityCreate` inchangé (seul `name` est requis, test dédié) ; `EntityEditorModal.tsx` non modifié |
| Budget VRAM = 0 Mo supplémentaire | ✅ | Processus backend (bge-m3, lexical, wikilinks, cosinus, défragmentation) : **0,0 Mio de VRAM dédiée sur tout l'essai réel** (§ 3.4) |
| Immuabilité absolue du DAG (P53) | ✅ | L'ancien souvenir n'est jamais réécrit ; `superseded_by_json` est filtré par la lignée ; une branche antérieure retrouve l'original intact (tests Cas A, deux branches, réimport) |

La validation sur moteurs réels a révélé **un défaut, corrigé**, que les moteurs simulés masquaient : gemma-4 désigne
parfois un personnage par son identifiant d'entité dans les `stage_cue` (§ 3.2).

## 2. Déroulé des trois sprints

| Sprint | Ticket | Suite dédiée | Gate (pytest complet) | Points saillants |
| --- | --- | --- | --- | --- |
| 1 | COG-01 — Cloisonnement épistémique & projections colorées | `test_cog01_epistemic_witnesses.py` : 12/12 (13 après le correctif réel) | **138 réussis**, 3 ignorés¹ | Contrat 3 + GBNF ; présence reconstruite depuis le Stage ; migration LanceDB transparente ; filtrage dur `active_witnesses` |
| 2 | COG-02 — Moteur hybride & anti-overfitting | `test_cog02_hybrid_rag_antioverfit.py` : 15/15 | **153 réussis**, 3 ignorés¹ | `graph_rag.py` ; Bloc 3 ∩ Bloc 4 = ∅ (double passe si le budget évince) ; cooldown P38 ; `nodes.rag_trace_json` (SQLite v4) |
| 3 | COG-03 — Défragmentation de lignée & X-Ray | `test_cog03_defragmenter_xray.py` : 11/11 | **164 réussis**, 3 ignorés¹ → 168/168 avec llama-server | `defragmenter.py` (Cas A, Cas B) ; onglet X-Ray « Mémoire » ; Vitest, Playwright, essais réels |

¹ Les 3 tests `test_real_*` exigent llama-server sur :8080. Ils ont été exécutés dans la campagne finale (168/168),
dont `test_real_gbnf_grammars_compile_and_constrain`, qui valide la grammaire du World Updater étendue.

Trois assertions existantes ont dû évoluer, toutes du fait d'ajouts voulus par la spec :

- `test_fork_edit` : le nœud renvoyé expose désormais `rag_trace: {}` (égalité stricte) ;
- `test_campaign_backup` : le manifeste porte `schema_version = 4` (assertion indexée sur `SCHEMA_VERSION`) ;
- `functional.spec.ts` Test 4 : l'archive exportée contient maintenant **2 souvenirs**, parce que le faux World
  Updater indexe un souvenir par tour. Cela exerce l'aller-retour des colonnes M8 dans l'archive.

Le double de mémoire de `test_sidecar.py` accepte les nouveaux arguments mots-clés (`witnesses`,
`perspective_notes`).

## 3. Validation matérielle réelle

**Environnement.**

- RTX 4070 Ti SUPER 16 Go, llama-server b12032 avec gemma-4-26B-A4B-it IQ4_NL (2 slots, `--ctx-size 24576`, KV
  q8_0), bge-m3 ONNX sur CPU, Kokoro sur CPU.
- ComfyUI tournait à vide (0,28 Gio).
- Le backend s'exécute sur des données isolées (`data/real_cognition/`) et possède llama-server.
- `HISTORY_MAX_TURNS=2`, pour que le rappel hors Bloc 4 se manifeste en 7 tours.

Script : `tests/e2e/real_cognition_run.py`. Résultats versionnés : `real_cognition_results.json` (essai 2, retenu) et
`real_cognition_run1_results.json` (essai 1).

### 3.1 Scénario et contrôles (essai 2, après correctif)

| Tour | Action du joueur | Souvenir indexé (gemma-4, résumé) | Témoins | Trace RAG du tour |
| --- | --- | --- | --- | --- |
| T1 | Mara, seule dans la ruelle, confie que la fiole de poison bleu est cachée sous le pont des Tanneurs | « [[Mara]] a révélé au joueur que la [[fiole de poison bleu]] destinée à [[Julien]] est dissimulée sous le [[pont des Tanneurs]]… » | `mara` | — |
| T2 | Le joueur quitte Mara et entre seul chez Julien | « Le joueur quitte la [[Ruelle des Tanneurs]]… [[Boutique]] de [[Julien]] » | `julien` | 1 évincé (Bloc 4) |
| T3 | Julien montre la clé rouillée des égouts | « Le [[Joueur]] a sollicité l'accès à la [[cle_rouillee_egouts]] détenue par [[Julien]]… » | `julien` | 2 évincés |
| **T4** | « Julien, sais-tu où se trouve la fiole de poison bleu ? … près du pont ? » | interrogatoire sur la fiole | `julien` | témoins actifs `["julien"]` · **1 souvenir cloisonné (T1)** · rien d'injecté |
| T5 | Le joueur regarde la pluie | Mara apparaît derrière la vitrine (initiative du LLM) | `julien`, `mara` | 1 cloisonné · 1 rejeté (anti-bruit) |
| **T6** | En repensant à la clé, il demande à Julien d'allumer la lanterne | « … d'allumer la [[lanterne de cuivre]]… » (pas de doublon de T3) | `julien`, `mara` | **T3 rappelé en Hop 0** : S = 0,733 · cos 0,547 · lex 1,00 |
| **T7** | « Combien en demandes-tu, de cet objet que tu gardes si jalousement ? » | négociation, Mara à la porte | `julien`, `mara` | **T3 en période réfractaire (cooldown P38)** · 3 rejetés |

| Contrôle | Attendu | Mesuré |
| --- | --- | --- |
| Isolation épistémique entre deux PNJ | Le secret de Mara n'atteint jamais Julien | ✅ T4 : témoins actifs `["julien"]`, T1 (témoin `mara`) écarté (`unwitnessed_count = 1`), aucun mot du secret (« Tanneurs », « pont ») dans le Bloc 3 |
| Bloc 3 ∩ Bloc 4 = ∅ | Sur tous les tours | ✅ 7/7 tours ; `evicted_bloc4_count` = 0, 1, 2, 2, 2, 2, 2 |
| Rappel hors fenêtre récente | Un souvenir sorti du Bloc 4 revient s'il est pertinent | ✅ T6 rappelle T3 (Hop 0, badge et score en X-Ray) |
| Cooldown P38 | Le souvenir injecté au tour précédent est pénalisé | ✅ T7 : `cooldown_penalized_ids = [T3]` |
| Projections colorées | Une note par PNJ présent si importance ≥ 0,65 | ✅ ex. T1 (`mara`), T4 (`julien`), T7 (`julien`, `mara`) |

### 3.2 Défaut révélé par le premier essai, corrigé

Au premier essai, gemma-4 a émis de T1 à T4 ses `stage_cue` avec l'**UUID de l'entité** (qu'il lit au Bloc 1 :
« Julien (id: …) ») au lieu de son nom, puis des noms à partir de T5. Le Sidecar convertissait déjà les identifiants
en noms pour les témoins indexés, mais le PromptBuilder ne le faisait pas pour les témoins actifs. Au T4, ces témoins
valaient donc `["12df…"]` au lieu de `["julien"]`. Le secret ne fuyait pas, mais pour une mauvaise raison : Julien
n'aurait pas non plus retrouvé ses propres souvenirs.

**Correctif.** `witnesses.py` résout `id → nom` à la reconstruction de la présence, pour tous les appelants. Un test
de non-régression a été ajouté côté backend et côté frontend. Le même défaut affichait des sprites en doublon nommés
par UUID sur la scène Visual Novel (défaut M4 jamais observé jusqu'ici) ; `castFromLineage` résout désormais lui aussi
les identifiants. Le second essai valide la chaîne, et les captures réelles le montrent.

### 3.3 La défragmentation en conditions réelles (essai 1)

Au premier essai, le T6 portait sur la clé (« Parle-moi encore de cette clé rouillée… ») :

- **Cas B, évolution d'arbitrage.** Le souvenir du T6 a consolidé celui du T3 (cos 0,772 ; projection de Julien dans
  les deux ; importance ≥ 0,70). Le T3 a reçu T6 dans `superseded_by_json`.
- **Cas A, fusion.** Au T7, la redondance avec le T6 (cos 0,865, tokens partagés) a produit une synthèse
  « … — Rappel : … ».

Ce comportement est conforme : le souvenir du T3, consolidé, n'avait plus à être mis en sommeil. Pour démontrer le
cooldown, l'essai 2 fait rappeler la clé au T6 au détour d'une autre action.

### 3.4 VRAM (`nvidia-smi` et PDH par processus, essai 2)

| Point de mesure | `nvidia-smi` (Mio utilisés, carte entière) | llama-server (Mio dédiés) | Backend M8 (Mio dédiés) |
| --- | --- | --- | --- |
| llama prêt, avant T1 | 15 629 | 13 951,5 | **0,0** |
| après T1 | 15 653 | 13 979,5 | **0,0** |
| après T2 → T6 | 15 640 – 15 665 | 13 979,5 | **0,0** |
| après T7 | 15 665 | 13 981,5 | **0,0** |

- **Surcoût GPU de M8 : 0 Mo.** Le processus backend, qui exécute bge-m3, le score hybride, les wikilinks, le cosinus
  et la défragmentation, n'a détenu aucune mémoire GPU de tout l'essai.
- **Dérive de llama-server : +28 Mio à la première inférence**, puis plateau, avec +2 Mio sur les six tours
  suivants. Le profil est identique à l'essai 1. Il s'agit de l'allocation paresseuse des tampons de calcul de
  llama-server, sans lien avec M8, qui ne touche pas au GPU. Pic dédié : 13,65 Gio, soit +0,02 Gio par rapport aux
  ~13,63 Gio cités par la spec : c'est le même pic qu'aux mesures M7 (13,63 à 13,65 Gio).
- **Dérive `nvidia-smi` sur la carte entière : +36 Mio.** Elle inclut le bureau Windows (navigateur, éditeur).

### 3.5 Captures X-Ray

| Fichier | Contenu |
| --- | --- |
| `tech_specs/v1.3.0-cognition_ui_audit/real_01_isolation_julien_alone.png` | Session réelle, T4 : Julien seul, 1 souvenir cloisonné, aucun souvenir injecté |
| `tech_specs/v1.3.0-cognition_ui_audit/real_02_recall_out_of_bloc4.png` | Session réelle, T6 : T3 rappelé, badge Hop 0, S/cos/lex, wikilinks |
| `tech_specs/v1.3.0-cognition_ui_audit/real_03_cooldown_p38.png` | Session réelle, T7 : Cooldown P38 = 1, scène sans doublon d'identifiant |
| `tech_specs/v1.3.0-cognition_ui_audit/01_xray_memory_recall.png` | Playwright (moteurs simulés) : points de vue de Julien et de Mara |
| `tech_specs/v1.3.0-cognition_ui_audit/02_xray_memory_cooldown.png` | Playwright (moteurs simulés) : souvenir en dormance au tour suivant |

## 4. Écarts entre le document de sprint et l'implémentation (à acter)

Le document de sprint désigne des fichiers absents de l'arborescence réelle. Le tableau complet de réconciliation
figure au § 5.6 de la spec maîtresse ; voici les choix qui demandent un accord explicite :

1. **`active_characters` n'existe pas dans le monde.** La présence est reconstruite depuis les `stage_cue` de la
   lignée (règles du Stage MM-03), identifiants d'entité résolus en noms.
2. **`rag_trace_json` est écrit à l'insertion du nœud.** La table `nodes` est immuable par trigger, et le trigger
   couvre aussi la nouvelle colonne. La trace est un sur-ensemble du format demandé : `memories` (détail pour
   l'X-Ray), `unwitnessed_count`, `rejected_count` et `active_witnesses` s'y ajoutent.
3. **`superseded_by_json` est une liste JSON de nœuds de consolidation.** Un même souvenir consolidé dans deux
   branches reste ainsi correct dans chacune.
4. **`search_memories` reste vectoriel par défaut** (contrat CORE-04 des tests d'isolation de M2). Le pipeline
   anti-bruit est activé par `hybrid=True` ; `recall()` le fournit avec sa trace.
5. **`RAG_TOP_K` passe de 5 à 3 par défaut**, et `.env.example` est aligné.
6. **Témoins exposés sous `sidecar_metadata.epistemic`**, et non dans `memory`, pour préserver le contrat
   d'observabilité existant. Le résultat de défragmentation est dans `memory.defrag`. `GET /nodes/{id}` agrège le
   tout sous `memory`.
7. **Backend E2E Playwright** : `HISTORY_MAX_TURNS=2`, et le faux World Updater indexe un souvenir par tour.

## 5. Dette et points d'attention

- **Le LLM compte parfois le « joueur » parmi les témoins.** C'est sans effet sur le filtrage, car le joueur n'est
  jamais un témoin actif, mais cela ajoute du bruit dans les métadonnées.
- **La présence dépend de la discipline scénique du Narrateur.** Une sortie jamais annoncée laisse le personnage
  « présent », ce qui peut provoquer une sur-inclusion. Piste : recouper avec la `location` des entités du World
  State.
- **Feed et TTS.** Un locuteur `dialogue` désigné par UUID n'est pas résolu dans le fil ni dans le choix de la voix.
  Ce défaut est hors périmètre M8, mais il a la même origine que celui du § 3.2.
- **Coût du défragmenteur.** Le cosinus en pur Python est en O(N × 1024) par tour, ce qui reste négligeable sur des
  centaines de souvenirs. Il faudra une version vectorisée sur CPU au-delà de quelques milliers.

Le détail figure dans `SPRINT_RUNDOWN.md`, § 5.

## 6. Décisions attendues

1. Valider la gate M8 : commit et tag annoté `v1.3.0-cognition`.
2. Acter les écarts du § 4 (ils sont déjà rédigés dans la spec maîtresse, § 5.6).
3. Inclure dans le commit M8 le lanceur et l'installeur livrés juste avant le sprint, encore non commités :
   - `start.ps1` / `start.bat`, `install.ps1` / `install.bat` ;
   - la section du README sur l'installation automatique ;
   - la mise à jour fonctionnelle du README (§ 2.3 « Mémoire des personnages », onglet X-Ray « Mémoire »).
4. Choisir la suite : backlog M9 (EXT-01 SFX, EXT-02 forgeur d'entités), dette ci-dessus, ou autre évolution.

## 7. Clôture (2026-11-16)

- **Gate validée.** Les quatre choix du § 4 sont actés comme amendements dans la spec maîtresse (§ 5.6, rappel au
  § 8.9 et au § 9.9).
- **Alignement post-gate.** Conformément à l'ordre de clôture, la colonne de consolidation est devenue
  `superseded_by_json`, une liste JSON de `node_id`, au lieu d'une chaîne séparée par des virgules. Aucune version
  taguée n'avait utilisé l'ancien format, donc aucune migration de données n'est nécessaire.
- **Revalidation après l'alignement :**
  - pytest : 165 réussis, plus 3 `test_real_*` ignorés faute de llama-server (grammaire inchangée depuis la campagne
    à 168/168) ;
  - Vitest : 83/83 ;
  - Playwright : 11/11.
- **Commit et tag.** Commit M8, lanceur et installeur compris, puis tag annoté `v1.3.0-cognition`.
