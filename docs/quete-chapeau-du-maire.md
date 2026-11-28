# Quête jouable « Le chapeau du maire »

Contrat : dépôt formateur, `docs/quetes/chapeau-du-maire.md` (vague 1, P2), commit `68015d4` (origin/main `f4a5bf7`), avec `docs/19` (contrat commun), `docs/18` (moteur) et `docs/20`/`docs/21` (IHM). Personnages : `docs/personnages/alice-ux.md`, `docs/personnages/gerard-dev.md`, le maire (PNJ secondaire). La fiche était marquée « adaptation proposée, à valider » : le formateur en a demandé l'implémentation. Aucune autre quête n'est développée ici.

## Déroulement
| Étape | Action (client) | Cible, case | Effet confirmé par le serveur |
|---|---|---|---|
| 0 | Accepter au tableau des contrats ou dans le journal, après l'accueil | — | contrat `active`, étape 1/4 |
| 1 | `talk` « Interroger Alice » | `alice-ux` (8,12), place du tournoi | Alice : « Il veut son chapeau. Il n'a rien demandé pour l'arbre. » (réplique de la fiche) |
| 2 | `inspect` « Repérer le chapeau » | `arbre-chapeau` (8,1), au nord, près du hall | le chapeau pend à une branche basse, on peut le décrocher depuis le sol |
| 3 | `use` « Décrocher le chapeau » | `arbre-chapeau` | `chapeau-maire` × 1 |
| 4 | `use` « Remettre le chapeau » | `maire` (9,3) | `chapeau-maire` consommé (ligne retirée), `badge-chapelier` × 1, contrat `complete` |

