import { mountRenderer } from './render/mount.js';
import { frameFrom, parseRendererPreference, reached } from './render/scene-model.js';
import { BUILDINGS, RESIDENTS, SPOTS, isSolid } from './render/village-map.js';
const $ = id => document.getElementById(id);
let token = localStorage.getItem('guildops-token'), player, world, pos, busy = false, view = null;
// État d'affichage seulement (jamais envoyé au serveur) : quête suivie dans le journal et lien API perdu.
let followed = null, linkDown = false;
// Rencontre en cours (affichage local, jamais envoyé) : { id, mode: 'greet'|'talk', i } ; remise à zéro
// quand le joueur change d'interlocuteur. Saluer et Parler aux habitants n'appellent pas le serveur.
let chat = null;
// La couche de rendu est isolée : elle reçoit une frame dérivée de l'état, jamais l'inverse.
mountRenderer({ canvas: $('world'), preference: parseRendererPreference(location.search), note: $('renderer-note') })
  .then(v => { view = v; window.__guildopsRender = v; if (world && player) draw(); });
// tone : info | ok | warn (refus métier) | error (serveur injoignable) — couleur doublée par le texte.
const status = (message, tone = 'info') => { const s = $('status'); s.textContent = message; s.dataset.tone = tone; };
// Habillage narratif facultatif : s'il ne charge pas, les boutons restent masqués et le jeu continue.
// Le tableau lit l'état réel des contrats (définitions serveur + snapshot joueur) et peut accepter
// un contrat jouable via acceptMission ; le journal (#missions) offre la même acceptation sans lui.
let lore = null;
import('./lore/lore-ui.js')
  .then(m => { lore = m.mountLore({ registryButton: $('open-registry'), boardButton: $('open-board'), guildmasterNote: $('guildmaster-note'), questStatus: () => player?.quest,
    missions: () => missions(), onAccept: id => acceptMission(id), busy: () => busy, itemName });
    if (player) render(); })
  .catch(e => console.warn('[GuildOps] Habillage narratif indisponible :', e?.message || e));
async function api(path, options = {}) {
  const headers = { ...options.headers };
  if (token) headers.Authorization = 'Bearer ' + token;
  if (options.body) headers['Content-Type'] = 'application/json';
  const res = await fetch(path, { ...options, headers });
  const data = await res.json();
  if (!res.ok) { const error = new Error(data.error || 'Erreur API'); error.status = res.status; throw error; }
  return data;
}
function draw() { view?.render(frameFrom(world,pos,player)); }
// Proximité calculée côté client (convention du labo) : ce n'est PAS une preuve serveur de présence.
// Le serveur valide en revanche session, prérequis, ordre des étapes, cible et inventaire.
const adjacent = t => Math.abs(pos.x-t.x)+Math.abs(pos.y-t.y)<=1;
function near() { return adjacent(world.npc); }
// Personnage à portée (case voisine) : maître de guilde, cible de quête « npc » (Gérard) ou habitant.
// La carte garantit qu'aucune case libre n'est voisine de deux personnages (tests/village.test.mjs).
function facing() {
  if (near()) return { id:'guildmaster', heroId:'guildmaster', kind:'guildmaster', label:world.npc.name };
  const place=(world.places||[]).find(p=>p.kind==='npc'&&adjacent(p));
  if (place) return { id:place.id, heroId:place.id, kind:'place', label:place.name };
  const r=RESIDENTS.find(adjacent);
  return r ? { id:r.id, heroId:r.id, kind:'resident', label:r.label } : null;
}
// Enseigne d'un bâtiment lisible depuis son seuil (aucune action, pas d'intérieur).
const buildingHere = () => BUILDINGS.find(b=>b.front.some(f=>f.x===pos.x&&f.y===pos.y)) || null;
// Quêtes à étapes : définitions servies par le serveur (world.quests), état réel du snapshot joueur.
function missions() {
  return (world?.quests||[]).map(q=>({ ...q, state: player?.quests?.[q.id] || { status:'locked', step:0, total:q.steps.length } }));
}
// Cible adjacente et action proposée : l'étape courante si elle la vise, sinon la première action connue.
function contextual() {
  const place=(world.places||[]).find(adjacent);
  if (!place) return null;
  for (const m of missions()) {
    const step=m.state.status==='active'&&m.steps[m.state.step];
    if (step&&step.target===place.id) return { place, action:step.action, label:step.label, current:true };
  }
  const step=missions().flatMap(m=>m.steps).find(s=>s.target===place.id);
  return step ? { place, action:step.action, label:step.label, current:false } : null;
}

