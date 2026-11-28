# PR_MayorHat — métriques de production (pipeline Blender docs/16)

Date : 2026-11-28. Statut : **en attente de validation humaine**. Intégré dans mmo-GuildOps (`public/models/PR_MayorHat.glb`), branche `feat/quete-chapeau-du-maire`, avec repli primitif si le fichier manque.

| Mesure | Valeur |
|---|---:|
| Triangles exportés (relus après réimport) | 185 (budget fixé : 300) |
| Objets / matériaux / textures / draw calls | 1 / 1 / 1 (64×64 PNG) / 1 |
| Taille GLB | 15 240 octets |
| Taille .blend (compressé) | 87 079 octets |
| Emprise × hauteur | 0,50 × 0,50 × 0,278 u |
| Contrôles de réimport | ok (`review/roundtrip.json`) |

## Déroulé
- Mode : Blender headless (`--background`), repli prévu par docs/16 ; le bridge MCP n'a pas été utilisé : le script bpy relu suffit et reste la source.
- Itérations visuelles : 1 sur l'asset (feuille de revue relue) ; 2 sur l'intégration en jeu (chapeau trop bas dans l'arbre, il semblait posé au sol, puis remonté dans le feuillage ; maire déplacé de (10,2) à (9,3) car masqué par l'atelier en 3D).
- Blocage : Cycles de la distribution sans OpenImageDenoise → rendus de revue sans débruiteur.
- Horodatage : build_hat.py 21:40:03, .blend et GLB 21:40:04, roundtrip 21:40:27, captures 21:40:27–30 (+01:00). Durée totale de session : non mesurée.
- Coût : aucun service payant ni générateur.
