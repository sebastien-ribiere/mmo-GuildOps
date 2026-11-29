// Figurines peintes (DA V2, docs/22 du dépôt formateur) : contrat technique des GLB livrés et service HTTP.
// Le chargement réel, le repli et les captures sont prouvés dans le navigateur (tests/e2e/figurines.mjs).
import test from 'node:test';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { readFileSync } from 'node:fs';
import { makeServer } from '../src/server.mjs';
import { RESIDENTS } from '../public/render/village-map.js';
import { PLACES } from '../src/quests.mjs';
import { GUILDMASTER_ID } from '../public/lore/lore-ui.js';

const FIGURINES = { 'gerard-dev': 'CH_GerardDev', 'jean-michel-sre': 'CH_JeanMichelSRE', 'merlinda-qa': 'CH_MerlindaQA',
  'prudence-productowner': 'CH_PrudenceProductOwner', 'alice-ux': 'CH_AliceUX', 'archibald-platform': 'CH_ArchibaldPlatform',
  'borborygme-release': 'CH_BorborygmeRelease', 'hermine-secops': 'CH_HermineSecOps', 'gaston-finops': 'CH_GastonFinOps' };

// Lecture minimale d'un GLB : en-tête, chunk JSON, nombre de triangles indexés.
function readGlb(path) {
  const b = readFileSync(path);
  assert.equal(b.readUInt32LE(0), 0x46546c67, 'magie glTF');
  assert.equal(b.readUInt32LE(4), 2, 'glTF 2.0');
  const json = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString());
  const triangles = json.meshes.flatMap(m => m.primitives).reduce((n, p) => n + json.accessors[p.indices].count / 3, 0);
  return { bytes: b.length, json, triangles };
}

test('GLB des figurines : un maillage, un matériau mat, une texture, budget docs/22, sans extension', () => {
  for (const [id, asset] of Object.entries(FIGURINES)) {
    const { bytes, json, triangles } = readGlb(new URL(`../public/models/${asset}.glb`, import.meta.url));
    assert.ok(triangles >= 5000 && triangles <= 12600, `${id} : ${triangles} triangles (ordre de grandeur 5 000–12 000)`);
    assert.ok(bytes < 700 * 1024, `${id} : ${bytes} octets`);
    assert.equal(json.meshes.length, 1);
    assert.equal(json.meshes[0].primitives.length, 1, 'un seul appel de dessin');
    assert.equal(json.materials.length, 1);
    assert.equal(json.images.length, 1);
    assert.deepEqual(json.extensionsUsed || [], [], 'aucun décodeur supplémentaire (ni Draco ni meshopt)');
    assert.equal(json.materials[0].pbrMetallicRoughness.metallicFactor ?? 1, 0, 'métal 0');
    assert.ok(json.materials[0].pbrMetallicRoughness.roughnessFactor >= 0.8, 'matériau mat');
    assert.equal(json.animations?.length ?? 0, 0);
    assert.equal(json.skins?.length ?? 0, 0);
    // Ancrage au sol (Y min = 0 en glTF) et hauteur proche de l'aventurier (1,22 u) : échelle relative conservée.
    const pos = json.accessors[json.meshes[0].primitives[0].attributes.POSITION];
    assert.ok(Math.abs(pos.min[1]) < 0.01, `${id} : posé au sol (${pos.min[1]})`);
    assert.ok(pos.max[1] > 1.0 && pos.max[1] < 1.5, `${id} : hauteur ${pos.max[1]}`);
  }
});

test('les figurines correspondent à des personnages présents sur la carte', () => {
  // Prudence ProductOwner est le maître de guilde (identifiant de jeu « guildmaster », docs/heritage-narratif.md).
  const ids = new Set([...RESIDENTS.map(r => r.id), ...PLACES.map(p => p.id), GUILDMASTER_ID]);
  for (const id of Object.keys(FIGURINES)) assert.ok(ids.has(id), id);
});

test('GLB et portraits servis localement avec le bon type ; rien d’autre dans /portraits', async () => {
  const server = makeServer(); server.listen(0, '127.0.0.1'); await once(server, 'listening');
  try {
    const base = 'http://127.0.0.1:' + server.address().port;
    for (const [id, asset] of Object.entries(FIGURINES)) {
      const glb = await fetch(base + `/models/${asset}.glb`);
      assert.equal(glb.status, 200); assert.equal(glb.headers.get('content-type'), 'model/gltf-binary'); await glb.arrayBuffer();
      const img = await fetch(base + `/portraits/${id}.webp`);
      assert.equal(img.status, 200); assert.equal(img.headers.get('content-type'), 'image/webp');
      assert.equal(new TextDecoder().decode((await img.arrayBuffer()).slice(8, 12)), 'WEBP');
    }
    assert.equal((await fetch(base + '/lore/portraits.js')).status, 200);
    assert.equal((await fetch(base + '/portraits/inconnu.webp')).status, 404, 'liste blanche : aucun fichier hors des portraits livrés');
    assert.equal((await fetch(base + '/portraits/')).status, 404, 'pas de liste de répertoire');
  } finally { server.close(); }
});
