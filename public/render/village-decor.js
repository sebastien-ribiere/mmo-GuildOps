// Décor du village (DA V2, kit d'environnement) : données pures, sans DOM ni WebGL (testable sous Node).
// Rendu seulement : aucune case, collision, coordonnée ni règle métier n'est créée ou modifiée ici.
//
// Chaque famille de décor est un GLB (un nœud par objet, un seul matériau, un atlas). Le renderer 3D
// pose les objets ci-dessous et fusionne le décor statique par famille. Une famille absente laisse les
// primitives provisoires de la case (repli), exactement comme avant ce chantier.
//
// Règles de composition (vérifiées par tests/decor.test.mjs) :
// - un objet haut (> HIGH u) n'est posé que sur une case solide de la carte, ou hors carte au nord / à
//   l'ouest (derrière la zone jouable vue de la caméra sud-est : il ne peut masquer aucune case) ;
// - sur une case libre, seulement de la couverture basse (herbes, fleurs, cailloux ≤ HIGH u), jamais sur
//   un chemin ni sur la case d'un personnage, d'une cible de quête ou d'une case voisine de ceux-ci ;
// - hors carte à l'est et au sud (devant la zone jouable), seulement du décor bas.
import { BUILDINGS, MAP_ROWS, MAP_SIZE, RESIDENTS, tileAt, TILES } from './village-map.js';

export const DECOR_KITS = Object.freeze({
  contenants: '/models/KIT_Contenants.glb',
  mobilier: '/models/KIT_Mobilier.glb',
  arbres: '/models/KIT_Arbres.glb',
  nature: '/models/KIT_Nature.glb',
  equipements: '/models/KIT_Equipements.glb',
  batiments: '/models/BLD_Village.glb',
  sol: '/models/KIT_Sol.glb'           // cases de sol peintes (instanciées, pas de placement ici)
});
export const HIGH = 0.25;            // au-delà : objet « haut », interdit sur une case libre
export const RIM = 3.4;              // largeur de la lisière hors carte (nord et ouest)

// Hauteurs approximatives (u) des objets, pour les règles ci-dessus (les manifestes font foi).
export const LOW_NODES = Object.freeze(new Set(['touffe_herbe', 'touffe_herbe_haute', 'fougere', 'fleurs_rouges', 'fleurs_jaunes',
  'fleurs_bleues', 'champignons', 'rochers_petits', 'nenuphars']));

