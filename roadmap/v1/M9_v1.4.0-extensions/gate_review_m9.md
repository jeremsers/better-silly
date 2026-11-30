# GATE REVIEW M9 — `v1.4.0-extensions`

*Assainissement M8, bruitages réactifs CPU, forgeur d'entités interne, Visual Novel plein écran et mode « Flemme » à
4 axes*

| Champ | Valeur |
| --- | --- |
| Date | 2026-11-16 |
| Socle | `v1.3.0-cognition` (d973a07) |
| Version livrée | `1.4.0-extensions` (`backend.__version__`, `frontend/package.json`) · `pyproject.toml` 1.4.0 |
| Document de sprint | `specs_v1.4.0_extensions.md` (archivé ici), fusionné dans `tech_specs/specs_v1.6.1.md` (§ 5.7, § 8.10, § 9.10) |
| Tickets | CLN-01 · EXT-01 · EXT-02 · UI-01 (M9) : `[x] Terminé` |
| Résultat global | **pytest 194/194 · Vitest 97/97 · Playwright 14/14 (+1 spec sur moteurs réels) — 305 tests, 0 échec, 0 test ignoré** |
| Statut | **Livré, en attente de validation de gate.** Rien n'est commité ni tagué. |

Rapports associés : [TEST_REPORT.md](TEST_REPORT.md) (commandes, tableaux, sorties console complètes) ·
[SPRINT_RUNDOWN.md](SPRINT_RUNDOWN.md) (fichiers, invariants, dette technique). Captures :
`tech_specs/v1.4.0-extensions_ui_audit/` (8 sur moteurs simulés, 4 sur moteurs réels).

---

## 1. Synthèse

| Invariant non négociable | Verdict | Preuve |
| --- | --- | --- |
| 4 sprints séquentiels, gate complète entre chaque | ✅ | Gate 1 : 171 / 85 / 11 · Gate 2 : 179 / 89 / 11 · Gate 3 : 186 / 91 / 11 · Gate 4 : 194 / 97 / 14 (pytest / Vitest / Playwright, § 2) |
| Budget VRAM = 0 Mo supplémentaire | ✅ | Processus backend (bge-m3 pour les bruitages, forge, choix, résolution des noms) : **0,0 Mio de VRAM dédiée sur tout l'essai réel** ; la forge réutilise le slot 0 de llama-server, déjà chargé (§ 3.5) |
| DAG immuable | ✅ | La forge appliquée crée **un** nœud `state_override` enfant (transaction unique) ; aucun nœud existant n'est réécrit ; 409 si le nœud cible est `pending` |
| RFC 7396 (pas de tableau mutable dans les états) | ✅ | `entity_forge.gbnf` n'admet aucun tableau dans `initial_state` ; le Critic de forge rejette un tableau par sa clé exacte ; essai réel : **0 tableau** sur 3 PNJ |
| Isolation épistémique M8 préservée | ✅ | Suites M8 vertes ; le joueur et le narrateur ne sont jamais témoins ; recoupement de lieu en plus du Stage |

La validation sur moteurs réels a révélé **trois défauts, corrigés**, que les moteurs simulés masquaient (§ 3.4) :
une grammaire de forge illisible par llama.cpp, des témoins dédoublés par l'article (« L'aubergiste » / « aubergiste »)
et un rappel SFX trop faible sur les indications longues de gemma-4.

## 2. Déroulé des quatre sprints

| Sprint | Ticket | Suite dédiée | Gate (pytest / Vitest / Playwright) | Points saillants |
| --- | --- | --- | --- | --- |
| 1 | CLN-01 — Assainissement M8 & finition audio M7 | `test_cln01_cleanup.py` : 6/6 · Vitest `bgm`, `stage` | **171 / 85 / 11**, 3 ignorés¹ | `resolve_speaker_name` (SSE, SQLite, fil, TTS) ; `PLAYER_ALIASES` ; recoupement de lieu ; sélecteur BGM `[Auto]` / `[Manuel]` |
| 2 | EXT-01 — Bruitages réactifs & canal polyphonique | `test_ext01_sfx.py` : 8/8 · Vitest `sfx` : 4/4 | **179 / 89 / 11**, 3 ignorés¹ | `SfxEngine` CPU (manifeste auto-généré, 8 bruitages procéduraux) ; SSE `sfx` ; module `module_f_sfx` ; `sfxPlayer.ts` 4 voix, hors ducking |
| 3 | EXT-02 — Forgeur d'entités interne | `test_ext02_entity_forger.py` : 7/7 · Vitest `handoff` +2 | **186 / 91 / 11**, 3 ignorés¹ | Architecte (slot 0, `entity_forge.gbnf`) + Critic Pydantic + 1 réparation ; `POST /entities/forge` ; onglet « Forger avec l'IA » par défaut |
| 4 | UI-01 (M9) — VN plein écran & mode « Flemme » | `test_ui01_choices.py` : 5/5 · Vitest `vn_ui` : 6/6 · `vn_fullscreen.spec.ts` : 3/3 | **194 / 97 / 14**, 0 ignoré | `suggested_choices` (Contrat 3, GBNF, repli déterministe) ; `VnViewport`, boîte de dialogue, dock, modales et tiroirs vitrés ; `ChoiceOverlay` |

