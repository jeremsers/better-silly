# SPRINT RUNDOWN — Jalon M8 · v1.3.0-cognition

*Mémoire épistémique « Exocortex-Lite » — COG-01, COG-02, COG-03*

## 1. Résumé

Avant M8, la mémoire RAG était isolée par branche du DAG, mais globale à l'intérieur d'une branche. M8 en fait une
mémoire **située** :

- **Cloisonnement par témoins.** Chaque souvenir sait qui était présent. Un PNJ ne se souvient que de ce dont il a été
  témoin, et seuls les personnages en scène font remonter leur projection colorée.
- **Rappel anti-bruit.** Un souvenir ne franchit le Bloc 3 que s'il valide un score hybride (cosinus bge-m3, lexical
  hors stopwords, bonus wikilinks) et le garde-fou de la zone de bruit de bge-m3. Un voisin relié par un wikilink rare
  peut suivre (Hop 1).
- **Anti-overfitting.** Les tours visibles au Bloc 4 sont exclus du Bloc 3. Un souvenir injecté reste en sommeil
  deux tours (P38). La trace RAG de chaque tour est persistée (`nodes.rag_trace_json`).
- **Sommeil profond de lignée.** Les souvenirs redondants fusionnent, et une bascule de posture devient une
  `[Évolution d'Arbitrage]`. Le passé n'est jamais réécrit : le masquage dépend de la lignée interrogée (P53).
- **Observabilité.** L'onglet X-Ray « Mémoire » montre la trace complète du tour.

Tout le calcul s'exécute sur CPU. Le processus backend n'a détenu aucune mémoire GPU pendant l'essai réel. Aucun champ
n'est ajouté à la création d'entité.

## 2. Arborescence des changements

