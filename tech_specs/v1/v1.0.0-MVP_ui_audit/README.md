# Audit UI — v1.0.0-MVP (tests fonctionnels Playwright)

| Champ | Valeur |
|---|---|
| Date | 2026-11-16 01:13:53 +0100 |
| Navigateur | Chromium headless (Playwright 1.56.1), viewport 1600×1000, `--autoplay-policy=no-user-gesture-required` |
| Suite | `frontend/e2e/functional.spec.ts` — config `frontend/playwright.config.ts` |
| Commande | `cd frontend && UI_AUDIT_DIR=../tech_specs/v1.0.0-MVP_ui_audit npx playwright test e2e/functional.spec.ts` (sans `UI_AUDIT_DIR`, les captures vont dans `frontend/test-results/ui-audit/`) |
| Résultat | **4 passed (41,6 s)** ; stabilité : `--repeat-each=3` → **12/12** |
| Garde automatique | 0 `pageerror`, 0 `console.error`, 0 réponse HTTP 5xx sur chaque test |

## Environnement de test

Trois serveurs sont démarrés automatiquement par Playwright :
- **Moteurs simulés** (`e2e/servers/mock_engines.py`) : faux llama-server sur :8091, qui joue chaque rôle (Narrateur
  en flux JSONL, Critic, World Updater, Directeur de Tension, Sublimateur), et faux ComfyUI sur :8092.
- **Backend FastAPI réel** (`e2e/servers/backend.py`) sur :8010. SQLite, LanceDB, Sidecar, assets et export/import
  sont réels, et le TTS **Kokoro CPU** aussi. Les données sont isolées dans `data/playwright/` et remises à zéro à
  chaque lancement.
- **Frontend Vite** sur :5174, avec le proxy `/api` vers :8010 (`VITE_API_TARGET`).

Les sprites paper-doll (buste, tenue, expressions) et le décor sont des PNG RGBA générés procéduralement
(`e2e/fixtures/png.ts`), sans dépendance externe. En cas d'échec, la trace et la capture sont conservées dans
`frontend/test-results/` (non versionné).

## Scénarios

| # | Scénario | Vérifications principales |
|---|---|---|
| 1 | Layout 3 colonnes & navigation DAG | Création de session depuis l'UI ; 2 tours en streaming SSE ; graphe SVG (`role=tree`, 3 → 5 nœuds) ; « Fork ici » nommé ; édition inline → nœud frère, original intact ; modale State Diff (2 modifications, ancêtre commun) |
| 2 | Stage Visual Novel & TTS | Pendant le stream, Mara est assombrie quand Julien parle. Après le commit : 3 calques superposés `base.png` → `outfit_manteau.png` → `expr_méfiant.png` chargés, positions gauche/droite, silhouette pour Mara sans art, décor de la scène résolu et flouté. TTS libéré par le Critic : segment 1 « Julien » en lecture, rebond (`data-speaking`), puis segment 2 enchaîné ; la scène reste en place |
| 3 | Panneau Modules & mode pur | « Tout couper » : les 6 modules optionnels sont coupés et le Narrateur reste actif. Stage, lecteur TTS et Sublimateur sont masqués. Le tour joué est `committed` d'emblée, en `carry_over`, avec le World State et la scène de T-1 identiques et le Critic coupé. « Réinitialiser » remet tout à chaud |
| 4 | Export & réimport `.zip` | Téléchargement réel (`download` Playwright, `Campagne_…_AAAA-MM-JJ.zip`), réimport du fichier par l'input. Le clone « (import 2) » est ouvert avec de nouveaux identifiants, son historique est complet (3 nœuds, saisies et narrations) et son décor est servi depuis son propre dossier d'assets |

## Captures de contrôle

| Fichier | Contenu |
|---|---|
| `01_stage_and_feed.png` | Stage : Julien (buste + manteau + expression méfiante) en train de parler, Mara assombrie, décor flouté ; fil narratif ; lecteur TTS en lecture (1/2 · Julien) |
| `02_dag_and_diff.png` | DAG à 5 nœuds (branche « Variante », nœud frère édité actif) et modale State Diff |
| `03_xray_modules.png` | Onglet X-Ray « Modules » en mode pur : modules optionnels coupés, Stage et lecteur masqués |
| `04_campaign_manager.png` | Gestionnaire de campagnes après réimport : archive téléchargée, session « (import 2) » ouverte, décomptes |

## Défauts révélés par la suite et corrigés

1. **Stage vide hors tour en cours (MM-03).** `GET /nodes/{id}/lineage` vidait tout `xray_metadata`, alors que le
   Stage reconstruit la distribution à partir des `stage_cue` de la lignée. Les sprites disparaissaient donc dès le
   commit du tour. La lignée conserve désormais uniquement les `stage_cue` ; test backend
   `tests/test_stage_projection.py`.
2. **Verrou « Sidecar en cours » persistant (MOD-E1 / DAG-01).** Les quatre lectures parallèles de `selectNode` pouvaient
   encadrer le commit du Sidecar : la lignée et l'arbre restaient `pending`, mais le détail était `committed` et la
   relecture s'arrêtait. Fork et Multi-Roll restaient alors verrouillés indéfiniment. Le détail du nœud fait
   désormais foi pour son statut ; test Vitest `test_commit_racing_parallel_reads_does_not_leave_actions_locked`.
