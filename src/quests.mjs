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
  { id: 'golem-mairie', name: 'Golem de la mairie', label: 'Golem', kind: 'golem', x: 7, y: 5, repairedBy: 'golem-de-maintenance',
    card: { icon: 'i-gear', crest: 'golem', role: ['En panne', 'Réparé'], line: ['Il boucle sur la même tâche depuis mardi.', 'Il range enfin autre chose.'] } },
  // « Le chapeau du maire » (fiche docs/quetes/chapeau-du-maire.md) : Alice quitte les habitants décoratifs
  // pour devenir cible de quête, à sa place habituelle (banc d'entretien) ; l'arbre et le maire sont près
  // de l'apparition, hors du trajet historique, et le maire hors de l'ombre visuelle de l'atelier en 3D. `doneAt` : apparence personnelle, vraie quand CE joueur a
  // atteint l'étape `step` (ou terminé) — chapeau absent de l'arbre, puis de retour sur la tête du maire.
  { id: 'alice-ux', name: 'Alice UX', label: 'Alice', kind: 'npc', x: 8, y: 12 },
  { id: 'arbre-chapeau', name: 'Arbre au chapeau', label: 'Arbre', kind: 'tree', x: 8, y: 1, doneAt: { quest: 'chapeau-du-maire', step: 3 },
    card: { icon: 'i-hat', crest: 'golem', role: ['Un chapeau dans les branches', 'Sans chapeau'],
      line: ['Un chapeau pend à une branche basse, à portée de main.', 'Plus rien dans les branches : le chapeau a été décroché.'] } },
  { id: 'maire', name: 'Le maire', label: 'Maire', kind: 'npc', x: 9, y: 3, doneAt: { quest: 'chapeau-du-maire', step: 4 },
    card: { role: ['Maire du village', 'Maire du village'], line: ['Tête nue, il surveille l’arbre d’un air digne.', 'Chapeau sur la tête, il fait comme si de rien n’était.'] } },
  // « Le pont qui grince » (fiche docs/quetes/pont-qui-grince.md) : Archibald quitte à son tour les habitants
  // décoratifs, sur sa case validée (carrefour du poteau indicateur). Le pont enjambe la mare au sud-ouest,
  // hors du trajet d'accueil : son pied sud (2,16) est une case d'herbe, l'eau reste solide, aucune collision
  // ne change. Le dépôt de bois est sur le chemin du retour. `doneAt` step 4 : pont silencieux, pour ce joueur.
  { id: 'archibald-platform', name: 'Archibald Platform', label: 'Archibald', kind: 'npc', x: 8, y: 8 },
  { id: 'pont', name: 'Pont de la mare', label: 'Pont', kind: 'bridge', x: 2, y: 16, doneAt: { quest: 'pont-qui-grince', step: 4 },
    card: { icon: 'i-bridge', crest: 'golem', role: ['Fixations desserrées', 'Fixations resserrées'],
      line: ['Chaque planche grince sous le pas. Dessous, les trolls se plaignent du bruit.', 'Plus un grincement : sous le pont, on n’entend plus que les trolls ronfler.'] } },
  { id: 'depot-bois', name: 'Dépôt de bois', label: 'Dépôt', kind: 'woodpile', x: 6, y: 16,
    card: { icon: 'i-bolt', crest: 'golem', role: ['Planches, chevilles et fixations', 'Planches, chevilles et fixations'],
      line: ['Des lots de fixations attendent, rangés comme des gabarits.', 'Des lots de fixations attendent, rangés comme des gabarits.'] } }
].map(p => Object.freeze(p)));