```text
backend/
├── __init__.py                     version 1.3.0-cognition
├── config.py                       RAG_TOP_K : 5 → 3
├── database.py                     schéma SQLite v4 : nodes.rag_trace_json (migration idempotente), trigger d'immuabilité
│                                   recréé pour couvrir la colonne, insertion / lecture / snapshots de campagne
├── models/
│   ├── contracts.py                Contrat 3 : witnesses, perspective_notes (optionnels, nettoyés)
│   └── dag.py                      Node.rag_trace, NodeCreate.rag_trace
├── memory/
│   ├── witnesses.py         (new)  normalisation des noms, présence reconstruite depuis les stage_cue (id → nom), filtre
│   ├── graph_rag.py         (new)  wikilinks, stopwords, tokens significatifs, S_lex, S_hybride, admission, rareté Hop 1
│   ├── memory_store.py             colonnes M8 + migration, upgrade_rows (archives), add_memory enrichi, _candidates
│   │                               (lignée, exclusion, superseded, témoins), search_memories (filtres), recall()
│   │                               (Hop 0 / Hop 1 / cooldown / trace), helpers de défragmentation
│   └── defragmenter.py      (new)  cosine_similarity pur Python, LineageDefragmenter (Cas A fusion, Cas B arbitrage)
├── modules/sidecar.py              témoins = LLM ∪ Stage, projections si importance ≥ 0,65, indexation, défragmentation,
│                                   métadonnée `epistemic`
├── orchestrator/
│   ├── prompt_builder.py           consigne WORLD_UPDATER (wikilinks, témoins, projections) ; Bloc 3 : témoins actifs,
│   │                               exclusion Bloc 4 (double passe si éviction budgétaire), cooldown, format compact ;
│   │                               PromptPrefix.rag_trace
│   ├── turn_pipeline.py            rag_trace écrit à l'insertion du nœud (tour et Multi-Roll)
│   └── campaign.py                 archives < v1.3 complétées ; superseded_by_json réalloué avec les UUID
└── api/nodes.py                    GET /nodes/{id} → `memory` {rag_trace, indexed, epistemic, consolidation} ;
                                    lignée et enfants allégés (rag_trace vidé)
grammars/json_merge_patch.gbnf      witnesses (≤ 8 noms), perspective_notes (≤ 5 notes), résumé jusqu'à 400 caractères
frontend/
├── src/api/types.ts                RagTrace, RagMemory, MemoryView, DagNode.rag_trace, NodeDetail.memory
├── src/components/xray/
│   ├── EpistemicMemoryPanel.tsx (new)  section « Mémoire Épistémique & GraphRAG (M8) »
│   └── XRayPanel.tsx               onglet « Mémoire », onglets sans retour à la ligne
├── src/utils/stage.ts              castFromLineage résout les stage_cue nommés par identifiant (défaut réel)
├── src/components/stage/VisualNovelStage.tsx   passe les entités à castFromLineage
├── src/__tests__/cognition.test.tsx (new), stage.test.tsx (+1 test)
├── e2e/cognition.spec.ts    (new)  parcours X-Ray « Mémoire » sur moteurs simulés
├── e2e/real/cognition.real.spec.ts (new)  captures X-Ray sur session réelle
├── e2e/servers/mock_engines.py     World Updater simulé : souvenir, témoins, projections
├── e2e/servers/backend.py          HISTORY_MAX_TURNS=2
├── playwright.config.ts            ignore e2e/real/
└── playwright.real.config.ts (new) Vite :5175 → backend réel
tests/
├── cog_support.py           (new)  ControlledEmbedder, at_cosine, CogLlama (Narrateur / World Updater scriptés)
├── test_cog01_epistemic_witnesses.py   (new, 13 tests)
├── test_cog02_hybrid_rag_antioverfit.py (new, 15 tests)
├── test_cog03_defragmenter_xray.py     (new, 11 tests)
├── e2e/real_cognition_run.py (new)     essai réel 7 tours + mesures VRAM + captures
└── test_sidecar.py, test_fork_edit.py, test_campaign_backup.py   ajustements (voir TEST_REPORT § 3)
tech_specs/
├── specs_v1.6.1.md                 § 5.6 (architecture + réconciliation), § 8.9 / § 9.9 (COG), backlog EXT → M9
├── M8_v1.3.0-cognition/            gate_review_m8.md, TEST_REPORT.md, SPRINT_RUNDOWN.md, specs_v1.3.0_cognition.md,
│                                   real_cognition_results.json, real_cognition_run1_results.json
└── v1.3.0-cognition_ui_audit/      2 captures Playwright (moteurs simulés) + 3 captures réelles
.env.example                        RAG_TOP_K=3
README.md                           § 2.3 « Mémoire des personnages : qui sait quoi », onglet X-Ray « Mémoire »
```

## 3. Mise en œuvre des invariants

