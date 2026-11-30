# SPRINT RUNDOWN — Jalon M2 · v0.3.0-beta

*Save Scumming Natif & Navigation DAG* — livré le 2026-11-14, en attente de Gate Review (tag non posé)

## 1. Résumé exécutif

Le DAG est désormais exploitable comme un véritable système de sauvegardes :
- **visualisation arborescente** zoomable, avec la lignée active surlignée et le Quick-Load par clic ;
- **Fork** étiqueté ;
- **édition inline** non destructive, qui crée un nœud frère ;
- **Multi-Roll parallèle** sur les deux slots de llama-server ;
- **comparateur d'états** entre branches ;
- **méta-pins** injectés dans toutes les branches (Bloc 3).

Fork, Multi-Roll et nouveau tour sont verrouillés (HTTP 409 et verrou visuel) tant que le Sidecar écrit l'état du nœud.

| Lot | Livré | Tests |
|---|---|---|
| Arbitrages Gate M1 | Commit `19911a3` + tag `v0.2.0-alpha` ; DAG-04 aligné sur le Bloc 3 (amendement dans la spec) | — |
| DAG-01 — Navigation DAG | `GET /sessions/{id}/tree` (projection stricte, 80 car.) ; `DagTreeView` SVG (zoom, pan, recentrage) ; garde `require_unlocked` partagée | 2 DoD pytest ✅ + 2 Vitest (DoD) ✅ + 3 Vitest |
| DAG-02 — Fork & édition inline | `POST /nodes/{id}/fork`, `POST /nodes/{id}/edit-sibling` ; `MessageBubble` (Modifier, Fork ici, Rejouer) | 2 DoD ✅ + 1 pytest + 4 Vitest |
| DAG-03 — Multi-Roll | `POST /turns/multi-roll` (`id_slot` omis, M=2 local / 3 Cloud, tolérance M-1) ; `MultiRollSelector` | 2 DoD ✅ + 2 pytest + 3 Vitest |
| DAG-04 — State Diff & méta-pins | `GET /nodes/diff` (itératif), CRUD `/meta-pins` ; `BranchDiffModal`, onglet Méta-Pins, épinglage depuis le fil | 2 DoD ✅ + 4 Vitest |

**Bilan** : 104 tests (72 pytest, 32 Vitest), **0 échec, 0 ignoré**. Couverture : backend 96 %, frontend 95,6 % en
lignes. Essai de bout en bout sur serveurs réels (uvicorn + Vite et son proxy) : arbre, fork, refus d'un frère de la
racine, diff entre branches, méta-pin, Multi-Roll (502 propre sans LLM).

## 2. Fichiers créés ou modifiés

```text
backend/
├── api/guards.py              # +  require_unlocked() : 404 / 409 SIDECAR_PENDING (tour, Fork, Multi-Roll)
├── api/sessions.py            # M  GET /sessions/{id}/tree (SessionTree)
├── api/turns.py               # M  POST /nodes/{id}/fork, /nodes/{id}/edit-sibling, /turns/multi-roll
├── api/dag_tools.py           # +  GET /nodes/diff ; POST/PATCH/DELETE /meta-pins ; GET /sessions/{id}/meta-pins
├── orchestrator/state_diff.py # +  json_diff() itératif, summarize()
├── orchestrator/turn_pipeline.py  # M  multi_roll(), _roll(), roll_temperatures(), _narrator_xray() factorisé
├── connectors/llama_cpp.py    # M  ModuleRequest.dynamic_slot => id_slot omis
├── models/dag.py, contracts.py# M  TreeNode, SessionTree, make_excerpt ; ModuleRequest.dynamic_slot
├── database.py                # M  trace SQL optionnelle, get_tree(), CRUD meta_pins
└── main.py, __init__.py       # M  routeur dag_tools (avant nodes), version 0.3.0-beta
frontend/src/
├── components/dag/DagTreeView.tsx        # +  arbre SVG interactif
├── components/dag/NavigationPanel.tsx    # M  arbre + fiche du nœud actif (verrou)
├── components/feed/MessageBubble.tsx     # +  message : Modifier (frère), Fork ici, Rejouer, 📌 Épingler
├── components/feed/MultiRollSelector.tsx # +  carrousel des M variantes
├── components/feed/{FeedPanel,InputBar}.tsx  # M  MessageBubble, bouton Multi-Roll verrouillable
├── components/xray/BranchDiffModal.tsx   # +  comparateur de branches
├── components/xray/MetaPinsPanel.tsx     # +  liste des méta-pins (activer, supprimer, aller à la source)
├── components/xray/XRayPanel.tsx         # M  bouton Comparer…, onglet Méta-Pins
├── utils/treeLayout.ts                   # +  disposition « tidy » itérative
├── store/sessionStore.ts                 # M  tree, multiRoll, metaPins ; forkNode, editSibling, startMultiRoll…
├── api/{client,types}.ts                 # M  endpoints et contrats M2
└── test/setup.ts, __tests__/*            # M/+ polyfill PointerEvent ; dag, fork_edit, multi_roll, diff_pins
tests/  test_dag_tree.py, test_fork_edit.py, test_multi_roll.py, test_dag_tools.py (+)
.gitignore (M — voir §4, dette n° 1)   tech_specs/specs_v1.6.1.md (M — statuts, amendement DAG-04)
```

