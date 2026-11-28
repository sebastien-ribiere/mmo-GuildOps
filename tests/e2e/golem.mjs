// Quête « Golem de maintenance » (docs/18 formateur) dans un vrai navigateur.
// Usage : E2E_URL=http://127.0.0.1:8080 node tests/e2e/golem.mjs [--compose]
// Scénarios : 3D nominal, 2D forcé, 3D sans modèles GLB, WebGL désactivé (bascule 2D).
// Chacun : accueil inchangé, acceptation au tableau, inspection, pièce chez Gérard, retour,
// réparation, récompense, rechargement. --compose : panne d'API au milieu de la quête (symptôme
// visible, aucun succès fictif), puis reprise après recréation du conteneur. Captures : artifacts/e2e/golem/.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const compose = process.argv.includes('--compose');
const dc = (...a) => execFileSync('docker', ['compose', ...a], { stdio: 'inherit' });
const out = 'artifacts/e2e/golem';
mkdirSync(out, { recursive: true });
const keys = s => s.split(' ').map(k => ({ R: 'ArrowRight', L: 'ArrowLeft', U: 'ArrowUp', D: 'ArrowDown' })[k]);
const toNpc = keys('R R D D D');            // (1,1) → (3,4), trajet historique
// Village étendu : Gérard travaille à l'atelier de maintenance (11,5) ; on lui parle depuis (11,6),
// sur la grand-rue, et on inspecte / répare le golem (7,5) depuis (7,6).
const toGerard = keys('R R R R');           // (7,6) → (11,6), à côté de Gérard (11,5)
const backToGolem = keys('L L L L');        // (11,6) → (7,6), à côté du golem

async function ready() {
  for (let i = 0; i < 60; i++) {
    try { if ((await fetch(base + '/readyz')).ok) return; } catch {}
    await new Promise(r => setTimeout(r, 1000));
  }
  throw Error('API non prête');
}
async function session(name, { args = [], route, query = '' } = {}, fn) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true, args });
  const errors = [];
  try {
    const context = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    if (route) await context.route(...route);
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto(base + '/' + query);
    await page.waitForFunction(() => document.body.dataset.renderer);
    await fn(page);
    assert.deepEqual(errors, [], name + ' : erreurs JS non interceptées');
    console.log('ok  ' + name);
  } finally { await browser.close(); }
}
const text = (page, sel) => page.locator(sel).innerText();
const mission = page => text(page, '[data-mission="golem-de-maintenance"]');
const press = async (page, list) => { for (const k of list) await page.keyboard.press(k); };
const statusIs = (page, re) => page.waitForFunction(src => new RegExp(src).test(document.getElementById('status').textContent), re.source);
async function interact(page, label) {
  await page.waitForFunction(l => { const b = document.getElementById('interact'); return !b.disabled && b.textContent === l; }, label);
  await page.click('#interact');
}
// Cibles du golem seulement (la carte en porte d'autres, dont celles du chapeau du maire).
const places = page => page.evaluate(() => window.__guildopsRender.stats()?.places?.filter(p => p.id === 'gerard-dev' || p.id === 'golem-mairie'));

