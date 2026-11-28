# MMO GuildOps — M1b (persistance)

Jeu navigateur pour le laboratoire d'hébergement INFAL105. Contrat : https://github.com/sebastien-ribiere/mmo-GuildOps-formateur (main).

## Lancer avec Docker Compose
Préparer un mot de passe de labo (hexadécimal, sans caractères réservés URL). Ne pas committer .env.
```sh
cp .env.example .env
# Remplacer POSTGRES_PASSWORD dans .env
docker compose up -d --build --wait
```
Ouvrir http://localhost:8080. Créer un aventurier, rejoindre le maître de guilde (flèches / ZQSD), accepter la quête et parler. Le village (20×20) se parcourt à pied : les douze membres de la guilde peuvent être salués ou écoutés, et l'atelier de maintenance se trouve à l'est (voir `docs/village-etendu.md`). Recharger la page pour retrouver la session.
```sh
docker compose restart app
docker compose down
docker compose up -d
```
Le volume nommé est conservé par down (sans -v). Ne pas utiliser down -v si les données doivent être conservées. DB non publiée, app liée à localhost. Pour le labo uniquement, pas de production.

## Tests
```sh
npm ci --ignore-scripts
npm test
# Tests PostgreSQL : TEST_DATABASE_URL vers une base de test dédiée.
# Smoke test destructif pour les conteneurs (pas le volume) : sur une pile de labo isolée uniquement.
node scripts/smoke-compose.mjs
```
Sans TEST_DATABASE_URL les tests PostgreSQL sont explicitement ignorés. Le prototype mémoire reste disponible via GUILDOPS_VOLATILE=1 npm start ; il ne sauvegarde rien.

## Test navigateur (P0-02)
Chrome (ou Chromium) installé ; `playwright-core` pilote le navigateur sans télécharger de binaire. Sur une pile Compose isolée :
```sh
npm ci
E2E_URL=http://127.0.0.1:8080 npm run test:e2e              # parcours seul
E2E_URL=http://127.0.0.1:8080 node tests/e2e/browser.mjs --compose   # + panne et recréation de l'API
```
Parcours : création, déplacement clavier, quête, récompense, anti-doublon, rechargement. L'option `--compose` arrête puis recrée le conteneur `app` : ne l'utiliser que sur une pile de labo. Captures dans `artifacts/e2e/` (ignoré par git) ; exemples archivés dans `docs/preuves-e2e/`.

