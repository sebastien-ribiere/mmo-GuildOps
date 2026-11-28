# Qualification du socle TP — 28 novembre 2026

**Exécutant :** agent outillé (Claude Code), pas un étudiant. Linux 6.8, Docker 29.9.3, Compose v5.7.0, Node 22.22.1, images en cache.
**Base :** `main` à `696eba5` (PR #10 et #11 fusionnées), puis cette branche. Pile isolée : projet `guildops-qualif`, port 18080 ; base de test jetable sur 127.0.0.1:15432.

## Base de référence sur `main`, avant modification
| Contrôle | Commande | Résultat |
|---|---|---|
| Tests unitaires, HTTP et PostgreSQL | `TEST_DATABASE_URL=… npm test` | 17/17, aucun ignoré |
| Démarrage Compose | `docker compose up -d --build --wait` | pile saine en 10 s |
| Smoke Compose | `SMOKE_URL=… node scripts/smoke-compose.mjs` | reset déterministe ; session, inventaire et rejeu conservés après recréation de l'API et de la DB sans supprimer le volume |
| Parcours navigateur 3D + panne d'API | `node tests/e2e/browser.mjs --compose` | PASS |
| Parcours navigateur 2D | `E2E_RENDERER=2d npm run test:e2e` | PASS |
| Bascule de rendu | `node tests/e2e/renderer-fallback.mjs` | PASS (4 scénarios) |

## Ajouts de cette branche (issue #4)
| Contrôle | Résultat observé |
|---|---|
| `npm test` après ajout de `/metrics` | 18/18 |
| `/metrics` pendant un arrêt de la base | `guildops_storage_ready 0`, la route de jeu renvoie 500 et l'erreur est comptée ; après redémarrage de la base : `1`, route 200 |
| Données de départ | reset puis `load.mjs` (50 parcours, concurrence 5, 0 erreur) : 53 joueurs, 51 badges, 100 interactions |
| `pg_dump --format=custom` | 13 259 octets en 0,22 s ; empreinte SHA-256 vérifiée avant restauration |
| Restauration isolée (`-p guildops-qualif-restore`, port 18081, volume distinct) | `pg_restore` code 0 ; base puis API saines en 10 s ; `demo-token-termine` retrouve `badge-guilde × 1` ; pile d'origine toujours prête (200) |
| `scripts/integrity.sql` source vs copie | `diff` vide : comptes, totaux d'inventaire et 3 empreintes identiques |
| Contrôle négatif | une ligne d'inventaire supprimée dans la copie : `diff` signale `inventory.rows`, `inventory.total.badge-guilde` et `checksum.inventory` |
| Nettoyage | `down -v` sur la seule pile isolée ; le volume `guildops-qualif_guildops-data` est conservé |

## Repli local du TP08 (issue #8)
Projet `guildops-hebergeur`, port 18443, `caddy:2.10-alpine` téléchargé pour l'occasion.
| Contrôle | Résultat observé |
|---|---|
| `up -d --build --wait` | 3 conteneurs sains en 14 s |
| HTTP simple sur le port HTTPS | 400 (pas de service en clair) |
| HTTPS, vérification stricte du système | refusé (curl code 60 : autorité locale inconnue) |
| HTTPS avec l'autorité exportée (`--cacert`) | 200 |
| Parcours curl créer → accepter → parler → inventaire | 200 / 200 / 200, `badge-guilde × 1` |
| Parcours navigateur 3D (`NODE_EXTRA_CA_CERTS` + `E2E_IGNORE_HTTPS_ERRORS=1`) | PASS |
| `/metrics` par l'entrée publique / de l'intérieur de l'API | 404 / disponible, `storage_ready 1` |
| Ports publiés (`ps`) | seul le frontal : `127.0.0.1:18443` ; app `8080/tcp` et db `5432/tcp` internes |
| Sortie réseau de la base (`/dev/tcp/1.1.1.1/443`) | « Network is unreachable » |
| API : écriture dans `/app`, utilisateur | refusée (système de fichiers en lecture seule), uid 1000 |
| Inspection de l'API | `ReadonlyRootfs=true`, `CapDrop=[ALL]`, 256 Mio, 1 CPU |
| Journaux du frontal | une ligne JSON par requête |
| Destruction `down -v --remove-orphans` | 1 s ; aucun conteneur, réseau ni volume `guildops-hebergeur` restant ; volumes des autres piles intacts |

Non couvert : aucun cloud réel n'a été utilisé (aucun compte ni coût engagé) ; les droits AWS Academy restent à vérifier par le formateur.

## Intégration des assets validés (après le socle)
| Contrôle | Résultat observé |
|---|---|
| `npm test` + `node --check` du client | 18/18 ; syntaxe OK |
| Routes ajoutées | `GLTFLoader.js`, `SkeletonUtils.js`, `BufferGeometryUtils.js`, 2 GLB en `model/gltf-binary` ; chemin `../` hors liste : 404 |
| Parcours navigateur 3D + panne/reprise d'API (`--compose`) | PASS |
| Parcours navigateur 2D | PASS |
| `renderer-fallback.mjs` | 7 scénarios OK, dont `3d-modeles-injoignables` (primitives conservées, quête complète) ; modèles `loaded` en nominal |

## Non validé
- Une seule machine Linux, images en cache ; Docker Desktop, proxy d'école et premier téléchargement non testés.
- Aucun temps de résolution étudiant.
- Volume de données de labo seulement (quelques Ko) : la durée de dump/restauration ne dit rien d'une base de production.
- `/metrics` n'est collecté par aucun outil dans le dépôt ; les compteurs sont perdus à chaque redémarrage de l'API.
