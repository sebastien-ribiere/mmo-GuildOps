// Sélection du renderer et bascule de secours vers le 2D.
// Interface commune d'un renderer : { kind, canvas, render(frame), resize(), destroy() }.
// Un canvas ne reçoit jamais deux types de contexte : on remplace le canvas à chaque bascule.
import { createRenderer2D } from './renderer-2d.js';

function freshCanvas(old) {
  const canvas = document.createElement('canvas');
  for (const attr of ['id', 'width', 'height', 'aria-label']) if (old.hasAttribute(attr)) canvas.setAttribute(attr, old.getAttribute(attr));
  old.replaceWith(canvas);
  return canvas;
}

// Contrôleur stable pour app.js : le renderer sous-jacent peut changer sans que le jeu le sache.
export async function mountRenderer({ canvas, preference, note, loadRenderer3D = () => import('./renderer-3d.js') }) {
  let current = null, lastFrame = null, surface = canvas;
  const swap = () => (surface = freshCanvas(surface));
  const announce = (kind, reason) => {
    document.body.dataset.renderer = kind;
    note.hidden = !reason;
    note.textContent = reason ? 'Affichage 2D de secours — rendu 3D indisponible (' + reason + '). Le jeu reste entièrement utilisable.' : '';
  };
  const use2D = reason => {
    if (current) { try { current.destroy(); } catch {} }
    current = createRenderer2D(swap());
    announce('2d', reason);
    if (reason) console.warn('[GuildOps] Bascule vers le rendu 2D :', reason);
    if (lastFrame) current.render(lastFrame);
  };

  if (preference === '2d') use2D(null);
  else {
    try {
      const { createRenderer3D } = await loadRenderer3D();
      current = createRenderer3D(swap(), {
        onContextLost: () => use2D('contexte WebGL perdu')
      });
      announce('3d', null);
    } catch (error) {
      use2D(/webgl/i.test(error?.message) ? 'WebGL non disponible' : 'module 3D non chargé');
    }
  }
  return {
    get kind() { return current.kind; },
    render(frame) {
      lastFrame = frame;
      try { current.render(frame); }
      catch (error) { if (current.kind !== '3d') throw error; use2D('erreur du rendu 3D'); }
    },
    stats: () => current.stats?.() ?? null
  };
}