// ---------- Présentation (aucune donnée métier propre : tout vient de world / player) ----------
const STATUS={locked:'Verrouillé',available:'Disponible',active:'En cours',complete:'Terminé'};
const WELCOME={available:'Disponible',active:'En cours',complete:'Terminée'};
// Nom affiché d'un objet : libellé serveur (world.items) ; le badge d'accueil n'y figure pas (contrat M1b).
const LOCAL_ITEM_NAMES={'badge-guilde':'Badge de guilde'};
const ITEM_ICONS={'badge-guilde':'i-crest','piece-golem':'i-gear','badge-maintenance':'i-medal','chapeau-maire':'i-hat','badge-chapelier':'i-medal','lot-fixations':'i-bolt','badge-pont':'i-medal'};
const itemName = id => world?.items?.[id] || LOCAL_ITEM_NAMES[id] || id;
const SVG='http://www.w3.org/2000/svg';
function icon(name, cls='icon') {
  const svg=document.createElementNS(SVG,'svg'); svg.setAttribute('class',cls); svg.setAttribute('aria-hidden','true');
  const use=document.createElementNS(SVG,'use'); use.setAttribute('href','#'+name); svg.append(use); return svg;
}
function el(tag, cls, ...children) {
  const node=document.createElement(tag); if (cls) node.className=cls;
  node.append(...children.filter(c=>c!=null&&c!==false)); return node;
}
const initials = name => String(name).split(/[\s-]+/).filter(Boolean).slice(0,2).map(w=>w[0]).join('').toUpperCase();
const hue = id => [...String(id)].reduce((h,c)=>(h*31+c.charCodeAt(0))%360,7);
// Portraits peints (lore/portraits.js), chargés à part comme l'habillage : sans eux, blasons à initiales.
let portraits = null;
import('./lore/portraits.js').then(m => { portraits = m; if (player) render(); })
  .catch(e => console.warn('[GuildOps] Portraits indisponibles :', e?.message || e));
function crest(node, { id, name, kind = 'hero', iconName }) {
  node.dataset.kind=kind; node.style.setProperty('--crest-hue', hue(id||name||'x'));
  const fallback = iconName ? icon(iconName) : initials(name||'?');
  if (portraits && kind==='hero' && !iconName) {
    if (node.dataset.portrait===id && node.querySelector('img')) return;   // déjà affiché : pas de rechargement
    return portraits.fillCrest(node, id, fallback);
  }
  delete node.dataset.portrait;
  node.replaceChildren(fallback);
}
const placeById = id => (world.places||[]).find(p=>p.id===id);
const targetName = id => id==='guildmaster' ? world.npc.name : placeById(id)?.name || id;
const targetSpot = id => SPOTS[id] ? ' ('+SPOTS[id]+')' : '';

// Quête suivie : choix local, sinon la première mission active, puis l'accueil, puis un contrat disponible.
function followedId() {
  const ms=missions();
  if (followed && (followed==='welcome' || ms.some(m=>m.id===followed))) return followed;
  return ms.find(m=>m.state.status==='active')?.id
    || (player.quest!=='complete' ? 'welcome' : ms.find(m=>m.state.status==='available')?.id || ms.at(-1)?.id || 'welcome');
}
function follow(id) { followed=id; render(); }
function followButton(btn, id, current) {
  btn.dataset.follow=id; btn.setAttribute('aria-pressed', String(current));
  btn.textContent = current ? 'Quête suivie' : 'Suivre cette quête';
  btn.onclick = current ? null : () => follow(id);
}

function renderWelcome(isFollowed) {
  const q=player.quest, card=$('welcome-card');
  card.dataset.state=q; card.classList.toggle('is-followed', isFollowed);
  $('welcome-title').textContent=world.quest?.title||'Bienvenue à la guilde';
  const chip=$('welcome-chip'); chip.dataset.state=q; chip.textContent=WELCOME[q];
  // Résumé textuel historique (#quest) : conservé tel quel pour les tests et le TP, lu par les scripts.
  $('quest').textContent=({available:'Bienvenue à la guilde — disponible',active:'Parle au maître de guilde',complete:'Quête terminée'})[q];
  const objective=$('welcome-objective');
  objective.replaceChildren(el('span','label','Objectif : '), ({available:'Rejoins le maître de guilde devant le hall de la guilde et accepte sa quête.',
    active:'Parle au maître de guilde.', complete:'Tu es membre de la guilde.'})[q]);
  const reward=world.quest?.reward;
  $('welcome-target').replaceChildren(...(q==='complete'
    ? [icon('i-check'), 'Récompense reçue : '+itemName(reward)]
    : [icon('i-target'), 'Cible : '+world.npc.name+', devant le hall de la guilde']));
  $('welcome-reward').hidden=q==='complete'||!reward;
  $('welcome-reward').replaceChildren(icon(ITEM_ICONS[reward]||'i-pouch'), 'Récompense : '+itemName(reward));
  followButton(card.querySelector('.follow-btn'), 'welcome', isFollowed);
}

