# ARCHIVE BACKLOG — SPRINT 2 (`CIV-01` → Jalon `V2-J2`)

> Extrait figé du backlog officiel (`docs/backlog_v2.0.0.md`) à la clôture de l'implémentation Sprint 2 (`v2.0.0-civilizational-seed`).
> Précédent jalon validé : **`V2-J1`** (commit `4dd4439`, tag `v2.0.0-V2-J1`).

---

## Statut des tickets Sprint 2 (`CIV-01`)

| Ticket | Titre | Statut | Livrables principaux |
| :--- | :--- | :---: | :--- |
| **`CIV-01.1`** | Passe 1 : Cristallisation Macroscopique en 1 Phrase + `seed` | **`[x]`** | `backend/civilization/models.py`, `backend/civilization/macro_genesis.py` (`MACRO_GENESIS_GBNF`, 2 Pôles, 4–6 factions + `FactionEducationProfile`, grille 4×4, `WorldProbabilityTensor` + `ΔP_zone`) |
| **`CIV-01.2`** | Passe 2 : Peuplement (24–32 PNJ) & Simulation Silencieuse Multi-Générationnelle CPU | **`[x]`** | `backend/civilization/silent_simulator.py` (`0` LLM, `48,15 ms` moy. sur 32 PNJ × 4 gén. × 5 cycles, bifurcations épistémiques, succession `inheritance_ratio`, snapshots `P53`, SHA-256 déterministe) |
| **`CIV-01.3`** | Chroniques Historiques LanceDB & Passe 3 (Atterrissage PJ + `civilization_registry`) | **`[x]`** | `backend/civilization/chronicle_extractor.py`, `backend/civilization/landing_pass.py`, `backend/api/civilization.py`, `backend/main.py` (`MemoryStore.add_memory`, `total_llm_calls <= 2`, nœud `state_override` sans modifier `SCHEMA_VERSION == 4`) |
| **`CIV-01.4`** | Pré-Seeding Procédural des Archétypes de Décors, Aliasing Déterministe & Contrat *Forge* | **`[x]`** | `backend/forge/location_seeder.py`, `backend/forge/situated_resolver.py` (alias `loc_<territoire>_<type>_<cycle>_<seed>`, `[[wikilinks]]` validés, payload ComfyUI situé sous 4 mutations) |
| **`CIV-01.5`** | Campagne d'Audit de Dérive Générationnelle (Balayage CPU Massif + 2D Coutures) | **`[x]`** | `audits/profiles/{sprint2_civ01_audit,civ_cpu_ofat_9000,civ_cpu_2d_seams,civ_latin_hypercube}.yaml`, extension `audit_kind: civ_simulation`, mode `-Mode audit-civ01`, archivage `tech_specs/audit/v2/sprint_2_civ01/` |

---

## Vérification Jalon `V2-J2` (Critères Go/No-Go)

1. **Genèse complète en 1 phrase + `seed` :** `total_llm_calls <= 2`, Passe 2 mesurée à **`48,15 ms` moy.** (`< 50 ms` CPU, `0 Mo` VRAM), empreinte SHA-256 `fa245fbe1644d3d224ac4b1996f8515ee12890e68a39560c4ce5b977f870e293`.
2. **Audit CPU multi-générationnel exécuté (`924` runs, `0,0 %` flagged) :** entropie grilles **`0,9618`**, bascules d'alignement **`1,54 %`**, bifurcations épistémiques **`85,87 %`**, densité de jalons **`92,01 %`**.
3. **Protection des variables `SEAM_CRITICAL` :** `weight_lr` (`12/12`, `SNR = 2,04`), `alignment_lr` (`68,8 %` bascules) et `satiety_decay` (synergie 2D `+16,7 %` avec `working_memory_lambda`) formellement promues `SEAM_CRITICAL` ; aucune variable supprimée.
4. **Tests & Consolidation :** `29/29` tests `v2.0.0` (`91 %` couv.) + `220/220` non-régression backend verts ; pack consolidé dans `tech_specs/audit/v2/TRANSMISSION_LATEST.md`.
