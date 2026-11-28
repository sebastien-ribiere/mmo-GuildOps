# Village étendu : carte 20×20, atelier de maintenance, rencontres avec les douze membres

Statut : **validé par le formateur le 28/11/2026** — nouvelle carte, nouvelle IHM et interactions avec les personnages (P2, non bloquant ; docs/12 « TP first » prévaut). Branche `feat/village-etendu`, partie de `feat/ihm-refonte-rpg` (`1e648c4`). Sources de conception : dépôt formateur `docs/10`, `docs/17`, `docs/19`, `docs/21` et `docs/personnages/*.md` (origin/main `f4a5bf7`).

## Constat avant modification
- Le plateau faisait 9×9. Seuls Prudence (maître de guilde, case 4,4) et Gérard (cible du golem, case 1,6) étaient atteignables.
- Jean-Michel, Zélie et Gaston étaient dessinés **hors plateau** (coordonnées fractionnaires négatives ou ≥ 9, `RESIDENTS`, sans collision ni interaction).
- Les sept autres membres (Merlinda, Borborygme, Archibald, Hermine, Alice, Léon, Clovis) n'existaient que dans le registre. Le jeu ne les plaçait dans aucune scène.
- Les douze identités sont complètes (`public/lore/heritage.js` et fiches formateur) : aucune place n'est vacante et aucun membre n'a été inventé.

## Carte
- Source unique : `public/render/village-map.js`, une ligne de texte par rangée et un caractère par case. La légende indique le décor et les collisions. Le serveur en lit la taille (`world.size` : 9 → 20). Le client y lit le décor, les collisions et les habitants.
- Le **cœur historique 9×9 n'a pas changé** : apparition (1,1), maître de guilde (4,4), golem (7,5), trajet `R R D D D` des TP, hall hors carte au nord. La carte s'étend à l'est et au sud.
- Nouveaux lieux : grand-rue (y = 6), rue du marché (x = 9), place du tournoi, mare, puits, marché, dépôt des livraisons, porte sud fermée par une palissade.
- La caméra suit le joueur : la 3D cadre environ 11 cases sans rotation, avec un centre borné aux limites de la carte. Le 2D centre le joueur avec les mêmes bornes. Les ombres suivent la caméra.
- La DA ne change pas. La 3D isométrique (docs/15) utilise des primitives mates et les GLB validés (personnages recolorés, caisses). Le fallback 2D garde ses aplats en blocs sans lissage. Aucun nouvel asset externe.

## Nouveau bâtiment : atelier de maintenance
Choix tiré du casting et de la seule quête jouable. Le golem de la mairie a besoin d'une pièce, et Gérard a pour lieu candidat un « atelier à proximité du golem ». Jean-Michel est lié à un « atelier d'ingénierie » et à une mini-forge à automates. Le bâtiment est placé en (12..14, 2..4), à 4 cases du golem.

Le joueur repère sa fonction sans documentation :
- une enseigne en roue dentée dorée au-dessus de la porte ;
- une enclume, une forge à automates rougeoyante, des caisses de pièces et une cheminée ;
- l'étiquette « Atelier de maintenance » ;
- depuis le seuil (12..14, 5), la carte de rencontre qui affiche « Atelier de maintenance — Réparations, pièces de rechange et automates ».

Le bâtiment n'a pas d'intérieur (docs/09) et son emprise est solide.

## Placement des douze membres
| Membre | Case | Lieu (affiché dans le registre) | Raison (fiche) |
|---|---|---|---|
| Prudence ProductOwner | 4,4 | Devant le hall de la guilde | maître de guilde, `guildmaster` inchangé |
| Gérard Dev | 11,5 | Atelier de maintenance, à l'enclume | « atelier à proximité du golem » |
| Jean-Michel SRE | 15,4 | Atelier, forge à automates | « atelier d'ingénierie », mini-forge |
| Merlinda QA | 4,13 | Mare aux grenouilles, table d'essais | « table d'essais, grimoire, grenouille » |
| Borborygme Release | 17,9 | Dépôt des livraisons, tableau de réception | « près du dépôt et du tableau de réception » |
| Archibald Platform | 8,8 | Carrefour du poteau indicateur | « atelier de plans, près des chemins » |
| Hermine SecOps | 10,18 | Porte sud du village | « porte ou poste de contrôle » |
| Gaston FinOps | 15,15 | Marché, comptoir entre les étals | « comptoir et boulier » |
| Alice UX | 8,12 | Place du tournoi, banc d'entretien | « place ou banc d'entretien » |
| Léon DataOps | 3,9 | Puits et table de cartes | « table de cartes et boule de cristal » ; puits qui bafouille |
| Zélie CloudOps | 12,12 | Place du tournoi | « place et bocal de nuage » |
| Clovis Scrum | 10,11 | Place du tournoi, cloche des cérémonies | « place, sablier et clochette » |