function renderMissions(followedMission) {
  const box=$('missions'); box.replaceChildren();
  for (const m of missions()) {
    const s=m.state, isFollowed=m.id===followedMission;
    const card=el('article','quest-card mission mission-'+s.status+(isFollowed?' is-followed':''));
    card.dataset.mission=m.id; card.dataset.state=s.status;
    // Ligne de titre lue d'un bloc (« Golem de maintenance — En cours ») : le tiret reste dans le texte.
    const chip=el('span','chip',STATUS[s.status]); chip.dataset.state=s.status;
    card.append(el('div','quest-head', el('h3','mission-title', m.title, el('span','sep',' — '), chip)));
    if (s.status==='active') {
      card.append(el('p','mission-objective', el('span','label','Objectif : '), m.steps[s.step].objective));
      const bar=el('span','bar'); bar.setAttribute('aria-hidden','true'); bar.append(el('i')); bar.firstChild.style.width=(s.step/s.total*100)+'%';
      card.append(el('div','mission-progress', el('span',null,'Étape '+(s.step+1)+' / '+s.total), bar));
      const steps=el('ol','steps'); steps.setAttribute('aria-label','Étapes du contrat');
      m.steps.forEach((step,i)=>{
        if (i<s.step) steps.append(el('li','done', icon('i-check'), el('span',null, el('span','sr-only','Fait : '), step.objective)));
        else if (i===s.step) steps.append(el('li','current', icon('i-target'), el('span',null, el('span','sr-only','En cours : '), step.objective+' (cible : '+targetName(step.target)+')')));
        else steps.append(el('li','todo', icon('i-hourglass'), el('span',null,'Étape à découvrir')));
      });
      card.append(steps);
    } else if (s.status==='available') {
      card.append(el('p','mission-objective','Contrat proposé au tableau des contrats.'));
      const b=el('button','btn btn-primary btn-sm mission-accept', icon('i-quill'), 'Accepter le contrat'); b.type='button';
      b.disabled=busy; b.onclick=()=>acceptMission(m.id); card.append(b);
    } else if (s.status==='locked') card.append(el('p','mission-objective', icon('i-lock'), ' Termine d’abord la quête d’accueil.'));
    else card.append(el('p','mission-progress','Étapes '+s.total+' / '+s.total+' — récompense : '+itemName(m.reward)));
    if (s.status!=='complete' && m.reward) card.append(el('p','mission-reward', icon(ITEM_ICONS[m.reward]||'i-pouch'), 'Récompense : '+itemName(m.reward)));
    if (m.description && isFollowed && s.status!=='active') card.append(el('p','lore-note', m.description));
    const fb=el('button','follow-btn'); fb.type='button'; followButton(fb, m.id, isFollowed); card.append(fb);
    box.append(card);
  }
}

function renderInventory() {
  const entries=Object.entries(player.inventory);
  // Résumé textuel historique (#inventory) : même format qu'avant la refonte (« id × n »).
  $('inventory').textContent=entries.map(([k,v])=>k+' × '+v).join(', ')||'Vide';
  const grid=$('inventory-grid'); grid.replaceChildren();
  if (!entries.length) { grid.append(el('li','inv-empty','Ton sac est vide. Les récompenses de quête apparaîtront ici.')); return; }
  for (const [id,n] of entries) {
    const slot=el('li','inv-slot'); slot.dataset.item=id; slot.title=itemName(id)+' × '+n;
    const qty=el('span','inv-qty','×'+n);
    slot.append(el('span','inv-icon', icon(ITEM_ICONS[id]||'i-pouch'), qty), el('span','inv-name', itemName(id)));
    grid.append(slot);
  }
}

