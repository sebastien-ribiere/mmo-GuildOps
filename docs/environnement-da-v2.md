# DA V2 — environnement, bâtiments et mobilier du village

Branche `feat/da-v2-environnement` (depuis `main` 0c29700, 29/11/2026). **À valider artistiquement.** Rien n'est fusionné ni déployé ; tag `tp-socle-qualifie-2026-11-28` intact.
Référence : `docs/22-da-livre-illustre-figurines.md` (dépôt formateur, branche `docs/da-livre-illustre-figurines`), docs/15, 16, 10, 12. Même direction que les douze figurines validées : livre illustré, figurines et décors de plateau peints, mid-poly stylisé, matériaux mats, biseaux, couleurs nuancées.

Comparaisons côte à côte (même caméra, même lumière, même fenêtre 1920×1080) : `docs/preuves-environnement/comparaison-{arrivee-hall,atelier-forge,place-du-tournoi,mare-pont}.webp`. Captures brutes avant/après/repli, 8 points de vue × 2 résolutions : `docs/preuves-environnement/`.

## Ce qui est livré

| Famille (GLB du jeu) | Contenu | Objets | Triangles | Atlas | Octets | Produit par |
|---|---|---:|---:|---:|---:|---|
| KIT_Contenants | caisses ×3, tonneaux debout/couché, sac, pile de sacs, paniers ×2, tas de bois | 10 | 8 758 | 1024 | 736 k | Haiku (A1) |
| KIT_Mobilier | banc, lanternes ×2, panneau directionnel, tableau des contrats, clôture, barrière, palissade, poteau, tables ×3 (cartes de Léon, essais de Merlinda) | 12 | 8 846 | 1024 | 771 k | Haiku (A2) |
| KIT_Arbres | chêne, sapin, bouleau, fruitier, arbre au chapeau (branche dégagée pour la quête), souches ×2, rondin, pile de rondins | 9 | 8 982 | 1024 | 673 k | Haiku (B1) |
| KIT_Nature | buissons ×2, rochers ×3, herbes ×2, fougère, fleurs ×3, champignons, roseaux, nénuphars | 14 | 5 359 | 1024 | 611 k | Haiku (B2) |
| KIT_Equipements | puits, étals ×2, dépôt de bois (cible de quête), râtelier, enclume, rouage, tas d'engrenages, bannière, drapeau, cloche, pilier de porte | 12 | 16 200 | 1024 | 1 137 k | Haiku (D) |
| *KIT_Archi* (non servi) | 13 modules paramétriques `archi.py` + 17 démos : murs de pierre, colombages (3 motifs), pignon, poutre, portes ×2, fenêtres ×2, volet, toits tuile/ardoise/chaume, cheminée, enseigne, auvents ×2, marches, soubassement | 17 | 11 058 | 1024 | 944 k | Haiku (C) |
| BLD_Village | hall de la guilde, atelier de maintenance, forge à automates, maisons A (boulanger), B (haute à pignon sur rue), C (chaumière) | 6 | 50 436 | **2048** | 3 678 k | Sonnet, avec les modules C |
| KIT_Sol | cases d'herbe ×2, de chemin pavé ×2, d'eau | 5 | 848 | 512 | 82 k | Sonnet |
| PR_Bridge (V2) | pont de la mare, nœud `PR_Bridge_Plank` conservé (quête « Le pont qui grince ») | 2 | 4 728 | 512 | 309 k | Sonnet |

Chaque famille : un GLB, **un nœud par objet, un seul matériau (Principled mat, rugosité 0,88, métal 0), une seule texture couleur** (atlas peint cuit, JPEG embarqué), aucune extension glTF, origine au sol, face avant +Z glTF.
Bâtiments (budget indicatif 5–15 k / maisons 3–8 k) : hall 17 316 (au-dessus de 15 k, voir écarts), atelier 11 336, forge 2 192, maisons 7 475 / 7 143 / 4 974.

