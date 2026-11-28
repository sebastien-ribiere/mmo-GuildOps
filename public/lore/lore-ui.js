// Habillage narratif (docs/17 du dépôt formateur) : registre de guilde et tableau des contrats.
// Lecture seule, côté client, sans appel API ni état : aucune mécanique, aucune récompense.
// Chargé en import dynamique par app.js : un échec ici ne touche jamais le parcours de quête.
import { CATEGORIES, CONTRACTS, HEROES, SOURCE } from './heritage.js';
import { RESIDENTS } from '../render/scene-model.js';

// Personnages visibles dans le village : habitants décoratifs + Prudence au poste du maître de guilde.
export const GUILDMASTER_ID = 'prudence-productowner';
const inVillage = new Set([GUILDMASTER_ID, ...RESIDENTS.map(r => r.id)]);
const QUEST_STATUS = { available: 'Disponible', active: 'En cours', complete: 'Terminée' };

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') node.className = v; else if (k in node) node[k] = v; else node.setAttribute(k, v);
  }
  node.append(...children.filter(c => c != null));
  return node;
}
const initials = name => name.split(/[\s-]+/).filter(Boolean).slice(0, 2).map(w => w[0]).join('').toUpperCase();
// Teinte stable par ID : blason sans image (aucun portrait repris, voir docs/heritage-narratif.md).
const hue = id => [...id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 7);

function dialog(id, title, intro, body) {
  const close = el('button', { type: 'button', class: 'lore-close', textContent: 'Fermer' });
  const d = el('dialog', { id, class: 'lore-dialog', 'aria-labelledby': id + '-title' },
    el('header', {}, el('h2', { id: id + '-title', textContent: title }), close),
    el('p', { class: 'lore-intro', textContent: intro }), body,
    el('p', { class: 'lore-source' }, 'Source : ',
      el('a', { href: SOURCE.repository + '/tree/' + SOURCE.revision + '/game-data', target: '_blank', rel: 'noopener noreferrer', textContent: 'GuildOps, révision ' + SOURCE.revision.slice(0, 7) }),
      ' — textes d’origine, statut « proposition ».'));
  close.onclick = () => d.close();
  d.addEventListener('click', e => { if (e.target === d) d.close(); });   // clic hors du cadre
  document.body.append(d);
  return d;
}

function registry() {
  const list = el('ul', { class: 'lore-heroes' }, ...HEROES.map(h => el('li', { class: 'lore-hero', 'data-hero': h.id },
    el('span', { class: 'lore-crest', 'aria-hidden': 'true', textContent: initials(h.name), style: `--crest-hue:${hue(h.id)}` }),
    el('div', {},
      el('h3', { textContent: h.name }),
      el('p', { class: 'lore-role', textContent: h.mmoRole + ' · ' + h.role + (h.id === GUILDMASTER_ID ? ' · maître de guilde' : inVillage.has(h.id) ? ' · au village' : '') }),
      el('p', { class: 'lore-accessory', textContent: 'Accessoire : ' + h.accessory }),
      el('blockquote', { textContent: '« ' + h.line + ' »' })))));
  return dialog('lore-registry', 'Registre de la guilde',
    'Les douze membres de la guilde. Les habitants du village sont un décor : ils ne proposent pas encore d’interaction.', list);
}

function board(questStatus) {
  const tbody = el('tbody');
  const welcome = el('td', { class: 'lore-status lore-playable' });
  tbody.append(el('tr', { 'data-contract': 'welcome' },
    el('td', {}, el('strong', { textContent: 'Bienvenue à la guilde' }), el('br'), el('span', { textContent: 'Présente-toi au maître de guilde au centre du village.' })),
    el('td', { textContent: 'Accueil' }), welcome));
  for (const c of CONTRACTS) tbody.append(el('tr', { 'data-contract': c.id, class: 'lore-unavailable' },
    el('td', {}, el('strong', { textContent: c.title }), el('br'), el('span', { textContent: c.description })),
    el('td', { textContent: CATEGORIES[c.category] }),
    el('td', { class: 'lore-status', textContent: 'À venir — non jouable dans cette version' })));
  const table = el('table', { class: 'lore-contracts' },
    el('thead', {}, el('tr', {}, el('th', { scope: 'col', textContent: 'Contrat' }), el('th', { scope: 'col', textContent: 'Catégorie' }), el('th', { scope: 'col', textContent: 'Statut' }))),
    tbody);
  const d = dialog('lore-board', 'Tableau des contrats',
    'Une seule quête est jouable : Bienvenue à la guilde. Les vingt autres contrats sont affichés pour l’ambiance ; ils ne peuvent être ni acceptés ni récompensés.', el('div', { class: 'lore-scroll' }, table));
  return { dialog: d, refresh: () => { welcome.textContent = 'Jouable — ' + (QUEST_STATUS[questStatus()] || 'à découvrir'); } };
}

// questStatus : () => 'available' | 'active' | 'complete' | undefined (lecture seule de l'état du contrôleur).
export function mountLore({ registryButton, boardButton, guildmasterNote, questStatus }) {
  const reg = registry(), contracts = board(questStatus);
  registryButton.onclick = () => reg.showModal();
  boardButton.onclick = () => { contracts.refresh(); contracts.dialog.showModal(); };
  registryButton.hidden = boardButton.hidden = false;
  const master = HEROES.find(h => h.id === GUILDMASTER_ID);
  guildmasterNote.textContent = 'Maître de guilde : ' + master.name + ' — « ' + master.line + ' »';
  guildmasterNote.hidden = false;
}
