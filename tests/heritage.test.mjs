import test from 'node:test';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { makeServer } from '../src/server.mjs';
import { world } from '../src/domain.mjs';
import { CATEGORIES, CONTRACTS, HEROES, SOURCE } from '../public/lore/heritage.js';
import { RESIDENTS } from '../public/render/scene-model.js';

test('héritage : 12 personnages, champs narratifs seulement, IDs uniques', () => {
  assert.equal(HEROES.length, 12);
  assert.equal(new Set(HEROES.map(h => h.id)).size, 12);
  for (const h of HEROES) {
    assert.deepEqual(Object.keys(h).sort(), ['accessory', 'id', 'line', 'mmoRole', 'name', 'role'], h.id);
    for (const v of Object.values(h)) assert.ok(typeof v === 'string' && v.trim(), h.id);
  }
  assert.ok(HEROES.some(h => h.id === 'jean-michel-sre' && h.name === 'Jean-Michel SRE'));
  assert.ok(HEROES.some(h => h.id === 'zelie-cloudops' && h.name === 'Zélie CloudOps'), 'accents conservés');
});

test('héritage : 20 contrats en lecture seule, sans règle chiffrée ni quête jouable', () => {
  assert.equal(CONTRACTS.length, 20);
  assert.equal(new Set(CONTRACTS.map(c => c.id)).size, 20);
  for (const c of CONTRACTS) {
    assert.deepEqual(Object.keys(c).sort(), ['category', 'description', 'id', 'title'], c.id);
    assert.ok(CATEGORIES[c.category], c.id);
  }
  assert.ok(!CONTRACTS.some(c => c.id === world.quest.id), 'welcome reste hors catalogue historique');
  const count = k => CONTRACTS.filter(c => c.category === k).length;
  assert.deepEqual(Object.keys(CATEGORIES).map(count), [4, 5, 5, 4, 2]);
  assert.match(SOURCE.revision, /^[0-9a-f]{40}$/);
  for (const f of Object.values(SOURCE.files)) assert.match(f.sha256, /^[0-9a-f]{64}$/);
});

test('héritage : habitants décoratifs connus, hors plateau, loin du PNJ et de l’apparition', () => {
  const ids = new Set(HEROES.map(h => h.id));
  assert.deepEqual(RESIDENTS.map(r => r.id), ['jean-michel-sre', 'zelie-cloudops', 'gaston-finops'], 'Gérard est passé sur le plateau (docs/18)');
  assert.ok(world.places.some(p => p.id === 'gerard-dev' && ids.has(p.id)));
  for (const r of RESIDENTS) {
    assert.ok(ids.has(r.id), r.id);
    const inside = r.x > -0.5 && r.y > -0.5 && r.x < world.size - 0.5 && r.y < world.size - 0.5;
    assert.ok(!inside, r.id + ' ne doit occuper aucune case jouable');
    assert.equal(r.tunic.length, 3);
  }
});

test('HTTP : modules narratifs servis en liste blanche, welcome inchangé, seul le golem exposé en plus', async t => {
  const server = makeServer(); server.listen(0, '127.0.0.1'); await once(server, 'listening');
  t.after(() => new Promise(resolve => server.close(resolve)));
  const base = 'http://127.0.0.1:' + server.address().port;
  for (const path of ['/lore/heritage.js', '/lore/lore-ui.js']) {
    const res = await fetch(base + path);
    assert.equal(res.status, 200, path);
    assert.match(res.headers.get('content-type'), /^text\/javascript/, path);
  }
  for (const path of ['/lore/', '/lore/../src/domain.mjs', '/lore/heritage.json']) assert.equal((await fetch(base + path)).status, 404, path);
  const created = await (await fetch(base + '/api/players', { method: 'POST', body: JSON.stringify({ name: 'Archiviste' }) })).json();
  const quests = await (await fetch(base + '/api/quests', { headers: { Authorization: 'Bearer ' + created.token } })).json();
  assert.deepEqual(quests.map(q => q.id), ['welcome', 'golem-de-maintenance'], 'seul le contrat implémenté est exposé (docs/18)');
  assert.ok(CONTRACTS.some(c => c.id === quests[1].id && c.title === quests[1].title && c.description === quests[1].description), 'titre et description d’origine');
});
