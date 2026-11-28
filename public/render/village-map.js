// Carte du village (données pures, sans DOM ni WebGL : testable sous Node, importée par le serveur).
// Une ligne par rangée y (nord en haut), un caractère par case x (ouest à gauche) ; case logique
// (x, y) → scène 3D (x, 0, z = y). Le hall de la guilde reste hors carte, au nord (façade historique).
// Le cœur historique 9x9 (apparition 1,1 ; maître de guilde 4,4 ; golem 7,5 ; trajet R R D D D)
// est conservé tel quel dans le coin nord-ouest : les parcours et preuves existants restent valides.
// Collisions : convention du labo (docs/18), calculées côté client ; ce n'est pas une preuve serveur.
export const MAP_ROWS = Object.freeze([
  '....=...T.T..T.TT.TT',   // y0  lisière nord, chemin vers la porte du hall
  '.=====..........T..T',   // y1  apparition (1,1)
  '....==......AAAxx..T',   // y2  atelier de maintenance (A), caisses de pièces
  '....==......AAA....T',   // y3
  '.....=.....kAAA.f..T',   // y4  maître de guilde (4,4), enclume, forge à automates
  '.....=.......=.....T',   // y5  golem (7,5), Gérard (11,5), seuil de l'atelier (13,5)
  '.....===============',   // y6  grand-rue
  'T.......P=..........',   // y7  poteau indicateur
  'T........=.......px.',   // y8  Archibald (8,8), tableau de réception et dépôt
  'T.w......=........x.',   // y9  puits, Léon (3,9), Borborygme (17,9)
  '...o....==l==......T',   // y10 table de cartes, cloche de la place du tournoi
  'T.......=====......T',   // y11 Clovis (10,11)
  '........=====.......',   // y12 Alice (8,12), Zélie (12,12)
  '.WWW.s..b====......T',   // y13 mare, table d'essais, Merlinda (4,13), banc
  '.WWW.....=======....',   // y14 chemin du marché
  'TWW......=....m.m..T',   // y15 étals, Gaston (15,15)
  '.........=..........',   // y16
  'T........=........TT',   // y17
  'T........=.........T',   // y18 Hermine (10,18)
  'FFFFFFFFg=gFFFFFFFFF'    // y19 palissade et porte sud
]);
export const MAP_SIZE = MAP_ROWS.length;

// Légende : nom lisible et collision. Le chemin est décoratif (aucun effet métier).
export const TILES = Object.freeze({
  '.': { name: 'herbe', solid: false },
  '=': { name: 'chemin', solid: false },
  T: { name: 'arbre', solid: true },
  W: { name: 'mare', solid: true },
  A: { name: 'atelier de maintenance', solid: true },
  k: { name: 'enclume', solid: true },
  x: { name: 'caisse', solid: true },
  f: { name: 'forge à automates', solid: true },
  p: { name: 'tableau de réception', solid: true },
  P: { name: 'poteau indicateur', solid: true },
  w: { name: 'puits', solid: true },
  o: { name: 'table de cartes', solid: true },
  l: { name: 'cloche du tournoi', solid: true },
  b: { name: 'banc', solid: true },
  m: { name: 'étal du marché', solid: true },
  s: { name: 'table d’essais', solid: true },
  g: { name: 'pilier de la porte', solid: true },
  F: { name: 'palissade', solid: true }
});

export const tileAt = (x, y) => (x >= 0 && y >= 0 && x < MAP_SIZE && y < MAP_SIZE ? MAP_ROWS[y][x] : null);
// Case de décor solide (hors personnages, que le contrôleur ajoute à partir de world).
export const isSolid = (x, y) => { const t = tileAt(x, y); return t === null || TILES[t].solid; };

// Toutes les cases d'un type, dans l'ordre de lecture (pour les renderers).
export function tilesOf(chars) {
  const out = [];
  MAP_ROWS.forEach((row, y) => [...row].forEach((c, x) => { if (chars.includes(c)) out.push(Object.freeze({ x, y, c })); }));
  return Object.freeze(out);
}