## 3. Choix techniques & invariants

### 3.1 DAG-01 — Projection légère et arbre

- **Projection prouvée légère** : une seule requête sur `nodes` sélectionne les 7 colonnes utiles plus un `substr()`
  de 240 caractères au plus pour l'extrait (normalisé à 80 caractères avec « … »). Le test installe un crochet de
  trace SQL (`Database.trace`) et vérifie qu'aucune requête ne touche `xray_metadata_json` ni `node_states`. Avec un
  X-Ray de 1 Mo en base, la réponse fait moins de 4 Ko.
- **Verrou unique** : la garde `require_unlocked()` est appliquée à `/turns/execute`, `/fork` et `/multi-roll`.
  Chaque nœud de l'arbre expose `actions_locked`, et le front désactive Fork et Multi-Roll en affichant un 🔒.
- **Arbre SVG** :
  - disposition « tidy » itérative, testée sur 20 000 niveaux ;
  - la couche de nœuds est mémoïsée, et zoom/pan ne modifient que la `transform` du groupe parent ;
  - zoom molette centré sur le curseur (listener non passif), pan par pointeur, recentrage automatique sur le nœud
    actif, boutons +, −, ◎ ;
  - nœuds accessibles au clavier (`role="button"`, Entrée).
- **Atomicité préservée** : l'arbre est rafraîchi dans le même `set()` que la sélection. Il affiche l'union de la
  projection et des nœuds déjà chargés, donc la navigation fonctionne avant même la réponse de `/tree`.

### 3.2 DAG-02 — Fork & édition inline

- **Fork** : ancre de branche enfant, de type `state_override`, avec `assistant_output=""`, le `branch_label` fourni et
  l'état exact de T. C'est le Quick-Load (§4.1), et les tours suivants partent de cette ancre.
- **Édition inline** : nœud frère sous le même `parent_id`, construit en ne remplaçant que les champs modifiés.
  - Une saisie réécrite efface `user_sublimated_text`, devenu obsolète.
  - Le nœud ciblé n'est jamais touché : vérifié par comparaison complète avant/après, et garanti en base par les
    triggers M0.
  - Refus explicites : `ROOT_SIBLING_FORBIDDEN` (400, message exact de la spec), `NO_CHANGE`, `EMPTY_OUTPUT`,
    `STATE_OVERRIDE_NOT_EDITABLE`, `NPC_INITIATIVE_HAS_NO_INPUT`.
- **« Rejouer avec cette saisie »** : relance un vrai tour du Narrateur depuis le parent avec la saisie modifiée, plutôt
  que de garder une narration qui ne lui correspond plus.

### 3.3 DAG-03 — Multi-Roll

- **Dispatch parallèle réel** : `asyncio.gather` sur M rolls. Le nouveau drapeau `ModuleRequest.dynamic_slot` fait
  omettre `id_slot` par le connecteur. Le test bloque chaque requête du Narrateur jusqu'à ce que les M soient
  arrivées : un envoi séquentiel échouerait.
- **Prefix Cache** : les M rolls partagent le prompt octet pour octet et ne diffèrent que par la température
  (profil, +0,2, −0,2, … bornée dans [0 ; 2]). M vaut 2 en local (`--parallel 2`) et 3 si le Narrateur primaire est
  Cloud, avec un maximum de 6.
- **Critic** : chaque roll est audité une fois, sur le Slot 0 sous GBNF, sans ré-inférence (le joueur choisit lui-même).
  Le verdict s'affiche dans le carrousel.
- **Tolérance aux pannes** : les rolls en échec (erreur provider ou narration vide) sont écartés et listés dans
  `failures` ; les M-1 restants sont persistés. Si tous échouent, la réponse est un 502 `ALL_ROLLS_FAILED` sans aucun
  nœud écrit. Le verrou de session est tenu pendant toute l'opération.

