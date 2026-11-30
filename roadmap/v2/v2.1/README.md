# FEUILLE DE ROUTE `v2.1.0` (`v2.1.0-unified-cognition`) — INDEX & PROTOCOLE DE SORTIE

* **Spécification & backlog de référence :** [specs_and_backlog_v2.1.0_unified_cognition.md](specs_and_backlog_v2.1.0_unified_cognition.md)
* **Socle hérité (archivé) :** `v2.0.0-civilizational-seed` ([../v2.0/](../v2.0/), tags `v2.0.0-V2-J1` à `v2.0.0-V2-J4` & `v2.0.0`)
* **Invariants permanents :** **`0 Mo` VRAM supplémentaire** sur toute la logique CPU / tests `packages/` / audits CPU · déterminisme strict (**CRN**) · immuabilité DAG (`P53`, `SCHEMA_VERSION == 4`) · hygiène LLM stricte (`0` fuite `<|channel>thought`, `0` réponse vide, `0` troncature) · outillage One-Click branché avant clôture.

---

## 1. Index des Sprints `v2.1.0`

| Sprint | Dossier | Jalon Go/No-Go | Tickets | Pré-requis | Budget VRAM tests/audits CPU |
| :--- | :--- | :---: | :--- | :---: | :---: |
| **Sprint 1** | [sprint_1_monorepo_finitions/](sprint_1_monorepo_finitions/TICKETS.md) | **`V2.1-J1`** | `FIN-01.1`, `FIN-01.2`, `MONO-01.1`, `MONO-01.2` | Tag `v2.0.0` | `0 Mo` |
| **Sprint 2** | [sprint_2_bivalence_psychologie/](sprint_2_bivalence_psychologie/TICKETS.md) | **`V2.1-J2`** | `COG-01.1`, `COG-01.2`, `COG-01.3`, `PSY-01.1`, `PSY-01.2`, `AUDIT-03.1` | `V2.1-J1` | `0 Mo` |
| **Sprint 3** | [sprint_3_exocortex_compiler/](sprint_3_exocortex_compiler/TICKETS.md) | **`V2.1-J3`** | `EXO-01.1`, `EXO-01.2`, `EXO-01.3`, `AUDIT-03.2` | `V2.1-J2` | `0 Mo` |
| **Sprint 4** | [sprint_4_activation_steering/](sprint_4_activation_steering/TICKETS.md) | **`V2.1-J4`** | `STEER-01.1`, `STEER-01.2`, `STEER-01.3`, `AUDIT-03.3` | `V2.1-J2` (parallélisable S3) | `0 Mo` CPU / `gemma-4` Sonde 9 |

---

## 2. Règle Permanente de Sortie de Sprint — Dossier Unifié `output/`

**Clause obligatoire de clôture pour chaque sprint `v2.1` :** aucune porte Go/No-Go (`V2.1-J1` à `V2.1-J4`) ne peut être présentée à la revue sans son dossier unique auto-portant **`roadmap/v2/v2.1/<sprint>/output/`** contenant exactement les 3 familles d'artefacts suivantes :

1. **Audit automatisé :** résultats horodatés générés par le harnais d'audit pour le sprint (`summary.json`, `report.html`, `seam_cases_sample.jsonl`, `profile.yaml`, et référence/extrait de `runs.jsonl` pour le sprint).
2. **Rundown du sprint :**
   * `SPRINT_<X>_RUNDOWN.md` (résumé des livrables, décisions d'architecture, statut des invariants `0 Mo VRAM` / CRN / `SCHEMA_VERSION == 4`),
   * `TEST_REPORT_SPRINT_<X>.md` (résultats `pytest`, couverture `packages/` et `apps/`, `tsc --noEmit`, `vitest`, Playwright E2E).
3. **Fichier unique consolidé des logs & métriques :** **`SPRINT_<X>_ALL_LOGS_AND_AUDIT.md`** (automatiquement synchronisé avec `roadmap/audit/v2/TRANSMISSION_LATEST.md`) concaténant de manière structurée et lisible :
   * le rundown du sprint,
   * le rapport de tests et de couverture,
   * les tableaux d'audit et métriques OFAT / sondes / coutures,
   * les extraits pertinents de logs, duels Blind A/B appariés et traces de coutures,

   de sorte qu'un auditeur humain ou IA puisse inspecter l'intégralité du sprint en **ouvrant un seul fichier** dans `output/`.

### Commande One-Click de génération (`0 Mo` VRAM)

```powershell
# Génère roadmap/v2/v2.1/<sprint>/output/SPRINT_<X>_ALL_LOGS_AND_AUDIT.md
# et synchronise roadmap/audit/v2/TRANSMISSION_LATEST.md :
.\RUN_V2_AUDIT.bat -Mode export-md -SprintDir roadmap\v2\v2.1\sprint_1_monorepo_finitions -NoOpenReport

# Equivalent CLI direct :
.\.venv\Scripts\python.exe -m backend.audit.md_exporter --version v2 --sprint-output-dir roadmap/v2/v2.1/sprint_1_monorepo_finitions
```
