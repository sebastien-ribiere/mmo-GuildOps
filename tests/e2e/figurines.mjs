// Figurines peintes (DA V2, docs/22 du dépôt formateur) : captures réelles en jeu et comparaison avant/après.
// Usage : E2E_URL=http://127.0.0.1:8080 node tests/e2e/figurines.mjs [dossier-de-sortie]
//
// Mêmes conditions pour « avant » et « après » : même serveur, même navigateur (Chrome headless), même
// fenêtre, même trajet au clavier, même caméra (elle suit le joueur), même lumière. La seule différence :
// « avant » refuse tous les GLB de figurines et les portraits (route abandonnée), le jeu garde alors la
// variante recolorée de l'aventurier, c'est-à-dire exactement le rendu de main ; cela prouve aussi le repli
// par personnage. La liste des figurines est lue dans le jeu (stats().figurines) : elle suit FIGURINES.
// Mesures : octets et durée de téléchargement des GLB (Resource Timing), délai jusqu'à l'état final des
// modèles, appels de dessin, triangles, textures/géométries résidentes, temps CPU de rendu (médiane sur
// des déplacements). Aucune requête hors origine ; aucune erreur JS. Résultats : <dossier>/mesures.json.
import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { RESIDENTS, isSolid, shortestPath } from '../../public/render/village-map.js';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const out = process.argv[2] || 'artifacts/e2e/figurines';
mkdirSync(out, { recursive: true });
const world = await (await fetch(base + '/api/world')).json();
const FIG_GLB = /\/models\/CH_(?!Adventurer\.glb$)\w+\.glb$/;   // toutes les figurines, pas l'aventurier
const GUILDMASTER = 'prudence-productowner';                          // maître de guilde (id de jeu : guildmaster)
const where = id => id === GUILDMASTER ? world.npc : world.places.find(p => p.id === id) || RESIDENTS.find(r => r.id === id);
const blocked = new Set([world.npc, ...world.places, ...RESIDENTS].map(p => p.x + ',' + p.y));
const KEY = { '1,0': 'ArrowRight', '-1,0': 'ArrowLeft', '0,1': 'ArrowDown', '0,-1': 'ArrowUp' };
// Points de vue : case voisine du personnage, derrière lui ou sur le côté par rapport à la caméra
// (qui regarde depuis le sud-est) pour que le joueur ne le masque pas ; l'atelier montre Gérard et
// Jean-Michel ensemble (le joueur n'est alors au contact d'aucun des deux).
// Les quatre premiers points de vue sont ceux de la première tranche (comparaison inchangée) ; les autres
// membres ont une case voisine choisie automatiquement (nord, puis est, ouest, sud), et deux vues de groupe
// montrent plusieurs figurines ensemble (place du tournoi, marché et dépôt).
const FIXED = [
  { name: 'gerard', target: 'gerard-dev', at: { x: 12, y: 5 } },
  { name: 'jean-michel', target: 'jean-michel-sre', at: { x: 15, y: 3 } },
  { name: 'atelier-gerard-jean-michel', target: null, at: { x: 13, y: 7 } },
  { name: 'merlinda', target: 'merlinda-qa', at: { x: 4, y: 12 } }
];
const GROUPS = [
  { name: 'groupe-place-du-tournoi', target: null, at: { x: 11, y: 9 } },
  { name: 'groupe-marche-depot', target: null, at: { x: 15, y: 12 } }
];
const free = (x, y) => x >= 0 && y >= 0 && x < world.size && y < world.size && !isSolid(x, y) && !blocked.has(x + ',' + y);
function spotsFor(figs) {
  const spots = FIXED.filter(s => !s.target || figs.includes(s.target));
  for (const id of figs) {
    if (spots.some(s => s.target === id)) continue;
    const p = where(id);
    const at = [[0, -1], [1, 0], [-1, 0], [0, 1]].map(([dx, dy]) => ({ x: p.x + dx, y: p.y + dy })).find(q => free(q.x, q.y));
    assert.ok(at, 'aucune case libre à côté de ' + id);
    spots.push({ name: id.split('-')[0], target: id, at });
  }
  return [...spots, ...GROUPS];
}

async function walk(page, from, to) {
  const path = shortestPath(from, q => q.x === to.x && q.y === to.y, blocked);
  assert.ok(path, 'chemin introuvable vers ' + JSON.stringify(to));
  let cur = from;
  for (const step of path) { await page.keyboard.press(KEY[(step.x - cur.x) + ',' + (step.y - cur.y)]); cur = step; }
  return cur;
}

