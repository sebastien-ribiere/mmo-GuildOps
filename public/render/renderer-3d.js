// Renderer 3D isométrique (Three.js, servi localement). Spike P2 — docs/15 du dépôt formateur.
// Personnages et caisses : modèles GLB validés pour le cours (pipeline Blender). Le reste du décor
// est fait de primitives provisoires. Les primitives des personnages restent affichées tant que les
// modèles ne sont pas chargés, et définitivement si le chargement échoue : le jeu ne dépend pas des GLB.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { PLACE_TUNICS, RESIDENTS, toScene } from './scene-model.js';
import { BUILDINGS, TILES, tilesOf } from './village-map.js';
import { DECOR_KITS, RIM, decorPlacements } from './village-decor.js';

const MODELS = { adventurer: '/models/CH_Adventurer.glb', crate: '/models/PR_Crate.glb', hat: '/models/PR_MayorHat.glb', bridge: '/models/PR_Bridge.glb' };
// Figurines peintes (DA V2, docs/22 du dépôt formateur) : un modèle propre par membre de la guilde,
// chargé à part. Tant qu'il manque (chargement en cours ou échec), le personnage garde la variante
// recolorée de l'aventurier, ou les primitives si l'aventurier manque aussi : rendu seulement.
export const FIGURINES = Object.freeze({
  'gerard-dev': '/models/CH_GerardDev.glb',
  'jean-michel-sre': '/models/CH_JeanMichelSRE.glb',
  'merlinda-qa': '/models/CH_MerlindaQA.glb',
  'prudence-productowner': '/models/CH_PrudenceProductOwner.glb',
  'alice-ux': '/models/CH_AliceUX.glb',
  'archibald-platform': '/models/CH_ArchibaldPlatform.glb',
  'borborygme-release': '/models/CH_BorborygmeRelease.glb',
  'hermine-secops': '/models/CH_HermineSecOps.glb',
  'gaston-finops': '/models/CH_GastonFinOps.glb',
  'leon-dataops': '/models/CH_LeonDataOps.glb',
  'zelie-cloudops': '/models/CH_ZelieCloudOps.glb',
  'clovis-scrum': '/models/CH_ClovisScrum.glb'
});
// Le maître de guilde est Prudence ProductOwner (lore) ; côté jeu son identifiant reste « guildmaster ».
const GUILDMASTER_FIGURINE = 'prudence-productowner';
// Maître de guilde : même modèle que l'aventurier, palette recolorée (case de palette -> couleur).
// Tunique or #C99A50 (fiche de direction artistique), cheveux gris pour un personnage plus âgé.
const MASTER_SWATCHES = { 2: '#B8B2A6', 3: '#8A857B', 4: '#C99A50', 5: '#9C7436', 6: '#6E5126' };
const FACE_CAMERA = Math.PI / 4;              // les modèles regardent +Z ; la caméra est du côté +X/+Z

const ASPECT = 800 / 520;                     // même gabarit que le canvas 2D : la mise en page ne bouge pas
const ELEVATION = Math.atan(1 / Math.SQRT2);  // ≈ 35,26° : isométrie géométrique
const AZIMUTH = Math.PI / 4;                  // 45° : l'axe x logique part vers la droite, y vers la gauche, comme en 2D
const MAX_DPR = 2;
// Décor statique (kits DA V2) fusionné par famille et par tranche de CHUNK cases : peu d'appels de
// dessin, et la caméra peut encore écarter les tranches hors champ.
const CHUNK = 5;
// Caméra qui suit le joueur : cadrage fixe d'environ VIEW cases (comme l'ancien plateau 9x9 avec son
// décor), centre borné pour ne jamais montrer plus d'une case de vide au-delà de la carte.
const VIEW = 11;

const palette = {
  background: '#273f42', grassA: '#63865a', grassB: '#577b50', soil: '#4a3b2c', path: '#b99c66',
  player: '#527bc0', npc: '#b47745', npcHat: '#7a4a26', skin: '#e9c39a',
  wall: '#d9c49b', timber: '#6b4a2e', roof: '#8e3b2e', door: '#3a2a1e', banner: '#b47745',
  trunk: '#6b4a2e', leaves: '#3f6b3a', leavesDark: '#355c31', water: '#3f7f9a', iron: '#4a4f55', ember: '#ff9a3c',
  gold: '#d8ae65', plaster: '#cdb68a', crate: '#9b7447', awningA: '#a4473a', awningB: '#e8d9b5', crystal: '#9fb8ff', frog: '#5fa04a',
  stone: '#7d7a72', stoneLight: '#9a968c', eyeBroken: '#ff5a4a', eyeRepaired: '#7dff8a', marker: '#ffd34d',
  rim: '#56774c', hatFelt: '#6b2e3a', hatBrim: '#4d1f29', hatBand: '#d8ae65', hatFeather: '#f2e4c9'
};
// Chapeau du maire sur la tête : base du bord à 1,12 u (tête de l'aventurier : 1,22 u cheveux compris).
const HAT_ON_HEAD = 1.12;
// Pont de la mare (« Le pont qui grince ») : la cible est son pied sud ; l'ouvrage (3,66 u) part vers le
// nord au-dessus de l'eau. Planche desserrée : soulevée tant que CE joueur n'a pas resserré les fixations.
const BRIDGE_CENTER_DZ = -1.72;
const PLANK_LOOSE = { rx: 0.55, dy: 0.07 };

