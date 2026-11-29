// Environnement DA V2 (kit de décor, bâtiments) : captures réelles en jeu et mesures avant/après.
// Usage : E2E_URL=http://127.0.0.1:8123 node tests/e2e/environnement.mjs <dossier-de-sortie> <libellé>
//
// Comparaison reproductible : on lance ce même script contre deux serveurs volatils locaux, l'un servant
// main (avant), l'autre la branche (après). Mêmes conditions : même Chrome headless, mêmes fenêtres
// (1366×768, 1920×1080), même trajet au clavier depuis l'apparition, mêmes points de vue, même caméra
// (elle suit le joueur), même lumière. Mesures : octets et durée de téléchargement des GLB (Resource
// Timing), délai jusqu'à l'état final des modèles, appels de dessin, triangles, textures et géométries
// résidentes, temps CPU de rendu (médiane sur des déplacements), tas JS. Aucune requête hors origine ;
// aucune erreur JS. Résultats : <dossier>/mesures-<libellé>.json.
// Repli : E2E_REFUSE_DECOR=1 refuse tous les GLB de décor (KIT_*, BLD_*) : chaque famille doit passer à
// « failed » et le village garder ses primitives provisoires, sans erreur JS (libellé conseillé : repli).
import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { RESIDENTS, isSolid, shortestPath } from '../../public/render/village-map.js';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const out = process.argv[2] || 'artifacts/e2e/environnement';
const tag = process.argv[3] || 'apres';
mkdirSync(out, { recursive: true });
const world = await (await fetch(base + '/api/world')).json();
const blocked = new Set([world.npc, ...world.places, ...RESIDENTS].map(p => p.x + ',' + p.y));
const KEY = { '1,0': 'ArrowRight', '-1,0': 'ArrowLeft', '0,1': 'ArrowDown', '0,-1': 'ArrowUp' };
// Points de vue fixes couvrant les lieux du village (cases libres, joueur au centre de la caméra).
export const VIEWS = [
  { name: 'arrivee-hall', at: { x: 2, y: 2 } },
  { name: 'hall-maitre', at: { x: 5, y: 3 } },
  { name: 'atelier-forge', at: { x: 13, y: 7 } },
  { name: 'place-du-tournoi', at: { x: 11, y: 9 } },
  { name: 'puits-ouest', at: { x: 2, y: 8 } },
  { name: 'marche-depot', at: { x: 15, y: 12 } },
  { name: 'mare-pont', at: { x: 5, y: 15 } },
  { name: 'porte-sud', at: { x: 11, y: 17 } }
];

async function walk(page, from, to) {
  const path = shortestPath(from, q => q.x === to.x && q.y === to.y, blocked);
  assert.ok(path, 'chemin introuvable vers ' + JSON.stringify(to));
  let cur = from;
  for (const step of path) { await page.keyboard.press(KEY[(step.x - cur.x) + ',' + (step.y - cur.y)]); cur = step; }
  return cur;
}

