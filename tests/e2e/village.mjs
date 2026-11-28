// Village étendu dans un vrai navigateur, au clavier, depuis l'apparition normale.
// Usage : E2E_URL=http://127.0.0.1:8080 node tests/e2e/village.mjs [3d|2d …]
// Parcours : seuil de l'atelier de maintenance, puis chacun des douze membres de la guilde ; pour
// chacun : nom et rôle à portée, « Saluer » (réponse affichée, AUCUNE requête réseau, état inchangé),
// « Parler » (description + réplique d'origine, puis réplique additionnelle). Le trajet est une suite
// de flèches calculée sur la carte (plus court chemin) : aucune téléportation, aucune position injectée.
// Captures et tableau de résultats : artifacts/e2e/village/.
import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { BUILDINGS, RESIDENTS, shortestPath } from '../../public/render/village-map.js';
import { HEROES } from '../../public/lore/heritage.js';
import { ENCOUNTERS } from '../../public/lore/encounters.js';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const renderers = process.argv.slice(2).filter(a => ['2d', '3d'].includes(a));
const out = 'artifacts/e2e/village';
mkdirSync(out, { recursive: true });
const world = await (await fetch(base + '/api/world')).json();
const hero = id => HEROES.find(h => h.id === id);

// Ordre de visite : un tour du village (nord-est, est, sud, ouest), puis retour chez Prudence.
const VISITS = ['gerard-dev', 'jean-michel-sre', 'borborygme-release', 'gaston-finops', 'hermine-secops', 'zelie-cloudops',
  'clovis-scrum', 'alice-ux', 'merlinda-qa', 'leon-dataops', 'archibald-platform', 'prudence-productowner'];
const where = id => id === 'prudence-productowner' ? { x: world.npc.x, y: world.npc.y }
  : world.places.find(p => p.id === id) || RESIDENTS.find(r => r.id === id);
const blocked = new Set([world.npc, ...world.places, ...RESIDENTS].map(p => p.x + ',' + p.y));
const KEY = { '1,0': 'ArrowRight', '-1,0': 'ArrowLeft', '0,1': 'ArrowDown', '0,-1': 'ArrowUp' };

async function walk(page, from, isGoal) {
  const path = shortestPath(from, isGoal, blocked);
  assert.ok(path, 'chemin introuvable depuis ' + JSON.stringify(from));
  let cur = from;
  for (const step of path) { await page.keyboard.press(KEY[(step.x - cur.x) + ',' + (step.y - cur.y)]); cur = step; }
  return { at: cur, steps: path.length };
}
const txt = (page, id) => page.locator('#' + id).innerText();

