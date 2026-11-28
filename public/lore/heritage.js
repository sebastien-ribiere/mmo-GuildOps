// FICHIER GÉNÉRÉ par scripts/heritage-import.mjs — ne pas éditer à la main.
// Héritage narratif du premier GuildOps (docs/17 du dépôt formateur) : habillage statique,
// sans aucune règle métier. Les rôles MMO et l'attribution des PNJ restent des propositions.
// Aucune de ces 20 missions n'est jouable : la seule quête jouable reste « welcome » (src/domain.mjs).
export const SOURCE = {
  "repository": "https://github.com/sebastien-ribiere/GuildOps",
  "revision": "e26a63c85565cdbb9b224e0a0ba6b4a40d89ff99",
  "files": {
    "game-data/roster.v0.1.json": {
      "sha256": "0479e72fb7bec58ce9cc256d7eac31a413f82f9168a0dfaf21c93d55d36b34d5",
      "status": "proposition-soumise-a-revue"
    },
    "game-data/quest-catalogue.v0.1.json": {
      "sha256": "1a00858d001bea2eb8b34d95861e88346c3c0d3e7ae34dfb803d66840701df83",
      "status": "proposition-non-validee"
    }
  }
};

export const CATEGORIES = { corvee: 'Corvée', village: 'Village', aventure: 'Aventure', notable: 'Notable', royale: 'Royale' };

export const HEROES = [
  {
    "id": "jean-michel-sre",
    "name": "Jean-Michel SRE",
    "role": "Site Reliability Engineer",
    "mmoRole": "Ingénieur",
    "accessory": "Loupe et mini-forge à automates",
    "line": "J'ai presque terminé la machine qui résoudra le problème à ma place."
  },
  {
    "id": "gerard-dev",
    "name": "Gérard Dev",
    "role": "Développement",
    "mmoRole": "Homme à tout faire",
    "accessory": "Marteau Hotfix et casque cabossé",
    "line": "C'est corrigé. Le mur, c'était une dépendance optionnelle."
  },
  {
    "id": "merlinda-qa",
    "name": "Merlinda QA",
    "role": "Qualité et tests",
    "mmoRole": "Magicienne",
    "accessory": "Grimoire de tests et grenouille témoin",
    "line": "Le sort fonctionne sur ma grenouille de recette."
  },
  {
    "id": "borborygme-release",
    "name": "Borborygme Release",
    "role": "Release management",
    "mmoRole": "Livraisons",
    "accessory": "Gros bouton rouge et sceau « LIVRÉ »",
    "line": "La mise en production est passée. Je ne vois pas pourquoi vérifier."
  },
  {
    "id": "archibald-platform",
    "name": "Archibald Platform",
    "role": "Platform engineering",
    "mmoRole": "Bâtisseur",
    "accessory": "Cartes des chemins dorés et trousse à gabarits",
    "line": "Encore une quête unique ? Donne-moi un mois pour la rendre standard."
  },
  {
    "id": "prudence-productowner",
    "name": "Prudence ProductOwner",
    "role": "Product ownership",
    "mmoRole": "Contrats et accueil",
    "accessory": "Parchemin de backlog à roulettes",
    "line": "Très intéressante, cette princesse. Mais quelle est sa valeur métier ?"
  },
  {
    "id": "hermine-secops",
    "name": "Hermine SecOps",
    "role": "Sécurité opérationnelle",
    "mmoRole": "Gardienne",
    "accessory": "Armure de cadenas et trousseau de 47 clés",
    "line": "J'ai sécurisé le donjon. Plus personne ne peut entrer, nous compris."
  },
  {
    "id": "gaston-finops",
    "name": "Gaston FinOps",
    "role": "Gestion financière des opérations",
    "mmoRole": "Trésorier",
    "accessory": "Boulier de cuivre et coffre portatif",
    "line": "Deux cuivres d'économisés. Combien coûte une nouvelle mairie ?"
  },
  {
    "id": "alice-ux",
    "name": "Alice UX",
    "role": "Expérience utilisateur",
    "mmoRole": "Médiatrice",
    "accessory": "Carnet d'entretiens et plume géante",
    "line": "Avant de sauver le dragon, qu'est-ce que « être sauvé » signifie pour lui ?"
  },
  {
    "id": "leon-dataops",
    "name": "Léon DataOps",
    "role": "Données et fiabilité des pipelines",
    "mmoRole": "Devin",
    "accessory": "Boule de cristal remplie de graphiques",
    "line": "Il me manque seulement 30 000 observations pour me prononcer."
  },
  {
    "id": "zelie-cloudops",
    "name": "Zélie CloudOps",
    "role": "Opérations cloud",
    "mmoRole": "Invocatrice",
    "accessory": "Nuage miniature dans un bocal",
    "line": "J'ai invoqué vingt nuages. La facture arrivera en trois orages."
  },
  {
    "id": "clovis-scrum",
    "name": "Clovis Scrum",
    "role": "Facilitation et coordination d'équipe",
    "mmoRole": "Tournoi",
    "accessory": "Sablier de quinze minutes et clochette de cérémonie",
    "line": "Une courte réunion de quinze minutes. Vous avez trois heures ?"
  }
];

