// Renderer 2D Canvas : dessin d'origine du prototype M1b, extrait sans changement visuel.
// Fallback de livraison : ne dépend ni de WebGL ni de Three.js.
// Ajout : habitants décoratifs hors plateau (RESIDENTS), dessinés comme les autres personnages.
// Ajout docs/18 : cibles de quête (Gérard, golem), repère « ! » sur la cible de l'étape courante.
import { PLACE_TUNICS, RESIDENTS } from './scene-model.js';
export function createRenderer2D(canvas) {
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('Canvas 2D indisponible');
  canvas.width = 800; canvas.height = 520;
  const iso = (x, y) => [400 + (x - y) * 36, 82 + (x + y) * 18];
  function tile(x, y) {
    const [a, b] = iso(x, y);
    ctx.beginPath(); ctx.moveTo(a, b - 18); ctx.lineTo(a + 36, b); ctx.lineTo(a, b + 18); ctx.lineTo(a - 36, b); ctx.closePath();
    ctx.fillStyle = (x + y) % 2 ? '#577b50' : '#63865a'; ctx.fill(); ctx.strokeStyle = '#415d40'; ctx.stroke();
  }
  function character(x, y, color, label) {
    const [a, b] = iso(x, y);
    ctx.fillStyle = '#293934'; ctx.fillRect(a - 12, b - 3, 24, 6);
    ctx.fillStyle = color; ctx.fillRect(a - 9, b - 35, 18, 29);
    ctx.fillStyle = '#e9c39a'; ctx.fillRect(a - 7, b - 48, 14, 14);
    ctx.fillStyle = '#f7e4b8'; ctx.font = '14px system-ui'; ctx.textAlign = 'center'; ctx.fillText(label, a, b - 55);
  }
  // Golem : bloc de pierre, œil rouge (en panne, penché) ou vert (réparé pour ce joueur, droit).
  function golem(x, y, label, repaired) {
    const [a, b] = iso(x, y), lean = repaired ? 0 : 5;
    ctx.fillStyle = '#293934'; ctx.fillRect(a - 15, b - 3, 30, 6);
    ctx.fillStyle = '#7d7a72'; ctx.fillRect(a - 13 + lean / 2, b - 34, 26, 30);
    ctx.fillStyle = '#9a968c'; ctx.fillRect(a - 9 + lean, b - 50, 18, 16);
    ctx.fillStyle = repaired ? '#7dff8a' : '#ff5a4a'; ctx.fillRect(a - 3 + lean, b - 45, 6, 5);
    ctx.fillStyle = '#f7e4b8'; ctx.font = '14px system-ui'; ctx.textAlign = 'center';
    ctx.fillText(repaired ? label + ' (réparé)' : label, a, b - 72);   // au-dessus de l'étiquette d'un voisin
  }
  function marker(x, y, kind) {
    const [a, b] = iso(x, y);
    ctx.fillStyle = '#ffd34d'; ctx.font = 'bold 20px system-ui'; ctx.textAlign = 'center'; ctx.fillText('!', a, b - (kind === 'golem' ? 88 : 72));
  }
  return {
    kind: '2d',
    canvas,
    render(frame) {
      ctx.clearRect(0, 0, 800, 520);
      for (let x = 0; x < frame.size; x++) for (let y = 0; y < frame.size; y++) tile(x, y);
      const places = frame.places || [];
      const actors = [{ ...frame.npc, color: '#b47745' }, { ...frame.player, color: '#527bc0' },
        ...RESIDENTS.map(r => ({ x: r.x, y: r.y, label: r.label, color: r.tunic[0] })),
        ...places.map(p => ({ ...p, color: PLACE_TUNICS[p.id]?.[0] || '#8a6a4a' }))];
      actors.sort((a, b) => a.x + a.y - b.x - b.y).forEach(a =>
        a.kind === 'golem' ? golem(a.x, a.y, a.label, a.repaired) : character(a.x, a.y, a.color, a.label));
      for (const p of places) if (p.marker) marker(p.x, p.y, p.kind);
    },
    resize() {},
    destroy() { ctx.clearRect(0, 0, 800, 520); }
  };
}
