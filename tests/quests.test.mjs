// Quête « Golem de maintenance » (docs/18 formateur) : domaine pur et HTTP, stockage volatile.
import test from 'node:test';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { applyAction, createGame, world } from '../src/domain.mjs';
import { QUESTS, PLACES, validateQuests } from '../src/quests.mjs';
import { makeServer } from '../src/server.mjs';

const GOLEM = 'golem-de-maintenance';
const welcome = (g, t) => { g.action(t, 'w1', 'accept', 'welcome'); g.action(t, 'w2', 'talk', 'guildmaster'); };

test('définitions : forme contrôlée, cibles sur la grille, hors trajet historique', () => {
  assert.equal(validateQuests(), true);
  assert.deepEqual(QUESTS.map(q => q.id), [GOLEM, 'chapeau-du-maire', 'pont-qui-grince'], 'golem, chapeau du maire, puis pont qui grince (une quête par PR)');
  assert.deepEqual(QUESTS[0].steps.map(s => s.action + ':' + s.target), ['inspect:golem-mairie', 'talk:gerard-dev', 'use:golem-mairie']);
  const historic = [[1, 1], [2, 1], [3, 1], [3, 2], [3, 3], [3, 4], [4, 4]];   // apparition → maître de guilde (E2E)
  for (const p of PLACES) {
    assert.ok(p.x >= 0 && p.y >= 0 && p.x < world.size && p.y < world.size, p.id + ' sur la grille');
    assert.ok(!historic.some(([x, y]) => x === p.x && y === p.y), p.id + ' hors trajet historique');
    assert.ok([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => {
      const x = p.x + dx, y = p.y + dy;
      return x >= 0 && y >= 0 && x < world.size && y < world.size && !PLACES.some(o => o.x === x && o.y === y);
    }), p.id + ' atteignable');
  }
  assert.throws(() => validateQuests([{ ...QUESTS[0], steps: [{ action: 'cast', target: 'golem-mairie' }] }]), /action ou cible/);
  assert.throws(() => validateQuests([{ ...QUESTS[0], steps: [{ action: 'use', target: 'golem-mairie', effects: { gold: { x: 1 } } }] }]), /effet non autorisé/);
  assert.throws(() => validateQuests([{ ...QUESTS[0], requires: ['inconnue'] }]), /prérequis/);
});

test('golem : parcours complet dans l’ordre, objets et insigne, welcome intact', () => {
  const g = createGame(), { token } = g.create('Mécano');
  assert.deepEqual(g.get(token).quests[GOLEM], { status: 'locked', step: 0, total: 3 });
  assert.throws(() => g.action(token, 'a0', 'accept', GOLEM), { status: 409, message: /accueil/ });
  welcome(g, token);
  assert.equal(g.get(token).quests[GOLEM].status, 'available');
  assert.equal(g.action(token, 'a1', 'accept', GOLEM).player.quests[GOLEM].status, 'active');
  const inspected = g.action(token, 's1', 'inspect', 'golem-mairie');
  assert.match(inspected.message, /mécanisme bloqué/);
  assert.deepEqual(inspected.player.quests[GOLEM], { status: 'active', step: 1, total: 3 });
  const part = g.action(token, 's2', 'talk', 'gerard-dev');
  assert.match(part.message, /Voilà le truc/);
  assert.deepEqual(part.player.inventory, { 'badge-guilde': 1, 'piece-golem': 1 });
  const done = g.action(token, 's3', 'use', 'golem-mairie');
  assert.deepEqual(done.player.quests[GOLEM], { status: 'complete', step: 3, total: 3 });
  assert.deepEqual(done.player.inventory, { 'badge-guilde': 1, 'badge-maintenance': 1 }, 'pièce consommée, ligne retirée');
  assert.equal(done.player.quest, 'complete');
});

