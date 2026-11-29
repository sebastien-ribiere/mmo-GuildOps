# Brief commun — kit d'environnement GuildOps (DA V2)

## Direction artistique (validée)
Maquette médiévale fantastique artisanale : **livre illustré** + **figurines et décors de jeu de plateau peints à la main**.
- Géométrie stylisée mid-poly, volumes **légèrement caricaturaux** (un peu trapus, accessoires un peu surdimensionnés), silhouettes reconnaissables d'un coup d'œil.
- Matériaux mats et chaleureux ; bois, pierre et tissus **avec variations de couleur** (deux pièces voisines ne doivent pas avoir exactement le même ton : alterner `bois`/`bois_clair`/`bois_sombre`, `pierre`/`pierre_sombre`…).
- **Biseaux** et détails sculptés (planches, clous, cerclages, pierres taillées, coutures, nœuds de corde).
- Rien de droit au millimètre : utiliser `K.wobble`, des rotations de quelques degrés, des tailles qui varient.
- À éviter : primitives brutes assemblées (un cube nu = une caisse), surfaces uniformes, photoréalisme, usure/saleté chargée, détails < 2 cm invisibles à la caméra du jeu.
- Référence de qualité : les douze figurines (`public/models/CH_*.glb`, planches dans `docs/assets/CH_*/review/*_planche.webp`) et la famille exemple `docs/assets/_kit/exemple/` (build.py + review/*.png).

## Caméra du jeu
Orthographique, isométrique (élévation 35,26°, azimut 45°, depuis le sud-est). Un personnage mesure ~1,1–1,4 u ; à l'écran il fait 35 px (1366×768) à 55 px (1920×1080). Ce qui fait moins de ~0,04 u disparaît : préférer **moins de détails, plus gros et bien contrastés**.

## Conventions techniques (obligatoires)
- 1 u = 1 case de jeu. Blender : **Z haut, face avant vers -Y**. Origine **au sol (z = 0)**, au **centre de l'empreinte**. Rien sous z = 0 (aplati automatiquement).
- Emprise : un objet posé sur une case tient dans **0,9 × 0,9 u** sauf indication contraire.
- Un script `build/build.py` par famille, reproductible, sans ressource externe, sans réseau, sans générateur, sans banque d'assets. Pas de `random` non initialisé : utiliser des `seed` fixes.
- Matériaux : **uniquement** `K.M("<clé>")` (palette partagée de `kit.py`, voir `PALETTE`) ; pour le bois, `K.M("bois", "x")` oriente le veinage le long de X (planches horizontales) ; `"z"` pour les montants. Ne pas créer d'autres matériaux sans nécessité.
- `K.run_kit("KIT_<Famille>", {nom: fonction, ...}, ROOT, tex_res=1024)` fait tout le reste : un GLB par famille (un nœud par objet, 1 matériau, 1 texture atlas), `.blend` source, texture, manifeste, planches de revue.
- Noms d'objets : minuscules, `snake_case`, sans accents (ce sont les noms de nœuds GLB lus par le jeu).
- Chaque fonction d'objet **renvoie la liste de toutes ses pièces** (une pièce non renvoyée est ignorée et signalée « ATTENTION »).
- Budgets indicatifs (triangles exportés) : très petit objet 100–500 ; petit objet 200–1 500 ; mobilier détaillé 500–2 500 ; arbre 800–3 000. Ce ne sont pas des objectifs : rester sobre. Leviers : `segs` des cylindres/tores (8–16 suffisent pour un petit objet), `bevel` avec `segs=1`, pas de `subsurf` sur les petites pièces.

## Outils
- Blender 4.5 : `~/opt/blender-4.5.17-linux-x64/blender --background --factory-startup --python docs/assets/KIT_<Famille>/build/build.py` (depuis la racine du dépôt `mmo-GuildOps`). Pas de Blender MCP (instance partagée).
- Revue : ouvrir `review/KIT_<Famille>_jeu.png` (caméra du jeu, figurine de Gérard pour l'échelle) et `_face.png` avec l'outil Read ; corriger puis reconstruire. Lire aussi la sortie console (triangles, hauteur, emprise, z min par objet).
- API (`docs/assets/_kit/kit.py`, à lire avant de commencer) : `K.box(name, center, size, mat, bevel, segs, rot)`, `K.cylinder(name, p0, p1, r, mat, segs, bevel, r1)`, `K.sweep(name, pts, radii, mat, segs, caps, subsurf)`, `K.loft(name, [(z, rx, ry, cx, cy)], mat, segs, caps, subsurf, shape)`, `K.ellipsoid(name, center, radii, mat, segs, rings, rot, subsurf, deform)`, `K.torus(name, center, R, r, mat, segs, rsegs, rot, scale)`, `K.plank(name, p0, p1, width, thick, mat, bevel, up, sag, seed, wob)`, `K.rock(...)`, `K.blob(...)`, `K.wobble(obj, amp, scale, seed)`, `K.rotated(objs, rot, pivot, offset)`, `K.deform(obj, fn)`, `K.mirror(obj, name)`.

## Isolation
- Écrire **uniquement** dans `docs/assets/KIT_<Famille>/` (ta famille). Ne jamais modifier `kit.py`, `figurine.py`, `public/`, `src/`, `tests/`, ni les dossiers d'autres familles. Si `kit.py` te semble bloquant, signale-le dans ton rapport au lieu de le modifier.
- Pas de git (ni commit, ni branche).

## Critères d'acceptation
1. Le build s'exécute sans erreur et sans « ATTENTION ».
2. Chaque objet est reconnaissable **sans étiquette** sur `_jeu.png`, à côté de la figurine.
3. Qualité cohérente avec les figurines : biseaux, variations de couleur, détails sculptés lisibles ; pas de cube nu.
4. Échelle juste par rapport à Gérard (porte ~1,3 u de haut, banc ~0,42 u d'assise, tonneau ~0,6 u…).
5. Origine au sol au centre, face avant -Y, emprise et hauteur conformes à la fiche de chaque objet, budgets respectés.
6. Rapport final court : liste objets (triangles, hauteur, emprise), octets du GLB, choix notables, limites connues.
