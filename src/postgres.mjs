import { createHash, randomUUID } from 'node:crypto';
import { readFile, readdir } from 'node:fs/promises';
import pg from 'pg';
import { GameError, normalizeName, validateKey, applyAction, questsView } from './domain.mjs';

const hash = token => createHash('sha256').update(token).digest('hex');
const tokenHash = token => {
  if (typeof token !== 'string' || !token) throw new GameError(401, 'Session inconnue');
  return hash(token);
};
const migrations = new URL('../migrations/', import.meta.url);
// Migrations versionnées : chaque fichier NNN_*.sql est appliqué une fois, dans l'ordre, et noté
// dans schema_migrations. Une base antérieure (sans cette table) rejoue 001 sans effet
// (CREATE ... IF NOT EXISTS) puis reçoit les suivantes. Tout se fait sous verrou, en une transaction.
export async function migrate(c) {
  await c.query('SELECT pg_advisory_xact_lock(105001)');
  await c.query('CREATE TABLE IF NOT EXISTS schema_migrations (version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())');
  const done = new Set((await c.query('SELECT version FROM schema_migrations')).rows.map(r => r.version));
  const files = (await readdir(migrations)).filter(f => /^\d{3}_[a-z0-9_]+\.sql$/.test(f)).sort();
  for (const file of files) {
    const version = file.slice(0, 3);
    if (done.has(version)) continue;
    await c.query(await readFile(new URL(file, migrations), 'utf8'));
    await c.query('INSERT INTO schema_migrations (version) VALUES ($1)', [version]);
  }
}
async function transaction(pool, work) {
  const client = await pool.connect();
  try {
    await client.query('BEGIN');
    const result = await work(client);
    await client.query('COMMIT');
    return result;
  } catch (err) {
    await client.query('ROLLBACK').catch(() => {});
    throw err;
  } finally { client.release(); }
}
export async function createPostgresGame(connectionString, { migrate: runMigrations = true } = {}) {
  const pool = new pg.Pool({ connectionString, max: 10, connectionTimeoutMillis: 3000, query_timeout: 5000, statement_timeout: 4500 });
  pool.on('error', err => console.error('Database pool:', err.code || err.name));
  try {
    if (runMigrations) await transaction(pool, migrate);
  } catch (err) { await pool.end(); throw err; }
  async function find(c, token, lock = false) {
    const { rows } = await c.query('SELECT id, name, quest FROM players WHERE token_hash = $1' + (lock ? ' FOR UPDATE' : ''), [tokenHash(token)]);
    if (!rows[0]) throw new GameError(401, 'Session inconnue');
    return rows[0];
  }
  // État complet du joueur, lu dans la transaction courante (après le verrou joueur).
  async function load(c, p) {
    const inv = await c.query('SELECT item_id, quantity FROM inventory WHERE player_id = $1', [p.id]);
    const prog = await c.query('SELECT quest_id, status, step FROM quest_progress WHERE player_id = $1', [p.id]);
    return {
      quest: p.quest,
      inventory: Object.fromEntries(inv.rows.map(r => [r.item_id, r.quantity])),
      progress: Object.fromEntries(prog.rows.map(r => [r.quest_id, { status: r.status, step: r.step }]))
    };
  }
  const view = (p, s) => ({ id: p.id, name: p.name, quest: s.quest, inventory: { ...s.inventory }, quests: questsView(s) });
  async function snapshot(c, p) { return view(p, await load(c, p)); }
  return {
    storage: 'postgresql',
    async ready() { await pool.query('SELECT 1 FROM players LIMIT 1'); return true; },
    async close() { await pool.end(); },
    async create(name) {
      name = normalizeName(name);
      const id = randomUUID(), token = randomUUID();
      await pool.query('INSERT INTO players (id, name, token_hash) VALUES ($1,$2,$3)', [id, name, hash(token)]);
      return { token, player: view({ id, name }, { quest: 'available', inventory: {}, progress: {} }) };
    },
    async get(token) {
      return transaction(pool, async c => snapshot(c, await find(c, token, true)));
    },
    async action(token, key, action, target) {
      validateKey(key);
      return transaction(pool, async c => {
        const p = await find(c, token, true);
        const signature = JSON.stringify([action, target]);
        const previous = await c.query('SELECT signature, result FROM interactions WHERE player_id = $1 AND request_key = $2', [p.id, key]);
        if (previous.rows[0]) {
          if (previous.rows[0].signature !== signature) throw new GameError(409, 'Clé déjà utilisée pour une autre action');
          return previous.rows[0].result;
        }
        const before = await load(c, p);
        const state = structuredClone(before);
        const message = applyAction(state, action, target);   // lève GameError avant toute écriture
        // Écriture du seul écart, dans la même transaction que le résultat idempotent.
        if (state.quest !== before.quest) await c.query('UPDATE players SET quest = $2 WHERE id = $1', [p.id, state.quest]);
        for (const item of new Set([...Object.keys(before.inventory), ...Object.keys(state.inventory)])) {
          const quantity = state.inventory[item] || 0;
          if (quantity === (before.inventory[item] || 0)) continue;
          if (quantity > 0) await c.query('INSERT INTO inventory (player_id,item_id,quantity) VALUES ($1,$2,$3) ON CONFLICT (player_id,item_id) DO UPDATE SET quantity = EXCLUDED.quantity', [p.id, item, quantity]);
          else await c.query('DELETE FROM inventory WHERE player_id = $1 AND item_id = $2', [p.id, item]);
        }
        for (const [quest, row] of Object.entries(state.progress)) {
          const old = before.progress[quest];
          if (old && old.status === row.status && old.step === row.step) continue;
          await c.query('INSERT INTO quest_progress (player_id,quest_id,status,step) VALUES ($1,$2,$3,$4) ON CONFLICT (player_id,quest_id) DO UPDATE SET status = EXCLUDED.status, step = EXCLUDED.step, updated_at = now()', [p.id, quest, row.status, row.step]);
        }
        const result = { message, player: view(p, state) };
        await c.query('INSERT INTO interactions (player_id,request_key,signature,result) VALUES ($1,$2,$3,$4::jsonb)', [p.id,key,signature,JSON.stringify(result)]);
        return result;
      });
    }
  };
}
