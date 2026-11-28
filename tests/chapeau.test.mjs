// Quête « Le chapeau du maire » (fiche formateur docs/quetes/chapeau-du-maire.md) : domaine pur, HTTP
// (stockage volatile) et apparence personnelle. PostgreSQL : tests/postgres-chapeau.test.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { applyAction, createGame, world } from '../src/domain.mjs';
import { ITEMS, PLACES, QUESTS } from '../src/quests.mjs';
import { makeServer } from '../src/server.mjs';
import { frameFrom } from '../public/render/scene-model.js';

const HAT = 'chapeau-du-maire', GOLEM = 'golem-de-maintenance';
const STEPS = [['talk', 'alice-ux'], ['inspect', 'arbre-chapeau'], ['use', 'arbre-chapeau'], ['use', 'maire']];
const welcome = (g, t) => { g.action(t, 'w1', 'accept', 'welcome'); g.action(t, 'w2', 'talk', 'guildmaster'); };
const play = (g, t, n, prefix = 's') => STEPS.slice(0, n).map(([a, target], i) => g.action(t, prefix + i, a, target));

test('chapeau : définition — mêmes types d’action que le golem, objets connus, titre d’origine', () => {
  const q = QUESTS.find(x => x.id === HAT);
  assert.equal(q.title, 'Le chapeau du maire');
  assert.equal(q.description, 'Le chapeau du maire est dans un arbre. Le maire aussi, un peu.');
  assert.deepEqual(q.requires, ['welcome'], 'aucun autre contrat requis');
  assert.deepEqual(q.steps.map(s => [s.action, s.target]), STEPS);
  assert.equal(q.reward, 'badge-chapelier');
  assert.deepEqual(q.steps[2].effects, { grant: { 'chapeau-maire': 1 } });
  assert.deepEqual(q.steps[3].effects, { consume: { 'chapeau-maire': 1 }, grant: { 'badge-chapelier': 1 } });
  assert.match(q.steps[0].message, /Il veut son chapeau\. Il n'a rien demandé pour l'arbre\./, 'réplique de la fiche');
  const actions = new Set(QUESTS.flatMap(x => x.steps.map(s => s.action)));
  assert.deepEqual([...actions].sort(), ['inspect', 'talk', 'use'], 'aucun nouveau type d’action');
  assert.ok(ITEMS['chapeau-maire'] && ITEMS['badge-chapelier']);
  for (const id of ['alice-ux', 'arbre-chapeau', 'maire']) assert.ok(PLACES.some(p => p.id === id), id);
});

test('chapeau : parcours complet dans l’ordre, chapeau gagné puis retiré, insigne unique', () => {
  const g = createGame(), { token } = g.create('Chapelier');
  assert.deepEqual(g.get(token).quests[HAT], { status: 'locked', step: 0, total: 4 });
  assert.throws(() => g.action(token, 'a0', 'accept', HAT), { status: 409, message: /accueil/ });
  welcome(g, token);
  assert.equal(g.get(token).quests[HAT].status, 'available');
  assert.match(g.action(token, 'a1', 'accept', HAT).message, /Alice/);
  const [alice, seen, taken, given] = play(g, token, 4);
  assert.match(alice.message, /Il veut son chapeau/);
  assert.deepEqual(alice.player.quests[HAT], { status: 'active', step: 1, total: 4 });
  assert.match(seen.message, /depuis le sol/);
  assert.deepEqual(seen.player.inventory, { 'badge-guilde': 1 }, 'repérer ne donne rien');
  assert.deepEqual(taken.player.inventory, { 'badge-guilde': 1, 'chapeau-maire': 1 });
  assert.deepEqual(given.player.quests[HAT], { status: 'complete', step: 4, total: 4 });
  assert.deepEqual(given.player.inventory, { 'badge-guilde': 1, 'badge-chapelier': 1 }, 'chapeau retiré (ligne supprimée), insigne reçu');
  assert.match(given.message, /Insigne du chapelier/);
  assert.equal(given.player.quest, 'complete', 'welcome intact');
  assert.equal(given.player.quests[GOLEM].status, 'available', 'golem non touché');
  assert.throws(() => g.action(token, 'a2', 'accept', HAT), { status: 409, message: /déjà terminé/ }, 'une occurrence par joueur');
});