test('golem : refus hors ordre, mauvaise cible, pièce manquante, contrat déjà pris — sans mutation', () => {
  const g = createGame(), { token } = g.create('Pressé');
  welcome(g, token);
  assert.throws(() => g.action(token, 'x1', 'inspect', 'golem-mairie'), { status: 409, message: /Accepte d'abord/ });
  g.action(token, 'a', 'accept', GOLEM);
  assert.throws(() => g.action(token, 'a-bis', 'accept', GOLEM), { status: 409, message: /déjà accepté/ });
  const before = g.get(token);
  assert.throws(() => g.action(token, 'x2', 'talk', 'gerard-dev'), { status: 409, message: /Inspecte le golem/ });
  assert.throws(() => g.action(token, 'x3', 'use', 'golem-mairie'), { status: 409 });
  assert.throws(() => g.action(token, 'x4', 'talk', 'golem-mairie'), { status: 400 }, 'cible invalide pour cette action');
  assert.throws(() => g.action(token, 'x5', 'inspect', 'tresor'), { status: 400 });
  assert.throws(() => g.action(token, 'x6', 'use', { id: 'golem-mairie' }), { status: 400 });
  assert.deepEqual(g.get(token), before, 'aucun refus ne modifie l’état');
});

test('golem : pièce manquante à la réparation → refus, état et inventaire inchangés', () => {
  // État incohérent fabriqué exprès (pièce perdue) : la transition vérifie l'inventaire, pas seulement l'étape.
  const state = { quest: 'complete', inventory: { 'badge-guilde': 1 }, progress: { [GOLEM]: { status: 'active', step: 2 } } };
  const before = structuredClone(state);
  assert.throws(() => applyAction(state, 'use', 'golem-mairie'), { status: 409, message: /Pièce de rechange/ });
  assert.deepEqual(state, before);
});

test('golem : rejeu idempotent de chaque étape, autre clé sans second gain', () => {
  const g = createGame(), { token } = g.create('Rejoueur');
  welcome(g, token);
  const steps = [['k-acc', 'accept', GOLEM], ['k-1', 'inspect', 'golem-mairie'], ['k-2', 'talk', 'gerard-dev'], ['k-3', 'use', 'golem-mairie']];
  for (const [key, action, target] of steps) {
    const first = g.action(token, key, action, target);
    assert.deepEqual(g.action(token, key, action, target), first, 'rejeu identique ' + key);
    assert.throws(() => g.action(token, key, 'inspect', 'tresor'), { status: 409 }, 'même clé, autre requête');
    assert.throws(() => g.action(token, key + '-autre', action, target), { status: 409 }, 'autre clé : pas de second effet');
  }
  const final = g.get(token);
  assert.deepEqual(final.inventory, { 'badge-guilde': 1, 'badge-maintenance': 1 });
  // Un ancien résultat rejoué n'est pas l'état courant : get() donne l'état réel.
  assert.equal(g.action(token, 'k-1', 'inspect', 'golem-mairie').player.quests[GOLEM].step, 1);
  assert.equal(g.get(token).quests[GOLEM].status, 'complete');
});

test('golem : joueurs indépendants', () => {
  const g = createGame(), a = g.create('A').token, b = g.create('B').token;
  welcome(g, a); welcome(g, b);
  g.action(a, '1', 'accept', GOLEM); g.action(a, '2', 'inspect', 'golem-mairie'); g.action(a, '3', 'talk', 'gerard-dev');
  assert.equal(g.get(b).quests[GOLEM].status, 'available');
  assert.equal(g.get(b).inventory['piece-golem'], undefined);
  assert.throws(() => g.action(b, '1', 'use', 'golem-mairie'), { status: 409 });
});

test('HTTP : contrat welcome inchangé, golem par routes additives, refus explicites', async t => {
  const server = makeServer(); server.listen(0, '127.0.0.1'); await once(server, 'listening');
  t.after(() => new Promise(r => server.close(r)));
  const base = 'http://127.0.0.1:' + server.address().port;
  const w = await (await fetch(base + '/api/world')).json();
  for (const k of ['size', 'spawn', 'npc', 'quest']) assert.deepEqual(w[k], JSON.parse(JSON.stringify(world[k])), 'champ historique ' + k);
  assert.deepEqual(w.places.map(p => p.id), ['gerard-dev', 'golem-mairie', 'alice-ux', 'arbre-chapeau', 'maire', 'archibald-platform', 'pont', 'depot-bois']);
  assert.equal(w.quests[0].steps[1].objective, 'Demande une pièce de rechange à Gérard Dev.');
  assert.equal(w.quests[0].steps[0].message, undefined, 'messages de résultat non exposés d’avance');

  const { token } = await (await fetch(base + '/api/players', { method: 'POST', body: JSON.stringify({ name: 'Http' }) })).json();
  const auth = { Authorization: 'Bearer ' + token };
  const post = (path, key, body) => fetch(base + path, { method: 'POST', headers: { ...auth, 'Idempotency-Key': key }, ...(body ? { body: JSON.stringify(body) } : {}) });
  let quests = await (await fetch(base + '/api/quests', { headers: auth })).json();
  assert.deepEqual(quests[0], { id: 'welcome', title: 'Bienvenue à la guilde', reward: 'badge-guilde', status: 'available' }, 'entrée welcome identique');
  assert.equal(quests[1].id, GOLEM); assert.equal(quests[1].status, 'locked');
  assert.equal((await post('/api/quests/' + GOLEM + '/accept', 'g0')).status, 409);
  assert.equal((await post('/api/quests/welcome/accept', 'w1')).status, 200);
  assert.equal((await post('/api/interactions', 'w2', { action: 'talk', target: 'guildmaster' })).status, 200);
  assert.equal((await post('/api/quests/' + GOLEM + '/accept', 'g1')).status, 200);
  assert.equal((await post('/api/quests/escorte-du-marchand/accept', 'g2')).status, 404, 'contrat historique non implémenté');
  assert.equal((await post('/api/interactions', 'g3', { action: 'accept', target: 'escorte-du-marchand' })).status, 400);
  assert.equal((await post('/api/interactions', 'g4', { action: 'use', target: 'golem-mairie' })).status, 409);
  for (const [key, action, target] of [['s1', 'inspect', 'golem-mairie'], ['s2', 'talk', 'gerard-dev'], ['s3', 'use', 'golem-mairie']])
    assert.equal((await post('/api/interactions', key, { action, target })).status, 200, action);
  quests = await (await fetch(base + '/api/quests', { headers: auth })).json();
  assert.deepEqual({ status: quests[1].status, step: quests[1].step, total: quests[1].total }, { status: 'complete', step: 3, total: 3 });
  assert.deepEqual(await (await fetch(base + '/api/inventory', { headers: auth })).json(), { 'badge-guilde': 1, 'badge-maintenance': 1 });
  const metrics = await (await fetch(base + '/metrics')).text();
  assert.match(metrics, /route="\/api\/quests\/golem-de-maintenance\/accept",status="200"\} 1/);
  assert.doesNotMatch(metrics, /escorte/, 'étiquettes bornées aux quêtes définies');
});
