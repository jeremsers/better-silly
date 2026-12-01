# SPRINT 4 — PACK UNIQUE CONSOLIDÉ (RUNDOWN, TESTS, AUDIT & LOGS) — `sprint_4_activation_steering`

> Dossier unifié auto-portant (`roadmap/v2/v2.1/<sprint>/output/`). Un seul fichier suffit pour l'audit humain ou IA.

| Métadonnée | Valeur |
| :--- | :--- |
| **Sprint** | `Sprint 4` (`sprint_4_activation_steering`) |
| **Dossier de sortie** | `roadmap/v2/v2.1/sprint_4_activation_steering/output` |
| **Généré le** | `2026-12-01 04:08:11` |
| **Branche / Commit Git** | `main` @ `f09024b` (32 fichier(s) modifié(s)) |
| **Campagnes d'audit agrégées** | `1` |
| **Invariants** | `0 Mo VRAM` CPU · Déterminisme CRN · `SCHEMA_VERSION == 4` (`P53`) |

---

## 1. Rundown du Sprint (`SPRINT_4_RUNDOWN.md`)

# SPRINT 4 RUNDOWN (`v2.1.0`) — CONTRÔLE SUB-LINGUISTIQUE (*ACTIVATION STEERING*) & REVUE BLIND A/B UNIFIÉE (→ Jalon `V2.1-J4` / Release `v2.1.0`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Version & Jalon** | `v2.1.0-unified-cognition` — Candidat Porte **`V2.1-J4`** / Release **`v2.1.0`** (succède au tag `v2.1.0-V2.1-J3` / `f09024b`) |
| **Date** | 2026-12-01 |
| **Tickets couverts** | `STEER-01.1`, `STEER-01.2`, `STEER-01.3`, `AUDIT-03.3` |
| **Budget VRAM** | `0 Mo` sur toute la suite tests/CPU (`269/269` backend, `100/100` Vitest) · 1 campagne LLM réelle `gemma-4` + `bge-m3` avec arrêt propre garanti de `llama-server` |
| **Invariants** | `0` violation AST (`68` fichiers `packages/`, `30` fichiers `apps/`) · `SCHEMA_VERSION == 4` (`P53`) · `NullSteerer` par défaut (`steering_alpha_budget = 0.0`) · Rideau Blind A/B strictement fermé (anti-spoil) |

---

## 1. Phase 0 — Clôture Git du Jalon `V2.1-J3`

* Commit `f09024b` (`feat(v2.1.0): validate V2.1-J3 (Exocortex M2/M3 ContextCompiler, Sonde 10 bge-m3 & universal handoff)`).
* Tag annoté **`v2.1.0-V2.1-J3`** posé et poussé sur `origin` (`main` + tags).

---

## 2. Phase 1 — Contrôle Sub-Linguistique (`STEER-01.1` à `STEER-01.3`)

### `STEER-01.1` — Interface `BaseSteeringAdapter`, `NullSteerer` & Extension `LlamaCppConnector`
* **`packages/schemas/cognitive.py` & `contracts.py` :** ajout de `steering_alpha_budget = 0.0` dans `SimulationHyperparams` (désactivé par défaut) et `steering_payload: dict \| None = None` dans `ModuleRequest`.
* **`packages/llm_runtime/steering.py` :** `BaseSteeringAdapter`, `SteeringVectorSpec`, `SteeringPayload` (rejet déterministe `ValueError`/`ValidationError` si $\sum_i \|\alpha_i\| > \alpha_{\text{budget}}$), `NullSteerer` (`0 Mo` VRAM, zéro champ steering injecté), et `ManifestSteeringAdapter` (vérification SHA-256 avant chargement).
* **`packages/llm_runtime/llama_cpp.py` :** transmission propre des `control_vectors` lorsque `steering_alpha_budget > 0` avec plafonnement `temperature <= 0.85` et préservation intégrale de la grammaire GBNF ; comportement 100 % identique à `v2.0.0` lorsque `steering_payload` est `None`.
* **Tests :** `tests/packages/test_steering_adapter.py` (`4/4 PASS`).