// Carte de rencontre : qui est à portée, sa réplique, l'action réellement possible et pourquoi sinon.
// Personnage voisin : nom et rôle, puis deux actions — Saluer (réponse brève, locale) et Parler
// (description + réplique). Le dialogue de quête reste celui du serveur : #talk pour le maître de
// guilde, #interact (étape réelle) pour Gérard. Une salutation n'envoie aucune requête.
function questLineFor(id) {
  for (const m of missions()) {
    const step=m.state.status==='active'&&m.steps[m.state.step];
    if (step&&step.target===id) return 'Contrat « '+m.title+' » : '+step.objective+' Utilise « '+step.label+' ».';
  }
  return '';
}
function talkLines(hero) {
  const done=Object.entries(hero.after||{}).filter(([q])=>player.quests?.[q]?.status==='complete').map(([,l])=>l);
  const during=Object.entries(hero.during||{}).filter(([q])=>player.quests?.[q]?.status==='active').map(([,l])=>l);
  return [...during, ...done, ...hero.talk];
}
// Cibles sans fiche de membre (golem, arbre, maire, pont, dépôt) : rôle et ligne de narration lus dans
// les données serveur (world.places[].card, [avant, après]) selon l'état réel de CE joueur.
// Le maire est un PNJ secondaire (docs/19) : pas de biographie, pas de Saluer/Parler, seulement l'action de quête.
function placeCard(place) {
  const done=place.doneAt ? reached(player, place.doneAt) : Boolean(place.repairedBy && player.quests?.[place.repairedBy]?.status==='complete');
  const card=place.card, i=done?1:0;
  if (!card) return { kind:'hero', role:'', line:'' };
  return { kind:card.crest||'hero', iconName:card.icon, role:card.role[i], line:card.line[i] };
}
function renderEncounter(followedQuest) {
  const box=$('encounter'), c=contextual(), nearMaster=near(), who=facing();
  const hint=$('action-hint'); hint.textContent=''; delete hint.dataset.tone;
  if (chat && chat.id!==who?.id) chat=null;
  const hero=who ? lore?.hero(who.heroId) : null;
  $('accept').hidden=!(nearMaster && player.quest==='available');
  $('greet').hidden=!(who && hero);
  $('talk').hidden=!(nearMaster || (who && hero));
  $('interact').hidden=nearMaster || Boolean(who && !c) || Boolean(!who && !c && buildingHere());
  $('accept').disabled=busy||!near()||player.quest!=='available';
  $('talk').disabled=nearMaster&&busy;
  $('interact').textContent=c?c.label:'Interagir';
  $('interact').disabled=busy||!c;
  const desc=$('encounter-desc'), quest=$('encounter-quest');
  desc.textContent=''; quest.textContent='';
  const line=$('encounter-line'); delete line.dataset.mode;
  if (who) {
    box.dataset.kind='hero';
    crest($('encounter-crest'), { id: hero?.id||who.id, name: hero?.name||who.label });
    $('encounter-name').textContent=hero?.name||who.label;
    const card=!hero && who.kind==='place' ? placeCard(placeById(who.id)) : null;
    $('encounter-role').textContent=hero ? (who.kind==='guildmaster' ? 'Maître de guilde · '+hero.mmoRole : hero.mmoRole+' · '+hero.role) : card?.role||'';
    if (!hero) { line.textContent=card?.line||''; quest.textContent=questLineFor(who.id); }
    else if (chat?.mode==='greet') { line.dataset.mode='greet'; line.textContent='« '+hero.greet+' »'; }
    else if (chat?.mode==='talk') {
      const lines=talkLines(hero);
      desc.textContent=hero.description;
      line.dataset.mode='talk'; line.textContent='« '+lines[chat.i%lines.length]+' »';
      quest.textContent=questLineFor(who.id);
    } else { line.dataset.mode='prompt'; line.textContent='À portée : salue '+hero.name.split(' ')[0]+' ou parle-lui.'; }
    if (c && !c.current) { hint.textContent='Ce n’est pas l’étape en cours : le serveur la refusera.'; hint.dataset.tone='warn'; }
  } else if (c) {
    const card=placeCard(c.place);
    box.dataset.kind=card.kind;
    crest($('encounter-crest'), { id:c.place.id, name:c.place.name, kind:card.kind, iconName:card.iconName });
    $('encounter-name').textContent=c.place.name;
    $('encounter-role').textContent=card.role;
    line.textContent=card.line;
    // Action hors de l'étape en cours : on ne la présente pas comme valide ; le serveur tranchera.
    if (!c.current) { hint.textContent='Ce n’est pas l’étape en cours : le serveur la refusera.'; hint.dataset.tone='warn'; }
  } else if (buildingHere()) {
    const b=buildingHere();
    box.dataset.kind='building';
    crest($('encounter-crest'), { id:b.id, kind:'building', iconName:'i-gear' });
    $('encounter-name').textContent=b.name;
    $('encounter-role').textContent=b.role;
    line.textContent=b.line;
    hint.textContent='Bâtiment de la guilde : pas d’intérieur à visiter.';
  } else {
    box.dataset.kind='none';
    crest($('encounter-crest'), { id:'none', kind:'none', iconName:'i-compass' });
    $('encounter-name').textContent='Aucune cible à portée';
    $('encounter-role').textContent='';
    line.textContent=nextHint(followedQuest);
    hint.textContent='Approche-toi d’une cible pour agir.';
  }
  $('busy-note').hidden=!busy;
  box.setAttribute('aria-busy', String(busy));
}
// Prochaine cible de la quête suivie, d'après l'état réel ; pas de chemin ni de position inventés.
function nextHint(id) {
  if (id==='welcome') return player.quest==='complete' ? 'Explore le village ou consulte le tableau des contrats.' : 'Prochaine cible : '+world.npc.name+', devant le hall de la guilde.';
  const m=missions().find(x=>x.id===id);
  if (m?.state.status==='active') { const step=m.steps[m.state.step]; return 'Prochaine cible : '+targetName(step.target)+targetSpot(step.target)+' — « '+step.label+' ».'; }
  if (m?.state.status==='available') return 'Un contrat t’attend au tableau des contrats.';
  return 'Explore le village ou consulte le tableau des contrats.';
}