async function run(viewport) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-precise-memory-info'] });
  const errors = [], foreign = [];
  try {
    const context = await browser.newContext({ viewport });
    const refuse = process.env.E2E_REFUSE_DECOR === '1';
    if (refuse) await context.route(u => /\/models\/(KIT|BLD)_\w+\.glb$/.test(u.pathname), r => r.abort());
    const page = await context.newPage();
    const origin = new URL(base).origin;
    page.on('pageerror', e => errors.push(String(e)));
    page.on('request', r => { const u = r.url(); if (!u.startsWith(origin) && !u.startsWith('blob:' + origin + '/') && !u.startsWith('data:')) foreign.push(u); });
    await page.goto(base + '/?renderer=3d');
    await page.waitForFunction(() => document.body.dataset.renderer === '3d');
    await page.fill('#name', 'Village ' + tag);
    const t0 = Date.now();
    await page.click('#join button');
    await page.locator('#play').waitFor({ state: 'visible' });
    await page.waitForFunction(() => window.__guildopsRender?.stats);
    // État final : aucun modèle « pending » (personnages, chapeau, pont, et kits de décor s'ils existent).
    await page.waitForFunction(() => {
      const s = window.__guildopsRender.stats();
      const pending = v => v === 'pending';
      return !pending(s.models) && !Object.values(s.figurines || {}).some(pending) && !pending(s.bridge) && !pending(s.hat)
        && !Object.values(s.decor || {}).some(pending);
    }, null, { timeout: 60000 });
    const settledMs = Date.now() - t0;
    const first = await page.evaluate(() => window.__guildopsRender.stats());
    for (const [kit, state] of Object.entries(first.decor || {})) assert.equal(state, refuse ? 'failed' : 'loaded', 'famille de décor ' + kit);
    const glb = await page.evaluate(() => performance.getEntriesByType('resource').filter(e => e.name.endsWith('.glb'))
      .map(e => ({ file: new URL(e.name).pathname, bytes: e.encodedBodySize, ms: Math.round(e.responseEnd - e.startTime) })));
    let pos = { ...world.spawn };
    const shots = [], renderMs = [], frameMs = [];
    for (const s of VIEWS) {
      pos = await walk(page, pos, s.at);
      const [go, back] = [['ArrowLeft', 'ArrowRight', -1, 0], ['ArrowRight', 'ArrowLeft', 1, 0], ['ArrowUp', 'ArrowDown', 0, -1], ['ArrowDown', 'ArrowUp', 0, 1]]
        .find(([, , dx, dy]) => !isSolid(pos.x + dx, pos.y + dy) && !blocked.has((pos.x + dx) + ',' + (pos.y + dy)));
      for (let i = 0; i < 6; i++) {
        const before = await page.evaluate(() => window.__guildopsRender.stats().renders);
        await page.keyboard.press(i % 2 ? back : go);
        await page.waitForFunction(n => window.__guildopsRender.stats().renders > n, before);
        // Temps de frame complet : soumission CPU (lastRenderMs) + achèvement du rendu (lecture d'un pixel sur le
        // même contexte WebGL2, rendu logiciel SwiftShader : c'est là que se paie le nombre de triangles).
        const ms = await page.evaluate(() => {
          const gl = [...document.querySelectorAll('canvas')].map(c => c.getContext('webgl2')).find(Boolean);
          if (!gl) throw new Error('contexte WebGL2 introuvable');
          // readPixels (1 px) attend la fin du rendu dans le processus GPU (gl.finish n'attend pas sous Chrome).
          const px = new Uint8Array(4), t = performance.now();
          gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
          const fin = performance.now() - t;
          return { cpu: window.__guildopsRender.stats().lastRenderMs, fin };
        });
        renderMs.push(ms.cpu); frameMs.push(ms.cpu + ms.fin);
      }
      await page.waitForTimeout(300);
      const file = `${viewport.width}x${viewport.height}-${tag}-${s.name}.png`;
      await page.screenshot({ path: `${out}/${file}` });
      const st = await page.evaluate(() => window.__guildopsRender.stats());
      shots.push({ view: s.name, at: s.at, file, drawCalls: st.calls, triangles: st.triangles });
    }
    const stats = await page.evaluate(() => window.__guildopsRender.stats());
    const heap = await page.evaluate(() => performance.memory ? { usedJSHeapMiB: +(performance.memory.usedJSHeapSize / 1048576).toFixed(1) } : null);
    assert.deepEqual(errors, [], 'erreurs JS');
    assert.deepEqual(foreign, [], 'aucune requête hors origine');
    const sorted = [...renderMs].sort((a, b) => a - b);
    const fsorted = [...frameMs].sort((a, b) => a - b);
    return { tag, viewport: viewport.width + 'x' + viewport.height, settledMs, glb, glbBytes: glb.reduce((a, g) => a + g.bytes, 0),
      models: first.models, decor: stats.decor || null, drawCalls: stats.calls, triangles: stats.triangles, textures: stats.textures, geometries: stats.geometries,
      textureMiB: stats.textureMiB ?? null, heap, renderMs: { median: +sorted[sorted.length >> 1].toFixed(2), p90: +sorted[Math.floor(sorted.length * 0.9)].toFixed(2), max: +sorted.at(-1).toFixed(2), n: sorted.length },
      frameMs: { median: +fsorted[fsorted.length >> 1].toFixed(2), p90: +fsorted[Math.floor(fsorted.length * 0.9)].toFixed(2), max: +fsorted.at(-1).toFixed(2), n: fsorted.length }, shots };
  } finally { await browser.close(); }
}

const results = [];
for (const viewport of [{ width: 1366, height: 768 }, { width: 1920, height: 1080 }]) {
  const r = await run(viewport);
  results.push(r);
  console.log(`${r.viewport} ${tag} modèles prêts ${r.settledMs} ms · GLB ${(r.glbBytes / 1048576).toFixed(2)} Mio · appels ${r.drawCalls} · triangles ${r.triangles} · textures ${r.textures} · géométries ${r.geometries} · rendu CPU médian ${r.renderMs.median} ms · frame complète médiane ${r.frameMs.median} ms (p90 ${r.frameMs.p90})`);
}
writeFileSync(`${out}/mesures-${tag}.json`, JSON.stringify({ base, date: new Date().toISOString(), results }, null, 2));
console.log('PASS: captures et mesures dans ' + out);