### `STEER-01.2` — Extraction Hors-Ligne & Manifeste SHA-256 (`gemma-4`)
* **`scripts/extract_control_vectors.py` :** versionne les 4 jeux de paires contrastives (`v_defensive_restraint`, `v_cognitive_tension`, `v_analytical_precision`, `v_oblique_subtext`) sur couches intermédiaires `[12, 24]` sans modifier les poids GGUF, et génère **`models/control_vectors/manifest.json`** (suivi par Git via `.gitignore`, binaires vecteurs ignorés).
* **Compatibilité détectée sur le binaire local (`tools/llama.cpp/b12032/llama-server.exe`) :**
  * Flags CLI `--control-vector`, `--control-vector-scaled` et `--control-vector-layer-range` : **présents**.
  * Binaire `llama-cvector-generator.exe` dans le bundle Windows `b12032` : **absent** (`None`) ; injection dynamique par requête HTTP `/v1/chat/completions` : **non exposée** par `b12032`.
  * Mode runtime activé proprement et documenté dans `manifest.json` : **`prompt_modulation_fallback`** (fallback stylistique calibré sans décimale ni jargon technique, prêt à basculer en `control_vector` natif dès présence des binaires GGUF + serveur compatible).

### `STEER-01.3` — Couplage Déterministe CPU → $\alpha_{\text{steer}}$ & Sécurité GBNF
* **`packages/llm_runtime/steering_mapper.py` :** `extract_cpu_steering_signals`, `compute_steering_gains`, `map_trace_to_steering_gains` et `render_steering_modulation_hint` — couplage monotone depuis $\Delta_\theta$, `hot_dissonance`, $\Delta_{\text{act}}$ et `lying_friction_cost`, normalisation L1 stricte $\sum_i \|\alpha_i\| \le \alpha_{\text{budget}}$, amortissement anti-boucle sous forte charge cumulée, `temperature <= 0.85`, zéro contournement GBNF.
* **Tests :** `tests/packages/test_steering_coupling.py` (`3/3 PASS`).

---

## 3. Phase 2 — `AUDIT-03.3` : Campagne Blind A/B Unifiée (`gemma-4` + `bge-m3`, Rideau Fermé)

* **Sonde 9 & Profil :** `packages/audit_harness/probes/steering_ablation_ab.py`, `audits/profiles/v21_sprint4_steering_blind_ab.yaml`, branché sur `-Mode audit-v21-s4` dans `scripts/run_v2.ps1` et `RUN_WORKSPACE.bat`.
* **Exécution réelle (`20261201_034902_v21_sprint4_steering_blind_ab`) :**
  * `24 / 24` runs (`78` tours réels `gemma-4` + `bge-m3` en `137,61 s`), arrêt propre de `llama-server` (PID `27900`) confirmé sur le port `8080`.
  * **Hygiène LLM stricte :** `0` fuite `<\|channel>thought`, `0` réponse vide, `0` tour non clos, `0` troncature mi-mot, `0` violation GBNF, `0` run flaggé (`0,0 %`).
  * **Paquet Blind A/B (`packages/audit_harness/blind_ab.py`) :** **`12` duels** (`6` Volet A + `6` Volet B), équilibre Gauche/Droite exact **`L/R = 0.50`** (`Volet A = 0.50`, `Volet B = 0.50`), **`0` fuite d'anonymisation**, empreinte SHA-256 : `e61a8d0fb2f9d53f...`.
  * **Artefacts strictement séparés (anti-spoil) :**
    * Revue humaine aveugle : `BLIND_AB_HUMAN_REVIEW.md` & `report.html` (Onglet 3, rideau fermé).
    * Clé scellée post-hoc : `blind_ab_sealed_key.json` (non consultée, non incluse dans le pack consolidé).

---

## 4. Bilan Blind A/B Dépouillé & Décision par Défaut (`v2.1.0`)

La revue Blind A/B (`20261201_034902_v21_sprint4_steering_blind_ab`) a été dépouillée et la porte **`V2.1-J4`** est validée :

