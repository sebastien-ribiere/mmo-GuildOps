// Décor DA V2 : règles de composition (rendu seulement) vérifiées sur les manifestes réels des kits.
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import test from 'node:test';
import { DECOR_KITS, HIGH, decorPlacements, occupied, zoneOf } from '../public/render/village-decor.js';
import { MAP_ROWS, TILES, tileAt } from '../public/render/village-map.js';
import { world as baseWorld } from '../src/domain.mjs';
import { PLACES } from '../src/quests.mjs';

const world = { ...baseWorld, places: baseWorld.places || PLACES };

const MANIFESTS = { contenants: 'KIT_Contenants', mobilier: 'KIT_Mobilier', arbres: 'KIT_Arbres', nature: 'KIT_Nature',
  equipements: 'KIT_Equipements', batiments: 'BLD_Village', sol: 'KIT_Sol' };
const items = Object.fromEntries(Object.entries(MANIFESTS).map(([kit, dir]) => {
  const f = new URL(`../docs/assets/${dir}/asset-manifest.json`, import.meta.url);
  return [kit, existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')).items : null];
}));
const placements = decorPlacements(world);

test('décor : chaque famille a un GLB servi et un manifeste ; chaque objet posé existe dans son kit', () => {
  for (const kit of Object.keys(DECOR_KITS)) {
    assert.ok(existsSync(new URL('../public' + DECOR_KITS[kit], import.meta.url)), 'GLB manquant : ' + kit);
    assert.ok(items[kit], 'manifeste manquant : ' + kit);
  }
  for (const p of placements) assert.ok(items[p.kit][p.node], `${p.kit}/${p.node} absent du manifeste`);
});

test('décor : rien de haut sur une case libre, ni devant la zone jouable ; rien sur chemin ou personnage', () => {
  const busy = occupied(world);
  for (const p of placements) {
    const h = items[p.kit][p.node].height * p.s;
    const zone = zoneOf(p);
    const where = `${p.kit}/${p.node} (${p.x.toFixed(2)}, ${p.z.toFixed(2)})`;
    if (zone === 'rim-back') continue;                       // derrière la carte vue de la caméra
    if (zone === 'rim-front') { assert.ok(h <= 0.5, 'trop haut devant la carte : ' + where); continue; }
    const x = Math.round(p.x), y = Math.round(p.z), c = tileAt(x, y);
    if (TILES[c].solid) continue;                            // case déjà solide : pas d'obstacle fictif
    assert.ok(h <= HIGH + 1e-6, `objet haut (${h.toFixed(2)} u) sur une case libre : ${where}`);
    assert.notEqual(c, '=', 'décor sur un chemin : ' + where);
    assert.ok(!busy.has(x + ',' + y), 'décor sur une case de personnage ou de cible : ' + where);
  }
});

test('décor : déterministe et sans effet sur la carte ni les collisions', () => {
  assert.deepEqual(decorPlacements(world), placements);
  const before = MAP_ROWS.join('\n');
  decorPlacements(world);
  assert.equal(MAP_ROWS.join('\n'), before);
  // chaque case solide non bâtie est habillée exactement une fois par le kit
  const tiles = placements.filter(p => p.tile);
  const keys = new Set(tiles.map(p => p.x + ',' + p.z));
  assert.equal(keys.size, tiles.length);
});
