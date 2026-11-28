// Quête « Le pont qui grince » (fiche formateur docs/quetes/pont-qui-grince.md) : domaine pur, HTTP
// (stockage volatile), apparence personnelle et collisions. PostgreSQL : tests/postgres-pont.test.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { applyAction, createGame, world } from '../src/domain.mjs';
import { ITEMS, PLACES, QUESTS, validateQuests } from '../src/quests.mjs';
import { makeServer } from '../src/server.mjs';
import { frameFrom } from '../public/render/scene-model.js';
import { MAP_ROWS, RESIDENTS, isSolid, shortestPath, tileAt } from '../public/render/village-map.js';

const BRIDGE = 'pont-qui-grince', HAT = 'chapeau-du-maire', GOLEM = 'golem-de-maintenance';
const STEPS = [['inspect', 'pont'], ['talk', 'archibald-platform'], ['use', 'depot-bois'], ['use', 'pont']];
const welcome = (g, t) => { g.action(t, 'w1', 'accept', 'welcome'); g.action(t, 'w2', 'talk', 'guildmaster'); };
const play = (g, t, n, prefix = 's') => STEPS.slice(0, n).map(([a, target], i) => g.action(t, prefix + i, a, target));
const BAG = { 'badge-guilde': 1 };

test('pont : définition — mêmes types d’action et effets que golem et chapeau, titre d’origine', () => {
  const q = QUESTS.find(x => x.id === BRIDGE);
  assert.equal(q.title, 'Le pont qui grince');
  assert.equal(q.description, 'Le pont grince à chaque pas. Les trolls se plaignent du bruit.', 'description du catalogue d’origine');
  assert.deepEqual(q.requires, ['welcome'], 'aucun autre contrat requis');
  assert.deepEqual(q.steps.map(s => [s.action, s.target]), STEPS);
  assert.equal(q.reward, 'badge-pont');
  assert.deepEqual(q.steps.map(s => s.effects), [undefined, undefined, { grant: { 'lot-fixations': 1 } }, { consume: { 'lot-fixations': 1 }, grant: { 'badge-pont': 1 } }]);
  assert.match(q.steps[1].message, /On pourrait standardiser tous les ponts du royaume\. Ou commencer par resserrer celui-ci\./, 'réplique de la fiche');
  assert.deepEqual([...new Set(QUESTS.flatMap(x => x.steps.map(s => s.action)))].sort(), ['inspect', 'talk', 'use'], 'aucun nouveau type d’action');
  assert.deepEqual([ITEMS['lot-fixations'], ITEMS['badge-pont']], ['Lot de fixations', 'Insigne du pont']);
  const pont = PLACES.find(p => p.id === 'pont');
  assert.deepEqual(pont.doneAt, { quest: BRIDGE, step: 4 }, 'pont silencieux seulement une fois la quête terminée');
  // Fiche de rencontre servie par les données : validée au démarrage (forme [avant, après]).
  assert.throws(() => validateQuests(QUESTS, [...PLACES.filter(p => p.id !== 'pont'), { ...pont, card: { role: ['seul'], line: ['a', 'b'] } }]), /card invalide/);
});

test('pont : parcours complet dans l’ordre, lot gagné puis consommé, insigne unique', () => {
  const g = createGame(), { token } = g.create('Charpentier');
  assert.deepEqual(g.get(token).quests[BRIDGE], { status: 'locked', step: 0, total: 4 });
  assert.throws(() => g.action(token, 'a0', 'accept', BRIDGE), { status: 409, message: /accueil/ });
  welcome(g, token);
  assert.equal(g.get(token).quests[BRIDGE].status, 'available');
  assert.match(g.action(token, 'a1', 'accept', BRIDGE).message, /pont de la mare/);
  const [seen, plan, taken, fixed] = play(g, token, 4);
  assert.match(seen.message, /fixations, desserrées/);
  assert.deepEqual(seen.player.inventory, BAG, 'inspecter ne donne rien');
  assert.match(plan.message, /Archibald : « On pourrait standardiser/);
  assert.deepEqual(plan.player.inventory, BAG, 'le plan est un conseil, pas un objet');
  assert.deepEqual(taken.player.inventory, { ...BAG, 'lot-fixations': 1 });
  assert.deepEqual(taken.player.quests[BRIDGE], { status: 'active', step: 3, total: 4 });
  assert.deepEqual(fixed.player.quests[BRIDGE], { status: 'complete', step: 4, total: 4 });
  assert.deepEqual(fixed.player.inventory, { ...BAG, 'badge-pont': 1 }, 'lot consommé (ligne supprimée), insigne reçu');
  assert.match(fixed.message, /ne grince plus.*Insigne du pont reçu/);
  assert.equal(fixed.player.quest, 'complete', 'welcome intact');
  assert.deepEqual([fixed.player.quests[GOLEM].status, fixed.player.quests[HAT].status], ['available', 'available'], 'autres contrats non touchés');
  assert.throws(() => g.action(token, 'a2', 'accept', BRIDGE), { status: 409, message: /déjà terminé/ }, 'une occurrence par joueur');
});

