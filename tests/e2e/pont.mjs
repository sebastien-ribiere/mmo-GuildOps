// Quête « Le pont qui grince » (fiche formateur docs/quetes/pont-qui-grince.md) dans un vrai navigateur.
// Usage : E2E_URL=http://127.0.0.1:8080 node tests/e2e/pont.mjs [--compose]
// Scénarios : 3D nominal, 2D forcé, 3D sans modèles GLB, WebGL désactivé (bascule 2D).
// Chacun : accueil inchangé, acceptation au tableau, refus visible hors ordre (dépôt avant le pont),
// inspection du pont, Archibald (Saluer / Parler sans requête, réplique contextuelle, puis Consulter),
// réparation sans lot refusée par le serveur, lot pris au dépôt, pont resserré, rejeu refusé,
// rechargement, réplique d'Archibald après la quête. En 3D : planche soulevée puis à plat, et un second
// joueur entend toujours SON pont grincer. --compose : panne d'API lot en poche (aucun succès fictif),
// recréation du conteneur, reprise à l'étape 4/4. Captures : artifacts/e2e/pont/.
// Les trajets sont calculés sur la carte réelle (collisions du client), pas écrits à la main.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { RESIDENTS, shortestPath } from '../../public/render/village-map.js';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const compose = process.argv.includes('--compose');
const dc = (...a) => execFileSync('docker', ['compose', ...a], { stdio: 'inherit' });
const out = 'artifacts/e2e/pont';
mkdirSync(out, { recursive: true });
const BRIDGE = 'pont-qui-grince';
// Cases d'où l'on agit (voisines d'une seule cible, vérifié par tests/village.test.mjs).
const SPOT = { master: { x: 3, y: 4 }, bridge: { x: 3, y: 16 }, archibald: { x: 8, y: 9 }, depot: { x: 7, y: 16 } };

async function ready() {
  for (let i = 0; i < 60; i++) {
    try { if ((await fetch(base + '/readyz')).ok) return; } catch {}
    await new Promise(r => setTimeout(r, 1000));
  }
  throw Error('API non prête');
}
await ready();
const world = await (await fetch(base + '/api/world')).json();
const blocked = new Set([world.npc, ...world.places, ...RESIDENTS].map(p => p.x + ',' + p.y));
function route(from, to) {
  const path = shortestPath(from, q => q.x === to.x && q.y === to.y, blocked);
  assert.ok(path, 'trajet ' + JSON.stringify(from) + ' → ' + JSON.stringify(to));
  let cur = from;
  return path.map(p => { const k = p.x > cur.x ? 'ArrowRight' : p.x < cur.x ? 'ArrowLeft' : p.y > cur.y ? 'ArrowDown' : 'ArrowUp'; cur = p; return k; });
}

async function session(name, { args = [], route: intercept, query = '' } = {}, fn) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true, args });
  const errors = [];
  try {
    const context = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    if (intercept) await context.route(...intercept);
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto(base + '/' + query);
    await page.waitForFunction(() => document.body.dataset.renderer);
    await fn(page, browser);
    assert.deepEqual(errors, [], name + ' : erreurs JS non interceptées');
    console.log('ok  ' + name);
  } finally { await browser.close(); }
}
const text = (page, sel) => page.locator(sel).innerText();
// Inventaire textuel comparé sans ordre (PostgreSQL ne trie pas les lignes, comportement existant).
const bag = async page => (await text(page, '#inventory')).split(', ').sort().join(', ');
const items = s => s.split(', ').sort().join(', ');
const mission = page => text(page, `[data-mission="${BRIDGE}"]`);
const statusIs = (page, re) => page.waitForFunction(src => new RegExp(src).test(document.getElementById('status').textContent), re.source);
async function interact(page, label) {
  await page.waitForFunction(l => { const b = document.getElementById('interact'); return !b.disabled && b.textContent === l; }, label);
  await page.click('#interact');
}
const settle = page => page.waitForFunction(() => !document.getElementById('interact').disabled || document.getElementById('interact').hidden);
const placesOf = async page => (await page.evaluate(() => window.__guildopsRender.stats()?.places)) || [];
// Apparence personnelle en 3D : planche desserrée soulevée (creak) tant que CE joueur n'a pas réparé.
const creak = async page => (await placesOf(page)).find(p => p.id === 'pont')?.creak;
const markerOn = async page => (await placesOf(page)).filter(p => p.marker).map(p => p.id);
let pos;
async function go(page, to) { for (const k of route(pos, to)) await page.keyboard.press(k); pos = to; }
async function apiCalls(page, fn) {
  let n = 0; const count = r => { if (new URL(r.url()).pathname.startsWith('/api/')) n++; };
  page.on('request', count); await fn(); await page.waitForTimeout(150); page.off('request', count); return n;
}
// Requête directe avec la session du joueur (l'IHM ne propose pas « Resserrer » avant l'étape 4).
const direct = (page, action, target) => page.evaluate(async ([action, target]) => {
  const res = await fetch('/api/interactions', { method: 'POST', body: JSON.stringify({ action, target }),
    headers: { Authorization: 'Bearer ' + localStorage.getItem('guildops-token'), 'Idempotency-Key': crypto.randomUUID(), 'Content-Type': 'application/json' } });
  return { status: res.status, error: (await res.json()).error };
}, [action, target]);

