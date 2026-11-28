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

export function frameFrom(world, pos, player) {
  return {
    size: world.size,
    npc: { x: world.npc.x, y: world.npc.y, label: world.npc.name || 'Maître de guilde' },
    player: { x: pos.x, y: pos.y, label: player.name }
  };
}
