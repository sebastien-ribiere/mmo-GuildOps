# TP08 — repli local : « hébergeur simulé »

À utiliser quand l'environnement cloud autorisé (AWS Academy ou autre) n'est pas disponible ou pas validé pour la classe. **Ce n'est pas un cloud.** C'est une pile locale qui change de *topologie* par rapport au TP03, pour qu'il y ait réellement quelque chose à décrire, comparer et détruire.

## Ce qui change par rapport au TP03
| | TP03 (`compose.yaml`) | Repli TP08 (ce dossier) |
|---|---|---|
| Entrée | API publiée en HTTP sur 127.0.0.1 | un frontal Caddy, seul publié, **HTTPS** (autorité locale) |
| API | port publié | aucun port publié, joignable seulement par le frontal |
| Base | réseau Compose par défaut | réseau `internal` : aucune sortie, aucun accès depuis l'hôte |
| Conteneurs | par défaut | système de fichiers en lecture seule, capacités retirées, `no-new-privileges`, quotas CPU/mémoire |
| Observabilité | `/metrics` joignable | `/metrics` refusé (404) sur l'entrée publique, joignable de l'intérieur seulement |
| Journaux | texte | frontal en JSON (une ligne par requête) |

## Lancer
```sh
# Fichier d'environnement dédié, hors dépôt (ne pas réutiliser le .env du TP03)
printf 'POSTGRES_PASSWORD=%s\nPROXY_PORT=8443\n' "$(openssl rand -hex 16)" > hebergeur.env
docker compose -p guildops-hebergeur --env-file hebergeur.env -f deploy/hebergeur-local/compose.yaml up -d --build --wait
```
Ouvrir https://localhost:8443. Le navigateur signale un certificat non reconnu : il est émis par l'autorité locale de Caddy, pas par une autorité publique. Pour vérifier le certificat au lieu de l'ignorer :
```sh
docker compose -p guildops-hebergeur -f deploy/hebergeur-local/compose.yaml cp proxy:/data/caddy/pki/authorities/local/root.crt hebergeur-root.crt
curl --cacert hebergeur-root.crt https://localhost:8443/readyz
```

## Vérifier (preuves attendues, à refaire et à interpréter)
```sh
P="docker compose -p guildops-hebergeur -f deploy/hebergeur-local/compose.yaml --env-file hebergeur.env"
$P ps                                             # quels ports sont publiés, et où ?
curl --cacert hebergeur-root.crt -o /dev/null -w '%{http_code}\n' https://localhost:8443/metrics
$P exec app node -e "fetch('http://localhost:8080/metrics').then(r=>r.text()).then(console.log)"
$P exec db bash -c 'timeout 3 bash -c "</dev/tcp/1.1.1.1/443" && echo sortie || echo pas de sortie'
$P logs proxy --tail 5                            # une requête = une ligne JSON
```
Parcours navigateur automatisé à travers le frontal :
```sh
NODE_EXTRA_CA_CERTS=hebergeur-root.crt E2E_URL=https://localhost:8443 E2E_IGNORE_HTTPS_ERRORS=1 npm run test:e2e
```
`E2E_IGNORE_HTTPS_ERRORS=1` ne concerne que le navigateur de test ; les appels Node vérifient le certificat avec l'autorité exportée.

## Détruire (procédure à inclure dans le livrable)
```sh
docker compose -p guildops-hebergeur -f deploy/hebergeur-local/compose.yaml --env-file hebergeur.env down -v --remove-orphans
docker volume ls --filter name=guildops-hebergeur     # doit être vide
docker network ls --filter name=guildops-hebergeur    # doit être vide
rm -f hebergeur.env hebergeur-root.crt
```
`-p guildops-hebergeur` est obligatoire : sans lui, `down -v` viserait le projet par défaut du dossier, donc potentiellement la pile du TP03 et son volume.

## Limites (à écrire dans le livrable, pas à cacher)
- Une seule machine : aucune zone de disponibilité, aucune redondance, aucune facturation réelle. Les coûts du TP10 restent des hypothèses.
- Pas d'IAM : les « responsabilités » se lisent dans la configuration (qui peut publier un port, qui détient le mot de passe), pas dans des rôles.
- HTTPS avec une autorité locale : le chiffrement est réel, la confiance ne l'est pas pour un visiteur extérieur.
- La sauvegarde de la base n'est pas automatisée : même procédure que le TP04/TP11, avec ce nom de projet.
- Mesuré sur une machine Linux avec images en cache (voir `docs/validation-socle.md`) ; Docker Desktop non testé.
