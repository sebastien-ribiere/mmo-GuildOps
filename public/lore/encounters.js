// Rencontres en jeu avec les douze membres de la guilde : « Saluer » et « Parler ».
// Habillage narratif seulement (aucune règle métier, aucune requête serveur) : une salutation ne
// fait jamais avancer une quête. Le dialogue de quête reste porté par le serveur (#talk du maître de
// guilde, action contextuelle #interact pour Gérard et Alice). `after` / `during` : répliques
// contextuelles quand une quête est terminée / en cours, sans aucun effet.
// Sources (dépôt formateur, docs/personnages/*.md) :
//  - description = rôle MMO adapté + trait d'origine du roster (GuildOps e26a63c), repris tels quels ;
//  - Parler affiche d'abord la réplique d'origine (heritage.js, non dupliquée ici), puis `more`,
//    la réplique additionnelle proposée par la fiche ;
//  - greet = salutation NOUVELLE, écrite d'après la « voix » de chaque fiche (proposition à relire).
export const ENCOUNTERS = Object.freeze({
  'prudence-productowner': {
    description: 'Maître de guilde, responsable des contrats. Évalue la valeur des quêtes pour la réputation et la trésorerie.',
    greet: 'Bonjour. Tu passes saluer, ou tu viens m’annoncer quelque chose de vraiment terminé ?',
    more: 'Un contrat à venir n’est pas un contrat livré.'
  },
  'gerard-dev': {
    description: 'Artisan des réparations rapides. Corrige les petits problèmes à coups de marteau, sans toujours lire la demande.',
    greet: 'Salut ! Recule un peu, le marteau est en production.',
    more: 'J’ai trouvé le problème. Il manque un truc. Voilà le truc.',
    // Réplique contextuelle après la quête, sans nouvelle récompense (fiche : « Après l'étape »).
    after: { 'golem-de-maintenance': 'Le golem range enfin autre chose ? Normal : c’était le truc.' },
    // Pendant « Le chapeau du maire » (fiche : Gérard propose vite, Alice tempère) : aucune étape, aucun effet.
    during: { 'chapeau-du-maire': 'Un chapeau dans un arbre ? Facile : on enlève l’arbre.' }
  },
  'jean-michel-sre': {
    description: 'Ingénieur et diagnosticien. Observe longtemps, diagnostique puis construit un outil qui réglera les futures quêtes analogues.',
    greet: 'Bonjour. Ne bouge pas trop, je mesure.',
    more: 'On vérifie d’abord, on automatise ensuite.'
  },
  'merlinda-qa': {
    description: 'Magicienne chargée de vérifier. Teste ses sortilèges avant d’engager la guilde.',
    greet: 'Bonjour. La grenouille te salue aussi ; ça, au moins, c’est vérifié.',
    more: 'Une incantation qui marche une fois n’est pas une incantation validée.'
  },
  'borborygme-release': {
    description: 'Responsable des livraisons. Veut toujours livrer la quête immédiatement, surtout le dernier jour de semaine.',
    greet: 'Salut, salut ! Pas le temps, je livre.',
    more: 'La livraison est prête. Il reste juste à savoir ce qu’on livre.'
  },
  'archibald-platform': {
    description: 'Bâtisseur et standardisateur. Construit des chemins éprouvés pour les problèmes récurrents.',
    greet: 'Bonjour ! Tu es venu par le chemin standard ? Parfait.',
    more: 'On ne va pas redessiner chaque pierre.',
    during: { 'pont-qui-grince': 'Un lot de fixations, pas un pont neuf. Le dépôt de bois est juste à côté de la mare.' },
    after: { 'pont-qui-grince': 'Un pont silencieux de plus. Dans un mois, j’en fais un gabarit.' }
  },
  'hermine-secops': {
    description: 'Gardienne et vérificatrice des autorisations. Anticipe les attaques et exige une preuve avant chaque ouverture de porte.',
    greet: 'Halte. Bonjour. Qui t’a autorisé à me saluer ?',
    more: 'Qui vous a autorisé à autoriser ce passage ?'
  },
  'gaston-finops': {
    description: 'Trésorier de la guilde. Cherche les économies partout, même là où personne n’en demandait.',
    greet: 'Bonjour ! Saluer est gratuit. Pour l’instant.',
    more: 'Le gratuit est gratuit jusqu’à la première facture.'
  },
  'alice-ux': {
    description: 'Médiatrice, enquête auprès des habitants. Écoute les clients, reformule leurs besoins et désamorce les réclamations.',
    greet: 'Bonjour ! Comment vas-tu… vraiment ?',
    more: 'On m’a demandé un résultat, pas forcément votre solution.',
    after: { 'chapeau-du-maire': 'Le maire a son chapeau, l’arbre a ses branches. Tout le monde a eu ce qu’il demandait.' }
  },
  'leon-dataops': {
    description: 'Analyste des indices et des tendances. Calcule les tendances et prédit les risques des missions.',
    greet: 'Bonjour. Une salutation : échantillon insuffisant, mais encourageant.',
    more: 'Ce n’est pas une tendance. C’est un événement.'
  },
  'zelie-cloudops': {
    description: 'Invocatrice de capacité. Invoque à la demande des ressources magiques pour affronter les quêtes difficiles.',
    greet: 'Coucou ! Je t’invoque un petit nuage de bienvenue ? Non ? Économie, alors.',
    more: 'Je peux invoquer un relais. Il faut juste penser à le désinvoquer.'
  },
  'clovis-scrum': {
    description: 'Coordinateur du tournoi et des habitants. Coordonne la guilde avec ses rituels et ses rétrospectives.',
    greet: 'Bonjour ! Tour de table express : ça va ? Parfait, réunion terminée.',
    more: 'Douze poules, douze tâches. On va éviter douze réunions.'
  }
});
