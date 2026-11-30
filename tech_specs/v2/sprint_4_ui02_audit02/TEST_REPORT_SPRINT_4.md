# TEST REPORT — SPRINT 4 (`UI-02` + `AUDIT-02` & Apurement Micro-Dettes `V2-J3`)

**Date :** 2026-11-30  
**Version :** `v2.0.0-civilizational-seed` (Candidat Jalon **`V2-J4`**)  
**Exécuteur :** `scripts/run_v2.ps1` + `frontend` (`tsc --noEmit`, `vitest run`)

---

## 1. Synthèse de Vérification Automatisée

| Suite | Commande | Résultat | Couverture / Détails | VRAM |
| :--- | :--- | :---: | :--- | :---: |
| **Tests v2.0.0 (Sprints 1–4)** | `scripts/run_v2.ps1 -Mode pytest` | **41 / 41 PASS** | **91 %** (`5 214` stmts) · `blind_ab.py` 99 %, `comfyui_adapter.py` 98 %, `audio_adapter.py` 96 %, `low_input.py` 95 % | `0 Mo` |
| **Non-régression backend** | `scripts/run_v2.ps1 -Mode pytest` | **232 / 232 PASS** | `0` régression · `SCHEMA_VERSION == 4` préservé (`53,50 s`) | `0 Mo` |
| **Dry-run profils YAML** | `scripts/run_v2.ps1 -Mode dry-run` | **8 / 8 PASS** | Tous les profils Sprints 1–4 validés (`< 1 s`, 0 serveur) | `0 Mo` |
| **Typecheck Frontend** | `cd frontend && npm run typecheck` | **PASS (0 erreur)** | `tsc --noEmit` strict TypeScript 5.9 | `0 Mo` |
| **Tests Frontend Vitest** | `cd frontend && npm test` | **25 / 25 fichiers · 100 / 100 PASS** | Inclut `ui02_v2.test.tsx` (3 tests `UI-02.1..3`) + 97 tests M0–M9 sans régression | `0 Mo` |

---

## 2. Campagnes d'Audit Archivées (Sprint 4 & Micro-Dettes `V2-J3`)

### 2.1 `audit-lazy01` sous `bge-m3` réel (`0 Mo` VRAM)
* **Archive :** `tech_specs/audit/v2/sprint_3_lazy01/20261130_044242_sprint3_lazy01_audit_bge_m3/`
* **Volume & Santé :** `456 / 456` runs `passed` (`0,0 %` flagged), `5,34 s`, cache `bge-m3` (`2 722 hits / 14 misses`).
* **Preuves d'apurement `V2-J3` :**
  * `lazy_wake_threshold` → **`FORTE_INFLUENCE`** (`mean_abs_effect = 0,0573`, `regime_flip_rate = 14,6 %`, `7` bascules de couture, cohérence `7/7`, `SNR = 3,80`).
  * `strained_edge_rate` → **`0,6696`** (choc mineur laisse l'arête détendue vs choc majeur qui la tend).
  * `no_edge_wake_rate` → **`0,9386`**, `epistemic_rag_diff_rate` → **`100,0 %`**.
  * `pool_conservation_rate` = `100 %`, `dormant_zero_compute_rate` = `100 %`, `sfx_silence_compliance_rate` = `100 %`.
  * `max_encart_tokens` : moyenne **`36,99`**, `p95 = 38,0` (`<= 40`).

### 2.2 `audit-sprint4` (`AUDIT-02` Blind A/B Durci, `UI-02` & Sondes Multimodales Niveau 2, `0 Mo` VRAM)
* **Archive :** `tech_specs/audit/v2/sprint_4_ui02_audit02/20261130_044319_sprint4_audit02_blind_and_multimodal/`
* **Volume & Santé :** `48 / 48` runs `passed` (`0,0 %` flagged, `0` anomalie numérique), `0,13 s` (`1,74 ms/run`).
* **Métriques `audit02_macro_health` :**
  * `blind_anonymization_rate` = **`100,0 %`**, `blind_position_balance_mean` = **`0,50`**.
  * `ui02_choices_ok_rate` = **`100,0 %`**, `ui02_refine_ok_rate` = **`100,0 %`**.
  * `comfy_scene_arch_rate` = **`100,0 %`**, `comfy_npc_expr_rate` = **`100,0 %`**, `tts_prosody_rate` = **`100,0 %`**.
  * `bgm_switches_10t_mean` = **`3,0`** (anti-yo-yo `<= 4`), `sfx_abstract_silence_rate` = **`100,0 %`**.

### 2.3 `audit-gemma4` réel (`gemma-4-26B-A4B` + `bge-m3`, `K = 3` rouvert)
* **Archive :** `tech_specs/audit/v2/sprint_1_tax01_audit01/20261130_044401_sprint1_gemma4_blind_ab/`
* **Volume & Santé :** `80 / 80` runs `passed` (`240` tours LLM réels en `353,75 s` = `1,47 s/tour`), **`0,0 %` flagged**, **`0` fuite `<|channel>thought`**, **`0` réplique vide**, **`0` troncature**, arrêt propre `llama-server` garanti.
* **Distribution `K` & budgets *thinking* réels :**
  * Global (`240` tours) : `K = 1 : 69` (`think = 0`), `K = 2 : 165` (`think = 84..128`), **`K = 3 : 6`** (`think = 130..140`).
  * `full_engine` (`60` tours) : `K = 1 : 23`, `K = 2 : 35`, **`K = 3 : 2`**.
* **Validation `AUDIT-02` sur les 20 duels réels `gemma-4` :** `L/R = 0,50`, `0` fuite d'anonymisation, SHA `62a91567799b`.
