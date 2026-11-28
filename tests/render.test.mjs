import test from 'node:test';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { readFile } from 'node:fs/promises';
import { makeServer } from '../src/server.mjs';
import { world } from '../src/domain.mjs';
import { DEFAULT_RENDERER, PATH_TILES, frameFrom, parseRendererPreference, toScene } from '../public/render/scene-model.js';

test('rendu : sélection explicite du renderer, valeur inconnue → défaut', () => {
  assert.equal(parseRendererPreference('?renderer=2d'), '2d');
  assert.equal(parseRendererPreference('?renderer=3D'), '3d');
  assert.equal(parseRendererPreference(''), DEFAULT_RENDERER);
  assert.equal(parseRendererPreference('?renderer=webgpu'), DEFAULT_RENDERER);
  assert.equal(parseRendererPreference('?renderer=<script>', '2d'), '2d');
});

test('rendu : (x, y) logique → (x, 0, z = y), une unité par case', () => {
  assert.deepEqual(toScene(0, 0), { x: 0, y: 0, z: 0 });
  assert.deepEqual(toScene(4, 7), { x: 4, y: 0, z: 7 });
});

test('rendu : le chemin est décoratif, dans le plateau, hors PNJ et apparition incluse', () => {
  for (const t of PATH_TILES) {
    assert.ok(t.x >= 0 && t.y >= 0 && t.x < world.size && t.y < world.size, JSON.stringify(t));
    assert.ok(!(t.x === world.npc.x && t.y === world.npc.y), 'le chemin ne recouvre pas le PNJ');
    // Exception : Alice garde sa case validée par le formateur (docs/village-etendu.md), déjà sur le chemin
    // quand elle n'était qu'habitante ; les cibles ajoutées pour les quêtes restent hors du chemin.
    assert.ok(!world.places.some(p => p.x === t.x && p.y === t.y && p.id !== 'alice-ux'), 'le chemin ne recouvre aucune cible de quête');
  }
  assert.ok(PATH_TILES.some(t => t.x === world.spawn.x && t.y === world.spawn.y));
});

test('rendu : la frame reflète l’état du contrôleur sans le modifier', () => {
  const pos = { x: 2, y: 3 }, player = { name: 'Miette', quest: 'available', inventory: {} };
  const before = JSON.stringify({ pos, player });
  const frame = frameFrom(world, pos, player);
  assert.deepEqual(frame, { size: 20, npc: { x: 4, y: 4, label: 'Maître de guilde' }, player: { x: 2, y: 3, label: 'Miette' },
    places: [{ id: 'gerard-dev', kind: 'npc', x: 11, y: 5, label: 'Gérard', marker: false, repaired: false },
      { id: 'golem-mairie', kind: 'golem', x: 7, y: 5, label: 'Golem', marker: false, repaired: false },
      { id: 'alice-ux', kind: 'npc', x: 8, y: 12, label: 'Alice', marker: false, repaired: false },
      { id: 'arbre-chapeau', kind: 'tree', x: 8, y: 1, label: 'Arbre', marker: false, repaired: false, done: false },
      { id: 'maire', kind: 'npc', x: 9, y: 3, label: 'Maire', marker: false, repaired: false, done: false },
      { id: 'archibald-platform', kind: 'npc', x: 8, y: 8, label: 'Archibald', marker: false, repaired: false },
      { id: 'pont', kind: 'bridge', x: 2, y: 16, label: 'Pont', marker: false, repaired: false, done: false },
      { id: 'depot-bois', kind: 'woodpile', x: 6, y: 16, label: 'Dépôt', marker: false, repaired: false }] });
  assert.equal(JSON.stringify({ pos, player }), before);
  // Ancienne forme de /api/world (sans places) : la frame reste valide.
  assert.deepEqual(frameFrom({ size: 9, npc: world.npc }, pos, player).places, []);
});

test('rendu : repère sur la cible de l’étape courante, golem réparé pour ce joueur seulement', () => {
  const w = JSON.parse(JSON.stringify(world)), pos = { x: 0, y: 0 };
  const golem = new Set(['gerard-dev', 'golem-mairie']);
  const at = (quests) => Object.fromEntries(frameFrom(w, pos, { name: 'X', quests }).places.filter(p => golem.has(p.id)).map(p => [p.id, [p.marker, p.repaired]]));
  assert.deepEqual(at({ 'golem-de-maintenance': { status: 'active', step: 0 } }), { 'gerard-dev': [false, false], 'golem-mairie': [true, false] });
  assert.deepEqual(at({ 'golem-de-maintenance': { status: 'active', step: 1 } }), { 'gerard-dev': [true, false], 'golem-mairie': [false, false] });
  assert.deepEqual(at({ 'golem-de-maintenance': { status: 'complete', step: 3 } }), { 'gerard-dev': [false, false], 'golem-mairie': [false, true] });
  assert.deepEqual(at({ 'golem-de-maintenance': { status: 'available', step: 0 } }), { 'gerard-dev': [false, false], 'golem-mairie': [false, false] });
});

test('HTTP : modules de rendu et Three.js servis localement, liste blanche stricte', async t => {
  const server = makeServer(); server.listen(0, '127.0.0.1'); await once(server, 'listening');
  t.after(() => new Promise(resolve => server.close(resolve)));
  const base = 'http://127.0.0.1:' + server.address().port;
  const html = await (await fetch(base + '/')).text();
  assert.match(html, /"three":"\/vendor\/three\/three\.module\.js"/);
  assert.doesNotMatch(html, /https?:\/\/(?!www\.w3\.org)/, 'aucune ressource distante dans la page');
  for (const path of ['/render/scene-model.js', '/render/village-map.js', '/render/renderer-2d.js', '/render/renderer-3d.js', '/render/mount.js', '/vendor/three/three.module.js', '/vendor/three/three.core.js']) {
    const res = await fetch(base + path);
    assert.equal(res.status, 200, path);
    assert.match(res.headers.get('content-type'), /^text\/javascript/, path);
  }
  const served = await (await fetch(base + '/vendor/three/three.core.js')).text();
  assert.match(served, /const REVISION = '186'/);
  const pkg = JSON.parse(await readFile(new URL('../package.json', import.meta.url)));
  assert.match(pkg.dependencies.three, /^\d+\.\d+\.\d+$/, 'version figée');
  for (const path of ['/vendor/three/../package.json', '/vendor/three/three.cjs', '/render/', '/vendor/three/%2e%2e/package.json', '/node_modules/three/package.json'])
    assert.equal((await fetch(base + path)).status, 404, path);
});
