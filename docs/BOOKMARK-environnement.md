# BOOKMARK — DA V2 environnement et bâtiments

Branche : `feat/da-v2-environnement` (depuis `main` 0c29700). Rien de fusionné. Tag pédagogique `tp-socle-qualifie-2026-11-28` intact.

## Décisions
- Kit = **familles** : 1 GLB par famille, N nœuds nommés, 1 matériau, 1 atlas cuit (1024 px). Bibliothèque `docs/assets/_kit/kit.py` au-dessus de `_figurines/figurine.py` (inchangé) : palette peinte partagée, reflets d'arêtes (nœud Bevel de Cycles cuit), veinage, tremblé.
- Jeu : décor statique fusionné par famille → peu d'appels de dessin ; repli = primitives actuelles si un kit manque.
- Maisons : sur la lisière **hors carte nord et ouest** (derrière la zone jouable vue de la caméra sud-est : ne peuvent masquer ni personnage ni case). Aucune collision, coordonnée ni case modifiée.
- Décor haut (> 0,25 u) seulement sur cases solides ou hors carte ; décor bas (herbes, fleurs) toléré sur l'herbe libre, jamais sur chemin ni près d'un personnage.
- Pont (`PR_Bridge`, cible de quête) refait par Sonnet en gardant le nœud `PR_Bridge_Plank`.

## Affectation
| Lot | Famille | Agent | État |
|---|---|---|---|
| A1 | KIT_Contenants (10 objets, 8 758 tris) | Haiku | **validé, intégré** (1 build, 3 itérations) |
| A2 | KIT_Mobilier (12 objets, 8 846 tris) | Haiku | **validé, intégré** (1 correction : tableau des contrats) |
| B1 | KIT_Arbres (9 objets, 8 982 tris) | Haiku | **validé, intégré** (3 corrections : couronnes « sucettes », racines en trépied, budget −40 %) |
| B2 | KIT_Nature (14 objets, 5 359 tris) | Haiku | **validé, intégré** (1 correction : fleurs, herbes, champignons) |
| C | KIT_Archi (13 fonctions + 17 démos, 11 058 tris) | Haiku | **validé** (1 correction : passe de budget, colombage −80 %, toits −40 à −70 %) |
| D | KIT_Equipements (12 objets, 16 200 tris) | Haiku | **validé, intégré** (0 correction) |
| — | Kit, conventions, exemple, intégration, pont V2 | Sonnet | faits |
| — | BLD_Village : hall, atelier, forge, 3 maisons | Sonnet | **intégré** : 120 k → 50 k tris (faces cachées en dalles + budget C) ; atlas 2048 justifié par A/B |
| — | KIT_Sol (cases peintes), lisière, composition | Sonnet | **intégré** |

## Problèmes rencontrés
- Bâtiments 1er jet : hall 40 k, maisons 14–21 k triangles (budget 5–15 k / 3–8 k). Causes mesurées : colombage 1 566/mur, toits 2,6–4,8 k, porte 1,3 k, fenêtre à volets 1 k. Correctifs : faces jamais vues (arrière, gauche) en dalles peintes ; passe de budget des modules (Haiku).
- Râtelier posé hors de l'emprise de l'atelier (case libre 15,3) : détecté par tests/decor.test.mjs, recalé dans l'emprise.
- E2E environnement très lent quand 5 cuissons Blender tournent en parallèle (charge ~70) : mesures définitives à refaire machine au calme.

## Mesures
Détail et lecture : `docs/environnement-da-v2.md` ; brut : `docs/preuves-environnement/mesures-{avant,apres,repli}.json`.
- 1366×768, avant → après : appels 401 → 135 ; triangles dessinés 284 k → 481 k ; rendu CPU 1,1 → 0,7 ms ; frame complète p90 (SwiftShader) 92 → 216 ms ; GLB 6,94 → 14,52 Mio ; textures GPU ~67 → 116 Mio ; modèles prêts 1,12 → 1,32 s.
- Repli (décor refusé) ≈ avant (373 appels, primitives).

## État : tranche terminée, en attente de validation artistique humaine
- Tests : `npm test` 58/0 échec (9 ignorés, PostgreSQL absent) ; E2E renderer-fallback, village, golem, chapeau, pont, heritage, browser, figurines, environnement (avant/après/repli) réussis. Compose PostgreSQL non rejoué (CI).
- Décisions humaines attendues : DA du village ; coût en rendu logiciel (mode allégé ?) ; hall à 17 k ; compression HTTP des GLB.

## Prochaines actions (après revue)
1. Corrections artistiques demandées par la revue.
2. Si retenu : mode allégé (sans ombres ni couverture basse) pour postes sans GPU ; mesure sur GPU matériel.
