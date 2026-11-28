// Quête « Golem de maintenance » sur PostgreSQL : transactions, concurrence, reprise, migration.
// Nécessite TEST_DATABASE_URL (base jetable) ; le test de migration crée puis supprime une base
// dédiée et demande donc le droit CREATEDB sur ce serveur.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createHash, randomUUID } from 'node:crypto';
import pg from 'pg';
import { createPostgresGame } from '../src/postgres.mjs';

const url = process.env.TEST_DATABASE_URL;
const GOLEM = 'golem-de-maintenance';
const welcome = async (g, t) => { await g.action(t, 'w1', 'accept', 'welcome'); await g.action(t, 'w2', 'talk', 'guildmaster'); };
async function rows(sql, params) {
  const c = new pg.Client({ connectionString: url }); await c.connect();
  try { return (await c.query(sql, params)).rows; } finally { await c.end(); }
}

test('PostgreSQL golem : concurrence sur gain, consommation et récompense, deux instances', { skip: !url }, async t => {
  const a = await createPostgresGame(url); t.after(() => a.close());
  const b = await createPostgresGame(url); t.after(() => b.close());
  const { token } = await a.create('Concurrent');
  await welcome(a, token);
  await a.action(token, 'acc', 'accept', GOLEM);
  await a.action(token, 'ins', 'inspect', 'golem-mairie');
  // Même étape, clés différentes, deux instances : une seule réussit, l'autre est refusée (409).
  const gain = await Promise.allSettled([a.action(token, 'p1', 'talk', 'gerard-dev'), b.action(token, 'p2', 'talk', 'gerard-dev')]);
  assert.deepEqual(gain.map(r => r.status).sort(), ['fulfilled', 'rejected']);
  assert.equal(gain.find(r => r.status === 'rejected').reason.status, 409);
  assert.equal((await b.get(token)).inventory['piece-golem'], 1, 'une seule pièce');
  // Même clé, même requête, deux instances : résultat identique, un seul effet.
  const [r1, r2] = await Promise.all([a.action(token, 'fix', 'use', 'golem-mairie'), b.action(token, 'fix', 'use', 'golem-mairie')]);
  assert.deepEqual(r1, r2);
  const repaired = await Promise.allSettled([a.action(token, 'fix2', 'use', 'golem-mairie'), b.action(token, 'fix3', 'use', 'golem-mairie')]);
  assert.ok(repaired.every(r => r.status === 'rejected' && r.reason.status === 409), 'pas de seconde récompense');
  const me = await a.get(token);
  assert.deepEqual(me.inventory, { 'badge-guilde': 1, 'badge-maintenance': 1 });
  const inv = await rows('SELECT item_id, quantity FROM inventory WHERE player_id = $1 ORDER BY item_id', [me.id]);
  assert.deepEqual(inv, [{ item_id: 'badge-guilde', quantity: 1 }, { item_id: 'badge-maintenance', quantity: 1 }], 'ligne piece-golem retirée, pas de quantité 0');
  assert.deepEqual(await rows('SELECT status, step FROM quest_progress WHERE player_id = $1', [me.id]), [{ status: 'complete', step: 3 }]);
  await assert.rejects(a.action(token, 'fix', 'inspect', 'golem-mairie'), { status: 409 }, 'même clé, autre requête');
});

test('PostgreSQL golem : refus sans écriture, joueurs indépendants, reprise au milieu après redémarrage', { skip: !url }, async t => {
  const a = await createPostgresGame(url);
  const { token } = await a.create('Reprise'), other = await a.create('Voisin');
  await welcome(a, token); await welcome(a, other.token);
  await a.action(token, 'acc', 'accept', GOLEM);
  const id = (await a.get(token)).id;
  const count = async () => (await rows('SELECT count(*)::int AS n FROM interactions WHERE player_id = $1', [id]))[0].n;
  const n = await count();
  await assert.rejects(a.action(token, 'bad', 'use', 'golem-mairie'), { status: 409 });
  assert.equal(await count(), n, 'un refus n’enregistre aucun résultat');
  assert.deepEqual(await rows('SELECT status, step FROM quest_progress WHERE player_id = $1', [id]), [{ status: 'active', step: 0 }]);
  await a.action(token, 'ins', 'inspect', 'golem-mairie');
  const mid = await a.action(token, 'part', 'talk', 'gerard-dev');
  await a.close();
  // Nouvelle instance (redémarrage) et même jeton (reconnexion) : on reprend à l'étape 3.
  const b = await createPostgresGame(url); t.after(() => b.close());
  const back = await b.get(token);
  assert.deepEqual(back.quests[GOLEM], { status: 'active', step: 2, total: 3 });
  assert.equal(back.inventory['piece-golem'], 1);
  assert.deepEqual(await b.action(token, 'part', 'talk', 'gerard-dev'), mid, 'rejeu après redémarrage');
  assert.equal((await b.get(token)).inventory['piece-golem'], 1, 'le rejeu ne redonne pas de pièce');
  await b.action(token, 'fix', 'use', 'golem-mairie');
  assert.equal((await b.get(token)).quests[GOLEM].status, 'complete');
  assert.equal((await b.get(other.token)).quests[GOLEM].status, 'available', 'le voisin n’est pas touché');
});

