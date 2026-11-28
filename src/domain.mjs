import { randomUUID } from 'node:crypto';
import { ITEMS, PLACES, QUESTS, publicQuest, questById } from './quests.mjs';
// Taille de la carte : source unique partagée avec le client (décor, collisions, habitants).
import { MAP_SIZE } from '../public/render/village-map.js';

// `npc` et `quest` : contrat M1b de la quête d'accueil, inchangé. `places` et `quests` : ajouts
// additifs (docs/18) — cibles des quêtes à étapes et définitions publiques, lues par le client.
// `size` : côté de la carte carrée, agrandie de 9 à 20 (village étendu) ; le cœur 9x9 est inchangé.
export const world = Object.freeze({
  size: MAP_SIZE, spawn: { x: 1, y: 1 },
  npc: { id: 'guildmaster', name: 'Maître de guilde', x: 4, y: 4 },
  quest: { id: 'welcome', title: 'Bienvenue à la guilde', reward: 'badge-guilde' },
  places: PLACES,
  quests: QUESTS.map(publicQuest),
  items: ITEMS
});

export class GameError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export function normalizeName(name) {
  if (typeof name !== 'string' || !name.trim() || name.trim().length > 32)
    throw new GameError(400, 'Nom requis (1 à 32 caractères)');
  return name.trim();
}
export function validateKey(key) {
  if (typeof key !== 'string' || !key.trim() || key.length > 128)
    throw new GameError(400, 'Idempotency-Key requise');
}

// État dérivé d'une quête à étapes pour un joueur. `progress` ne contient que les quêtes
// acceptées ({ status: 'active'|'complete', step }) ; « locked » et « available » se déduisent.
export function questState(p, q) {
  const row = p.progress?.[q.id];
  const total = q.steps.length;
  if (row) return { status: row.status, step: row.status === 'complete' ? total : row.step, total };
  const unlocked = q.requires.every(r => r === 'welcome' ? p.quest === 'complete' : p.progress?.[r]?.status === 'complete');
  return { status: unlocked ? 'available' : 'locked', step: 0, total };
}
// Champ additif du snapshot joueur : progression réelle de chaque quête à étapes.
export const questsView = p => Object.fromEntries(QUESTS.map(q => [q.id, questState(p, q)]));

const refuse = message => { throw new GameError(409, message); };
const itemName = id => ITEMS[id] || id;

function acceptQuest(p, q) {
  const s = questState(p, q);
  if (s.status === 'locked') refuse('Contrat verrouillé : termine d\'abord la quête d\'accueil.');
  if (s.status !== 'available') refuse(s.status === 'complete' ? 'Contrat déjà terminé.' : 'Contrat déjà accepté.');
  p.progress[q.id] = { status: 'active', step: 0 };
  return q.accepted;
}

function advanceQuest(p, action, target) {
  const matching = QUESTS.filter(q => q.steps.some(s => s.action === action && s.target === target));
  if (!matching.length) throw new GameError(400, 'Action ou cible inconnue');
  for (const q of matching) {
    const s = questState(p, q);
    if (s.status !== 'active') continue;
    const step = q.steps[s.step];
    if (step.action !== action || step.target !== target) refuse('Pas maintenant. Objectif : ' + step.objective);
    // Toutes les vérifications avant toute mutation : une transition s'applique entière ou pas du tout.
    const { consume = {}, grant = {} } = step.effects || {};
    for (const [item, n] of Object.entries(consume))
      if ((p.inventory[item] || 0) < n) refuse('Il te manque : ' + itemName(item) + '.');
    for (const [item, n] of Object.entries(consume)) {
      const left = p.inventory[item] - n;
      if (left > 0) p.inventory[item] = left; else delete p.inventory[item];   // jamais de quantité nulle ou négative
    }
    for (const [item, n] of Object.entries(grant)) p.inventory[item] = (p.inventory[item] || 0) + n;
    const last = s.step + 1 === q.steps.length;
    p.progress[q.id] = last ? { status: 'complete', step: q.steps.length } : { status: 'active', step: s.step + 1 };
    return last ? step.message + ' ' + q.done : step.message;
  }
  const states = matching.map(q => [q, questState(p, q)]);
  const done = states.find(([, s]) => s.status === 'complete');
  if (done) refuse('Contrat « ' + done[0].title + ' » déjà terminé.');
  refuse('Accepte d\'abord le contrat « ' + matching[0].title + ' » au tableau des contrats.');
}

// Transition métier pure, partagée par le stockage volatile et PostgreSQL. Mute `p`
// ({ quest, inventory, progress }) uniquement si l'action est acceptée ; sinon lève GameError.
export function applyAction(p, action, target) {
  p.progress ??= {};
  let message;
  if (action === 'accept' && target === world.quest.id) {
    if (p.quest === 'available') p.quest = 'active';
    message = p.quest === 'complete' ? 'Quête déjà terminée.' : 'Bienvenue ! Parle au maître de guilde.';
  } else if (action === 'talk' && target === world.npc.id) {
    if (p.quest === 'active') {
      p.quest = 'complete';
      p.inventory[world.quest.reward] = 1;
      message = 'Quête terminée : badge de guilde reçu !';
    } else {
      message = p.quest === 'complete' ? 'Tu es déjà membre de la guilde.' : 'Accepte ma quête pour rejoindre la guilde.';
    }
  } else if (action === 'accept' && questById(target)) {
    message = acceptQuest(p, questById(target));
  } else if (typeof action === 'string' && typeof target === 'string') {
    message = advanceQuest(p, action, target);
  } else throw new GameError(400, 'Action ou cible inconnue');
  return message;
}
export function createGame() {
  const players = new Map();
  function snapshot(p) {
    return { id: p.id, name: p.name, quest: p.quest, inventory: { ...p.inventory }, quests: questsView(p) };
  }
  function player(token) {
    const p = players.get(token);
    if (!p) throw new GameError(401, 'Session inconnue');
    return p;
  }
  return {
    storage: 'volatile',
    async ready() { return true; },
    create(name) {
      name = normalizeName(name);
      const token = randomUUID();
      const p = { id: randomUUID(), name: name.trim(), quest: 'available', inventory: {}, progress: {}, requests: new Map() };
      players.set(token, p);
      return { token, player: snapshot(p) };
    },
    get(token) { return snapshot(player(token)); },
    action(token, key, action, target) {
      const p = player(token);
      validateKey(key);
      const signature = JSON.stringify([action, target]);
      const old = p.requests.get(key);
      if (old) {
        if (old.signature !== signature) throw new GameError(409, 'Clé déjà utilisée pour une autre action');
        return structuredClone(old.result);
      }
      // Travail sur une copie : un refus ne laisse aucune mutation partielle.
      const next = structuredClone({ quest: p.quest, inventory: p.inventory, progress: p.progress });
      const message = applyAction(next, action, target);
      Object.assign(p, next);
      const result = { message, player: snapshot(p) };
      p.requests.set(key, { signature, result });
      return structuredClone(result);
    }
  };
}
