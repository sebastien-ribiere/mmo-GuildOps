// Captures d'IHM reproductibles (docs/20 et docs/21 du dépôt formateur) et contrôles de mise en page.
// Usage : E2E_URL=http://127.0.0.1:8080 node tests/e2e/ihm-captures.mjs <dossier-de-sortie>
// N'utilise que des sélecteurs stables (identiques avant et après la refonte) pour comparer les mêmes états.
// Contrôles par écran : défilement horizontal de page, texte rogné (overflow masqué), contrôles visibles
// hors de la fenêtre, canvas déformé. Rapport : <dossier>/rapport.json. Aucun appel réseau tiers.
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const base = process.env.E2E_URL || 'http://127.0.0.1:8080';
const out = process.argv[2] || 'artifacts/ihm';
mkdirSync(out, { recursive: true });
const report = [];
const keys = s => s.split(' ').map(k => ({ R: 'ArrowRight', L: 'ArrowLeft', U: 'ArrowUp', D: 'ArrowDown' })[k]);
const press = async (page, list) => { for (const k of list) await page.keyboard.press(k); };
const statusMatches = (page, re) => page.waitForFunction(src => new RegExp(src).test(document.getElementById('status').textContent), re.source);

// Mesures de mise en page : tout ce qui est visible doit tenir dans la page et ne pas être rogné.
function audit() {
  const doc = document.documentElement;
  const visible = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden'; };
  const name = el => el.id ? '#' + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '');
  const clipped = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!visible(el) || el.closest('[aria-hidden="true"], svg, canvas, .sr-only')) continue;
    const s = getComputedStyle(el);
    const hides = /hidden|clip/.test(s.overflowX) || /hidden|clip/.test(s.overflowY);
    if (hides && (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1) && el.textContent.trim()) clipped.push(name(el));
    if (s.textOverflow === 'ellipsis' && el.scrollWidth > el.clientWidth + 1) clipped.push(name(el) + ' (ellipse)');
  }
  // Contrôles interactifs visibles mais hors de la zone de défilement ou couverts par un autre élément.
  // Derrière une modale ouverte, la page est inerte : seuls les contrôles de la modale comptent.
  const covered = [], modal = document.querySelector('dialog[open]');
  for (const el of document.querySelectorAll('button, input, a[href], select, [tabindex]')) {
    if (!visible(el) || el.closest('dialog:not([open])') || (modal && !modal.contains(el))) continue;
    const r = el.getBoundingClientRect();
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) continue;    // hors écran : atteignable par défilement
    const top = document.elementFromPoint(x, y);
    if (top && top !== el && !el.contains(top)) covered.push(name(el) + ' sous ' + name(top));
  }
  const canvas = document.getElementById('world');
  const ratio = canvas && canvas.clientWidth ? +(canvas.clientWidth / canvas.clientHeight).toFixed(3) : null;
  const rect = canvas?.getBoundingClientRect();
  return {
    viewport: innerWidth + 'x' + innerHeight,
    horizontalScroll: doc.scrollWidth > doc.clientWidth,
    pageHeight: doc.scrollHeight,
    clipped: [...new Set(clipped)],
    covered,
    canvas: canvas && canvas.clientWidth ? { css: Math.round(rect.width) + 'x' + Math.round(rect.height), ratio, bottom: Math.round(rect.bottom), inViewport: rect.bottom <= innerHeight + 1 } : null,
    renderer: document.body.dataset.renderer || null
  };
}
async function shot(page, file, { fullPage = false } = {}) {
  await page.waitForTimeout(250);
  await page.screenshot({ path: `${out}/${file}.png`, fullPage });
  const a = await page.evaluate(audit);
  report.push({ capture: file, ...a });
  const flags = [a.horizontalScroll && 'SCROLL-H', a.clipped.length && 'ROGNÉ:' + a.clipped.join(','), a.covered.length && 'COUVERT:' + a.covered.join(',')].filter(Boolean);
  console.log((flags.length ? 'WARN ' : 'ok   ') + file + ' ' + a.viewport + (a.canvas ? ' canvas ' + a.canvas.css + (a.canvas.inViewport ? '' : ' (dépasse la fenêtre)') : '') + ' ' + flags.join(' '));
}
async function session(viewport, query, fn, { args = [] } = {}) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true, args });
  try {
    const context = await browser.newContext({ viewport });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    // Aucune ressource tierce : toute requête doit viser l'origine du jeu (data: et blob: exceptés).
    page.on('request', r => { const u = r.url(); if (!u.startsWith(base) && !/^(data|blob):/.test(u)) errors.push('requête tierce : ' + u); });
    await page.goto(base + '/' + query);
    await page.waitForFunction(() => document.body.dataset.renderer);
    await fn(page, context);
    if (errors.length) throw Error('Erreurs JS : ' + errors.join(' | '));
  } finally { await browser.close(); }
}
async function join(page, name = 'Aldric ' + String(Date.now()).slice(-4)) {
  await page.fill('#name', name);
  await page.click('#join button');
  await page.locator('#play').waitFor({ state: 'visible' });
  await page.waitForFunction(() => window.__guildopsRender);
}
async function welcome(page) {
  await press(page, keys('R R D D D'));
  await page.waitForFunction(() => !document.getElementById('accept').disabled);
  await page.click('#accept');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Parle au maître de guilde');
  await page.click('#talk');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Quête terminée');
}
async function openBoard(page) { await page.click('#open-board'); await page.locator('#lore-board').waitFor({ state: 'visible' }); }
async function closeDialog(page) { await page.keyboard.press('Escape'); await page.waitForFunction(() => !document.querySelector('dialog[open]')); }
async function interact(page, label) {
  await page.waitForFunction(l => { const b = document.getElementById('interact'); return !b.disabled && b.textContent === l; }, label);
  await page.click('#interact');
}

