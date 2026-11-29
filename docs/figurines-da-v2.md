# Figurines peintes — première tranche de la DA V2 (Gérard, Jean-Michel, Merlinda)

Date : 2026-11-28. Statut : **validé artistiquement le 2026-11-29** (voir « Validation artistique »). Aucun des neuf autres membres n'est commencé.
Référence : `docs/22-da-livre-illustre-figurines.md` du dépôt formateur (branche `docs/da-livre-illustre-figurines`, b98eb41) et les fiches `docs/personnages/{gerard-dev,jean-michel-sre,merlinda-qa}.md`.
Branche : `feat/da-v2-figurines`, partie de `main` (ad6d684). Rien n'est fusionné ni déployé.

## Ce qui est livré

| | Gérard Dev | Jean-Michel SRE | Merlinda QA | Aventurier V1 (avant) |
|---|---:|---:|---:|---:|
| Silhouette | trapu, ventre en tonneau | grand, maigre, voûté | triangle : robe évasée, chapeau pointu | aventurier recoloré pour tous |
| Accessoires de la fiche | casque cabossé (bosse, crête rivetée), marteau Hotfix surdimensionné à rustine | loupe surdimensionnée, petit automate dans la paume, lunettes relevées, engrenage | grimoire ouvert, grenouille témoin assise sur la page, fioles d'essai | sacoche |
| Visage | gros nez rond, moustache en brosse, sourire satisfait, un sourcil levé | nez long et pointu, crâne dégarni, touffes grises, un œil plissé, barbiche | paupières mi-closes, sourcil arqué, sourire en coin, tresse cuivrée | neutre |
| Triangles | 11 912 | 9 608 | 12 594 | 2 982 |
| GLB | 611 Kio | 513 Kio | 621 Kio | 202 Kio |
| Hauteur (u = case) | 1,14 | 1,28 | 1,36 (chapeau) | 1,22 |
| Matériaux / textures / appels de dessin | 1 / 1 (1024 px, JPEG) / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 (64 px) / 1 |

