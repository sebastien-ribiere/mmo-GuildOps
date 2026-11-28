# PR_Bridge — métriques de production (pipeline Blender docs/16)

Date : 2026-11-28. Statut : **en attente de validation humaine**. Intégré dans mmo-GuildOps (`public/models/PR_Bridge.glb`), branche `feat/quete-pont-qui-grince`, avec repli primitif si le fichier manque.

| Mesure | Valeur |
|---|---:|
| Triangles exportés (relus après réimport) | 592 (budget fixé : 800 ; 580 pont + 12 planche) |
| Objets / matériaux / textures / draw calls | 2 / 1 / 1 (64×64 PNG) / 2 |
| Taille GLB | 40524 octets |
| Taille .blend (compressé) | 91975 octets |
| Emprise × hauteur | 0,82 × 3,66 × 0,73 u |
| Contrôles de réimport | ok (`review/roundtrip.json`) |
| Reproductibilité | GLB identique (SHA-256) entre deux constructions |

## Déroulé
- Mode : Blender headless (`--background`), comme PR_MayorHat ; le bridge MCP n'a pas été utilisé : le script bpy relu suffit et reste la source.
- Itérations : 2 sur l'asset (longerons et poteaux sous le sol aux extrémités, -3,5 cm, détectés par le contrôle d'origine → cotes corrigées) ; 1 sur l'intégration (planche desserrée invisible à taille jeu avec 0,35 rad : soulèvement porté à 0,55 rad et +7 cm, vu sur capture).
- Choix : la planche desserrée est un nœud séparé (`PR_Bridge_Plank`), pour que le jeu montre l'état personnel « grince / silencieux » sans second modèle.
- Blocage : Cycles de la distribution sans OpenImageDenoise → rendus de revue sans débruiteur ; message « Draco library not found » de l'exporteur, sans effet (compression non utilisée).
- Coût : aucun service payant ni générateur.