test('PostgreSQL : migration depuis une base M1b existante, sans perte welcome ni inventaire', { skip: !url }, async t => {
  const name = 'guildops_migr_' + process.pid;
  const admin = new pg.Client({ connectionString: url }); await admin.connect();
  t.after(async () => { await admin.query(`DROP DATABASE IF EXISTS ${name} WITH (FORCE)`); await admin.end(); });
  await admin.query(`DROP DATABASE IF EXISTS ${name} WITH (FORCE)`);
  await admin.query(`CREATE DATABASE ${name}`);
  const target = new URL(url); target.pathname = '/' + name;
  // Base « ancienne » : uniquement le schéma 001, sans schema_migrations, avec des données.
  const old = new pg.Client({ connectionString: target.href }); await old.connect();
  await old.query(await readFile(new URL('../migrations/001_init.sql', import.meta.url), 'utf8'));
  // Données écrites comme par la version M1b (format de résultat idempotent sans champ `quests`).
  const sha = t => createHash('sha256').update(t).digest('hex');
  const done = { id: randomUUID(), token: 'legacy-done' }, mid = { id: randomUUID(), token: 'legacy-mid' };
  await old.query("INSERT INTO players (id,name,token_hash,quest) VALUES ($1,'Ancien',$2,'complete'),($3,'EnCours',$4,'active')", [done.id, sha(done.token), mid.id, sha(mid.token)]);
  await old.query("INSERT INTO inventory (player_id,item_id,quantity) VALUES ($1,'badge-guilde',1)", [done.id]);
  const reward = { message: 'Quête terminée : badge de guilde reçu !', player: { id: done.id, name: 'Ancien', quest: 'complete', inventory: { 'badge-guilde': 1 } } };
  await old.query('INSERT INTO interactions (player_id,request_key,signature,result) VALUES ($1,$2,$3,$4::jsonb)', [done.id, 't', JSON.stringify(['talk', 'guildmaster']), JSON.stringify(reward)]);
  const before = (await old.query('SELECT p.id, p.quest, i.item_id, i.quantity FROM players p LEFT JOIN inventory i ON i.player_id = p.id ORDER BY p.id')).rows;
  await old.end();

  const game = await createPostgresGame(target.href);          // applique 001 (sans effet) puis 002
  const again = await createPostgresGame(target.href);          // second démarrage : rien à appliquer
  t.after(async () => { await game.close(); await again.close(); });
  const c = new pg.Client({ connectionString: target.href }); await c.connect();
  try {
    assert.deepEqual((await c.query('SELECT p.id, p.quest, i.item_id, i.quantity FROM players p LEFT JOIN inventory i ON i.player_id = p.id ORDER BY p.id')).rows, before);
    assert.deepEqual((await c.query('SELECT version FROM schema_migrations ORDER BY 1')).rows.map(r => r.version), ['001', '002']);
  } finally { await c.end(); }
  assert.deepEqual(await game.action(done.token, 't', 'talk', 'guildmaster'), reward, 'résultat idempotent ancien conservé');
  assert.equal((await game.get(mid.token)).quest, 'active');
  assert.equal((await game.get(mid.token)).quests[GOLEM].status, 'locked');
  assert.equal((await game.get(done.token)).quests[GOLEM].status, 'available');
  await game.action(done.token, 'g', 'accept', GOLEM);
  assert.equal((await again.get(done.token)).quests[GOLEM].status, 'active');
});
