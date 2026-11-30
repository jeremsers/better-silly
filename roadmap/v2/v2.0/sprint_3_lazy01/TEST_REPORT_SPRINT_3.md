# TEST REPORT — SPRINT 3 (`v2.0.0-civilizational-seed` / `LAZY-01` & `SFX-01`)

| Champ | Valeur |
| :--- | :--- |
| **Date d'exécution** | 2026-11-25 |
| **Commande one-click** | `.\RUN_V2_AUDIT.bat -Mode pytest` (`0 Mo VRAM`) |
| **Tests `v2.0.0` (Sprints 1, 2 & 3)** | **`35 / 35` PASSED** (`22,23 s`, couverture totale **`91 %`**) |
| **Non-régression backend complète** | **`226 / 226` PASSED** (`44,46 s`, `0` échec, `SCHEMA_VERSION == 4` préservé) |
| **Déterminisme `LAZY-01` (SHA-256 réf. seed 101)** | `b6f367b4d8a8b20aa4f0b6f364b9d6b4e3e37639bde8e4706cc9ee98c24412ad` |
| **Latence CPU cycle `LAZY-01` (516 runs)** | **`1,76 ms`** en moyenne (`p05 = 1,66 ms`, `p95 = 1,88 ms`) |
| **Latence CPU Passe 2 `CIV-01` (seuil `0.52`)** | **`46,40 ms`** en moyenne (`p95 = 48,46 ms`, densité jalons **`30,8 %`**) |

---

## 1. Couverture des modules Sprint 3

| Module | Stmts | Miss | Cover |
| :--- | :---: | :---: | :---: |
| `backend/memory/latent_population.py` | 353 | 20 | **94 %** |
| `backend/memory/epistemic_rag.py` | 65 | 4 | **94 %** |
| `backend/memory/mention_detector.py` | 88 | 7 | **92 %** |
| `backend/memory/lazy_hydrator.py` | 122 | 31 | **75 %** |
| `backend/multimodal/sfx_dispatcher.py` | 95 | 5 | **95 %** |
| `backend/audit/probes/lazy_hydration.py` | 15 | 0 | **100 %** |
| `backend/civilization/chronicle_extractor.py` | 37 | 0 | **100 %** |
| **TOTAL périmètre `v2.0.0`** | **4 721** | **436** | **91 %** |

---

## 2. Campagnes d'audit CPU archivées (Sprint 3, 0 Mo VRAM)

| Campagne | Dossier archivé (`tech_specs/audit/v2/`) | Runs | Durée | Verdict |
| :--- | :--- | :---: | :---: | :--- |
| **Contrôle `bge-m3` (`κ=3.1, K3=0.46`)** | `sprint_1_tax01_audit01/20261125_064859_sprint1_cpu_calibration_bge_m3/` | `5 220` | `18,73 s` | **`0,0 %` flagged** — `K=3` rouvert (`1 615` tours), Sonde 1 `Δθ = -0,67`, Daran `K=1` `56,0 %` |
| **Contrôle `CIV-01` (`seuil=0.52`, FR)** | `sprint_2_civ01/20261125_064921_sprint2_civ01_audit/` | `924` | `45,86 s` | **`0,0 %` flagged** — densité jalons **`30,8 %`** (`1,3–1,8`/gén.), libellés 100 % FR, `46,40 ms` moy. |
| **Audit `LAZY-01` (OFAT + 2D)** | `sprint_3_lazy01/20261125_065008_sprint3_lazy01_audit/` | `516` | `1,13 s` | **`0,0 %` flagged** — conservation `N` `100 %`, 0 calcul dormant `100 %`, silence SFX `100 %`, `lazy_wake_threshold` `SEAM_CRITICAL` |