¹ Les 3 tests `test_real_*` exigent llama-server sur :8080. Ils ont été exécutés dans la campagne finale (194/194),
dont `test_real_gbnf_grammars_compile_and_constrain`, étendu à la compilation réelle de `entity_forge.gbnf`.

Tests existants ajustés, tous du fait d'ajouts voulus par la spec (détail : TEST_REPORT § 3) :

- **Nouveau module optionnel `module_f_sfx` :** `test_config`, `test_module_controls`, `modules.test.tsx` et
  `functional.spec.ts` (Test 3) passent à **8/8** modules optionnels.
- **Nouveaux événements SSE :** `test_turns` autorise `sfx` ; les assertions de fin de flux de `test_bgm` ignorent
  `choices`.
- **Onglet de forge par défaut :** `handoff.test.tsx` rejoint l'onglet « Import / Export JSON » avant d'y tester le
  hand-off.
- **`jrpg-vn` devient le VN plein écran :** `themes.test.tsx` THEME-03, `themes.spec.ts` et `bgm.spec.ts` passent par
  la boîte de dialogue, le dock et le Log.
- **Recoupement de lieu :** dans `cognition.spec.ts`, Mara, localisée ailleurs, n'est plus témoin actif.
- **Test instable corrigé :** `test_router` attendait 30 ms un événement planifié à 20 ms, ce que la granularité de
  l'horloge Windows (≈ 15,6 ms) faisait parfois échouer. L'attente passe à 40 ms.

## 3. Validation matérielle réelle

**Environnement.**

- RTX 4070 Ti SUPER 16 Go, llama-server b12032 avec gemma-4-26B-A4B-it IQ4_NL (2 slots), bge-m3 ONNX sur CPU, Kokoro
  sur CPU.
- Le backend s'exécute sur des données isolées (`data/real_extensions/`) et possède llama-server.
- Scénario : forge d'un monde depuis un pitch (port pluvieux, contrebande, inspecteur des douanes, 3 PNJ), application
  immédiate, puis 3 tours joués dans la taverne ; sondage SFX bge-m3 ; spec Playwright sur la session réelle.

Script : `tests/e2e/real_extensions_run.py`. Résultats versionnés : `real_extensions_results.json` (essai 3, retenu),
`real_extensions_run1_results.json` et `real_extensions_run2_results.json`.

### 3.1 Forge interne (EXT-02)

| Essai | Résultat |
| --- | --- |
| 1 | **HTTP 502** `INVALID_GRAMMAR` : « failed to parse grammar » (défaut A, § 3.4) |
| 2 | HTTP 200 en 6,8 s, acceptée dès l'Architecte (684 tokens), 3 PNJ, 0 tableau |
| 3 | HTTP 200 en **6,9 s**, acceptée dès l'Architecte (736 tokens), 3 PNJ, **0 tableau**, appliquée dans un nœud `state_override` |

Pack de l'essai 3 : Elara « La Vipère » Vance (fiole de cyanure, agenda : empoisonner le vin de l'aubergiste),
Barnabé l'Écorché (carnet de chantage, caisse de 450 pièces), l'inspecteur Silas Thorne (registre des importations).
Les inventaires sont des objets `{clé: {qty}}`, conformes à RFC 7396. Le World State et la scène d'ouverture sont tracés
dans `xray_metadata.entity_forge` du nœud d'introduction.

### 3.2 Bruitages réactifs (EXT-01)

**Sondage bge-m3 (essai 3)** : 10/10 indications de référence résolues, dont un refus correct (« une mélodie triste au
violon » → aucun bruitage), sur `CPUExecutionProvider`. Cache LRU à chaud : 0,19 à 0,29 ms ; à froid : ≈ 37 ms
(430 ms au tout premier appel, chargement de la session ONNX).

**En jeu (essai 3)**, sur les indications réellement émises par gemma-4 :

