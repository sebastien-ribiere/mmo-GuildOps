// Quête « Le chapeau du maire » (fiche formateur docs/quetes/chapeau-du-maire.md) dans un vrai navigateur.
// Usage : E2E_URL=http://127.0.0.1:8080 node tests/e2e/chapeau.mjs [--compose]
// Scénarios : 3D nominal, 2D forcé, 3D sans modèles GLB, WebGL désactivé (bascule 2D).
// Chacun : accueil inchangé, acceptation au tableau, refus visible hors ordre, Alice (Saluer / Parler
// sans effet, puis Interroger), Gérard (réplique contextuelle sans effet), repérer puis décrocher le
// chapeau, le remettre au maire, rejeu refusé, rechargement. En 3D : un second joueur voit toujours le
// chapeau dans l'arbre. --compose : panne d'API chapeau en poche (aucun succès fictif), recréation du
// conteneur, reprise à l'étape 4/4. Captures : artifacts/e2e/chapeau/.
// Les trajets sont calculés sur la carte réelle (collisions du client), pas écrits à la main.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { RESIDENTS, shortestPath } from '../../public/render/village-map.js';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const compose = process.argv.includes('--compose');
const dc = (...a) => execFileSync('docker', ['compose', ...a], { stdio: 'inherit' });
const out = 'artifacts/e2e/chapeau';
mkdirSync(out, { recursive: true });
const HAT = 'chapeau-du-maire';
// Cases d'où l'on agit (voisines d'une seule cible, vérifié par tests/village.test.mjs).
const SPOT = { master: { x: 3, y: 4 }, alice: { x: 7, y: 12 }, gerard: { x: 11, y: 6 }, tree: { x: 9, y: 1 }, mayor: { x: 9, y: 2 } };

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
// Trajet le plus court (BFS sur la carte, personnages bloquants) converti en touches fléchées.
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
// Inventaire textuel (#inventory, « id × n, … ») comparé sans ordre : PostgreSQL ne trie pas les lignes
// d'inventaire (pas d'ORDER BY, comportement existant), l'ordre peut changer après rechargement.
const bag = async page => (await text(page, '#inventory')).split(', ').sort().join(', ');
const items = s => s.split(', ').sort().join(', ');
const mission = page => text(page, `[data-mission="${HAT}"]`);
const statusIs = (page, re) => page.waitForFunction(src => new RegExp(src).test(document.getElementById('status').textContent), re.source);
async function interact(page, label) {
  await page.waitForFunction(l => { const b = document.getElementById('interact'); return !b.disabled && b.textContent === l; }, label);
  await page.click('#interact');
}
const settle = page => page.waitForFunction(() => !document.getElementById('interact').disabled || document.getElementById('interact').hidden);
// Apparence personnelle en 3D : repère, chapeau dans l'arbre, chapeau sur la tête du maire.
const hats = async page => Object.fromEntries(((await page.evaluate(() => window.__guildopsRender.stats()?.places)) || [])
  .filter(p => 'hat' in p).map(p => [p.id, p.hat]));
const markerOn = async page => ((await page.evaluate(() => window.__guildopsRender.stats()?.places)) || []).filter(p => p.marker).map(p => p.id);
let pos;
async function go(page, to) { for (const k of route(pos, to)) await page.keyboard.press(k); pos = to; }
// Compte des requêtes /api pendant fn : Saluer et Parler aux membres n'en envoient aucune.
async function apiCalls(page, fn) {
  let n = 0; const count = r => { if (new URL(r.url()).pathname.startsWith('/api/')) n++; };
  page.on('request', count); await fn(); await page.waitForTimeout(150); page.off('request', count); return n;
}