async function journey(page, tag, { expect3d = false } = {}) {
  await page.fill('#name', 'Charpentier ' + Date.now());
  await page.click('#join button');
  await page.locator('#play').waitFor({ state: 'visible' });
  pos = { ...world.spawn };
  assert.match(await mission(page), /Le pont qui grince — Verrouillé/);
  if (expect3d) {
    await page.waitForFunction(() => window.__guildopsRender?.stats()?.places?.length);
    assert.equal(await creak(page), true, 'le pont grince au départ');
  }
  // Accueil : mêmes boutons, mêmes textes qu'avant.
  await go(page, SPOT.master);
  await page.waitForFunction(() => !document.getElementById('accept').disabled);
  await page.click('#accept');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Parle au maître de guilde');
  await page.click('#talk');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Quête terminée');
  assert.equal(await bag(page), items('badge-guilde × 1'));

  // Tableau des contrats : trois contrats jouables (golem, chapeau, pont), dix-sept « À venir ».
  await page.click('#open-board');
  const board = page.locator('#lore-board');
  await board.waitFor({ state: 'visible' });
  assert.equal(await board.locator('.contract-list button').count(), 3);
  assert.equal(await board.locator('.lore-unavailable').count(), 17);
  assert.match(await text(page, `#lore-board [data-contract="${BRIDGE}"] .lore-status`), /Jouable — Disponible/);
  await board.locator(`[data-contract="${BRIDGE}"] button`).click();
  await statusIs(page, /Contrat accepté\. Le pont de la mare/);
  assert.match(await text(page, `#lore-board [data-contract="${BRIDGE}"] .lore-status`), /En cours \(étape 1 \/ 4\)/);
  await page.keyboard.press('Escape');
  await board.waitFor({ state: 'hidden' });
  assert.match(await mission(page), /Objectif : Inspecte le pont de la mare pour trouver ce qui grince\.\s+Étape 1 \/ 4/);
  if (expect3d) assert.deepEqual(await markerOn(page), ['pont'], 'repère sur le pont');
  await page.screenshot({ path: `${out}/${tag}-1-contrat-accepte.png` });

  // Refus serveur visible (mauvaise étape) : le dépôt avant le pont.
  await go(page, SPOT.depot);
  assert.match(await text(page, '#encounter-name'), /Dépôt de bois/);
  assert.match(await text(page, '#action-hint'), /pas l’étape en cours/);
  await interact(page, 'Prendre un lot de fixations');
  await statusIs(page, /^Action refusée : Pas maintenant\. Objectif : Inspecte le pont/);
  await settle(page);
  assert.equal(await bag(page), items('badge-guilde × 1'));

  // Le pont : fiche servie par les données (rôle et narration selon l'état réel), inspection.
  await go(page, SPOT.bridge);
  assert.equal(await text(page, '#encounter-name'), 'Pont de la mare');
  assert.equal(await text(page, '#encounter-role'), 'Fixations desserrées');
  assert.match(await text(page, '#encounter-line'), /les trolls se plaignent du bruit/);
  await interact(page, 'Inspecter le pont');
  await statusIs(page, /ce sont les fixations, desserrées, qui grincent/);
  assert.equal(await bag(page), items('badge-guilde × 1'), 'inspecter ne donne rien');
  assert.match(await mission(page), /Demande un plan de réparation à Archibald\.\s+Étape 2 \/ 4/);
  if (expect3d) assert.deepEqual(await markerOn(page), ['archibald-platform'], 'repère sur Archibald');
  await page.screenshot({ path: `${out}/${tag}-2-pont-inspecte.png` });

  // Archibald : Saluer et Parler sont locaux (aucune requête), réplique contextuelle ; Consulter avance.
  await go(page, SPOT.archibald);
  assert.equal(await apiCalls(page, async () => { await page.click('#greet'); await page.click('#talk'); }), 0, 'saluer / parler : aucune requête');
  assert.match(await text(page, '#encounter-desc'), /Bâtisseur et standardisateur/);
  assert.match(await text(page, '#encounter-line'), /pas un pont neuf/);
  assert.match(await text(page, '#encounter-quest'), /Le pont qui grince.*Consulter Archibald/);
  assert.match(await mission(page), /Étape 2 \/ 4/);
  await interact(page, 'Consulter Archibald');
  await statusIs(page, /Archibald : « On pourrait standardiser tous les ponts du royaume\. Ou commencer par resserrer celui-ci\. »/);
  assert.match(await mission(page), /Prends un lot de fixations au dépôt de bois\.\s+Étape 3 \/ 4/);

  // Réparation sans lot : refusée par le serveur, sans mutation (requête directe, l'IHM ne la propose pas).
  const refused = await direct(page, 'use', 'pont');
  assert.equal(refused.status, 409);
  assert.match(refused.error, /Prends un lot de fixations/);

  // Le dépôt : un lot de fixations.
  await go(page, SPOT.depot);
  await interact(page, 'Prendre un lot de fixations');
  await statusIs(page, /Lot de fixations pris/);
  assert.equal(await bag(page), items('badge-guilde × 1, lot-fixations × 1'));
  assert.match(await text(page, '#inventory-grid'), /Lot de fixations/);
  assert.match(await mission(page), /Resserre les fixations du pont avec le lot\.\s+Étape 4 \/ 4/);
  if (expect3d) {
    assert.deepEqual(await markerOn(page), ['pont'], 'repère de retour sur le pont');
    assert.equal(await creak(page), true, 'lot en poche : le pont grince encore');
  }
  await page.screenshot({ path: `${out}/${tag}-3-lot-en-poche.png` });
}

