# SPRINT 3 RUNDOWN — `v2.0.0-civilizational-seed` (`LAZY-01`, Population Fermée, Rattrapage au Réveil & `SFX-01` → `V2-J3`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Version** | `v2.0.0-civilizational-seed` (Sprint 3 — `sprint_3_lazy01`) |
| **Jalon précédent clôturé** | **`V2-J2`** — Commit `3c2ee10`, tag **`v2.0.0-V2-J2`** poussé sur `origin` |
| **Jalon cible** | **`V2-J3`** — Validation `LAZY-01` (Population fermée, Mass RP, Catch-Up, Sonde 6) & conformité silence `SFX-01` |
| **Budget VRAM additionnel** | **`0 Mo`** (100 % CPU) |
| **Adaptateurs VN** | Tous maintenus sur `NullAdapter` (Sprint 4 non démarré) |
| **Tests & couverture** | `35/35` tests `v2.0.0` verts (`91 %` couverture), `226/226` non-régression backend verts |

---

## 1. Apurement des 3 points de dette (`V2-J2` → `V2-J3`)

1. **Fin de l'« état d'urgence permanent » (`milestone_delta_threshold : 0.30 → 0.52`) :**
   * Plage OFAT réalignée sur `(0.38, 0.66)` dans `SimulationHyperparams`.
   * Contrôle `audit-civ01` (`20261125_064921_sprint2_civ01_audit`, 924 runs, `0,0 %` flagged) : densité de jalons passée de **`92,0 %` → `30,8 %`** (`1,33` à `1,75` jalons marquants par génération de 5 cycles), `46,40 ms` moy. CPU.
2. **Libellés 100 % français dans chroniques, cicatrices et récits de pôles :**
   * Mapping canonique `EVENT_KIND_LABELS_FR` (`accord commercial`, `querelle`, `purge`, `alliance`, `schisme`) appliqué dans `silent_simulator.py` et `chronicle_extractor.py` — zéro mot-clé anglais brut.
3. **Réouverture de `K = 3` (System 2) sous `bge-m3` à `bipolar_gain_kappa = 3.1` :**
   * `intelligence_thresholds` ajusté de `(0.28, 0.58)` → **`(0.28, 0.46)`**.
   * Contrôle `audit-cpu -Embedder bge_m3` (`20261125_064859_sprint1_cpu_calibration_bge_m3`, 5 220 runs, `0,0 %` flagged) : **`K = 3` passe de `5` → `1 615` tours** sur les 5 sondes (dont `551` sur Sonde 2 et `345` sur Sonde 5 dans son domaine), tout en préservant **100 % du décrochage `K = 1` de Daran** hors-domaine (`1 753 / 3 132` tours = `56,0 %`, inchangé) et le refus Sonde 1 (`Δθ = -0,672`).

---

## 2. Architecture Sprint 3 (`LAZY-01` + Amendement Population Fermée & `SFX-01`)

| Module | Rôle & Garanties |
| :--- | :--- |
| **`backend/memory/latent_population.py`** | Population latente fermée par cellules disjointes `(zone_id, faction_id, stratum)` à **effectifs entiers `N`** (`PoolExhaustedError` si `N = 0`, zéro spawn *ex nihilo*, conservation exacte). Dualité **Fluide / Particule** (`project_ephemeral_crowd` Mass RP à `0` décrément vs `crystallize_from_pool` irréversible `P53` avec anti-clonage). Mise en veille **`dormant`** (`0` token prompt, `0` calcul par tour mort), déclencheurs de réveil (`relational_edge_trigger`, `stratum_mobilization`, `explicit_mention`) et **rattrapage paresseux au réveil** (`wake_with_lazy_catchup`) en 1 passe CPU déterministe (dérive climatique freinée par `(1 - ρ_k)` + chocs discrets + mise sous tension d'arêtes + SHA-256). |
| **`backend/memory/mention_detector.py`** | Détection NFKD insensible aux accents/casse (`[[wikilinks]]`, noms, lignées, `stage_cue: enter`, alias de lieux) en `< 1 ms` CPU sur 500 mots / 50+ entités. |
| **`backend/memory/epistemic_rag.py`** | Retriever LanceDB plafonné par `regime.rag_top_k` (`K=1 → 1`, `K=2 → 3`, `K=3 → 6`) et `history_turns`, re-classant les souvenirs selon leur résonance cosinus avec le sous-espace actif `S(T)`. |
| **`backend/memory/lazy_hydrator.py`** + `prompt_builder.py` | **Niveau 1** (`resolve_indirect_mentions`) : encarts `<= 40 tokens` (0 appel LLM, 0 mutation) injectables dans `PromptBuilder` (Bloc 3). **Niveau 2** (`materialize_entity` + `LAZY_MATERIALIZATION_GBNF` + `materialize_into_world_state`) : promotion immuable `P53` préservant strictement les 7 axes/poids/densités/`I_0`, précédée du rattrapage au réveil si `dormant`. |
| **`backend/multimodal/sfx_dispatcher.py`** + `sfx_manifest.json` | Liste blanche physique fermée (`8` tags), **silence par défaut** sur cues poétiques/inconnus (`sfx_suppressed`), nuance `gain` / `lowpass_hz` découplée, cooldown par tag & global, vérification physique des fichiers audio. |
| **`backend/audit/probes/lazy_hydration.py`** + `triage.py` + `sprint3_lazy01_audit.yaml` | Sonde 6 (`lazy_hydration`) active en 3 tours, prédicat `lore_encyclopedia_dump`, et campagne CPU `audit-lazy01` (`516` runs en `1,13 s`, archivée dans `tech_specs/audit/v2/sprint_3_lazy01/`). |

---

## 3. Résultats Audit Sprint 3 (`20261125_065008_sprint3_lazy01_audit`)

* **Invariants :** conservation `N` = **`100 %`**, figurant éphémère 0 décrément = **`100 %`**, 0 calcul dormant = **`100 %`**, silence SFX = **`100 %`**.
* **Métriques :** taux de réveil = **`83,1 %`**, dérive poids au rattrapage = **`0,0563`**, variation alignement au réveil = **`0,0009`** (hystérésis éthique intacte), arêtes tendues = **`100 %`**, foule mobilisée = **`47,3 %`**, taille encart Niveau 1 = **`37,0 tokens`** (`p95 = 38 <= 40`), durée cycle = **`1,76 ms`**.
* **Coutures :** `lazy_wake_threshold` classé **`SEAM_CRITICAL`**, `weight_lr` classé **`FORTE_INFLUENCE`** (`12/12`, `SNR = 8,92`).
* **Pack consolidé :** [TRANSMISSION_LATEST.md](../../audit/v2/TRANSMISSION_LATEST.md).