Pour chaque famille, dans `docs/assets/<famille>/` : `build/build.py` (bpy reproductible), `source/<famille>.blend` (texture empaquetée), `asset-manifest.json` (triangles, emprise, hauteur et z min par objet, octets, SHA-256, texture, provenance, versions), `review/<famille>_{jeu,face}.webp` (planche : caméra du jeu et face, figurine de Gérard pour l'échelle). Les exports et textures se régénèrent (ignorés par git, comme pour les figurines) ; le GLB servi est dans `public/models/`.

## Pipeline (capitalisé sur celui des figurines)

- `docs/assets/_kit/kit.py` (nouveau, Sonnet) au-dessus de `_figurines/figurine.py` (inchangé) : palette peinte partagée (52 teintes : bois, métaux peints, pierres, enduits, toitures, tissus, végétation, couleurs vives, or et sarcelle de la guilde), **reflets d'arêtes « brossés à sec »** (masque d'arête du nœud Bevel de Cycles, cuit au pixel), veinage du bois, tremblé de sculpteur, rochers taillés, masses végétales ; `run_kit` assemble une famille (cuisson commune dans un atlas, découpe par objet, export, manifeste, planches) ; pivots pour un nœud animé par le jeu. Exemple de référence : `_kit/exemple/` ; brief commun des sous-agents : `_kit/BRIEF.md`.
- Bâtiments : `BLD_Village/build/build.py` compose les modules du lot C ; les faces jamais vues par la caméra fixe (arrière et côté ouest ; arrière et côté nord pour la chaumière tournée) sont des dalles peintes.
- Outils : Blender 4.5.17 LTS en ligne de commande, en parallèle (un processus et un dossier par famille). Blender MCP non utilisé (instance partagée, aucune valeur ajoutée pour une production scriptée). Aucun générateur, aucune banque d'assets, aucun service payant, aucun réseau. Provenance : 100 % procédural, original.

## Intégration (rendu seulement)

- `public/render/village-decor.js` (nouveau, données pures, testable sous Node) : familles de décor, objets posés sur les **cases solides existantes** (arbres, caisses, enclume, forge, tableau, poteau, puits, table de cartes, cloche, banc, étals, table d'essais, piliers, palissade), bâtiments, composition à la main (abords du hall et de l'atelier, mare, lisière), couverture basse déterministe sur l'herbe libre.
- Règles vérifiées par `tests/decor.test.mjs` sur les manifestes réels : objet haut (> 0,25 u) seulement sur case solide ou hors carte au nord/ouest (derrière la zone jouable vue de la caméra sud-est) ; rien sur un chemin, sur la case d'un personnage, d'une cible ou d'une case voisine ; décor bas seulement devant la carte ; placements déterministes ; carte inchangée. Le test a détecté un râtelier débordant sur une case libre (corrigé).
- `renderer-3d.js` : chargement indépendant de chaque famille ; décor statique **fusionné par famille et par tranche de 5 × 5 cases** (un appel de dessin par tranche, culling conservé) ; couverture basse sans ombre portée ; cases de sol instanciées (un appel par variante) ; corps des cibles « arbre au chapeau » et « dépôt de bois » habillés par le kit (support du chapeau, étiquettes, états inchangés) ; lisière de pré hors carte au nord et à l'ouest ; enseigne du hall relevée au-dessus du toit ; cadre d'ombre resserré (±9 u autour du joueur). `stats()` expose l'état de chaque famille, le nombre de maillages de décor et la mémoire de textures estimée.
- **Repli** : une famille absente (ou refusée) laisse exactement les primitives de `main` pour les cases qu'elle habille ; sol, arbres, hall et atelier primitifs restent tant que leur famille n'est pas chargée. Renderer 2D inchangé.
- `server.mjs` : liste blanche étendue à `village-decor.js` et aux 7 GLB. Inchangés : API, PostgreSQL, quêtes, coordonnées, collisions, interactions, parcours, caméra.

## Mesures (avant/après reproductibles)

