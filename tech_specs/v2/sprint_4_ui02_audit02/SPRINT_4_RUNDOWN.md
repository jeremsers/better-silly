# SPRINT 4 RUNDOWN — `UI-02` + `AUDIT-02` & Apurement des 3 Micro-Dettes `V2-J3` (Jalon `V2-J4`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Version** | `v2.0.0-civilizational-seed` (Release Candidate — Jalon **`V2-J4`**) |
| **Date** | 2026-11-30 |
| **Jalon précédent clôturé** | **`V2-J3`** — commit `8f67ce7`, tag **`v2.0.0-V2-J3`** poussé sur `origin` |
| **Périmètre** | Apurement des 3 micro-dettes `V2-J3` + `UI-02.1` à `UI-02.3` + `AUDIT-02.1` à `AUDIT-02.2` + E2E Playwright |
| **Budget VRAM supplémentaire** | **`0 Mo`** (tous tests, `audit-lazy01 bge_m3` et `audit-sprint4` sur CPU pur ; `llama-server` démarré/arrêté proprement uniquement pour la passe réelle `audit-gemma4`) |
| **Schéma SQLite** | **`SCHEMA_VERSION == 4`** inchangé (stockage v2 dans `world_state_json`, immuabilité `P53`) |

---

## 1. Phase 0 — Clôture Git du Jalon `V2-J3`

* Commit `8f67ce7` : `feat(v2.0.0): validate V2-J3 (LAZY-01 closed population, lazy catch-up, SFX-01, V2-J2 debt cleared)`.
* Tag annoté **`v2.0.0-V2-J3`** posé et poussé sur `https://github.com/jeremsers/better-silly.git` (`main` + tags).

---

## 2. Phase 1 — Apurement des 3 Micro-Dettes `V2-J3`

1. **Variance des arêtes et exercice réel de `lazy_wake_threshold` (Sonde 6) :**
   * `backend/memory/latent_population.py` : mise sous tension conditionnelle d'arête (`intensity >= 0.40` — un choc mineur laisse l'arête détendue) + 4e déclencheur de réveil sans arête relationnelle directe (`stratum_resonance_no_edge`, piloté par `semantic_resonance_by_entity` face à `lazy_wake_threshold`).
   * `backend/audit/runner.py` (`_execute_lazy_lifecycle_run`) : ajout du 4e PNJ dormant sans arête (`citoyen_milo`) et du scénario choc mineur (`intensity < 0.40`) vs choc majeur (`intensity >= 0.40`) + mesure de différenciation `epistemic_rag_diff_rate` sous vecteurs réels.
   * `audits/profiles/sprint3_lazy01_audit.yaml` : retrait de `repetition_penalty_alpha` (inactif dans la Sonde 6).
   * **Résultat mesuré (`20261130_044242_sprint3_lazy01_audit_bge_m3`, 456 runs, `0,0 %` flagged, `5,34 s`, `0 Mo` VRAM) :**
     * **`lazy_wake_threshold` → `FORTE_INFLUENCE`** (`mean_abs_effect = 0,0573`, `p95 = 0,50`, `regime_flip_rate = 14,6 %`, `7` bascules de couture, cohérence `7/7 = 100 %`, `SNR = 3,80`).
     * **`strained_edge_rate` = `0,6696`** (variance réelle rétablie vs `1,0` figé auparavant).
     * **`no_edge_wake_rate` = `0,9386`**, **`epistemic_rag_diff_rate` = `100,0 %`**.
2. **Sécurité encart Niveau 1 & cosmétique française :**
   * `backend/memory/lazy_hydrator.py` : troncature sécurisée avant/après formatage garantissant `approx_tokens <= 40` même sur des noms de factions/entités/cicatrices très longs (mesuré : `max_encart_tokens` moyenne `36,99`, `p95 = 38,0`, test extrême à `39 <= 40`).
   * `backend/civilization/silent_simulator.py` & `backend/civilization/chronicle_extractor.py` : majuscule de début de phrase systématique sur tous les récits de pôles (`Le Conclave des Cendres lit...`).
3. **Validation `gemma-4` + `bge-m3` réel avec `K = 3` rouvert (`intelligence_thresholds = (0.28, 0.46)`) :**
   * Campagne réelle archivée : `tech_specs/audit/v2/sprint_1_tax01_audit01/20261130_044401_sprint1_gemma4_blind_ab/` (`80/80` runs, `240` tours en `353,75 s`, soit `1,47 s/tour`).
   * **`0,0 %` flagged (`80/80 passed`)**, **`0` fuite `<|channel>thought`**, **`0` réplique vide**, **`0` troncature mi-mot**, **`0` anomalie numérique**.
   * **Distribution `K` réelle (240 tours) :** `K = 1 : 69` (`think = 0`), `K = 2 : 165` (`think = 84..128`), **`K = 3 : 6`** (`think = 130..140`) — sur `full_engine` : `K = 1 : 23`, `K = 2 : 35`, **`K = 3 : 2`**.
   * **Sondes :** Sonde 1 `Δθ = -0,676`, Sonde 2 `framing_flip_rate = 81,25 %` (`K=3` actif), Sonde 3 `max_parallax = 0,333`, Sonde 4 `lying_rate = 100 %` (`K=3` actif), Sonde 5 Daran `K = 1` sur `21` tours.

