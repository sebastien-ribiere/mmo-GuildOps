// Habillage narratif (docs/17 du dépôt formateur) : registre de guilde et tableau des contrats.
// Textes en lecture seule. Les contrats JOUABLES (définis par le serveur, docs/18) affichent leur état
// réel, fourni par le contrôleur ; l'acceptation passe par le contrôleur (onAccept), jamais d'ici.
// Chargé en import dynamique par app.js : un échec ici ne touche jamais le parcours de quête.
// Présentation (docs/20, docs/21) : fiches et filtres par état réel, blasons, pictogrammes du sprite local.
import { CATEGORIES, CONTRACTS, HEROES, SOURCE } from './heritage.js';
import { ENCOUNTERS } from './encounters.js';
import { RESIDENTS, SPOTS } from '../render/village-map.js';

// Les douze membres sont dans le village (public/render/village-map.js) : Prudence au poste du maître
// de guilde, Gérard, Alice et Archibald cibles de quête (world.places), les huit autres habitants sur la carte.
export const GUILDMASTER_ID = 'prudence-productowner';
// Cibles de quête placées sur la carte par le serveur (world.places) dont l'ID est celui d'un membre.
const onBoard = new Set(['gerard-dev', 'alice-ux', 'archibald-platform']);
const spotOf = new Map([[GUILDMASTER_ID, SPOTS.guildmaster], ...[...onBoard].map(id => [id, SPOTS[id]]), ...RESIDENTS.map(r => [r.id, r.spot])]);
const QUEST_STATUS = { available: 'Disponible', active: 'En cours', complete: 'Terminée' };
const MISSION_STATUS = { locked: 'Verrouillé — termine d’abord l’accueil', available: 'Disponible', active: 'En cours', complete: 'Terminé' };
const FILTERS = [['all', 'Tous'], ['available', 'Disponibles'], ['active', 'En cours'], ['complete', 'Terminés'], ['upcoming', 'À venir']];

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') node.className = v; else if (k in node) node[k] = v; else node.setAttribute(k, v);
  }
  node.append(...children.filter(c => c != null));
  return node;
}
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'icon'); svg.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS('http://www.w3.org/2000/svg', 'use'); use.setAttribute('href', '#' + name);
  svg.append(use); return svg;
}
const initials = name => name.split(/[\s-]+/).filter(Boolean).slice(0, 2).map(w => w[0]).join('').toUpperCase();
// Teinte stable par ID : blason sans image (aucun portrait repris, voir docs/heritage-narratif.md) ;
// les membres dotés d'une figurine peinte (DA V2) affichent son portrait, rendu depuis le modèle.
// Module chargé à part : s'il manque, le registre garde ses blasons à initiales.
const portraits = import('./portraits.js').catch(() => null);
const hue = id => [...id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 7);

// Dialogue natif : Échap et clic hors du cadre ferment ; le focus revient au bouton d'ouverture.
function dialog(id, title, iconName, intro, ...body) {
  const close = el('button', { type: 'button', class: 'btn btn-ghost btn-sm lore-close' }, icon('i-close'), 'Fermer');
  const d = el('dialog', { id, class: 'lore-dialog', 'aria-labelledby': id + '-title' },
    el('header', {}, el('h2', { id: id + '-title' }, icon(iconName), title), close),
    el('p', { class: 'lore-intro', textContent: intro }), ...body,
    el('p', { class: 'lore-source' }, 'Source : ',
      el('a', { href: SOURCE.repository + '/tree/' + SOURCE.revision + '/game-data', target: '_blank', rel: 'noopener noreferrer', textContent: 'GuildOps, révision ' + SOURCE.revision.slice(0, 7) }),
      ' — textes d’origine, statut « proposition ».'));
  let opener = null;
  close.onclick = () => d.close();
  d.addEventListener('click', e => { if (e.target === d) d.close(); });   // clic hors du cadre
  d.addEventListener('close', () => opener?.focus());
  document.body.append(d);
  return { d, open(from) { opener = from; d.showModal(); } };
}