Village étendu (atelier, douze membres, Saluer / Parler, au clavier depuis l'apparition) : `E2E_URL=http://127.0.0.1:8080 node tests/e2e/village.mjs [3d|2d]` ; preuves dans `docs/preuves-village/`.

Captures d'IHM et contrôles de mise en page (débordement, texte rogné, contrôle couvert, clavier, ressources tierces) : `E2E_URL=http://127.0.0.1:8080 node tests/e2e/ihm-captures.mjs artifacts/ihm` ; preuves archivées dans `docs/preuves-ihm/`.

## Jeu de données de démo et reset (P0-04)
Neuf joueurs fictifs déterministes (identifiants et dates fixes) : `demo-token-nouveau` (quête disponible), `demo-token-quete` (quête active), `demo-token-termine` (quête terminée, badge) — inchangés — puis, pour la quête du golem, `demo-token-golem` (contrat en cours, pièce en poche, réparation à faire) et `demo-token-golem-repare` (contrat terminé, insigne), puis, pour « Le chapeau du maire », `demo-token-chapeau` (chapeau en poche, à remettre au maire) et `demo-token-chapeau-rendu` (contrat terminé, insigne du chapelier), puis, pour « Le pont qui grince », `demo-token-pont` (lot de fixations en poche, pont à resserrer) et `demo-token-pont-silencieux` (contrat terminé, insigne du pont). Ces jetons sont publics et valables en laboratoire uniquement.
```sh
docker compose exec app node src/seed.mjs --yes     # pile Compose
DATABASE_URL=... npm run reset                      # base locale
```
Le reset **efface tous les joueurs** de la base ciblée puis recrée le jeu de démo, en une transaction ; sans `--yes` il refuse. Le schéma doit exister (démarrer l'application une fois). Ne jamais le lancer sur une base contenant autre chose que des données de labo. Utilisation : `Authorization: Bearer demo-token-termine`.

## Mesure : charge et sonde (P0-09)
Deux scripts sans dépendance, pour TP05 (charge) et TP07 (sonde). Ils n'interrogent que des cibles **locales ou privées** (`--allow-remote` pour lever la garde, sous votre responsabilité).
```sh
# Charge : rejoue le parcours (5 requêtes) ; CSV par requête + JSON de synthèse
node scripts/load.mjs --base http://127.0.0.1:8080 --journeys 1000 --concurrency 20 --out artifacts/load/essai1
# Sonde : /healthz, /readyz et une route de jeu toutes les secondes ; ajoute au CSV existant
node scripts/probe.mjs --base http://127.0.0.1:8080 --interval-ms 1000 --duration-s 60 --out artifacts/probe/p.csv
```
- `load.mjs` **crée un joueur par parcours** dans la base visée : appeler ensuite `npm run reset` si besoin. La concurrence est plafonnée à 150 (`--allow-high-concurrency` pour dépasser) : sur la machine de référence, à 200 connexions par le port publié par Docker, la redirection de port s'est arrêtée (cause non établie) ; viser directement le conteneur évite ce chemin.
- Percentiles : méthode du rang le plus proche (le plus petit x tel qu'au moins p % des valeurs soient ≤ x). Modèle de charge : boucle fermée.
- La sonde enregistre un échec comme une mesure (`status 0` et la cause), distingue `healthz` / `readyz` / jeu, et recrée son jeton si besoin. Elle donne des **comptes bruts** : définir le SLI et le calcul est le travail du TP07.
- Une exécution ne prouve rien : répéter. Sorties dans `artifacts/` (ignoré par git).

## Métriques (TP07)
`GET /metrics` expose des compteurs au format texte Prometheus, sans dépendance ni collecteur imposé :
- `guildops_http_requests_total{method,route,status}` : requêtes terminées ;
- `guildops_http_request_duration_seconds{route}` : histogramme de durée **côté serveur** (n'inclut pas le réseau ni le client) ;
- `guildops_storage_ready{storage}` : 1 si la base répond au moment de la collecte, 0 sinon ;
- `guildops_process_start_time_seconds` : démarrage du processus.
```sh
curl -s http://127.0.0.1:8080/metrics
```
Limites à connaître pour le TP07 : les compteurs **repartent de zéro à chaque redémarrage** de l'API et sont propres à chaque réplique ; une requête qui n'atteint jamais le serveur (API arrêtée, port fermé) n'y figure pas. La sonde (`scripts/probe.mjs`) voit ces échecs, les métriques non : les deux sources ne mesurent pas la même chose. Les étiquettes de route sont bornées (`static`, `api_other` pour le reste).

## Sauvegarde, restauration isolée et intégrité (TP04 défi, TP11)
Procédure exécutée telle quelle (voir `docs/validation-socle.md`). La restauration se fait dans une **autre pile** (nom de projet, port et volume distincts) : la pile d'origine n'est jamais touchée.
```sh
# 1. Sauvegarde logique (format custom) et empreinte du fichier
docker compose exec -T db pg_dump -U guildops -d guildops --format=custom > guildops.dump
sha256sum guildops.dump > guildops.dump.sha256
# 2. Relevé d'intégrité de la source (lecture seule)
docker compose exec -T db psql -U guildops -d guildops -X -q -A -t -f - < scripts/integrity.sql > integrity-source.txt
# 3. Pile isolée : APP_PORT différent dans un second fichier d'environnement, base seule d'abord
docker compose -p guildops-restore --env-file restore.env up -d --wait db
sha256sum -c guildops.dump.sha256
docker compose -p guildops-restore --env-file restore.env exec -T db pg_restore -U guildops -d guildops --no-owner --exit-on-error < guildops.dump
docker compose -p guildops-restore --env-file restore.env up -d --wait app
# 4. Comparaison : aucune sortie de diff = comptes, totaux d'inventaire et empreintes identiques
docker compose -p guildops-restore --env-file restore.env exec -T db psql -U guildops -d guildops -X -q -A -t -f - < scripts/integrity.sql > integrity-restore.txt
diff integrity-source.txt integrity-restore.txt
# 5. Nettoyage de la pile isolée UNIQUEMENT (son propre volume)
docker compose -p guildops-restore --env-file restore.env down -v
```
`scripts/integrity.sql` relève comptes, répartition des quêtes (welcome et quêtes à étapes, par statut et étape), totaux d'inventaire par objet, versions de schéma appliquées et une empreinte MD5 des lignes triées, dans une seule transaction en lecture seule. Une empreinte égale montre que les données sont identiques ; une empreinte différente ne dit pas quelle ligne diffère. Le choix des critères go/no-go, de la fenêtre de coupure et du retour arrière reste le travail du TP11. Ne jamais lancer `down -v` sans `-p` explicite : sans lui, c'est le volume de la pile d'origine qui est supprimé.

## Repli local du TP08 : hébergeur simulé
Quand le cloud autorisé n'est pas disponible : frontal HTTPS seul publié, API non publiée, base sur réseau interne sans sortie, conteneurs en lecture seule et sous quotas, procédure de destruction vérifiée. Ce n'est pas un cloud ; ses limites sont listées dans [deploy/hebergeur-local/README.md](deploy/hebergeur-local/README.md).
```sh
docker compose -p guildops-hebergeur --env-file hebergeur.env -f deploy/hebergeur-local/compose.yaml up -d --build --wait
```

## Rendu 3D isométrique (spike P2, branche non fusionnée)
Rendu Three.js servi localement (aucun CDN), avec repli automatique sur le 2D d'origine si WebGL est indisponible. `?renderer=2d` force le 2D. Détails, résultats et liste des assets : [docs/rendu-3d.md](docs/rendu-3d.md).
```sh
E2E_URL=http://127.0.0.1:8080 E2E_RENDERER=2d npm run test:e2e   # parcours en 2D (défaut : 3d)
E2E_URL=http://127.0.0.1:8080 node tests/e2e/renderer-fallback.mjs
```

## Habillage narratif (héritage du premier GuildOps, P2)
Registre des 12 personnages et tableau des contrats (welcome jouable + 20 missions d'origine non jouables), accessibles depuis le journal ; 4 habitants décoratifs hors plateau. Données statiques, aucun endpoint ni migration. Provenance, portraits non repris et preuves : `docs/heritage-narratif.md`.
```sh
E2E_URL=http://127.0.0.1:8080 node tests/e2e/heritage.mjs
```

## Quête jouable « Golem de maintenance » (docs/18 formateur, tranche 1)
Après la quête d'accueil : accepter le contrat au tableau des contrats (ou dans le journal), inspecter le golem de la mairie, demander une pièce à Gérard Dev, revenir réparer le golem, recevoir l'insigne de maintenance. Le journal affiche l'objectif courant et l'étape réelle ; un repère (« ! » et anneau en 3D) désigne la cible. Les autres contrats historiques non implémentés restent « À venir ».
- Définitions pilotées par les données : `src/quests.mjs` (étapes ordonnées, actions `inspect`/`talk`/`use`, effets `consume`/`grant`), servies au client par `/api/world` et `/api/quests` : pas de copie côté client.
- API additive : `POST /api/quests/golem-de-maintenance/accept`, étapes par `POST /api/interactions` (`{action, target}`) ; un refus (hors ordre, mauvaise cible, objet manquant, déjà fait) répond 409 sans aucune écriture. Les routes, champs et réponses welcome sont inchangés.
- Stockage : migration additive `002_quest_progress.sql` (une ligne par joueur et quête acceptée), versions notées dans `schema_migrations` ; une base existante est mise à niveau au démarrage sans perte.
- La proximité reste calculée par le client (convention du labo, pas une preuve de présence) ; le serveur valide session, prérequis, ordre, cible, inventaire et récompense.
```sh
E2E_URL=http://127.0.0.1:8080 node tests/e2e/golem.mjs [--compose]   # 3D, 2D, sans GLB, sans WebGL (+ panne d'API)
```
Détails et preuves : [docs/quetes-jouables.md](docs/quetes-jouables.md).

## Quête jouable « Le chapeau du maire » (fiche formateur docs/quetes/chapeau-du-maire.md)
Après l'accueil, sans autre prérequis : accepter le contrat, interroger Alice UX sur la place du tournoi, repérer puis décrocher le chapeau dans l'arbre au nord du village (depuis le sol), le remettre au maire, recevoir l'insigne du chapelier. Le chapeau disparaît de l'arbre, puis réapparaît sur la tête du maire, **pour ce joueur seulement**. Même moteur, mêmes routes et même table que le golem : aucun nouveau type d'action, aucune migration. 18 contrats historiques restent « À venir ».
```sh
E2E_URL=http://127.0.0.1:8080 node tests/e2e/chapeau.mjs [--compose]   # 3D, 2D, sans GLB, sans WebGL (+ panne d'API)
```
Détails, choix et preuves : [docs/quete-chapeau-du-maire.md](docs/quete-chapeau-du-maire.md).

## Quête jouable « Le pont qui grince » (fiche formateur docs/quetes/pont-qui-grince.md)
Après l'accueil, sans autre prérequis : accepter le contrat, inspecter le pont de la mare (sud-ouest), consulter Archibald Platform au carrefour du poteau indicateur, prendre un lot de fixations au dépôt de bois, resserrer le pont, recevoir l'insigne du pont. Réparer sans lot est refusé. Le pont cesse de grincer (planche remise à plat) **pour ce joueur seulement** ; aucune collision ne change. Même moteur, mêmes routes, même table : aucune nouvelle action, aucune migration ; la quête et ses cibles sont des données (`src/quests.mjs`), y compris la fiche de rencontre (`card`). 17 contrats historiques restent « À venir ».
```sh
E2E_URL=http://127.0.0.1:8080 node tests/e2e/pont.mjs [--compose]   # 3D, 2D, sans GLB, sans WebGL (+ panne d'API)
```
Détails, choix et preuves : [docs/quete-pont-qui-grince.md](docs/quete-pont-qui-grince.md).

## Organisation
src/domain.mjs : transitions métier partagées ; src/quests.mjs : définitions des quêtes à étapes ; src/metrics.mjs : compteurs HTTP ; src/postgres.mjs : stockage transactionnel ; src/seed.mjs : jeu de démo et reset ; src/server.mjs : adaptateur HTTP ; migrations/ : schéma ; public/ : rendu Canvas provisoire.
Les jetons sont stockés sous forme de hash ; les actions sont sérialisées par verrou joueur et les résultats idempotents enregistrés dans la même transaction. La quête d'accueil reste dans players.quest ; les quêtes à étapes ont leur table (quest_progress).

## Limites
Quatre quêtes jouables seulement (accueil, golem, chapeau du maire, pont qui grince), position et proximité non contrôlées serveur, pas de multijoueur temps réel, pas d'authentification production, sauvegarde logique à la demande seulement (pas de sauvegarde planifiée ni de PITR : le RPO est l’intervalle entre deux dumps), test navigateur non branché sur la CI ; métriques minimales en mémoire du processus (pas de collecteur ni de tableau de bord fournis). Dépendances verrouillées par package-lock.json (npm ci). Images Docker par tags, digests à figer avant diffusion. La disponibilité ne peut pas être déduite de la présence des healthchecks. Litmus et chaos avancé facultatifs (P3).
