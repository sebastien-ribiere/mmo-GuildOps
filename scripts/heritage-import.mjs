// Régénère public/lore/heritage.js à partir des données narratives du premier GuildOps.
// Usage : node scripts/heritage-import.mjs <roster.v0.1.json> <quest-catalogue.v0.1.json>
// Sources : dépôt public sebastien-ribiere/GuildOps à la révision SOURCE_REVISION
//   git -C <GuildOps> show <rev>:game-data/roster.v0.1.json > roster.json
// Seuls les champs narratifs sont repris (docs/17 du dépôt formateur) : ni compétences,
// ni traits chiffrés, ni coûts, ni récompenses, ni probabilités, ni incidents.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';

export const SOURCE_REVISION = 'e26a63c85565cdbb9b224e0a0ba6b4a40d89ff99';
// Rôles MMO candidats (docs/17-heritage-narratif-guildops.md) : propositions, pas des règles.
const MMO_ROLES = {
  'jean-michel-sre': 'Ingénieur', 'gerard-dev': 'Homme à tout faire', 'merlinda-qa': 'Magicienne',
  'borborygme-release': 'Livraisons', 'archibald-platform': 'Bâtisseur', 'prudence-productowner': 'Contrats et accueil',
  'hermine-secops': 'Gardienne', 'gaston-finops': 'Trésorier', 'alice-ux': 'Médiatrice',
  'leon-dataops': 'Devin', 'zelie-cloudops': 'Invocatrice', 'clovis-scrum': 'Tournoi'
};

const [rosterPath, cataloguePath] = process.argv.slice(2);
if (!rosterPath || !cataloguePath) { console.error('Usage : node scripts/heritage-import.mjs <roster.json> <quest-catalogue.json>'); process.exit(2); }
const raw = p => readFileSync(p);
const sha = b => createHash('sha256').update(b).digest('hex');
const rosterRaw = raw(rosterPath), catalogueRaw = raw(cataloguePath);
const roster = JSON.parse(rosterRaw), catalogue = JSON.parse(catalogueRaw);

const heroes = roster.heroes.map(h => {
  if (!MMO_ROLES[h.id]) throw Error('ID inattendu : ' + h.id);
  return { id: h.id, name: h.name, role: h.role, mmoRole: MMO_ROLES[h.id], accessory: h.accessory, line: h.line };
});
const contracts = catalogue.templates.map(q => ({ id: q.id, title: q.title, category: q.category, description: q.description }));
if (heroes.length !== 12 || contracts.length !== 20) throw Error('Attendu : 12 personnages et 20 contrats');

const source = {
  repository: 'https://github.com/sebastien-ribiere/GuildOps',
  revision: SOURCE_REVISION,
  files: {
    'game-data/roster.v0.1.json': { sha256: sha(rosterRaw), status: roster.status },
    'game-data/quest-catalogue.v0.1.json': { sha256: sha(catalogueRaw), status: catalogue.status }
  }
};
const out = `// FICHIER GÉNÉRÉ par scripts/heritage-import.mjs — ne pas éditer à la main.
// Héritage narratif du premier GuildOps (docs/17 du dépôt formateur) : habillage statique,
// sans aucune règle métier. Les rôles MMO et l'attribution des PNJ restent des propositions.
// Aucune de ces 20 missions n'est jouable : la seule quête jouable reste « welcome » (src/domain.mjs).
export const SOURCE = ${JSON.stringify(source, null, 2)};

export const CATEGORIES = { corvee: 'Corvée', village: 'Village', aventure: 'Aventure', notable: 'Notable', royale: 'Royale' };

export const HEROES = ${JSON.stringify(heroes, null, 2)};

export const CONTRACTS = ${JSON.stringify(contracts, null, 2)};
`;
writeFileSync(new URL('../public/lore/heritage.js', import.meta.url), out);
console.log('public/lore/heritage.js : %d personnages, %d contrats ; roster %s, catalogue %s', heroes.length, contracts.length, source.files['game-data/roster.v0.1.json'].sha256.slice(0, 12), source.files['game-data/quest-catalogue.v0.1.json'].sha256.slice(0, 12));