// Un autre joueur, au même moment : SON pont grince toujours (état personnel, aucun effet partagé).
async function otherPlayer(browser) {
  const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
  await page.goto(base + '/?renderer=3d');
  await page.fill('#name', 'Voisin ' + Date.now());
  await page.click('#join button');
  await page.locator('#play').waitFor({ state: 'visible' });
  await page.waitForFunction(() => window.__guildopsRender?.stats()?.places?.length);
  assert.equal(await creak(page), true, 'autre joueur : le pont grince toujours');
  assert.match(await mission(page), /Le pont qui grince — Verrouillé/);
  await page.context().close();
}

// Panne d'API lot en poche : refus visible, état inchangé, puis reprise à l'étape 4/4.
async function outage(page) {
  await go(page, SPOT.bridge);
  dc('stop', 'app');
  await interact(page, 'Resserrer les fixations');
  await statusIs(page, /^Action non confirmée/);
  assert.equal(await bag(page), items('badge-guilde × 1, lot-fixations × 1'), 'aucun succès fictif');
  assert.match(await mission(page), /Étape 4 \/ 4/);
  assert.equal(await creak(page), true, 'aucune apparence réparée sans confirmation');
  await page.screenshot({ path: `${out}/3d-api-arretee.png` });
  dc('up', '-d', '--force-recreate', '--no-deps', 'app');
  await ready();
  await page.reload();
  await page.waitForFunction(() => document.getElementById('status').textContent === 'Session retrouvée.');
  pos = { ...world.spawn };                 // position non persistée (convention du labo)
  assert.match(await mission(page), /Étape 4 \/ 4/, 'reprise au milieu de la quête');
  assert.equal(await bag(page), items('badge-guilde × 1, lot-fixations × 1'));
}

