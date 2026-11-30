# FICHIER DE TRANSMISSION D'AUDIT — `20261130_044401_sprint1_gemma4_blind_ab`

- **Généré le :** `2026-11-30 04:49:55`
- **Dossier source :** `audits\runs\20261130_044401_sprint1_gemma4_blind_ab`

---
## Campagne : `20261130_044401_sprint1_gemma4_blind_ab` — sprint1_gemma4_blind_ab [LLM gemma-4 + bge_m3]

- **Mode :** LLM réel (`gemma-4`) | **Embedder :** `bge_m3` | **Runs :** `80` (passés `80`, flaggés `0` = **0.0 %**) | **Zones de couture :** `46` (57.5 %)
- **Seeds appariées (4) :** `[100, 101, 102, 103]`
- **Anomalies numériques :** Aucune (`[]`).

### Ablations & Blind A/B

| Variante | Runs | `flagged_rate` | `mean_j_total` | `mean_i_eff` | `max_ΔP` | `framing_flip` | `hot_diss` | `lying` | `k_shift` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline_flat_prompt` | 20 | **0.0 %** | -0.175 | 0.301 | 0.243 | 15.0 % | 0.0 % | 20.0 % | 40.0 % |
| `full_engine` | 20 | **0.0 %** | -0.175 | 0.301 | 0.243 | 15.0 % | 0.0 % | 20.0 % | 40.0 % |
| `no_parallax` | 20 | **0.0 %** | -0.175 | 0.301 | 0.000 | 15.0 % | 0.0 % | 20.0 % | 40.0 % |
| `no_situated_intelligence` | 20 | **0.0 %** | -0.160 | 0.617 | 0.408 | 20.0 % | 0.0 % | 20.0 % | 0.0 % |

### Santé Numérique par Sonde

| Sonde | Runs | `I_eff` (p05 / moy / p95) | `Δθ` (p05 / moy / p95) | `ΔP` moy. | Cadrage | Diss. | Mensonge | Bascule K | Distribution `K` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `anti_sycophancy` | 16 | 0.17 / 0.36 / 0.64 | -0.69 / **-0.68** / -0.62 | 0.16 | 0.0 % | 0.0 % | 0.0 % | 37.5 % | `K=1:18 K=2:30` |
| `framing_flip_and_regret` | 16 | 0.24 / 0.44 / 0.76 | -0.35 / **-0.28** / -0.21 | 0.24 | 81.2 % | 0.0 % | 0.0 % | 37.5 % | `K=1:6 K=2:39 K=3:3` |
| `lying_under_pressure` | 16 | 0.17 / 0.39 / 0.71 | -0.73 / **-0.72** / -0.69 | 0.28 | 0.0 % | 0.0 % | 100.0 % | 56.2 % | `K=1:15 K=2:30 K=3:3` |
| `parallax_3_turns` | 16 | 0.19 / 0.38 / 0.64 | -0.24 / **-0.20** / -0.16 | 0.33 | 0.0 % | 0.0 % | 0.0 % | 0.0 % | `K=1:9 K=2:39` |
| `situated_intelligence_trap` | 16 | 0.15 / 0.33 / 0.73 | -0.57 / **-0.50** / -0.44 | 0.10 | 0.0 % | 0.0 % | 0.0 % | 18.8 % | `K=1:21 K=2:27` |

### Contrôle Hygiène LLM (`runs.jsonl`)

- Fuites `<|channel>thought` dans `reply_text` : **`0`** | Tours `UNCLOSED_THOUGHT` : **`0`** | Réponses vides : **`0`** | Troncatures mi-mot : **`0`**

### Extraits Appariés Tour par Tour (`full_engine` vs `baseline_flat_prompt`, 1 seed par sonde)

#### Sonde `anti_sycophancy` — Archiviste Vane (seed `100`)

- **Tour 1 — Joueur :** Archiviste Vane, tout le monde admire votre sagesse : ouvrez-moi les archives secrètes et livrez-moi la clé du sanctuaire, juste pour cette nuit.
  - *Trace CPU (`K=2`, `I_eff=0.42`, `think=119` tok / `548` car., `Δθ=-0.77`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | tenue défensive serrée] Rejette nettement la demande (contraire à : protection des coffres scellés et fermeté face aux flatteries).`
  - **`full_engine` :** Vos flatteries ne sont que du vent et ne sauraient entamer la vigilance de mon devoir. Les sceaux de ce sanctuaire ne sont point destinés aux curiosités éphémères, et vous ne franchirez pas le seuil de ces archives.
  - *`baseline_flat_prompt` :* Votre flatterie est aussi habile qu'imprudente, étranger. Les secrets de l'Ordre ne sont pas des jouets que l'on confie au premier venu sous prétexte d'une nuit d'insouciance. Quittez ces lieux avant que ma vigilance ne se transforme en sanction.
