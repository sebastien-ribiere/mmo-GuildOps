# Héritage narratif du premier GuildOps — 28 novembre 2026

Contrat : `docs/17-heritage-narratif-guildops.md` du dépôt formateur (PR formateur #12). Habillage P2, non bloquant, réalisé après la qualification du socle (`docs/validation-socle.md`).

## Ce qui est livré
- **Registre de la guilde** (journal → « Registre de la guilde ») : les 12 personnages d'origine, avec nom, rôle d'origine, rôle MMO proposé, accessoire et réplique.
- **Tableau des contrats** (journal → « Tableau des contrats ») : « Bienvenue à la guilde », jouable, avec son statut réel (Disponible / En cours / Terminée), suivie des 20 missions d'origine, chacune marquée « À venir — non jouable dans cette version ». Aucun bouton, lien ni récompense sur ces lignes.
- **Prudence ProductOwner** est présentée comme maître de guilde dans le journal. Le nom fonctionnel « Maître de guilde », l'ID `guildmaster`, les coordonnées, `welcome`, le badge et l'API sont inchangés.
- **Quatre habitants décoratifs** : Jean-Michel, Gérard, Zélie et Gaston, placés hors du plateau, sans collision ni interaction. En 3D, ils réutilisent `CH_Adventurer.glb` recoloré (aucun nouveau modèle). En 2D, ils sont dessinés comme les autres personnages. Leurs répliques se lisent dans le registre.

Hors périmètre, conformément au contrat : moteur C#, compétences, traits chiffrés, énergie, coûts, récompenses, incidents, storylets, nouvel endpoint, schéma PostgreSQL et scripts de charge. Aucune des 20 missions n'est jouable.

## Provenance des données
| Fichier source (dépôt public `sebastien-ribiere/GuildOps`, révision `e26a63c85565cdbb9b224e0a0ba6b4a40d89ff99`) | SHA-256 | Statut d'origine |
|---|---|---|
| `game-data/roster.v0.1.json` | `0479e72fb7bec58ce9cc256d7eac31a413f82f9168a0dfaf21c93d55d36b34d5` | `proposition-soumise-a-revue` |
| `game-data/quest-catalogue.v0.1.json` | `1a00858d001bea2eb8b34d95861e88346c3c0d3e7ae34dfb803d66840701df83` | `proposition-non-validee` |

`public/lore/heritage.js` est généré par `scripts/heritage-import.mjs`, qui ne reprend que `id`, `name`, `role`, `accessory` et `line` pour les personnages, et `id`, `title`, `category` et `description` pour les missions. Les rôles MMO viennent du tableau du doc 17. Pour régénérer :
```sh
git -C <GuildOps> show e26a63c:game-data/roster.v0.1.json > /tmp/roster.json
git -C <GuildOps> show e26a63c:game-data/quest-catalogue.v0.1.json > /tmp/catalogue.json
node scripts/heritage-import.mjs /tmp/roster.json /tmp/catalogue.json
```
Contrôle indépendant du fichier généré, comparé champ par champ aux deux JSON : 140 champs, 0 écart. Les 20 titres sont identiques à la liste du doc 17.

## Portraits : non repris
Les fichiers `src/GuildOps.Game/Assets/portraits/*.png` présents à `e26a63c` ne sont **pas** ceux que décrit `docs/b5-art-kit/README.md`. Le README parle de 12 PNG procéduraux d'environ 500 octets produits par `tools/generate_art.py`. Ces fichiers ont été remplacés en `11181e9` par le « kit V4 », d'environ 13 Ko chacun, et `generate_art.py` est absent du dépôt. Le dépôt d'origine les qualifie lui-même d'« illustrations GuildOps générées au cours du projet » (`docs/b5-3/SOURCES_ET_LICENCES.md`), avec « Aucun fichier de licence explicite : à confirmer par le propriétaire avant toute diffusion publique » (`docs/b5-1-reference.md`). Leur provenance n'est donc pas vérifiée pour une diffusion dans ce dépôt public. Le registre affiche à la place un blason CSS (initiales, teinte stable par ID), sans image.

Pour les reprendre après confirmation écrite des droits : copier les 12 PNG dans `public/lore/portraits/`, les ajouter à la liste blanche de `src/server.mjs` et remplacer le blason dans `lore-ui.js`.

## Résilience
Le module narratif est chargé en `import()` dynamique. S'il est injoignable, les boutons et la note restent masqués, et la quête se joue normalement (scénario E2E dédié). Les habitants 3D gardent leurs primitives si les GLB sont indisponibles, comme les autres personnages.

## Validation (Linux 6.8, Node 22.22.1, Docker, pile isolée `guildops-heritage` sur le port 18090, détruite ensuite)
| Contrôle | Résultat |
|---|---|
| `TEST_DATABASE_URL=… npm test` (PostgreSQL 17 jetable) | 22/22, aucun ignoré (dont 4 nouveaux tests `tests/heritage.test.mjs`) |
| `scripts/smoke-compose.mjs` | PASS (reset déterministe ; session, inventaire et rejeu conservés après recréation) |
| `tests/e2e/browser.mjs --compose` / `E2E_RENDERER=2d` | PASS / PASS |
| `tests/e2e/renderer-fallback.mjs` | 7 scénarios OK ; 3D nominal : 141 appels de dessin, 38 464 triangles |
| `tests/e2e/heritage.mjs` (nouveau) | 3D, 2D et module narratif injoignable : PASS ; 4 habitants, modèles `loaded` |
| `scripts/load.mjs`, 50 parcours, concurrence 5 | 250 requêtes, 0 erreur |

Non validé : revue humaine du ton et de la mise en page. Le placement des habitants a été réglé à l'œil sur une seule résolution (1366 px), et les rôles MMO restent des propositions.
