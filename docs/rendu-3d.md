# Spike P2 — rendu 3D isométrique Three.js

Contrat : `docs/15-rendu-3d-isometrique.md` du dépôt formateur (décision du 28/11/2026). Branche `feat/p2-threejs-renderer`, partie de `feat/p0-09-sonde-charge` (4d5eb88), qui contient tout le socle P0. **P2 non bloquant ; rien n'est fusionné.**

> Statut (28/11/2026, soir) : personnages et caisse **validés artistiquement pour la version pédagogique** et intégrés (voir « Modèles intégrés »). Le reste du décor reste en primitives provisoires ; seconde passe artistique après validation du parcours pédagogique.

## Ce qui change / ce qui ne change pas
- **Inchangé** : `src/domain.mjs`, `src/postgres.mjs`, migrations, routes `/api/*`, persistance, commandes clavier et boutons, collisions, règle de proximité, textes de statut, gabarit HTML.
- **Serveur** : la liste blanche des fichiers statiques gagne `/render/*.js` et `/vendor/three/three.{module,core}.js` (servis depuis `node_modules`, chemins explicites, aucun service générique de répertoire).
- **Client** : le dessin est sorti de `app.js`. `app.js` reste la source de l'état et des coordonnées ; il transmet une *frame* (`frameFrom(world, pos, player)`) à la couche de rendu.

```
public/app.js                 contrôleur de jeu (inchangé sauf l'appel de rendu)
public/render/scene-model.js  pur, sans DOM : choix du renderer, (x,y)→(x,0,z=y), chemin décoratif, frame
public/render/renderer-2d.js  dessin Canvas 2D d'origine, extrait sans changement visuel
public/render/renderer-3d.js  Three.js : scène, caméra orthographique fixe, primitives provisoires
public/render/mount.js        sélection, bascule 2D, remplacement de canvas
```
Interface d'un renderer : `{ kind, canvas, render(frame), resize(), destroy() }`.

