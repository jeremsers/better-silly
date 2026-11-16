# Spécifications Fonctionnelles & Techniques — Système de Thèmes & Polarité Clair/Sombre (`v1.1.0`)

**Périmètre :** Architecture orthogonale à deux axes (`data-theme` × `data-mode`), Design Tokens sémantiques, surcouche automatique **Clair / Sombre** via CSS `light-dark()` / `color-mix()`, registre déclaratif de thèmes (**Classique**, **JRPG / Visual Novel**) et support des thèmes personnalisés externes.

**Statut :** Prêt pour implémentation (Post-MVP `v1.0.0-MVP`)

---

## 1. Vision & Objectifs Architecturaux

### 1.1 Objectif Général

Transformer l'interface de **Better Silly** vers un **moteur d'habillage modulaire à deux dimensions orthogonales** :
1. **L'identité du Thème (`data-theme`) :** Définit la personnalité visuelle (couleurs d'accent, polices, double-liserés, géométrie des bordures) et la **mise en scène spatiale** (`layoutMode`: flux dense vs scène Visual Novel étendue).
2. **La Polarité de Luminance (`data-mode="dark" | "light"`) :** Surcouche universelle qui inverse automatiquement les surfaces, fonds, textes et ombres **sans jamais dupliquer un thème** ni multiplier les fichiers CSS.

### 1.2 Principes Directeurs (Invariants)

1. **Orthogonalité stricte (`[data-theme][data-mode]`) :** Aucun thème ne doit exister en double (`jrpg-dark` / `jrpg-light` interdits). Chaque thème fournit une palette adaptative exploitant la fonction CSS native **`light-dark(<valeur-claire>, <valeur-sombre>)`** pilotée par la propriété standard `color-scheme: light | dark` sur `:root[data-mode]`.
2. **Zéro logique conditionnelle dispersée :** Les composants métier (`DagTreeView`, `XRayPanel`, `VisualNovelStage`, `MessageBubble`, etc.) utilisent uniquement des Design Tokens CSS (`var(--...)`).
3. **Séparation Peau / Structure (`layoutMode`) :** Seules les variantes structurelles explicites (hauteur du Stage Visual Novel, cartouche de locuteur en surplomb dans `MessageBubble`) s'appuient sur `layoutMode: 'feed' | 'vn'`.
4. **Préservation stricte des contrats de test :** Tous les sélecteurs `data-testid`, rôles ARIA et raccourcis clavier existants (Vitest + Playwright) demeurent strictement invariants quelles que soient les combinaisons `(theme, mode)`.
5. **Démarrage sans flash (Zero-FOUC) :** Le couple `(theme, mode)` (avec détection optionnelle de `prefers-color-scheme` au premier lancement) est restauré de façon synchrone avant le premier rendu React via un script inline minimal dans `frontend/index.html`.

---

## 2. Architecture du Système de Thèmes & Surcouche Clair/Sombre

### 2.1 Mécanisme de Surcouche Clair / Sombre (`color-scheme` + `light-dark()`)

Plutôt que de réécrire manuellement deux feuilles CSS complètes par thème, le socle global (`frontend/src/styles/tokens.css`) établit l'ancrage de polarité :

```css
:root[data-mode="light"] {
  color-scheme: light;
}

:root[data-mode="dark"] {
  color-scheme: dark;
}
```

Chaque thème déclare ses tokens une seule fois en utilisant `light-dark(clair, sombre)` et `color-mix(in oklch, ...)` pour dériver automatiquement les états de survol (`hover`), bordures subtiles et fonds translucides :

```css
:root[data-theme="jrpg-vn"] {
  --bg-canvas: light-dark(#f4efe6, #080c1a);
  --bg-panel: light-dark(rgba(252, 248, 240, 0.92), rgba(13, 20, 42, 0.90));
  --bg-elevated: light-dark(#fffdf9, #131d3d);
  --text-primary: light-dark(#1e1b18, #eef2ff);
  --text-secondary: light-dark(#574f47, #a5b4fc);
  --accent-primary: light-dark(#b47b18, #e2b857);
  --border-accent: color-mix(in oklch, var(--accent-primary) 55%, transparent);
}
```

