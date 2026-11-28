// Quêtes à étapes, pilotées par les données (docs/18 du dépôt formateur, tranche 1).
// Source unique des missions jouables : le serveur valide avec ces définitions et les sert
// au client (GET /api/world, GET /api/quests) ; le client n'a pas sa propre copie.
// Pas de DSL : seuls trois types d'action existent (inspect, talk, use) et deux effets
// (consume, grant). Toute autre forme est refusée au chargement du module.
// La quête d'accueil « welcome » reste gérée à part (players.quest), contrat M1b inchangé.

// Cibles placées sur la carte (public/render/village-map.js). Positions hors du trajet historique
// (1,1) → (3,1) → (3,4) vers le maître de guilde (4,4). Gérard travaille à l'atelier de
// maintenance, près du golem (fiche docs/personnages/gerard-dev.md) ; le golem n'a pas bougé.
export const PLACES = Object.freeze([
  { id: 'gerard-dev', name: 'Gérard Dev', label: 'Gérard', kind: 'npc', x: 11, y: 5 },
  // repairedBy : apparence « réparé » pour le joueur qui a terminé cette quête (état personnel, pas partagé).
  { id: 'golem-mairie', name: 'Golem de la mairie', label: 'Golem', kind: 'golem', x: 7, y: 5, repairedBy: 'golem-de-maintenance' }
].map(p => Object.freeze(p)));

export const ITEMS = Object.freeze({
  'piece-golem': 'Pièce de rechange du golem',
  'badge-maintenance': 'Insigne de maintenance'
});

// Titre et description repris du catalogue d'origine (GuildOps e26a63c, quest-catalogue.v0.1.json) ;
// déroulement = adaptation MMO proposée par docs/18. Réplique de Gérard : registre d'origine.
export const QUESTS = Object.freeze([
  {
    id: 'golem-de-maintenance',
    title: 'Golem de maintenance',
    description: 'Le golem de la mairie boucle sur la même tâche depuis mardi.',
    requires: ['welcome'],
    reward: 'badge-maintenance',
    accepted: 'Contrat accepté. Va inspecter le golem de la mairie.',
    done: 'Golem réparé : il a enfin changé de tâche.',
    steps: [
      { action: 'inspect', target: 'golem-mairie', label: 'Inspecter le golem',
        objective: 'Inspecte le golem de la mairie.',
        message: 'Diagnostic : mécanisme bloqué, une pièce manque. Gérard Dev en a peut-être une.' },
      { action: 'talk', target: 'gerard-dev', label: 'Parler à Gérard',
        objective: 'Demande une pièce de rechange à Gérard Dev.',
        effects: { grant: { 'piece-golem': 1 } },
        message: 'Gérard : « J\'ai trouvé le problème. Il manque un truc. Voilà le truc. » Pièce de rechange reçue.' },
      { action: 'use', target: 'golem-mairie', label: 'Réparer le golem',
        objective: 'Rapporte la pièce et répare le golem.',
        effects: { consume: { 'piece-golem': 1 }, grant: { 'badge-maintenance': 1 } },
        message: 'Le golem redémarre et range enfin autre chose. Insigne de maintenance reçu !' }
    ]
  }
]);

const ACTIONS = new Set(['inspect', 'talk', 'use']);
const EFFECTS = new Set(['consume', 'grant']);
// Contrôle de forme au chargement : une définition incohérente arrête le serveur au démarrage.
export function validateQuests(quests = QUESTS, places = PLACES) {
  const ids = new Set(['welcome']), targets = new Set(places.map(p => p.id));
  for (const q of quests) {
    if (!/^[a-z0-9-]{1,64}$/.test(q.id) || ids.has(q.id)) throw new Error('Quête : id invalide ou dupliqué ' + q.id);
    for (const r of q.requires) if (!ids.has(r)) throw new Error(q.id + ' : prérequis inconnu ' + r);
    ids.add(q.id);
    if (!q.steps.length) throw new Error(q.id + ' : aucune étape');
    for (const s of q.steps) {
      if (!ACTIONS.has(s.action) || !targets.has(s.target)) throw new Error(q.id + ' : action ou cible invalide');
      for (const [kind, items] of Object.entries(s.effects || {})) {
        if (!EFFECTS.has(kind)) throw new Error(q.id + ' : effet non autorisé ' + kind);
        for (const [item, n] of Object.entries(items)) if (!ITEMS[item] || !Number.isInteger(n) || n < 1) throw new Error(q.id + ' : objet invalide ' + item);
      }
    }
  }
  return true;
}
validateQuests();

export const questById = id => QUESTS.find(q => q.id === id);

// Vue publique d'une définition (aucune donnée de joueur).
export const publicQuest = q => ({
  id: q.id, title: q.title, description: q.description, requires: [...q.requires], reward: q.reward,
  steps: q.steps.map(({ action, target, label, objective }) => ({ action, target, label, objective }))
});