| Tour | Indications `sfx` du Narrateur | Bruitages résolus (score) |
| --- | --- | --- |
| 1 | `grincement_porte_et_orage`, `bruit_pas_cadencés`, `tonnerre_lointain` | `door_creak` 0,66 · `rain_thunder` 0,63 |
| 2 | « bruit de verre qui s'entrechoque », « tonnerre lointain » | `glass_clink` 0,75 · `rain_thunder` 0,63 |
| 3 | « tintement de pièces », « tonnerre lointain », puis après réécriture du Critic « cliquetis de pièces de monnaie sur du bois », « tonnerre lointain » | `coin_pouch` 0,56 puis 0,70 · `rain_thunder` 0,63 (×2, cooldown de 3 s respecté) |

Seule indication non résolue en jeu : « bruit_pas_cadencés » (score sous 0,55). Sur l'ensemble des indications
relevées pendant les trois essais plus le jeu de référence, 25/26 sont résolues comme attendu. L'échec restant est
« bruit de bottes militaires sur le bois », ambigu entre pas et bois, laissé tel quel (§ 5).

### 3.3 Choix « Flemme » et résolution des noms (UI-01, CLN-01)

- **4 choix produits par le World Updater à chaque tour** des trois essais (`source: llm`), un par axe
  `raison` / `empathie` / `audace` / `detour`, ancrés dans la scène. Exemple au tour 2 : « Négocier discrètement »,
  « Apaiser Barnabé », « Confronter l'inspecteur », « Changer de sujet ». Dans l'essai 3, ils arrivent par le flux SSE
  `choices` aux trois tours (`choices_streamed: true`).
- **Aucun UUID** dans le flux SSE ni dans le texte stocké, sur tous les tours des trois essais. Locuteurs de l'essai 3 :
  « Barnabé l'Écorché », « Elara 'La Vipère' Vance », « Inspecteur Silas Thorne ».
- **Témoins** : les trois PNJ, sans alias joueur ni doublon d'article.

### 3.4 Défauts révélés par les premiers essais, corrigés

| # | Défaut | Révélé par | Correctif | Garde-fou |
| --- | --- | --- | --- | --- |
| A | `entity_forge.gbnf` illisible par llama.cpp : la règle `char` contenait un échappement altéré | essai 1 (forge HTTP 502) | Règle `char` recopiée à l'identique de `json_merge_patch.gbnf` | Test unitaire d'égalité des règles `char` ; compilation réelle dans `test_real_gbnf_grammars_compile_and_constrain` |
| B | « L'aubergiste » (Stage) et « aubergiste » (World Updater) formaient deux témoins | essai 1 | `normalize_name` retire l'article de tête (`l'`, `le`, `la`, `les`, `the`) | `test_leading_articles_do_not_split_one_character_into_two_witnesses` |
| C | Indications SFX longues et descriptives de gemma-4 sous le seuil (21/26) | essais 1 et 2 | Couverture lexicale de l'indication hors `SFX_FILLERS` (bruit, son, lointain, sourd…) ; tags par défaut enrichis | Sondage bge-m3 réel : 25/26, 10/10 en essai 3 ; tests `test_ext01_sfx.py` |

### 3.5 VRAM (`nvidia-smi` et PDH par processus, essai 3)

| Relevé | llama-server (Mio dédiés) | Backend (Mio dédiés) | `nvidia-smi` carte entière (Mio) |
| --- | --- | --- | --- |
| llama prêt | 13 951,5 | **0,0** | 14 721 |
| après forge | 13 975,5 | **0,0** | 14 729 |
| après tour 1 | 13 979,5 | **0,0** | 14 736 |
| après tour 2 | 13 979,5 | **0,0** | 14 785 |
| après tour 3 | 13 979,5 | **0,0** | 14 785 |
| après sondage SFX (bge-m3 CPU) | 13 979,5 | **0,0** | 14 785 |

