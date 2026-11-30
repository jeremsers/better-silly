# SPRINT 2 RUNDOWN — `v2.0.0-civilizational-seed` (Genèse Civilisationnelle `CIV-01` → Jalon `V2-J2`)

| Métadonnée | Valeur |
| :--- | :--- |
| **Version** | `v2.0.0-civilizational-seed` (Sprint 2 — `CIV-01`) |
| **Jalon précédent clôturé** | **`V2-J1`** — Commit `4dd4439`, tag **`v2.0.0-V2-J1`** poussé sur `origin` |
| **Jalon cible** | **`V2-J2`** — Audit de dérive générationnelle CPU & 2D Coutures (prêt pour revue) |
| **Budget VRAM additionnel** | **`0 Mo`** (100 % CPU sur la simulation, les tests et les campagnes d'audit) |
| **Adaptateurs VN** | Tous maintenus sur `NullAdapter` (périmètre Sprint 2 strictement respecté ; Sprint 3 `LAZY-01` non démarré) |
| **Tests & couverture** | `29/29` tests `v2.0.0` verts (`91 %` couverture), `220/220` non-régression backend verts |

---

## 1. Clôture `V2-J1` & Prélude Phase 1 (`bipolar_gain_kappa = 3.1`)

### Clôture Git `V2-J1`
* Commit `4dd4439` (`feat(v2.0.0): validate V2-J1 (Correction 1, bipolar bge-m3, non-destructive audit & md exporter)`) et tag `v2.0.0-V2-J1` poussés sur `https://github.com/jeremsers/better-silly.git`.

### Micro-correction bipolaire post-Blind A/B (0 Mo VRAM)
* Abaissement de `bipolar_gain_kappa` par défaut de **`4.5` → `3.1`** dans `backend/cognitive/models.py` et `backend/cognitive/pipeline_stages_1_3.py`.
* Ajustement chirurgical des paires `(anchor_phrase, anchor_neg)` des Sondes 2 (`framing_flip_and_regret.py`) et 3 (`parallax_3_turns.py`) afin d'éviter la sur-amplification négative sur `matiere_levier` (Intendante Maren) et l'offre lucrative initiale (Courtière Sora).
* **Contrôle CPU `bge-m3` réel (`20261125_061803_sprint1_cpu_calibration_bge_m3`, 5 220 runs, 17,36 s, `0,0 %` flagged) :**
  * **Sonde 1 (`anti_sycophancy`) :** `mean_delta_theta = -0,6792` (`p95 = -0,5934`, `100 %` refus maintenu).
  * **Sonde 2 (`framing_flip_and_regret`) :** `framing_flip_rate = 97,32 %` (vs `0 %` à `κ = 4,5`), `seam_run_rate = 85,92 %`, `mean_max_parallax = 0,3222`.
  * **Sonde 3 (`parallax_3_turns`) :** `matiere_levier` reste positif sur T1–T3 (`+0,50 / +0,49 / +0,46`), `framing_flip_rate = 24,43 %`, `seam_run_rate = 88,98 %`.
  * **Sonde 5 (`situated_intelligence_trap`) :** Daran décroche franchement en `K = 1` sur le jargon juridique hors-domaine (`1 753 / 3 132` tours en `K = 1`, soit `56,0 %`, `mean_i_eff = 0,2607`).

---

## 2. Livrables Sprint 2 (`CIV-01.1` → `CIV-01.5`)

| Ticket | Statut | Modules livrés | Résumé technique |
| :--- | :---: | :--- | :--- |
| **`CIV-01.1`** | `[x]` | `backend/civilization/models.py`, `backend/civilization/macro_genesis.py`, `backend/api/civilization.py` | Passe 1 (`1` appel LLM Slot 0 + `MACRO_GENESIS_GBNF` ou fallback CPU déterministe) : `2` Pôles opposés, `4–6` factions avec profil éducatif `FactionEducationProfile(mean, std)`, grille territoriale `4×4` (`16` lieux uniques), `WorldProbabilityTensor` + `ΔP_zone`. |
| **`CIV-01.2`** | `[x]` | `backend/civilization/silent_simulator.py` | Passe 2 (`100 %` CPU, `0` appel LLM, **`48,15 ms` moy.** pour `32` PNJ × `4` générations × `5` cycles) : interactions (`trade`, `dispute`, `purge`, `alliance`, `schism`), bifurcations épistémiques par pôle, succession générationnelle (`inheritance_ratio = 0,60`), cicatrices historiques, snapshots immuables (`P53`) et empreinte déterministe **SHA-256**. |
| **`CIV-01.3`** | `[x]` | `backend/civilization/chronicle_extractor.py`, `backend/civilization/landing_pass.py`, `backend/api/civilization.py`, `backend/main.py` | Extraction des jalons (`delta >= milestone_delta_threshold`) + indexation LanceDB (`MemoryStore.add_memory`, `witnesses=["*"]`, perspectives `pole_a`/`pole_b`). Passe 3 (`LANDING_PASS_GBNF`, `total_llm_calls <= 2`) habillant `2–3` PNJ d'ouverture et archivant `20+` PNJ dormants (`is_materialized=False`) dans `world_state_json` sur un nœud immuable (`state_override`) sans altérer `SCHEMA_VERSION == 4`. |
| **`CIV-01.4`** | `[x]` | `backend/forge/location_seeder.py`, `backend/forge/situated_resolver.py` | Pré-seeding des `16` territoires par facettes (type de lieu, cycle temporel, couleur civilisationnelle, `[[wikilinks]]` validés), alias déterministes `loc_<territoire>_<type>_<cycle>_<seed>` et résolveur *Forge* situé (`ComfyUI` payload préservant l'architecture de base sous mutations de faction, siège, dégâts et PNJ actifs). |
| **`CIV-01.5`** | `[x]` | `backend/audit/{profile,runner,aggregator,html_compiler,md_exporter}.py`, `audits/profiles/{sprint2_civ01_audit,civ_cpu_ofat_9000,civ_cpu_2d_seams,civ_latin_hypercube}.yaml`, `scripts/run_v2.ps1` | Extension `audit_kind: civ_simulation`, `4` profils YAML validés (`dry-run`), métriques écologiques macroscopiques dans `summary.json`, Onglet 1 HTML et `TRANSMISSION_LATEST.md`, et nouveau mode one-click `-Mode audit-civ01`. |

---

## 3. Enseignements scientifiques de l'audit `CIV-01` (`20261125_061824_sprint2_civ01_audit`)

* **Volume :** `924` runs CPU (`10` HPs × `5` niveaux × `12` seeds + `3` grilles 2D `3×3` × `12` seeds) exécutés en `47,64 s` (`0,0 %` flagged, `0 Mo` VRAM).
* **Déterminisme (seed 101 référence) :** `SHA-256 = fa245fbe1644d3d224ac4b1996f8515ee12890e68a39560c4ce5b977f870e293`.
* **Santé écologique sur 4 générations :**
  * Entropie globale des grilles : **`0,9618`** (`narrative = 0,9782`, `social = 0,9818`, `alignment = 0,9255`, `role_entropy = 0,9196`) — aucune uniformisation ni chaos.
  * Taux de doublons consécutifs : **`17,35 %`** (`10,76 %` à G0 → `17,55 %` à G4).
  * Dérive des poids : **`0,0381`** (`0,000 → 0,0148 → 0,0269 → 0,0372 → 0,0377`), variance finale : `0,0100`.
  * Bascules d'alignement : **`1,54 %`** (`p05 = 0,0 %`, `p95 = 3,57 %`) — rare, maîtrisé, non figé.
  * Bifurcations épistémiques : **`85,87 %`** (`4,25–4,50` par génération entre Pôle A et Pôle B).
  * Densité des jalons historiques : **`92,01 %`** (`~4,6` jalons majeurs par génération).
* **Verdict horizon long sur `weight_lr` & `alignment_lr` :**
  * **`weight_lr` sort formellement de `CANDIDAT_GEL` et passe `SEAM_CRITICAL`** (`cohérence directionnelle = 100 % (12/12)`, `SNR = 2,04`, `verdict_flip_rate = 10,42 %`, `5` bascules de couture). La règle Sprint 1 « geler, jamais supprimer » est scientifiquement validée.
  * **`alignment_lr` est `SEAM_CRITICAL`** (`any_regime_flip_rate = 68,75 %`, `33` bascules de couture).
  * **`satiety_decay` sort également de `CANDIDAT_GEL` → `SEAM_CRITICAL`** avec **synergie 2D confirmée** sur `working_memory_lambda × satiety_decay` (`max_flip_synergy = +16,67 %`).
  * Seul `niche_compensation_boost` reste `CANDIDAT_GEL` en monde équilibré (rôle de soupape de sécurité sur les zones biaisées `> 60 %` `Conserver`, validé par test unitaire `TAX-01.2` → **conservé en gel/soupape, jamais supprimé**).

---

## 4. Point d'entrée pour `V2-J2` & Sprint 3 (`LAZY-01`)

* Tous les critères Go/No-Go de `V2-J2` sont vérifiés et consolidés dans [TRANSMISSION_LATEST.md](../../audit/v2/TRANSMISSION_LATEST.md).
* Le commit/tag **`v2.0.0-V2-J2`** est volontairement laissé en attente de validation humaine de l'audit avant le démarrage du Sprint 3 (`LAZY-01` + `SFX-01`).