`tests/e2e/environnement.mjs` contre deux serveurs volatils locaux : `main` 0c29700 (worktree détaché) sur :8123, la branche sur :8124. Même Chrome 157 headless (ANGLE/**SwiftShader, rendu logiciel**), mêmes fenêtres, même trajet clavier depuis l'apparition, mêmes 8 points de vue, 48 rendus échantillonnés. « Repli » = branche avec tous les GLB de décor refusés. Données brutes : `docs/preuves-environnement/mesures-{avant,apres,repli}.json`.

| 1366×768 | Avant | Après | Repli |
|---|---:|---:|---:|
| Appels de dessin (fin de trajet / par vue) | 401 / 246–401 | **135 / 125–165** | 373 / 215–373 |
| Triangles dessinés, ombres comprises (fin / par vue) | 284 k / 228–295 k | 481 k / 409–596 k | 278 k |
| Géométries résidentes | 242 | 126 | 239 |
| Textures (nombre / mémoire GPU estimée) | 48 / ~67 Mio | 55 / 116 Mio | 48 / 67 Mio |
| GLB téléchargés | 6,94 Mio | 14,52 Mio | 7,19 Mio |
| Modèles prêts après « Rejoindre » | 1,12 s | 1,32 s | 1,17 s |
| Tas JS | 16,5 Mio | 28,8 Mio | 16,9 Mio |
| Rendu CPU `render()` médiane / p90 | 1,1 / 2,2 ms | **0,7 / 1,0 ms** | 1,1 / 1,8 ms |
| Frame complète (CPU + lecture d'un pixel) médiane / p90 | 2,3 / 92 ms | 1,6 / **216 ms** | 2,0 / 87 ms |

À 1920×1080 : mêmes appels et triangles ; frame complète p90 124 → 303 ms ; modèles prêts 1,23 → 1,50 s.

Lecture :
- **Appels de dessin divisés par 3** malgré ~190 objets de décor de plus : fusion par famille et par tranche, sol instancié. Le CPU de soumission baisse d'autant.
- **Coût de rastérisation** : sous rendu logiciel, la frame complète p90 est ×2,3. Le jeu ne redessine qu'au déplacement (pas de boucle continue). Ce coût vient du nombre de triangles (+70 %) et surtout du remplissage : bâtiments, couronnes et passe d'ombre plus grands. **Aucune mesure sur GPU matériel** n'a été faite ici ; sur un GPU même intégré, 0,5 M de triangles et 135 appels sont un ordre de grandeur courant, mais ce n'est pas démontré.
- **Mémoire GPU** +49 Mio (estimation RGBA + mipmaps) : 5 atlas 1024 (≈ 5,3 Mio chacun), l'atlas 2048 des bâtiments (≈ 21 Mio), sol et pont.
- **Atlas 2048 des bâtiments, utilité démontrée** : A/B en jeu, même vue (`docs/preuves-environnement/ab-texture/ab-{1024,2048}.webp`). En 1024, la cuisson laisse des points sombres le long des faîtages et des joints sombres entre les rangs de tuiles (débordement aux bords des îlots UV) ; en 2048 c'est net. Coût : +16 Mio de mémoire GPU, +0,5 Mio de téléchargement.
- **Téléchargement** +7,6 Mio en local. Les octets sont surtout de la géométrie (bâtiments : 2,7 Mio de géométrie pour 0,8 Mio de texture) : arêtes vives et coutures UV dupliquent les sommets. Pistes à arbitrer : quantification des sommets (`KHR_mesh_quantization`, extension exclue sans arbitrage) ou compression HTTP gzip/brotli côté serveur (le GLB se compresse bien, non mesuré).
- Optimisations faites et mesurées : couverture basse sans ombre ; tranches de 10 → 5 cases ; cadre d'ombre ±12 → ±9 ; cases d'herbe 204 → 80 triangles ; arbres −40 à −50 % (passe Haiku) ; murs et pignons cachés en dalles ; passe de budget des modules (colombage −80 %, toits −40 à −70 %, portes −50 %). Bâtiments : 120 k → 50 k triangles à lecture identique.

## Validation

- Tests unitaires : `npm test` 58 réussis, 9 ignorés (PostgreSQL absent localement), 0 échec ; nouveau `tests/decor.test.mjs` (3 tests).
- E2E rejoués contre la branche, tous réussis : `renderer-fallback` (3D, resize, 4 bascules 2D), `village` (douze membres atteints à pied, Saluer/Parler), `golem`, `chapeau`, `pont` (chacun en 3D, 2D, sans GLB, sans WebGL), `heritage`, `browser`, `figurines` (avant/après, repli sans GLB) ; nouveau `environnement` (avant, après, repli : familles « failed », primitives, aucune erreur JS, aucune requête hors origine).
- Non rejoués : pile Compose PostgreSQL et `smoke-compose` (aucun changement serveur hors liste blanche ; la CI le fera).
- Lisibilité : aucun décor haut sur une case libre (test) ; vérifié sur les captures que personnages, étiquettes, repères de quête, chapeau dans l'arbre et planche du pont restent visibles.

## Répartition Haiku / Sonnet

| | Haiku (sous-agents) | Sonnet |
|---|---|---|
| Production | 6 lots en parallèle : A1, A2, B1, B2, C, D → **57 objets + 13 modules** (≈ 59 k triangles) ; 1 passe de budget (arbres) | kit et conventions, exemple de référence, brief, pont V2, **6 bâtiments** (composés des modules C), sol, intégration, tests, mesures |
| Revue → corrections redéléguées | B2 (fleurs, herbes), A2 (tableau des contrats), B1 ×2 (couronnes « sucettes », racines en trépied), C (passe de budget), B1 (budget) | aucune reprise directe d'un asset Haiku |
| Validés sans correction | A1, D | |

Chaque sous-agent a reçu sa mission, `BRIEF.md` (DA, conventions, API, critères), l'exemple et la planche de référence ; isolation par dossier de famille et par processus Blender ; aucun accès au renderer. Durée : environ 1 h 10 de bout en bout (07:20–08:30), dont environ 25 min de production Haiku en parallèle et 10 min de corrections. Tokens et coût non mesurables depuis la session : non rapportés.

## Écarts et limites connus

- **Rendu logiciel** : frame complète p90 ×2,3 (voir mesures). À arbitrer : garder tel quel, ou ajouter un mode allégé (sans ombres et sans couverture basse) si un poste de TP sans GPU est concerné. Non fait, car c'est une décision de produit.
- **Hall** : 17,3 k triangles, au-dessus de l'ordre de grandeur de 15 k (4 façades, porche, 14 fenêtres, tourelle). Réductible (fenêtres du rez en simple croisillon) si besoin.
- **Téléchargement et mémoire** : +7,6 Mio, +49 Mio GPU (voir ci-dessus).
- Le sol de la lisière (hors carte) est un aplat ; les modules C ne percent pas les murs (ouvertures posées en façade) ; la grenouille de la table d'essais et le cadran de la forge ne se lisent qu'en 1920 ; le golem reste en primitives (créature, hors périmètre) ; PR_Crate (V1) ne sert plus qu'au repli.
- Ordre des triangles non déterministe entre deux constructions complètes (déjà noté pour les figurines) : rendu identique, SHA-256 différent.
- La lumière de revue Blender n'est pas une preuve : les captures en jeu font foi.

## Reproduire

```bash
B=~/opt/blender-4.5.17-linux-x64/blender
for f in KIT_Contenants KIT_Mobilier KIT_Arbres KIT_Nature KIT_Equipements KIT_Archi BLD_Village KIT_Sol; do
  $B --background --factory-startup --python docs/assets/$f/build/build.py && cp docs/assets/$f/export/$f.glb public/models/ 2>/dev/null
done   # KIT_Archi n'est pas servi (démos des modules)
$B --background --factory-startup --python docs/assets/PR_Bridge/v2/build.py && cp docs/assets/PR_Bridge/v2/export/PR_Bridge.glb public/models/
node --test tests/decor.test.mjs
E2E_URL=http://127.0.0.1:8123 node tests/e2e/environnement.mjs docs/preuves-environnement avant    # serveur sur main
E2E_URL=http://127.0.0.1:8124 node tests/e2e/environnement.mjs docs/preuves-environnement apres    # serveur sur la branche
E2E_REFUSE_DECOR=1 E2E_URL=http://127.0.0.1:8124 node tests/e2e/environnement.mjs docs/preuves-environnement repli
```