test('chapeau : refus hors ordre, mauvaise cible, contrat non accepté — sans mutation', () => {
  const g = createGame(), { token } = g.create('Pressé');
  welcome(g, token);
  assert.throws(() => g.action(token, 'x0', 'talk', 'alice-ux'), { status: 409, message: /Accepte d'abord le contrat « Le chapeau du maire »/ });
  g.action(token, 'a', 'accept', HAT);
  const before = g.get(token);
  assert.throws(() => g.action(token, 'x1', 'use', 'arbre-chapeau'), { status: 409, message: /Interroge Alice/ });
  assert.throws(() => g.action(token, 'x2', 'use', 'maire'), { status: 409 }, 'livraison avant d’avoir le chapeau');
  assert.throws(() => g.action(token, 'x3', 'talk', 'maire'), { status: 400 }, 'action inconnue sur le maire');
  assert.throws(() => g.action(token, 'x4', 'inspect', 'alice-ux'), { status: 400 });
  assert.deepEqual(g.get(token), before, 'aucun refus ne modifie l’état');
  play(g, token, 2);
  assert.throws(() => g.action(token, 'x5', 'use', 'maire'), { status: 409, message: /Décroche le chapeau/ }, 'livraison sans objet refusée');
});

test('chapeau : livraison sans objet en poche → refus, état et inventaire inchangés', () => {
  // État incohérent fabriqué exprès (chapeau perdu à l'étape de livraison) : l'inventaire est vérifié.
  const state = { quest: 'complete', inventory: { 'badge-guilde': 1 }, progress: { [HAT]: { status: 'active', step: 3 } } };
  const before = structuredClone(state);
  assert.throws(() => applyAction(state, 'use', 'maire'), { status: 409, message: /Chapeau du maire/ });
  assert.deepEqual(state, before);
});

test('chapeau : rejeu idempotent de chaque étape, autre clé sans second chapeau ni second insigne', () => {
  const g = createGame(), { token } = g.create('Rejoueur');
  welcome(g, token);
  const steps = [['k-acc', 'accept', HAT], ...STEPS.map(([a, t], i) => ['k-' + i, a, t])];
  for (const [key, action, target] of steps) {
    const first = g.action(token, key, action, target);
    assert.deepEqual(g.action(token, key, action, target), first, 'rejeu identique ' + key);
    assert.throws(() => g.action(token, key, 'inspect', 'golem-mairie'), { status: 409 }, 'même clé, autre requête');
    assert.throws(() => g.action(token, key + '-autre', action, target), { status: 409 }, 'autre clé : pas de second effet');
  }
  assert.deepEqual(g.get(token).inventory, { 'badge-guilde': 1, 'badge-chapelier': 1 });
  // Un ancien résultat rejoué (chapeau en poche) n'est pas l'état courant.
  assert.equal(g.action(token, 'k-2', 'use', 'arbre-chapeau').player.inventory['chapeau-maire'], 1);
  assert.equal(g.get(token).inventory['chapeau-maire'], undefined);
});

test('chapeau : joueurs indépendants, chapeau décroché et rendu pour ce joueur seulement', () => {
  const g = createGame(), a = g.create('A').token, b = g.create('B').token;
  welcome(g, a); welcome(g, b);
  g.action(a, 'acc', 'accept', HAT); play(g, a, 3);
  const pa = g.get(a), pb = g.get(b);
  assert.equal(pb.quests[HAT].status, 'available');
  assert.equal(pb.inventory['chapeau-maire'], undefined);
  assert.throws(() => g.action(b, 'x', 'use', 'maire'), { status: 409 });
  const mine = new Set(['arbre-chapeau', 'maire']);   // le pont a aussi un état personnel : vérifié dans pont.test.mjs
  const look = p => Object.fromEntries(frameFrom(world, { x: 0, y: 0 }, p).places.filter(x => mine.has(x.id)).map(x => [x.id, x.done]));
  assert.deepEqual(look(pa), { 'arbre-chapeau': true, maire: false }, 'A : chapeau pris, pas encore rendu');
  assert.deepEqual(look(pb), { 'arbre-chapeau': false, maire: false }, 'B : chapeau toujours dans l’arbre');
  g.action(a, 's3', 'use', 'maire');
  assert.deepEqual(look(g.get(a)), { 'arbre-chapeau': true, maire: true });
  assert.deepEqual(look(g.get(b)), { 'arbre-chapeau': false, maire: false });
});

test('chapeau et golem en cours ensemble : progressions indépendantes', () => {
  const g = createGame(), { token } = g.create('Polyvalent');
  welcome(g, token);
  g.action(token, 'g0', 'accept', GOLEM); g.action(token, 'h0', 'accept', HAT);
  g.action(token, 'g1', 'inspect', 'golem-mairie');
  g.action(token, 'h1', 'talk', 'alice-ux');
  g.action(token, 'g2', 'talk', 'gerard-dev');
  const p = g.get(token);
  assert.deepEqual([p.quests[GOLEM].step, p.quests[HAT].step], [2, 1]);
  assert.deepEqual(p.inventory, { 'badge-guilde': 1, 'piece-golem': 1 });
});

test('HTTP : contrat chapeau par les routes existantes, étiquette de métrique bornée', async t => {
  const server = makeServer(); server.listen(0, '127.0.0.1'); await once(server, 'listening');
  t.after(() => new Promise(r => server.close(r)));
  const base = 'http://127.0.0.1:' + server.address().port;
  const w = await (await fetch(base + '/api/world')).json();
  const def = w.quests.find(q => q.id === HAT);
  assert.deepEqual(def.steps.map(s => s.target), STEPS.map(s => s[1]));
  assert.equal(def.steps[0].message, undefined, 'messages de résultat non exposés d’avance');
  assert.equal(w.items['badge-chapelier'], 'Insigne du chapelier');
  const { token } = await (await fetch(base + '/api/players', { method: 'POST', body: JSON.stringify({ name: 'Http' }) })).json();
  const auth = { Authorization: 'Bearer ' + token };
  const post = (path, key, body) => fetch(base + path, { method: 'POST', headers: { ...auth, 'Idempotency-Key': key }, ...(body ? { body: JSON.stringify(body) } : {}) });
  assert.equal((await post('/api/quests/' + HAT + '/accept', 'h0')).status, 409, 'verrouillé avant l’accueil');
  await post('/api/quests/welcome/accept', 'w1'); await post('/api/interactions', 'w2', { action: 'talk', target: 'guildmaster' });
  assert.equal((await post('/api/quests/' + HAT + '/accept', 'h1')).status, 200);
  const early = await post('/api/interactions', 'h2', { action: 'use', target: 'maire' });
  assert.equal(early.status, 409);
  assert.match((await early.json()).error, /Interroge Alice/);
  for (const [i, [action, target]] of STEPS.entries())
    assert.equal((await post('/api/interactions', 'p' + i, { action, target })).status, 200, action + ' ' + target);
  const quests = await (await fetch(base + '/api/quests', { headers: auth })).json();
  const q = quests.find(x => x.id === HAT);
  assert.deepEqual({ status: q.status, step: q.step, total: q.total }, { status: 'complete', step: 4, total: 4 });
  assert.deepEqual(await (await fetch(base + '/api/inventory', { headers: auth })).json(), { 'badge-guilde': 1, 'badge-chapelier': 1 });
  const metrics = await (await fetch(base + '/metrics')).text();
  assert.match(metrics, /route="\/api\/quests\/chapeau-du-maire\/accept",status="200"\} 1/);
  assert.equal((await fetch(base + '/models/PR_MayorHat.glb')).headers.get('content-type'), 'model/gltf-binary');
});