async function tour(renderer) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const errors = [], rows = [];
  try {
    const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
    page.on('pageerror', e => errors.push(String(e)));
    const api = [];
    page.on('request', r => { if (new URL(r.url()).pathname.startsWith('/api/')) api.push(r.method() + ' ' + new URL(r.url()).pathname); });
    await page.goto(base + '/?renderer=' + renderer);
    await page.waitForFunction(r => document.body.dataset.renderer === r, renderer);
    await page.fill('#name', 'Promeneur ' + Date.now());
    await page.click('#join button');
    await page.locator('#play').waitFor({ state: 'visible' });
    await page.waitForFunction(() => window.__guildopsRender);
    let pos = { ...world.spawn };

    // 1. Nouveau bâtiment : enseigne lue depuis le seuil, sans personnage à portée.
    const atelier = BUILDINGS.find(b => b.id === 'atelier');
    const door = atelier.front.find(f => f.x === atelier.door.x);
    let r = await walk(page, pos, q => q.x === door.x && q.y === door.y); pos = r.at;
    assert.equal(await txt(page, 'encounter-name'), 'Atelier de maintenance');
    assert.match(await txt(page, 'encounter-role'), /Réparations/);
    assert.match(await txt(page, 'encounter-line'), /roue dentée/);
    assert.equal(await page.locator('#greet').isHidden(), true, 'pas de salutation à un bâtiment');
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${out}/${renderer}-00-atelier.png` });
    console.log(`ok  [${renderer}] atelier de maintenance atteint en ${r.steps} pas depuis l'apparition`);

    // 2. Les douze membres.
    for (const [i, id] of VISITS.entries()) {
      const h = hero(id), e = ENCOUNTERS[id], target = where(id);
      r = await walk(page, pos, q => Math.abs(q.x - target.x) + Math.abs(q.y - target.y) === 1); pos = r.at;
      await page.waitForFunction(n => document.getElementById('encounter-name').textContent === n, h.name);
      const role = await txt(page, 'encounter-role');
      assert.match(role, new RegExp(h.mmoRole));
      assert.equal(await page.locator('#greet').isVisible(), true, id + ' : Saluer');
      assert.equal(await page.locator('#talk').isVisible(), true, id + ' : Parler');
      // Saluer : réponse dans la voix du personnage, aucune requête, aucun changement d'état.
      const before = { inv: await txt(page, 'inventory'), quest: await page.locator('#quest').textContent(), journal: await page.locator('#missions').innerText(), calls: api.length };
      await page.click('#greet');
      assert.equal(await txt(page, 'encounter-line'), '« ' + e.greet + ' »');
      await page.waitForTimeout(150);
      assert.equal(api.length, before.calls, id + ' : Saluer n’envoie aucune requête');
      assert.equal(await txt(page, 'inventory'), before.inv);
      assert.equal(await page.locator('#quest').textContent(), before.quest);
      assert.equal(await page.locator('#missions').innerText(), before.journal);
      // Parler : description + réplique d'origine, puis réplique additionnelle au second appui.
      await page.click('#talk');
      await page.waitForFunction(() => !document.getElementById('talk').disabled);
      const desc = await txt(page, 'encounter-desc'), line1 = await txt(page, 'encounter-line');
      assert.equal(desc, e.description);
      assert.equal(line1, '« ' + h.line + ' »');
      if (id === 'prudence-productowner') assert.ok(api.includes('POST /api/interactions'), 'Parler au maître de guilde : dialogue de quête serveur conservé');
      await page.waitForFunction(() => !document.getElementById('talk').disabled);
      await page.click('#talk');
      await page.waitForFunction(() => !document.getElementById('talk').disabled);
      const line2 = await txt(page, 'encounter-line');
      assert.equal(line2, '« ' + e.more + ' »');
      await page.screenshot({ path: `${out}/${renderer}-${String(i + 1).padStart(2, '0')}-${id}.png` });
      rows.push({ name: h.name, role, description: desc, greet: e.greet, talk: [line1, line2], at: target, standFrom: pos, steps: r.steps });
      console.log(`ok  [${renderer}] ${h.name} (${target.x},${target.y}) depuis (${pos.x},${pos.y}) : nom, rôle, salutation, conversation`);
    }
    // Le maître de guilde a reçu « Parler » (talk) alors que l'accueil était disponible : refus métier
    // sans effet, comme avant ; le joueur peut repartir.
    assert.equal(await page.locator('#quest').textContent(), 'Bienvenue à la guilde — disponible');
    assert.equal(await txt(page, 'inventory'), 'Vide');
    await page.keyboard.press('ArrowLeft');
    await page.waitForFunction(() => document.getElementById('encounter-name').textContent === 'Aucune cible à portée');
    assert.deepEqual(errors, [], 'erreurs JS');
    writeFileSync(`${out}/${renderer}-resultats.json`, JSON.stringify(rows, null, 2));
    if (renderer === '3d') {
      const stats = await page.evaluate(() => window.__guildopsRender.stats());
      assert.equal(stats.residents, 8);   // Alice et Archibald sont devenus cibles de quête (chapeau, pont)
      assert.equal(stats.size, world.size);
    }
  } finally { await browser.close(); }
  return rows;
}

for (const renderer of renderers.length ? renderers : ['3d', '2d']) await tour(renderer);
console.log('PASS: village étendu — atelier et douze membres atteints à pied, Saluer et Parler vérifiés');
