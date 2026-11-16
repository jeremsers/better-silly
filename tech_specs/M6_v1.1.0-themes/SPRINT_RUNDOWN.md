# SPRINT RUNDOWN — Jalon M6 · v1.1.0-themes

*Système de thèmes extensible : Design Tokens, matrice orthogonale `data-theme` × `data-mode`, thèmes `classic` et
`jrpg-vn`, sélecteur à chaud, thèmes externes*

## 1. Résumé exécutif

Le sprint a été ouvert selon le nouveau protocole documentaire :
- `specs_themes_v1.1.0.md` a été fusionné dans `specs_v1.6.1.md` : architecture au § 5.4, tableau au § 8.7, fiches au
  § 9.7 ;
- l'ancien backlog post-MVP (EXT-01, EXT-02) devient le jalon M7 (v1.2+) ;
- le document de sprint est maintenant archivé ici.

**Réconciliation.** Là où le document de sprint et l'ordre de sprint divergeaient, les valeurs de l'ordre ont été
retenues :
- teintes ;
- Stage à `44vh` ;
- clé `better-silly.mode` ;
- noms des tests ;
- sélecteur dans la barre supérieure ;
- chemins des captures.

Le support des thèmes externes a été ajouté en 5e ticket (THEME-05), sur arbitrage.

Les 5 tickets sont livrés dans l'ordre et cochés `[x] Terminé`. **201 tests, 201 PASS, 0 FAIL, 0 SKIP** :
- 121 pytest, dont 3 sur le vrai llama-server ;
- 73 Vitest ;
- 7 Playwright dans Chromium. Les 4 scénarios M5 restent verts sans modification de leurs sélecteurs.

Couverture : 95 % backend ; 95,65 % des lignes frontend (80,3 % des fonctions, en hausse).

| Ticket | Livrable | Preuve |
|---|---|---|
| THEME-01 | `tokens.css` (contrat de 45 tokens, `light-dark()`, `color-mix(in oklch)`), utilitaires Tailwind adossés aux tokens, `registry.ts`, état et actions dans `sessionStore`, script anti-FOUC, migration des couleurs codées en dur | 2 DoD Vitest ; restauration vérifiée dans le navigateur, React neutralisé |
| THEME-02 | `classic.css` : ardoise `#0f1117` / `#161922` + indigo, studio `#f4f5f7` / `#ffffff`, Stage `220px` | Contraste AA (≥ 4,84:1) ; aucune régression Vitest / Playwright |
| THEME-03 | `jrpg-vn.css` + mise en page `vn` : saphir / parchemin, verre dépoli, liserés d'or, Stage `44vh` en fondu, cartouches de locuteur, indicateur ▼, police narrative | DoD Vitest ; contraste AA dans les deux modes |
| THEME-04 | `ThemeSwitcher` `[Thème ▾] [☀ / ☾]` dans la barre supérieure, `e2e/themes.spec.ts`, 4 captures 2×2 | Bascule pendant un stream SSE et pendant une lecture TTS sans interruption ; matrice 2×2 |
| THEME-05 | `GET /config/themes` (`backend/themes.py`, `ThemePackageSchema`), `themes/loader.ts` | DoD pytest + Vitest ; thème JSON réel appliqué dans Chromium en clair et en sombre |

## 2. Fichiers créés ou modifiés (depuis `e9db6be`)

```text
frontend/
├── index.html                        script inline anti-FOUC (better-silly.theme / better-silly.mode), défauts sur <html>
├── src/styles/tokens.css   (nouveau) contrat de tokens + polarité color-scheme + crochets de structure ui-* + VN
├── src/styles/themes/classic.css (nouveau)  thème Studio (feed)
├── src/styles/themes/jrpg-vn.css (nouveau)  thème Chronique JRPG / VN (vn)
├── src/index.css                     utilitaires Tailwind `@theme inline` → tokens ; fin du prefers-color-scheme figé
├── src/themes/registry.ts  (nouveau) registre, persistance tolérante, applyTheme (data-theme / data-mode / data-layout)
├── src/themes/loader.ts    (nouveau) thèmes externes : compilation revalidée, <style id="custom-themes">, registre
├── src/components/ThemeSwitcher.tsx (nouveau) sélecteur de thème (aperçus, badge « externe ») + bascule ☀ / ☾
├── src/components/Layout3Col.tsx     barre supérieure ; colonnes `ui-column`
├── src/components/feed/MessageBubble.tsx  Narration : boîtes VN (cartouche, ▼) en mise en page `vn` ; `ui-bubble`
├── src/components/feed/FeedPanel.tsx      répliques en direct en boîte VN
├── src/components/stage/{VisualNovelStage,CharacterSprite}.tsx  hauteur et fond par tokens, fondu, légendes
├── src/components/{dag,xray,entities,stage}/…  couleurs codées en dur → tokens (text-on-accent, ui-backdrop,
│                                       ui-dialog, stage-caption, var(--block-N), var(--accent-primary)…)
├── src/store/sessionStore.ts         theme / colorMode / themes, setTheme, setColorMode, toggleColorMode, refreshThemes
├── src/App.tsx                       chargement des thèmes externes au démarrage
├── src/api/{client,types}.ts         getThemes, ExternalTheme
├── src/__tests__/themes.test.tsx (nouveau)  DoD THEME-01 / 03 / 05
├── src/__tests__/theme_contrast.test.ts (nouveau)  DoD THEME-02 : contraste WCAG AA de chaque feuille
├── e2e/themes.spec.ts      (nouveau) DoD THEME-04 + thème externe dans le navigateur
├── e2e/fixtures/app.ts               captures : `test-results/ui-audit/` par défaut (UI_AUDIT_DIR pour un audit versionné)
└── e2e/servers/backend.py            THEMES_DIR isolé
backend/
├── themes.py               (nouveau) ThemePackageSchema, load_theme_packages (rejets journalisés)
├── api/config.py                     GET /config/themes
├── config.py                         THEMES_DIR (data/themes)
└── __init__.py                       version 1.1.0-themes
tests/test_themes.py        (nouveau) DoD THEME-05 (pytest)
tech_specs/specs_v1.6.1.md            § 5.4, § 8.7–8.8, § 9.7–9.8 (M6 thèmes, M7 backlog EXT)
tech_specs/v1.1.0-themes_ui_audit/    01_classic_dark.png, 02_classic_light.png, 03_jrpg_vn_dark.png, 04_jrpg_vn_light.png
tech_specs/M6_v1.1.0-themes/          specs_themes_v1.1.0.md (archive), TEST_REPORT.md, SPRINT_RUNDOWN.md
```

