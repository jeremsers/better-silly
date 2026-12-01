# TEST REPORT — SPRINT 4 (`v2.1.0`) — ACTIVATION STEERING & BLIND A/B UNIFIÉ (`V2.1-J4`)

| Indicateur | Valeur |
| :--- | :--- |
| **Date d'exécution** | 2026-12-01 |
| **Frontières AST (`scripts/check_boundaries.py`)** | **`0` violation** (`68` fichiers `packages/`, `30` fichiers `apps/`) |
| **Suite `tests/packages/`** | **`29 / 29` PASS** (`6,98 s`, `0 Mo` VRAM) |
| **Suite `v2.0.0 / v2.1` + couverture** | **`70 / 70` PASS** (`31,78 s`, `0 Mo` VRAM) |
| **Couverture `packages/cognitive_core/`** | **`95,2 %`** (`979 / 1028` statements — `>= 90 %` maintenu) |
| **Couverture `packages/llm_runtime/steering*`** | `steering.py` **`87 %`**, `steering_mapper.py` **`82 %`** |
| **Non-régression backend complète** | **`269 / 269` PASS** (`65,77 s`, `0` échec, **`SCHEMA_VERSION == 4`**) |
| **Frontend TypeScript (`tsc --noEmit`)** | **`0` erreur** |
| **Frontend Vitest (`npm test`)** | **`100 / 100` PASS** (`25` fichiers en `21,02 s`) |
| **Profils `dry-run`** | **`11 / 11` profils YAML VALIDÉS** (dont `v21_sprint4_steering_blind_ab.yaml`) |
| **Campagne LLM `audit-v21-s4` (`gemma-4` + `bge-m3`)** | **`24 / 24` runs (`78` tours en `137,61 s`, `0` flaggé, arrêt propre `llama-server`)** |
| **Hygiène LLM (`78` tours)** | **`0` fuite thought · `0` vide · `0` non clos · `0` troncature · `0` violation GBNF** |
| **Intégrité Blind A/B (`blind_ab.py`)** | **`12` duels (`6` Volet A + `6` Volet B) · `L/R = 0.50` · `0` fuite d'anonymisation** |

---

## 1. Nouveaux Tests Sprint 4 (`STEER-01.1` à `STEER-01.3`, `0 Mo` VRAM)

| Fichier de test | Ticket | Tests | Statut |
| :--- | :--- | :--- | :--- |
| `tests/packages/test_steering_adapter.py` | `STEER-01.1` / `01.2` | `4` | **PASS** (`NullSteerer` 0 champ, rejet déterministe budget L1, `LlamaCppConnector` + GBNF + temp `<= 0.85`, vérification & détection d'altération SHA-256 sur `manifest.json`) |
| `tests/packages/test_steering_coupling.py` | `STEER-01.3` | `3` | **PASS** (bornage L1 sous stress, déterminisme exact, monotonie vis-à-vis de $\Delta_\theta$, `hot_dissonance`, $\Delta_{\text{act}}$ et `lying_friction_cost`, `0` contournement GBNF, `0` fuite technique) |

---

## 2. Contrôle Blind A/B & Hygiène LLM (`20261201_034902_v21_sprint4_steering_blind_ab` — Rideau Fermé)

| Contrôle | Résultat |
| :--- | :--- |
| **Runs exécutés / Flaggés** | `24 / 24` PASS (`0` flaggé, `0,0 %`) |
| **Tours LLM `gemma-4` évalués** | `78` tours |
| **Fuites `<\|channel>thought`** | **`0`** |
| **Réponses vides / Tours non clos / Troncatures mi-mot** | **`0` / `0` / `0`** |
| **Violations GBNF** | **`0`** |
| **Arrêt propre `llama-server` (`finally`)** | **Confirmé** (PID `27900` terminé, `0` processus en écoute sur `:8080`) |
| **Équilibre Blind A/B Gauche/Droite (`L/R`)** | **`0.50`** (`Volet A = 0.50`, `Volet B = 0.50`) |
| **Fuites d'anonymisation (`verify_blind_anonymization`)** | **`0`** |
| **Empreinte SHA-256 paquet aveugle** | `e61a8d0fb2f9d53fb6f31462da5d98fb63d987a9d68e7cd176a3abd927433c02` |