async function repair(page, tag, { expect3d = false } = {}) {
  await go(page, SPOT.bridge);
  assert.equal(await text(page, '#encounter-name'), 'Pont de la mare');
  assert.ok(await page.locator('#greet').isHidden(), 'objet : pas de Saluer');
  await interact(page, 'Resserrer les fixations');
  await statusIs(page, /le pont ne grince plus sous tes pas\. Insigne du pont reçu/);
  assert.equal(await bag(page), items('badge-guilde × 1, badge-pont × 1'), 'lot consommé, insigne reçu');
  assert.match(await mission(page), /Le pont qui grince — Terminé/);
  assert.equal(await text(page, '#encounter-role'), 'Fixations resserrées');
  assert.match(await text(page, '#encounter-line'), /les trolls ronfler/);
  if (expect3d) assert.equal(await creak(page), false, 'planche remise à plat');
  await page.screenshot({ path: `${out}/${tag}-4-pont-silencieux.png` });
  // Rejeu (clic sur une étape faite) : refus, pas de second insigne.
  await interact(page, 'Inspecter le pont');
  await statusIs(page, /déjà terminé/);
  await settle(page);
  assert.equal(await bag(page), items('badge-guilde × 1, badge-pont × 1'));
  // Rechargement : état confirmé relu depuis le serveur.
  await page.reload();
  await page.waitForFunction(() => document.getElementById('status').textContent === 'Session retrouvée.');
  pos = { ...world.spawn };
  assert.equal(await bag(page), items('badge-guilde × 1, badge-pont × 1'));
  assert.match(await mission(page), /Terminé/);
  if (expect3d) {
    await page.waitForFunction(() => window.__guildopsRender?.stats()?.places?.length);
    assert.equal(await creak(page), false, 'apparence conservée après rechargement');
  }
  await page.click('#open-board');
  assert.match(await text(page, `#lore-board [data-contract="${BRIDGE}"] .lore-status`), /Jouable — Terminé/);
  assert.equal(await page.locator('#lore-board .contract-list button').count(), 2, 'restent le golem et le chapeau, disponibles');
  await page.keyboard.press('Escape');
  // Après la quête : Archibald a une réplique contextuelle, sans nouvelle récompense.
  await go(page, SPOT.archibald);
  await page.click('#talk');
  assert.match(await text(page, '#encounter-line'), /j’en fais un gabarit/);
  assert.equal(await bag(page), items('badge-guilde × 1, badge-pont × 1'));
  await page.screenshot({ path: `${out}/${tag}-5-apres-rechargement.png` });
}

const scenarios = [
  ['3d', { query: '?renderer=3d' }, { expect3d: true, kind: '3d', models: 'loaded' }],
  ['2d', { query: '?renderer=2d' }, { kind: '2d' }],
  ['3d-sans-glb', { query: '?renderer=3d', route: ['**/models/**', r => r.abort()] }, { expect3d: true, kind: '3d', models: 'failed' }],
  ['webgl-desactive', { args: ['--disable-webgl', '--disable-3d-apis'] }, { kind: '2d' }]
];
for (const [tag, options, expected] of scenarios) {
  await session('pont [' + tag + ']', options, async (page, browser) => {
    assert.equal(await page.evaluate(() => document.body.dataset.renderer), expected.kind);
    await journey(page, tag, expected);
    if (expected.models) {   // modèles chargés après la première frame ; le pont GLB à part
      await page.waitForFunction(() => { const s = window.__guildopsRender?.stats(); return s?.models !== 'pending' && s?.bridge !== 'pending'; });
      const s = await page.evaluate(() => window.__guildopsRender.stats());
      assert.deepEqual([s.models, s.hat, s.bridge], [expected.models, expected.models, expected.models]);
      assert.equal(await creak(page), true, 'planche toujours soulevée après le chargement (ou l’échec) du GLB');
    }
    if (tag === '3d') await otherPlayer(browser);
    if (compose && tag === '3d') await outage(page);
    await repair(page, tag, expected);
    assert.equal(await page.evaluate(() => document.body.dataset.renderer), expected.kind, 'pas de bascule inattendue');
  });
}
console.log('PASS: quête « Le pont qui grince » en 3D, 2D, sans GLB, sans WebGL' + (compose ? ' + panne/reprise API au milieu de la quête' : ''));
