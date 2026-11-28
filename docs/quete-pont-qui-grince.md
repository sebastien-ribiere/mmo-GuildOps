# Quête jouable « Le pont qui grince »

Contrat : dépôt formateur, `docs/quetes/pont-qui-grince.md` (vague 1, P2), commit `68015d4` (origin/main), avec `docs/19` (contrat commun), `docs/18` (moteur) et `docs/20` (IHM). Personnage : `archibald-platform` ; les trolls n'apparaissent qu'en narration (réplique facultative selon la fiche). La fiche est marquée « adaptation proposée, à valider ». Comme pour le chapeau, la quête est implémentée sur demande ; seule la preuve exécutée ci-dessous permet de la dire « jouable ». Aucune autre quête n'est développée ici.

Branche empilée sur `feat/quete-chapeau-du-maire` (PR #23, non fusionnée au moment de l'écriture) : elle réutilise le champ `doneAt`, Alice cible et les adaptations de tests de cette PR.

## Déroulement
| Étape | Action (client) | Cible, case | Effet confirmé par le serveur |
|---|---|---|---|
| 0 | Accepter au tableau des contrats ou dans le journal, après l'accueil | — | contrat `active`, étape 1/4 |
| 1 | `inspect` « Inspecter le pont » | `pont`, pied sud (2,16), sur la mare | fixations desserrées identifiées, renvoi vers Archibald |
| 2 | `talk` « Consulter Archibald » | `archibald-platform` (8,8), carrefour du poteau indicateur | réplique de la fiche, plan : un lot de fixations au dépôt de bois |
| 3 | `use` « Prendre un lot de fixations » | `depot-bois` (6,16), entre la mare et le chemin du marché | `lot-fixations` × 1 |
| 4 | `use` « Resserrer les fixations » | `pont` | `lot-fixations` consommé (ligne retirée), `badge-pont` × 1, contrat `complete` ; pont silencieux **pour ce joueur** |

Récompense : `badge-pont`, objet de collection non consommable, sans monnaie ni XP (fiche ; docs/18 ne fixe pas d'autre règle). Une occurrence par joueur. Aucun autre contrat n'est requis : golem, chapeau et pont peuvent avancer en parallèle (testé). Le plan d'Archibald est un conseil et non un objet : la fiche ne prévoit qu'un objet de quête, le lot.

## Réutilisation et écarts minimaux
- **Moteur inchangé.** Aucun nouveau type d'action, aucun nouvel effet : `inspect`, `talk`, `use` avec `grant`/`consume`, comme pour le golem et le chapeau. Mêmes routes (`POST /api/quests/{id}/accept`, `POST /api/interactions`), même table `quest_progress`, **aucune migration**. « Réparation sans lot refusée » est le contrôle d'inventaire existant (`Il te manque : Lot de fixations.`), et « pas maintenant » est le contrôle d'ordre existant.
- **Configuration par les données** (`src/quests.mjs`) : la quête, deux objets et trois cibles. `doneAt: { quest: 'pont-qui-grince', step: 4 }` (introduit par le chapeau) donne l'apparence personnelle du pont : il grince, puis il est silencieux.
- **Une seule généralisation**, pour ne pas ajouter de code par cible : la fiche de rencontre des objets et PNJ secondaires (rôle et ligne de narration, `[avant, après]`, icône) passe de `placeCard` (`public/app.js`, codée en dur pour le golem, l'arbre et le maire) à un champ de données `card` des cibles. Le serveur la valide au démarrage. Les textes du golem, de l'arbre et du maire ont été **déplacés tels quels** (E2E golem et chapeau inchangés sur ces textes, et verts). Le pont et le dépôt n'ont donc besoin d'aucune ligne dans `app.js`.
- **Archibald** quitte les habitants décoratifs du client (`RESIDENTS`) et devient une cible servie par le serveur, comme Alice pour le chapeau. Il garde sa case validée (8,8), sa tunique, Saluer et Parler (locaux, sans requête), son lieu dans le registre. Il gagne une réplique pendant la quête et une autre après (`encounters.js`, `during`/`after` existants).
- **Placement et collisions** : le pont enjambe la mare du nord au sud (eau en (2,13..15)). Sa cible, le pied sud, est une case d'herbe (2,16) qui devient occupée comme toute cible ; l'eau reste solide. La carte, la légende et les collisions ne changent pas, et l'état de la quête n'ouvre ni ne ferme aucun passage : les positions de la frame sont identiques avant et après (testé). Le pont et le dépôt sont loin du trajet d'accueil et des trajets codés en dur des E2E. Aucune case libre n'est voisine de deux cibles (`tests/village.test.mjs`, inchangé et vert).
- **Rendu** : nouveaux genres de cible `bridge` et `woodpile`, dessinés en 2D (pont sur l'eau, planche claire soulevée tant que la quête n'est pas faite, « Pont (grince) ») et en 3D. L'anneau de repère n'est plus mis à l'échelle selon une liste de genres : seuls les personnages (`npc`) sont réduits.
- **IHM** : rien de nouveau. Journal (objectif, étape n/4, cible), tableau des contrats (états réels, 17 « À venir »), action contextuelle `#interact`, inventaire. Deux pictogrammes locaux s'ajoutent au sprite SVG : `i-bolt` (lot de fixations, dépôt) et `i-bridge` (fiche du pont).
- **Seed** : +2 joueurs (`demo-token-pont` : lot en poche, à resserrer ; `demo-token-pont-silencieux` : terminé), les sept autres sont inchangés.

## Asset (pipeline Blender, docs/16)
`public/models/PR_Bridge.glb` : 40 524 octets, 592 triangles (budget 800), 1 matériau mat, palette 4×4 en « nearest » (rôles de la fiche de direction artistique), deux nœuds : le pont et `PR_Bridge_Plank`, la planche desserrée, avec son origine au centre pour pivoter. Généré par un script bpy original en Blender 4.0.2 headless, sans asset tiers ni générateur IA, et reproductible (même SHA-256 sur deux constructions). Relu par réimport dans une scène vierge : bornes, origine au sol, transformation identité, parenté de la planche, aucune caméra ni lumière. Rendus de revue : face, profil, iso et iso « grince ». Sources : `assets-3d/PR_Bridge/` du dépôt d'assets. Copie de revue : [docs/assets/PR_Bridge/](assets/PR_Bridge/). Statut : **à valider par le formateur**.
- **Exception d'empreinte assumée** (la fiche DA veut qu'un décor reste dans sa case) : 3,66 u de long pour enjamber la mare. Le pont ne couvre que l'eau, sa case de pied et le bord nord.
- Le pont se charge **à part** : s'il manque, des primitives de même gabarit le remplacent, planche comprise (`stats().bridge` : `loaded` / `failed`), et rien d'autre ne change.
- Le dépôt **réutilise `PR_Crate`** (caisse de fixations réduite) et une pile de planches en primitives. Aucun autre fichier.
- Coût mesuré (`renderer-fallback.mjs`, scénario 3D nominal, même machine, depuis l'apparition) : 2 666 Kio téléchargés contre 2 617 sur la branche chapeau, 246 appels de dessin contre 233, 80 806 triangles contre 79 366. Rendu médian 1,2 à 1,3 ms contre 1,2 ms (deux mesures, bruit non évalué).

## Validation — 28 novembre 2026
Exécutant : Claude Code, Linux 6.8, Node 22.22.1, Docker, Chrome headless (playwright-core). Piles isolées : PostgreSQL de test jetable `guildops-pont-testdb` (127.0.0.1:15436 ; bases `test` et `e2e`), serveur local 8151 sur la base `e2e`, Compose `COMPOSE_PROJECT_NAME=guildops-pont` (port 18097, `SMOKE_URL` et `E2E_URL` explicites), restauration `guildops-pont-restore` (18098, supprimée par `down -v -p`). Base de comparaison : worktree jetable de `feat/quete-chapeau-du-maire`, serveur volatil 8152. Les piles `mmo-guildops` (8080), `guildops-quetes` et `guildops-3d` n'ont pas été touchées : sur 8080, toujours 2 joueurs « Smoke », ceux de l'incident du chapeau.

| Contrôle | Résultat |
|---|---|
| `TEST_DATABASE_URL=… npm test` | **60/60**, 0 ignoré : 49 existants, dont 7 adaptés explicitement au nouveau contrat (listes de quêtes et de cibles ×3, frame, Archibald cible, seed à 9 joueurs, filtre des cibles du chapeau), + 9 `pont.test.mjs` + 2 `postgres-pont.test.mjs` |
| `pont.mjs` (serveur sur PostgreSQL) | PASS ×4 : 3D, 2D, 3D sans GLB, WebGL désactivé |
| `pont.mjs --compose` | PASS ×4 + panne d'API lot en poche (« Action non confirmée », inventaire, étape et planche inchangés), recréation, reprise à 4/4 |
| `chapeau.mjs`, `golem.mjs` (local et `--compose`) | PASS ×4 chacun (+ panne/reprise) ; attendus du tableau adaptés (3 contrats jouables, 17 « À venir », 2 restants après la quête) |
| `browser.mjs` 3D et `--compose` | PASS, test inchangé (accueil identique) |
| `village.mjs` 3D et 2D, `heritage.mjs` | PASS ; 8 habitants au lieu de 9 (Archibald est une cible), 17 contrats « À venir » ; Archibald salué et écouté depuis (8,9) |
| `renderer-fallback.mjs` | PASS, test inchangé |
| `smoke-compose.mjs` | PASS (reset 9 joueurs, recréation API et DB) |
| `load.mjs` 50 parcours, concurrence 5 | 250 requêtes, 0 erreur (p95 8,5 ms) |
| Sauvegarde / restauration | voir ci-dessous |
| `ihm-captures.mjs` | « Aucun défaut de mise en page détecté » sur 4 exécutions sur 5 ; voir Limites |

Les tests vérifient notamment :
- le parcours complet dans l'ordre et le refus hors ordre : le dépôt avant le pont donne 409 « Pas maintenant », visible dans l'IHM ;
- la réparation sans lot : 409 sans mutation, à l'étape du dépôt (refus d'ordre, aussi par requête directe depuis le navigateur et sur PostgreSQL sans écriture de résultat) et depuis un état fabriqué où le lot a disparu à l'étape de réparation (refus d'inventaire) ;
- le rejeu de chaque étape : même clé, même résultat ; même clé, autre requête : 409 ; autre clé : pas de second lot ni de second insigne ;
- la concurrence sur deux instances PostgreSQL : un seul lot, un seul insigne, la ligne `lot-fixations` retirée sans quantité 0 ;
- la reprise au milieu de la quête après redémarrage et reconnexion, sans toucher le voisin ;
- la persistance après rechargement de page, apparence du pont comprise ;
- l'apparence personnelle : pendant le parcours en 3D, un second joueur voit toujours **son** pont grincer ; même contrôle par la frame en test unitaire ;
- l'absence de changement de collision : pied sur l'herbe, portée sur l'eau, huit cases de mare, positions identiques quel que soit l'état ;
- Saluer et Parler avec Archibald : aucune requête `/api` ; ses répliques pendant et après la quête, sans effet ;
- la route d'acceptation ajoutée aux étiquettes de métrique, qui restent bornées, et le GLB servi en liste blanche (`model/gltf-binary`, en-tête `glTF`).

**Sauvegarde / restauration** (procédure du README) : pile Compose après reset (9 joueurs de démo), 50 parcours de charge et un joueur à l'étape 2/4. Dump de 17 335 octets, SHA-256 vérifié, `pg_restore` code 0, `diff` des relevés `integrity.sql` vide. Le relevé couvre `quest_progress.pont-qui-grince` (actif à l'étape 2, actif à l'étape 4, terminé) et les totaux `lot-fixations` et `badge-pont`. Sur la copie, `demo-token-pont` et le joueur du milieu terminent la quête. Contrôle négatif : une ligne `quest_progress` supprimée sur la copie fait signaler `quest_progress.count`, la répartition `pont-qui-grince.complete.step4` et `checksum.quest_progress`. Aucune migration : `integrity.sql` reste tel quel.

Captures : [docs/preuves-pont/](preuves-pont/) (3D : contrat accepté, pont inspecté, lot en poche, pont silencieux, API arrêtée, après rechargement ; 3D sans GLB ; 2D ; WebGL désactivé).

## Limites et points à relire
- **Textes nouveaux à relire** : messages d'étapes (hors réplique d'Archibald, reprise de la fiche), messages d'acceptation et de fin, lignes de narration du pont (trolls) et du dépôt, répliques contextuelles d'Archibald (pendant, après), noms « Pont de la mare », « Dépôt de bois », « Lot de fixations », « Insigne du pont ».
- **`ihm-captures.mjs` intermittent** : 1 exécution sur 5 a expiré (30 s) en attendant l'accueil accepté au clavier (`tests/e2e/ihm-captures.mjs:183`). Les 4 autres sont propres. Ce parcours n'a pas été modifié ; la cause n'est pas établie et l'échec n'a pas été mesuré sur la branche de base. Le titre du sac rogné à 1366×768, signalé par la PR du chapeau, n'est plus relevé.
- La réparation sans lot **à l'étape de réparation** n'est pas atteignable par l'IHM, puisque l'étape précédente donne le lot. Elle est couverte par un état fabriqué (test unitaire), comme pour le chapeau. Dans le navigateur, le refus est vérifié par une requête directe avec la session du joueur, car l'IHM ne propose pas cette action hors étape.
- La planche soulevée reste un indice discret à taille jeu ; l'étiquette « Pont (grince) » et la fiche de rencontre portent l'état sans ambiguïté.
- Après la quête, l'action contextuelle reste proposée près du pont avec l'avertissement « le serveur la refusera » : c'est le comportement existant (golem, maire), non modifié.
- Proximité et position restent calculées par le client (convention du labo). Seuls l'ordre, les cibles et l'inventaire sont garantis côté serveur.
- Repli TP08 (`deploy/hebergeur-local`) non rejoué ; pas de test en classe ni sur un cloud réel ; une seule machine.
- La baseline TP n'est pas remplacée avant le GO du formateur ; aucune fusion ni aucun déploiement.
