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

// Chemin purement décoratif (aucune collision, aucun effet métier), lu dans la carte du village.
// Habitants (héritage narratif, docs/17) : désormais sur la carte, atteignables à pied ; ils bloquent
// leur case et se saluent / se parlent depuis une case voisine (sans requête serveur ni effet de quête).
import { RESIDENTS, tilesOf } from './village-map.js';
export { RESIDENTS };
export const PATH_TILES = tilesOf('=');

// Apparence des cibles de quête (rendu seulement ; positions et sens viennent du serveur).
// Alice : tunique d'habitante inchangée (bleu pétrole, fiche) ; le maire : variante bleu nuit (PNJ secondaire).
export const PLACE_TUNICS = Object.freeze({
  'gerard-dev': Object.freeze(['#A4473A', '#80372D', '#5C2820']),
  'alice-ux': Object.freeze(['#5FA3A8', '#4A8287', '#376165']),
  maire: Object.freeze(['#3E4A6B', '#2F3953', '#20283B']),
  // Archibald : tunique d'habitant inchangée (vert mousse).
  'archibald-platform': Object.freeze(['#7E9A5A', '#647D46', '#4A5D33'])
});
// Apparence personnelle (`doneAt` des cibles) : vraie quand CE joueur a atteint l'étape indiquée ou fini.
export function reached(player, at) {
  const s = player.quests?.[at.quest];
  return s?.status === 'complete' || (s?.status === 'active' && s.step >= at.step);
}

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
      repaired: Boolean(p.repairedBy && player.quests?.[p.repairedBy]?.status === 'complete'),
      // Chapeau décroché (arbre) ou rendu (maire), pont resserré : pour ce joueur seulement ; absent des autres cibles.
      ...(p.doneAt ? { done: reached(player, p.doneAt) } : {})
    }))
  };
}
