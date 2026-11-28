// Qualification du renderer 3D et de sa bascule 2D, dans un vrai navigateur.
// Usage : E2E_URL=http://127.0.0.1:8080 node tests/e2e/renderer-fallback.mjs
// Scénarios : 3D nominal + resize, WebGL refusé (script), WebGL désactivé (navigateur),
// module Three.js injoignable, perte de contexte en cours de partie. Dans chaque cas de
// bascule, le parcours de quête doit rester complet. Mesures et captures : artifacts/e2e/renderer/.
import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const out = 'artifacts/e2e/renderer';
mkdirSync(out, { recursive: true });
const viewport = { width: 1366, height: 768 };
const report = { date: new Date().toISOString(), base, viewport, scenarios: {} };
const toNpc = ['ArrowRight', 'ArrowRight', 'ArrowDown', 'ArrowDown', 'ArrowDown'];

async function session(name, { args = [], init, route } = {}, fn) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true, args });
  const errors = [];
  try {
    const context = await browser.newContext({ viewport });
    if (init) await context.addInitScript(init);
    if (route) await context.route(...route);
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(String(e)));
    report.scenarios[name] = await fn(page) ?? {};
    assert.deepEqual(errors, [], name + ' : erreurs JS non interceptées');
    console.log('ok  ' + name);
  } finally { await browser.close(); }
}
const kind = page => page.evaluate(() => document.body.dataset.renderer);
const note = page => page.evaluate(() => { const n = document.getElementById('renderer-note'); return n.hidden ? '' : n.textContent; });
async function join(page, query = '') {
  const t0 = Date.now();
  await page.goto(base + '/' + query);
  await page.waitForFunction(() => document.body.dataset.renderer);
  const mountMs = Date.now() - t0;
  await page.fill('#name', 'Rendu ' + Date.now());
  await page.click('#join button');
  await page.locator('#play').waitFor({ state: 'visible' });
  return mountMs;
}
async function quest(page) {
  for (const k of toNpc) await page.keyboard.press(k);
  await page.waitForFunction(() => !document.getElementById('accept').disabled);
  await page.click('#accept');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Parle au maître de guilde');
  await page.click('#talk');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Quête terminée');
  assert.equal(await page.locator('#inventory').innerText(), 'badge-guilde × 1');
}
// Le canvas affiché doit contenir autre chose que la couleur de fond (sinon : écran vide).
// 2D : pixels opaques lus directement ; 3D : le tampon WebGL n'est pas relisible, on mesure la capture.
async function painted(page) {
  if (await kind(page) === '2d') return page.evaluate(() => {
    const c = document.getElementById('world'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i]) n++;
    return n > c.width * c.height * 0.2;
  });
  return (await page.locator('#world').screenshot()).length > 20000;
}

