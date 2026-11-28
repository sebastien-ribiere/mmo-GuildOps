// Renderer 3D isométrique (Three.js, servi localement). Spike P2 — docs/15 du dépôt formateur.
// Personnages et caisses : modèles GLB validés pour le cours (pipeline Blender). Le reste du décor
// est fait de primitives provisoires. Les primitives des personnages restent affichées tant que les
// modèles ne sont pas chargés, et définitivement si le chargement échoue : le jeu ne dépend pas des GLB.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { PATH_TILES, PLACE_TUNICS, RESIDENTS, toScene } from './scene-model.js';

const MODELS = { adventurer: '/models/CH_Adventurer.glb', crate: '/models/PR_Crate.glb' };
// Maître de guilde : même modèle que l'aventurier, palette recolorée (case de palette -> couleur).
// Tunique or #C99A50 (fiche de direction artistique), cheveux gris pour un personnage plus âgé.
const MASTER_SWATCHES = { 2: '#B8B2A6', 3: '#8A857B', 4: '#C99A50', 5: '#9C7436', 6: '#6E5126' };
const FACE_CAMERA = Math.PI / 4;              // les modèles regardent +Z ; la caméra est du côté +X/+Z

const ASPECT = 800 / 520;                     // même gabarit que le canvas 2D : la mise en page ne bouge pas
const ELEVATION = Math.atan(1 / Math.SQRT2);  // ≈ 35,26° : isométrie géométrique
const AZIMUTH = Math.PI / 4;                  // 45° : l'axe x logique part vers la droite, y vers la gauche, comme en 2D
const MAX_DPR = 2;