## Choix techniques
- **Three.js 0.186.1**, version exacte dans `package.json` + `package-lock.json`, dépendance de production (donc présente dans l'image Docker via `npm ci --omit=dev`). Import map local `three → /vendor/three/three.module.js`. Aucun bundler, aucun CDN ; vérifié : aucune requête hors origine pendant le chargement.
- Caméra orthographique **fixe**, azimut 45°, élévation atan(1/√2) ≈ 35,26°. L'axe x logique part vers le bas à droite et l'axe y vers le bas à gauche, comme en 2D : les flèches ont le même sens à l'écran dans les deux modes. Le cadrage est calculé à partir de l'emprise projetée du décor.
- Rendu **à la demande** (pas de boucle d'animation) : une image par changement d'état ou redimensionnement. DPR plafonné à 2, ombres PCF 1024², éclairage hémisphérique + soleil, matériaux mats.
- Même gabarit que le canvas 2D (800/520) : la mise en page ne bouge pas.
- `destroy()` libère géométries, matériaux, textures d'étiquettes et le contexte WebGL.

## Sélection et bascule 2D
- `?renderer=2d` : rendu 2D explicite, sans message. `?renderer=3d` ou aucun paramètre : 3D (**défaut de cette branche** ; le choix du défaut reste une décision humaine, cf. `DEFAULT_RENDERER` dans `scene-model.js`).
- Bascule automatique vers le 2D si : WebGL2 indisponible, module Three.js non chargé, erreur pendant le rendu 3D, perte du contexte WebGL en cours de partie.
- Un canvas ne reçoit jamais deux types de contexte : `mount.js` crée un canvas neuf à chaque bascule (même `id`).
- La bascule est signalée dans `#renderer-note`, un bandeau distinct de `#status` qui ne modifie pas l'état métier. Le mode actif est exposé par `document.body.dataset.renderer` (utilisé par les tests) ; le détail de la bascule est écrit dans la console.

## Lancer
```sh
npm ci
# 3D (défaut) : http://127.0.0.1:8080/   — 2D : http://127.0.0.1:8080/?renderer=2d
E2E_URL=http://127.0.0.1:8080 E2E_RENDERER=3d node tests/e2e/browser.mjs --compose
E2E_URL=http://127.0.0.1:8080 E2E_RENDERER=2d node tests/e2e/browser.mjs --compose
E2E_URL=http://127.0.0.1:8080 node tests/e2e/renderer-fallback.mjs
```

## Résultats exécutés le 28/11/2026
Pile Compose **isolée** (projet `guildops-3d`, port 8094, volume dédié), image construite depuis cette branche, Chrome headless, 1366×768.

| Vérification | Résultat |
|---|---|
| `npm test` | 17 tests : 15 OK, 2 ignorés (PostgreSQL, faute de `TEST_DATABASE_URL`), 0 échec |
| `scripts/smoke-compose.mjs` | OK : session, inventaire, rejeu après recréation de l'API et de la base, reset déterministe |
| `browser.mjs --compose`, mode 3D | OK : création, déplacement clavier, quête, récompense, anti-doublon, rechargement, panne API visible, recréation API |
| `browser.mjs --compose`, mode 2D | OK : mêmes 7 étapes |
| `renderer-fallback.mjs` | OK : 3D nominal + resize (1366 → 900 → 600), 2D explicite, WebGL refusé par script, WebGL désactivé côté navigateur (`--disable-webgl`), Three.js injoignable, perte de contexte en jeu ; dans chaque cas de bascule, quête complète en 2D |

Mesures (`docs/preuves-rendu-3d/mesures.json`) — **à requalifier sur le navigateur cible** :
- Le WebGL du navigateur headless est **SwiftShader (rendu logiciel)** : ce n'est pas un GPU réel.
- Le temps par image est le temps CPU de `renderer.render` (soumission, pas le temps GPU) : médiane ≈ 0,5–1,1 ms, maximum ≈ 3,2 ms sur 9 déplacements.
- Scène : 129 draw calls, 3 240 triangles, DPR 1.
- Téléchargé au premier chargement : ≈ 2,1 Mo, dont 2,07 Mo pour Three.js (non minifié, non compressé par le serveur Node). Le module 3D est chargé à la demande : le mode `?renderer=2d` ne le télécharge pas.
- Montage du renderer après navigation : ≈ 80–140 ms en local.

Aucun seuil de performance n'est déclaré.

Captures : `docs/preuves-rendu-3d/` (3D arrivée et quête terminée, 2D, fallback WebGL, perte de contexte, largeur 600 px, API arrêtée en 3D).

## Limites connues
- Les primitives sont des **formes de test**, pas un style validé.
- Le chemin et la façade n'existent qu'en 3D (le code de dessin 2D est repris tel quel) ; ils sont décoratifs, sans collision. La façade est hors plateau pour ne masquer ni bloquer aucune case.
- En 3D, l'étiquette du PNJ est surélevée pour rester lisible au contact du joueur ; en 2D, le chevauchement d'origine subsiste.
- Le nombre de draw calls n'est pas optimisé (une tuile = un mesh ; l'instanciation est possible si la mesure sur GPU réel le justifie).
- La CI n'exécute pas les tests navigateur (même situation qu'avant cette branche).
- Les tests PostgreSQL unitaires n'ont pas été rejoués ici (code non modifié) ; la persistance est couverte par le smoke Compose et par l'E2E `--compose`.