llama-server gagne 28 Mio à la première inférence (même valeur qu'en M8), puis reste en plateau. Le backend n'ouvre
aucun contexte GPU. Les écarts `nvidia-smi` incluent le bureau Windows et le navigateur des captures. Pic carte :
14,79 Gio sur 16 ; 160 échantillons, aucune erreur de télémétrie.

### 3.6 Captures (`tech_specs/v1.4.0-extensions_ui_audit/`)

| Capture | Contenu |
| --- | --- |
| `01_vn_fullscreen_dark` · `08_vn_fullscreen_light` | VN plein écran 100vw × 100vh, boîte de dialogue, badge locuteur, dock ; sombre et clair |
| `02_vn_low_input_choices` | Mode « Flemme » : 4 cartes à badge d'axe coloré au-dessus de la boîte de dialogue |
| `03_vn_low_input_sublimate` | Crayon : choix copié dans la saisie libre, « Sublimer » disponible |
| `04_vn_tree_drawer` · `06_vn_xray_drawer` | Tiroirs vitrés Arbre DAG et X-Ray |
| `05_vn_log_modal` · `07_vn_forge_modal` | Modales vitrées Log (historique de la lignée) et Forge (onglet « Forger avec l'IA ») |
| `real_01` à `real_04` | Session réelle (gemma-4) : plein écran, 4 choix du World Updater, X-Ray World State, Log |

## 4. Écarts entre le document de sprint et l'implémentation (à acter)

Table de réconciliation complète : `specs_v1.6.1.md` § 5.7. Points qui demandent une décision :

| # | Document de sprint | Implémentation | Raison |
| --- | --- | --- | --- |
| 1 | `ModulesConfig.sfx_engine: bool` | Module `module_f_sfx` dans le catalogue et la matrice de routage | Même mécanique que les autres modules optionnels : toggle à chaud, mode pur, panneau Modules |
| 2 | « recouvrement lexical » SFX | Couverture de l'indication (tokens significatifs hors `SFX_FILLERS` retrouvés dans label, tags, id) ; score = 0,7 × cos + 0,3 × couverture | S_lex (M8) normalise par la longueur du document et pénalise les longues listes de tags (défaut C) |
| 3 | VN plein écran « par défaut » | Thème par défaut `jrpg-vn` ; `classic` reste le layout 3 colonnes. Les suites existantes épinglent `classic` | Conserve les tests M0 à M8 sans les réécrire, comme le prévoit la spec |
| 4 | `suggested_choices` « dans le flux de fin de tour » | SSE `choices` émis seulement si les choix sont déjà connus (pas de Sidecar, ou Sidecar fini pendant l'attente bornée de `bgm_cue`) ; sinon lus au commit via `GET /nodes/{id}` | Le flux ne retient jamais le joueur en attendant le Sidecar |
| 5 | Préfixe `/api/…`, `speaker`, `get_voice_for_speaker`, `extract_active_witnesses`, `WorldStateUpdateOutput` | Noms existants du dépôt : routes sans préfixe (proxy Vite), `char`, `VoiceMapper.for_segment`, `active_witnesses`, `WorldUpdate` | Alignement sur le code en place |
| 6 | Identifiant `UI-01` | Conservé, désigné « UI-01 (M9) » quand il faut le distinguer du ticket M1 `UI-01` (layout 3 colonnes) | L'ordre de sprint nomme le ticket ainsi |

## 5. Dette et points d'attention

- **SFX :** « bruit de bottes militaires sur le bois » reste non résolu (pas ou bois ?). Un 9ᵉ bruitage
  (`footsteps_wood`) ou un fichier de banque dédié le réglerait.
- **SSE `choices` :** quand le Sidecar dépasse l'attente bornée, les choix arrivent au commit et non dans le flux.
  L'UI affiche un état d'attente puis les cartes (test dédié) ; ce n'est visible qu'en cas de Sidecar lent.
- **Recoupement de lieu :** un PNJ dont la `location` du World State n'est pas à jour peut être écarté des témoins
  actifs alors qu'il est en scène. Lieu inconnu = conservé ; la règle n'exclut que sur un désaccord explicite.
- **Témoin `*` :** gemma-4 ajoute parfois `*` (public) aux témoins (essai 2, tour 2), ce qui rend le souvenir public.
  Comportement M8 inchangé ; à filtrer si l'on veut réserver `*` aux souvenirs antérieurs à M8.
- **E2E :** le backend Playwright garde `HISTORY_MAX_TURNS=2` (hérité de M8) ; les suites épinglent `classic` par une
  fixture (`classicLayout`) qu'il faudra penser à désactiver pour tout nouveau test VN.
- **Identifiant UI-01 homonyme** (§ 4, point 6) : à renommer si l'on veut des identifiants uniques dans la spec.

## 6. Décisions attendues

1. **Acter les écarts du § 4**, en particulier `module_f_sfx` (1), la couverture lexicale SFX (2), `jrpg-vn` VN plein
   écran par défaut avec `classic` épinglé dans les tests (3) et l'émission conditionnelle du SSE `choices` (4).
2. **Identifiant UI-01 (M9)** : le conserver tel quel ou le renommer (par exemple `VN-01`) dans la spec maîtresse.
3. **Autoriser le commit de M9 et le tag annoté `v1.4.0-extensions`.**
