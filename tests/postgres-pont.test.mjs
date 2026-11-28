// Quête « Le pont qui grince » sur PostgreSQL : concurrence sur la prise du lot et la réparation,
// refus sans écriture, reprise au milieu après redémarrage et reconnexion, joueurs indépendants.
// Nécessite TEST_DATABASE_URL (base jetable).
import test from 'node:test';
import assert from 'node:assert/strict';
import pg from 'pg';
import { createPostgresGame } from '../src/postgres.mjs';

const url = process.env.TEST_DATABASE_URL;
const BRIDGE = 'pont-qui-grince';
const welcome = async (g, t) => { await g.action(t, 'w1', 'accept', 'welcome'); await g.action(t, 'w2', 'talk', 'guildmaster'); };
async function rows(sql, params) {
  const c = new pg.Client({ connectionString: url }); await c.connect();
  try { return (await c.query(sql, params)).rows; } finally { await c.end(); }
}

test('PostgreSQL pont : un seul lot et un seul insigne malgré la concurrence, deux instances', { skip: !url }, async t => {
  const a = await createPostgresGame(url); t.after(() => a.close());
  const b = await createPostgresGame(url); t.after(() => b.close());
  const { token } = await a.create('Concurrent');
  await welcome(a, token);
  await a.action(token, 'acc', 'accept', BRIDGE);
  await a.action(token, 'see', 'inspect', 'pont');
  await b.action(token, 'plan', 'talk', 'archibald-platform');
  // Prendre le lot : deux clés, deux instances → un seul succès, un seul lot.
  const take = await Promise.allSettled([a.action(token, 't1', 'use', 'depot-bois'), b.action(token, 't2', 'use', 'depot-bois')]);
  assert.deepEqual(take.map(r => r.status).sort(), ['fulfilled', 'rejected']);
  assert.equal(take.find(r => r.status === 'rejected').reason.status, 409);
  assert.equal((await b.get(token)).inventory['lot-fixations'], 1, 'un seul lot');
  // Réparer : même clé sur deux instances (rejeu identique), puis deux autres clés (refusées).
  const [r1, r2] = await Promise.all([a.action(token, 'fix', 'use', 'pont'), b.action(token, 'fix', 'use', 'pont')]);
  assert.deepEqual(r1, r2);
  const again = await Promise.allSettled([a.action(token, 'fix2', 'use', 'pont'), b.action(token, 'fix3', 'use', 'pont')]);
  assert.ok(again.every(r => r.status === 'rejected' && r.reason.status === 409), 'pas de second insigne');
  const me = await a.get(token);
  assert.deepEqual(await rows('SELECT item_id, quantity FROM inventory WHERE player_id = $1 ORDER BY item_id', [me.id]),
    [{ item_id: 'badge-guilde', quantity: 1 }, { item_id: 'badge-pont', quantity: 1 }], 'ligne lot-fixations retirée, pas de quantité 0');
  assert.deepEqual(await rows('SELECT quest_id, status, step FROM quest_progress WHERE player_id = $1', [me.id]), [{ quest_id: BRIDGE, status: 'complete', step: 4 }]);
});

test('PostgreSQL pont : réparation sans lot sans écriture, reprise après redémarrage, voisin intact', { skip: !url }, async t => {
  const a = await createPostgresGame(url);
  const { token } = await a.create('Reprise'), other = await a.create('Voisin');
  await welcome(a, token); await welcome(a, other.token);
  await a.action(token, 'acc', 'accept', BRIDGE);
  await a.action(token, 'see', 'inspect', 'pont');
  await a.action(token, 'plan', 'talk', 'archibald-platform');
  const id = (await a.get(token)).id;
  const count = async () => (await rows('SELECT count(*)::int AS n FROM interactions WHERE player_id = $1', [id]))[0].n;
  const n = await count();
  await assert.rejects(a.action(token, 'bad', 'use', 'pont'), { status: 409, message: /Prends un lot de fixations/ }, 'réparation sans lot');
  assert.equal(await count(), n, 'un refus n’enregistre aucun résultat');
  assert.deepEqual(await rows('SELECT status, step FROM quest_progress WHERE player_id = $1', [id]), [{ status: 'active', step: 2 }]);
  assert.deepEqual(await rows('SELECT item_id FROM inventory WHERE player_id = $1 ORDER BY item_id', [id]), [{ item_id: 'badge-guilde' }]);
  const mid = await a.action(token, 'take', 'use', 'depot-bois');
  await a.close();
  const b = await createPostgresGame(url); t.after(() => b.close());
  const back = await b.get(token);
  assert.deepEqual(back.quests[BRIDGE], { status: 'active', step: 3, total: 4 });
  assert.equal(back.inventory['lot-fixations'], 1);
  assert.deepEqual(await b.action(token, 'take', 'use', 'depot-bois'), mid, 'rejeu après redémarrage');
  assert.equal((await b.get(token)).inventory['lot-fixations'], 1, 'le rejeu ne redonne pas de lot');
  await b.action(token, 'fix', 'use', 'pont');
  assert.equal((await b.get(token)).quests[BRIDGE].status, 'complete');
  const voisin = await b.get(other.token);
  assert.equal(voisin.quests[BRIDGE].status, 'available', 'le voisin n’est pas touché');
  assert.equal(voisin.inventory['lot-fixations'], undefined);
});
