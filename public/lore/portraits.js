// Portraits peints des membres de la guilde (DA V2, docs/22 du dépôt formateur) : rendus depuis leur
// figurine 3D, servis localement. Un membre sans portrait garde son blason à initiales ; un portrait
// qui ne se charge pas (réseau, fichier absent) est retiré et le blason reprend ses initiales.
export const PORTRAITS = Object.freeze({
  'gerard-dev': '/portraits/gerard-dev.webp',
  'jean-michel-sre': '/portraits/jean-michel-sre.webp',
  'merlinda-qa': '/portraits/merlinda-qa.webp',
  'prudence-productowner': '/portraits/prudence-productowner.webp',
  'alice-ux': '/portraits/alice-ux.webp',
  'archibald-platform': '/portraits/archibald-platform.webp',
  'borborygme-release': '/portraits/borborygme-release.webp',
  'hermine-secops': '/portraits/hermine-secops.webp',
  'gaston-finops': '/portraits/gaston-finops.webp',
  'leon-dataops': '/portraits/leon-dataops.webp',
  'zelie-cloudops': '/portraits/zelie-cloudops.webp',
  'clovis-scrum': '/portraits/clovis-scrum.webp'
});

const failed = new Set();   // portraits en échec : on ne les redemande pas à chaque rendu

// Remplit un blason : portrait s'il existe, sinon le contenu de repli (initiales ou pictogramme).
export function fillCrest(node, id, fallback) {
  const src = PORTRAITS[id];
  if (!src || failed.has(id)) { node.replaceChildren(fallback); delete node.dataset.portrait; return; }
  const img = document.createElement('img');
  img.className = 'crest-portrait';
  img.alt = '';
  img.decoding = 'async';
  img.src = src;
  img.onerror = () => { failed.add(id); if (img.isConnected) { node.replaceChildren(fallback); delete node.dataset.portrait; } };
  node.dataset.portrait = id;
  node.replaceChildren(img);
}