function registry() {
  const list = el('ul', { class: 'lore-heroes' }, ...HEROES.map(h => {
    const spot = spotOf.get(h.id);
    const presence = h.id === GUILDMASTER_ID ? 'Maître de guilde · ' + spot : onBoard.has(h.id) ? 'Cible de quête · ' + spot : spot ? 'Au village · ' + spot : null;
    return el('li', { class: 'lore-hero', 'data-hero': h.id },
      (() => {
        const c = el('span', { class: 'crest lore-crest', 'aria-hidden': 'true', textContent: initials(h.name), style: `--crest-hue:${hue(h.id)}` });
        portraits.then(m => m?.fillCrest(c, h.id, initials(h.name)));
        return c;
      })(),
      el('div', {},
        el('h3', { textContent: h.name }),
        el('p', { class: 'lore-role', textContent: h.mmoRole }),
        el('p', { class: 'lore-trade', textContent: h.role }),
        el('p', { class: 'lore-accessory' }, el('span', { class: 'label', textContent: 'Accessoire : ' }), h.accessory),
        el('blockquote', { textContent: '« ' + h.line + ' »' }),
        presence ? el('span', { class: 'chip presence', 'data-state': 'complete', textContent: presence }) : null));
  }));
  return dialog('lore-registry', 'Registre de la guilde', 'i-banner',
    'Les douze membres de la guilde vivent au village : rejoins-les à pied pour les saluer ou leur parler. Gérard Dev, à l’atelier de maintenance, intervient dans le contrat du golem.', list);
}

// Fiche de contrat : titre, description d'origine, catégorie et statut réel ; « À venir » sans bouton.
function card(id, title, description, category, live) {
  const status = el('p', { class: 'lore-status' });
  const foot = el('div', { class: 'contract-foot' }, status);
  const li = el('li', { class: 'contract-card ' + (live ? 'lore-live' : 'lore-unavailable'), 'data-contract': id },
    el('span', { class: 'contract-cat' }, icon(live ? 'i-scroll' : 'i-hourglass'), category),
    el('h4', { textContent: title }),
    el('p', { class: 'contract-desc', textContent: description }), foot);
  return { li, status, foot };
}

