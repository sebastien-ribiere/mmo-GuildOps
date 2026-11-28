// Modèle de scène commun aux renderers : pur, sans DOM ni WebGL (testable sous Node).
// Le contrôleur de jeu (app.js) reste la source des coordonnées et de l'état ;
// les renderers ne font que dessiner une « frame » dérivée de cet état.

export const RENDERERS = Object.freeze(['3d', '2d']);
export const DEFAULT_RENDERER = '3d';

// ?renderer=2d|3d ; toute autre valeur retombe sur le défaut.
export function parseRendererPreference(search = '', fallback = DEFAULT_RENDERER) {
  const value = new URLSearchParams(search).get('renderer')?.toLowerCase();
  return RENDERERS.includes(value) ? value : fallback;
}

// Case logique (x, y) → scène 3D (x, 0, z = y), une unité par case, ancrage au sol.
export const toScene = (x, y) => ({ x, y: 0, z: y });

// Chemin purement décoratif (aucune collision, aucun effet métier) :
// de l'apparition (1,1) vers le maître de guilde (4,4) et la façade de la guilde.
export const PATH_TILES = Object.freeze([[1, 1], [2, 1], [3, 1], [4, 1], [4, 0], [4, 2], [4, 3]].map(([x, y]) => Object.freeze({ x, y })));

// Habitants décoratifs (héritage narratif, docs/17) : hors plateau, sans collision ni interaction.
// Gérard Dev a quitté cette liste : il est désormais une cible de quête sur le plateau (docs/18),
// décrite par le serveur (world.places) ; seule sa tunique est une donnée de rendu.
// Coordonnées logiques fractionnaires, à l'extérieur de la grille 0..size-1 ; tunique en 3 nuances.
// Leurs répliques sont lisibles dans le registre de guilde, pas en jeu : aucun PNJ ne paraît interactif.
export const RESIDENTS = Object.freeze([
  { id: 'jean-michel-sre', label: 'Jean-Michel', x: -1.25, y: 3.9, tunic: ['#6F8FA3', '#55707F', '#3B4F5A'] },
  { id: 'zelie-cloudops', label: 'Zélie', x: 9.25, y: 3.8, tunic: ['#8DB3DE', '#6A8FBA', '#4C6C92'] },
  { id: 'gaston-finops', label: 'Gaston', x: 6.95, y: -0.95, tunic: ['#5E8C4E', '#4A703E', '#36522D'] }
].map(r => Object.freeze({ ...r, tunic: Object.freeze(r.tunic) })));

// Apparence des cibles de quête (rendu seulement ; positions et sens viennent du serveur).
export const PLACE_TUNICS = Object.freeze({ 'gerard-dev': Object.freeze(['#A4473A', '#80372D', '#5C2820']) });

// Cibles de l'étape courante des quêtes actives du joueur (repère « ! » au-dessus).
export function currentTargets(world, player) {
  const targets = new Set();
  for (const q of world.quests || []) {
    const s = player.quests?.[q.id];
    if (s?.status === 'active' && q.steps[s.step]) targets.add(q.steps[s.step].target);
  }
  return targets;
}

export function frameFrom(world, pos, player) {
  const targets = currentTargets(world, player);
  return {
    size: world.size,
    npc: { x: world.npc.x, y: world.npc.y, label: world.npc.name || 'Maître de guilde' },
    player: { x: pos.x, y: pos.y, label: player.name },
    // Absent si le serveur ne décrit pas de cibles (ancienne API) : les renderers l'ignorent.
    places: (world.places || []).map(p => ({
      id: p.id, kind: p.kind, x: p.x, y: p.y, label: p.label || p.name,
      marker: targets.has(p.id),
      repaired: Boolean(p.repairedBy && player.quests?.[p.repairedBy]?.status === 'complete')
    }))
  };
}
