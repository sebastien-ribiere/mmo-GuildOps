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

test('héritage : les douze membres sont au village (maître de guilde, Gérard, Alice et Archibald cibles, huit habitants)', () => {
  const ids = new Set(HEROES.map(h => h.id));
  assert.ok(world.places.some(p => p.id === 'gerard-dev' && ids.has(p.id)), 'Gérard reste une cible de quête (docs/18)');
  assert.ok(world.places.some(p => p.id === 'alice-ux' && ids.has(p.id)), 'Alice est cible de « Le chapeau du maire »');
  assert.ok(world.places.some(p => p.id === 'archibald-platform' && ids.has(p.id)), 'Archibald est cible de « Le pont qui grince »');
  const present = ['prudence-productowner', ...world.places.filter(p => ids.has(p.id)).map(p => p.id), ...RESIDENTS.map(r => r.id)];
  assert.equal(present.length, 12, 'aucun membre en double');
  assert.deepEqual([...new Set(present)].sort(), [...ids].sort(), 'chaque membre a exactement une place');
  for (const r of RESIDENTS) {
    assert.ok(Number.isInteger(r.x) && Number.isInteger(r.y), r.id + ' sur une case entière');
    assert.ok(r.x >= 0 && r.y >= 0 && r.x < world.size && r.y < world.size, r.id + ' sur la carte');
    assert.equal(r.tunic.length, 3);
    assert.ok(r.spot, r.id + ' : lieu affiché');
  }
});

test('HTTP : modules narratifs servis en liste blanche, welcome inchangé, seules les quêtes implémentées exposées', async t => {
  const server = makeServer(); server.listen(0, '127.0.0.1'); await once(server, 'listening');
  t.after(() => new Promise(resolve => server.close(resolve)));
  const base = 'http://127.0.0.1:' + server.address().port;
  for (const path of ['/lore/heritage.js', '/lore/lore-ui.js', '/lore/encounters.js']) {
    const res = await fetch(base + path);
    assert.equal(res.status, 200, path);
    assert.match(res.headers.get('content-type'), /^text\/javascript/, path);
  }
  for (const path of ['/lore/', '/lore/../src/domain.mjs', '/lore/heritage.json']) assert.equal((await fetch(base + path)).status, 404, path);
  const created = await (await fetch(base + '/api/players', { method: 'POST', body: JSON.stringify({ name: 'Archiviste' }) })).json();
  const quests = await (await fetch(base + '/api/quests', { headers: { Authorization: 'Bearer ' + created.token } })).json();
  assert.deepEqual(quests.map(q => q.id), ['welcome', 'golem-de-maintenance', 'chapeau-du-maire', 'pont-qui-grince'], 'seuls les contrats implémentés sont exposés (docs/18, docs/19)');
  for (const q of quests.slice(1))
    assert.ok(CONTRACTS.some(c => c.id === q.id && c.title === q.title && c.description === q.description), q.id + ' : titre et description d’origine');
});
