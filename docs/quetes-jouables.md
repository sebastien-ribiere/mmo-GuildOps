# Quêtes jouables — tranche 1 : « Golem de maintenance »

> Suite : « Le chapeau du maire » puis « Le pont qui grince », même moteur, voir [quete-chapeau-du-maire.md](quete-chapeau-du-maire.md) et [quete-pont-qui-grince.md](quete-pont-qui-grince.md). Le tableau compte désormais 17 contrats « À venir ».

Contrat : dépôt formateur, `docs/18-quetes-jouables-v01.md` (branche `docs/quetes-jouables-v01`, commit `973d955`). P2, non bloquant ; docs/12 (TP first) prévaut. Les autres missions (Médor, Wi-Fi du dragon…) ne sont **pas** développées.

**Point de reprise :** tag `tp-socle-qualifie-2026-11-28` sur `main` à `5366851` (socle qualifié, `docs/validation-socle.md`). Pour revenir à la baseline TP : `git checkout tp-socle-qualifie-2026-11-28`. Retour arrière vérifié : l'image de la baseline démarre saine sur un volume migré, sert les sessions existantes (la table ajoutée est ignorée ; une `piece-golem` en cours reste visible dans l'inventaire) et son reset vide aussi `quest_progress` par cascade.

## Déroulement
| Étape | Action (client) | Effet confirmé par le serveur |
|---|---|---|
| 0 | Accepter au tableau des contrats (ou bouton du journal), welcome terminée | contrat `active`, étape 1/3 |
| 1 | `inspect` `golem-mairie` (case 7,5) | diagnostic « mécanisme bloqué », objectif Gérard |
| 2 | `talk` `gerard-dev` (case 11,5, atelier de maintenance — déplacé par le village étendu, voir docs/village-etendu.md) | `piece-golem` × 1, réplique « J'ai trouvé le problème. Il manque un truc. Voilà le truc. » |
| 3 | `use` `golem-mairie` | pièce consommée (ligne d'inventaire retirée), `badge-maintenance` × 1, contrat `complete` |

Le golem apparaît réparé (œil vert, droit, « Golem (réparé) ») **pour le joueur qui a terminé** seulement ; aucun état partagé. Gérard a quitté les habitants décoratifs hors plateau pour la case (1,6), puis, avec le village étendu, pour l'atelier de maintenance (11,5) ; ses textes du registre sont inchangés. Positions choisies hors du trajet historique (1,1)→(3,4) et du chemin décoratif (vérifié par test).

## Choix de conception
- **Une source de vérité** : `src/quests.mjs` (définitions validées au démarrage : actions `inspect`/`talk`/`use`, effets `consume`/`grant`, objets connus, prérequis existants). Le client les reçoit par `GET /api/world` (`places`, `quests`, `items`) et l'état par le snapshot joueur (`quests`). Pas de DSL ni de script.
- **Stockage** : table `quest_progress (player_id, quest_id, status active|complete, step)`, une ligne par quête **acceptée** ; `locked`/`available` sont déduits (prérequis). `players.quest` reste l'unique état de welcome : pas de duplication à synchroniser. Migration `002` additive, `CREATE TABLE IF NOT EXISTS`, aucune donnée existante modifiée. Les migrations sont désormais versionnées (`schema_migrations`) ; une base M1b rejoue `001` sans effet puis reçoit `002`.
- **Transactions** : verrou joueur existant (`FOR UPDATE`), lecture de l'état, transition pure (`applyAction`) qui vérifie tout avant de muter, écriture du seul écart (joueur, inventaire, progression) et du résultat idempotent dans la même transaction. Un refus (409) n'écrit rien, pas même le résultat : la même clé peut être renvoyée après correction.
- **Idempotence** : même clé + même requête → même résultat ; même clé + autre requête → 409 ; autre clé sur une étape faite → 409 (« déjà terminé » / « pas maintenant »), donc pas de second gain. Les anciens résultats stockés sont rejoués tels quels (sans champ `quests`) ; le client relit `/api/players/me` après un refus, l'état confirmé prime sur l'UI.
- **API additive** : `/api/quests` garde l'entrée welcome identique en tête et ajoute le golem (définition publique + `status`, `step`, `total`). `POST /api/quests/{id}/accept` (route prévue par docs/01) n'existe que pour les quêtes définies : `escorte-du-marchand` → 404. Étiquette de métrique ajoutée : `/api/quests/golem-de-maintenance/accept` (ensemble fini) ; aucune nouvelle métrique.
- **Proximité** : calculée par le client, comme pour welcome (convention du labo). Ce n'est **pas** une preuve de présence ; ni WebSocket, ni position serveur dans cette tranche.
- **Assets** : Gérard réutilise le modèle aventurier recoloré (tunique d'origine) ; golem en primitives (aucun nouveau fichier). Repère : anneau jaune au sol et « ! » dans l'étiquette en 3D, « ! » en 2D.

## Validation — 28 novembre 2026
Exécutant : Claude Code (agent outillé), Linux 6.8, Node 22.22.1, Docker. Pile isolée `guildops-quetes` (port 18090), base de test jetable (127.0.0.1:15433). Les piles `mmo-guildops` et `guildops-3d` n'ont pas été touchées.

| Contrôle | Baseline (tag) | Cette branche |
|---|---|---|
| `TEST_DATABASE_URL=… npm test` | 22/22 | 33/33 (22 historiques, dont 3 ajustés pour le nouveau contrat, + 11 nouveaux), aucun ignoré |
| `smoke-compose.mjs` | PASS | PASS |
| `browser.mjs --compose` (welcome 3D + panne API) | PASS | PASS, sans modification du test |
| `E2E_RENDERER=2d browser.mjs` | PASS | PASS, sans modification du test |
| `renderer-fallback.mjs` | 7 scénarios | 7 scénarios OK, sans modification du test |
| `heritage.mjs` | PASS | PASS (attendus ajustés : 19 contrats « À venir », 3 habitants décoratifs) |
| `golem.mjs --compose` | — | PASS ×3 : 3D, 2D, 3D sans GLB (primitives), WebGL désactivé (bascule 2D) ; panne d'API au milieu (« Action non confirmée », inventaire inchangé), recréation de l'API, reprise à l'étape 3/3 |
| `load.mjs` 50 parcours, concurrence 5 | — | 250 requêtes (5 par parcours, inchangé), 0 erreur |

Tests ajoutés (`tests/quests.test.mjs`, `tests/postgres-quests.test.mjs`) : forme des définitions ; parcours dans l'ordre ; refus hors ordre, mauvaise cible, contrat verrouillé ou déjà pris, pièce manquante — sans mutation ; rejeu de chaque étape (même clé / autre requête / autre clé) ; joueurs indépendants ; concurrence sur deux instances pour le gain, la consommation et la récompense (un seul effet, ligne `piece-golem` retirée, jamais de quantité 0) ; refus sans écriture de résultat ; reprise au milieu après redémarrage et reconnexion ; migration depuis une base M1b (données et ancien résultat idempotent conservés, `001,002` notés, second démarrage sans effet).

**Migration d'un volume existant** : volume créé par la baseline (31 joueurs, 62 interactions), puis image de la branche sur le même volume. `integrity.sql` avant/après : toutes les lignes d'origine identiques (comptes, totaux, 3 empreintes) ; seules s'ajoutent `quest_progress.count=0`, `schema_migrations=001,002`, `checksum.quest_progress`. Le rejeu d'un ancien `talk` renvoie le même résultat (comparaison sémantique ; JSONB réordonne les clés, comme avant).

**Sauvegarde / restauration** (procédure du README) : reset (5 joueurs de démo) + un joueur à l'étape 2/3 + 50 parcours de charge ; dump 16 713 octets, SHA-256 vérifié ; `pg_restore` code 0 dans `guildops-quetes-restore` (port 18091) ; `diff` des relevés vide (y compris `quest_progress` : actif étape 1, actif étape 2, terminé) ; sur la copie, `demo-token-golem` et le joueur du milieu terminent la quête. Contrôle négatif : suppression d'une ligne `quest_progress` dans la copie → `quest_progress.count` et `checksum.quest_progress` signalés (relevé comparé après deux actions de jeu sur la copie, donc d'autres lignes diffèrent aussi). Pile de restauration supprimée par `down -v -p guildops-quetes-restore` uniquement.

Captures : `docs/preuves-golem/`.

## Non couvert, limites
- Repli TP08 (`deploy/hebergeur-local`) non rejoué sur cette branche (le chargeur de migrations lit un répertoire en lecture seule, ce qui reste compatible, mais non vérifié).
- Ni tests en classe, ni cloud réel, ni temps de résolution étudiant. Une seule machine.
- Anti-triche partiel : un client modifié peut « téléporter » son joueur ; seules l'ordre, les cibles et l'inventaire sont garantis côté serveur.
- Le golem et le repère sont provisoires (primitives) ; un asset validé par le pipeline Blender pourra les remplacer sans changer le contrat.
- La baseline TP n'est pas remplacée avant le GO formateur.