export function createRenderer3D(canvas, { onContextLost } = {}) {
  // Lève une exception si WebGL2 est indisponible : mount.js bascule alors en 2D.
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'low-power' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, MAX_DPR));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(palette.background);
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 200);
  const materials = new Map();
  const mat = color => {
    if (!materials.has(color)) materials.set(color, new THREE.MeshStandardMaterial({ color, roughness: 0.9, metalness: 0 }));
    return materials.get(color);
  };
  const mesh = (geometry, color, { x = 0, y = 0, z = 0, cast = true, receive = true } = {}) => {
    const m = new THREE.Mesh(geometry, mat(color));
    m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = receive;
    return m;
  };

  // Lumières simples : ciel/sol + soleil chaud avec ombres douces, matériaux mats.
  scene.add(new THREE.HemisphereLight('#fff4dc', '#3b5a3a', 1.8));
  const sun = new THREE.DirectionalLight('#ffe2b0', 2.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  // Cadre d'ombre resserré autour du joueur (la vue montre ~11 cases) : la passe d'ombre écarte les
  // tranches de décor lointaines (mesuré : docs/environnement-da-v2.md).
  Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 40 });
  sun.shadow.bias = -0.0005;
  sun.shadow.camera.updateProjectionMatrix();
  scene.add(sun, sun.target);

  let size = 0, bounds = null, actors = null, residents = [], frame = null, lastRenderMs = 0, renders = 0, lost = false;
  let view = null, crates = [];               // décalages du cadrage (repère caméra) ; caisses à remplacer par le GLB
  const places = new Map();                  // cibles de quête (docs/18), créées à la première frame qui les décrit
  let variantOf = null;                      // fabrique de variantes du modèle aventurier, une fois chargé
  const figurines = new Map();               // id -> scène GLB de la figurine chargée
  const figurineState = Object.fromEntries(Object.keys(FIGURINES).map(id => [id, 'pending']));
  let hatModel = null, hatState = 'pending';  // PR_MayorHat.glb, chargé à part : son absence ne touche pas les personnages
  const hats = [];                           // supports de chapeau (arbre, maire) : contenu primitif ou GLB
  let bridgeModel = null, bridgeState = 'pending';   // PR_Bridge.glb, chargé à part, comme le chapeau
  const bridges = [];                        // ponts posés (primitives tant que le GLB n'est pas là)
  let crateModel = null;                     // PR_Crate.glb une fois chargé (réutilisé par le dépôt de bois)
  // Kits de décor (village-decor.js) : chaque famille se charge à part ; tant qu'elle manque, les
  // primitives provisoires des cases qu'elle habille restent affichées (repli identique à main).
  const decorState = Object.fromEntries(Object.keys(DECOR_KITS).map(k => [k, 'pending']));
  const kitNodes = new Map();                // famille -> Map(nom de nœud -> maillage du GLB)
  const tileProps = new Map();               // "x,y" -> primitive provisoire de la case
  const fallback = { trees: [], hall: [], atelier: null, ground: [] };   // primitives retirées quand le kit arrive
  let decorMeshes = 0;
  let worldInfo = null;                      // dernière description du monde (couverture basse)

  function label(text) {
    const c = document.createElement('canvas');
    const ctx = c.getContext('2d');
    const font = '600 40px system-ui, sans-serif';
    ctx.font = font;
    const w = Math.ceil(ctx.measureText(text).width) + 32;
    c.width = w; c.height = 60;
    ctx.font = font; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(23,35,43,0.72)'; ctx.fillRect(0, 4, w, 52);
    ctx.fillStyle = '#f7e4b8'; ctx.fillText(text, w / 2, 31);
    const texture = new THREE.CanvasTexture(c);
    texture.colorSpace = THREE.SRGBColorSpace;
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthTest: false, transparent: true }));
    sprite.renderOrder = 10;
    sprite.scale.set(w / 60 * 0.42, 0.42, 1);
    sprite.userData.text = text;
    return sprite;
  }

  function character(color, { hat = false } = {}) {
    const g = new THREE.Group();
    g.scale.setScalar(1.25);
    const body = new THREE.Group();          // primitives provisoires, remplacées par le modèle chargé
    body.add(mesh(new THREE.CylinderGeometry(0.2, 0.26, 0.62, 12), color, { y: 0.31 }));
    body.add(mesh(new THREE.SphereGeometry(0.17, 16, 12), palette.skin, { y: 0.8 }));
    if (hat) body.add(mesh(new THREE.ConeGeometry(0.2, 0.32, 12), palette.npcHat, { y: 1.06 }));
    body.rotation.y = FACE_CAMERA;
    g.add(body);
    scene.add(g);
    return { group: g, body, label: null };
  }

  // Remplace les primitives d'un personnage par un modèle (échelle 1 : le groupe parent est à 1,25).
  function swapBody(actor, model) {
    const old = actor.body;
    model.scale.setScalar(1 / 1.25);
    model.rotation.y = old.rotation.y;
    actor.group.remove(old);
    old.traverse(o => o.geometry?.dispose());
    actor.group.add(model);
    actor.body = model;
  }

  function prepare(root) {
    root.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    return root;
  }

  // Copie de la palette avec quelques cases repeintes (même échantillonnage « nearest »).
  function recolored(texture, swatches) {
    const img = texture.image;
    const c = document.createElement('canvas');
    c.width = img.width; c.height = img.height;
    const ctx = c.getContext('2d');
    ctx.drawImage(img, 0, 0);
    const cell = img.width / 4;               // palette 4 x 4 cases, case 0 en haut à gauche
    for (const [i, color] of Object.entries(swatches)) {
      ctx.fillStyle = color;
      ctx.fillRect((i % 4) * cell, Math.floor(i / 4) * cell, cell, cell);
    }
    const t = new THREE.CanvasTexture(c);
    for (const k of ['colorSpace', 'flipY', 'magFilter', 'minFilter', 'wrapS', 'wrapT', 'generateMipmaps']) t[k] = texture[k];
    return t;
  }

  // Copie de la figurine chargée pour un personnage, sinon null (on garde alors le corps actuel).
  function figurineOf(id) {
    const model = figurines.get(id);
    return model ? prepare(model.clone(true)) : null;
  }
  // Chaque figurine est indépendante : un GLB manquant ne touche ni les autres ni l'aventurier.
  function loadFigurines(loader) {
    return Promise.all(Object.entries(FIGURINES).map(async ([id, url]) => {
      try {
        const gltf = await loader.loadAsync(url);
        if (destroyed || lost) return;
        figurines.set(id, gltf.scene);
        figurineState[id] = 'loaded';
        const actor = id === GUILDMASTER_FIGURINE ? actors?.npc : places.get(id) || residents.find(r => r.id === id);
        if (actor) swapBody(actor, figurineOf(id));
      } catch (error) {
        figurineState[id] = 'failed';
        console.warn(`Figurine ${id} indisponible, variante de l'aventurier conservée :`, error?.message || error);
      }
    }));
  }

  let models = 'pending', destroyed = false;
  async function loadModels() {
    const loader = new GLTFLoader();
    const pendingFigurines = loadFigurines(loader);
    try {
      const [adventurer, crate] = await Promise.all([loader.loadAsync(MODELS.adventurer), loader.loadAsync(MODELS.crate)]);
      if (destroyed || lost) return;
      // Variantes du même modèle : seule la palette change (pas de modèle unique par personnage).
      const variant = swatches => {
        const v = prepare(adventurer.scene.clone(true));
        v.traverse(o => {
          if (o.isMesh && o.material.map) {
            o.material = o.material.clone();
            o.material.map = recolored(o.material.map, swatches);
          }
        });
        return v;
      };
      variantOf = variant;
      swapBody(actors.player, prepare(adventurer.scene));
      // Une figurine déjà posée (GLB arrivé avant l'aventurier) est conservée telle quelle.
      for (const [id, a] of places) if (a.kind === 'npc' && !figurines.has(id)) swapBody(a, variant(tuniqueSwatches(id)));
      if (!figurines.has(GUILDMASTER_FIGURINE)) swapBody(actors.npc, variant(MASTER_SWATCHES));
      for (const r of residents) if (!figurines.has(r.id)) swapBody(r, variant({ 4: r.tunic[0], 5: r.tunic[1], 6: r.tunic[2] }));
      // Caisses de décor devant la guilde, hors des cases jouables (aucune collision).
      for (const [x, y, z, r] of [[1.95, 0, -1.3, 0.35], [6.05, 0, -1.35, -0.2], [6.1, 0.56, -1.38, 0.25]]) {
        const c = prepare(crate.scene.clone(true));
        c.position.set(x, y, z); c.rotation.y = r;
        scene.add(c);
      }
      crateModel = crate.scene;
      // Caisses de la carte (atelier, dépôt) : le modèle validé remplace la primitive provisoire.
      for (const old of crates) {
        const c = prepare(crate.scene.clone(true));
        c.position.copy(old.position); c.rotation.y = old.rotation.y; c.scale.copy(old.scale);
        const parent = old.parent || scene;
        parent.remove(old); old.geometry.dispose(); parent.add(c);
        if (old.userData.tile && tileProps.get(old.userData.tile) === old) tileProps.set(old.userData.tile, c);
      }
      models = 'loaded';
    } catch (error) {
      models = 'failed';
      console.warn('Modèles 3D indisponibles, primitives conservées :', error?.message || error);
    }
    draw();
    await pendingFigurines;
    if (destroyed || lost) return;
    draw();
    try {
      const hat = await loader.loadAsync(MODELS.hat);
      if (destroyed || lost) return;
      hatModel = prepare(hat.scene);
      for (const h of hats) fillHat(h);
      hatState = 'loaded';
    } catch (error) {
      hatState = 'failed';
      console.warn('Chapeau 3D indisponible, primitive conservée :', error?.message || error);
    }
    try {
      const bridge = await loader.loadAsync(MODELS.bridge);
      if (destroyed || lost) return;
      bridgeModel = prepare(bridge.scene);
      for (const b of bridges) fillBridge(b);
      bridgeState = 'loaded';
    } catch (error) {
      bridgeState = 'failed';
      console.warn('Pont 3D indisponible, primitives conservées :', error?.message || error);
    }
    draw();
  }

  // Pont : modèle validé (pipeline Blender) s'il est chargé, sinon primitives de même gabarit
  // (tablier 0,72 × 3,6 u, main courante à 0,4 u au-dessus des planches). La planche desserrée est
  // un objet à part dans les deux cas (« PR_Bridge_Plank » dans le GLB).
  function bridgePrimitive() {
    const g = new THREE.Group();
    for (const z of [-1.71, 1.71]) g.add(mesh(box(0.82, 0.07, 0.3), palette.stoneLight, { y: 0.035, z }));
    for (const x of [-0.24, 0.24]) g.add(mesh(box(0.08, 0.08, 3.6), palette.timber, { x, y: 0.2 }));
    for (const z of [-1.2, -0.55, 0.55, 1.2]) g.add(mesh(box(0.68, 0.045, 0.5), palette.crate, { y: 0.28, z }));
    for (const x of [-0.325, 0.325]) {
      for (const z of [-1.68, -0.84, 0, 0.84, 1.68]) g.add(mesh(box(0.07, 0.5, 0.07), palette.timber, { x, y: 0.45, z }));
      g.add(mesh(box(0.065, 0.055, 3.5), palette.npc, { x, y: 0.7 }));
    }
    const plank = mesh(box(0.68, 0.045, 0.24), palette.gold, { y: 0.3 });
    plank.name = 'PR_Bridge_Plank';
    g.add(plank);
    return g;
  }
  function fillBridge(b) {
    b.holder.clear();
    b.holder.add(bridgeModel ? bridgeModel.clone(true) : bridgePrimitive());
    b.plank = b.holder.getObjectByName('PR_Bridge_Plank');
    b.plankRest = { rx: b.plank.rotation.x, y: b.plank.position.y };
    setPlank(b);
  }
  function setPlank(b) {
    b.plank.rotation.x = b.plankRest.rx + (b.loose ? PLANK_LOOSE.rx : 0);
    b.plank.position.y = b.plankRest.y + (b.loose ? PLANK_LOOSE.dy : 0);
  }
  function questBridge() {
    const g = new THREE.Group();
    const holder = new THREE.Group();
    holder.position.z = BRIDGE_CENTER_DZ;
    g.add(holder);
    scene.add(g);
    const b = { holder, loose: true };
    fillBridge(b); bridges.push(b);
    return { group: g, body: holder, label: null, bridge: b };
  }
  // Dépôt de bois : pile de planches en primitives et caisse de fixations (PR_Crate réutilisé, réduit).
  function woodpile() {
    const g = new THREE.Group();
    const body = new THREE.Group();
    for (let layer = 0; layer < 3; layer++) for (let i = 0; i < 3 - layer; i++)
      body.add(mesh(box(0.2, 0.09, 0.78), layer % 2 ? palette.crate : palette.timber, { x: -0.22 + i * 0.21 + layer * 0.1, y: 0.045 + layer * 0.09, z: 0.05 }));
    g.add(body);
    scene.add(g);
    const crate = crateModel ? prepare(crateModel.clone(true)) : mesh(box(0.62, 0.56, 0.62), palette.crate, { y: 0.28 });
    crate.scale.setScalar(0.55); crate.position.set(0.24, 0, -0.18); crate.rotation.y = 0.3;
    body.add(crate);   // dans le corps : remplacé avec lui par le dépôt du kit
    // Primitive : remplacée par le GLB s'il arrive plus tard (même mécanisme que les caisses de la carte).
    if (!crateModel) crates.push(crate);
    return { group: g, body, label: null };
  }

  // Chapeau du maire : modèle validé (pipeline Blender) s'il est chargé, sinon primitives de même
  // gabarit (bord Ø 0,5 u, hauteur 0,26 u, origine au centre du bord). Unités monde.
  function hatPrimitive() {
    const g = new THREE.Group();
    g.add(mesh(new THREE.CylinderGeometry(0.25, 0.25, 0.03, 16), palette.hatBrim, { y: 0.015 }));
    g.add(mesh(new THREE.CylinderGeometry(0.14, 0.16, 0.17, 14), palette.hatFelt, { y: 0.115 }));
    g.add(mesh(new THREE.CylinderGeometry(0.163, 0.163, 0.04, 14), palette.hatBand, { y: 0.06 }));
    const feather = mesh(new THREE.ConeGeometry(0.035, 0.24, 6), palette.hatFeather, { x: 0.12, y: 0.17, z: -0.05 });
    feather.rotation.z = -0.5;
    g.add(feather);
    return g;
  }
  function fillHat(holder) {
    holder.clear();
    holder.add(hatModel ? hatModel.clone(true) : hatPrimitive());
  }
  function hatHolder(parent, { x = 0, y = 0, z = 0, scale = 1, tilt = 0 } = {}) {
    const h = new THREE.Group();
    h.position.set(x, y, z); h.scale.setScalar(scale); h.rotation.z = tilt;
    fillHat(h);
    parent.add(h); hats.push(h);
    return h;
  }
  // Arbre de la quête : même silhouette que les arbres du décor, chapeau sur une branche basse.
  function questTree() {
    const g = new THREE.Group();
    const body = new THREE.Group();
    body.add(mesh(new THREE.CylinderGeometry(0.1, 0.14, 0.5, 8), palette.trunk, { y: 0.25 }));
    body.add(mesh(new THREE.ConeGeometry(0.5, 1.05, 8), palette.leaves, { y: 1.0 }));
    const branch = mesh(new THREE.CylinderGeometry(0.03, 0.04, 0.42, 6), palette.trunk, { x: 0.22, y: 0.62, z: 0.22 });
    branch.rotation.set(0.9, 0, -0.9);
    body.add(branch);
    g.add(body);
    scene.add(g);
    const a = { group: g, body, label: null };
    // Accroché côté caméra (+X/+Z), dépassant du feuillage à mi-hauteur : lisible en vue isométrique.
    a.hat = hatHolder(g, { x: 0.26, y: 0.86, z: 0.26, tilt: -0.3 });
    return a;
  }

  // ---------------------------------------------------------------------------------- kits de décor
  // Corps des cibles de quête habillées par un kit : arbre au chapeau (le support du chapeau reste
  // celui du groupe), dépôt de bois. Rendu seulement : positions, états et étiquettes inchangés.
  const KIT_BODIES = { tree: ['arbres', 'arbre_chapeau'], woodpile: ['equipements', 'depot_bois'] };
  function kitBody(a) {
    const [kit, node] = KIT_BODIES[a.kind] || [];
    const src = kit && kitNodes.get(kit)?.get(node);
    if (!src || a.body.userData.kit) return;
    const m = new THREE.Mesh(src.geometry, src.material);
    m.castShadow = m.receiveShadow = true; m.userData.kit = kit;
    a.group.remove(a.body);
    a.body.traverse(o => { if (o.geometry && !o.userData.shared) o.geometry.dispose(); });
    a.group.add(m); a.body = m;
  }
  function removeFallback(o) {
    if (!o) return;
    o.parent?.remove(o);
    o.traverse(c => { if (c.geometry && !c.userData.shared) c.geometry.dispose(); });
  }
  // Une famille = un GLB. Les objets posés sont fusionnés par tranche de carte (un appel de dessin par
  // tranche et par famille, ombres comprises), puis les primitives qu'ils remplacent sont retirées.
  async function loadKit(loader, kit, url) {
    try {
      const gltf = await loader.loadAsync(url);
      if (destroyed || lost) return;
      gltf.scene.updateMatrixWorld(true);
      const nodes = new Map();
      gltf.scene.traverse(o => { if (o.isMesh) { o.geometry.applyMatrix4(o.matrixWorld); o.geometry.userData.shared = true; nodes.set(o.name, o); } });
      kitNodes.set(kit, nodes);
      if (kit === 'sol') { paintedGround(nodes); decorState[kit] = 'loaded'; return; }
      const chunks = new Map(), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
      let material = null;
      for (const p of decorPlacements(worldInfo, size)) {
        if (p.kit !== kit) continue;
        const src = nodes.get(p.node);
        if (!src) continue;                        // objet absent du GLB : la primitive reste
        material ||= src.material;
        m4.compose(new THREE.Vector3(p.x, 0, p.z), q.setFromAxisAngle(up, p.r), new THREE.Vector3(p.s, p.s, p.s));
        // La couverture basse (herbes, fleurs) ne projette pas d'ombre : tranche à part, sans passe d'ombre.
        const key = Math.floor((p.x + RIM) / CHUNK) + ',' + Math.floor((p.z + RIM) / CHUNK) + (p.cover ? ',bas' : '');
        if (!chunks.has(key)) chunks.set(key, []);
        chunks.get(key).push(src.geometry.clone().applyMatrix4(m4));
        if (p.tile) removeFallback(tileProps.get(p.x + ',' + p.z)), tileProps.delete(p.x + ',' + p.z);
        if (p.building === 'hall') { fallback.hall.splice(0).forEach(removeFallback); raiseSign('hall', src); }
        if (p.building === 'atelier') { removeFallback(fallback.atelier); fallback.atelier = null; }
      }
      if (kit === 'arbres') fallback.trees.splice(0).forEach(removeFallback);
      for (const [key, parts] of chunks) {
        const merged = mergeGeometries(parts, false);
        parts.forEach(g => g.dispose());
        if (!merged) continue;
        const m = new THREE.Mesh(merged, material);
        m.castShadow = !key.endsWith(',bas'); m.receiveShadow = true;
        m.userData.decor = kit;
        scene.add(m); decorMeshes++;
      }
      for (const a of places.values()) kitBody(a);
      decorState[kit] = 'loaded';
    } catch (error) {
      decorState[kit] = 'failed';
      console.warn(`Décor « ${kit} » indisponible, primitives conservées :`, error?.message || error);
    }
  }
  // Sol peint (KIT_Sol) : cases instanciées, une variante sur deux en damier comme avant, quart de tour
  // déterministe par case pour casser la répétition. Dessus des cases à y = 0 (cases épaisses de 0,2).
  function paintedGround(nodes) {
    const all = tilesOf(Object.keys(TILES).join('')).filter(t => t.x < size && t.y < size);
    const groups = { herbe_a: [], herbe_b: [], chemin_a: [], chemin_b: [], eau: [] };
    for (const t of all) {
      const odd = (t.x * 7 + t.y * 13) % 2;
      const k = t.c === 'W' ? 'eau' : t.c === '=' ? (odd ? 'chemin_b' : 'chemin_a') : ((t.x + t.y) % 2 ? 'herbe_b' : 'herbe_a');
      groups[k].push(t);
    }
    const dy = { herbe_a: -0.21, herbe_b: -0.21, chemin_a: -0.215, chemin_b: -0.215, eau: -0.2 };
    if (Object.keys(groups).some(k => !nodes.get(k))) return;            // kit incomplet : sol actuel conservé
    const o = new THREE.Object3D();
    for (const [k, tiles] of Object.entries(groups)) {
      if (!tiles.length) continue;
      const src = nodes.get(k);
      const m = new THREE.InstancedMesh(src.geometry, src.material, tiles.length);
      tiles.forEach((t, i) => {
        o.position.set(t.x, dy[k], t.y); o.rotation.set(0, ((t.x * 3 + t.y * 5) % 4) * Math.PI / 2, 0); o.updateMatrix(); m.setMatrixAt(i, o.matrix);
      });
      m.receiveShadow = true; m.castShadow = false; m.userData.decor = 'sol';
      m.computeBoundingSphere();
      scene.add(m); decorMeshes++;
    }
    fallback.ground.splice(0).forEach(removeFallback);
  }
  // Enseigne du hall : au-dessus du toit du modèle chargé.
  function raiseSign(building, src) {
    src.geometry.computeBoundingBox();
    scene.traverse(o => { if (o.isSprite && o.userData.building === building) o.position.y = src.geometry.boundingBox.max.y + 0.45; });
  }
  async function loadDecor() {
    const loader = new GLTFLoader();
    await Promise.all(Object.entries(DECOR_KITS).map(([kit, url]) => loadKit(loader, kit, url)));
    draw();
  }
  // Mémoire des textures résidentes (estimation : RGBA 8 bits + mipmaps), pour les mesures.
  function textureMiB() {
    const seen = new Set();
    let bytes = 0;
    scene.traverse(o => {
      const t = o.material?.map;
      if (!t || seen.has(t) || !t.image) return;
      seen.add(t);
      bytes += (t.image.width || 0) * (t.image.height || 0) * 4 * (t.generateMipmaps === false ? 1 : 4 / 3);
    });
    return +(bytes / 1048576).toFixed(1);
  }

  // Maire (PNJ secondaire, « variante de modèle ») : cheveux bruns, pour ne pas ressembler au joueur.
  const PLACE_HAIR = { maire: { 2: '#5A4636', 3: '#3E3026' } };
  const tuniqueSwatches = id => { const t = PLACE_TUNICS[id] || ['#8a6a4a', '#6e5438', '#523e29']; return { ...PLACE_HAIR[id], 4: t[0], 5: t[1], 6: t[2] }; };

  // Golem provisoire en primitives (aucun asset externe) : penché et œil rouge tant qu'il est en
  // panne, droit et œil vert une fois réparé — état du joueur courant uniquement.
  function golem() {
    const g = new THREE.Group();
    const body = new THREE.Group();
    body.add(mesh(new THREE.BoxGeometry(0.62, 0.7, 0.44), palette.stone, { y: 0.55 }));
    body.add(mesh(new THREE.BoxGeometry(0.4, 0.32, 0.36), palette.stoneLight, { y: 1.08 }));
    for (const side of [-1, 1]) {
      body.add(mesh(new THREE.BoxGeometry(0.16, 0.56, 0.18), palette.stoneLight, { x: side * 0.42, y: 0.5 }));
      body.add(mesh(new THREE.BoxGeometry(0.2, 0.22, 0.24), palette.stone, { x: side * 0.17, y: 0.11 }));
    }
    const eye = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.07, 0.05),
      new THREE.MeshStandardMaterial({ color: palette.eyeBroken, emissive: palette.eyeBroken, emissiveIntensity: 1.2 }));
    eye.position.set(0, 1.11, 0.19);
    body.add(eye);
    body.rotation.y = FACE_CAMERA;
    g.add(body);
    scene.add(g);
    return { group: g, body, eye, label: null };
  }
  function placeActor(p) {
    const build = { golem, tree: questTree, bridge: questBridge, woodpile }[p.kind];
    const a = build ? build() : character(PLACE_TUNICS[p.id]?.[0] || palette.npc);
    a.kind = p.kind;
    // Maire : chapeau sur la tête, montré seulement quand CE joueur le lui a rendu (frame.done).
    if (p.id === 'maire') a.hat = hatHolder(a.group, { y: HAT_ON_HEAD / 1.25, scale: 1 / 1.25 });
    // Repère au sol (anneau) : ne flotte pas devant les habitants situés derrière la cible.
    const marker = new THREE.Mesh(new THREE.RingGeometry(0.36, 0.47, 32).rotateX(-Math.PI / 2),
      new THREE.MeshStandardMaterial({ color: palette.marker, emissive: palette.marker, emissiveIntensity: 0.7, side: THREE.DoubleSide }));
    marker.position.y = 0.04;
    marker.scale.setScalar(build ? 1 : 1 / 1.25);   // le groupe personnage est à l'échelle 1,25
    marker.visible = false;
    a.group.add(marker);
    a.marker = marker;
    const at = toScene(p.x, p.y);
    a.group.position.set(at.x, 0, at.z);
    if (p.kind === 'npc') { const body = figurineOf(p.id) || variantOf?.(tuniqueSwatches(p.id)); if (body) swapBody(a, body); }
    places.set(p.id, a);
    kitBody(a);
    return a;
  }
  function updatePlace(p) {
    const a = places.get(p.id) || placeActor(p);
    a.marker.visible = p.marker;
    if (a.kind === 'golem') {
      const color = p.repaired ? palette.eyeRepaired : palette.eyeBroken;
      a.eye.material.color.set(color); a.eye.material.emissive.set(color);
      a.body.rotation.z = p.repaired ? 0 : 0.22;
      a.repaired = p.repaired;
    }
    // Chapeau : dans l'arbre tant que ce joueur ne l'a pas décroché ; sur la tête du maire une fois rendu.
    if (a.hat) { a.done = p.done === true; a.hat.visible = p.kind === 'tree' ? !a.done : a.done; }
    // Pont : planche soulevée (grince) tant que ce joueur n'a pas resserré les fixations.
    if (a.bridge) { a.done = p.done === true; a.bridge.loose = !a.done; setPlank(a.bridge); }
    const text = p.repaired ? p.label + ' (réparé)' : p.kind === 'tree' && !p.done ? p.label + ' (chapeau)'
      : p.kind === 'bridge' && !p.done ? p.label + ' (grince)' : p.label;
    setLabel(a, (p.marker ? '! ' : '') + text, { golem: 1.75, tree: 1.85, bridge: 1.2, woodpile: 1.2 }[a.kind] || 2.05);
  }

  function setLabel(actor, text, height) {
    if (actor.label?.userData.text === text) return;
    if (actor.label) { actor.group.remove(actor.label); actor.label.material.map.dispose(); actor.label.material.dispose(); }
    actor.label = label(text);
    actor.label.position.y = height;
    actor.group.add(actor.label);
  }

  // Plusieurs exemplaires d'une même primitive en un seul appel de dessin (tuiles, arbres, eau).
  function instanced(geometry, color, positions, { cast = false, rotate = false } = {}) {
    if (!positions.length) return null;
    const m = new THREE.InstancedMesh(geometry, mat(color), positions.length);
    const o = new THREE.Object3D();
    positions.forEach(([x, y, z], i) => {
      o.position.set(x, y, z); o.rotation.y = rotate ? (i * 1.7) % Math.PI : 0; o.updateMatrix(); m.setMatrixAt(i, o.matrix);
    });
    m.castShadow = cast; m.receiveShadow = true;
    m.computeBoundingSphere();
    scene.add(m);
    return m;
  }
  const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
  function prop(c, x, z) {
    const g = new THREE.Group();
    g.position.set(x, 0, z);
    const add = (geometry, color, at) => { const m = mesh(geometry, color, at); g.add(m); return m; };
    switch (c) {
      case 'k':   // enclume de l'atelier
        add(box(0.34, 0.3, 0.3), palette.timber, { y: 0.15 });
        add(box(0.56, 0.16, 0.26), palette.iron, { y: 0.38 });
        add(new THREE.ConeGeometry(0.1, 0.22, 6).rotateZ(-Math.PI / 2), palette.iron, { x: 0.36, y: 0.39 });
        break;
      case 'x': {   // caisse (primitive provisoire, remplacée par le GLB s'il charge)
        const m = mesh(box(0.62, 0.56, 0.62), palette.crate, { x, y: 0.28, z });
        m.rotation.y = (x * 7 + z * 3) % 1;
        m.userData.tile = x + ',' + z;
        scene.add(m); crates.push(m); tileProps.set(m.userData.tile, m);
        return;
      }
      case 'f': {   // forge à automates de Jean-Michel : foyer rougeoyant et roue dentée
        add(box(0.7, 0.55, 0.6), palette.stone, { y: 0.27 });
        const fire = add(box(0.42, 0.06, 0.36), palette.ember, { y: 0.57 });
        fire.material = new THREE.MeshStandardMaterial({ color: palette.ember, emissive: palette.ember, emissiveIntensity: 1.1 });
        add(new THREE.CylinderGeometry(0.06, 0.08, 0.9, 8), palette.stoneLight, { x: -0.22, y: 1.0, z: -0.18 });
        add(new THREE.CylinderGeometry(0.16, 0.16, 0.05, 10).rotateX(Math.PI / 2), palette.gold, { x: 0.12, y: 0.82, z: 0.2 });
        break;
      }
      case 'p':   // tableau de réception du dépôt et gros bouton rouge de Borborygme
        for (const s of [-1, 1]) add(box(0.07, 1.0, 0.07), palette.timber, { x: s * 0.3, y: 0.5 });
        add(box(0.7, 0.5, 0.05), palette.wall, { y: 0.78, z: 0.03 });
        add(box(0.16, 0.12, 0.02), palette.roof, { x: -0.14, y: 0.84, z: 0.07 });
        add(box(0.16, 0.12, 0.02), palette.awningB, { x: 0.14, y: 0.72, z: 0.07 });
        add(new THREE.CylinderGeometry(0.1, 0.12, 0.08, 12), '#d33a2c', { x: 0.36, y: 0.04, z: 0.3 });
        break;
      case 'P':   // poteau indicateur (Archibald) : flèches vers les lieux du village
        add(box(0.09, 1.3, 0.09), palette.timber, { y: 0.65 });
        add(box(0.62, 0.13, 0.04), palette.wall, { x: 0.18, y: 1.12 }).rotation.y = 0.5;
        add(box(0.62, 0.13, 0.04), palette.wall, { x: -0.15, y: 0.9 }).rotation.y = -0.7;
        break;
      case 'w':   // puits
        add(new THREE.CylinderGeometry(0.38, 0.4, 0.42, 14, 1, true), palette.stoneLight, { y: 0.21 });
        add(new THREE.CylinderGeometry(0.33, 0.33, 0.04, 14), palette.water, { y: 0.3 });
        for (const s of [-1, 1]) add(box(0.07, 0.9, 0.07), palette.timber, { x: s * 0.36, y: 0.6 });
        add(new THREE.ConeGeometry(0.55, 0.32, 4).rotateY(Math.PI / 4), palette.roof, { y: 1.18 });
        break;
      case 'o': {   // table de cartes et boule de cristal (Léon)
        add(box(0.7, 0.06, 0.5), palette.timber, { y: 0.5 });
        for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) add(box(0.06, 0.5, 0.06), palette.timber, { x: a * 0.28, y: 0.25, z: b * 0.18 });
        add(box(0.42, 0.01, 0.3), palette.awningB, { x: -0.08, y: 0.535 });
        const ball = add(new THREE.SphereGeometry(0.12, 14, 10), palette.crystal, { x: 0.22, y: 0.65 });
        ball.material = new THREE.MeshStandardMaterial({ color: palette.crystal, emissive: '#5b6fd0', emissiveIntensity: 0.6, roughness: 0.2 });
        break;
      }
      case 'l':   // cloche des cérémonies (Clovis)
        add(box(0.09, 1.25, 0.09), palette.timber, { x: -0.2, y: 0.62 });
        add(box(0.5, 0.07, 0.07), palette.timber, { y: 1.22 });
        add(new THREE.CylinderGeometry(0.08, 0.17, 0.24, 12), palette.gold, { x: 0.1, y: 1.05 });
        break;
      case 'b':   // banc d'entretien (Alice)
        add(box(0.8, 0.06, 0.3), palette.timber, { y: 0.34 });
        for (const s of [-1, 1]) add(box(0.06, 0.32, 0.26), palette.trunk, { x: s * 0.32, y: 0.16 });
        break;
      case 'm':   // étal du marché : comptoir et auvent rayé
        add(box(0.84, 0.5, 0.46), palette.timber, { y: 0.25, z: 0.12 });
        for (const s of [-1, 1]) add(box(0.06, 1.2, 0.06), palette.trunk, { x: s * 0.38, y: 0.6, z: -0.16 });
        for (let i = 0; i < 4; i++) add(box(0.22, 0.05, 0.6), i % 2 ? palette.awningB : palette.awningA, { x: -0.33 + i * 0.22, y: 1.18, z: 0.02 }).rotation.x = 0.25;
        add(box(0.2, 0.12, 0.16), palette.gold, { x: -0.2, y: 0.56, z: 0.12 });
        break;
      case 's':   // table d'essais de Merlinda : grimoire et grenouille témoin
        add(box(0.66, 0.06, 0.46), palette.timber, { y: 0.48 });
        for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) add(box(0.06, 0.48, 0.06), palette.timber, { x: a * 0.27, y: 0.24, z: b * 0.17 });
        add(box(0.26, 0.07, 0.2), '#6b4f8f', { x: -0.12, y: 0.55 });
        add(box(0.12, 0.08, 0.1), palette.frog, { x: 0.18, y: 0.55, z: 0.06 });
        break;
      case 'g':   // pilier de la porte sud, fanion de la guilde
        add(box(0.5, 1.5, 0.5), palette.stone, { y: 0.75 });
        add(box(0.58, 0.12, 0.58), palette.stoneLight, { y: 1.52 });
        add(box(0.3, 0.5, 0.03), palette.banner, { y: 1.0, z: 0.27 });
        break;
      case 'F':   // palissade
        for (const dx of [-0.3, 0, 0.3]) add(box(0.14, 0.9 + Math.abs(dx) * 0.2, 0.14), palette.timber, { x: dx, y: 0.45 });
        add(box(0.98, 0.08, 0.06), palette.trunk, { y: 0.6, z: 0.08 });
        break;
      default: return;
    }
    scene.add(g);
    tileProps.set(x + ',' + z, g);
  }
  // Atelier de maintenance (nouveau bâtiment) : façade au sud, roue dentée en enseigne au-dessus de
  // la porte, cheminée qui fume, étiquette lisible. Aucun intérieur : son emprise est solide.
  function workshop(b) {
    const { x, y, w, h } = b.footprint;
    const g = new THREE.Group();
    g.position.set(x + (w - 1) / 2, 0, y + (h - 1) / 2);
    const W = w - 0.15, D = h - 0.15;
    g.add(mesh(box(W, 1.45, D), palette.plaster, { y: 0.72 }));
    g.add(mesh(box(W + 0.08, 0.3, D + 0.08), palette.stone, { y: 0.15 }));
    g.add(mesh(box(W + 0.1, 0.12, D + 0.1), palette.timber, { y: 1.45 }));
    for (const s of [-1, 1]) g.add(mesh(box(0.12, 1.45, 0.12), palette.timber, { x: s * W / 2, y: 0.72, z: D / 2 }));
    const gable = new THREE.Shape([new THREE.Vector2(-D / 2 - 0.15, 0), new THREE.Vector2(D / 2 + 0.15, 0), new THREE.Vector2(0, 0.95)]);
    const roof = new THREE.ExtrudeGeometry(gable, { depth: W + 0.3, bevelEnabled: false }).translate(0, 0, -(W + 0.3) / 2).rotateY(Math.PI / 2);
    g.add(mesh(roof, '#5a5f66', { y: 1.5 }));
    g.add(mesh(box(0.34, 0.9, 0.34), palette.stone, { x: W / 2 - 0.5, y: 2.2, z: -0.3 }));
    g.add(mesh(box(0.4, 0.1, 0.4), palette.iron, { x: W / 2 - 0.5, y: 2.68, z: -0.3 }));
    const front = D / 2 + 0.03, doorX = b.door.x - g.position.x;
    g.add(mesh(box(0.9, 1.05, 0.06), palette.door, { x: doorX, y: 0.55, z: front }));
    g.add(mesh(box(1.0, 0.1, 0.08), palette.timber, { x: doorX, y: 1.1, z: front + 0.01 }));
    for (const s of [-1, 1]) g.add(mesh(box(0.42, 0.34, 0.05), '#f5cf79', { x: doorX + s * 0.95, y: 0.9, z: front }));
    // Enseigne : roue dentée dorée suspendue à une potence, lisible depuis la grand-rue.
    g.add(mesh(box(0.06, 0.06, 0.6), palette.iron, { x: doorX, y: 1.7, z: front + 0.27 }));
    const gear = new THREE.Group();
    gear.add(mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.07, 16).rotateX(Math.PI / 2), palette.gold));
    gear.add(mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.09, 10).rotateX(Math.PI / 2), palette.iron));
    for (let i = 0; i < 8; i++) {
      const t = mesh(box(0.12, 0.13, 0.07), palette.gold, { x: Math.cos(i * Math.PI / 4) * 0.34, y: Math.sin(i * Math.PI / 4) * 0.34 });
      t.rotation.z = i * Math.PI / 4; gear.add(t);
    }
    gear.position.set(doorX, 1.32, front + 0.52);
    g.add(gear);
    scene.add(g);
    const sign = label(b.name);
    sign.position.set(g.position.x, 3.25, g.position.z);
    scene.add(sign);
    fallback.atelier = g;
    return g;
  }

  function buildWorld(n) {
    size = n;
    // Socle sous la carte : visible entre les cases, il matérialise la grille de déplacement.
    scene.add(mesh(new THREE.BoxGeometry(n + 0.4, 0.5, n + 0.4), palette.soil, { x: (n - 1) / 2, y: -0.37, z: (n - 1) / 2, cast: false }));
    // Lisière hors carte au nord et à l'ouest (pré sans grille, un peu plus bas que les cases) : elle porte
    // le hall, les maisons et le décor de fond. Derrière la zone jouable vue de la caméra : rien n'est masqué.
    const rimTop = -0.03;
    scene.add(mesh(new THREE.BoxGeometry(n + RIM + 0.2, 0.5, RIM), palette.rim, { x: (n - RIM) / 2 - 0.4, y: rimTop - 0.25, z: -0.5 - RIM / 2, cast: false }));
    scene.add(mesh(new THREE.BoxGeometry(RIM, 0.5, n + 0.2), palette.rim, { x: -0.5 - RIM / 2, y: rimTop - 0.25, z: (n - 1) / 2 - 0.1, cast: false }));
    // Le décor est lu dans la carte du village ; une carte plus petite (ancienne API) garde son socle.
    const inMap = t => t.x < n && t.y < n;
    const all = tilesOf(Object.keys(TILES).join('')).filter(inMap);
    const ground = all.filter(t => t.c !== 'W');
    const tileGeometry = new THREE.BoxGeometry(0.94, 0.2, 0.94);
    fallback.ground.push(
      instanced(tileGeometry, palette.grassA, ground.filter(t => (t.x + t.y) % 2 === 0).map(t => [t.x, -0.1, t.y])),
      instanced(tileGeometry, palette.grassB, ground.filter(t => (t.x + t.y) % 2 === 1).map(t => [t.x, -0.1, t.y])),
      instanced(new THREE.BoxGeometry(0.94, 0.03, 0.94), palette.path, all.filter(t => t.c === '=').map(t => [t.x, 0.015, t.y])),
      instanced(new THREE.BoxGeometry(1, 0.12, 1), palette.water, all.filter(t => t.c === 'W').map(t => [t.x, -0.14, t.y])));
    const trees = all.filter(t => t.c === 'T');
    fallback.trees.push(
      instanced(new THREE.CylinderGeometry(0.1, 0.14, 0.5, 8), palette.trunk, trees.map(t => [t.x, 0.25, t.y]), { cast: true }),
      instanced(new THREE.ConeGeometry(0.5, 1.05, 8), palette.leaves, trees.filter((t, i) => i % 3).map(t => [t.x, 1.0, t.y]), { cast: true, rotate: true }),
      instanced(new THREE.ConeGeometry(0.45, 1.3, 7), palette.leavesDark, trees.filter((t, i) => !(i % 3)).map(t => [t.x, 1.1, t.y]), { cast: true, rotate: true }));
    for (const t of all) prop(t.c, t.x, t.y);
    for (const b of BUILDINGS) if (b.footprint && b.footprint.x + b.footprint.w <= n) workshop(b);
    // Façade de la guilde, hors carte (au fond) : aucune case jouable n'est masquée ni bloquée.
    const hall = new THREE.Group();
    hall.position.set(4, 0, -1.7);
    hall.add(mesh(new THREE.BoxGeometry(3.2, 1.5, 1.1), palette.wall, { y: 0.75 }));
    hall.add(mesh(new THREE.BoxGeometry(3.3, 0.12, 1.2), palette.timber, { y: 1.5 }));
    const gable = new THREE.Shape([new THREE.Vector2(-0.72, 0), new THREE.Vector2(0.72, 0), new THREE.Vector2(0, 0.8)]);
    const roofGeometry = new THREE.ExtrudeGeometry(gable, { depth: 3.4, bevelEnabled: false }).translate(0, 0, -1.7).rotateY(Math.PI / 2);
    hall.add(mesh(roofGeometry, palette.roof, { y: 1.56 }));
    hall.add(mesh(new THREE.BoxGeometry(0.6, 0.95, 0.06), palette.door, { y: 0.48, z: 0.56 }));
    hall.add(mesh(new THREE.BoxGeometry(0.42, 0.7, 0.04), palette.banner, { x: -1.0, y: 0.95, z: 0.57 }));
    hall.add(mesh(new THREE.BoxGeometry(0.42, 0.7, 0.04), palette.banner, { x: 1.0, y: 0.95, z: 0.57 }));
    scene.add(hall);
    fallback.hall.push(hall);
    const hallSign = label(BUILDINGS[0].name);
    hallSign.position.set(4, 2.75, -1.7);
    hallSign.userData.building = 'hall';
    scene.add(hallSign);
    // Lisière hors carte : quelques arbres qui cadrent les bords (décor, sans collision).
    for (const [x, z] of [[-1.6, 6.5], [-1.4, 1.2], [-1.5, 12.5], [-1.3, 17.2], [n + 0.6, 8.2], [n + 0.4, 13.5], [8.5, -1.6], [15.5, -1.5]]) {
      const t = new THREE.Group();
      t.add(mesh(new THREE.CylinderGeometry(0.1, 0.14, 0.5, 8), palette.trunk, { x, y: 0.25, z }));
      t.add(mesh(new THREE.ConeGeometry(0.55, 1.1, 8), palette.leaves, { x, y: 1.0, z }));
      scene.add(t); fallback.trees.push(t);
    }
    actors = { npc: character(palette.npc, { hat: true }), player: character(palette.player) };
    // Habitants : sur la carte, placés une fois, jamais déplacés ; dialogue géré par le contrôleur.
    residents = RESIDENTS.filter(inMap).map(r => {
      const a = character(r.tunic[0]);
      const p = toScene(r.x, r.y);
      a.group.position.set(p.x, 0, p.z);
      a.tunic = r.tunic;
      a.id = r.id;
      setLabel(a, r.label, 2.05);   // même hauteur que le maître de guilde : lisible au contact du joueur
      return a;
    });
    bounds = true;
    fit();
    loadModels();
    loadDecor();
  }

  // Caméra fixe en orientation (azimut 45°, élévation ≈ 35,26°, pas de rotation) ; cadrage d'une
  // fenêtre de VIEW cases calculé une fois, puis translaté pour suivre le joueur (follow).
  function fit() {
    if (!bounds) return;
    const span = Math.min(VIEW, size), c = (span - 1) / 2, d = 30;
    const dir = new THREE.Vector3(Math.cos(ELEVATION) * Math.sin(AZIMUTH), Math.sin(ELEVATION), Math.cos(ELEVATION) * Math.cos(AZIMUTH));
    camera.position.set(c, 0, c).addScaledVector(dir, d);
    camera.lookAt(c, 0, c);
    camera.updateMatrixWorld();
    const viewMatrix = camera.matrixWorldInverse, v = new THREE.Vector3();
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    // Fenêtre : span x span cases, hauteur des étiquettes (~2,8) incluse.
    const b = new THREE.Box3(new THREE.Vector3(-0.5, 0, -0.5), new THREE.Vector3(span - 0.5, 2.8, span - 0.5));
    for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) {
      v.set(x, y, z).applyMatrix4(viewMatrix);
      minX = Math.min(minX, v.x); maxX = Math.max(maxX, v.x); minY = Math.min(minY, v.y); maxY = Math.max(maxY, v.y);
    }
    let w = maxX - minX, h = maxY - minY;
    const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
    w *= 1.04; h *= 1.04;                     // marge
    if (w / h > ASPECT) h = w / ASPECT; else w = h * ASPECT;
    Object.assign(camera, { left: cx - w / 2, right: cx + w / 2, top: cy + h / 2, bottom: cy - h / 2 });
    camera.updateProjectionMatrix();
    view = { dir, d, half: c };
    follow(frame?.player || { x: c, y: c });
  }
  // Centre visé = joueur, borné aux limites de la carte (le hall reste visible depuis l'apparition).
  function follow(p) {
    if (!view) return;
    const lo = Math.min(view.half - 1, (size - 1) / 2), hi = Math.max(size - 1 - view.half + 0.5, lo);
    const t = new THREE.Vector3(THREE.MathUtils.clamp(p.x, lo, hi), 0, THREE.MathUtils.clamp(p.y, lo, hi));
    camera.position.copy(t).addScaledVector(view.dir, view.d);
    camera.lookAt(t);
    camera.updateMatrixWorld();
    sun.position.set(t.x - 5, 12, t.z + 2); sun.target.position.copy(t); sun.target.updateMatrixWorld();
    view.target = t;
  }

  function draw() {
    if (!frame || lost) return;
    const t0 = performance.now();
    renderer.render(scene, camera);
    lastRenderMs = performance.now() - t0; renders++;
  }

  function resize() {
    const width = Math.round(canvas.clientWidth);
    if (!width) return;                       // canvas masqué : le ResizeObserver rappellera
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, MAX_DPR));
    renderer.setSize(width, Math.round(width / ASPECT), false);
    draw();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(canvas);

  const onLost = () => { lost = true; onContextLost?.(new Error('Contexte WebGL perdu')); };
  canvas.addEventListener('webglcontextlost', onLost);

  return {
    kind: '3d',
    canvas,
    render(next) {
      frame = next;
      // Couverture basse : écartée du maître de guilde, des cibles et de l'apparition (première frame).
      worldInfo ||= { npc: next.npc, spawn: { x: next.player.x, y: next.player.y }, places: next.places || [] };
      if (next.size !== size) buildWorld(next.size);
      for (const [key, height] of [['npc', 2.05], ['player', 1.25]]) {   // étiquettes décalées : lisibles au contact
        const p = toScene(next[key].x, next[key].y);
        const g = actors[key].group;
        // Orientation : le personnage regarde dans le sens de son dernier déplacement.
        const dx = p.x - g.position.x, dz = p.z - g.position.z;
        if ((dx || dz) && g.userData.placed) actors[key].body.rotation.y = Math.atan2(dx, dz);
        g.position.set(p.x, 0, p.z);
        g.userData.placed = true;
        setLabel(actors[key], next[key].label, height);
      }
      for (const p of next.places || []) updatePlace(p);
      follow(next.player);
      draw();
    },
    resize,
    stats: () => ({ lastRenderMs, renders, models, figurines: { ...figurineState }, hat: hatState, bridge: bridgeState, decor: { ...decorState }, decorMeshes, textureMiB: textureMiB(), residents: residents.length, size, camera: view?.target ? { x: view.target.x, z: view.target.z } : null,
      places: [...places].map(([id, a]) => ({ id, marker: a.marker.visible, repaired: Boolean(a.repaired), ...(a.hat ? { hat: a.hat.visible } : {}), ...(a.bridge ? { creak: a.bridge.loose } : {}) })), dpr: renderer.getPixelRatio(), calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, textures: renderer.info.memory.textures, geometries: renderer.info.memory.geometries }),
    destroy() {
      destroyed = true;
      observer.disconnect();
      canvas.removeEventListener('webglcontextlost', onLost);
      const geometries = new Set(), textures = new Set();
      scene.traverse(o => {
        if (o.geometry) geometries.add(o.geometry);
        if (o.material?.map) textures.add(o.material.map);
        if (o.isMesh && !materials.has(o.material.color?.getStyle?.())) o.material.dispose();   // matériaux des GLB
        if (o.isSprite) o.material.dispose();
      });
      geometries.forEach(g => g.dispose()); textures.forEach(t => t.dispose()); materials.forEach(m => m.dispose());
      renderer.dispose();
      renderer.forceContextLoss();
    }
  };
}