// Graine déterministe par case : même village à chaque chargement, sur chaque machine.
export function hash(x, y, salt = 0) {
  let h = Math.imul(x | 0, 73856093) ^ Math.imul(y | 0, 19349663) ^ Math.imul(salt | 0, 83492791);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
const FACE = Math.PI / 4;           // face avant (+Z) tournée vers la caméra (sud-est)
const P = (kit, node, x, z, r = 0, s = 1, extra = {}) => Object.freeze({ kit, node, x, z, r, s, ...extra });

// Objet qui remplace la primitive d'une case solide (même case, même rôle). `tile` : caractère de carte.
const TREES = ['arbre_chene', 'arbre_sapin', 'arbre_chene', 'arbre_bouleau', 'arbre_sapin', 'arbre_fruitier'];
function tileDecor(t) {
  const { x, y, c } = t, h = hash(x, y, 1), r = h * Math.PI * 2;
  switch (c) {
    case 'T': return [P('arbres', TREES[Math.floor(hash(x, y, 2) * TREES.length)], x, y, r, 0.92 + 0.16 * hash(x, y, 3), { tile: c })];
    case 'x': return [P('contenants', ['caisse_grande', 'caisse_ouverte', 'caisse_grande', 'tonneau'][Math.floor(h * 4)], x, y, FACE + (h - 0.5) * 0.6, 1, { tile: c })];
    case 'k': return [P('equipements', 'enclume', x, y, FACE - 0.3, 1, { tile: c })];
    case 'f': return [P('batiments', 'forge', x, y, 0, 1, { tile: c })];
    case 'p': return [P('mobilier', 'tableau_contrats', x, y, FACE - 0.2, 0.9, { tile: c })];
    case 'P': return [P('mobilier', 'panneau_directionnel', x, y, 0.2, 1, { tile: c })];
    case 'w': return [P('equipements', 'puits', x, y, FACE, 1, { tile: c })];
    case 'o': return [P('mobilier', 'table_cartes', x, y, FACE, 1, { tile: c })];
    case 'l': return [P('equipements', 'cloche', x, y, FACE, 1, { tile: c })];
    case 'b': return [P('mobilier', 'banc', x, y, FACE, 1, { tile: c })];
    case 'm': return [P('equipements', x % 4 === 0 ? 'etal_bleu' : 'etal_rouge', x, y, 0.15, 1, { tile: c })];
    case 's': return [P('mobilier', 'table_essais', x, y, FACE, 1, { tile: c })];
    case 'g': return [P('equipements', 'pilier_porte', x, y, 0, 1, { tile: c })];
    case 'F': return [P('mobilier', 'palissade', x, y, 0, 1, { tile: c })];
    default: return [];
  }
}

// Bâtiments (famille « batiments ») : le hall hors carte au nord (même place que la façade historique),
// l'atelier sur son emprise 3×3 solide, trois maisons sur la lisière nord et ouest (hors carte).
const atelier = BUILDINGS.find(b => b.id === 'atelier');
export const BUILDING_DECOR = Object.freeze([
  P('batiments', 'hall', 4, -1.95, 0, 1, { building: 'hall' }),
  P('batiments', 'atelier', atelier.footprint.x + (atelier.footprint.w - 1) / 2, atelier.footprint.y + (atelier.footprint.h - 1) / 2, 0, 1, { building: 'atelier' }),
  P('batiments', 'maison_a', 10.4, -2.0, 0, 1, { building: 'maison' }),
  P('batiments', 'maison_b', 16.2, -2.05, 0, 1, { building: 'maison' }),
  P('batiments', 'maison_c', -2.05, 5.6, Math.PI / 2, 1, { building: 'maison' })
]);

// Composition à la main : abords des bâtiments, lisière, mare, place. (x, z) en unités de scène.
export const SCATTER = Object.freeze([
  // Hall de la guilde : tableau des contrats, tonneaux et lanternes devant la façade (hors carte).
  P('mobilier', 'tableau_contrats', 1.55, -1.05, 0.35),
  P('contenants', 'tonneau', 6.55, -1.0, 0.4), P('contenants', 'sacs_pile', 7.15, -1.25, -0.3),
  P('mobilier', 'lanterne_poteau', 2.4, -0.82, 0), P('mobilier', 'lanterne_poteau', 5.6, -0.82, 0),
  // Lisière nord : clôtures, bûcher, arbres entre les maisons.
  P('contenants', 'tas_de_bois', 8.6, -1.2, 0.1), P('contenants', 'panier_legumes', 12.0, -1.05, 0.5),
  P('mobilier', 'cloture', 12.9, -0.85, 0), P('mobilier', 'cloture', 13.9, -0.88, 0.04),
  P('arbres', 'arbre_chene', 13.6, -2.6, 1.1), P('arbres', 'arbre_sapin', 18.6, -1.8, 0.4), P('arbres', 'arbre_bouleau', 19.6, -2.8, 2.0),
  P('nature', 'buisson_rond', 17.7, -0.95, 0.8), P('contenants', 'tonneau_couche', 14.8, -1.0, 0.25),
  P('arbres', 'arbre_sapin', -1.3, -1.6, 0.9), P('arbres', 'arbre_chene', 0.0, -2.9, 2.2), P('nature', 'rocher_gros', -0.9, -0.9, 0.3),
  // Lisière ouest : maison, potager, arbres.
  P('mobilier', 'barriere', -0.95, 3.0, Math.PI / 2), P('contenants', 'panier_pommes', -1.0, 4.0, 1.2),
  P('arbres', 'arbre_fruitier', -2.2, 1.8, 0.6), P('arbres', 'arbre_chene', -2.4, 9.6, 2.6), P('arbres', 'arbre_sapin', -1.6, 12.2, 0.3),
  P('arbres', 'arbre_bouleau', -2.6, 14.5, 1.4), P('arbres', 'arbre_sapin', -1.5, 17.6, 2.1), P('nature', 'buisson_fleuri', -1.0, 8.0, 1.0),
  P('nature', 'rocher_gros', -1.1, 15.8, 0.9), P('contenants', 'tas_de_bois', -1.0, 7.2, Math.PI / 2),
  P('arbres', 'rondins_pile', -1.2, 10.9, 0.3),
  // Atelier : sur l'emprise solide 3×3, autour du bâtiment.
  P('equipements', 'ratelier_outils', 11.62, 3.2, -Math.PI / 2, 0.85), P('contenants', 'tonneau', 14.2, 4.3, 0.3, 0.8),
  P('equipements', 'engrenages_tas', 12.05, 4.3, 0.6, 0.8), P('contenants', 'caisse_petite', 14.3, 1.75, 0.4),
  // Mare : roseaux et nénuphars sur l'eau (cases solides).
  P('nature', 'roseaux', 3.3, 13.2, 0.2), P('nature', 'roseaux', 0.75, 14.6, 1.6), P('nature', 'nenuphars', 2.0, 13.4, 0.5),
  P('nature', 'nenuphars', 1.2, 15.1, 2.1), P('nature', 'roseaux', 3.25, 14.3, 2.4, 0.8),
  // Dépôt de Borborygme et marché : sur les cases de caisses / étals (solides).
  P('contenants', 'sacs_pile', 18.0, 9.35, 0.9, 0.7)
]);

// Couverture basse sur l'herbe libre : herbes, fleurs, cailloux, à l'écart des chemins et des personnages.
const COVER = ['touffe_herbe', 'touffe_herbe', 'fleurs_rouges', 'fleurs_jaunes', 'fleurs_bleues', 'touffe_herbe', 'rochers_petits', 'champignons'];
export function occupied(world) {
  const s = new Set();
  const add = (x, y) => { for (const [dx, dy] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) s.add((x + dx) + ',' + (y + dy)); };
  if (world) {
    add(world.npc.x, world.npc.y); add(world.spawn.x, world.spawn.y);
    for (const p of world.places || []) add(p.x, p.y);
  }
  for (const r of RESIDENTS) add(r.x, r.y);
  return s;
}
function groundCover(world) {
  const busy = occupied(world), out = [];
  MAP_ROWS.forEach((row, y) => [...row].forEach((c, x) => {
    if (c !== '.' || busy.has(x + ',' + y)) return;
    // jamais au bord immédiat d'un chemin (lisibilité du trajet)
    if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => tileAt(x + dx, y + dy) === '=')) return;
    const h = hash(x, y, 7);
    if (h > 0.42) return;
    const node = COVER[Math.floor(hash(x, y, 8) * COVER.length)];
    out.push(P('nature', node, x + (hash(x, y, 9) - 0.5) * 0.5, y + (hash(x, y, 10) - 0.5) * 0.5, hash(x, y, 11) * 6.28, 1.2 + 0.2 * hash(x, y, 12), { cover: true }));
  }));
  return out;
}

// Liste complète, dans un ordre stable. `world` (facultatif) écarte la couverture des personnages et cibles.
export function decorPlacements(world, size = MAP_SIZE) {
  const tiles = [];
  MAP_ROWS.forEach((row, y) => [...row].forEach((c, x) => { if (x < size && y < size && TILES[c]?.solid) tiles.push({ x, y, c }); }));
  return Object.freeze([...tiles.flatMap(tileDecor), ...BUILDING_DECOR, ...SCATTER, ...groundCover(world)]);
}

// Où tombe un objet ? 'map' (case de la carte), 'rim-back' (hors carte nord/ouest), 'rim-front' (est/sud).
export function zoneOf(p, size = MAP_SIZE) {
  const x = Math.round(p.x), y = Math.round(p.z);
  if (x >= 0 && y >= 0 && x < size && y < size) return 'map';
  return p.z < -0.5 || p.x < -0.5 ? 'rim-back' : 'rim-front';
}
