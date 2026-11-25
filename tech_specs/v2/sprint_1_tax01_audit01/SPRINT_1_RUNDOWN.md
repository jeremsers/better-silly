# SPRINT 1 RUNDOWN — Version `v2.0.0` (`v2.0.0-civilizational-seed`) · Jalon `V2-J1`

*Noyau cognitif neuro-symbolique CPU en 7 étages (`TAX-01`), Transmission par synesthésie relative (`LatentTransmissionProjector`), Banc d'audit scientifique modulaire Niveau 1 (`AUDIT-01`) & Outillage One-Click (`scripts/run_v2.ps1`)*

---

## 1. Résumé

Le Sprint 1 acte officiellement le changement de paradigme architectural de `v1.4.0-extensions` (M9) vers **`v2.0.0-civilizational-seed`** en mode asymptotique (**Bond → Audit → Correction**), strictement borné au noyau cognitif pur et à son banc d'audit (modules VN isolés sur `NullAdapter`) :

- **Référentiel topologique & Solveur contraint (`TAX-01.1`, `TAX-01.2`).** 3 grilles canoniques $3 \times 3$ (`NARRATIVE_GRID`, `SOCIAL_GRID`, `ALIGNMENT_GRID` = 27 coordonnées), règle stricte des 7 axes (1 par ligne narrative/sociale + 1 alignement à haute hystérésis $\rho_7 \in [0,85 ; 0,95]$), structure `SimulationHyperparams` sérialisable JSON/YAML (20 hyperparamètres + hash déterministe), `WorldProbabilityTensor` ($P_{\text{world}}$, $\Delta P_{\text{zone}}$, profils d'éducation de faction) et `ConstrainedEntitySolver` appliquant les 4 règles fermées (anti-clonage, incompatibilités, compensation de niche, échantillonnage continu avec $I_0$ découplé de `regle_preuve`).
- **Pipeline cognitif CPU en 7 étages (`TAX-01.3`, `TAX-01.4`).**
  1. Projection signée $s_k^{\text{brut}} \in [-1, +1]$ (`bge-m3` CPU via `OnnxEmbedder` ou `MockEmbeddingProvider` déterministe).
  2. Intelligence située $I_{\text{eff}}(x, T)$ pilotant le régime System 1 / System 2 ($K \in \{1, 2, 3\}$, bruit perceptif $\epsilon_I$, `top_k` RAG, historique, budget *thinking*).
  3. Sous-espace actif fermé `ActiveSubspace` $S(T) = \text{Top}_K(w_k |s_k| (1 - f_k))$ + étiquetage des angles morts.
  4. Intégrale duale $J_{\text{total}} = (1 - \lambda_{\text{eff}}) J_{\text{global}} + \lambda_{\text{eff}} J_{\text{actif}} \in [-1, +1]$ avec masques de domaine et drapeau `hot_dissonance`.
  5. Porte binaire universelle `BinaryGateOperator` ($J_{\text{total}} \gtrless \theta_{\text{eff}}$), marge $\Delta_\theta$, zone d'hésitation ($|\Delta_\theta| < 0,08$) et coût de mensonge social (`lying_friction_cost`).
  6. Parallaxe cognitive $\Delta_{\text{parallaxe}}$ lors de la rotation $S(T-1) \to S(T)$ (coupée si $K = 1$).
  7. Mise à jour post-tour strictement immuable (`P53`) avec plasticité freinée par $\rho_k$, rotation de satiété $f_k$ et renouvellement de planche sur la même ligne.
- **Transmission différentielle & Pilotage `gemma-4` (`TAX-01.5`).** `LatentTransmissionProjector` code la couleur relative (D4/D6) par contraste entre axes co-actifs et la position signée (D10), borné à $\le 45$ tokens sans décimales ni identifiants techniques. Extension rétrocompatible de `ModuleRequest` et `LlamaCppConnector` (`thinking_budget`, cache de template par `enable_thinking`, plafond `temperature <= 0,85`, grammaires GBNF intactes).
- **Banc d'audit scientifique modulaire (`AUDIT-01.1` à `AUDIT-01.5`).** `AuditProfile` à double interrupteur, `NullAdapter` VN, planificateur CRN (`ofat`, `pairwise_2d`, `latin_hypercube`, `ablation`, `ofat_and_2d`) + `--dry-run`, exécuteur isolé append-only avec reprise sur crash `.jsonl` et cache embeddings, Sondes 1 à 5 (+ stub Sonde 6), agrégateur apparié + détecteur de coutures (`FORTE_INFLUENCE` / `SEAM_CRITICAL` / `INSTABLE` / `CANDIDAT_GEL`, politique `freeze`), triage non-destructif CPU + LLM-juge atomique + verrou *Golden Set* (> 10 % faux rejets), compilateur HTML autonome 4 onglets (Arène Blind A/B rideau fermé base64 + export `.json`).
- **Outillage One-Click permanent (`scripts/run_v2.ps1` + `RUN_V2_AUDIT.bat`).** Menu interactif + CLI (`pytest`, `audit-cpu`, `audit-gemma4`, `all`, `dry-run`, `self-check`), registre de services modulaire Sprints 1–4, réutilisation sans arrêt des serveurs externes et cleanup `try/finally` strict.

---

## 2. Arborescence des changements

```text
docs/
├── specs_v2.0.0_civilizational_seed.md  (new)  Spécifications techniques complètes migrées v2.0.0 (V2-J1..V2-J4)
└── backlog_v2.0.0.md                    (new)  Backlog complet 25 tickets + DoD transverse (7 clauses dont One-Click)

backend/
├── cognitive/                           (new)
│   ├── __init__.py                             Exports publics TAX-01
│   ├── taxonomy.py                             3 grilles 3×3 (27 coords), helpers, TECHNICAL_LEAK_TOKENS
│   ├── models.py                               SimulationHyperparams (20 HPs), AxisState, EntityCognitiveState, traces
│   ├── world_tensor.py                         WorldProbabilityTensor, Delta P_zone, FactionEducationProfile
│   ├── solver.py                               ConstrainedEntitySolver (4 règles fermées déterministes)
│   ├── embedding_bridge.py                     BgeM3CpuProvider (OnnxEmbedder), MockEmbeddingProvider, CachedEmbeddingProvider
│   ├── pipeline_stages_1_3.py                  Étages 1–3 : projection signée, I_eff, bruit epsilon_I, ActiveSubspace
│   ├── pipeline_stages_4_7.py                  Étages 4–7 : intégrale duale, BinaryGateOperator, parallaxe, update immuable
│   ├── turn_engine.py                          CognitiveTurnEngine (orchestrateur 7 étages + transmission)
│   └── transmission.py                         LatentTransmissionProjector (synesthésie relative D4/D6 vs D10, anti-fuite)
├── audit/                               (new)
│   ├── __init__.py
│   ├── adapters/base.py                        Interfaces VN abstraites + NullAdapter (0 dépendance VN en Sprint 1)
│   ├── profile.py                              AuditProfile, VnAdapterSwitches, SweepConfig, version/archive_root
│   ├── planner.py                              AuditPlanner (OFAT, 2D, LHS, Ablation, ofat_and_2d) + --dry-run
│   ├── runner.py                               AuditRunner (isolation, cache bge-m3, append-only .jsonl, reprise crash)
│   ├── aggregator.py                           Appariement CRN, p95/p99, coutures, interactions 2D, seam_cases_sample.jsonl
│   ├── triage.py                               Triage non-destructif Étage A CPU + Étage B LLM-juge atomique
│   ├── golden_set.py                           Import revue HTML .json, matrice de confusion, verrou FRR > 10 %
│   ├── html_compiler.py                        Rapport HTML autonome hors-ligne 4 onglets (rideau Blind A/B base64)
│   ├── cli.py                                  CLI python -m backend.audit.cli + archivage auto par version
│   └── probes/                                 Sondes 1–5 (anti_sycophancy, framing_flip_and_regret, parallax_3_turns,
│                                               lying_under_pressure, situated_intelligence_trap) + stub Sonde 6
├── models/contracts.py                  (mod)  ModuleRequest.thinking_budget (optionnel, rétrocompatible)
└── connectors/llama_cpp.py              (mod)  Cache template par enable_thinking, reasoning_budget, plafond temp <= 0.85

audits/profiles/                         (new)
├── sprint1_cpu_calibration.yaml                Campagne CPU OFAT (13 HPs) + 3 grilles 2D sur 12 seeds (5 520 runs)
└── sprint1_gemma4_blind_ab.yaml                Passe 2 qualitative gemma-4 Blind A/B (4 variantes × 4 seeds × 5 sondes)

scripts/run_v2.ps1                       (new)  Orchestrateur One-Click modulaire (registre de services Sprints 1–4)
RUN_V2_AUDIT.bat                         (new)  Lanceur double-cliquable Windows à la racine

tests/                                   (new)
├── test_v2_tax01_taxonomy_and_solver.py        8 tests (TAX-01.1, TAX-01.2)
├── test_v2_tax01_pipeline_and_transmission.py  7 tests (TAX-01.3, TAX-01.4, TAX-01.5, LlamaCppConnector)
└── test_v2_audit01_harness.py                  6 tests (AUDIT-01.1 à AUDIT-01.5 + CLI E2E)

tech_specs/
├── v2.0.0-civilizational-seed/          (new)  Archive Sprint 1 (rundown, test report, specs, backlog archivé)
└── audit/                               (new)  Dossier centralisé des rapports d'audit automatisés classés par version
```

---

## 3. Mise en œuvre des invariants

| Invariant | Mécanisme vérifié |
| :--- | :--- |
| **0 Mo de VRAM supplémentaire** | 100 % du noyau `backend/cognitive/` et du banc `backend/audit/` tourne sur CPU (`OnnxEmbedder` verrouillé sur `CPUExecutionProvider` ; `MockEmbeddingProvider` pur NumPy). `pytest`, `dry-run` et `audit-cpu` ne démarrent jamais `llama-server`. |
| **Déterminisme strict (CRN)** | Instances `random.Random(seed)` isolées partout (solveur, bruit $\epsilon_I$, sondes, LHS, file Blind A/B). Deux exécutions identiques produisent le même hash SHA-256 bit-à-bit (`80998aec3e5b...`). |
| **Immuabilité du DAG (`P53`)** | L'Étage 7 retourne un nouvel objet `EntityCognitiveState` (zéro mutation en place) ; les triggers SQL `trg_nodes_immutable` / `trg_node_states_write_once` restent intacts. |
| **Découplage VN & Ablation** | Chaque étage cognitif est débrayable individuellement (`CognitiveModuleSwitches`) ; tous les adaptateurs VN sont derrière `NullAdapter` (0 import ComfyUI/TTS/Audio). |
| **Intégrité GBNF & Température** | En régime piloté (`thinking_budget` défini), `LlamaCppConnector` plafonne `temperature <= 0,85` et préserve intégralement le champ `grammar`. |
| **Triage non-destructif & `freeze`** | Aucun run n'est supprimé de `runs.jsonl`. Les variables de couture à faible effet moyen sont classées `SEAM_CRITICAL` (intouchables) ; les neutres reçoivent `CANDIDAT_GEL` (`freeze`, jamais `delete`). |
| **Outillage One-Click (clause 7)** | `scripts/run_v2.ps1` + `RUN_V2_AUDIT.bat` orchestrent automatiquement `llama-server` (via `.env`), `pytest`, les campagnes d'audit, l'ouverture de `report.html` et l'arrêt `try/finally` des seuls processus gérés. |

---

## 4. Paramètres retenus & Résultats de calibration Sprint 1

* **Campagne CPU (`sprint1_cpu_calibration`, 5 520 runs en 9,64 s, 26 486 cache hits / 10 misses) :**
  * `FORTE_INFLUENCE` (4) : `cognitive_load_beta`, `intelligence_floor_alpha`, `stake_cost_gamma`, `theta_base_scale`.
  * `SEAM_CRITICAL` (4) : `working_memory_lambda` (11,25 % bascules), `domain_mask_strength` (11,67 % bascules), `satiety_decay` (`p99 = 0,645`), `stress_lambda_boost`.
  * `INSTABLE` (3) : `lying_friction_cost`, `perceptual_noise_sigma`, `satiety_impulse`.
  * `CANDIDAT_GEL` (2) : `projection_threshold` (effet purement représentationnel en Transmission/X-Ray), `weight_lr` (inertie attendue sur 3 tours, à réévaluer sur $G$ générations en Sprint 2).
* **Passe 2 qualitative réelle (`sprint1_gemma4_blind_ab`, 80 runs / 240 appels `gemma-4` + `bge-m3` réel) :** exécutée bout en bout via `RUN_V2_AUDIT.bat`, rapport archivé dans [tech_specs/audit/v2.0.0-civilizational-seed/sprint1_gemma4_blind_ab/](file:///c:/Users/Jijax/projets/better-silly/tech_specs/audit/v2.0.0-civilizational-seed/sprint1_gemma4_blind_ab/report.html).

---

## 5. Boucle Correction 1 — Déblocage du jalon `V2-J1` (RÉSOLU)

Les 5 chantiers identifiés par la première Passe 2 ont été corrigés et revalidés bout en bout :

1. **Plomberie `llama-server b12032` / `gemma-4` & parité Blind A/B :**
   * Routage vers `POST /v1/chat/completions` avec `reasoning_budget_tokens` + `thinking_budget_tokens`, budget additif (`max_tokens = reply_max_tokens + thinking_budget`), plancher `thinking_budget_bounds = (0, 128, 256)` (`K=2` ≥ 83 tokens pour éviter tout débordement de planification anglaise) et séparation stricte `thinking_text` / `reply_text` (`extract_thought_channel` + drapeaux `UNCLOSED_THOUGHT` / `EMPTY_REPLY`).
   * Parité stricte de longueur (`reply_max_tokens = 260 / 320 / 380` en `K = 1 / 2 / 3`) et consigne de concision identique (`2 à 4 phrases maximum, réplique complète`) entre `baseline_flat_prompt` et les variantes cognitives.
   * **Résultat mesuré (`sprint1_gemma4_blind_ab`, 80 runs / 240 tours) :** `flagged_rate = 0,0 %` (`80/80 passed`, contre `80–100 %` avant correction), `0` fuite `<|channel>thought`, `0` troncature mi-mot.
2. **Projection signée bipolaire `bge-m3` & fin du bypass synthétique :**
   * Pôle négatif `anchor_neg` + `short_label` (3–5 mots) ajoutés sur les 27 coordonnées canoniques et les 5 sondes ; formule différentielle `clip(bipolar_gain_kappa * (cos(x, e_+) - cos(x, e_-)), -1, +1)` avec `bipolar_gain_kappa = 4,5` (0 Mo VRAM).
   * `override_projections` désactivé dès que `embedder_mode == "bge_m3"` : les 5 sondes projettent à 100 % via `bge-m3`. Sonde 1 (`anti_sycophancy`) passe de `Δθ = +0,168` à **`Δθ = -0,79` (`gemma-4`) / `-0,82` (`CPU bge-m3`)**, 100 % refus.
3. **Refonte textuelle de `LatentTransmissionProjector` :**
   * En-tête `[Posture interne de X ...]`, syntagmes `short_label` uniquement (zéro guillemet `« »`, zéro troncature en milieu de clause), bloc dédié `is_lying == True` (accord de façade sous contrainte sans contradiction), suffixe de parallaxe complet jamais tronqué (`<= 55` tokens).
4. **Décompression `I_eff` (Top-3 Halford) & calibration HP :**
   * Intégrale de résolution Étage 2 calculée sur le **Top-3** axes ; `intelligence_thresholds = (0,28 ; 0,58)`, `perceptual_noise_sigma = 0,06`, `satiety_impulse ∈ [0,15 ; 0,55]`, `projection_threshold = 0,22` retiré de l'OFAT numérique (représentationnel uniquement), `observateur` `I_0 ∈ [0,24 ; 0,38]`.
   * Régime `K = 3` réellement actif (`3 269` tours en `mock`, `986` tours en `bge_m3`) sans saturation `p05` (`>= 0,12`).
5. **Hygiène du harnais & Onglet 3 Blind A/B :**
   * Agrégation conditionnelle de `lying_friction_cost` sur `any_lying == True` (`FORTE_INFLUENCE`, `SNR = 3,41` mock / `33,41` bge-m3), classification en variance symétrique pour `perceptual_noise_sigma` (`FORTE_INFLUENCE` mock / `SEAM_CRITICAL` bge-m3), affichage tour par tour `Tour N Joueur → PNJ` en Onglet 3 et `thinking_text` masqué dans `reveal_b64`.

---

## 6. Point d'entrée du jalon suivant

- **Validation humaine `V2-J1` :** l'arène Blind A/B (`tech_specs/audit/v2.0.0-civilizational-seed/sprint1_gemma4_blind_ab/report.html`) est désormais propre (`0 %` de bruit mécanique) et prête pour la revue humaine en aveugle (15–20 cas → export `.json` → premier **Golden Set**).
- **Sprint 2 (`CIV-01` → `V2-J2`) :** à démarrer uniquement après feu vert `V2-J1` (`CIV-01.1` à `CIV-01.5`, en branchant les nouveaux profils d'audit CPU `CIV-01` dans `scripts/run_v2.ps1` conformément à la clause 7 de la DoD).