export const CONTRACTS = [
  {
    "id": "promener-medor",
    "title": "Promener Médor",
    "category": "corvee",
    "description": "Mme Chausson cherche quelqu'un pour promener Médor. Il mord peu."
  },
  {
    "id": "chapeau-du-maire",
    "title": "Le chapeau du maire",
    "category": "corvee",
    "description": "Le chapeau du maire est dans un arbre. Le maire aussi, un peu."
  },
  {
    "id": "poules-en-fuite",
    "title": "Poules en fuite",
    "category": "corvee",
    "description": "Douze poules ont découvert la liberté de circulation."
  },
  {
    "id": "puits-qui-bafouille",
    "title": "Le puits qui bafouille",
    "category": "corvee",
    "description": "Le puits répète tout ce qu'on lui dit, avec du retard."
  },
  {
    "id": "rats-de-la-cave",
    "title": "Rats de la cave",
    "category": "village",
    "description": "La taverne jure que les rats ont un syndicat."
  },
  {
    "id": "pont-qui-grince",
    "title": "Le pont qui grince",
    "category": "village",
    "description": "Le pont grince à chaque pas. Les trolls se plaignent du bruit."
  },
  {
    "id": "recette-de-la-soupe",
    "title": "La soupe du village",
    "category": "village",
    "description": "Un sortilège de dégustation s'impose avant le banquet."
  },
  {
    "id": "moulin-capricieux",
    "title": "Le moulin capricieux",
    "category": "village",
    "description": "Le moulin tourne dans les deux sens, selon son humeur."
  },
  {
    "id": "sentier-des-pelerins",
    "title": "Sentier des pèlerins",
    "category": "village",
    "description": "Cartographier un sentier que tout le monde connaît déjà."
  },
  {
    "id": "canards-demoniaques",
    "title": "Les canards démoniaques",
    "category": "aventure",
    "description": "Enquêter sur des canards très certainement possédés."
  },
  {
    "id": "wifi-du-dragon",
    "title": "Le Wi-Fi du dragon",
    "category": "aventure",
    "description": "Le dragon veut du signal dans sa grotte. Il paie, il mord."
  },
  {
    "id": "tour-hantee",
    "title": "La tour hantée",
    "category": "aventure",
    "description": "Un fantôme réclame un état des lieux de sortie."
  },
  {
    "id": "bandits-de-la-route",
    "title": "Bandits de la route",
    "category": "aventure",
    "description": "Les bandits proposent des péages. Dissuadez-les."
  },
  {
    "id": "golem-de-maintenance",
    "title": "Golem de maintenance",
    "category": "aventure",
    "description": "Le golem de la mairie boucle sur la même tâche depuis mardi."
  },
  {
    "id": "escorte-du-marchand",
    "title": "Escorte du marchand",
    "category": "notable",
    "description": "Un marchand important veut traverser la forêt sans surprise."
  },
  {
    "id": "grimoire-de-lacademie",
    "title": "Grimoire de l'Académie",
    "category": "notable",
    "description": "Retrouver un grimoire prêté en 1347 et jamais rendu."
  },
  {
    "id": "forge-des-nains",
    "title": "La forge des nains",
    "category": "notable",
    "description": "Moderniser une forge sans froisser les traditions."
  },
  {
    "id": "ruines-oubliees",
    "title": "Les ruines oubliées",
    "category": "notable",
    "description": "Explorer des ruines dont personne ne retrouve le plan."
  },
  {
    "id": "artefact-du-roi-liche",
    "title": "L'artefact du roi des liches",
    "category": "royale",
    "description": "Récupérer l'artefact. Le roi n'est pas d'accord."
  },
  {
    "id": "sceau-du-conseil-royal",
    "title": "Le sceau du conseil royal",
    "category": "royale",
    "description": "Un sortilège de conformité pour le conseil, sans en changer le sens."
  }
];