async function journey(page, tag, { expect3d = false } = {}) {
  await page.fill('#name', 'Chapelier ' + Date.now());
  await page.click('#join button');
  await page.locator('#play').waitFor({ state: 'visible' });
  pos = { ...world.spawn };
  assert.match(await mission(page), /Le chapeau du maire — Verrouillé/);
  if (expect3d) assert.deepEqual(await hats(page), { 'arbre-chapeau': true, maire: false }, 'chapeau dans l’arbre, maire tête nue');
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
  assert.match(await text(page, `#lore-board [data-contract="${HAT}"] .lore-status`), /Jouable — Disponible/);
  await board.locator(`[data-contract="${HAT}"] button`).click();
  await statusIs(page, /Contrat accepté\. Alice/);
  assert.match(await text(page, `#lore-board [data-contract="${HAT}"] .lore-status`), /En cours \(étape 1 \/ 4\)/);
  await page.keyboard.press('Escape');
  await board.waitFor({ state: 'hidden' });
  assert.match(await mission(page), /Objectif : Interroge Alice sur la demande du maire\.\s+Étape 1 \/ 4/);
  if (expect3d) assert.deepEqual(await markerOn(page), ['alice-ux'], 'repère sur Alice');
  await page.screenshot({ path: `${out}/${tag}-1-contrat-accepte.png` });

  // Refus serveur visible (mauvaise étape) : l'arbre avant Alice.
  await go(page, SPOT.tree);
  assert.match(await text(page, '#action-hint'), /pas l’étape en cours/);
  await interact(page, 'Repérer le chapeau');
  await statusIs(page, /^Action refusée : Pas maintenant\. Objectif : Interroge Alice/);
  await settle(page);
  assert.equal(await bag(page), items('badge-guilde × 1'));

  // Alice : Saluer et Parler sont locaux (aucune requête) ; Parler rappelle l'étape ; Interroger avance.
  await go(page, SPOT.alice);
  assert.equal(await apiCalls(page, async () => { await page.click('#greet'); await page.click('#talk'); }), 0, 'saluer / parler : aucune requête');
  assert.match(await text(page, '#encounter-desc'), /Médiatrice/);
  assert.match(await text(page, '#encounter-quest'), /Le chapeau du maire.*Interroger Alice/);
  assert.match(await mission(page), /Étape 1 \/ 4/);
  await interact(page, 'Interroger Alice');
  await statusIs(page, /Alice : « Il veut son chapeau\. Il n'a rien demandé pour l'arbre\. »/);
  assert.match(await mission(page), /Repère le chapeau dans l’arbre.*\s+Étape 2 \/ 4/);
  if (expect3d) assert.deepEqual(await markerOn(page), ['arbre-chapeau'], 'repère sur l’arbre');
  await page.screenshot({ path: `${out}/${tag}-2-alice.png` });

  // Gérard (personnage de la fiche, sans étape) : réplique contextuelle pendant la quête, sans effet.
  await go(page, SPOT.gerard);
  await page.click('#talk');
  assert.match(await text(page, '#encounter-line'), /on enlève l’arbre/);
  assert.match(await mission(page), /Étape 2 \/ 4/);

  // L'arbre : repérer depuis le sol, puis décrocher.
  await go(page, SPOT.tree);
  assert.match(await text(page, '#encounter-name'), /Arbre au chapeau/);
  await interact(page, 'Repérer le chapeau');
  await statusIs(page, /depuis le sol, sans grimper/);
  assert.equal(await bag(page), items('badge-guilde × 1'), 'repérer ne donne rien');
  await interact(page, 'Décrocher le chapeau');
  await statusIs(page, /Chapeau du maire récupéré/);
  assert.equal(await bag(page), items('badge-guilde × 1, chapeau-maire × 1'));
  assert.match(await text(page, '#inventory-grid'), /Chapeau du maire/);
  assert.match(await mission(page), /Remets son chapeau au maire\.\s+Étape 4 \/ 4/);
  assert.match(await text(page, '#encounter-role'), /Sans chapeau/);
  if (expect3d) assert.deepEqual(await hats(page), { 'arbre-chapeau': false, maire: false }, 'chapeau pris : ni dans l’arbre ni sur le maire');
  await page.screenshot({ path: `${out}/${tag}-3-chapeau-recupere.png` });
}

// Un autre joueur, au même moment : le chapeau est toujours dans SON arbre (état personnel).
async function otherPlayer(browser) {
  const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
  await page.goto(base + '/?renderer=3d');
  await page.fill('#name', 'Voisin ' + Date.now());
  await page.click('#join button');
  await page.locator('#play').waitFor({ state: 'visible' });
  await page.waitForFunction(() => window.__guildopsRender?.stats()?.places?.length);
  assert.deepEqual(await hats(page), { 'arbre-chapeau': true, maire: false }, 'autre joueur : chapeau toujours dans l’arbre');
  assert.match(await mission(page), /Le chapeau du maire — Verrouillé/);
  await page.context().close();
}

// Panne d'API chapeau en poche : refus visible, état inchangé, puis reprise à l'étape 4/4.
async function outage(page) {
  await go(page, SPOT.mayor);
  dc('stop', 'app');
  await interact(page, 'Remettre le chapeau');
  await statusIs(page, /^Action non confirmée/);
  assert.equal(await bag(page), items('badge-guilde × 1, chapeau-maire × 1'), 'aucun succès fictif');
  assert.match(await mission(page), /Étape 4 \/ 4/);
  await page.screenshot({ path: `${out}/3d-api-arretee.png` });
  dc('up', '-d', '--force-recreate', '--no-deps', 'app');
  await ready();
  await page.reload();
  await page.waitForFunction(() => document.getElementById('status').textContent === 'Session retrouvée.');
  pos = { ...world.spawn };                 // position non persistée (convention du labo)
  assert.match(await mission(page), /Étape 4 \/ 4/, 'reprise au milieu de la quête');
  assert.equal(await bag(page), items('badge-guilde × 1, chapeau-maire × 1'));
}