test('pont : réparation sans lot refusée, hors ordre refusé, contrat non accepté — sans mutation', () => {
  const g = createGame(), { token } = g.create('Pressé');
  welcome(g, token);
  assert.throws(() => g.action(token, 'x0', 'inspect', 'pont'), { status: 409, message: /Accepte d'abord le contrat « Le pont qui grince »/ });
  g.action(token, 'a', 'accept', BRIDGE);
  const before = g.get(token);
  assert.throws(() => g.action(token, 'x1', 'use', 'pont'), { status: 409, message: /Pas maintenant\. Objectif : Inspecte le pont/ }, 'réparer avant d’inspecter');
  assert.throws(() => g.action(token, 'x2', 'use', 'depot-bois'), { status: 409 }, 'lot avant le plan');
  assert.throws(() => g.action(token, 'x3', 'talk', 'pont'), { status: 400 }, 'action inconnue sur le pont');
  assert.throws(() => g.action(token, 'x4', 'inspect', 'depot-bois'), { status: 400 });
  assert.deepEqual(g.get(token), before, 'aucun refus ne modifie l’état');
  play(g, token, 2);
  assert.throws(() => g.action(token, 'x5', 'use', 'pont'), { status: 409, message: /Prends un lot de fixations/ }, 'réparation sans lot refusée');
  assert.deepEqual(g.get(token).inventory, BAG);
});

test('pont : réparation à la bonne étape mais lot absent → refus, état et inventaire inchangés', () => {
  // État incohérent fabriqué exprès (lot perdu à l'étape de réparation) : l'inventaire est vérifié.
  const state = { quest: 'complete', inventory: { ...BAG }, progress: { [BRIDGE]: { status: 'active', step: 3 } } };
  const before = structuredClone(state);
  assert.throws(() => applyAction(state, 'use', 'pont'), { status: 409, message: /Il te manque : Lot de fixations/ });
  assert.deepEqual(state, before);
});

test('pont : rejeu idempotent de chaque étape, autre clé sans second lot ni second insigne', () => {
  const g = createGame(), { token } = g.create('Rejoueur');
  welcome(g, token);
  for (const [key, action, target] of [['k-acc', 'accept', BRIDGE], ...STEPS.map(([a, t], i) => ['k-' + i, a, t])]) {
    const first = g.action(token, key, action, target);
    assert.deepEqual(g.action(token, key, action, target), first, 'rejeu identique ' + key);
    assert.throws(() => g.action(token, key, 'inspect', 'golem-mairie'), { status: 409 }, 'même clé, autre requête');
    assert.throws(() => g.action(token, key + '-autre', action, target), { status: 409 }, 'autre clé : pas de second effet');
  }
  assert.deepEqual(g.get(token).inventory, { ...BAG, 'badge-pont': 1 });
  assert.equal(g.action(token, 'k-2', 'use', 'depot-bois').player.inventory['lot-fixations'], 1, 'ancien résultat rejoué');
  assert.equal(g.get(token).inventory['lot-fixations'], undefined, 'pas de lot recréé');
});

test('pont : apparence silencieuse pour ce joueur seulement, aucune cible ne bouge', () => {
  const g = createGame(), a = g.create('A').token, b = g.create('B').token;
  welcome(g, a); welcome(g, b);
  g.action(a, 'acc', 'accept', BRIDGE);
  const look = p => frameFrom(world, { x: 0, y: 0 }, p).places.find(x => x.id === 'pont');
  play(g, a, 3);
  assert.equal(look(g.get(a)).done, false, 'lot en poche : le pont grince encore');
  assert.equal(look(g.get(a)).marker, true, 'repère sur le pont (étape 4)');
  g.action(a, 's3', 'use', 'pont');
  assert.equal(look(g.get(a)).done, true, 'A : pont silencieux');
  assert.equal(look(g.get(b)).done, false, 'B : le pont grince toujours');
  assert.equal(g.get(b).quests[BRIDGE].status, 'available');
  // Positions identiques quel que soit l'état : rien ne s'ouvre ni ne se ferme.
  const positions = p => frameFrom(world, { x: 0, y: 0 }, p).places.map(x => [x.id, x.x, x.y]);
  assert.deepEqual(positions(g.get(a)), positions(g.get(b)));
});

test('pont : enjambe la mare sans changer de collision, hors trajet d’accueil, cibles atteignables', () => {
  const pont = PLACES.find(p => p.id === 'pont'), depot = PLACES.find(p => p.id === 'depot-bois');
  assert.equal(tileAt(pont.x, pont.y), '.', 'pied du pont sur l’herbe (case déjà praticable)');
  for (let y = pont.y - 3; y < pont.y; y++) assert.equal(tileAt(pont.x, y), 'W', 'portée au-dessus de l’eau (' + pont.x + ',' + y + ')');
  assert.ok(!isSolid(pont.x, pont.y - 4), 'arrivée nord sur une case praticable');
  assert.equal(MAP_ROWS.join('').split('W').length - 1, 8, 'la mare garde ses huit cases');
  const blocked = new Set([world.npc, ...world.places, ...RESIDENTS].map(p => p.x + ',' + p.y));
  for (const t of [pont, depot, PLACES.find(p => p.id === 'archibald-platform')]) {
    const path = shortestPath(world.spawn, q => Math.abs(q.x - t.x) + Math.abs(q.y - t.y) === 1, blocked);
    assert.ok(path && path.length <= 30, t.id + ' atteignable (' + path?.length + ' pas)');
  }
});

test('pont, chapeau et golem en cours ensemble : progressions indépendantes', () => {
  const g = createGame(), { token } = g.create('Polyvalent');
  welcome(g, token);
  for (const [k, q] of [['g', GOLEM], ['h', HAT], ['p', BRIDGE]]) g.action(token, k, 'accept', q);
  g.action(token, 'g1', 'inspect', 'golem-mairie');
  g.action(token, 'p1', 'inspect', 'pont');
  g.action(token, 'g2', 'talk', 'gerard-dev');
  g.action(token, 'p2', 'talk', 'archibald-platform');
  g.action(token, 'p3', 'use', 'depot-bois');
  const p = g.get(token);
  assert.deepEqual([p.quests[GOLEM].step, p.quests[HAT].step, p.quests[BRIDGE].step], [2, 0, 3]);
  assert.deepEqual(p.inventory, { ...BAG, 'piece-golem': 1, 'lot-fixations': 1 });
});

test('HTTP : contrat pont par les routes existantes, GLB servi, étiquette de métrique bornée', async t => {
  const server = makeServer(); server.listen(0, '127.0.0.1'); await once(server, 'listening');
  t.after(() => new Promise(r => server.close(r)));
  const base = 'http://127.0.0.1:' + server.address().port;
  const w = await (await fetch(base + '/api/world')).json();
  const def = w.quests.find(q => q.id === BRIDGE);
  assert.deepEqual(def.steps.map(s => s.target), STEPS.map(s => s[1]));
  assert.equal(def.steps[1].message, undefined, 'messages de résultat non exposés d’avance');
  assert.equal(w.items['lot-fixations'], 'Lot de fixations');
  assert.deepEqual(w.places.find(p => p.id === 'pont').card.role, ['Fixations desserrées', 'Fixations resserrées']);
  const { token } = await (await fetch(base + '/api/players', { method: 'POST', body: JSON.stringify({ name: 'Http' }) })).json();
  const auth = { Authorization: 'Bearer ' + token };
  const post = (path, key, body) => fetch(base + path, { method: 'POST', headers: { ...auth, 'Idempotency-Key': key }, ...(body ? { body: JSON.stringify(body) } : {}) });
  assert.equal((await post('/api/quests/' + BRIDGE + '/accept', 'b0')).status, 409, 'verrouillé avant l’accueil');
  await post('/api/quests/welcome/accept', 'w1'); await post('/api/interactions', 'w2', { action: 'talk', target: 'guildmaster' });
  assert.equal((await post('/api/quests/' + BRIDGE + '/accept', 'b1')).status, 200);
  const early = await post('/api/interactions', 'b2', { action: 'use', target: 'pont' });
  assert.equal(early.status, 409);
  assert.match((await early.json()).error, /Inspecte le pont/);
  for (const [i, [action, target]] of STEPS.entries())
    assert.equal((await post('/api/interactions', 'p' + i, { action, target })).status, 200, action + ' ' + target);
  const q = (await (await fetch(base + '/api/quests', { headers: auth })).json()).find(x => x.id === BRIDGE);
  assert.deepEqual({ status: q.status, step: q.step, total: q.total }, { status: 'complete', step: 4, total: 4 });
  assert.deepEqual(await (await fetch(base + '/api/inventory', { headers: auth })).json(), { ...BAG, 'badge-pont': 1 });
  assert.match(await (await fetch(base + '/metrics')).text(), /route="\/api\/quests\/pont-qui-grince\/accept",status="200"\} 1/);
  const glb = await fetch(base + '/models/PR_Bridge.glb');
  assert.equal(glb.headers.get('content-type'), 'model/gltf-binary');
  assert.equal(Buffer.from(await glb.arrayBuffer()).subarray(0, 4).toString(), 'glTF');
});
