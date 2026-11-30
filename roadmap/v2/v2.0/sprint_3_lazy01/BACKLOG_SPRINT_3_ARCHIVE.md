# ARCHIVE BACKLOG — SPRINT 3 (`LAZY-01` + Population Latente Fermée + `SFX-01` → Jalon `V2-J3`)

> Extrait figé du backlog officiel (`docs/backlog_v2.0.0.md`) à la clôture de l'implémentation Sprint 3 (`v2.0.0-civilizational-seed`).
> Précédent jalon validé : **`V2-J2`** (commit `3c2ee10`, tag `v2.0.0-V2-J2`).

| Ticket / Chantier | Titre | Statut | Livrables principaux |
| :--- | :--- | :---: | :--- |
| **Dette `V2-J2`** | Apurement des 3 points de dette (`milestone_delta_threshold=0.52`, libellés FR, `K=3` sous `bge-m3` à `0.46`) | **`[x]`** | `backend/cognitive/models.py`, `backend/civilization/{silent_simulator,chronicle_extractor}.py` |
| **Amendement `LAZY-01`** | Population latente fermée (`N`), Dualité Fluide/Particule Mass RP, état `dormant` & Rattrapage au Réveil | **`[x]`** | `backend/memory/latent_population.py` (tirage sans remise, `PoolExhaustedError`, 0 calcul dormant, catch-up SHA-256) |
| **`LAZY-01.1`** | Détecteur de Mentions (`[[wikilinks]]`, noms, lignées) & RAG Épistémique modulé par `I_eff` / `S(T)` | **`[x]`** | `backend/memory/mention_detector.py`, `backend/memory/epistemic_rag.py` |
| **`LAZY-01.2`** | Hydratation Niveau 1 (Mention Indirecte) : Encart `<= 40 tokens` injecté dans `PromptBuilder` | **`[x]`** | `backend/memory/lazy_hydrator.py`, `backend/orchestrator/prompt_builder.py` |
| **`LAZY-01.3`** | Hydratation Niveau 2 (`stage_cue: enter`) : Matérialisation à la volée immuable (`P53`) | **`[x]`** | `backend/memory/lazy_hydrator.py` (`LAZY_MATERIALIZATION_GBNF`, `materialize_into_world_state`) |
| **`LAZY-01.4`** | Activation Sonde 6 (`lazy_hydration`), prédicat `lore_encyclopedia_dump` & audit CPU `audit-lazy01` | **`[x]`** | `backend/audit/probes/lazy_hydration.py`, `backend/audit/triage.py`, `audits/profiles/sprint3_lazy01_audit.yaml`, `scripts/run_v2.ps1` |
| **`SFX-01.1`** | Garde-Fous Audio / SFX (Vocabulaire physique fermé, silence par défaut & anti-mitraillage) | **`[x]`** | `backend/multimodal/sfx_manifest.json`, `backend/multimodal/sfx_dispatcher.py` |