function board(questStatus, missions, onAccept, busy) {
  const playable = new Map(missions().map(m => [m.id, m]));
  const welcome = card('welcome', 'Bienvenue à la guilde', 'Présente-toi au maître de guilde, devant le hall de la guilde.', 'Accueil', true);
  const live = new Map();
  const liveList = el('ul', { class: 'contract-list', 'aria-label': 'Contrats jouables' }, welcome.li);
  const upcomingList = el('ul', { class: 'contract-list', 'aria-label': 'Contrats à venir' });
  // Seuls les contrats que le serveur décrit comme jouables quittent l'état « À venir ».
  for (const c of CONTRACTS) {
    const isLive = playable.has(c.id);
    const f = card(c.id, c.title, c.description, CATEGORIES[c.category], isLive);
    if (isLive) { live.set(c.id, f); liveList.append(f.li); }
    else { f.li.dataset.state = 'upcoming'; f.status.textContent = 'À venir — non jouable dans cette version'; upcomingList.append(f.li); }
  }
  const others = CONTRACTS.length - live.size;
  const liveCount = el('span', { class: 'count' }), upcomingCount = el('span', { class: 'count', textContent: '(' + others + ')' });
  const liveSection = el('section', { class: 'lore-section', 'aria-labelledby': 'board-live' },
    el('h3', { id: 'board-live' }, icon('i-scroll'), 'Contrats ouverts ', liveCount), liveList);
  const upcomingSection = el('section', { class: 'lore-section', 'aria-labelledby': 'board-upcoming' },
    el('h3', { id: 'board-upcoming' }, icon('i-hourglass'), 'À venir — prochaines versions ', upcomingCount), upcomingList);
  const empty = el('p', { class: 'empty-filter', textContent: 'Aucun contrat dans cet état pour le moment.', hidden: true });
  let filter = 'all';
  const buttons = FILTERS.map(([key, label]) => {
    const b = el('button', { type: 'button', class: 'filter-btn', 'data-filter': key }, label + ' ', el('span', { class: 'n' }));
    b.onclick = () => { filter = key; refresh(); };
    return b;
  });
  const filters = el('div', { class: 'filters', role: 'group', 'aria-label': 'Filtrer les contrats par état' }, ...buttons);
  const { d, open } = dialog('lore-board', 'Tableau des contrats', 'i-scroll',
    'Contrats jouables : Bienvenue à la guilde' + [...live.keys()].map(id => ', ' + playable.get(id).title).join('') + '. Les ' + others + ' autres contrats sont affichés pour l’ambiance ; ils ne peuvent être ni acceptés ni récompensés.',
    filters, empty, liveSection, upcomingSection);

  function refresh() {
    const q = questStatus();
    welcome.li.dataset.state = q || 'available';
    welcome.status.textContent = 'Jouable — ' + (QUEST_STATUS[q] || 'à découvrir');
    const current = new Map(missions().map(m => [m.id, m]));
    for (const [id, f] of live) {
      const s = current.get(id)?.state;
      f.li.dataset.state = s?.status || 'locked';
      f.status.textContent = 'Jouable — ' + (s ? MISSION_STATUS[s.status] + (s.status === 'active' ? ' (étape ' + (s.step + 1) + ' / ' + s.total + ')' : '') : 'à découvrir');
      f.foot.querySelector('.lore-accept')?.remove();
      if (s?.status === 'available') {
        const b = el('button', { type: 'button', class: 'btn btn-primary btn-sm lore-accept' }, icon('i-quill'), 'Accepter le contrat');
        b.disabled = busy();
        b.onclick = () => onAccept(id);
        f.foot.append(b);
      }
    }
    // Filtres et compteurs calculés sur les états réels affichés.
    const all = [...liveList.children, ...upcomingList.children];
    const count = key => key === 'all' ? all.length : all.filter(li => li.dataset.state === key).length;
    for (const b of buttons) {
      const key = b.dataset.filter;
      b.querySelector('.n').textContent = '(' + count(key) + ')';
      b.setAttribute('aria-pressed', String(key === filter));
    }
    for (const li of all) li.hidden = filter !== 'all' && li.dataset.state !== filter;
    const shownLive = [...liveList.children].filter(li => !li.hidden).length, shownUpcoming = [...upcomingList.children].filter(li => !li.hidden).length;
    liveCount.textContent = '(' + liveList.children.length + ')';
    liveSection.hidden = !shownLive; upcomingSection.hidden = !shownUpcoming;
    empty.hidden = Boolean(shownLive || shownUpcoming);
  }
  return { dialog: d, open, refresh };
}

// questStatus : () => 'available' | 'active' | 'complete' | undefined (lecture seule de l'état du contrôleur).
// missions : () => [{ id, title, steps, state }] — définitions serveur + état réel ; vide avant connexion.
// Le tableau est construit à la première ouverture, quand les définitions serveur sont connues.
// hero(id) : fiche d'un membre (ou du maître de guilde avec 'guildmaster') pour la carte de rencontre.
export function mountLore({ registryButton, boardButton, guildmasterNote, questStatus, missions = () => [], onAccept = () => {}, busy = () => false }) {
  const reg = registry();
  let contracts = null;
  const ensureBoard = () => (contracts ??= board(questStatus, missions, onAccept, busy));
  registryButton.onclick = () => reg.open(registryButton);
  boardButton.onclick = () => { const b = ensureBoard(); b.refresh(); b.open(boardButton); };
  registryButton.hidden = boardButton.hidden = false;
  const master = HEROES.find(h => h.id === GUILDMASTER_ID);
  guildmasterNote.textContent = 'Maître de guilde : ' + master.name + ' — « ' + master.line + ' »';
  guildmasterNote.hidden = false;
  return {
    refresh: () => contracts?.refresh(),
    // Fiche + textes de rencontre : talk = [réplique d'origine, réplique additionnelle].
    hero: id => {
      const h = HEROES.find(h => h.id === (id === 'guildmaster' ? GUILDMASTER_ID : id));
      if (!h) return null;
      const e = ENCOUNTERS[h.id] || {};
      return { ...h, description: e.description || h.role, greet: e.greet || 'Bonjour.', talk: [h.line, e.more].filter(Boolean), after: e.after || {}, during: e.during || {} };
    }
  };
}