let screenShown=null;
function screen(name) {
  if (screenShown===name) return;
  screenShown=name; document.body.dataset.screen=name;
  $('login').hidden=name!=='title'; $('play').hidden=name!=='game';
  (name==='game' ? $('status-slot') : $('login-status-slot')).append($('status'));
}
function render() {
  screen('game');
  $('hero').textContent=player.name;
  crest($('hero-crest'), { id:player.id||player.name, name:player.name });
  $('link-alert').hidden=!linkDown;
  const f=followedId();
  renderWelcome(f==='welcome');
  renderMissions(f);
  renderInventory();
  renderEncounter(f);
  lore?.refresh();
  draw();
}
function move(dx,dy) {
  if (!player||busy) return;
  const x=pos.x+dx,y=pos.y+dy;
  if(x<0||y<0||x>=world.size||y>=world.size||(x===world.npc.x&&y===world.npc.y)) return;
  // Décor solide de la carte (bâtiments, arbres, mare, palissade…), cibles de quête et habitants.
  if(isSolid(x,y)||(world.places||[]).some(p=>p.x===x&&p.y===y)||RESIDENTS.some(r=>r.x===x&&r.y===y)) return;
  pos={x,y};render();
}
async function enter(p) { world=await api('/api/world');player=p;pos={...world.spawn};linkDown=false;render(); }
async function action(path,body,{ requireNear=true }={}) {
  if(busy||(requireNear&&!near())) return;
  busy=true;render();
  try {
    const result=await api(path,{method:'POST',headers:{'Idempotency-Key':crypto.randomUUID()},...(body?{body:JSON.stringify(body)}:{})});
    player=result.player;linkDown=false;status(result.message,'ok');
  } catch(e){
    if(e.status>=400&&e.status<500&&e.status!==401){
      // Refus métier (ordre, cible, objet manquant) : on relit l'état confirmé par le serveur.
      linkDown=false;status('Action refusée : '+e.message,'warn');
      try{player=await api('/api/players/me');}catch{}
    } else { linkDown=!e.status||e.status>=500; status('Action non confirmée : '+(e.status?e.message:'serveur injoignable')+' ; réessaie après rétablissement.','error'); }
  }
  finally{busy=false;render();}
}
function acceptMission(id) { return action('/api/quests/'+encodeURIComponent(id)+'/accept',null,{requireNear:false}); }

