// Renderer 2D Canvas : dessin d'origine du prototype M1b (aplats en blocs, sans lissage).
// Fallback de livraison : ne dépend ni de WebGL ni de Three.js.
// Ajouts : cibles de quête (docs/18), repère « ! » ; village étendu (public/render/village-map.js) :
// décor de la carte, hall et atelier de maintenance, habitants, caméra qui suit le joueur.
import { PLACE_TUNICS, RESIDENTS } from './scene-model.js';
import { BUILDINGS, MAP_ROWS, TILES, tilesOf } from './village-map.js';

const W = 800, H = 520, TW = 36, TH = 18;    // demi-largeur et demi-hauteur d'une case losange
const GRASS = ['#63865a', '#577b50'], EDGE = '#415d40';
const PROP = {
  k: ['#4a4f55', 0.35, 0.22], x: ['#9b7447', 0.6, 0.5], f: ['#7d7a72', 0.7, 0.55], p: ['#d9c49b', 0.15, 1.0],
  P: ['#6b4a2e', 0.12, 1.25], w: ['#9a968c', 0.7, 0.45], o: ['#6b4a2e', 0.6, 0.5], l: ['#6b4a2e', 0.12, 1.25],
  b: ['#6b4a2e', 0.75, 0.3], m: ['#6b4a2e', 0.85, 0.5], s: ['#6b4a2e', 0.6, 0.48], g: ['#7d7a72', 0.5, 1.5], F: ['#6b4a2e', 0.9, 0.85]
};

