# Refonte IHM : écran titre et interface de jeu (docs/20 et docs/21 du dépôt formateur)

Base : `main` à `e370d6f` (quête « Golem de maintenance » fusionnée, PR #20). PR d'IHM seule : aucun changement dans `src/`, `migrations/` ou `scripts/`, ni dans le contrat API, PostgreSQL ou les renderers. Le tag pédagogique `tp-socle-qualifie-2026-11-28` reste intact.

## Captures

Elles sont produites par `tests/e2e/ihm-captures.mjs`, avec les mêmes états et les mêmes sélecteurs avant et après :

```sh
E2E_URL=http://127.0.0.1:8080 node tests/e2e/ihm-captures.mjs artifacts/ihm
```

- `avant/` : `main` à `e370d6f`.
- `apres/` : cette branche.

Les PNG ont été convertis en WebP (qualité 80) pour le dépôt, soit 3,5 Mo au lieu de 13 Mo. Chaque dossier contient un `rapport.json` avec les mesures de mise en page de chaque écran.

Écrans capturés :

- accueil ;
- arrivée dans le jeu ;
- quête d'accueil terminée ;
- tableau des contrats ;
- golem inspecté ;
- pièce reçue (inventaire) ;
- registre ;
- panne d'API ;
- golem réparé ;
- session retrouvée ;
- reconnexion impossible ;
- 2D forcé ;
- repli WebGL ;
- erreur à l'inscription ;
- focus clavier.

Résolutions : 1366×768 et 1920×1080, plus 360 px et 683 px (équivalent d'un zoom à 200 %). Les captures `compose-postgres-*` viennent de `tests/e2e/golem.mjs --compose`, avec une vraie panne de l'API sur une pile PostgreSQL isolée.

| Mesure (rapport.json) | Avant | Après |
|---|---|---|
| Hauteur de page en jeu à 1366×768 | 1 157 à 1 183 px (la page défile) | 768 px (aucun défilement) |
| Canvas à 1366×768 | 818×533 | 849×552, stable quel que soit l'état |
| Canvas à 1920×1080 | 818×533 | 1 329×864 |
| Canvas à 683 px (zoom 200 %) | dépasse la fenêtre | tient, défilement vertical naturel |
| Défilement horizontal, texte rogné, contrôle couvert | aucun | aucun (32 écrans) |

## Ce qui change

- **Écran titre.** Il occupe toute la fenêtre. Hiérarchie : « Castor & Chimères présente », GUILDOPS, « Le Grand Tournoi des Guildes », puis le texte d'accroche de docs/21. Le formulaire est intégré : label « Nom de ton aventurier », 1 à 32 caractères, bouton « Rejoindre la guilde ».
  - Il n'y avait pas d'illustration locale avec une provenance vérifiée. Le fond est donc une composition SVG originale (château, lice, tentes), présentée comme telle dans « À propos » : ce n'est pas une capture du jeu.
  - Reprise de session visible (« Retrouver ton aventurier… »). En cas de panne : « Réessayer » ou « Créer un autre aventurier ». Aucun joueur n'est créé implicitement et aucun faux état connecté n'est affiché.
- **Jeu.** Un en-tête de 56 px contient la marque, la navigation (Journal, Contrats, Guilde, Sac), le joueur, « Changer de joueur » et « À propos ».
  - La scène occupe environ 74 % de la largeur. Le canvas garde son ratio 800×520 grâce à une requête de conteneur. Les renderers et leur `resize` sont inchangés.
- **Carte de rencontre** sous la scène, sans aucune surcouche sur les cibles. Elle affiche le blason, le nom, le rôle et la réplique du personnage à portée (registre d'origine), l'action réellement disponible et le dernier message du serveur.
  - Sans cible : « Prochaine cible : … », d'après l'étape réelle.
  - Pour une action hors de l'étape en cours, un avertissement indique que le serveur la refusera.
  - Pendant une requête : « Action en cours… ».
- **Journal.** La quête suivie est mise en avant (choix local, rien n'est envoyé au serveur). Elle affiche son objectif, « Étape n / m », une barre de progression, les étapes faites (cochées), l'étape en cours avec sa cible, les étapes suivantes sans divulgâchage et la récompense. Les autres quêtes restent visibles en version compacte.
- **Sac.** Cases avec pictogrammes locaux (badge de guilde, pièce du golem, insigne de maintenance), quantités et noms issus de `world.items`. L'état vide est explicite. Aucune case, monnaie ou rareté fictive.
- **Tableau des contrats.** Des fiches remplacent la table. Filtres « Tous / Disponibles / En cours / Terminés / À venir », avec des compteurs calculés sur les états réels. Les contrats ouverts sont présentés comme des parchemins ; les 19 contrats « À venir » sont séparés et n'ont pas de bouton. La provenance figure une seule fois, en bas.
- **Registre.** Douze cartes : blason, rôle, métier, accessoire, réplique et présence au village (maître de guilde, cible de quête ou décor).
- **Panne.** Un bandeau « Serveur injoignable — dernier état confirmé affiché » reste visible jusqu'à la prochaine réponse du serveur. Il apparaît sur une erreur réseau ou 5xx réelle. Le message d'erreur est en français (« serveur injoignable » au lieu de « Failed to fetch »).
- **Clavier et accessibilité.**
  - Focus visible.
  - Échap ferme les dialogues et rend le focus au bouton qui les a ouverts.
  - Aucun déplacement pendant une saisie ou sous une modale. Avant la refonte, les flèches déplaçaient le personnage derrière le tableau des contrats.
  - `prefers-reduced-motion` coupe les animations (drapeaux, feu, étoiles).
  - Le texte double toujours la couleur.

## Contraste (tokens de docs/20)

Calcul WCAG 2.x sur les couleurs effectivement utilisées. Toutes les paires de texte atteignent au moins 4,5:1 (minimum 4,66:1, pour la catégorie sur une fiche parchemin). Le placeholder du champ a été assombri à `#6b5a45` (5,27:1) après une première mesure à 4,07:1. Ce n'est pas un audit WCAG complet.

## Poids des ressources (aucun fichier ajouté, aucune dépendance)

| Fichier | Avant (gzip) | Après (gzip) |
|---|---|---|
| index.html (sprite SVG et illustration inline) | 2,1 Ko (1,1) | 18,7 Ko (5,8) |
| style.css | 3,0 Ko (1,2) | 27,3 Ko (7,1) |
| app.js | 7,7 Ko (3,3) | 19,5 Ko (7,3) |
| lore/lore-ui.js | 7,0 Ko (2,9) | 10,9 Ko (4,2) |
| **Total** | 19,9 Ko (8,5) | 76,4 Ko (24,4) |

Aucune police distante ni image externe. La liste blanche statique du serveur est inchangée. Le script de captures échoue si une requête vise une autre origine.

## Contrats de test conservés

Les identifiants listés par docs/21 sont tous conservés : `#login`, `#join`, `#name`, `#play`, `#world`, `#quest`, `#accept`, `#talk`, `#missions`, `#interact`, `#inventory`, `#status`, `#open-board`, `#open-registry`, `#logout`, `data-move`, `data-mission` et `#renderer-note`.

- `#quest` et `#inventory` gardent leur texte historique (« Quête terminée », « badge-guilde × 1 »). Ils servent de résumé textuel, masqué visuellement et pour les lecteurs d'écran, car la version lisible est le journal et la grille du sac.
- **Seule adaptation des tests :** le tableau des contrats n'est plus une `<table>`. Dans `tests/e2e/heritage.mjs` et `golem.mjs`, `tbody tr` devient `[data-contract]` et `tbody button` devient `.contract-list button`. Les assertions (21 fiches, 19 « À venir », un seul bouton d'acceptation, textes de statut exacts) sont inchangées.

## Non-régression exécutée (2026-11-28)

| Suite | Cible | Résultat |
|---|---|---|
| `npm test` | Node 22 | 28 réussis, 5 ignorés (PostgreSQL sans `TEST_DATABASE_URL`, comme sur `main`) |
| `tests/e2e/browser.mjs` (3D, puis `E2E_RENDERER=2d`) | serveur mémoire | PASS |
| `tests/e2e/heritage.mjs` (3D, 2D, module narratif injoignable) | serveur mémoire | PASS |
| `tests/e2e/golem.mjs` (3D, 2D, sans GLB, sans WebGL) | serveur mémoire | PASS |
| `tests/e2e/renderer-fallback.mjs` (resize, 4 bascules 2D) | serveur mémoire | PASS |
| `tests/e2e/golem.mjs --compose` (panne d'API au milieu de la quête, puis reprise) | pile Compose isolée (`-p guildops-ihm`), PostgreSQL | PASS |
| `tests/e2e/browser.mjs --compose` (panne, recréation de l'API) | même pile isolée | PASS |
| `tests/e2e/ihm-captures.mjs` (mise en page, clavier, ressources tierces) | serveur mémoire | 32 écrans sans défaut ; clavier OK |

## Limites

- Les répliques et blasons de la carte de rencontre viennent du module narratif. S'il ne charge pas, la carte affiche le nom serveur sans réplique, et le jeu reste complet (scénario E2E dédié).
- Le libellé « Badge de guilde » est un nom d'affichage local : le serveur ne nomme pas l'objet de la quête d'accueil (contrat M1b inchangé).
- Le rendu 2D reste agrandi depuis son tampon fixe de 800×520 : légère pixellisation sur grand écran, comme avant.
- Pas de test sur un lecteur d'écran réel, ni d'audit WCAG complet. Le formateur tranche sur la qualité visuelle.