// ---------- Écran titre : création, reprise de session, erreurs ----------
function setJoining(on) {
  const b=$('join').querySelector('button');
  b.disabled=on; $('name').readOnly=on;
  $('join-label').textContent=on?'Entrée en cours…':'Rejoindre la guilde';
}
$('join').addEventListener('submit',async e=>{
  e.preventDefault();
  if(busy)return;
  const name=$('name').value.trim();
  if(!name){ status('Donne un nom à ton aventurier (1 à 32 caractères).','warn'); $('name').focus(); return; }
  busy=true;setJoining(true);
  try{const result=await api('/api/players',{method:'POST',body:JSON.stringify({name:$('name').value})});token=result.token;localStorage.setItem('guildops-token',token);await enter(result.player);status('Bienvenue au village !','ok');}
  catch(e){status(e.status ? e.message : 'Serveur injoignable : impossible de rejoindre la guilde pour l’instant. Réessaie dans un moment.','error');}
  finally{busy=false;setJoining(false);if(player)render();}
});
$('accept').onclick=()=>action('/api/quests/welcome/accept');
// Saluer : réponse locale, aucune requête, aucun effet de quête ; le joueur peut repartir aussitôt.
$('greet').onclick=()=>{const who=facing();if(!who)return;chat={id:who.id,mode:'greet',i:0};render();};
// Parler : description et réplique (une nouvelle à chaque appui). Pour le maître de guilde, Parler
// reste aussi l'action serveur historique (talk guildmaster) qui seule fait avancer l'accueil.
$('talk').onclick=()=>{
  const who=facing();if(!who)return;
  chat={id:who.id,mode:'talk',i:chat?.id===who.id&&chat.mode==='talk'?chat.i+1:0};
  if(who.kind==='guildmaster') action('/api/interactions',{action:'talk',target:'guildmaster'}); else render();
};
$('interact').onclick=()=>{const c=contextual();if(c)action('/api/interactions',{action:c.action,target:c.place.id},{requireNear:false});};
function forget(message) {
  localStorage.removeItem('guildops-token');token=null;player=null;followed=null;linkDown=false;chat=null;
  $('restore').hidden=true;$('join').hidden=false;screen('title');status(message);
}
$('logout').onclick=()=>{if(busy)return;forget('Session locale effacée.');};
document.querySelectorAll('[data-move]').forEach(b=>b.onclick=()=>move(...b.dataset.move.split(',').map(Number)));
// Navigation du carnet : Journal et Sac amènent la section à l'écran (utile sous la scène en mobile).
for (const [btn,target] of [['nav-journal','journal-title'],['nav-inventory','inventory-title']])
  $(btn).onclick=()=>{ $(target).scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}); $(target).focus({preventScroll:true}); };
// À propos : dialogue natif ; le focus revient au bouton qui l'a ouvert.
const about=$('about');
let aboutOpener=null;
document.querySelectorAll('[data-open-about]').forEach(b=>b.onclick=()=>{aboutOpener=b;about.showModal();});
about.querySelector('[data-close]').onclick=()=>about.close();
about.addEventListener('click',e=>{if(e.target===about)about.close();});
about.addEventListener('close',()=>aboutOpener?.focus());
const keys={ArrowUp:[0,-1],z:[0,-1],w:[0,-1],ArrowDown:[0,1],s:[0,1],ArrowLeft:[-1,0],q:[-1,0],a:[-1,0],ArrowRight:[1,0],d:[1,0]};
// Pas de déplacement pendant une saisie ou quand un dialogue modal est ouvert.
window.addEventListener('keydown',e=>{if(!player||e.target instanceof HTMLInputElement||document.querySelector('dialog[open]')||e.ctrlKey||e.metaKey||e.altKey)return;const delta=keys[e.key];if(delta){e.preventDefault();move(...delta);}});

// Reprise : on montre la recherche en cours, sans créer de joueur ni afficher le jeu avant la réponse.
async function restore() {
  $('restore').hidden=false;$('join').hidden=true;$('restore-actions').hidden=true;
  document.querySelector('#restore .spinner').hidden=false;
  $('restore-text').textContent='Retrouver ton aventurier…';
  status('');
  try{await enter(await api('/api/players/me'));status('Session retrouvée.','ok');}
  catch(e){
    if(e.status===401){forget('Session inconnue ou expirée : reconnecte-toi avec un nouveau personnage.');}
    else{
      document.querySelector('#restore .spinner').hidden=true;
      $('restore-text').textContent='Ton aventurier n’a pas pu être retrouvé.';
      $('restore-actions').hidden=false;
      status('Serveur indisponible : réessaie dans un moment. Ta session est conservée sur cet appareil.','error');
    }
  }
}
$('restore-retry').onclick=()=>restore();
$('restore-new').onclick=()=>forget('Session locale effacée : tu peux créer un nouvel aventurier.');
screen('title');
if(token) await restore();