## Modèles intégrés
| Fichier servi | Source (dépôt d'assets, pipeline Blender) | SHA-256 | Usage |
|---|---|---|---|
| `/models/CH_Adventurer.glb` (207 048 o, 2 982 triangles) | `assets-3d/CH_Adventurer`, original, propriété du projet | `eaa46069…f84f2` | joueur ; maître de guilde avec palette recolorée |
| `/models/PR_Crate.glb` (14 008 o, 180 triangles) | `assets-3d/PR_Crate`, original, propriété du projet | `945c465b…a0a9641` | 3 caisses de décor devant la guilde, hors plateau |
| `/models/PR_MayorHat.glb` (15 240 o, 185 triangles) | `assets-3d/PR_MayorHat`, original (script bpy), propriété du projet ; copie de revue : `docs/assets/PR_MayorHat/` | `91fac69c…c4c35ce88` | chapeau du maire (arbre, tête du maire) ; chargé à part, repli primitif si absent |
| `/models/PR_Bridge.glb` (40 524 o, 592 triangles, 2 nœuds) | `assets-3d/PR_Bridge`, original (script bpy), propriété du projet ; copie de revue : `docs/assets/PR_Bridge/` | `d2d2d025…fd047403` | pont de la mare (« Le pont qui grince »), planche desserrée en nœud séparé ; chargé à part, repli primitif si absent ; le dépôt de bois réutilise `PR_Crate` |

- Chargement asynchrone par `GLTFLoader` (Three.js de `node_modules`, même version, servi en liste blanche avec `BufferGeometryUtils` et `SkeletonUtils`). Les primitives restent affichées pendant le chargement et **définitivement si les modèles sont injoignables** : la quête reste complète (scénario `3d-modeles-injoignables`). `stats().models` vaut `pending`, `loaded` ou `failed`.
- Maître de guilde : élément graphique manquant traité simplement. C'est le même modèle, avec une copie de sa palette où la tunique passe à l'or #C99A50 (fiche de direction artistique) et les cheveux au gris. Aucun nouvel asset.
- Les personnages regardent la caméra au départ, puis dans le sens de leur dernier déplacement.
- Mesures (`renderer-fallback.mjs`, même machine que ci-dessus) : téléchargement total 2 475 Kio contre 2 093 Kio (+115 Kio de chargeur, +216 Kio de modèles) ; 14 600 triangles contre 3 240 ; 129 draw calls ; rendu médian 0,6 ms, max 0,9 ms. Le test exclut les URL `blob:` de même origine (textures embarquées décodées en mémoire) de la règle « aucune requête hors origine ».
- Les caisses sont posées hors des cases jouables : aucune collision, aucun effet métier.

## Assets nécessaires à l'habillage définitif (à valider avant production)
Format proposé : glTF binaire (`.glb`), source Blender conservée, Y vers le haut, **1 unité = 1 case**, origine au sol au centre de l'emprise, provenance et licence documentées (originaux ou licence compatible). Budgets et dimensions : à fixer après mesure sur GPU réel.

| # | Asset | Rôle / contrainte | Remplace |
|---|---|---|---|
| 1 | Tuile herbe, 2 variantes | Damier lisible ; joints visibles pour lire la grille de déplacement | `BoxGeometry` verte |
| 2 | Tuile chemin + raccords (droit, angle, T, extrémité) | Décor seul, aucune collision | dalle beige |
| 3 | Bord du plateau (terre / socle) | Lisibilité des limites du monde 9×9 | socle brun |
| 4 | ~~Avatar joueur~~ **intégré** : `CH_Adventurer` | — | — |
| 5 | Maître de guilde : **provisoire**, `CH_Adventurer` recoloré | modèle dédié (silhouette distincte) en seconde passe | — |
| 6 | Façade de la guilde (porte, toit, bannières) | Hors plateau, à l'arrière ; ne masque aucune case jouable | boîte + prisme |
| 7 | Végétation de bordure, 2–3 variantes | Décor hors plateau | cônes |
| 8 | Plaque d'étiquette de nom (style UI) | À traiter avec le chevauchement des étiquettes | sprite texte |
| 9 | Icône badge de guilde (UI 2D, Aseprite possible) | Optionnelle : l'inventaire est aujourd'hui textuel | — |
| 10 | Palette et matériaux de référence + réglage de la lumière | Cohérence du diorama low-poly chaleureux | palette de `renderer-3d.js` |

Hors liste (nouvelles mécaniques ou P2 explicitement exclus) : animations, effets, marqueur d'interaction, PNJ supplémentaires.