Récompense : `badge-chapelier`, objet de collection non consommable, sans monnaie ni XP (fiche ; docs/18 ne fixe pas d'autre règle). Une occurrence par joueur. Aucun autre contrat requis : on peut mener le golem et le chapeau en parallèle, avec des progressions indépendantes (testé).

## Réutilisation et écarts minimaux
- **Moteur inchangé.** Aucun nouveau type d'action : `talk`, `inspect` et `use` + `grant`/`consume` couvrent « parler, collecter, livrer » (docs/18 : « utiliser/livrer »). Mêmes routes (`POST /api/quests/{id}/accept`, `POST /api/interactions`), même table `quest_progress`, **aucune migration**. Transitions atomiques et idempotentes héritées du golem.
- **Un seul ajout de donnée** : le champ facultatif `doneAt: { quest, step }` d'une cible décrit son apparence **personnelle** (vrai quand ce joueur a atteint l'étape ou terminé). L'arbre perd son chapeau à l'étape 3, le maire le porte à l'étape 4. Le serveur le valide au démarrage (quête et étape existantes) et le client le lit dans `frameFrom` (champ `done`). `repairedBy` (golem) n'a pas été touché.
- **Alice** quitte les habitants décoratifs du client (`RESIDENTS`) pour devenir une cible servie par le serveur (`world.places`), comme Gérard pour le golem. Elle garde sa case validée (8,12), sa tunique, Saluer et Parler (locaux, sans requête), son lieu dans le registre et sa réplique après la quête.
- **Le maire** est un PNJ secondaire : variante de l'aventurier (tunique bleu nuit, cheveux bruns), sans biographie, sans Saluer ni Parler. La carte de rencontre affiche seulement « Maire du village » et une ligne de narration selon l'état réel.
- **Gérard** (personnage de la fiche, sans étape) : pendant la quête, Parler ajoute une réplique contextuelle (« Un chapeau dans un arbre ? Facile : on enlève l'arbre. »), sans effet. C'est l'écho de la réplique d'Alice et de la relation « Alice tempère ses solutions » de sa fiche. Côté client, `encounters.js` accepte `during` à côté de `after`.
- **Placement** : arbre (8,1) et maire (9,3) près de l'apparition, hors du trajet historique `R R D D D`, hors du chemin décoratif et hors des trajets codés en dur des E2E golem. Aucune case libre n'est voisine de deux cibles (`tests/village.test.mjs`). Un premier placement du maire en (10,2) le cachait derrière l'atelier en 3D (vu sur capture) : il a été déplacé. Aucune modification de la carte, des collisions ni des zones selon la progression.
- **IHM** : rien de nouveau. Journal (objectif, étape n/4, cible), tableau des contrats (états réels, 18 « À venir »), action contextuelle `#interact`, inventaire avec un pictogramme local `i-hat` (sprite SVG) et noms humains servis par `world.items`.

## Asset (pipeline Blender, docs/16)
`public/models/PR_MayorHat.glb` : 15 240 octets, 185 triangles, 1 matériau mat, palette 4×4 en « nearest » (mêmes conventions que `PR_Crate`). Il est généré par un script bpy original en Blender 4.0.2 headless, relu par réimport dans une scène vierge (bounds, origine, transformation, aucune caméra ni lumière), avec des rendus de revue face, profil, arrière et iso. Il n'utilise ni asset tiers ni générateur IA. Sources : `assets-3d/PR_MayorHat/` du dépôt d'assets. Copie de revue (scripts, manifest, métriques, feuille de revue) : [docs/assets/PR_MayorHat/](assets/PR_MayorHat/). Statut : **à valider par le formateur**.
- Le chapeau se charge **à part** des personnages : s'il manque, une primitive de même gabarit le remplace et rien d'autre ne change (`stats().hat` : `loaded` / `failed`).
- L'arbre de la quête reprend la silhouette primitive des arbres du décor, avec une branche. Le maire reprend le modèle aventurier recoloré. Aucun autre fichier.
- Coût mesuré (`renderer-fallback.mjs`, même machine) : 2 617 Kio téléchargés contre 2 594 sur main, 233 appels de dessin contre 221, 79 366 triangles contre 72 884. Rendu médian 1,4 ms contre 1,0 ms (une seule mesure, bruit non évalué).

## Validation — 28 novembre 2026
Exécutant : Claude Code, Linux 6.8, Node 22.22.1, Docker, Chrome headless (playwright-core). Piles isolées : PostgreSQL de test jetable `guildops-chapeau-testdb` (127.0.0.1:15434), serveur local 8141, Compose `COMPOSE_PROJECT_NAME=guildops-chapeau` (port 18095), restauration `guildops-chapeau-restore` (18096, supprimée par `down -v -p`). Baseline main pour comparaison : worktree jetable, serveur volatil 8142.

| Contrôle | Résultat |
|---|---|
| `TEST_DATABASE_URL=… npm test` | **49/49**, 0 ignoré : 39 existants, dont 11 adaptés explicitement au nouveau contrat (listes de cibles et de quêtes, Alice cible, maire hors des 12 membres, seed à 7 joueurs), + 8 `chapeau.test.mjs` + 2 `postgres-chapeau.test.mjs` |
| `chapeau.mjs` (serveur sur PostgreSQL) | PASS ×4 : 3D, 2D, 3D sans GLB, WebGL désactivé |
| `chapeau.mjs --compose` | PASS ×4 + panne d'API chapeau en poche (« Action non confirmée », inventaire et étape inchangés), recréation, reprise à 4/4 |
| `golem.mjs` et `golem.mjs --compose` | PASS ×4 (+ panne/reprise) ; attendus du tableau adaptés (2 contrats jouables, 18 « À venir ») et repères filtrés sur les cibles du golem |
| `browser.mjs` 3D, 2D et `--compose` | PASS, test inchangé (accueil identique) |
| `village.mjs`, `heritage.mjs` | PASS ; 9 habitants au lieu de 10 (Alice est une cible), 18 contrats « À venir » |
| `renderer-fallback.mjs` | PASS, test inchangé |
| `smoke-compose.mjs` | PASS (reset 7 joueurs, recréation API et DB) |
| `load.mjs` 50 parcours, concurrence 5 | 250 requêtes (5 par parcours, scénario welcome inchangé), 0 erreur |
| Sauvegarde / restauration | voir ci-dessous |
| `ihm-captures.mjs` | 1 avertissement, voir Limites (main : aucun) |

Les tests vérifient notamment :
- le parcours complet dans l'ordre et le refus hors ordre (l'arbre avant Alice : 409 « Pas maintenant », visible dans l'IHM) ;
- la livraison sans objet : refus 409, sans mutation, aussi depuis un état fabriqué où le chapeau a disparu ;
- le rejeu de chaque étape : même clé, même résultat ; même clé, autre requête : 409 ; autre clé : pas de second chapeau ni de second insigne ;
- la concurrence sur deux instances PostgreSQL : un seul chapeau, un seul insigne, la ligne `chapeau-maire` retirée sans quantité 0 ;
- le refus sans écriture de résultat, la reprise au milieu de la quête après redémarrage et reconnexion, le voisin non touché ;
- la persistance après rechargement de page ;
- l'apparence personnelle : pendant le parcours en 3D, un second joueur voit toujours le chapeau dans **son** arbre ; même contrôle par la frame en test unitaire ;
- Saluer et Parler avec Alice : aucune requête `/api` ;
- les répliques contextuelles de Gérard (pendant) et d'Alice (après), sans effet ;
- la route d'acceptation ajoutée aux étiquettes de métrique, qui restent bornées.

**Sauvegarde / restauration** (procédure du README) : pile Compose après reset (7 joueurs de démo), 50 parcours de charge et un joueur à l'étape 2/4 ; dump de 17 150 octets, SHA-256 vérifié ; `pg_restore` code 0 ; `diff` des relevés `integrity.sql` vide. Le relevé couvre `quest_progress.chapeau-du-maire` (actif à l'étape 2, actif à l'étape 3, terminé) et les totaux `chapeau-maire` et `badge-chapelier`. Sur la copie, `demo-token-chapeau` et le joueur du milieu terminent la quête. Contrôle négatif : une ligne `quest_progress` supprimée sur la copie → `quest_progress.count` et `checksum.quest_progress` signalés. Aucune migration : le format des données n'a pas changé, `integrity.sql` reste tel quel.

Captures : [docs/preuves-chapeau/](preuves-chapeau/) (3D : contrat accepté, chapeau récupéré, chapeau rendu, API arrêtée, après rechargement ; 3D sans GLB ; 2D ; WebGL désactivé).

## Limites et points à relire
- **Textes nouveaux à relire** : messages d'étapes (hors réplique d'Alice reprise de la fiche), lignes de narration de l'arbre et du maire, répliques contextuelles de Gérard (pendant) et d'Alice (après), noms « Arbre au chapeau » et « Insigne du chapelier ».
- **Mise en page à 1366×768** : `ihm-captures.mjs` signale `#inventory-title` coupé par le bas du journal (capture « golem inspecté »). Le journal porte désormais une carte de contrat de plus et le titre du sac tombe au bord de la zone de défilement. Aucun chevauchement : le sac reste accessible par défilement et par le bouton « Sac ». Corriger demande un journal compact multi-quêtes (docs/20), donc une PR d'IHM, pas cette quête.
- Après la quête, l'action contextuelle reste proposée à côté du maire avec l'avertissement « le serveur la refusera » : c'est le comportement existant du golem, non modifié.
- L'ordre des objets du résumé `#inventory` n'est pas garanti après rechargement : la lecture PostgreSQL de l'inventaire n'a pas d'`ORDER BY` (comportement existant, non modifié). Le golem ne le montrait pas, car son ordre alphabétique coïncide avec l'ordre d'insertion. `chapeau.mjs` compare donc l'inventaire sans tenir compte de l'ordre.
- Proximité et position restent calculées par le client (convention du labo). Seuls l'ordre, les cibles et l'inventaire sont garantis côté serveur.
- Repli TP08 (`deploy/hebergeur-local`) non rejoué ; pas de test en classe ni sur un cloud réel ; une seule machine.
- **Incident pendant la validation** : `smoke-compose.mjs` lit `SMOKE_URL`, pas `E2E_URL`. Deux premiers lancements ont donc envoyé leurs requêtes HTTP à la pile `mmo-guildops` (port 8080), alors que leurs commandes Docker visaient bien la pile isolée. Effet : deux joueurs fictifs « Smoke », accueil terminé, créés le 28/11 à 20:50 et 20:51 UTC sur la base de 8080. Rien d'autre n'a été modifié ni supprimé. Ces lignes n'ont pas été effacées : décision laissée au formateur.
- La baseline TP n'est pas remplacée avant le GO du formateur ; aucune fusion ni aucun déploiement.