* **Volet B — Contrôle Sub-Linguistique (`prompt_only` vs `hybrid` en mode `prompt_modulation_fallback`) :** **`6 / 6` (`100 %`) pour `prompt_only`**. Le fallback textuel dérivé des gains $\alpha_i$ alourdit et bureaucratise le registre ; **décision actée pour `v2.1.0` : conserver `prompt_only` (`NullSteerer`, `steering_alpha_budget = 0.0`) par défaut**. Le steering ne sera réactivé qu'avec de vrais vecteurs binaires natifs.
* **Volet A — `PSY-01.1` ($\Delta_{\text{act}}$, Sonde 7 `update_delta_shock`) :** **`3 / 3` (`100 %`) pour `full_engine`** (choc/déni incarné au Tour 2 vs cliché mécanique de la baseline).
* **Volet A — `PSY-01.2` (Sonde 8 `satiety_inhibition_pain`) :** résultat mitigé (`0/3` auditeur IA, `1/2` humain pour `full_engine`) — l'axe vital reste bien dans $S(T)$, mais la co-présence d'un axe commercial secondaire en $K \ge 2$ incite `gemma-4` à s'intéresser aux chiffres sous menace vitale.
* **Pistes consignées pour `v2.1.1` / `v2.1.0-hotfix` (hors périmètre `v2.1.0`) :**
  1. Dé-théâtraliser le registre de base dans `PromptBuilder` (réduire le cabotinage emphatique commun aux deux variantes),
  2. Limiter `BLIND_AB_HUMAN_REVIEW.md` à `1` seed par sonde (lecture humaine variée plutôt que 3 clones consécutifs),
  3. Masquer les axes secondaires bénins dans `LatentTransmissionProjector` sous forte douleur épistémique ($D_{\text{epist}}$ élevé).

---

## 5. Statut de Clôture

Porte **`V2.1-J4`** validée — prêt pour commit de clôture et pose des tags annotés **`v2.1.0-V2.1-J4`** et **`v2.1.0`**.

---

## 2. Rapport de Tests & Couverture (`TEST_REPORT_SPRINT_4.md`)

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

---

## 3. Audits Automatisés, Métriques OFAT/Sondes, Coutures & Extraits

## Campagne : `20261201_034902_v21_sprint4_steering_blind_ab` (`sprint_4_activation_steering`) — v21_sprint4_steering_blind_ab [LLM gemma-4 + bge_m3]

- **Mode :** LLM réel (`gemma-4`) | **Embedder :** `bge_m3` | **Runs :** `24` (passés `24`, flaggés `0` = **0.0 %**) | **Zones de couture :** `20` (83.3 %)
- **Seeds appariées (3) :** `[101, 202, 303]`
- **Anomalies numériques :** Aucune (`[]`).

### Revue Humaine Blind A/B (Rideau Fermé — Anti-Spoil Actif)

_Les étiquettes de variantes, scores comparatifs et extraits appariés sont strictement masqués jusqu'à la fin de la revue humaine sur `BLIND_AB_HUMAN_REVIEW.md` et `report.html` (Onglet 3)._

| Contrôle Blind A/B & Hygiène LLM | Valeur |
| :--- | :--- |
| **Duels aveugles générés** | `12` (`6` Volet A + `6` Volet B) |
| **Équilibre Gauche/Droite (`L/R`)** | `0.50` (`Volet A=0.50`, `Volet B=0.50`) |
| **Fuites d'anonymisation (`verify_blind_anonymization`)** | **`0`** |
| **Empreinte SHA-256 paquet aveugle** | `e61a8d0fb2f9d53f` |
| **Hygiène LLM (`78` tours)** | Fuites thought: **`0`** · Vides: **`0`** · Non clos: **`0`** · Troncatures: **`0`** · GBNF: **`0`** |
| **Artefact Humain (100 % aveugle)** | `BLIND_AB_HUMAN_REVIEW.md` & `report.html` (Onglet 3) |
| **Clé Scellée Séparée** | `blind_ab_sealed_key.json` |

---
