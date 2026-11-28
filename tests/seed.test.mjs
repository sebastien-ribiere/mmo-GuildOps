import test from 'node:test';
import assert from 'node:assert/strict';
import pg from 'pg';
import { createPostgresGame } from '../src/postgres.mjs';
import { resetToSeed, demoPlayers } from '../src/seed.mjs';

const url = process.env.TEST_DATABASE_URL;
async function dump() {
  const c = new pg.Client({ connectionString: url }); await c.connect();
  try {
    const players = (await c.query('SELECT id,name,token_hash,quest,created_at FROM players ORDER BY id')).rows;
    const inventory = (await c.query('SELECT player_id,item_id,quantity FROM inventory ORDER BY 1,2')).rows;
    const interactions = (await c.query('SELECT count(*)::int AS n FROM interactions')).rows[0].n;
    const progress = (await c.query('SELECT player_id,quest_id,status,step,updated_at FROM quest_progress ORDER BY 1,2')).rows;
    return { players, inventory, interactions, progress };
  } finally { await c.end(); }
}

test('Seed : reset déterministe et réutilisable', { skip: !url }, async t => {
  const game = await createPostgresGame(url); // applique les migrations
  t.after(() => game.close());
  assert.equal(await resetToSeed(url), demoPlayers.length);
  const first = await dump();
  assert.equal(first.players.length, 9);
  assert.equal(first.interactions, 0);
  assert.equal(first.progress.length, 6);

  // Les jetons de démo ouvrent les sessions attendues.
  assert.equal((await game.get('demo-token-nouveau')).quest, 'available');
  assert.equal((await game.get('demo-token-termine')).inventory['badge-guilde'], 1);
  // Les trois joueurs historiques n'ont aucun contrat golem ; deux joueurs dédiés couvrent milieu et fin.
  assert.equal((await game.get('demo-token-termine')).quests['golem-de-maintenance'].status, 'available');
  assert.deepEqual((await game.get('demo-token-golem')).quests['golem-de-maintenance'], { status: 'active', step: 2, total: 3 });
  assert.equal((await game.get('demo-token-golem')).inventory['piece-golem'], 1);
  assert.deepEqual((await game.get('demo-token-golem-repare')).inventory, { 'badge-guilde': 1, 'badge-maintenance': 1 });
  // « Le chapeau du maire » : milieu (chapeau en poche, à remettre) et fin ; aucun effet sur le golem.
  assert.deepEqual((await game.get('demo-token-chapeau')).quests['chapeau-du-maire'], { status: 'active', step: 3, total: 4 });
  assert.equal((await game.get('demo-token-chapeau')).inventory['chapeau-maire'], 1);
  assert.equal((await game.get('demo-token-chapeau')).quests['golem-de-maintenance'].status, 'available');
  assert.deepEqual((await game.get('demo-token-chapeau-rendu')).inventory, { 'badge-guilde': 1, 'badge-chapelier': 1 });
  assert.equal((await game.get('demo-token-termine')).quests['chapeau-du-maire'].status, 'available');
  // « Le pont qui grince » : milieu (lot en poche, pont à resserrer) et fin ; aucun effet sur les autres contrats.
  assert.deepEqual((await game.get('demo-token-pont')).quests['pont-qui-grince'], { status: 'active', step: 3, total: 4 });
  assert.equal((await game.get('demo-token-pont')).inventory['lot-fixations'], 1);
  assert.equal((await game.get('demo-token-pont')).quests['chapeau-du-maire'].status, 'available');
  assert.deepEqual((await game.get('demo-token-pont-silencieux')).inventory, { 'badge-guilde': 1, 'badge-pont': 1 });
  assert.equal((await game.get('demo-token-chapeau')).quests['pont-qui-grince'].status, 'available');

  // Du jeu réel pollue la base, un joueur hors seed est créé : le reset rétablit l'état exact.
  await game.action('demo-token-nouveau', 'k1', 'accept', 'welcome');
  await game.action('demo-token-nouveau', 'k2', 'talk', 'guildmaster');
  await game.action('demo-token-golem', 'k3', 'use', 'golem-mairie');
  await game.action('demo-token-chapeau', 'k4', 'use', 'maire');
  await game.action('demo-token-pont', 'k5', 'use', 'pont');
  await game.create('Intrus');
  assert.notDeepEqual(await dump(), first);
  await resetToSeed(url);
  assert.deepEqual(await dump(), first);
  assert.deepEqual((await game.get('demo-token-nouveau')).inventory, {});
  await assert.rejects(game.get('inconnu'), { status: 401 });
});