### 3.4 DAG-04 — State Diff & méta-pins

- **Diff itératif** (pile explicite) : objets comparés par clé, tableaux par index, nombres JSON comparés par valeur
  (`1 == 1.0`) mais booléens distingués. Il tient 20 000 niveaux d'imbrication, là où une version récursive plante vers
  1 000. Il compare les états **effectifs** (overrides appliqués, c'est-à-dire ce que voit le Narrateur) et les
  agendas, et renvoie l'ancêtre commun ainsi qu'un résumé.
- **Méta-pins** : CRUD complet.
  - Les pins actifs de **toute la session** sont injectés dans le **Bloc 3 sanctuarisé** (amendement Gate M1) ; ils ne
    sont donc jamais évincés, et le préfixe reste identique entre Narrateur et Critic.
  - Un pin désactivé est conservé, mais ignoré à l'assemblage du prompt.
  - Les pins d'une autre session ne sont jamais injectés.
  - L'épinglage depuis le fil prend le texte sélectionné dans le message, sinon toute la narration. Un
    `preventDefault` sur le `mousedown` du bouton empêche le clic d'effacer la sélection.

## 4. Écarts & dettes techniques

| # | Sujet | Détail | Traitement |
|---|---|---|---|
| 1 | **Tags `v0.1.0-alpha` / `v0.2.0-alpha` incomplets** | Le motif `.gitignore` `models/`, destiné au dossier racine du modèle bge-m3, excluait aussi `backend/models/` (`dag.py`, `contracts.py`). Ces modules ne figurent dans **aucun** des deux tags, qui ne s'exécutent donc pas depuis le dépôt. Motif corrigé en `/models/` (et `/data/`) : le commit M2 les inclura. | **Résolu à la Gate M2 (option b)** : commits reconstruits (`2057ee5`, `e27b8cc`) avec `backend/models/` dans leur version d'époque ; tags repositionnés ; suites M0 (31 + 1 ignoré) et M1 (60 + 1 ignoré, 16 Vitest) rejouées avec succès depuis chaque commit |
| 2 | Toujours pas de LLM réel | Pas de llama-server ni de GGUF. Le parallélisme, l'omission d'`id_slot` et les températures sont validés contre un serveur simulé. | Essai réel avant M3 si possible (MOD-D1 et MOD-E1 en dépendent) |
| 3 | Pas de Sidecar (M1 #1, toujours valable) | Fork, frères édités et rolls reprennent l'état T-1 (`carry_over`). Aucun nœud réel n'est encore `pending` : le verrou est testé sur des nœuds `pending` créés directement. | MOD-E1 (M3) |
| 4 | Suppression de branche | La §5.1 mentionne la « suppression de branche » dans les actions rapides, mais aucun ticket M2 ne la couvre. Non implémentée (elle entrerait en tension avec l'immuabilité). | À planifier (archivage logique ?) |
| 5 | Rafraîchissement de l'arbre | Projection complète rechargée après chaque création : suffisant pour quelques milliers de nœuds. | Mise à jour incrémentale si besoin |
| 6 | Glisser vs cliquer dans l'arbre | Un clic en fin de pan peut sélectionner le nœud sous le curseur. | Correctif mineur à prévoir |
| 7 | Héritées (M0/M1) | Template de chat, plafonds de coût Cloud, routage par session, champ « Univers », `xray_metadata` volumineux. | Inchangé (voir rundowns M0/M1) |

## 5. Prérequis & point d'entrée du jalon M3 (v0.4.0-beta)

```bash
.venv/Scripts/python -m pytest                     # 72 tests (le vrai bge-m3 doit être présent)
(cd frontend && npx vitest run)                    # 32 tests
.venv/Scripts/python -m uvicorn backend.main:app   # API :8000
(cd frontend && npx vite)                          # UI :5173
```

M3 rend le moteur réellement « vivant ». **MOD-E1 (Sidecar)** est le ticket structurant : nœuds en `pending`, mise à
jour asynchrone sur le Slot 1, `commit_node_state` ou `fail_node_state` (déjà implémentés depuis M0), verrous déjà en
place. Il est recommandé de traiter MOD-D1 (Critic : grammaire finale, blocage TTS) et MOD-E1 avant MOD-A1, MOD-A2
et MOD-B1, et de disposer si possible d'un llama-server réel pour calibrer les grammaires GBNF.

Le tag `v0.3.0-beta` et le commit de clôture M2 attendent la validation de cette Gate Review.
