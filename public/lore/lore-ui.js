// Habillage narratif (docs/17 du dépôt formateur) : registre de guilde et tableau des contrats.
// Textes en lecture seule. Les contrats JOUABLES (définis par le serveur, docs/18) affichent leur état
// réel, fourni par le contrôleur ; l'acceptation passe par le contrôleur (onAccept), jamais d'ici.
// Chargé en import dynamique par app.js : un échec ici ne touche jamais le parcours de quête.
import { CATEGORIES, CONTRACTS, HEROES, SOURCE } from './heritage.js';
import { RESIDENTS } from '../render/scene-model.js';

// Personnages visibles dans le village : habitants décoratifs + Prudence au poste du maître de guilde.
export const GUILDMASTER_ID = 'prudence-productowner';
const inVillage = new Set([GUILDMASTER_ID, ...RESIDENTS.map(r => r.id)]);
const QUEST_STATUS = { available: 'Disponible', active: 'En cours', complete: 'Terminée' };
const MISSION_STATUS = { locked: 'Verrouillé — termine d’abord l’accueil', available: 'Disponible', active: 'En cours', complete: 'Terminé' };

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

function board(questStatus, missions, onAccept, busy) {
  const tbody = el('tbody');
  const welcome = el('td', { class: 'lore-status lore-playable' });
  tbody.append(el('tr', { 'data-contract': 'welcome' },
    el('td', {}, el('strong', { textContent: 'Bienvenue à la guilde' }), el('br'), el('span', { textContent: 'Présente-toi au maître de guilde au centre du village.' })),
    el('td', { textContent: 'Accueil' }), welcome));
  // Seuls les contrats que le serveur décrit comme jouables quittent l'état « À venir ».
  const playable = new Map(missions().map(m => [m.id, m]));
  const cells = new Map();
  for (const c of CONTRACTS) {
    const live = playable.has(c.id);
    const status = el('td', { class: 'lore-status' + (live ? ' lore-playable' : ''), textContent: live ? '' : 'À venir — non jouable dans cette version' });
    if (live) cells.set(c.id, status);
    tbody.append(el('tr', { 'data-contract': c.id, class: live ? 'lore-live' : 'lore-unavailable' },
      el('td', {}, el('strong', { textContent: c.title }), el('br'), el('span', { textContent: c.description })),
      el('td', { textContent: CATEGORIES[c.category] }), status));
  }
  const table = el('table', { class: 'lore-contracts' },
    el('thead', {}, el('tr', {}, el('th', { scope: 'col', textContent: 'Contrat' }), el('th', { scope: 'col', textContent: 'Catégorie' }), el('th', { scope: 'col', textContent: 'Statut' }))),
    tbody);
  const others = CONTRACTS.length - cells.size;
  const d = dialog('lore-board', 'Tableau des contrats',
    'Contrats jouables : Bienvenue à la guilde' + [...cells.keys()].map(id => ', ' + playable.get(id).title).join('') + '. Les ' + others + ' autres contrats sont affichés pour l’ambiance ; ils ne peuvent être ni acceptés ni récompensés.', el('div', { class: 'lore-scroll' }, table));
  function refresh() {
    welcome.textContent = 'Jouable — ' + (QUEST_STATUS[questStatus()] || 'à découvrir');
    const current = new Map(missions().map(m => [m.id, m]));
    for (const [id, cell] of cells) {
      const m = current.get(id), s = m?.state;
      cell.replaceChildren('Jouable — ' + (s ? MISSION_STATUS[s.status] + (s.status === 'active' ? ' (étape ' + (s.step + 1) + ' / ' + s.total + ')' : '') : 'à découvrir'));
      if (s?.status === 'available') {
        const b = el('button', { type: 'button', class: 'lore-accept', textContent: 'Accepter le contrat' });
        b.disabled = busy();
        b.onclick = () => onAccept(id);
        cell.append(el('br'), b);
      }
    }
  }
  return { dialog: d, refresh };
}

// questStatus : () => 'available' | 'active' | 'complete' | undefined (lecture seule de l'état du contrôleur).
// missions : () => [{ id, title, steps, state }] — définitions serveur + état réel ; vide avant connexion.
// Le tableau est construit à la première ouverture, quand les définitions serveur sont connues.
export function mountLore({ registryButton, boardButton, guildmasterNote, questStatus, missions = () => [], onAccept = () => {}, busy = () => false }) {
  const reg = registry();
  let contracts = null;
  const ensureBoard = () => (contracts ??= board(questStatus, missions, onAccept, busy));
  registryButton.onclick = () => reg.showModal();
  boardButton.onclick = () => { const b = ensureBoard(); b.refresh(); b.dialog.showModal(); };
  registryButton.hidden = boardButton.hidden = false;
  const master = HEROES.find(h => h.id === GUILDMASTER_ID);
  guildmasterNote.textContent = 'Maître de guilde : ' + master.name + ' — « ' + master.line + ' »';
  guildmasterNote.hidden = false;
  return { refresh: () => contracts?.refresh() };
}