* **Avantage majeur :** Tout futur thème (intégré ou externe JSON) hérite automatiquement du basculement Clair / Sombre dès lors que ses tokens utilisent `light-dark()` (ou fournit des paires `[light, dark]` dans le schéma JSON externe).

### 2.2 Registre Déclaratif (`frontend/src/themes/registry.ts`)

```typescript
export type ThemeLayoutMode = 'feed' | 'vn';
export type ColorPolarity = 'dark' | 'light';

export interface ThemeDefinition {
  id: string;                              // ex: 'classic' | 'jrpg-vn'
  label: string;                           // Libellé affiché dans l'UI
  description: string;                     // Courte description de l'ambiance
  layoutMode: ThemeLayoutMode;             // 'feed' (discussion) ou 'vn' (scène étendue + cartouches)
  accentPreview: [string, string, string]; // 3 pastilles hex (fond sombre, surface, accent)
  isCustom?: boolean;                      // true si chargé dynamiquement depuis data/themes/
}
```

* **Persistance :** Deux clés indépendantes dans `localStorage` (`better-silly.theme` défaut `'classic'`, et `better-silly.colorMode` défaut `'dark'`), synchronisées dans `sessionStore` (`setTheme(id)` et `toggleColorMode()`).

### 2.3 Hiérarchie des Design Tokens CSS (`frontend/src/styles/themes/`)

Chaque thème définit un contrat complet de variables CSS sur `:root[data-theme="<id>"]` :

| Catégorie | Variables CSS obligatoires | Rôle |
| :--- | :--- | :--- |
| **Surfaces & Fonds** | `--bg-canvas`, `--bg-panel`, `--bg-elevated`, `--bg-input`, `--bg-overlay`, `--panel-blur` | Arrière-plan global, colonnes, cartes, modales et flou d'arrière-plan (`backdrop-filter`). |
| **Textes** | `--text-primary`, `--text-secondary`, `--text-muted`, `--text-accent`, `--text-on-accent` | Hiérarchie typographique et lisibilité WCAG AA en mode clair comme en mode sombre. |
| **Typographie** | `--font-ui`, `--font-narrative`, `--font-mono` | Polices distinctes pour les contrôles, le récit littéraire et l'inspecteur JSON/X-Ray. |
| **Bordures & Relief** | `--border-subtle`, `--border-strong`, `--border-accent`, `--radius-panel`, `--radius-card`, `--radius-bubble`, `--shadow-panel`, `--shadow-dialog` | Géométrie des panneaux, double-liserés et ombres portées adaptées à la polarité. |
| **Accents & États** | `--accent-primary`, `--accent-hover`, `--status-success`, `--status-warning`, `--status-danger`, `--status-pending` | Boutons d'action, badges Critic, statut Sidecar (`pending` / `committed` / `failed`). |
| **Inspecteur X-Ray** | `--block-1` à `--block-7` | Coloration syntaxique des 7 blocs du `PromptViewer` adaptée au contraste clair et sombre. |
| **Mise en scène VN** | `--stage-height`, `--stage-gradient-bottom`, `--vn-nameplate-bg`, `--vn-nameplate-border` | Proportion du Stage Visual Novel et habillage des cartouches de dialogue. |

### 2.4 Extensibilité : Support des Thèmes Externes (`data/themes/*.json`)

Pour permettre l'ajout de thèmes communautaires ou personnalisés sans recompiler le frontend :