## 3. Choix techniques & invariants

- **Migration sans réécriture.** Les composants utilisaient déjà des utilitaires sémantiques (`bg-panel`, `text-ink`,
  `border-line`…). `@theme inline` les adosse aux tokens : la classe émet `var(--bg-panel)` et suit le thème actif à
  l'exécution. Seule une quarantaine d'emplacements codés en dur a été migrée, à savoir :
  - `text-white` devient `text-on-accent` ;
  - `bg-black/40` devient `ui-backdrop` ;
  - les légendes du Stage, le dégradé `from-[#2b2f38]`, le SVG du DAG et les blocs X-Ray passent par les tokens.
  Une recherche ne trouve plus aucune couleur codée en dur.
- **Polarité unique par token.**
  - `:root[data-mode]` porte `color-scheme`, et chaque couleur est déclarée une seule fois en `light-dark()`.
  - Les états dérivés sont calculés par `color-mix(in oklch, …)` : `--accent-hover`, `--accent-soft`,
    `--border-accent`, `--status-danger-soft`.
  - Aucune feuille n'est dupliquée par mode.
- **Peau et structure.** Les classes neutres `ui-topbar`, `ui-column`, `ui-dialog`, `ui-backdrop`, `ui-bubble`,
  `ui-stage` et `ui-sprite` portent le relief, le flou et les liserés. Les ornements propres à un thème vivent dans sa
  feuille : double liseré d'or, halo du DAG, onglet actif. Aucun `data-testid` n'a été modifié ; de nouveaux ont été
  ajoutés : `theme-switcher`, `color-mode-toggle`, `vn-dialogue`, `vn-nameplate`, `vn-next`, `vn-narration`.
- **Mise en page `vn`.** Elle est portée par `data-layout` sur `<html>` et par `layoutModeOf(theme)` dans React :
  - les répliques persistées (`Nom : « texte »`, format de `render_plain_text`) et les répliques en direct deviennent
    des boîtes VN ;
  - le fondu du Stage se place entre le décor (`::after`, z 1) et les sprites (z 2) ;
  - les calques de sprite se fondent par masque CSS, ce qui laisse les légendes lisibles.