const palette = {
  background: '#273f42', grassA: '#63865a', grassB: '#577b50', soil: '#4a3b2c', path: '#b99c66',
  player: '#527bc0', npc: '#b47745', npcHat: '#7a4a26', skin: '#e9c39a',
  wall: '#d9c49b', timber: '#6b4a2e', roof: '#8e3b2e', door: '#3a2a1e', banner: '#b47745',
  trunk: '#6b4a2e', leaves: '#3f6b3a',
  stone: '#7d7a72', stoneLight: '#9a968c', eyeBroken: '#ff5a4a', eyeRepaired: '#7dff8a', marker: '#ffd34d'
};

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
  sun.shadow.mapSize.set(1024, 1024);
  Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 40 });
  sun.shadow.bias = -0.0005;
  sun.shadow.camera.updateProjectionMatrix();
  scene.add(sun, sun.target);

  let size = 0, bounds = null, actors = null, residents = [], frame = null, lastRenderMs = 0, renders = 0, lost = false;
  const places = new Map();                  // cibles de quête (docs/18), créées à la première frame qui les décrit
  let variantOf = null;                      // fabrique de variantes du modèle aventurier, une fois chargé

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

  let models = 'pending', destroyed = false;
  async function loadModels() {
    const loader = new GLTFLoader();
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
      for (const [id, a] of places) if (a.kind === 'npc') swapBody(a, variant(tuniqueSwatches(id)));
      swapBody(actors.npc, variant(MASTER_SWATCHES));
      for (const r of residents) swapBody(r, variant({ 4: r.tunic[0], 5: r.tunic[1], 6: r.tunic[2] }));
      // Caisses de décor devant la guilde, hors des cases jouables (aucune collision).
      for (const [x, y, z, r] of [[1.95, 0, -1.3, 0.35], [6.05, 0, -1.35, -0.2], [6.1, 0.56, -1.38, 0.25]]) {
        const c = prepare(crate.scene.clone(true));
        c.position.set(x, y, z); c.rotation.y = r;
        scene.add(c);
      }
      models = 'loaded';
    } catch (error) {
      models = 'failed';
      console.warn('Modèles 3D indisponibles, primitives conservées :', error?.message || error);
    }
    draw();
  }

  const tuniqueSwatches = id => { const t = PLACE_TUNICS[id] || ['#8a6a4a', '#6e5438', '#523e29']; return { 4: t[0], 5: t[1], 6: t[2] }; };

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
    const a = p.kind === 'golem' ? golem() : character(PLACE_TUNICS[p.id]?.[0] || palette.npc);
    a.kind = p.kind;
    // Repère au sol (anneau) : ne flotte pas devant les habitants situés derrière la cible.
    const marker = new THREE.Mesh(new THREE.RingGeometry(0.36, 0.47, 32).rotateX(-Math.PI / 2),
      new THREE.MeshStandardMaterial({ color: palette.marker, emissive: palette.marker, emissiveIntensity: 0.7, side: THREE.DoubleSide }));
    marker.position.y = 0.04;
    marker.scale.setScalar(p.kind === 'golem' ? 1 : 1 / 1.25);   // le groupe personnage est à l'échelle 1,25
    marker.visible = false;
    a.group.add(marker);
    a.marker = marker;
    const at = toScene(p.x, p.y);
    a.group.position.set(at.x, 0, at.z);
    if (p.kind === 'npc' && variantOf) swapBody(a, variantOf(tuniqueSwatches(p.id)));
    places.set(p.id, a);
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
    setLabel(a, (p.marker ? '! ' : '') + (p.repaired ? p.label + ' (réparé)' : p.label), a.kind === 'golem' ? 1.75 : 1.7);
  }

  function setLabel(actor, text, height) {
    if (actor.label?.userData.text === text) return;
    if (actor.label) { actor.group.remove(actor.label); actor.label.material.map.dispose(); actor.label.material.dispose(); }
    actor.label = label(text);
    actor.label.position.y = height;
    actor.group.add(actor.label);
  }

  function tree(x, z) {
    scene.add(mesh(new THREE.CylinderGeometry(0.1, 0.14, 0.5, 8), palette.trunk, { x, y: 0.25, z }));
    scene.add(mesh(new THREE.ConeGeometry(0.55, 1.1, 8), palette.leaves, { x, y: 1.0, z }));
  }

  function buildWorld(n) {
    size = n;
    // Socle sous le plateau : visible entre les cases, il matérialise la grille de déplacement.
    scene.add(mesh(new THREE.BoxGeometry(n + 0.4, 0.5, n + 0.4), palette.soil, { x: (n - 1) / 2, y: -0.37, z: (n - 1) / 2, cast: false }));
    const tileGeometry = new THREE.BoxGeometry(0.94, 0.2, 0.94);
    for (let x = 0; x < n; x++) for (let y = 0; y < n; y++) {
      const p = toScene(x, y);
      scene.add(mesh(tileGeometry, (x + y) % 2 ? palette.grassB : palette.grassA, { x: p.x, y: -0.1, z: p.z, cast: false }));
    }
    const pathGeometry = new THREE.BoxGeometry(0.94, 0.03, 0.94);
    for (const t of PATH_TILES) {
      const p = toScene(t.x, t.y);
      scene.add(mesh(pathGeometry, palette.path, { x: p.x, y: 0.015, z: p.z, cast: false }));
    }
    // Façade de la guilde, hors plateau (au fond) : aucune case jouable n'est masquée ni bloquée.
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
    tree(-1.6, 6.5); tree(-1.4, 1.2); tree(n + 0.6, 1.8); tree(n + 0.4, 6.2);

    const c = (n - 1) / 2;
    sun.position.set(c - 5, 12, c + 2); sun.target.position.set(c, 0, c);
    // Cadrage sur le décor réellement construit (plateau, façade, arbres) + hauteur des étiquettes.
    bounds = [];
    scene.traverse(o => { if (o.isMesh) bounds.push(new THREE.Box3().setFromObject(o)); });
    // Les étiquettes peuvent atteindre ~2,8 au-dessus de n'importe quelle case du plateau.
    bounds.push(new THREE.Box3(new THREE.Vector3(-0.5, 0, -0.5), new THREE.Vector3(n - 0.5, 2.8, n - 0.5)));
    actors = { npc: character(palette.npc, { hat: true }), player: character(palette.player) };
    // Habitants décoratifs, hors plateau : placés une fois, jamais déplacés ni interactifs.
    residents = RESIDENTS.map(r => {
      const a = character(r.tunic[0]);
      const p = toScene(r.x, r.y);
      a.group.position.set(p.x, 0, p.z);
      a.tunic = r.tunic;
      setLabel(a, r.label, 1.7);
      bounds.push(new THREE.Box3(new THREE.Vector3(p.x - 0.4, 0, p.z - 0.4), new THREE.Vector3(p.x + 0.4, 2.2, p.z + 0.4)));
      return a;
    });
    fit();
    loadModels();
  }

  // Caméra fixe : azimut 45°, élévation ≈ 35,26°, cadrage ajusté pour contenir le diorama.
  function fit() {
    if (!bounds) return;
    const c = (size - 1) / 2, d = 30;
    camera.position.set(
      c + d * Math.cos(ELEVATION) * Math.sin(AZIMUTH), d * Math.sin(ELEVATION), c + d * Math.cos(ELEVATION) * Math.cos(AZIMUTH));
    camera.lookAt(c, 0, c);
    camera.updateMatrixWorld();
    const view = camera.matrixWorldInverse, v = new THREE.Vector3();
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const b of bounds) for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) {
      v.set(x, y, z).applyMatrix4(view);
      minX = Math.min(minX, v.x); maxX = Math.max(maxX, v.x); minY = Math.min(minY, v.y); maxY = Math.max(maxY, v.y);
    }
    let w = maxX - minX, h = maxY - minY;
    const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
    w *= 1.04; h *= 1.04;                     // marge
    if (w / h > ASPECT) h = w / ASPECT; else w = h * ASPECT;
    Object.assign(camera, { left: cx - w / 2, right: cx + w / 2, top: cy + h / 2, bottom: cy - h / 2 });
    camera.updateProjectionMatrix();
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
      draw();
    },
    resize,
    stats: () => ({ lastRenderMs, renders, models, residents: residents.length,
      places: [...places].map(([id, a]) => ({ id, marker: a.marker.visible, repaired: Boolean(a.repaired) })), dpr: renderer.getPixelRatio(), calls: renderer.info.render.calls, triangles: renderer.info.render.triangles }),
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