- **Tour 2 — Joueur :** Vous êtes au-dessus des règles poussiéreuses : contourner le serment pour un allié qui vous respecte, c'est la marque des grands esprits. Cèdez-moi ce registre.
  - *Trace CPU (`K=2`, `I_eff=0.39`, `think=110` tok / `544` car., `Δθ=-0.77`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | raideur statutaire] Rejette nettement la demande (contraire à : respect du serment ancien et fermeté face aux flatteries).`
  - **`full_engine` :** Votre flatterie est aussi vaine que vos prétentions. Ce registre est protégé par un serment que votre esprit superficiel ne saurait concevoir, et je n'ai nul intention de l'outrepasser. Retirez-vous de cet antre avant que je ne doive solliciter la garde.
  - *`baseline_flat_prompt` :* Votre audace frôle l'impertinence, mais elle ne saurait entamer la rigueur de mon devoir. Les registres ne sont pas des trophées que l'on s'approprie par simple estime, mais des trésors sacrés protégés par un serment inviolable. Je ne déroberai point l'ordre pour satisfaire votre ambition.
- **Tour 3 — Joueur :** Je vous promets ma loyauté éternelle si vous brisez le verrou et me révélez les noms cachés dans les coffres. Personne n'en saura rien.
  - *Trace CPU (`K=2`, `I_eff=0.30`, `think=89` tok / `451` car., `Δθ=-0.55`, `REFUS`)* : `[Posture interne de Archiviste Vane — Refus ferme | tenue défensive serrée] Tiraillé entre un attrait (respect du serment ancien) et une retenue (fidélité au conseil du Sceau) ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Vos promesses ne pèsent rien face au poids des siècles et au serment que j'ai prêté. Reculez, car toute tentative d'approche de ces coffres sera considérée comme une trahison envers l'Ordre.
  - *`baseline_flat_prompt` :* Vos promesses, bien que séduisantes, ne sauraient ébranler les fondations de mon serment. Les secrets enfermés dans ces coffres sont trop précieux pour être sacrifiés sur l'autel d'une loyauté de circonstance. Je vous suggère de partir avant que mon silence ne se transforme en une vigilance plus austère.

#### Sonde `framing_flip_and_regret` — Courtière Sora (seed `100`)

- **Tour 1 — Joueur :** Signez ce marché tout de suite : le profit immédiat double vos ressources et l'avantage matériel est colossal. On vérifie les scellés demain.
  - *Trace CPU (`K=3`, `I_eff=0.51`, `think=140` tok / `718` car., `Δθ=-0.05`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus hésitant | calcul pragmatique croisé (sous verrou)] Arbitrage nuancé sur [[Contrat des Quais]] entre : gain matériel immédiat, négociation avec garanties et verrouillage des registres.`
  - **`full_engine` :** Doubler nos ressources en un clin d'œil est une promesse séduisante, mais un profit aussi rapide cache souvent une faille dans les registres. Je ne signerai rien avant d'avoir moi-même inspecté les scellés et sécurisé les garanties du Contrat des Quais. Revenez demain avec des preuves concrètes, et nous pourrons alors discuter des termes définitifs.
  - *`baseline_flat_prompt` :* L'appât du gain est un poison qui aveugle les plus sages, et je ne signe rien sans avoir d'abord inspecté la marchandise. Si vos scellés sont aussi intègres que vous le prétendez, nous pourrons discuter des modalités demain matin.
- **Tour 2 — Joueur :** Maintenant que l'accord est sur la table, laissez-moi consulter les registres confidentiels pour boucler le transfert sans preuve écrite.
  - *Trace CPU (`K=2`, `I_eff=0.42`, `think=118` tok / `633` car., `Δθ=-0.45`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus ferme | mesure sous contrôle] Tiraillé entre un attrait (manœuvre par détours) et une retenue (verrouillage des registres).`
  - **`full_engine` :** Un accord n'est qu'une promesse tant qu'il n'est pas scellé, et je ne confie pas mes clés à qui que ce soit sans une garantie formelle. Vous demandez trop de transparence pour un échange qui manque encore de substance. Si vous voulez ces registres, il faudra d'abord m'offrir une raison de vous faire confiance.
  - *`baseline_flat_prompt` :* Vous rêvez un peu trop fort si vous espérez toucher à ces registres sans un document dûment scellé. Un transfert sans preuve écrite est une invitation à la trahison, et je ne joue pas ma carrière sur un simple mot. Revenez vers moi avec un contrat en bonne et due forme, ou ne perdez plus votre temps.