- **Persistance tolérante.** Les clés `better-silly.theme` / `better-silly.mode` sont validées (motif
  d'identifiant). Un stockage inaccessible n'empêche pas la bascule. Un thème externe mémorisé mais retiré retombe
  sur `classic` au chargement.
- **Thèmes externes, défense en profondeur.** Le schéma Pydantic est strict (`extra=forbid`) :
  - identifiant réservé ou en doublon refusé ;
  - noms de tokens au format `--kebab-case` ;
  - valeurs refusées si elles contiennent `; { } < > \ @` ou `url(`, `expression(`, `javascript:`, commentaires ;
  - limites de 64 Ko par fichier, 50 fichiers et 120 tokens.
  Le client revalide avant d'écrire la règle.
- **Captures versionnées protégées.** Un simple `npx playwright test` écrit dans `test-results/`. Les audits
  versionnés ne sont régénérés qu'explicitement, avec `UI_AUDIT_DIR` / `THEMES_AUDIT_DIR` : le premier run du sprint
  avait écrasé les captures MVP, qui ont été restaurées.

### 3.1 Correctifs révélés pendant le sprint

| # | Constat | Correctif |
|---|---|---|
| 1 | Le menu des thèmes passait sous les colonnes, dont le `backdrop-filter` crée des contextes d'empilement | Barre supérieure `relative z-30` |
| 2 | En JRPG, le fondu du Stage recouvrait les légendes des sprites | Fondu sous les sprites ; masque CSS sur les seuls calques d'image |
| 3 | Bronze `#9e7328` + texte blanc = 4,25:1 (sous l'AA) | `#9e7328` réservé aux bordures et ornements ; or des boutons `#8a6320` (5,4:1) |
| 4 | Un run Playwright écrasait les captures d'audit MVP versionnées | Dossier de sortie par défaut dans `test-results/` |

## 4. Écarts & dettes

- **Écarts au document de sprint** (arbitrés par l'ordre de sprint) : sélecteur dans la barre supérieure seulement,
  pas dans l'onglet Modules ; noms de captures `01_classic_dark.png`… dans `tech_specs/v1.1.0-themes_ui_audit/` ;
  livrables dans `M6_v1.1.0-themes/`.
- **Polices** : Inter, JetBrains Mono, Georgia et Merriweather ne sont pas embarquées. Le rendu dépend des polices
  installées, avec repli système (Georgia est présente sous Windows).
- **Silhouette sans art** (`bg-ink/25`) : peu visible sur un décor sombre en mode clair.
- **Stage `44vh`** : sur un écran de 1000 px, environ un message et demi reste visible sous la scène. C'est
  l'immersion voulue, mais il n'y a pas de réglage utilisateur.
- **Réglages par session** : les thèmes externes s'appliquent à tout le frontend ; la spec ne prévoit pas de thème par
  session.
- **`prefers-color-scheme`** : le premier lancement utilise `dark` (défaut de l'ordre de sprint) ; la détection
  optionnelle du système n'est pas activée.

## 5. Guide : créer un thème personnalisé (JSON, clair / sombre inclus)

1. Créer `data/themes/<id>.json` (dossier configurable par `THEMES_DIR`) :

   ```json
   {
     "schema_version": 1,
     "id": "aube",
     "label": "Aube",
     "description": "Lever de soleil pastel.",
     "layoutMode": "feed",
     "accentPreview": ["#1b1420", "#2a2030", "#ff9e64"],
     "tokens": {
       "--bg-canvas": ["#fff7f0", "#1b1420"],
       "--bg-panel": ["#ffffff", "#2a2030"],
       "--text-primary": ["#2a1d17", "#f6ece6"],
       "--accent-primary": ["#c2410c", "#ff9e64"],
       "--font-narrative": "'Georgia', serif",
       "--stage-height": "260px"
     }
   }
   ```

   - **Paire `[clair, sombre]`** : elle est compilée en `light-dark(clair, sombre)`. Le thème suit donc
     automatiquement le bouton ☀ / ☾.
   - **Valeur directe** : elle est appliquée telle quelle dans les deux modes. On peut y écrire soi-même
     `light-dark(…)` ou `color-mix(…)`.
   - **Tokens non fournis** : ils héritent des valeurs par défaut de `tokens.css`. Le contrat complet est au § 5.4 de
     la spec ; les plus utiles sont listés en tête de `frontend/src/styles/tokens.css`.
   - **`layoutMode: "vn"`** : il active les boîtes de dialogue à cartouche et le fondu de la scène. Penser alors à
     `--stage-height`, `--stage-gradient-bottom` et `--vn-nameplate-*`.
2. Recharger la page : le thème apparaît dans `[Thème ▾]`, avec le badge « externe ».
   - Un fichier invalide est ignoré et journalisé dans les logs du backend (`orchestrator.themes`).
   - Le détail est visible sur `GET /config/themes`, champ `rejected`.
3. Vérifier la lisibilité. Viser au moins 4,5:1 pour `--text-*` sur `--bg-canvas` et `--bg-panel` dans les deux
   modes, comme le fait `test_theme_tokens_meet_wcag_aa` pour les thèmes intégrés.

**Thème intégré (CSS).**
1. Ajouter `frontend/src/styles/themes/<id>.css`. Une seule règle `:root[data-theme="<id>"]` suffit, avec des tokens
   en `light-dark()`.
2. L'importer dans `src/index.css`.
3. Le déclarer dans `BUILTIN_THEMES` (`src/themes/registry.ts`) et dans `BUILTIN_THEME_IDS` (`backend/themes.py`).
4. Si c'est un thème `vn`, l'ajouter à la condition du script anti-FOUC de `index.html`.

Le test de contraste couvre automatiquement toute nouvelle feuille.

## 6. Captures de contrôle

| `01_classic_dark.png` | `02_classic_light.png` | `03_jrpg_vn_dark.png` | `04_jrpg_vn_light.png` |
|---|---|---|---|
| Ardoise, accents indigo, Stage compact, prose continue | Studio clair, mêmes repères | Saphir, verre dépoli, liserés et halo d'or, Stage 44vh fondu, cartouche « Julien », narration en italique | Parchemin ivoire, encre sépia, cartouche sépia, bordures bronze |

Fichiers : `tech_specs/v1.1.0-themes_ui_audit/`.

## 7. Suite

Le jalon M7 (backlog v1.2+) reste à engager. Il contient EXT-01, moteur SFX réactif, et EXT-02, forgeur d'entités
multi-agents.