export const ITEMS = Object.freeze({
  'piece-golem': 'Pièce de rechange du golem',
  'badge-maintenance': 'Insigne de maintenance',
  'chapeau-maire': 'Chapeau du maire',
  'badge-chapelier': 'Insigne du chapelier',
  'lot-fixations': 'Lot de fixations',
  'badge-pont': 'Insigne du pont'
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
  },
  // Fiche formateur docs/quetes/chapeau-du-maire.md (vague 1). Aucun nouveau type d'action :
  // parler (talk), repérer (inspect), collecter puis livrer (use + grant / consume), comme le golem.
  // Réplique d'Alice : proposée par la fiche. Les autres textes sont nouveaux (à relire).
  {
    id: 'chapeau-du-maire',
    title: 'Le chapeau du maire',
    description: 'Le chapeau du maire est dans un arbre. Le maire aussi, un peu.',
    requires: ['welcome'],
    reward: 'badge-chapelier',
    accepted: 'Contrat accepté. Alice, sur la place du tournoi, sait ce que veut le maire.',
    done: 'Le maire a retrouvé son chapeau, et l’arbre est resté entier.',
    steps: [
      { action: 'talk', target: 'alice-ux', label: 'Interroger Alice',
        objective: 'Interroge Alice sur la demande du maire.',
        message: 'Alice : « Il veut son chapeau. Il n\'a rien demandé pour l\'arbre. » Le chapeau est coincé dans un arbre, au nord du village, à deux pas du hall.' },
      { action: 'inspect', target: 'arbre-chapeau', label: 'Repérer le chapeau',
        objective: 'Repère le chapeau dans l’arbre, près du maire.',
        message: 'Le chapeau pend à une branche basse : on peut le décrocher depuis le sol, sans grimper.' },
      { action: 'use', target: 'arbre-chapeau', label: 'Décrocher le chapeau',
        objective: 'Décroche le chapeau du maire.',
        effects: { grant: { 'chapeau-maire': 1 } },
        message: 'Chapeau du maire récupéré, à peine froissé.' },
      { action: 'use', target: 'maire', label: 'Remettre le chapeau',
        objective: 'Remets son chapeau au maire.',
        effects: { consume: { 'chapeau-maire': 1 }, grant: { 'badge-chapelier': 1 } },
        message: 'Le maire remet son chapeau comme si de rien n’était. Insigne du chapelier reçu !' }
    ]
  },
  // Fiche formateur docs/quetes/pont-qui-grince.md (vague 1) : réduire le bruit plutôt que remplacer
  // l'ouvrage. Même moteur, aucune nouvelle action : inspecter, parler, collecter (use + grant), utiliser
  // le lot (use + consume). Réplique d'Archibald : proposée par la fiche. Autres textes nouveaux (à relire).
  {
    id: 'pont-qui-grince',
    title: 'Le pont qui grince',
    description: 'Le pont grince à chaque pas. Les trolls se plaignent du bruit.',
    requires: ['welcome'],
    reward: 'badge-pont',
    accepted: 'Contrat accepté. Le pont de la mare, au sud-ouest du village, attend ton diagnostic.',
    done: 'Le pont est toujours le même, il est seulement devenu silencieux.',
    steps: [
      { action: 'inspect', target: 'pont', label: 'Inspecter le pont',
        objective: 'Inspecte le pont de la mare pour trouver ce qui grince.',
        message: 'Les planches jouent sur leurs chevilles : ce sont les fixations, desserrées, qui grincent. Archibald, au carrefour du poteau indicateur, saura quoi faire.' },
      { action: 'talk', target: 'archibald-platform', label: 'Consulter Archibald',
        objective: 'Demande un plan de réparation à Archibald.',
        message: 'Archibald : « On pourrait standardiser tous les ponts du royaume. Ou commencer par resserrer celui-ci. » Son plan : un lot de fixations, à prendre au dépôt de bois, près de la mare.' },
      { action: 'use', target: 'depot-bois', label: 'Prendre un lot de fixations',
        objective: 'Prends un lot de fixations au dépôt de bois.',
        effects: { grant: { 'lot-fixations': 1 } },
        message: 'Lot de fixations pris : chevilles neuves, coins de bois et une clé.' },
      { action: 'use', target: 'pont', label: 'Resserrer les fixations',
        objective: 'Resserre les fixations du pont avec le lot.',
        effects: { consume: { 'lot-fixations': 1 }, grant: { 'badge-pont': 1 } },
        message: 'Fixations resserrées : le pont ne grince plus sous tes pas. Insigne du pont reçu !' }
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
  // Fiche de rencontre des cibles sans fiche de membre : textes [avant, après] lus par le client.
  for (const p of places) if (p.card && !['role', 'line'].every(k => Array.isArray(p.card[k]) && p.card[k].length === 2 && p.card[k].every(t => typeof t === 'string' && t)))
    throw new Error(p.id + ' : card invalide');
  for (const p of places) if (p.doneAt) {
    const q = quests.find(x => x.id === p.doneAt.quest);
    if (!q || !Number.isInteger(p.doneAt.step) || p.doneAt.step < 1 || p.doneAt.step > q.steps.length) throw new Error(p.id + ' : doneAt invalide');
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