| Invariant | Mécanisme |
| --- | --- |
| Zéro friction à la création | `EntityCreate` et `EntityEditorModal` inchangés. Témoins et projections viennent du Contrat 3 (Sidecar) ; test `test_entity_creation_contract_is_unchanged`. |
| 0 Mo de VRAM | bge-m3 sur `CPUExecutionProvider` (garde existante) ; lexical, wikilinks et défragmentation en pur Python / NumPy CPU. Mesure réelle : 0,0 Mio dédiés au processus backend. |
| Immuabilité du DAG (P53) | `nodes` reste immuable (le trigger couvre `rag_trace_json`, écrit à l'insertion). LanceDB : l'ancien souvenir n'est jamais réécrit, seul son `superseded_by_json` reçoit le nœud de consolidation. Il est masqué ssi l'un de ces nœuds appartient à la lignée interrogée. |
| Bloc 3 ∩ Bloc 4 = ∅ | `exclude_node_ids` = tours du Bloc 4 + nœud de préfixe, filtrés côté SQL. Si le budget évince des tours, seconde passe avec les seuls tours conservés. Le PromptBuilder refiltre aussi toute mémoire héritée (store sans `recall`). |
| Isolation des branches (CORE-04) | Pré-filtre `node_id IN ancestor_ids` inchangé et défense en profondeur (`RAG isolation breach`). Le Hop 1 ne rebondit que dans les candidats de la lignée. |
| Déterminisme du préfixe (ORCH-01) | Le rappel ne dépend que de (nœud, requête, traces persistées) : le World Updater du Sidecar reconstruit un préfixe identique à celui du tour, car l'indexation et la défragmentation du nœud N ont lieu après son propre préfixe. |

## 4. Paramètres retenus

| Paramètre | Valeur | Origine |
| --- | --- | --- |
| Poids S_hybride | 0,70 cos · 0,30 lex · 0,10 importance | spec |
| Garde-fou | rejet si cos < 0,62 sans token partagé, ou S < 0,52 | spec |
| Cooldown | −0,25 sur les injections des 2 derniers nœuds, levé si un wikilink est nommé | spec |
| Hop 1 | 1 voisin par primaire, wikilink présent dans ≤ max(2, N/3) souvenirs visibles, dans la limite de top_k | interprétation (« rare ») |
| Top-k | 3 | spec (`RAG_TOP_K`) |
| Projections | importance ≥ 0,65, témoins uniquement | spec |
| Fusion | cos ≥ 0,85 + ≥ 1 token significatif commun, importance max + 0,05, synthèse ≤ 600 caractères | spec + borne |
| Arbitrage | cos ∈ [0,72 ; 0,85[, importance ≥ 0,70, témoin commun annoté des deux côtés, marqueurs non imbriqués | spec + chaînage |
| Tokens significatifs | ≥ 3 caractères, sans accents, pluriels ramenés au singulier (s / x) | interprétation |

## 5. Dette technique

1. **Présence et discipline scénique.** Un personnage dont la sortie n'est jamais annoncée reste présent
   (sur-inclusion). Piste : recouper avec `world_state.entities.*.location`.
2. **« Joueur » parmi les témoins.** gemma-4 l'y ajoute parfois. C'est inoffensif, mais à filtrer (alias du joueur).
3. **Identifiants dans le fil et la voix.** Un locuteur `dialogue` émis par UUID n'est résolu ni dans le fil ni pour
   le choix de la voix TTS (défaut d'origine M4, de même cause que celui corrigé en M8). Alternative : ne plus
   exposer les identifiants dans le Bloc 1.
4. **Coût du défragmenteur.** Le cosinus en pur Python (exigence de la spec) est en O(N × 1024) par tour. C'est
   négligeable sur des centaines de souvenirs ; au-delà de quelques milliers, il faudra le vectoriser (NumPy, CPU).
5. **Wikilinks techniques.** Le LLM reprend parfois une clé d'inventaire (`[[cle_rouillee_egouts]]`). C'est
   fonctionnel pour le rappel (tokens `cle`, `rouillee`, `egout`) mais peu lisible en X-Ray.
6. **Multi-Roll.** Tous les rolls partagent la trace du préfixe commun, ce qui est exact puisque le prompt est
   identique. La trace ne distingue cependant pas les rolls.
7. **Backend E2E.** `HISTORY_MAX_TURNS=2` est global au backend Playwright. Les specs existantes n'en dépendent pas
   aujourd'hui.

## 6. Point d'entrée du jalon suivant

- Backlog M9 (§ 8.10 / § 9.10) : EXT-01 Moteur SFX réactif, EXT-02 Forgeur d'entités multi-agents interne.
- Candidats issus de M8 : points 1 à 3 de la dette (présence recoupée avec le World State, alias du joueur,
  identifiants dans le fil et le TTS).
- Outils : `tests/e2e/real_cognition_run.py` rejoue le scénario réel en 7 tours ; `tests/cog_support.py` fournit un
  embedder à cosinus imposé pour tout nouveau test de rappel.