async function deliver(page, tag, { expect3d = false } = {}) {
  await go(page, SPOT.mayor);
  assert.match(await text(page, '#encounter-name'), /Le maire/);
  assert.match(await text(page, '#encounter-role'), /Maire du village/);
  assert.ok(await page.locator('#greet').isHidden(), 'PNJ secondaire : pas de Saluer');
  await interact(page, 'Remettre le chapeau');
  await statusIs(page, /Insigne du chapelier reçu/);
  assert.equal(await bag(page), items('badge-guilde × 1, badge-chapelier × 1'), 'chapeau retiré, insigne reçu');
  assert.match(await mission(page), /Le chapeau du maire — Terminé/);
  assert.match(await text(page, '#encounter-line'), /Chapeau sur la tête/);
  if (expect3d) assert.deepEqual(await hats(page), { 'arbre-chapeau': false, maire: true }, 'chapeau rendu au maire');
  await page.screenshot({ path: `${out}/${tag}-4-chapeau-rendu.png` });
  // Rejeu (double clic sur une étape faite) : refus, pas de second insigne.
  await interact(page, 'Remettre le chapeau');
  await statusIs(page, /déjà terminé/);
  await settle(page);
  assert.equal(await bag(page), items('badge-guilde × 1, badge-chapelier × 1'));
  // Rechargement : état confirmé relu depuis le serveur.
  await page.reload();
  await page.waitForFunction(() => document.getElementById('status').textContent === 'Session retrouvée.');
  pos = { ...world.spawn };
  assert.equal(await bag(page), items('badge-guilde × 1, badge-chapelier × 1'));
  assert.match(await mission(page), /Terminé/);
  if (expect3d) {
    await page.waitForFunction(() => window.__guildopsRender?.stats()?.places?.length);
    assert.deepEqual(await hats(page), { 'arbre-chapeau': false, maire: true }, 'apparence conservée après rechargement');
  }
  await page.click('#open-board');
  assert.match(await text(page, `#lore-board [data-contract="${HAT}"] .lore-status`), /Jouable — Terminé/);
  assert.equal(await page.locator('#lore-board .contract-list button').count(), 2, 'restent le golem et le pont, disponibles');
  await page.keyboard.press('Escape');
  // Après la quête : Alice a une réplique contextuelle, sans nouvelle récompense.
  await go(page, SPOT.alice);
  await page.click('#talk');
  assert.match(await text(page, '#encounter-line'), /Tout le monde a eu ce qu’il demandait/);
  assert.equal(await bag(page), items('badge-guilde × 1, badge-chapelier × 1'));
  await page.screenshot({ path: `${out}/${tag}-5-apres-rechargement.png` });
}

const scenarios = [
  ['3d', { query: '?renderer=3d' }, { expect3d: true, kind: '3d', models: 'loaded' }],
  ['2d', { query: '?renderer=2d' }, { kind: '2d' }],
  ['3d-sans-glb', { query: '?renderer=3d', route: ['**/models/**', r => r.abort()] }, { expect3d: true, kind: '3d', models: 'failed' }],
  ['webgl-desactive', { args: ['--disable-webgl', '--disable-3d-apis'] }, { kind: '2d' }]
];
for (const [tag, options, expected] of scenarios) {
  await session('chapeau [' + tag + ']', options, async (page, browser) => {
    assert.equal(await page.evaluate(() => document.body.dataset.renderer), expected.kind);
    await journey(page, tag, expected);
    if (expected.models) {   // modèles chargés après la première frame ; le chapeau GLB à part
      await page.waitForFunction(() => { const s = window.__guildopsRender?.stats(); return s?.models !== 'pending' && s?.hat !== 'pending'; });
      const s = await page.evaluate(() => window.__guildopsRender.stats());
      assert.deepEqual([s.models, s.hat], [expected.models, expected.models]);
    }
    if (tag === '3d') await otherPlayer(browser);
    if (compose && tag === '3d') await outage(page);
    await deliver(page, tag, expected);
    assert.equal(await page.evaluate(() => document.body.dataset.renderer), expected.kind, 'pas de bascule inattendue');
  });
}
console.log('PASS: quête « Le chapeau du maire » en 3D, 2D, sans GLB, sans WebGL' + (compose ? ' + panne/reprise API au milieu de la quête' : ''));