async function journey(page, tag, { expect3d = false } = {}) {
  await page.fill('#name', 'Mécano ' + Date.now());
  await page.click('#join button');
  await page.locator('#play').waitFor({ state: 'visible' });
  assert.match(await mission(page), /Golem de maintenance — Verrouillé/);
  // Accueil : mêmes boutons, mêmes textes qu'avant.
  await press(page, toNpc);
  await page.waitForFunction(() => !document.getElementById('accept').disabled);
  await page.click('#accept');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Parle au maître de guilde');
  await page.click('#talk');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Quête terminée');
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1');
  // Acceptation au tableau des contrats : état réel, un bouton par contrat jouable (golem, chapeau du maire).
  await page.click('#open-board');
  const board = page.locator('#lore-board');
  await board.waitFor({ state: 'visible' });
  assert.equal(await board.locator('.contract-list button').count(), 3);
  assert.equal(await board.locator('.lore-unavailable').count(), 17);
  assert.match(await text(page, '#lore-board [data-contract="golem-de-maintenance"] .lore-status'), /Jouable — Disponible/);
  await board.locator('[data-contract="golem-de-maintenance"] button').click();
  await statusIs(page, /Contrat accepté/);
  assert.match(await text(page, '#lore-board [data-contract="golem-de-maintenance"] .lore-status'), /En cours \(étape 1 \/ 3\)/);
  await page.screenshot({ path: `${out}/${tag}-1-contrat-accepte.png` });
  await page.keyboard.press('Escape');
  await board.waitFor({ state: 'hidden' });
  assert.match(await mission(page), /Objectif : Inspecte le golem de la mairie\.\s+Étape 1 \/ 3/);
  if (expect3d) assert.deepEqual((await places(page)).map(p => p.marker), [false, true], 'repère sur le golem');

  // Refus serveur visible (mauvaise étape) : Gérard avant l'inspection.
  await press(page, keys('D D R R R R R R R R'));   // (3,4) → (3,6) puis la grand-rue jusqu'à (11,6)
  await interact(page, 'Parler à Gérard');
  await statusIs(page, /^Action refusée : Pas maintenant/);
  // Après un refus, le client relit l'état confirmé ; les déplacements reprennent ensuite.
  await page.waitForFunction(() => !document.getElementById('interact').disabled);
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1');
  await press(page, backToGolem);           // (11,6) → (7,6)
  await interact(page, 'Inspecter le golem');
  await statusIs(page, /mécanisme bloqué/);
  assert.match(await mission(page), /Gérard Dev\.\s+Étape 2 \/ 3/);
  if (expect3d) assert.deepEqual((await places(page)).map(p => p.marker), [true, false], 'repère sur Gérard');
  await page.screenshot({ path: `${out}/${tag}-2-golem-inspecte.png` });

  await press(page, toGerard);
  // Village étendu : Saluer et Parler (dialogue) n'avancent pas la quête, même à la bonne étape ;
  // la conversation rappelle l'action de contrat, qui reste le bouton #interact (étape serveur).
  await page.click('#greet');
  assert.match(await text(page, '#encounter-line'), /marteau est en production/);
  await page.click('#talk');
  assert.match(await text(page, '#encounter-desc'), /Artisan des réparations rapides/);
  assert.match(await text(page, '#encounter-quest'), /Golem de maintenance.*Parler à Gérard/);
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1', 'saluer / parler : aucun objet');
  assert.match(await mission(page), /Étape 2 \/ 3/, 'saluer / parler : étape inchangée');
  await interact(page, 'Parler à Gérard');
  await statusIs(page, /Voilà le truc/);
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1, piece-golem × 1');
  assert.match(await mission(page), /Étape 3 \/ 3/);
  await page.screenshot({ path: `${out}/${tag}-3-piece-recue.png` });
  await press(page, backToGolem);
}
// Panne d'API au milieu de la quête (pièce en poche) : refus visible, état inchangé, puis reprise.
async function outage(page) {
  dc('stop', 'app');
  await interact(page, 'Réparer le golem');
  await statusIs(page, /^Action non confirmée/);
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1, piece-golem × 1', 'aucun succès fictif');
  assert.match(await mission(page), /Étape 3 \/ 3/);
  await page.screenshot({ path: `${out}/3d-api-arretee.png` });
  dc('up', '-d', '--force-recreate', '--no-deps', 'app');
  await ready();
  await page.reload();
  await page.waitForFunction(() => document.getElementById('status').textContent === 'Session retrouvée.');
  assert.match(await mission(page), /Étape 3 \/ 3/, 'reprise au milieu de la quête');
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1, piece-golem × 1');
  await press(page, keys('R R R R R D D D D D R'));   // position non persistée : (1,1) → (6,6) → (7,6), sous le golem
}
async function repair(page, tag, { expect3d = false } = {}) {
  await interact(page, 'Réparer le golem');
  await statusIs(page, /Insigne de maintenance reçu/);
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1, badge-maintenance × 1');
  assert.match(await mission(page), /Golem de maintenance — Terminé/);
  if (expect3d) assert.deepEqual(await places(page), [{ id: 'gerard-dev', marker: false, repaired: false }, { id: 'golem-mairie', marker: false, repaired: true }]);
  await page.screenshot({ path: `${out}/${tag}-4-golem-repare.png` });
  // Après la quête : Gérard a une réplique contextuelle, sans nouvelle récompense.
  await press(page, toGerard);
  await page.click('#talk');
  assert.match(await text(page, '#encounter-line'), /c’était le truc/);
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1, badge-maintenance × 1');
  await press(page, backToGolem);
  // Double clic sur une étape déjà faite : refus, pas de second insigne.
  await interact(page, 'Inspecter le golem');
  await statusIs(page, /déjà terminé/);
  await page.waitForFunction(() => !document.getElementById('interact').disabled);
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1, badge-maintenance × 1');
  await page.reload();
  await page.waitForFunction(() => document.getElementById('status').textContent === 'Session retrouvée.');
  assert.equal(await text(page, '#inventory'), 'badge-guilde × 1, badge-maintenance × 1');
  assert.match(await mission(page), /Terminé/);
  await page.click('#open-board');
  assert.match(await text(page, '#lore-board [data-contract="golem-de-maintenance"] .lore-status'), /Jouable — Terminé/);
  assert.equal(await page.locator('#lore-board .contract-list button').count(), 2, 'restent le chapeau du maire et le pont, disponibles');
  await page.keyboard.press('Escape');
  await page.screenshot({ path: `${out}/${tag}-5-apres-rechargement.png` });
}

await ready();
const scenarios = [
  ['3d', { query: '?renderer=3d' }, { expect3d: true, kind: '3d', models: 'loaded' }],
  ['2d', { query: '?renderer=2d' }, { kind: '2d' }],
  ['3d-sans-glb', { query: '?renderer=3d', route: ['**/models/**', r => r.abort()] }, { expect3d: true, kind: '3d', models: 'failed' }],
  ['webgl-desactive', { args: ['--disable-webgl', '--disable-3d-apis'] }, { kind: '2d' }]
];
for (const [tag, options, expected] of scenarios) {
  await session('golem [' + tag + ']', options, async page => {
    assert.equal(await page.evaluate(() => document.body.dataset.renderer), expected.kind);
    await journey(page, tag, expected);
    if (expected.models) {   // chargés après la première frame, donc après la connexion
      await page.waitForFunction(() => window.__guildopsRender?.stats()?.models !== 'pending');
      assert.equal((await page.evaluate(() => window.__guildopsRender.stats())).models, expected.models);
    }
    if (compose && tag === '3d') await outage(page);
    await repair(page, tag, expected);
    assert.equal(await page.evaluate(() => document.body.dataset.renderer), expected.kind, 'pas de bascule inattendue');
  });
}
console.log('PASS: quête golem en 3D, 2D, sans GLB, sans WebGL' + (compose ? ' + panne/reprise API au milieu de la quête' : ''));
