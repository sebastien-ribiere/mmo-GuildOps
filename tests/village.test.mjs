// Village étendu : carte, collisions, accessibilité des douze membres et du nouveau bâtiment.
// Les collisions sont celles du client (convention du labo) : public/render/village-map.js + app.js.
import test from 'node:test';
import assert from 'node:assert/strict';
import { world } from '../src/domain.mjs';
import { HEROES } from '../public/lore/heritage.js';
import { ENCOUNTERS } from '../public/lore/encounters.js';
import { BUILDINGS, MAP_ROWS, MAP_SIZE, RESIDENTS, SPOTS, TILES, isSolid, shortestPath, tileAt } from '../public/render/village-map.js';

const key = p => p.x + ',' + p.y;
// Occupants (cases bloquées) : maître de guilde, cibles de quête (Gérard, golem), habitants.
const occupants = [{ id: 'guildmaster', ...world.npc }, ...world.places, ...RESIDENTS];
// Membres de la guilde (fiches) ; le maire est un PNJ secondaire (docs/19), compté à part.
const heroIds = new Set(HEROES.map(h => h.id));
const people = [{ id: 'guildmaster', hero: 'prudence-productowner', x: world.npc.x, y: world.npc.y },
  ...world.places.filter(p => p.kind === 'npc' && heroIds.has(p.id)).map(p => ({ id: p.id, hero: p.id, x: p.x, y: p.y })),
  ...RESIDENTS.map(r => ({ id: r.id, hero: r.id, x: r.x, y: r.y }))];
const secondary = world.places.filter(p => p.kind === 'npc' && !heroIds.has(p.id));
const blocked = new Set(occupants.map(key));
const nextTo = (a, b) => Math.abs(a.x - b.x) + Math.abs(a.y - b.y) === 1;

test('carte : carrée, légende connue, taille servie par l’API, cœur historique intact', () => {
  assert.equal(world.size, MAP_SIZE);
  assert.ok(MAP_SIZE > 9, 'carte agrandie');
  for (const row of MAP_ROWS) {
    assert.equal(row.length, MAP_SIZE);
    for (const c of row) assert.ok(TILES[c], 'case inconnue ' + c);
  }
  assert.deepEqual(world.spawn, { x: 1, y: 1 });
  assert.deepEqual({ x: world.npc.x, y: world.npc.y }, { x: 4, y: 4 });
  assert.ok(world.places.some(p => p.id === 'golem-mairie' && p.x === 7 && p.y === 5), 'le golem n’a pas bougé');
  // Trajet historique des E2E et des TP (R R D D D) : toujours libre.
  for (const [x, y] of [[1, 1], [2, 1], [3, 1], [3, 2], [3, 3], [3, 4]]) assert.ok(!isSolid(x, y) && !blocked.has(x + ',' + y), x + ',' + y);
  assert.equal(tileAt(-1, 0), null);
  assert.ok(isSolid(-1, 0) && isSolid(MAP_SIZE, 0), 'bords de carte solides');
});

test('carte : chaque personnage sur une case libre, un seul occupant par case', () => {
  assert.equal(new Set(occupants.map(key)).size, occupants.length, 'pas deux occupants sur une case');
  for (const o of occupants) assert.ok(!isSolid(o.x, o.y), o.id + ' sur une case praticable');
});

test('douze membres : un par fiche, chacun rejoint à pied depuis l’apparition', () => {
  assert.deepEqual(people.map(p => p.hero).sort(), HEROES.map(h => h.id).sort());
  for (const p of people) {
    const path = shortestPath(world.spawn, q => nextTo(q, p), blocked);
    assert.ok(path, p.id + ' atteignable');
    assert.ok(path.length <= 30, p.id + ' : trajet raisonnable (' + path.length + ' pas)');
  }
});

test('aucune case n’est voisine de deux personnages ou d’un personnage et d’une cible de quête', () => {
  const targets = [...people, ...secondary, ...world.places.filter(p => p.kind !== 'npc')];
  for (let x = 0; x < MAP_SIZE; x++) for (let y = 0; y < MAP_SIZE; y++) {
    if (isSolid(x, y) || blocked.has(x + ',' + y)) continue;
    const near = targets.filter(t => nextTo({ x, y }, t)).map(t => t.id);
    assert.ok(near.length <= 1, x + ',' + y + ' ambiguë : ' + near.join(', '));
  }
});

test('atelier de maintenance : emprise solide, seuil atteignable, enseigne nommée', () => {
  const atelier = BUILDINGS.find(b => b.id === 'atelier');
  assert.ok(atelier.name && atelier.role && atelier.line);
  const { x, y, w, h } = atelier.footprint;
  for (let i = x; i < x + w; i++) for (let j = y; j < y + h; j++) assert.equal(tileAt(i, j), 'A');
  assert.equal(MAP_ROWS.join('').split('A').length - 1, w * h, 'aucune case A hors emprise');
  for (const f of atelier.front) {
    assert.ok(!isSolid(f.x, f.y) && !blocked.has(key(f)), 'seuil praticable');
    assert.ok(shortestPath(world.spawn, q => q.x === f.x && q.y === f.y, blocked), 'seuil atteignable');
  }
  assert.ok(atelier.front.some(f => f.x === atelier.door.x && f.y === atelier.door.y + 1), 'case devant la porte');
  // Gérard (cible de la quête) travaille à côté.
  const gerard = world.places.find(p => p.id === 'gerard-dev');
  assert.ok(Math.abs(gerard.x - x) <= 2 && gerard.y >= y && gerard.y <= y + h, 'Gérard près de l’atelier');
});

test('rencontres : salutation, description et réplique additionnelle pour chacun des douze', () => {
  assert.deepEqual(Object.keys(ENCOUNTERS).sort(), HEROES.map(h => h.id).sort());
  for (const [id, e] of Object.entries(ENCOUNTERS)) {
    for (const k of ['description', 'greet', 'more']) assert.ok(typeof e[k] === 'string' && e[k].trim(), id + ' ' + k);
    assert.ok(e.greet.length <= 90, id + ' : salutation brève');
    assert.notEqual(e.more, HEROES.find(h => h.id === id).line, id + ' : la réplique d’origine n’est pas dupliquée');
  }
  for (const id of ['guildmaster', ...world.places.map(p => p.id)]) assert.ok(SPOTS[id], id);
});
