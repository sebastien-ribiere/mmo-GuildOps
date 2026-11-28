// Habillage narratif (docs/17 du dépôt formateur) dans un vrai navigateur, en 3D puis en 2D.
// Usage : E2E_URL=http://127.0.0.1:8080 node tests/e2e/heritage.mjs
// Vérifie : registre de 12 personnages, tableau de 21 contrats dont 17 non jouables sans bouton
// d'action, statut de welcome suivi, habitants décoratifs rendus, et parcours intact si le module
// narratif est injoignable. Captures : artifacts/e2e/heritage/.
import assert from 'node:assert/strict';
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const out = 'artifacts/e2e/heritage';
mkdirSync(out, { recursive: true });
const toNpc = ['ArrowRight', 'ArrowRight', 'ArrowDown', 'ArrowDown', 'ArrowDown'];

async function session(name, { route } = {}, fn) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const errors = [];
  try {
    const context = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    if (route) await context.route(...route);
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(String(e)));
    await fn(page);
    assert.deepEqual(errors, [], name + ' : erreurs JS non interceptées');
    console.log('ok  ' + name);
  } finally { await browser.close(); }
}
async function join(page, query = '') {
  await page.goto(base + '/' + query);
  await page.waitForFunction(() => document.body.dataset.renderer);
  await page.fill('#name', 'Archiviste ' + Date.now());
  await page.click('#join button');
  await page.locator('#play').waitFor({ state: 'visible' });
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
const welcomeStatus = page => page.locator('#lore-board [data-contract="welcome"] .lore-status').innerText();

for (const renderer of ['3d', '2d']) {
  await session('journal narratif [' + renderer + ']', {}, async page => {
    await join(page, '?renderer=' + renderer);
    await page.locator('#open-board').waitFor({ state: 'visible' });
    assert.match(await page.locator('#guildmaster-note').innerText(), /^Maître de guilde : Prudence ProductOwner/);

    await page.click('#open-board');
    const board = page.locator('#lore-board');
    await board.waitFor({ state: 'visible' });
    assert.equal(await board.locator('[data-contract]').count(), 21);
    assert.equal(await board.locator('.lore-unavailable').count(), 17);   // golem (docs/18), chapeau du maire et pont qui grince jouables
    for (const s of await board.locator('.lore-unavailable .lore-status').allInnerTexts()) assert.equal(s, 'À venir — non jouable dans cette version');
    assert.equal(await board.locator('.contract-list button, .contract-list input, .contract-list a').count(), 0, 'aucune action sur les contrats');
    assert.equal(await welcomeStatus(page), 'Jouable — Disponible');
    assert.match(await board.locator('[data-contract="wifi-du-dragon"]').innerText(), /Le Wi-Fi du dragon/);
    await page.screenshot({ path: out + '/' + renderer + '-tableau-des-contrats.png' });
    await page.keyboard.press('Escape');
    await board.waitFor({ state: 'hidden' });

    await page.click('#open-registry');
    const registry = page.locator('#lore-registry');
    await registry.waitFor({ state: 'visible' });
    assert.equal(await registry.locator('.lore-hero').count(), 12);
    assert.match(await registry.locator('[data-hero="zelie-cloudops"]').innerText(), /Nuage miniature dans un bocal[\s\S]*vingt nuages/);
    await page.screenshot({ path: out + '/' + renderer + '-registre.png' });
    await registry.locator('.lore-close').click();
    await registry.waitFor({ state: 'hidden' });

    if (renderer === '3d') {
      await page.waitForFunction(() => window.__guildopsRender.stats().models !== 'pending');
      const stats = await page.evaluate(() => window.__guildopsRender.stats());
      assert.equal(stats.models, 'loaded');
      assert.equal(stats.residents, 8);   // huit habitants sur la carte ; Gérard, Alice, Archibald (cibles) et Prudence à part
    }
    await page.screenshot({ path: out + '/' + renderer + '-village.png' });
    await quest(page);   // les fenêtres fermées ne gênent ni le clavier ni les boutons
    await page.click('#open-board');
    assert.equal(await welcomeStatus(page), 'Jouable — Terminée');
    await page.keyboard.press('Escape');
  });
}

await session('module narratif injoignable : jeu intact', { route: ['**/lore/**', r => r.abort()] }, async page => {
  await join(page);
  assert.equal(await page.locator('#open-board').isHidden(), true);
  assert.equal(await page.locator('#open-registry').isHidden(), true);
  assert.equal(await page.locator('#guildmaster-note').isHidden(), true);
  await quest(page);
});
console.log('PASS: habillage narratif (registre, contrats, habitants) et repli sans habillage');
