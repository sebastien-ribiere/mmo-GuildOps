import { mountRenderer } from './render/mount.js';
import { frameFrom, parseRendererPreference } from './render/scene-model.js';
const $ = id => document.getElementById(id);
let token = localStorage.getItem('guildops-token'), player, world, pos, busy = false, view = null;
// La couche de rendu est isolée : elle reçoit une frame dérivée de l'état, jamais l'inverse.
mountRenderer({ canvas: $('world'), preference: parseRendererPreference(location.search), note: $('renderer-note') })
  .then(v => { view = v; window.__guildopsRender = v; if (world && player) draw(); });
const status = message => { $('status').textContent = message; };
// Habillage narratif facultatif : s'il ne charge pas, les boutons restent masqués et le jeu continue.
// Le tableau lit l'état réel des contrats (définitions serveur + snapshot joueur) et peut accepter
// un contrat jouable via acceptMission ; le journal (#missions) offre la même acceptation sans lui.
let lore = null;
import('./lore/lore-ui.js')
  .then(m => { lore = m.mountLore({ registryButton: $('open-registry'), boardButton: $('open-board'), guildmasterNote: $('guildmaster-note'), questStatus: () => player?.quest,
    missions: () => missions(), onAccept: id => acceptMission(id), busy: () => busy }); })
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
    if (step&&step.target===place.id) return { place, action:step.action, label:step.label };
  }
  const step=missions().flatMap(m=>m.steps).find(s=>s.target===place.id);
  return step ? { place, action:step.action, label:step.label } : null;
}
const STATUS={locked:'Verrouillé',available:'Disponible',active:'En cours',complete:'Terminé'};
function renderMissions() {
  const box=$('missions'); box.replaceChildren();
  for (const m of missions()) {
    const s=m.state, div=document.createElement('div');
    div.className='mission mission-'+s.status; div.dataset.mission=m.id;
    const line=(cls,text)=>{const p=document.createElement('p');p.className=cls;p.textContent=text;div.append(p);};
    line('mission-title',m.title+' — '+STATUS[s.status]);
    if (s.status==='active') {
      line('mission-objective','Objectif : '+m.steps[s.step].objective);
      line('mission-progress','Étape '+(s.step+1)+' / '+s.total);
    } else if (s.status==='available') {
      line('mission-objective','Contrat proposé au tableau des contrats.');
      const b=document.createElement('button'); b.type='button'; b.className='mission-accept'; b.textContent='Accepter le contrat';
      b.disabled=busy; b.onclick=()=>acceptMission(m.id); div.append(b);
    } else if (s.status==='locked') line('mission-objective','Termine d’abord la quête d’accueil.');
    else line('mission-progress','Étapes '+s.total+' / '+s.total+' — récompense : '+(world.items?.[m.reward]||m.reward));
    box.append(div);
  }
  const c=contextual();
  $('interact').textContent=c?c.label:'Interagir';
  $('interact').disabled=busy||!c;
}
function render() {
  $('login').hidden=true;$('play').hidden=false;
  $('hero').textContent=player.name;
  $('quest').textContent=({available:'Bienvenue à la guilde — disponible',active:'Parle au maître de guilde',complete:'Quête terminée'})[player.quest];
  $('inventory').textContent=Object.entries(player.inventory).map(([k,v])=>k+' × '+v).join(', ')||'Vide';
  $('accept').disabled=busy||!near()||player.quest!=='available';
  $('talk').disabled=busy||!near();
  renderMissions();
  lore?.refresh();
  draw();
}
function move(dx,dy) {
  if (!player||busy) return;
  const x=pos.x+dx,y=pos.y+dy;
  if(x<0||y<0||x>=world.size||y>=world.size||(x===world.npc.x&&y===world.npc.y)) return;
  if((world.places||[]).some(p=>p.x===x&&p.y===y)) return;
  pos={x,y};render();
}
async function enter(p) { world=await api('/api/world');player=p;pos={...world.spawn};render(); }
async function action(path,body,{ requireNear=true }={}) {
  if(busy||(requireNear&&!near())) return;
  busy=true;render();
  try {
    const result=await api(path,{method:'POST',headers:{'Idempotency-Key':crypto.randomUUID()},...(body?{body:JSON.stringify(body)}:{})});
    player=result.player;status(result.message);
  } catch(e){
    if(e.status>=400&&e.status<500&&e.status!==401){
      // Refus métier (ordre, cible, objet manquant) : on relit l'état confirmé par le serveur.
      status('Action refusée : '+e.message);
      try{player=await api('/api/players/me');}catch{}
    } else status('Action non confirmée : '+e.message+' ; réessaie après rétablissement.');
  }
  finally{busy=false;render();}
}
function acceptMission(id) { return action('/api/quests/'+encodeURIComponent(id)+'/accept',null,{requireNear:false}); }
$('join').addEventListener('submit',async e=>{
  e.preventDefault();
  if(busy)return;busy=true;
  try{const result=await api('/api/players',{method:'POST',body:JSON.stringify({name:$('name').value})});token=result.token;localStorage.setItem('guildops-token',token);await enter(result.player);status('Bienvenue au village !');}
  catch(e){status(e.message);}
  finally{busy=false;if(player)render();}
});
$('accept').onclick=()=>action('/api/quests/welcome/accept');
$('talk').onclick=()=>action('/api/interactions',{action:'talk',target:'guildmaster'});
$('interact').onclick=()=>{const c=contextual();if(c)action('/api/interactions',{action:c.action,target:c.place.id},{requireNear:false});};
$('logout').onclick=()=>{if(busy)return;localStorage.removeItem('guildops-token');token=null;player=null;$('play').hidden=true;$('login').hidden=false;status('Session locale effacée.');};
document.querySelectorAll('[data-move]').forEach(b=>b.onclick=()=>move(...b.dataset.move.split(',').map(Number)));
const keys={ArrowUp:[0,-1],z:[0,-1],w:[0,-1],ArrowDown:[0,1],s:[0,1],ArrowLeft:[-1,0],q:[-1,0],a:[-1,0],ArrowRight:[1,0],d:[1,0]};
window.addEventListener('keydown',e=>{if(!player||e.target instanceof HTMLInputElement)return;const delta=keys[e.key];if(delta){e.preventDefault();move(...delta);}});
if(token) {
  try{await enter(await api('/api/players/me'));status('Session retrouvée.');}
  catch(e){if(e.status===401){localStorage.removeItem('guildops-token');token=null;status('Session inconnue ou expirée : reconnecte-toi avec un nouveau personnage.');}else status('Serveur indisponible. Recharge la page pour retrouver la session.');}
}
