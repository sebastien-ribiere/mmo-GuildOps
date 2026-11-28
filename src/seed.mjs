import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import pg from 'pg';
import { world } from './domain.mjs';

// Jeu de données de labo déterministe. Jetons FICTIFS et publics : ne jamais réutiliser hors laboratoire.
const FIXED_DATE = '2026-11-30T08:00:00Z';
export const demoPlayers = Object.freeze([
  { id: '00000000-0000-4000-8000-000000000001', name: 'Demo Nouveau', token: 'demo-token-nouveau', quest: 'available', inventory: {} },
  { id: '00000000-0000-4000-8000-000000000002', name: 'Demo Quete', token: 'demo-token-quete', quest: 'active', inventory: {} },
  { id: '00000000-0000-4000-8000-000000000003', name: 'Demo Termine', token: 'demo-token-termine', quest: 'complete', inventory: { [world.quest.reward]: 1 } },
  // Quête « Golem de maintenance » (docs/18) : un joueur au milieu (pièce en poche, réparation à faire)
  // et un joueur qui l'a terminée. Les trois joueurs ci-dessus restent identiques (aucun contrat golem).
  { id: '00000000-0000-4000-8000-000000000004', name: 'Demo Golem', token: 'demo-token-golem', quest: 'complete',
    inventory: { [world.quest.reward]: 1, 'piece-golem': 1 }, progress: { 'golem-de-maintenance': { status: 'active', step: 2 } } },
  { id: '00000000-0000-4000-8000-000000000005', name: 'Demo Golem Repare', token: 'demo-token-golem-repare', quest: 'complete',
    inventory: { [world.quest.reward]: 1, 'badge-maintenance': 1 }, progress: { 'golem-de-maintenance': { status: 'complete', step: 3 } } },
  // « Le chapeau du maire » : chapeau en poche, à remettre au maire ; puis contrat terminé. Les cinq
  // joueurs ci-dessus restent identiques (aucun contrat chapeau).
  { id: '00000000-0000-4000-8000-000000000006', name: 'Demo Chapeau', token: 'demo-token-chapeau', quest: 'complete',
    inventory: { [world.quest.reward]: 1, 'chapeau-maire': 1 }, progress: { 'chapeau-du-maire': { status: 'active', step: 3 } } },
  { id: '00000000-0000-4000-8000-000000000007', name: 'Demo Chapeau Rendu', token: 'demo-token-chapeau-rendu', quest: 'complete',
    inventory: { [world.quest.reward]: 1, 'badge-chapelier': 1 }, progress: { 'chapeau-du-maire': { status: 'complete', step: 4 } } },
  // « Le pont qui grince » : lot de fixations en poche, pont à resserrer ; puis contrat terminé. Les sept
  // joueurs ci-dessus restent identiques (aucun contrat pont).
  { id: '00000000-0000-4000-8000-000000000008', name: 'Demo Pont', token: 'demo-token-pont', quest: 'complete',
    inventory: { [world.quest.reward]: 1, 'lot-fixations': 1 }, progress: { 'pont-qui-grince': { status: 'active', step: 3 } } },
  { id: '00000000-0000-4000-8000-000000000009', name: 'Demo Pont Silencieux', token: 'demo-token-pont-silencieux', quest: 'complete',
    inventory: { [world.quest.reward]: 1, 'badge-pont': 1 }, progress: { 'pont-qui-grince': { status: 'complete', step: 4 } } }
]);
const hash = token => createHash('sha256').update(token).digest('hex');

// Remplace TOUT le contenu des tables de jeu (schema_migrations n'est pas touchée) par le jeu de démo, en une transaction.
export async function resetToSeed(connectionString) {
  const client = new pg.Client({ connectionString, connectionTimeoutMillis: 3000 });
  await client.connect();
  try {
    await client.query('BEGIN');
    await client.query('SELECT pg_advisory_xact_lock(105001)');
    await client.query('TRUNCATE players, inventory, interactions, quest_progress CASCADE');
    for (const p of demoPlayers) {
      await client.query('INSERT INTO players (id,name,token_hash,quest,created_at) VALUES ($1,$2,$3,$4,$5)', [p.id, p.name, hash(p.token), p.quest, FIXED_DATE]);
      for (const [item, qty] of Object.entries(p.inventory))
        await client.query('INSERT INTO inventory (player_id,item_id,quantity) VALUES ($1,$2,$3)', [p.id, item, qty]);
      for (const [quest, { status, step }] of Object.entries(p.progress || {}))
        await client.query('INSERT INTO quest_progress (player_id,quest_id,status,step,updated_at) VALUES ($1,$2,$3,$4,$5)', [p.id, quest, status, step, FIXED_DATE]);
    }
    await client.query('COMMIT');
  } catch (err) {
    await client.query('ROLLBACK').catch(() => {});
    throw err;
  } finally { await client.end(); }
  return demoPlayers.length;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const url = process.env.DATABASE_URL;
  if (!url) { console.error('DATABASE_URL requise.'); process.exit(2); }
  if (!process.argv.includes('--yes')) {
    console.error('Refus : ce reset EFFACE tous les joueurs de la base ' + new URL(url).host + '. Relancer avec --yes (base de laboratoire uniquement).');
    process.exit(2);
  }
  console.log('Reset terminé : ' + await resetToSeed(url) + ' joueurs de démo.');
}