* **Endpoint Backend `GET /config/themes` :** Scanne le dossier optionnel `data/themes/*.json` (ignoré s'il est vide ou absent) et expose la liste des thèmes additionnels validés par schéma Pydantic (`ThemePackageSchema`).
* **Support natif Clair/Sombre dans le JSON externe :** Chaque valeur de token dans `tokens: dict[str, str | [str, str]]` accepte soit une chaîne CSS directe (ex. `"light-dark(#fff, #111)"`), soit un tuple `[valeur_claire, valeur_sombre]` automatiquement compilé côté client en `light-dark(valeur_claire, valeur_sombre)`.

---

## 3. Spécification des Deux Thèmes de Base

### 3.1 Thème 1 — `classic` (« Studio / Orchestrateur » — Défaut)

Conçu pour la lisibilité dense, l'édition de graphe et l'inspection technique prolongée :

* **Palette Sombre (`dark`) :** Ardoise neutre (`#0d1017` / `#141822` / `#1c2230`), accent indigo (`#6366f1`), bordures fines `#262e40`.
* **Palette Claire (`light`) :** Papier technique doux (`#f8fafc` / `#ffffff` / `#f1f5f9`), accent indigo soutenu (`#4f46e5`), bordures nettes `#cbd5e1` (zéro blanc éblouissant `#ffffff` sur le canvas).
* **Typographie :** Sans-serif géométrique moderne pour l'UI et la narration, monospace nette pour X-Ray.
* **Mise en page (`layoutMode: 'feed'`) :**
  * Stage Visual Novel compact en bandeau supérieur (`--stage-height: 220px`).
  * Bulles de messages alignées classiquement (saisies joueur compactes à droite, blocs narratifs et dialogues à gauche).

### 3.2 Thème 2 — `jrpg-vn` (« Chronique JRPG / Visual Novel »)

Conçu pour une immersion narrative maximale inspirée des Visual Novels et JRPG modernes :

* **Palette Sombre (`dark`) :** Bleu nuit profond / velours (`#080c1a` / `rgba(13, 20, 42, 0.90)`), accents **or pâle / ambre** (`#e2b857`), effet verre dépoli (`--panel-blur: blur(12px)`).
* **Palette Claire (`light`) :** **Grimoire / Parchemin ivoire** (`#f4efe6` / `rgba(252, 248, 240, 0.92)`), encre sépia profonde (`#1e1b18`), accents **or antique / bronze** (`#b47b18`), double-liseré doré façon livre enluminé.
* **Typographie :** Police littéraire à empattement doux (`--font-narrative: 'Georgia', 'Merriweather', serif`) pour le texte narratif et les répliques, contrastant avec une police UI épurée.
* **Mise en page (`layoutMode: 'vn'`) :**
  * **Stage Visual Novel étendu :** `--stage-height: 42vh` avec dégradé bas (`--stage-gradient-bottom`) fondant le bas des sprites *Paper-Doll* directement dans le fil narratif.
  * **Boîtes de dialogue VN :** Les messages narratifs et répliques adoptent une boîte pleine largeur avec double-liseré doré (`--shadow-dialog`), un **cartouche de nom** encadré en surplomb (`--vn-nameplate-bg`) affichant le nom du locuteur actif (`speaker`), et un indicateur de fin de réplique animé (`▼`) sur le dernier message actif.
  * **Arbre DAG & Onglets X-Ray :** Nœuds du graphe DAG stylisés avec halo doré sur le nœud actif et la lignée sélectionnée ; onglets X-Ray et boutons d'action encadrés d'un liseré doré subtil.

---

## 4. Spécifications Interface Utilisateur (`ThemeSwitcher` & `ColorModeToggle`)

* **Emplacement :** En-tête de la colonne de gauche (`NavigationPanel`, à côté du titre de session / bouton Campagnes) et dans l'onglet `Modules` de l'inspecteur X-Ray.
* **Composants :**
  1. **Sélecteur de Thème (`data-testid="theme-switcher"`) :** Menu déroulant/grille affichant chaque thème disponible avec son nom, sa description et ses 3 pastilles couleur (`accentPreview`).
  2. **Interrupteur Clair / Sombre (`data-testid="color-mode-toggle"`, `aria-label="Basculer mode clair / sombre"`) :** Bouton icône Soleil / Lune à bascule instantanée (`dark` ↔ `light`), indépendant du thème sélectionné.
* **Comportement :**
  * Changement **instantané à chaud** (0 ms, sans rechargement de page ni perte du flux SSE ou de la lecture TTS en cours).
  * Persistance immédiate dans `localStorage`.

---

## 5. Plan de Ticketing du Sprint (`v1.1.0-themes`)

| ID Ticket | Titre | Fichiers Cibles | Critères d'Acceptation & Tests Requis (DoD) | Statut |
| :--- | :--- | :--- | :--- | :--- |
| **THEME-01** | Socle Orthogonal Tokens & Polarité Clair/Sombre | `frontend/index.html`, `frontend/src/index.css`, `frontend/src/styles/tokens.css`, `frontend/src/styles/themes/classic.css`, `frontend/src/styles/themes/jrpg-vn.css`, `frontend/src/themes/registry.ts`, `frontend/src/store/sessionStore.ts` | Extraction de toutes les couleurs/rayons/ombres hardcodés vers les variables CSS `light-dark()`. Gestion indépendante de `data-theme` et `data-mode="dark|light"`. Script anti-flash dans `index.html` + persistance `localStorage`. Tests Vitest : `test_theme_registry_and_persistence`, `test_theme_and_color_mode_update_document_attributes`. | `[ ] À faire` |
| **THEME-02** | Thème Classique, Thème JRPG/VN & Contrôles UI | `frontend/src/components/ThemeSwitcher.tsx`, `frontend/src/components/feed/MessageBubble.tsx`, `frontend/src/components/stage/VisualNovelStage.tsx`, `frontend/src/components/dag/DagTreeView.tsx`, `frontend/src/components/xray/XRayPanel.tsx` | Implémentation complète des thèmes `classic` et `jrpg-vn` (cartouche de nom locuteur, double bordure dorée, Stage étendu `42vh` en mode `vn`), sélecteur de thème et bouton Soleil/Lune. Tests Vitest : `test_vn_theme_renders_speaker_nameplate_and_extended_stage`, `test_color_mode_toggle_works_across_all_themes`. | `[ ] À faire` |
| **THEME-03** | Support Thèmes Externes (`data/themes/`) | `backend/api/config.py`, `backend/config.py`, `frontend/src/themes/loader.ts` | Endpoint `GET /config/themes` validant les fichiers JSON de `data/themes/` via Pydantic (support des paires `[light, dark]` compilées en `light-dark()`, rejet silencieux avec log si invalide) et injection dynamique CSS. Tests pytest + Vitest : `test_custom_theme_endpoint_validates_and_ignores_malformed`, `test_custom_theme_injected_in_registry`. | `[ ] À faire` |
| **THEME-04** | Audit Visuel & Non-Régression Playwright (2×2) | `frontend/e2e/themes.spec.ts` | Exécution des parcours fonctionnels Playwright et génération des 4 captures comparatives (`theme_classic_dark.png`, `theme_classic_light.png`, `theme_jrpg_vn_dark.png`, `theme_jrpg_vn_light.png`) dans `tech_specs/v1.1.0-themes/screenshots/` avec 0 erreur console. | `[ ] À faire` |

---

## 6. Livrables de Clôture de Sprint

À l'issue de la validation des 4 tickets, générer dans `tech_specs/v1.1.0-themes/` :
1. `TEST_REPORT.md` (sorties complètes `pytest`, `vitest run` et `playwright test`),
2. `SPRINT_RUNDOWN.md` (résumé technique et guide de création d'un thème custom JSON/CSS avec support clair/sombre),
3. `screenshots/theme_classic_dark.png`, `screenshots/theme_classic_light.png`, `screenshots/theme_jrpg_vn_dark.png` et `screenshots/theme_jrpg_vn_light.png`.