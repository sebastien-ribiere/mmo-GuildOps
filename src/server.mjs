import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { createGame, GameError, world } from './domain.mjs';
import { QUESTS, publicQuest } from './quests.mjs';
import { createPostgresGame } from './postgres.mjs';
import { createMetrics } from './metrics.mjs';

const root = new URL('../public/', import.meta.url);
// Three.js est servi depuis node_modules (version figée par package-lock.json) : aucun CDN.
const three = new URL('./', import.meta.resolve('three'));
const js = 'text/javascript; charset=utf-8';
// Liste blanche explicite : aucun service générique de répertoire.
const assets = new Map([
  ['/', [new URL('index.html', root), 'text/html; charset=utf-8']],
  ['/app.js', [new URL('app.js', root), js]],
  ['/style.css', [new URL('style.css', root), 'text/css; charset=utf-8']],
  ...['scene-model.js', 'village-map.js', 'village-decor.js', 'renderer-2d.js', 'renderer-3d.js', 'mount.js'].map(f => ['/render/' + f, [new URL('render/' + f, root), js]]),
  // Habillage narratif statique (docs/17 du dépôt formateur) : données et interface en lecture seule.
  ...['heritage.js', 'lore-ui.js', 'encounters.js'].map(f => ['/lore/' + f, [new URL('lore/' + f, root), js]]),
  ...['three.module.js', 'three.core.js'].map(f => ['/vendor/three/' + f, [new URL(f, three), js]]),
  // Chargeur glTF de Three.js (même version figée) et ses deux dépendances relatives.
  ...['loaders/GLTFLoader.js', 'utils/BufferGeometryUtils.js', 'utils/SkeletonUtils.js']
    .map(f => ['/vendor/three/addons/' + f, [new URL('../examples/jsm/' + f, three), js]]),
  // Modèles 3D validés (pipeline Blender du dépôt d'assets) : GLB autonomes, texture embarquée.
  ...['CH_Adventurer.glb', 'PR_Crate.glb', 'PR_MayorHat.glb', 'PR_Bridge.glb', 'CH_GerardDev.glb', 'CH_JeanMichelSRE.glb', 'CH_MerlindaQA.glb',
    'CH_PrudenceProductOwner.glb', 'CH_AliceUX.glb', 'CH_ArchibaldPlatform.glb',
    'CH_BorborygmeRelease.glb', 'CH_HermineSecOps.glb', 'CH_GastonFinOps.glb',
    'CH_LeonDataOps.glb', 'CH_ZelieCloudOps.glb', 'CH_ClovisScrum.glb',
    // Décor DA V2 (kit d'environnement, docs/environnement-da-v2.md) : familles et bâtiments.
    'KIT_Contenants.glb', 'KIT_Mobilier.glb', 'KIT_Arbres.glb', 'KIT_Nature.glb', 'KIT_Equipements.glb', 'BLD_Village.glb', 'KIT_Sol.glb']
    .map(f => ['/models/' + f, [new URL('models/' + f, root), 'model/gltf-binary']]),
  // Portraits du registre et des rencontres, rendus depuis les figurines (DA V2) : images locales.
  ...['gerard-dev', 'jean-michel-sre', 'merlinda-qa', 'prudence-productowner', 'alice-ux', 'archibald-platform',
    'borborygme-release', 'hermine-secops', 'gaston-finops',
    'leon-dataops', 'zelie-cloudops', 'clovis-scrum'].map(id => ['/portraits/' + id + '.webp', [new URL('portraits/' + id + '.webp', root), 'image/webp']]),
  ['/lore/portraits.js', [new URL('lore/portraits.js', root), js]]
]);
function json(res, status, data) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(JSON.stringify(data));
}
async function body(req) {
  let size = 0, chunks = [];
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 8192) throw new GameError(413, 'Requête trop grande');
    chunks.push(chunk);
  }
  try { const value = JSON.parse(Buffer.concat(chunks).toString()); if (!value || typeof value !== 'object' || Array.isArray(value)) throw Error(); return value; }
  catch { throw new GameError(400, 'JSON invalide'); }
}
export function makeServer(game = createGame(), metrics = createMetrics()) {
  return createServer(metrics.wrap(async (req, res) => {
    try {
      const path = new URL(req.url, 'http://localhost').pathname;
      const method = req.method;
      const token = req.headers.authorization?.match(/^Bearer ([^ ]+)$/)?.[1];
      if (method === 'GET' && path === '/healthz') return json(res, 200, { status: 'ok' });
      if (method === 'GET' && path === '/readyz') {
        let ready = false;
        try { ready = await game.ready(); } catch {}
        return json(res, ready ? 200 : 503, { status: ready ? 'ok' : 'unavailable', storage: game.storage });
      }
      if (method === 'GET' && path === '/metrics') {
        let ready = false;
        try { ready = await game.ready(); } catch {}
        res.writeHead(200, { 'Content-Type': 'text/plain; version=0.0.4; charset=utf-8', 'Cache-Control': 'no-store' });
        return res.end(metrics.render({ ready, storage: game.storage }));
      }
      if (method === 'GET' && path === '/api/world') return json(res, 200, world);
      if (method === 'POST' && path === '/api/players') return json(res, 201, await game.create((await body(req)).name));
      if (method === 'GET' && path === '/api/players/me') return json(res, 200, await game.get(token));
      if (method === 'GET' && path === '/api/inventory') return json(res, 200, (await game.get(token)).inventory);
      if (method === 'GET' && path === '/api/quests') {
        // welcome en tête, champs inchangés ; les quêtes à étapes suivent (ajout additif, docs/18).
        const me = await game.get(token);
        return json(res, 200, [{ ...world.quest, status: me.quest }, ...QUESTS.map(q => ({ ...publicQuest(q), ...me.quests[q.id] }))]);
      }
      if (method === 'POST' && path === '/api/quests/welcome/accept') return json(res, 200, await game.action(token, req.headers['idempotency-key'], 'accept', 'welcome'));
      const accept = method === 'POST' && path.match(/^\/api\/quests\/([a-z0-9-]{1,64})\/accept$/);
      if (accept && QUESTS.some(q => q.id === accept[1])) return json(res, 200, await game.action(token, req.headers['idempotency-key'], 'accept', accept[1]));
      if (method === 'POST' && path === '/api/interactions') {
        const data = await body(req);
        return json(res, 200, await game.action(token, req.headers['idempotency-key'], data.action, data.target));
      }
      if (method === 'GET' && assets.has(path)) {
        const [file, type] = assets.get(path);
        const content = await readFile(file);
        res.writeHead(200, { 'Content-Type': type, 'X-Content-Type-Options': 'nosniff' });
        return res.end(content);
      }
      return json(res, 404, { error: 'Introuvable' });
    } catch (error) {
      if (!res.headersSent) json(res, error.status || 500, { error: error.status ? error.message : 'Erreur serveur' });
      if (!error.status) console.error('Request failed:', error.code || error.name);
    }
  }));
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (!process.env.DATABASE_URL && process.env.GUILDOPS_VOLATILE !== '1') {
    throw new Error('DATABASE_URL requise ; GUILDOPS_VOLATILE=1 uniquement pour le prototype sans persistance.');
  }
  const game = process.env.DATABASE_URL ? await createPostgresGame(process.env.DATABASE_URL) : createGame();
  const server = makeServer(game);
  server.listen(Number(process.env.PORT || 8080), process.env.HOST || '127.0.0.1', () => console.log('GuildOps Web prêt — ' + game.storage));
  for (const signal of ['SIGTERM','SIGINT']) process.once(signal, () => {
    server.close(async () => { await game.close?.(); process.exit(0); });
  });
}