Pour chaque personnage, dans `docs/assets/<asset>/` :
- `build/build.py` : construction bpy reproductible (aucune ressource externe), partagée avec `docs/assets/_figurines/figurine.py` ;
- `source/<asset>.blend` : source Blender, texture cuite empaquetée (s'ouvre aussi dans Blender 4.0, vérifié par MCP) ;
- `asset-manifest.json` : triangles (total et par pièce), octets, SHA-256, matériaux, texture, limites, origine, orientation, provenance, versions ;
- `review/<asset>_planche.webp` : planche de contrôle (face, trois-quarts, profil, dos, caméra du jeu, taille réelle à l'écran à côté de l'aventurier V1, portrait, mesures).

Dans le jeu : `public/models/CH_{GerardDev,JeanMichelSRE,MerlindaQA}.glb`, `public/portraits/<id>.webp` (224×256, ~5 Kio), `public/lore/portraits.js`.
Comparaison Blender, mêmes lumières et caméras, à partir des GLB livrés : `docs/assets/_figurines/review/lineup_{face,jeu}.webp`.
Captures réelles en jeu, avant/après, 1366×768 et 1920×1080, plus le registre avec portraits (`1366x768-apres-registre.webp`) : `docs/preuves-figurines/` ; mesures brutes : `docs/preuves-figurines/mesures.json`.

## Méthode

- **Géométrie mid-poly stylisée** : lofts à sections elliptiques (torse, robe, veste, manches), balayages le long de courbes (bras, moustache, sourcils, tresse), ellipsoïdes déformés (tête à mâchoire carrée, visage allongé, visage en cœur, casque cabossé). Subdivision sur les grands volumes, pièces fines sans subdivision. Vêtements sculptés : plis de jupe, fente de veste, ourlets, cols, ceintures, poignets.
- **Peinture** : un matériau procédural par rôle (peau, tunique, fer, bois, cuir…) avec touches de pinceau (bruit étiré), éclaircissement zénithal doux (dessus des volumes, sans direction horizontale) et lavis sombre dans les creux (occlusion par sommet, calculée par lancer de rayons). Le tout est cuit (Cycles, « Emit ») dans une seule texture couleur de 1024 px ; le matériau livré est un Principled mat (rugosité 0,88, métal 0), sans carte normale.
- **Lumière** : aucune ombre directionnelle cuite ; le jeu garde sa lumière dynamique.
- **Portraits** : rendus du même modèle (caméra 85 mm sur le buste), posés sur un fond de carnet peint, au format du blason (7:8). Ce sont les seuls portraits utilisés : rien n'est repris du kit de l'ancien GuildOps.
- **Outils** : Blender 4.5.17 LTS en ligne de commande pour la construction (source de vérité : les scripts) ; Blender 4.0.2 en direct via MCP pour une revue indépendante (scène séparée `DA_V2_revue`, la scène ouverte n'a pas été modifiée) ; skill `blender-image-to-3d` pour le protocole (portes de revue, manifeste, réimport). Aucun générateur, aucune banque d'assets, aucun service payant, aucun réseau.

## Intégration dans le jeu (rendu seulement)

- `renderer-3d.js` : table `FIGURINES` (id → GLB). Chaque figurine se charge indépendamment des autres et de l'aventurier. Chaîne de repli par personnage : primitives → variante recolorée de l'aventurier → figurine. Une figurine absente laisse exactement le rendu actuel. `stats()` expose l'état de chaque figurine ainsi que les textures et géométries résidentes.
- Portraits : la carte de rencontre et le registre affichent le portrait des trois membres. Le module `portraits.js` est facultatif : s'il manque, ou si l'image ne charge pas, le blason à initiales revient. Les autres membres gardent leur blason.
- `server.mjs` : liste blanche étendue aux trois GLB, aux trois portraits et à `portraits.js`. Aucune autre route.
- Inchangés : API, contrats, coordonnées, collisions, quêtes, stockage, renderer 2D, caméra, lumière.

## Comparaison avant / après dans les mêmes conditions

`tests/e2e/figurines.mjs` : même serveur volatil local, même Chrome 157 headless (ANGLE/SwiftShader, rendu **logiciel**), même fenêtre, même trajet au clavier, même caméra. « Avant » refuse seulement les trois GLB et les portraits, ce qui revient au rendu de `main`. Trois passes ; médianes :

| Fenêtre | | Modèles prêts après « Rejoindre » | Appels de dessin | Triangles dessinés | Textures résidentes | Rendu CPU médian / max |
|---|---|---:|---:|---:|---:|---:|
| 1366×768 | avant | 672 ms | 337 | 86 255 | 40 | 1,0 / 2,1 ms |
| 1366×768 | après | 791 ms (+119) | 337 | 121 035 (+34 780) | 43 | 1,0 / 2,2 ms |
| 1920×1080 | avant | 760 ms | 337 | 86 255 | 40 | 1,0 / 3,3 ms |
| 1920×1080 | après | 946 ms (+186) | 337 | 121 035 | 43 | 1,0 / 2,7 ms |

Lecture :
- Les appels de dessin ne changent pas : une figurine reste un seul maillage avec un seul matériau, comme la variante qu'elle remplace.
- Les ~120 à 190 ms supplémentaires viennent du décodage des trois textures JPEG de 1024 px et de l'analyse des GLB, servis en local. **Ce délai n'affecte que l'affichage** : le jeu est jouable dès la première frame, avec les variantes d'aventurier puis les figurines.
- Téléchargement : +1,7 Mio pour les trois (de l'ordre de 1,4 s à 10 Mbit/s). Mesure locale seulement, aucune mesure sur un réseau réel.
- Le temps de rendu mesuré est le temps CPU de `renderer.render()` sous SwiftShader. Ce n'est pas une mesure GPU sur matériel réel.
- **Mémoire GPU estimée** : une texture de 1024² RGBA avec mipmaps occupe ~5,3 Mio, soit ~16 Mio pour trois figurines et ~64 Mio si les douze membres suivent le même gabarit. L'aventurier V1 n'occupe que 64² px. C'est le principal coût de la DA V2 (voir les questions plus bas).

Vérifications : les 3 figurines se chargent ; repli par personnage sans GLB ; blasons à initiales quand les portraits manquent ; habillage narratif présent même sans `portraits.js` ; aucune requête hors origine ; aucune erreur JS.

## Lecture en caméra de jeu (captures réelles)

- À 1366×768, un personnage mesure ~35 px de haut, ~55 px à 1920×1080. Les trois se distinguent **sans étiquette**, par la silhouette (trapu / longiligne voûté / triangle à chapeau) et par la couleur.
- Gérard : on lit le casque et le marteau. La moustache se devine à 1920, pas à 1366.
- Jean-Michel : on lit la tête chauve à touffes blanches, la veste longue et la posture penchée. La loupe et l'automate restent petits ; ils ont déjà été agrandis une fois après la première capture.
- Merlinda : la lecture est immédiate (chapeau, grimoire clair, grenouille verte). Le chapeau a été rejeté en arrière après la première revue, parce qu'à 35° le bord cachait tout le visage.
- Les expressions se lisent sur les planches et les portraits. En jeu, le visage tient sur ~8 à 12 px : on voit les gros traits (nez, moustache, chapeau), pas l'expression.
- Emprise (manifestes) : Merlinda ±0,27 u, Jean-Michel jusqu'à 0,47 u vers l'avant (loupe) ; Gérard dépasse légèrement la demi-case vers sa droite (0,54 u, tête du marteau, en hauteur). Les captures ne montrent aucun chevauchement gênant avec un voisin ni avec le joueur sur la case adjacente.

## Écarts et limites

- **Poids des GLB** : 513 à 621 Kio, au-dessus du repère de 300 Kio de docs/16. La texture JPEG de 1024 px pèse 37 à 40 % du fichier ; le reste est la géométrie (positions, normales, UV, indices). Pistes, à arbitrer : texture de 512 px (environ −150 Kio, à juger sur les planches) ; quantification des sommets (`KHR_mesh_quantization`, lue nativement par Three.js mais c'est une extension, donc exclue sans arbitrage).
- **Triangles** : Merlinda dépasse de 5 % le haut de l'ordre de grandeur (12 594 pour 12 000). La décimation automatique a été essayée puis abandonnée : elle laissait des facettes visibles dans la peinture cuite.
- **Reproductibilité** : géométrie, UV et texture sont identiques d'une construction à l'autre, et un même `.blend` exporte un GLB identique. En revanche, deux constructions complètes donnent un ordre de triangles différent, donc des octets (et un SHA-256) différents, pour un rendu identique. Cause non isolée.
- **Lumière** : la lumière de revue Blender imite celle du jeu mais ne prouve rien (docs/22). Les captures `docs/preuves-figurines/` font foi : en jeu, les couleurs sont plus sombres et moins contrastées.
- Pas de rig ni d'animation (hors lot). Le joueur, le maître de guilde et les neuf autres membres restent l'aventurier V1 recoloré.
- Toutes les cotes sont des choix de design : aucune image de référence n'existe, seulement les fiches texte. Les dos, en particulier, sont inférés.

## Validation artistique (2026-11-29)

Revue en jeu (serveur volatil local, branche `feat/da-v2-figurines`). Décisions :

1. **Direction validée** (proportions caricaturales, peinture douce sans contour) : elle s'applique aux neuf membres suivants.
2. **Choix inférés validés** : Gérard tient son marteau debout, Jean-Michel examine l'automate à la loupe, la grenouille de Merlinda est sur le grimoire.
3. **Texture : 1024 px pour tous les membres**, PNJ secondaires compris (pas de passage à 512 px).
4. **Accessoires : taille actuelle conservée**, pas d'agrandissement.
5. **Les portraits remplacent les blasons** pour les membres qui ont une figurine. Le blason reste le repli quand le portrait manque.

## Journal

- Durée : de 22 h 52 à environ 23 h 30, en une session, sans intervention humaine pendant la production. Tokens et coût non mesurables depuis la session : non rapportés.
- Itérations notables :
  - Gérard : 8 constructions. Budget ramené de 15 260 à 11 912 triangles. Tête du marteau refaite (elle se lisait comme un panneau), écartée du visage puis éclaircie après la capture en jeu.
  - Jean-Michel : 4 constructions (tête et yeux agrandis, veste allongée, loupe agrandie après la capture).
  - Merlinda : 3 constructions (grenouille redressée, chapeau rejeté en arrière, bord réduit).
- Problèmes de pipeline résolus :
  - Carrés et stries dans la peinture cuite : l'AO de Cycles en cuisson dessinait les facettes. Remplacée par une occlusion par sommet, après 4 essais isolés.
  - Rangement UV non déterministe : passé en boîtes englobantes sans rotation.
  - Extension `KHR_materials_specular` ajoutée par l'exporteur : réglage retiré (test).
  - Semelles 1 à 2 cm sous le sol : aplaties à l'export (test).
  - Habillage narratif qui tombait sans `portraits.js` (import statique) : import rendu facultatif, assertion ajoutée.
- Tests : `npm test` 54 réussis, 9 ignorés (PostgreSQL absent localement) ; E2E existants rejoués et réussis (`renderer-fallback`, `village`, `golem`, `chapeau`, `pont`, `heritage`, `browser`), plus le nouveau `tests/e2e/figurines.mjs` (3 passes). La pile Compose PostgreSQL et `smoke-compose` n'ont pas été rejoués ; la CI le fera.

## Reproduire

```bash
blender --background --factory-startup --python docs/assets/CH_GerardDev/build/build.py      # Blender 4.5 LTS (exporteur glTF avec numpy)
python3 docs/assets/_figurines/portrait.py docs/assets/CH_GerardDev/review/CH_GerardDev_portrait_raw.png public/portraits/gerard-dev.webp '#A4473A'
python3 docs/assets/_figurines/sheet.py docs/assets/CH_GerardDev public/portraits/gerard-dev.webp docs/assets/CH_GerardDev/review/CH_GerardDev_planche.png
blender --background --factory-startup --python docs/assets/_figurines/lineup.py -- docs/assets docs/assets/_figurines/review   # nécessite aussi CH_Adventurer/export
E2E_URL=http://127.0.0.1:8080 node tests/e2e/figurines.mjs docs/preuves-figurines
```