export function createRenderer2D(canvas) {
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('Canvas 2D indisponible');
  canvas.width = W; canvas.height = H;
  ctx.imageSmoothingEnabled = false;
  let ox = 0, oy = 0;                         // décalage caméra (pixels)
  const iso = (x, y, z = 0) => [ox + (x - y) * TW, oy + (x + y) * TH - z * TW];
  const visible = (x, y) => { const [a, b] = iso(x, y); return a > -TW * 3 && a < W + TW * 3 && b > -TH * 6 && b < H + TH * 8; };

  // Caméra : le joueur au centre, bornée pour ne pas montrer plus d'une case de vide hors carte.
  function follow(frame) {
    const n = frame.size, px = frame.player.x, py = frame.player.y;
    if (n < 12) { ox = 400; oy = 82; return; }   // petite carte (ancienne API) : cadrage historique fixe
    const cx = Math.max(-(n - 1) * TW + W / 2 - TW, Math.min((n - 1) * TW - W / 2 + TW, (px - py) * TW));
    const cy = Math.max(-120 + H / 2, Math.min((n - 1) * 2 * TH + 3 * TH - H / 2, (px + py) * TH - 20));
    ox = W / 2 - cx; oy = H / 2 - cy;
  }
  function diamond(x, y, fill, stroke) {
    const [a, b] = iso(x, y);
    ctx.beginPath(); ctx.moveTo(a, b - TH); ctx.lineTo(a + TW, b); ctx.lineTo(a, b + TH); ctx.lineTo(a - TW, b); ctx.closePath();
    ctx.fillStyle = fill; ctx.fill(); if (stroke) { ctx.strokeStyle = stroke; ctx.stroke(); }
  }
  function poly(points, fill) {
    ctx.beginPath(); points.forEach(([a, b], i) => (i ? ctx.lineTo(a, b) : ctx.moveTo(a, b))); ctx.closePath();
    ctx.fillStyle = fill; ctx.fill();
  }
  // Prisme isométrique sur l'emprise [x0,x1]×[y0,y1] (bords de case), hauteur h (en demi-cases).
  function prism(x0, y0, x1, y1, h, top, left, right) {
    const P = (x, y, z) => iso(x, y, z);
    poly([P(x0, y1, 0), P(x1, y1, 0), P(x1, y1, h), P(x0, y1, h)], left);     // face sud (+y)
    poly([P(x1, y0, 0), P(x1, y1, 0), P(x1, y1, h), P(x1, y0, h)], right);    // face est (+x)
    poly([P(x0, y0, h), P(x1, y0, h), P(x1, y1, h), P(x0, y1, h)], top);
  }
  function text(label, a, b, color = '#f7e4b8', font = '14px system-ui') {
    ctx.font = font; ctx.textAlign = 'center';
    const w = ctx.measureText(label).width + 10;
    ctx.fillStyle = 'rgba(23,35,43,0.72)'; ctx.fillRect(Math.round(a - w / 2), b - 14, Math.round(w), 19);
    ctx.fillStyle = color; ctx.fillText(label, a, b);
  }
  function character(x, y, color, label, { hat = false } = {}) {
    const [a, b] = iso(x, y);
    ctx.fillStyle = '#293934'; ctx.fillRect(a - 12, b - 3, 24, 6);
    ctx.fillStyle = color; ctx.fillRect(a - 9, b - 35, 18, 29);
    ctx.fillStyle = '#e9c39a'; ctx.fillRect(a - 7, b - 48, 14, 14);
    if (hat) mayorHat(a, b - 47);
    ctx.fillStyle = '#f7e4b8'; ctx.font = '14px system-ui'; ctx.textAlign = 'center'; ctx.fillText(label, a, b - (hat ? 66 : 55));
  }
  // Chapeau du maire (« Le chapeau du maire ») : feutre prune, bande dorée, plume ; (a, b) = milieu du bord.
  function mayorHat(a, b) {
    ctx.fillStyle = '#4d1f29'; ctx.fillRect(a - 12, b - 3, 24, 4);               // bord
    ctx.fillStyle = '#6b2e3a'; ctx.fillRect(a - 7, b - 12, 14, 9);               // calotte
    ctx.fillStyle = '#d8ae65'; ctx.fillRect(a - 7, b - 6, 14, 3);                // bande
    ctx.fillStyle = '#f2e4c9'; ctx.fillRect(a + 5, b - 17, 3, 9);                // plume
  }
  // Golem : bloc de pierre, œil rouge (en panne, penché) ou vert (réparé pour ce joueur, droit).
  function golem(x, y, label, repaired) {
    const [a, b] = iso(x, y), lean = repaired ? 0 : 5;
    ctx.fillStyle = '#293934'; ctx.fillRect(a - 15, b - 3, 30, 6);
    ctx.fillStyle = '#7d7a72'; ctx.fillRect(a - 13 + lean / 2, b - 34, 26, 30);
    ctx.fillStyle = '#9a968c'; ctx.fillRect(a - 9 + lean, b - 50, 18, 16);
    ctx.fillStyle = repaired ? '#7dff8a' : '#ff5a4a'; ctx.fillRect(a - 3 + lean, b - 45, 6, 5);
    ctx.fillStyle = '#f7e4b8'; ctx.font = '14px system-ui'; ctx.textAlign = 'center';
    ctx.fillText(repaired ? label + ' (réparé)' : label, a, b - 72);
  }
  function marker(x, y, kind) {
    const [a, b] = iso(x, y);
    ctx.fillStyle = '#ffd34d'; ctx.font = 'bold 20px system-ui'; ctx.textAlign = 'center'; ctx.fillText('!', a, b - (kind === 'golem' || kind === 'tree' ? 88 : 72));
  }
  // Arbre cible de quête : arbre du décor, chapeau dans les branches basses tant que CE joueur ne l'a pas pris.
  function questTree(p) {
    tree(p.x, p.y);
    const [a, b] = iso(p.x, p.y);
    if (!p.done) mayorHat(a + 9, b - 24);
    ctx.fillStyle = '#f7e4b8'; ctx.font = '14px system-ui'; ctx.textAlign = 'center';
    ctx.fillText(p.done ? p.label : p.label + ' (chapeau)', a, b - 72);
  }
  // Pont de la mare (« Le pont qui grince ») : la cible est son pied sud, l'ouvrage part vers le nord
  // au-dessus de l'eau. Planche claire soulevée tant que CE joueur n'a pas resserré les fixations.
  function questBridge(p) {
    const x0 = p.x - 0.36, x1 = p.x + 0.36, y0 = p.y - 3.55, y1 = p.y + 0.1, h = 0.2;
    prism(x0, y0, x1, y1, h, '#a8784f', '#85593a', '#6e4529');
    ctx.strokeStyle = '#3b2717'; ctx.lineWidth = 1;
    for (let y = y0 + 0.28; y < y1; y += 0.28) {
      const [a, b] = iso(x0, y, h), [c, d] = iso(x1, y, h);
      ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke();
    }
    const mid = p.y - 1.72, lift = p.done ? 0 : 0.3;
    poly([iso(x0 + 0.02, mid - 0.12, h + 0.01), iso(x1 - 0.02, mid - 0.12, h + 0.01), iso(x1 - 0.02, mid + 0.12, h + 0.01 + lift), iso(x0 + 0.02, mid + 0.12, h + 0.01 + lift)], '#b8885c');
    for (const x of [x0, x1]) {
      for (let k = 0; k < 5; k++) { const [a, b] = iso(x, y0 + 0.1 + k * (y1 - y0 - 0.2) / 4, h); ctx.fillStyle = '#6e4529'; ctx.fillRect(a - 2, b - 16, 4, 16); }
      const [a, b] = iso(x, y0 + 0.1, h + 0.45), [c, d] = iso(x, y1 - 0.1, h + 0.45);
      ctx.strokeStyle = '#8a5c38'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke();
    }
    const [a, b] = iso(p.x, p.y);
    ctx.fillStyle = '#f7e4b8'; ctx.font = '14px system-ui'; ctx.textAlign = 'center';
    ctx.fillText(p.done ? p.label : p.label + ' (grince)', a, b - 40);
  }
  // Dépôt de bois : pile de planches et caisse de fixations.
  function woodpile(p) {
    prism(p.x - 0.4, p.y - 0.2, p.x + 0.1, p.y + 0.38, 0.5, '#b07f54', '#9e6e44', '#85593a');
    prism(p.x + 0.08, p.y - 0.42, p.x + 0.4, p.y - 0.1, 0.45, '#9b7447', shade('#9b7447', 0.8), shade('#9b7447', 0.65));
    const [a, b] = iso(p.x, p.y);
    ctx.fillStyle = '#f7e4b8'; ctx.font = '14px system-ui'; ctx.textAlign = 'center';
    ctx.fillText(p.label, a, b - 44);
  }
  function tree(x, y) {
    const [a, b] = iso(x, y), dark = (x * 7 + y * 3) % 3 === 0;
    ctx.fillStyle = '#6b4a2e'; ctx.fillRect(a - 3, b - 14, 6, 14);
    poly([[a, b - 62], [a + 18, b - 12], [a - 18, b - 12]], dark ? '#355c31' : '#3f6b3a');
    poly([[a, b - 62], [a + 18, b - 12], [a, b - 12]], dark ? '#2c4e29' : '#36603a');
  }
  // Roue dentée (enseigne de l'atelier), en blocs.
  function gear(a, b, r) {
    ctx.fillStyle = '#d8ae65';
    for (let i = 0; i < 8; i++) { const t = i * Math.PI / 4; ctx.fillRect(Math.round(a + Math.cos(t) * (r + 2) - 3), Math.round(b + Math.sin(t) * (r + 2) - 3), 6, 6); }
    ctx.beginPath(); ctx.arc(a, b, r, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#4a4f55'; ctx.beginPath(); ctx.arc(a, b, r / 3, 0, Math.PI * 2); ctx.fill();
  }
  function prop(t) {
    if (t.c === 'T') return tree(t.x, t.y);
    if (t.c === 'F') {   // palissade : trois pieux et une traverse
      const [a, b] = iso(t.x, t.y);
      // La palissade longe l'axe x : +dx pixels à droite = +dx/2 pixels vers le bas.
      poly([[a - 30, b - 37], [a + 30, b - 7], [a + 30, b - 3], [a - 30, b - 33]], '#523e29');
      for (const dx of [-24, 0, 24]) { ctx.fillStyle = '#6b4a2e'; ctx.fillRect(a + dx - 3, b + dx / 2 - 30, 6, 30); }
      return;
    }
    const spec = PROP[t.c]; if (!spec) return;
    const [color, w, h] = spec, half = w / 2;
    prism(t.x - half, t.y - half, t.x + half, t.y + half, h * 0.7, color, shade(color, 0.8), shade(color, 0.65));
    const [a, b] = iso(t.x, t.y);
    if (t.c === 'f') { ctx.fillStyle = '#ff9a3c'; ctx.fillRect(a - 8, b - 26, 16, 5); }
    if (t.c === 'p') { ctx.fillStyle = '#d33a2c'; ctx.fillRect(a + 10, b - 6, 7, 5); }
    if (t.c === 'o') { ctx.fillStyle = '#9fb8ff'; ctx.fillRect(a + 2, b - 30, 8, 8); }
    if (t.c === 'l') { ctx.fillStyle = '#d8ae65'; ctx.fillRect(a - 5, b - 44, 10, 9); }
    if (t.c === 's') { ctx.fillStyle = '#5fa04a'; ctx.fillRect(a + 4, b - 26, 6, 4); }
    if (t.c === 'm') { for (let i = 0; i < 4; i++) { ctx.fillStyle = i % 2 ? '#e8d9b5' : '#a4473a'; ctx.fillRect(a - 26 + i * 13, b - 44, 13, 7); } }
    if (t.c === 'w') { ctx.fillStyle = '#8e3b2e'; poly([[a, b - 50], [a + 20, b - 32], [a - 20, b - 32]], '#8e3b2e'); }
  }
  // Hall de la guilde (hors carte, au nord) et atelier de maintenance (emprise solide).
  function hall() {
    prism(2.4, -2.25, 5.6, -1.15, 1.45, '#8e3b2e', '#d9c49b', '#bfa983');
    const [a, b] = iso(4, -1.15);
    ctx.fillStyle = '#3a2a1e'; ctx.fillRect(a - 8, b - 30, 16, 26);
    ctx.fillStyle = '#b47745'; ctx.fillRect(a - 34, b - 46, 12, 20); ctx.fillRect(a + 22, b - 46, 12, 20);
    const [c, d] = iso(4, -1.7, 2.2); text('Hall de la guilde', c, d);
  }
  function workshop(bd) {
    const { x, y, w, h } = bd.footprint;
    const x0 = x - 0.45, y0 = y - 0.45, x1 = x + w - 0.55, y1 = y + h - 0.55;
    prism(x0, y0, x1, y1, 1.4, '#5a5f66', '#cdb68a', '#b39e76');
    const [a, b] = iso(bd.door.x, y1);
    ctx.fillStyle = '#3a2a1e'; ctx.fillRect(a - 9, b - 32, 18, 30);
    ctx.fillStyle = '#f5cf79'; ctx.fillRect(a - 30, b - 34, 10, 9); ctx.fillRect(a + 20, b - 34, 10, 9);
    ctx.fillStyle = '#4a4f55'; ctx.fillRect(a - 1, b - 58, 3, 14);
    gear(a, b - 66, 9);
    const [c, d] = iso(x + (w - 1) / 2, y + (h - 1) / 2, 2.6); text(bd.name, c, d);
  }

  const scenery = tilesOf(Object.keys(TILES).filter(c => TILES[c].solid && c !== 'A' && c !== 'W').join(''));
  return {
    kind: '2d',
    canvas,
    render(frame) {
      ctx.fillStyle = '#273f42'; ctx.fillRect(0, 0, W, H);
      follow(frame);
      const n = frame.size, inMap = t => t.x < n && t.y < n;
      for (let x = 0; x < n; x++) for (let y = 0; y < n; y++) {
        if (!visible(x, y)) continue;
        const t = MAP_ROWS[y]?.[x] ?? '.';
        diamond(x, y, t === 'W' ? '#3f7f9a' : t === '=' ? '#b99c66' : GRASS[(x + y) % 2], t === 'W' ? '#356a80' : EDGE);
      }
      hall();
      // Ordonnancement par profondeur au pied (x + y) : décor, bâtiments et personnages ensemble.
      const places = frame.places || [];
      const items = [
        ...(n >= 12 ? scenery.filter(inMap).filter(t => visible(t.x, t.y)).map(t => ({ d: t.x + t.y, draw: () => prop(t) })) : []),
        ...(n >= 12 ? BUILDINGS.filter(b => b.footprint).map(b => ({ d: b.footprint.x + b.footprint.w + b.footprint.y + b.footprint.h - 2, draw: () => workshop(b) })) : []),
        { d: frame.npc.x + frame.npc.y, draw: () => character(frame.npc.x, frame.npc.y, '#b47745', frame.npc.label) },
        { d: frame.player.x + frame.player.y + 0.1, draw: () => character(frame.player.x, frame.player.y, '#527bc0', frame.player.label) },
        ...RESIDENTS.filter(inMap).map(r => ({ d: r.x + r.y, draw: () => character(r.x, r.y, r.tunic[0], r.label) })),
        ...places.map(p => ({ d: p.x + p.y, draw: () => (p.kind === 'golem' ? golem(p.x, p.y, p.label, p.repaired)
          : p.kind === 'tree' ? questTree(p)
          : p.kind === 'bridge' ? questBridge(p)
          : p.kind === 'woodpile' ? woodpile(p)
          : character(p.x, p.y, PLACE_TUNICS[p.id]?.[0] || '#8a6a4a', p.label, { hat: p.done === true && p.id === 'maire' })) }))
      ];
      items.sort((a, b) => a.d - b.d).forEach(i => i.draw());
      for (const p of places) if (p.marker) marker(p.x, p.y, p.kind);
    },
    resize() {},
    destroy() { ctx.clearRect(0, 0, W, H); }
  };
}

function shade(hex, k) {
  const v = parseInt(hex.slice(1), 16);
  const c = [v >> 16, (v >> 8) & 255, v & 255].map(x => Math.round(x * k));
  return '#' + c.map(x => x.toString(16).padStart(2, '0')).join('');
}