await session('3d-nominal', {}, async page => {
  const foreign = [], bytes = {};
  // blob: de même origine = textures embarquées des GLB décodées en mémoire, pas un appel réseau.
  const origin = new URL(base).origin;
  page.on('request', r => { const u = r.url(); if (!u.startsWith(origin) && !u.startsWith('blob:' + origin + '/')) foreign.push(u); });
  page.on('response', async r => { try { bytes[new URL(r.url()).pathname] = (await r.body()).length; } catch {} });
  const mountMs = await join(page);
  assert.deepEqual(foreign, [], 'aucune requête hors origine (pas de CDN)');
  assert.equal(await kind(page), '3d');
  assert.equal(await note(page), '');
  assert.ok(await painted(page), 'scène 3D non vide');
  await page.waitForFunction(() => window.__guildopsRender.stats().models !== 'pending');
  assert.equal(await page.evaluate(() => window.__guildopsRender.stats().models), 'loaded', 'modèles GLB chargés');
  await page.screenshot({ path: out + '/3d-1366x768-arrivee.png' });
  const gpu = await page.evaluate(() => {
    const gl = document.createElement('canvas').getContext('webgl2');
    const ext = gl?.getExtension('WEBGL_debug_renderer_info');
    return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : 'inconnu';
  });
  const samples = [];
  for (const k of [...toNpc, 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']) {
    await page.keyboard.press(k);
    samples.push(await page.evaluate(() => window.__guildopsRender.stats().lastRenderMs));
  }
  await page.waitForFunction(() => !document.getElementById('accept').disabled);
  await page.screenshot({ path: out + '/3d-1366x768-pres-du-pnj.png' });
  const stats = await page.evaluate(() => window.__guildopsRender.stats());
  // Resize : le tampon de dessin suit la largeur affichée (DPR plafonné), sans bascule.
  const sizes = [];
  for (const width of [1366, 900, 600]) {
    await page.setViewportSize({ width, height: 768 });
    await page.waitForFunction(() => { const c = document.getElementById('world'); return Math.abs(c.width - Math.round(c.clientWidth * window.devicePixelRatio)) <= 1; });
    sizes.push(await page.evaluate(() => { const c = document.getElementById('world'); return { css: c.clientWidth, buffer: c.width + '×' + c.height }; }));
  }
  await page.screenshot({ path: out + '/3d-600-etroit.png', fullPage: true });
  assert.equal(await kind(page), '3d');
  await page.setViewportSize(viewport);
  await page.click('#accept');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Parle au maître de guilde');
  await page.click('#talk');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Quête terminée');
  await page.screenshot({ path: out + '/3d-1366x768-quete-terminee.png' });
  const sorted = [...samples].sort((a, b) => a - b);
  const totalKiB = Math.round(Object.values(bytes).reduce((x, y) => x + y, 0) / 1024);
  return { gpu, mountMs, downloadedKiB: { total: totalKiB, three: Math.round(((bytes['/vendor/three/three.module.js'] || 0) + (bytes['/vendor/three/three.core.js'] || 0)) / 1024) }, renderMs: { median: sorted[sorted.length >> 1], max: sorted.at(-1), samples }, drawCalls: stats.calls, triangles: stats.triangles, dpr: stats.dpr, sizes };
});

await session('2d-explicite', {}, async page => {
  await join(page, '?renderer=2d');
  assert.equal(await kind(page), '2d');
  assert.equal(await note(page), '', 'choix explicite : pas de message de panne');
  await quest(page);
  await page.screenshot({ path: out + '/2d-1366x768-quete-terminee.png' });
});

const fallback = (name, options, reason) => session(name, options, async page => {
  await join(page);
  assert.equal(await kind(page), '2d');
  assert.match(await note(page), new RegExp(reason));
  assert.equal(await page.locator('#status').innerText(), 'Bienvenue au village !', 'pas de faux état métier');
  assert.ok(await painted(page), 'fallback 2D dessiné');
  await quest(page);
  await page.screenshot({ path: out + '/' + name + '.png' });
  return { note: await note(page) };
});

await fallback('fallback-webgl-refuse', {
  init: () => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, ...rest) { return /webgl/.test(type) ? null : original.call(this, type, ...rest); };
  }
}, 'WebGL non disponible');
await fallback('fallback-webgl-desactive-navigateur', { args: ['--disable-webgl', '--disable-3d-apis'] }, 'WebGL non disponible');
await fallback('fallback-module-three-injoignable', { route: ['**/vendor/three/**', r => r.abort()] }, 'module 3D non chargé');

// Modèles GLB injoignables : on reste en 3D avec les primitives, sans erreur JS, quête complète.
await session('3d-modeles-injoignables', { route: ['**/models/**', r => r.abort()] }, async page => {
  await join(page);
  assert.equal(await kind(page), '3d');
  await page.waitForFunction(() => window.__guildopsRender.stats().models !== 'pending');
  assert.equal(await page.evaluate(() => window.__guildopsRender.stats().models), 'failed');
  assert.equal(await note(page), '');
  assert.ok(await painted(page), 'scène 3D non vide');
  await quest(page);
  await page.screenshot({ path: out + '/3d-modeles-injoignables.png' });
});

await session('fallback-perte-contexte-en-jeu', {}, async page => {
  await join(page);
  assert.equal(await kind(page), '3d');
  await page.keyboard.press('ArrowRight');
  await page.evaluate(() => document.getElementById('world').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext());
  await page.waitForFunction(() => document.body.dataset.renderer === '2d');
  assert.match(await note(page), /contexte WebGL perdu/);
  assert.equal(await page.locator('canvas').count(), 1, 'un seul canvas après bascule');
  // La position logique est conservée : il reste 1 pas à droite et 3 vers le bas.
  for (const k of ['ArrowRight', 'ArrowDown', 'ArrowDown', 'ArrowDown']) await page.keyboard.press(k);
  await page.waitForFunction(() => !document.getElementById('accept').disabled);
  await page.screenshot({ path: out + '/fallback-perte-contexte-en-jeu.png' });
});

writeFileSync(out + '/mesures.json', JSON.stringify(report, null, 2));
console.log(JSON.stringify(report.scenarios['3d-nominal'], null, 2));
console.log('PASS: renderer 3D, resize et 4 scénarios de bascule 2D');