// Bâtiments : le hall (historique, hors carte au nord) et l'atelier de maintenance (nouveau).
// `front` : cases d'où le joueur lit l'enseigne ; le bâtiment n'est pas visitable (docs/09, pas d'intérieur).
export const BUILDINGS = Object.freeze([
  Object.freeze({ id: 'hall', name: 'Hall de la guilde', role: 'Contrats et accueil des aventuriers',
    line: 'Le tableau des contrats et le registre de la guilde y sont tenus par Prudence.',
    x: 4, y: -1.7, w: 3.2, d: 1.1, front: Object.freeze([]) }),
  Object.freeze({ id: 'atelier', name: 'Atelier de maintenance', role: 'Réparations, pièces de rechange et automates',
    line: 'Une roue dentée pend au-dessus de la porte : ici, on répare golems et outils de la guilde. Gérard y garde ses pièces de rechange.',
    footprint: Object.freeze({ x: 12, y: 2, w: 3, h: 3 }), door: Object.freeze({ x: 13, y: 4 }),
    front: Object.freeze([[12, 5], [13, 5], [14, 5]].map(([x, y]) => Object.freeze({ x, y }))) })
]);

// Membres de la guilde présents dans le village, hors maître de guilde (world.npc) et cibles de
// quête (world.places : Gérard, Alice depuis « Le chapeau du maire », Archibald depuis « Le pont qui grince »). Positions entières sur la carte ; aucune règle métier.
// spot : lieu affiché (registre, carte de rencontre). Tuniques : fiches docs/personnages (3 nuances).
export const RESIDENTS = Object.freeze([
  { id: 'jean-michel-sre', label: 'Jean-Michel', x: 15, y: 4, spot: 'Atelier de maintenance, près de la forge à automates', tunic: ['#6F8FA3', '#55707F', '#3B4F5A'] },
  { id: 'merlinda-qa', label: 'Merlinda', x: 4, y: 13, spot: 'Mare aux grenouilles, table d’essais', tunic: ['#9A86C2', '#7B68A3', '#5B4C7C'] },
  { id: 'borborygme-release', label: 'Borborygme', x: 17, y: 9, spot: 'Dépôt des livraisons, tableau de réception', tunic: ['#B5654A', '#924F39', '#6C3A2A'] },
  { id: 'hermine-secops', label: 'Hermine', x: 10, y: 18, spot: 'Porte sud du village', tunic: ['#8C949C', '#6E757C', '#50565C'] },
  { id: 'gaston-finops', label: 'Gaston', x: 15, y: 15, spot: 'Marché, comptoir entre les étals', tunic: ['#5E8C4E', '#4A703E', '#36522D'] },
  { id: 'leon-dataops', label: 'Léon', x: 3, y: 9, spot: 'Puits et table de cartes', tunic: ['#5B5EA6', '#474A86', '#343665'] },
  { id: 'zelie-cloudops', label: 'Zélie', x: 12, y: 12, spot: 'Place du tournoi', tunic: ['#8DB3DE', '#6A8FBA', '#4C6C92'] },
  { id: 'clovis-scrum', label: 'Clovis', x: 10, y: 11, spot: 'Place du tournoi, cloche des cérémonies', tunic: ['#D0A83E', '#AD8A2E', '#866A22'] }
].map(r => Object.freeze({ ...r, tunic: Object.freeze(r.tunic) })));

// Lieux du maître de guilde et des cibles de quête (positions servies par le serveur).
export const SPOTS = Object.freeze({
  guildmaster: 'Devant le hall de la guilde',
  'gerard-dev': 'Atelier de maintenance, à l’enclume',
  'golem-mairie': 'Au bord de la grand-rue, près du hall',
  'alice-ux': 'Place du tournoi, banc d’entretien',
  'arbre-chapeau': 'Au nord du village, près du hall',
  maire: 'Au nord du village, près de l’arbre au chapeau',
  'archibald-platform': 'Carrefour du poteau indicateur',
  pont: 'Sur la mare, au sud-ouest du village',
  'depot-bois': 'Au sud-ouest, entre la mare et le chemin du marché'
});

// Chemin le plus court en nombre de pas (BFS) en évitant `blocked` (Set de "x,y") et le décor.
// Utilisé par les tests ; renvoie la liste des positions visitées (départ exclu) ou null.
export function shortestPath(from, isGoal, blocked = new Set()) {
  const key = (x, y) => x + ',' + y;
  const prev = new Map([[key(from.x, from.y), null]]);
  const queue = [from];
  while (queue.length) {
    const cur = queue.shift();
    if (isGoal(cur)) {
      const path = [];
      for (let c = cur; prev.get(key(c.x, c.y)); c = prev.get(key(c.x, c.y))) path.unshift(c);
      return path;
    }
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = cur.x + dx, y = cur.y + dy, k = key(x, y);
      if (prev.has(k) || isSolid(x, y) || blocked.has(k)) continue;
      prev.set(k, cur); queue.push({ x, y });
    }
  }
  return null;
}