Gérard reste une cible de quête servie par le serveur (`src/quests.mjs`). *Mise à jour : depuis « Le chapeau du maire » ([quete-chapeau-du-maire.md](quete-chapeau-du-maire.md)), Alice est aussi une cible servie par le serveur, sur la même case ; il reste neuf habitants du client, et le maire, PNJ secondaire, s'ajoute en (9,3). Depuis « Le pont qui grince » ([quete-pont-qui-grince.md](quete-pont-qui-grince.md)), Archibald est à son tour une cible servie par le serveur, sur la même case (8,8) ; il reste huit habitants du client.* Les dix autres sont des habitants du client (`RESIDENTS`), qui occupent une case solide. Les tests contrôlent que chaque membre est atteignable à pied depuis l'apparition (en 5 à 27 pas). Ils vérifient aussi qu'aucune case libre n'est voisine de deux personnages, ce qui évite toute ambiguïté sur l'interlocuteur.

## Saluer et Parler
Ces actions passent par la carte de rencontre existante (blason, nom, rôle, réplique), sans boîte modale, et le joueur garde la main sur ses déplacements. À portée d'un membre, on voit son nom, son rôle et deux boutons : **Saluer** (`#greet`, nouveau) et **Parler** (`#talk`).
- **Saluer** affiche une réponse brève dans la voix du personnage. L'action est entièrement locale : **aucune requête** n'est envoyée, ce qui garantit par construction qu'elle ne fait avancer aucune quête (vérifié en E2E par comptage des requêtes `/api`).
- **Parler** affiche la description, puis la réplique d'origine du roster. Un second appui donne la réplique additionnelle de la fiche.
  - Avec Prudence, Parler reste l'action serveur historique `talk guildmaster`. Le contrat M1b ne change pas : seule cette action termine l'accueil, comme avant.
  - Avec Gérard, la conversation rappelle l'étape de contrat quand elle est en cours. L'étape elle-même reste le bouton contextuel `#interact` « Parler à Gérard », validé par le serveur. Après la quête, il a une réplique contextuelle, sans récompense.
- Textes : `public/lore/encounters.js`. Les descriptions associent le rôle MMO et le **trait d'origine** du roster, repris tels quels. Les répliques additionnelles proviennent des fiches. **Les douze salutations sont nouvelles** : elles s'inspirent de la « voix » de chaque fiche et doivent être relues par un humain.
- Si le module narratif est injoignable, le jeu reste intact : Saluer est masqué et Parler ne reste proposé qu'au maître de guilde.

## Contrat et limites
- `world.size` passe de 9 à 20 : c'est un changement de contrat à reporter côté formateur (AGENTS.md). Les autres champs historiques (`spawn`, `npc`, `quest`) ne changent pas. Aucune migration, aucun changement de base ni de route.
- Collisions et proximité sont calculées côté client (convention labo docs/18). Elles ne prouvent pas la présence du joueur côté serveur.
- Les autres quêtes du catalogue ne sont pas jouables. Les lieux posés (mare, puits, marché, porte) en préparent certaines sans rien activer.

## Vérifications jouées (28/11/2026)
- `npm test` : 34 tests, 0 échec. Nouveau fichier `tests/village.test.mjs` : carte, collisions, atteignabilité, ambiguïté, atelier, textes.
- Pile volatile (port 8131) :
  - `tests/e2e/village.mjs` en 3D et en 2D ;
  - `tests/e2e/golem.mjs` en 3D, en 2D, sans GLB et sans WebGL ;
  - `browser.mjs` en 3D et en 2D ;
  - `heritage.mjs`, `renderer-fallback.mjs` et `ihm-captures.mjs` (« Aucun défaut de mise en page détecté »).
- Pile Compose PostgreSQL isolée (`COMPOSE_PROJECT_NAME=guildops-village`, port 8132, supprimée ensuite) :
  - `golem.mjs --compose`, 4 modes, avec panne puis reprise de l'API au milieu de la quête ;
  - `village.mjs` en 3D.
- Rendu 3D nominal : médiane de 1,1 ms par frame (inchangée), 221 appels de dessin contre 129 auparavant.
- Captures : `docs/preuves-village/`.

## Validation humaine (28/11/2026)
Le formateur valide la carte 20×20 (dont l'atelier de maintenance), l'IHM (écran titre et interface de jeu, `feat/ihm-refonte-rpg`) et les interactions avec les personnages (Saluer, Parler, dialogues de quête).

## Reste à faire
- Playtest en conditions de classe (durée des trajets, lisibilité sur vidéoprojecteur).
- Report du changement `world.size` (9 → 20) dans le contrat formateur : docs/18 mentionne encore « la grille 9x9 ».
- Tests PostgreSQL unitaires (`TEST_DATABASE_URL`) : non rejoués, car aucune donnée persistée n'a changé.