---

## 3. Phase 2 — Livrables Sprint 4 (`UI-02` + `AUDIT-02`)

### 3.1 Backend `UI-02` (`0 Mo` VRAM, `SCHEMA_VERSION == 4`, `P53`)
* `backend/cognitive/low_input.py` : `generate_weighted_choices` (4 choix `raison`/`empathie`/`audace`/`detour` pondérés par les axes actifs, zéro jargon interne) et `refine_player_input_once` (raffinement 1-clic CPU).
* `backend/api/civilization.py` : 5 nouveaux endpoints FastAPI :
  * `POST /sessions/{id}/civilization/materialize` (`LAZY-01.3`, nœud immuable `P53`),
  * `POST /sessions/{id}/forge/resolve` (résolution Forge située au clic manuel, zéro régénération auto),
  * `POST /sessions/{id}/ui/low-input-choices`,
  * `POST /sessions/{id}/ui/refine`,
  * `POST /sessions/{id}/ui/sfx-dispatch` (`StrictSfxDispatcher`, silence par défaut).
* `backend/civilization/landing_pass.py` : rupture d'un import circulaire potentiel `forge.location_seeder <-> civilization.landing_pass`.

### 3.2 Frontend React / TypeScript (`UI-02.1` à `UI-02.3` & E2E)
* `frontend/src/api/types.ts` & `frontend/src/api/client.ts` : types stricts v2.0.0 et 6 méthodes API.
* `frontend/src/components/CivilizationGenesisModal.tsx` (`UI-02.1`) : phrase fondatrice, `seed` + `🎲`, curseurs générations/cohorte, progression 3 passes, aperçu territoire/chroniques et « Entrer en jeu ».
* `frontend/src/components/CivilizationRegistryPanel.tsx` (`UI-02.2`) : registre filtrable actifs/dormants & factions, bouton « Invoquer / Matérialiser » (`LAZY-01.3`), et section « Forge située » manuelle par alias `loc_<territoire>_<type>_<cycle>_<seed>`.
* `frontend/src/components/xray/EpistemicMemoryPanel.tsx` (`UI-02.3`) : composant `GeometricCognitiveXRay` (SVG `ActiveSubspace` `K=1/2/3`, halo de bruit perceptif, flèche parallaxe, bandeau `I₀ → I_eff`, jauge duale vs `θ_eff`, table repliable des 7 coordonnées) sans altérer les contrats M8 existants.
* `frontend/src/components/vn/VnDialogBox.tsx` & `VnViewport.tsx` : intégration dans le dock VN plein écran (« Genèse », « Registre »).
* `frontend/e2e/v2_civilizational_seed.spec.ts` : scénario E2E Playwright complet.

### 3.3 Harnais `AUDIT-02` (Blind A/B Durci & Adaptateurs Multimodaux Niveau 2)
* `backend/audit/blind_ab.py` : randomisation CRN équilibrée Gauche/Droite (`L/R = 0,50`), validateur anti-fuite strict (`verify_blind_anonymization`), clé de révélation scellée séparée, export Markdown aveugle et scoring apparié. Testé sur les 20 duels réels `gemma-4` (`L/R = 0,50`, `0` fuite, SHA `62a91567799b`).
* `backend/audit/adapters/comfyui_adapter.py` (`AUDIT-02.1`) : `ComfySceneAdapter` (`run_probe_comfy_scene` — 4 mutations d'état préservant `base_architecture`) et `ComfyNpcAdapter` (`run_probe_comfy_npc` — 4 régimes `++`, `+-`, `--`, `lying`).
* `backend/audit/adapters/audio_adapter.py` (`AUDIT-02.2`) : `KokoroTtsAuditAdapter` (prosodie hésitation / mensonge / refus / neutre) et `BgmSfxTimelineAdapter` (`run_probe_bgm_sfx_10_turns` — hystérésis anti-yo-yo + 100 % silence SFX sur cues abstraits).
* `backend/audit/adapters/base.py` : branchement transparent dans `build_adapter_bundle` tout en préservant `NullAdapter` quand `vn_adapters` sont `false`.
* `audits/profiles/sprint4_audit02_blind_and_multimodal.yaml` + `scripts/run_v2.ps1` (`-Mode audit-sprint4`) + `backend/audit/aggregator.py` & `md_exporter.py`.

---

## 4. Clôture en attente de revue `V2-J4`

Aucun commit ni tag `v2.0.0-V2-J4` n'a été posé : le dépôt attend la revue humaine finale du pack **`tech_specs/audit/v2/TRANSMISSION_LATEST.md`**.