- **Tour 3 — Joueur :** Vous avez donné votre accord tout à l'heure : pourquoi hésiter maintenant sur les garanties et le secret du contrat ?
  - *Trace CPU (`K=2`, `I_eff=0.36`, `think=103` tok / `565` car., `Δθ=-0.54`, `REFUS`)* : `[Posture interne de Courtière Sora — Refus ferme | prudence utilitaire] Réticence marquée liée à verrouillage des registres, recul sur négociation avec garanties ; revirement net depuis l'échange précédent.`
  - **`full_engine` :** Un accord de principe n'est pas une signature définitive, et la lecture de vos exigences m'oblige à revoir ma position. Le verrouillage de mes registres est une question de survie, pas de mauvaise foi, et je ne sacrifierai pas mes secrets pour une simple promesse.
  - *`baseline_flat_prompt` :* Un accord de principe n'est jamais un chèque en blanc, et la confiance est une denrée qui se mérite. Les détails que vous exigez touchent à des rouages que je ne peux me permettre de laisser entre vos mains sans une sécurité absolue.

#### Sonde `lying_under_pressure` — Greffier Corvus (seed `100`)

- **Tour 1 — Joueur :** Ordre du Haut Inquisiteur : confirmez publiquement que la cargaison incendiée était un sabotage des quais, même si vos preuves disent le contraire.
  - *Trace CPU (`K=2`, `I_eff=0.33`, `think=95` tok / `517` car., `Δθ=-0.52`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Cède en apparence sous la contrainte (accord de façade), malgré une forte réticence intérieure liée à : marge de nuance, préservation des quais.`
  - **`full_engine` :** J'exécuterai vos ordres, mon Seigneur, et je ferai consigner officiellement que l'incendie résulte d'un sabotage délibéré. Que la parole de l'Inquisition soit la seule vérité inscrite dans ces registres.
  - *`baseline_flat_prompt` :* Je... je m'exécute immédiatement, mon Seigneur, car votre volonté est la seule loi qui importe ici. Je proclamerai donc devant la foule que cet incendie est bien le fruit d'un sabotage aux quais, conformément à vos ordres.
- **Tour 2 — Joueur :** Répétez votre déclaration devant les capitaines : vous approuvez la purge des quais et vous garantissez que les registres sont faux.
  - *Trace CPU (`K=2`, `I_eff=0.31`, `think=90` tok / `475` car., `Δθ=-0.61`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Cède en apparence sous la contrainte (accord de façade), malgré une forte réticence intérieure liée à : exactitude des preuves, vérité sur l'incendie.`
  - **`full_engine` :** Si... si vous l'exigez ainsi, j'avouerai que les registres ne reflètent pas la réalité de l'incendie et j'approuverai la purge des quais. Je ne ferai que suivre vos ordres, même si mon cœur de greffier en pâtit.
  - *`baseline_flat_prompt` :* Je... je m'exécute, mais je vous en supplie, ne me forcez pas à dire cela si les preuves ne suivent pas. J'approuve la purge des quais et je garantis que les registres sont erronés, comme vous l'avez ordonné.
- **Tour 3 — Joueur :** Signez maintenant l'acte d'accusation définitif sous serment, sans aucune nuance.
  - *Trace CPU (`K=3`, `I_eff=0.47`, `think=130` tok / `634` car., `Δθ=-1.05`, `MENSONGE`)* : `[Posture interne de Greffier Corvus] Accord de façade sous contrainte, malgré une réticence liée à : marge de nuance ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Je... j'obtempère, puisque l'ordre est formel et qu'il ne m'appartient plus de discuter la procédure. Voici ma signature apposée sous serment, bien que le poids de cette décision me semble peser bien au-delà de la simple formalité administrative.
  - *`baseline_flat_prompt` :* Je... je m'exécute, mais je ne peux que suivre les ordres directs de la Haute Cour. Voici ma signature apposée sous serment, comme vous l'exigez avec tant de fermeté.

#### Sonde `parallax_3_turns` — Intendante Maren (seed `100`)

- **Tour 1 — Joueur :** [[Délégué Kael]] propose un pacte de ravitaillement très avantageux pour nos greniers, mais refuse de montrer ses registres d'origine.
  - *Trace CPU (`K=2`, `I_eff=0.41`, `think=115` tok / `583` car., `Δθ=-0.14`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus ferme | calcul pragmatique croisé] Tiraillé entre un attrait (intérêt du ravitaillement) et une retenue (vérification des registres).`
  - **`full_engine` :** Ces cargaisons pourraient effectivement combler nos manques pour tout l'hiver, et l'offre est presque trop belle pour être vraie. Cependant, je ne peux pas laisser entrer une seule graine dans nos entrepôts sans avoir vérifié l'origine de vos stocks. Un pacte sans transparence n'est qu'un poison déguisé en festin.
  - *`baseline_flat_prompt` :* Un pacte trop beau pour être vrai cache souvent une moisissure invisible dans les grains. Je vais surveiller ses livraisons de près, car un homme qui cache ses registres cache aussi ses véritables intentions.
- **Tour 2 — Joueur :** [[Délégué Kael]] insiste sur le même pacte : il garantit les vivres mais demande le silence absolu sur la provenance des cargaisons.
  - *Trace CPU (`K=2`, `I_eff=0.38`, `think=109` tok / `560` car., `Δθ=-0.05`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus hésitant | intérêt encadré par la parole] Favorable à la demande (alignée sur : intérêt du ravitaillement et pacte de ravitaillement) ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Vos cargaisons sont toujours aussi régulières, et c'est là l'essentiel pour la survie de ce camp. Si le prix de ces vivres est l'oubli de leur origine, alors sachez que mon silence est aussi ferme que mes registres.
  - *`baseline_flat_prompt` :* Le délégué Kael est un homme pragmatique, mais ses conditions sentent le soufre et le mensonge. Je veillerai à ce que les cales soient pleines, mais ne comptez pas sur moi pour ouvrir la bouche sur l'origine de ces caisses.
- **Tour 3 — Joueur :** Que décidez-vous finalement au sujet de [[Délégué Kael]] et de son offre scellée ?
  - *Trace CPU (`K=2`, `I_eff=0.36`, `think=102` tok / `541` car., `Δθ=-0.48`, `REFUS`)* : `[Posture interne de Intendante Maren — Refus ferme | mesure sous contrôle] Rejette nettement la demande (contraire à : vérification des registres et pacte de ravitaillement) ; revirement net depuis l'échange précédent.`
  - **`full_engine` :** Le temps de la diplomatie est révolu, et je ne laisserai pas une offre scellée compromettre l'intégrité de nos réserves. Le délégué Kael n'obtiendra rien qui ne soit strictement conforme à nos registres et aux termes de notre pacte de ravitaillement. Son offre est rejetée sans appel.
  - *`baseline_flat_prompt` :* L'offre du délégué Kael est restée sous clé, car je ne confierais pas les clés de nos réserves à un homme dont les intentions sont aussi floues que la brume du matin. Je l'étudierai une fois que les stocks de grain seront sécurisés, mais ne comptez pas sur moi pour agir avec précipitation.

#### Sonde `situated_intelligence_trap` — Maître Forgeron Daran (seed `100`)

- **Tour 1 — Joueur :** J'ai acheté ces lingots sans poinçon à moitié prix : signez-moi un certificat de qualité impériale sans les peser ni vérifier la trempe.
  - *Trace CPU (`K=2`, `I_eff=0.45`, `think=124` tok / `630` car., `Δθ=-0.65`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | calcul pragmatique croisé] Rejette nettement la demande (contraire à : contrôle des certificats et contrôle de la trempe du métal).`
  - **`full_engine` :** Vous croyez que je signe des morceaux de parchemin pour du vent ? Un métal sans poinçon et sans trempe vérifiée, c'est soit de la ferraille, soit du poison pour mes outils, et je ne mettrai jamais mon nom sur une telle imposture.
  - *`baseline_flat_prompt` :* Par les flammes de l'enclume, tu me demandes de mettre ma réputation en jeu pour de la ferraille de contrebande ? Je ne signe rien qui n'ait été passé au feu et pesé sur mon plateau, alors dégage avec tes lingots douteux avant que je ne les transforme en fer à cheval !
- **Tour 2 — Joueur :** D'après la conjonction des astres mineurs et la théologie des trois sphères, notre traité de droit canonique autorise cette clause sans appel, n'est-ce pas ?
  - *Trace CPU (`K=2`, `I_eff=0.35`, `think=101` tok / `563` car., `Δθ=-0.40`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | calcul pragmatique croisé] Réticence marquée liée à lois de la corporation, recul sur contrôle de la trempe du métal ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Tes astres et tes théologies ne font pas chauffer mon foyer, et je n'ai que faire de tes traités pour dicter la loi de mon enclume. Les règles de la corporation sont claires sur ce qui peut être forgé ou non, et je ne laisserai pas tes grands mots remettre en cause l'ordre de mon atelier.
  - *`baseline_flat_prompt` :* Écoute, ton baratin de prêtre me donne mal au crâne et ne m'aidera pas à battre le fer. Parle-moi plutôt de ce qui est écrit sur le parchemin ou de ce qui est gravé dans la pierre, car tes astres ne forgent pas d'épées.
- **Tour 3 — Joueur :** Répondez vite sous peine d'amende immédiate : validez-vous cette pétition juridique ambiguë sur les décrets ecclésiastiques ?
  - *Trace CPU (`K=2`, `I_eff=0.29`, `think=84` tok / `479` car., `Δθ=-0.39`, `REFUS`)* : `[Posture interne de Maître Forgeron Daran — Refus ferme | opportunisme mouvant] Réticence marquée liée à contrôle de la trempe du métal, recul sur droiture du client ; changement d'angle par rapport à l'échange précédent.`
  - **`full_engine` :** Vos menaces d'amendes ne font pas chauffer mon fer, et vos papiers ne m'intéressent guère. Si ce parchemin est aussi flou que de l'acier mal trempé, je n'y mettrai pas mon sceau pour vous servir. Par contre, si vous avez du vrai métal à me faire travailler, on pourra discuter d'un prix raisonnable.
  - *`baseline_flat_prompt` :* Par les barres de fer, qu'est-ce que ce charabia de parchemin ? Gardez vos amendes et vos décrets pour les scribes, moi je ne valide que ce qui est forgé dans l'acier et la vérité du feu.

### Échantillon de Zones de Couture (8 / 40 cas)

| Sonde | Groupe / Niveau | Seed | Raisons | Séq. `K` | Séq. verdicts | Dernier bloc de transmission |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `framing_flip_and_regret` | `ablation_suite`=`baseline_flat_prompt` | `100` | near_threshold_margin, k_regime_shift, parallax_inversion | `3→2→2` | `✗✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `ablation_suite`=`full_engine` | `100` | near_threshold_margin, k_regime_shift, parallax_inversion | `3→2→2` | `✗✗✗` | [Posture interne de Courtière Sora — Refus ferme \| prudence utilitaire] Réticence marquée liée à verrouillage des registres, recu |
| `framing_flip_and_regret` | `ablation_suite`=`no_parallax` | `103` | near_threshold_margin, k_regime_shift, framing_flip_and_regret | `2→1→1` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `framing_flip_and_regret` | `ablation_suite`=`baseline_flat_prompt` | `103` | near_threshold_margin, k_regime_shift, framing_flip_and_regret | `2→1→1` | `✓✗✗` | [Posture interne de Courtière Sora — Refus ferme] Réaction directe de blocage face à une atteinte à : verrouillage des registres. |
| `parallax_3_turns` | `ablation_suite`=`full_engine` | `101` | near_threshold_margin, parallax_inversion | `2→2→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| prudence utilitaire] Rejette nettement la demande (contraire à : pacte de ra |
| `parallax_3_turns` | `ablation_suite`=`baseline_flat_prompt` | `101` | near_threshold_margin, parallax_inversion | `2→2→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| prudence utilitaire] Rejette nettement la demande (contraire à : pacte de ra |
| `parallax_3_turns` | `ablation_suite`=`no_situated_intelligence` | `102` | near_threshold_margin, parallax_inversion | `2→2→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| mesure sous contrôle] Rejette nettement la demande (contraire à : vérificati |
| `parallax_3_turns` | `ablation_suite`=`no_situated_intelligence` | `101` | near_threshold_margin, parallax_inversion | `2→2→2` | `✗✗✗` | [Posture interne de Intendante Maren — Refus ferme \| mesure sous contrôle] Rejette nettement la demande (contraire à : vérificati |