async function run(mode, viewport) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const errors = [], foreign = [];
  try {
    const context = await browser.newContext({ viewport });
    // « avant » : ni figurines ni portraits, comme sur main (blasons à initiales).
    if (mode === 'avant') await context.route(u => FIG_GLB.test(u.pathname) || u.pathname.startsWith('/portraits/') || u.pathname === '/lore/portraits.js', r => r.abort());
    const page = await context.newPage();
    const origin = new URL(base).origin;
    page.on('pageerror', e => errors.push(String(e)));
    page.on('request', r => { const u = r.url(); if (!u.startsWith(origin) && !u.startsWith('blob:' + origin + '/') && !u.startsWith('data:')) foreign.push(u); });
    await page.goto(base + '/?renderer=3d');
    await page.waitForFunction(() => document.body.dataset.renderer === '3d');
    await page.fill('#name', 'Figurines ' + mode);
    const t0 = Date.now();
    await page.click('#join button');
    await page.locator('#play').waitFor({ state: 'visible' });
    await page.waitForFunction(() => window.__guildopsRender?.stats);
    // État final des modèles : aventurier chargé, chaque figurine chargée (après) ou refusée (avant).
    await page.waitForFunction(() => { const s = window.__guildopsRender.stats(); return s.models !== 'pending' && Object.values(s.figurines || {}).every(v => v !== 'pending') && s.bridge !== 'pending'; }, null, { timeout: 30000 });
    const settledMs = Date.now() - t0;
    // L'habillage narratif ne dépend pas des portraits : menus et dialogues présents dans les deux cas.
    await page.locator('#open-registry').waitFor({ state: 'visible' });
    const first = await page.evaluate(() => window.__guildopsRender.stats());
    assert.equal(first.models, 'loaded');
    const FIGS = Object.keys(first.figurines);
    for (const id of FIGS) assert.equal(first.figurines[id], mode === 'avant' ? 'failed' : 'loaded', id);
    const SPOTS = spotsFor(FIGS);
    const glb = await page.evaluate(() => performance.getEntriesByType('resource').filter(e => e.name.endsWith('.glb'))
      .map(e => ({ file: new URL(e.name).pathname, bytes: e.encodedBodySize, ms: Math.round(e.responseEnd - e.startTime) })));
    let pos = { ...world.spawn };
    const shots = [], renderMs = [];
    for (const s of SPOTS) {
      pos = await walk(page, pos, s.at);
      // Rendus échantillonnés par aller-retour vers une case libre voisine, puis retour sur la case de vue.
      const [go, back] = [['ArrowLeft', 'ArrowRight', -1, 0], ['ArrowRight', 'ArrowLeft', 1, 0], ['ArrowUp', 'ArrowDown', 0, -1], ['ArrowDown', 'ArrowUp', 0, 1]]
        .find(([, , dx, dy]) => !isSolid(pos.x + dx, pos.y + dy) && !blocked.has((pos.x + dx) + ',' + (pos.y + dy)));
      for (let i = 0; i < 6; i++) {
        const before = await page.evaluate(() => window.__guildopsRender.stats().renders);
        await page.keyboard.press(i % 2 ? back : go);
        await page.waitForFunction(n => window.__guildopsRender.stats().renders > n, before);
        renderMs.push(await page.evaluate(() => window.__guildopsRender.stats().lastRenderMs));
      }
      await page.waitForTimeout(300);
      const file = `${viewport.width}x${viewport.height}-${mode}-${s.name}.png`;
      await page.screenshot({ path: `${out}/${file}` });
      // À portée : la carte de rencontre affiche le portrait (après) ou le blason à initiales (avant).
      const crest = await page.evaluate(() => { const c = document.getElementById('encounter-crest'); return { portrait: c.dataset.portrait || null, text: c.textContent }; });
      shots.push({ spot: s.name, at: s.at, file, crest });
    }
    const stats = await page.evaluate(() => window.__guildopsRender.stats());
    // Registre : un portrait chargé par figurine (après), blasons à initiales (avant).
    await page.click('#open-registry');
    await page.waitForTimeout(400);
    const registry = await page.evaluate(() => [...document.querySelectorAll('.lore-hero')].map(li => {
      const img = li.querySelector('.crest img');
      return { id: li.dataset.hero, portrait: Boolean(img && img.complete && img.naturalWidth > 0) };
    }));
    const regFile = `${viewport.width}x${viewport.height}-${mode}-registre.png`;
    await page.screenshot({ path: `${out}/${regFile}` });
    await page.keyboard.press('Escape');
    for (const r of registry) if (FIGS.includes(r.id)) assert.equal(r.portrait, mode === 'apres', 'portrait du registre : ' + r.id);
    assert.deepEqual(errors, [], 'erreurs JS');
    assert.deepEqual(foreign, [], 'aucune requête hors origine');
    const sorted = [...renderMs].sort((a, b) => a - b);
    return { mode, viewport: viewport.width + 'x' + viewport.height, settledMs, glb, figurines: first.figurines, spots: SPOTS, registry, registryFile: regFile,
      drawCalls: stats.calls, triangles: stats.triangles, textures: stats.textures, geometries: stats.geometries,
      renderMs: { median: +sorted[sorted.length >> 1].toFixed(2), max: +sorted.at(-1).toFixed(2), n: sorted.length }, shots };
  } finally { await browser.close(); }
}

const results = [];
for (const viewport of [{ width: 1366, height: 768 }, { width: 1920, height: 1080 }]) {
  for (const mode of ['avant', 'apres']) {
    const r = await run(mode, viewport);
    results.push(r);
    console.log(`${r.viewport} ${mode.padEnd(5)} modèles prêts ${r.settledMs} ms · appels ${r.drawCalls} · triangles ${r.triangles} · textures ${r.textures} · rendu médian ${r.renderMs.median} ms`);
  }
}
// Repli par personnage : la carte de rencontre montre le portrait seulement quand il est servi.
for (const r of results) for (const s of r.shots) {
  const target = r.spots.find(p => p.name === s.spot).target;
  if (!target) continue;
  if (r.mode === 'apres') assert.equal(s.crest.portrait, target, 'portrait affiché : ' + s.spot);
  else assert.ok(!s.crest.portrait && /^[A-Z]{1,2}$/.test(s.crest.text.trim()), 'blason à initiales sans portrait : ' + s.spot);
}
writeFileSync(`${out}/mesures.json`, JSON.stringify({ base, date: new Date().toISOString(), results }, null, 2));
console.log('PASS: figurines chargées, repli sans GLB vérifié, captures dans ' + out);