for (const [w, h] of [[1366, 768], [1920, 1080]]) {
  const tag = w + 'x' + h;
  await session({ width: w, height: h }, '?renderer=3d', async page => {
    await shot(page, tag + '-01-accueil');
    await join(page);
    await statusMatches(page, /Bienvenue/);
    await page.waitForTimeout(600);
    await shot(page, tag + '-02-jeu-arrivee');
    await welcome(page);
    await shot(page, tag + '-03-accueil-termine');
    await openBoard(page);
    await shot(page, tag + '-04-tableau-contrats');
    await page.locator('#lore-board [data-contract="golem-de-maintenance"] button').click();
    await statusMatches(page, /Contrat accepté/);
    await closeDialog(page);
    await press(page, keys('D R R R'));
    await interact(page, 'Inspecter le golem');
    await statusMatches(page, /mécanisme bloqué/);
    await shot(page, tag + '-05-golem-inspecte');
    await press(page, keys('D R R R R R'));   // (6,5) → (11,6), à côté de Gérard (atelier)
    await interact(page, 'Parler à Gérard');
    await statusMatches(page, /Voilà le truc/);
    await shot(page, tag + '-06-piece-recue-inventaire');
    await page.click('#open-registry');
    await page.locator('#lore-registry').waitFor({ state: 'visible' });
    await shot(page, tag + '-07-registre');
    await closeDialog(page);
    // Panne d'API simulée côté navigateur : l'action échoue, l'état confirmé reste affiché.
    await press(page, keys('L L L L'));       // (11,6) → (7,6), à côté du golem
    await page.route('**/api/**', r => r.abort());
    await interact(page, 'Réparer le golem');
    await statusMatches(page, /^Action non confirmée/);
    await shot(page, tag + '-08-panne-api');
    await page.unroute('**/api/**');
    await interact(page, 'Réparer le golem');
    await statusMatches(page, /Insigne de maintenance reçu/);
    await shot(page, tag + '-09-golem-repare');
    await page.reload();
    await page.waitForFunction(() => document.getElementById('status').textContent === 'Session retrouvée.');
    await page.waitForTimeout(600);
    await shot(page, tag + '-10-session-retrouvee');
    // Reconnexion avec API indisponible : pas de faux état connecté.
    await page.route('**/api/**', r => r.abort());
    await page.reload();
    await page.waitForFunction(() => /indisponible/.test(document.getElementById('status').textContent));
    await shot(page, tag + '-11-reconnexion-impossible');
  });
}
await session({ width: 1366, height: 768 }, '?renderer=2d', async page => {
  await join(page);
  await welcome(page);
  await shot(page, '1366x768-12-jeu-2d');
});
await session({ width: 1366, height: 768 }, '', async page => {
  await join(page);
  await shot(page, '1366x768-13-fallback-webgl');
}, { args: ['--disable-webgl', '--disable-3d-apis'] });
await session({ width: 1366, height: 768 }, '', async (page) => {
  await page.route('**/api/players', r => r.abort());
  await page.fill('#name', 'Erreur');
  await page.click('#join button');
  await page.waitForFunction(() => document.getElementById('status').textContent.length > 0);
  await shot(page, '1366x768-14-accueil-erreur');
});
// Clavier seul : focus visible, Entrée pour rejoindre, Échap ferme et rend le focus, pas de déplacement sous une modale.
const checks = {};
await session({ width: 1366, height: 768 }, '?renderer=3d', async page => {
  await page.keyboard.press('Tab');
  checks.premierFocus = await page.evaluate(() => document.activeElement.id);
  await page.keyboard.type('Clavier Seul');
  await shot(page, '1366x768-15-focus-clavier-accueil');
  await page.keyboard.press('Enter');
  await page.locator('#play').waitFor({ state: 'visible' });
  await page.focus('#open-board');
  await shot(page, '1366x768-16-focus-clavier-jeu');
  await page.keyboard.press('Enter');
  await page.locator('#lore-board').waitFor({ state: 'visible' });
  await press(page, keys('L L'));                        // ignoré : dialogue modal ouvert
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => !document.querySelector('dialog[open]'));
  checks.focusApresEchap = await page.evaluate(() => document.activeElement.id);
  await press(page, keys('R R D D D'));                  // trajet exact vers le maître de guilde
  checks.deplacementBloqueSousModale = await page.evaluate(() => !document.getElementById('accept').disabled);
  await page.focus('#accept');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.getElementById('quest').textContent === 'Parle au maître de guilde');
  checks.actionAuClavier = true;
  if (checks.premierFocus !== 'name' || checks.focusApresEchap !== 'open-board' || !checks.deplacementBloqueSousModale) throw Error('Clavier : ' + JSON.stringify(checks));
  console.log('ok   clavier ' + JSON.stringify(checks));
});
await session({ width: 360, height: 740 }, '?renderer=3d', async page => {
  await shot(page, '360-01-accueil', { fullPage: true });
  await join(page);
  await welcome(page);
  await shot(page, '360-02-jeu', { fullPage: true });
  await openBoard(page);
  await shot(page, '360-03-tableau');
  await closeDialog(page);
});
// Zoom 200 % ≈ fenêtre CSS de 683 px de large à DPR 2.
await session({ width: 683, height: 384 }, '?renderer=3d', async page => {
  await shot(page, 'zoom200-01-accueil', { fullPage: true });
  await join(page);
  await shot(page, 'zoom200-02-jeu', { fullPage: true });
});
writeFileSync(out + '/rapport.json', JSON.stringify({ clavier: checks, captures: report }, null, 2) + '\n');
const bad = report.filter(r => r.horizontalScroll || r.clipped.length || r.covered.length);
console.log(bad.length ? `ATTENTION : ${bad.length} capture(s) avec défaut de mise en page` : 'Aucun défaut de mise en page détecté');
