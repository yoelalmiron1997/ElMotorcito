// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Taller 3D: la mesa en pantalla (three.js). Z hacia arriba y milímetros, como los motores.
//
// Mover la cámara y mover una pieza son cosas distintas: arrastrar una pieza la corre sobre la
// mesa (en su plano), arrastrar el fondo gira la cámara (botón derecho o dos dedos: desplaza).
// Elevar, girar y escalar usan su propio control (TransformControls). Cada arrastre terminado
// avisa una sola vez (un paso de deshacer); Escape lo cancela y la pieza vuelve a su lugar.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { TransformControls } from "three/addons/controls/TransformControls.js";
import { matriz } from "./taller-geo.js";

const css = (v, d) => {
  const c = getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  return c || d;
};
const RAD = Math.PI / 180;

function crearRenderer() {
  if (window.__EDEN_SIN_WEBGL) throw new Error("sin WebGL");
  const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  if (!r.getContext()) throw new Error("sin contexto");
  return r;
}

export class Mesa {
  constructor(host, { alCambiar, alSeleccionar, alFallar }) {
    this.host = host;
    this.alCambiar = alCambiar;            // (ids, tipo) → la pieza quedó en otro lugar (un paso)
    this.alSeleccionar = alSeleccionar;    // (id, sumar)
    this.alFallar = alFallar;
    this.piezas = new Map();               // id → { mesh, datos }
    this.fantasmas = new THREE.Group();
    this.sel = [];
    this.modo = "mover";
    this.ajuste = 1;
    this.falla = null;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(38, 1, 0.5, 6000);
    this.camera.up.set(0, 0, 1);
    this.camera.position.set(120, -220, 160);
    try {
      this.renderer = crearRenderer();
    } catch (e) {
      this.renderer = null;
      this.falla = e;
    }
    if (this.renderer) {
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      this.renderer.outputColorSpace = THREE.SRGBColorSpace;
      this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
      this.renderer.domElement.dataset.testid = "taller-canvas";
      host.appendChild(this.renderer.domElement);
      this.renderer.domElement.addEventListener("webglcontextlost", (e) => { e.preventDefault(); this.falla = new Error("contexto perdido"); this.alFallar?.(this.falla); });
    }
    this.colores();
    const hemi = new THREE.HemisphereLight(0xffffff, 0x8a93a3, 1.6);
    const sol = new THREE.DirectionalLight(0xffffff, 1.6);
    sol.position.set(-120, -160, 260);
    const rel = new THREE.DirectionalLight(0xffffff, 0.6);
    rel.position.set(160, 120, 120);
    this.scene.add(hemi, sol, rel, this.fantasmas);
    this.grilla = new THREE.Group();
    this.scene.add(this.grilla);
    this.armarGrilla(256);
    this.raiz = new THREE.Group();
    this.scene.add(this.raiz);
    this.cajaSel = new THREE.Box3Helper(new THREE.Box3(), new THREE.Color(this.celeste));
    this.cajaSel.visible = false;
    this.scene.add(this.cajaSel);
    this.ray = new THREE.Raycaster();
    if (this.renderer) {
      this.orbit = new OrbitControls(this.camera, this.renderer.domElement);
      this.orbit.enableDamping = true;
      this.orbit.target.set(0, 0, 10);
      this.orbit.mouseButtons = { LEFT: THREE.MOUSE.ROTATE, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN };
      this.gizmo = new TransformControls(this.camera, this.renderer.domElement);
      this.gizmo.setSize(0.9);
      this.gizmo.addEventListener("dragging-changed", (e) => this.alArrastrarGizmo(e.value));
      this.gizmo.addEventListener("objectChange", () => this.siguiendoGizmo());
      this.scene.add(this.gizmo.getHelper ? this.gizmo.getHelper() : this.gizmo);
      this.punteros();
    }
    this.ro = new ResizeObserver(() => this.medir());
    this.ro.observe(host);
    this.medir();
    this.loop = this.loop.bind(this);
    if (this.renderer) requestAnimationFrame(this.loop);
    addEventListener("keydown", (e) => { if (e.key === "Escape" && this.arrastre) { e.preventDefault(); this.cancelarArrastre(); } });
  }

  colores() {
    this.celeste = css("--color-primary-pressed", "skyblue");
    this.fondo = css("--color-canvas", "white");
    this.linea = css("--color-border", "silver");
    this.scene.background = new THREE.Color(this.fondo);
  }
  retema() { this.colores(); this.armarGrilla(256); this.cajaSel.material.color.set(this.celeste); this.pintarFantasmas(); }

  armarGrilla(L) {
    this.grilla.clear();
    const g1 = new THREE.GridHelper(L, L / 10, this.linea, this.linea);
    g1.rotation.x = Math.PI / 2;
    g1.material.transparent = true; g1.material.opacity = 0.55;
    const g2 = new THREE.GridHelper(L, L / 50, this.celeste, this.celeste);
    g2.rotation.x = Math.PI / 2;
    g2.position.z = 0.02;
    g2.material.transparent = true; g2.material.opacity = 0.35;
    this.grilla.add(g1, g2);
  }

  medir() {
    const w = this.host.clientWidth || 1, h = this.host.clientHeight || 1;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer?.setSize(w, h, false);
    if (this.renderer) { this.renderer.domElement.style.width = "100%"; this.renderer.domElement.style.height = "100%"; }
  }

  loop() {
    requestAnimationFrame(this.loop);
    if (!this.renderer || this.falla) return;
    this.orbit.update();
    if (this.sel.length) this.actualizarCajaSel();
    this.renderer.render(this.scene, this.camera);
  }

  // ------------------------------------------------------------ piezas
  material(o) {
    if (o.modo === "hueco") {
      return new THREE.MeshStandardMaterial({ color: 0x9aa3ad, transparent: true, opacity: 0.45, roughness: 0.4, depthWrite: false, side: THREE.DoubleSide });
    }
    return new THREE.MeshStandardMaterial({ color: new THREE.Color(o.color), roughness: 0.62, metalness: 0.02, side: THREE.DoubleSide });
  }

  geometria(malla) {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(malla.v, 3));
    g.setIndex(new THREE.BufferAttribute(malla.t, 1));
    g.computeVertexNormals();
    g.computeBoundingBox();
    return g;
  }

  // pone en pantalla las piezas del proyecto (geometría ya resuelta: liviana u original)
  sincronizar(objetos, mallaDe) {
    const vivos = new Set();
    for (const o of objetos) {
      vivos.add(o.id);
      const m = mallaDe(o);
      if (!m) continue;
      let p = this.piezas.get(o.id);
      if (!p || p.malla !== m) {
        if (p) { this.raiz.remove(p.mesh); p.mesh.geometry.dispose(); }
        const mesh = new THREE.Mesh(this.geometria(m), this.material(o));
        mesh.userData.id = o.id;
        this.raiz.add(mesh);
        p = { mesh, malla: m };
        this.piezas.set(o.id, p);
      }
      const mat = p.mesh.material;
      if (o.modo === "hueco" && !mat.transparent) p.mesh.material = this.material(o);
      else if (o.modo !== "hueco" && mat.transparent) p.mesh.material = this.material(o);
      else if (o.modo !== "hueco") mat.color.set(o.color);
      p.mesh.visible = o.visible !== false;
      this.ubicar(p.mesh, o);
      p.datos = o;
    }
    for (const [id, p] of this.piezas) if (!vivos.has(id)) { this.raiz.remove(p.mesh); p.mesh.geometry.dispose(); this.piezas.delete(id); }
    this.seleccionar(this.sel.filter((id) => this.piezas.has(id)), false);
  }

  ubicar(mesh, o) {
    const M = matriz(o.pos, o.rot, o.esc);
    mesh.matrixAutoUpdate = false;
    mesh.matrix.set(M[0], M[1], M[2], M[3], M[4], M[5], M[6], M[7], M[8], M[9], M[10], M[11], 0, 0, 0, 1);
    mesh.matrixWorldNeedsUpdate = true;
  }

  // ------------------------------------------------------------ selección
  seleccionar(ids, avisar = true) {
    this.sel = ids.slice();
    this.cajaSel.visible = this.sel.length > 0;
    this.prepararGizmo();
    if (avisar) this.alSeleccionar?.(this.sel);
  }
  cajaDe(ids) {
    const b = new THREE.Box3();
    for (const id of ids) { const p = this.piezas.get(id); if (p && p.mesh.visible) { p.mesh.updateMatrixWorld(true); b.expandByObject(p.mesh); } }
    return b;
  }
  actualizarCajaSel() { this.cajaSel.box.copy(this.cajaDe(this.sel)); }

  // el control de elevar / girar / escalar va sobre un "ancla" en el centro de la selección
  prepararGizmo() {
    if (!this.gizmo) return;
    this.gizmo.detach();
    if (!this.ancla) { this.ancla = new THREE.Object3D(); this.scene.add(this.ancla); }
    const libres = this.sel.filter((id) => !this.piezas.get(id)?.datos?.bloqueado);
    if (!libres.length || this.modo === "mover") return;
    const b = this.cajaDe(libres);
    if (b.isEmpty()) return;
    b.getCenter(this.ancla.position);
    if (this.modo === "elevar") this.ancla.position.z = b.min.z;
    this.ancla.rotation.set(0, 0, 0);
    this.ancla.scale.set(1, 1, 1);
    this.ancla.updateMatrixWorld(true);
    this.gizmo.setMode(this.modo === "girar" ? "rotate" : this.modo === "escalar" ? "scale" : "translate");
    this.gizmo.showX = this.modo !== "elevar";
    this.gizmo.showY = this.modo !== "elevar";
    this.gizmo.showZ = true;
    this.gizmo.setTranslationSnap(this.ajuste || null);
    this.gizmo.setRotationSnap(this.ajuste ? 15 * RAD : null);
    this.gizmo.attach(this.ancla);
  }
  ponerModo(m) { this.modo = m; this.prepararGizmo(); }
  ponerAjuste(mm) { this.ajuste = mm; this.prepararGizmo(); }

  alArrastrarGizmo(empieza) {
    this.orbit.enabled = !empieza;
    if (empieza) {
      this.arrastre = { tipo: this.modo, inicio: this.ancla.matrixWorld.clone(), piezas: this.instantanea() };
      return;
    }
    const a = this.arrastre;
    this.arrastre = null;
    if (a && !a.cancelado) this.alCambiar?.(this.leerPiezas(a.piezas), a.tipo);
    this.prepararGizmo();
  }
  // mientras se arrastra el control: cada pieza = delta del ancla · su ubicación al empezar
  siguiendoGizmo() {
    const a = this.arrastre;
    if (!a) return;
    this.ancla.updateMatrixWorld(true);
    const delta = this.ancla.matrixWorld.clone().multiply(a.inicio.clone().invert());
    for (const s of a.piezas) {
      const m = delta.clone().multiply(s.matriz);
      s.mesh.matrix.copy(m);
      s.mesh.matrixWorldNeedsUpdate = true;
    }
  }
  instantanea() {
    return this.sel.filter((id) => !this.piezas.get(id)?.datos?.bloqueado).map((id) => {
      const p = this.piezas.get(id);
      return { id, mesh: p.mesh, matriz: p.mesh.matrix.clone() };
    });
  }
  // ubicación (pos, rot en grados, esc) leída de la matriz de cada pieza
  leerPiezas(snap) {
    return snap.map((s) => {
      const pos = new THREE.Vector3(), q = new THREE.Quaternion(), e = new THREE.Vector3();
      s.mesh.matrix.decompose(pos, q, e);
      const eu = new THREE.Euler().setFromQuaternion(q, "XYZ");
      const r = (x) => Math.round(x * 1000) / 1000;
      return { id: s.id, pos: [r(pos.x), r(pos.y), r(pos.z)], rot: [r(eu.x / RAD), r(eu.y / RAD), r(eu.z / RAD)], esc: [r(e.x), r(e.y), r(e.z)] };
    });
  }
  cancelarArrastre() {
    const a = this.arrastre;
    if (!a) return;
    a.cancelado = true;
    for (const s of a.piezas) { s.mesh.matrix.copy(s.matriz); s.mesh.matrixWorldNeedsUpdate = true; }
    if (a.tipo === "plano") { this.arrastre = null; this.orbit.enabled = true; this.renderer.domElement.releasePointerCapture?.(a.pid); }
    else { this.gizmo.dragging = false; this.arrastre = null; this.orbit.enabled = true; this.prepararGizmo(); }
  }

  // ------------------------------------------------------------ arrastrar en el plano
  punteros() {
    const el = this.renderer.domElement;
    const ndc = (e) => {
      const r = el.getBoundingClientRect();
      return new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    };
    el.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || this.gizmo.dragging || this.gizmo.axis) return;
      this.ray.setFromCamera(ndc(e), this.camera);
      const hit = this.ray.intersectObjects([...this.piezas.values()].map((p) => p.mesh).filter((m) => m.visible), false)[0];
      if (!hit) { if (!e.shiftKey) this.downVacio = { x: e.clientX, y: e.clientY }; return; }
      const id = hit.object.userData.id;
      const yaSel = this.sel.includes(id);
      if (e.shiftKey) { this.seleccionar(yaSel ? this.sel.filter((x) => x !== id) : [...this.sel, id]); return; }
      if (!yaSel) this.seleccionar(this.alPedirSeleccion ? this.alPedirSeleccion(id) : [id]);
      if (this.modo !== "mover") return;
      const snap = this.instantanea();
      if (!snap.length) return;
      const plano = new THREE.Plane(new THREE.Vector3(0, 0, 1), -hit.point.z);
      this.arrastre = { tipo: "plano", plano, desde: hit.point.clone(), piezas: snap, pid: e.pointerId, movido: false };
      this.orbit.enabled = false;
      el.setPointerCapture?.(e.pointerId);
      e.preventDefault();
    });
    el.addEventListener("pointermove", (e) => {
      const a = this.arrastre;
      if (!a || a.tipo !== "plano") return;
      this.ray.setFromCamera(ndc(e), this.camera);
      const q = new THREE.Vector3();
      if (!this.ray.ray.intersectPlane(a.plano, q)) return;
      let dx = q.x - a.desde.x, dy = q.y - a.desde.y;
      if (this.ajuste) { dx = Math.round(dx / this.ajuste) * this.ajuste; dy = Math.round(dy / this.ajuste) * this.ajuste; }
      a.movido = a.movido || Math.abs(dx) + Math.abs(dy) > 0;
      const T = new THREE.Matrix4().makeTranslation(dx, dy, 0);
      for (const s of a.piezas) { s.mesh.matrix.copy(T.clone().multiply(s.matriz)); s.mesh.matrixWorldNeedsUpdate = true; }
    });
    const fin = () => {
      const a = this.arrastre;
      if (!a || a.tipo !== "plano") return;
      this.arrastre = null;
      this.orbit.enabled = true;
      if (a.movido) this.alCambiar?.(this.leerPiezas(a.piezas), "mover");
    };
    el.addEventListener("pointerup", (e) => {
      fin();
      // tocar el fondo sin arrastrar deselecciona
      if (this.downVacio && Math.hypot(e.clientX - this.downVacio.x, e.clientY - this.downVacio.y) < 4) this.seleccionar([]);
      this.downVacio = null;
    });
    el.addEventListener("pointercancel", () => { if (this.arrastre?.tipo === "plano") this.cancelarArrastre(); });
  }

  // ------------------------------------------------------------ fantasmas (vista previa en celeste)
  mostrarFantasmas(lista) {          // [{ malla, M }]
    this.fantasmas.clear();
    this.listaFantasmas = lista || [];
    this.pintarFantasmas();
  }
  pintarFantasmas() {
    this.fantasmas.clear();
    for (const f of this.listaFantasmas || []) {
      const mesh = new THREE.Mesh(this.geometria(f.malla), new THREE.MeshStandardMaterial({ color: new THREE.Color(this.celeste), transparent: true, opacity: 0.45, depthWrite: false }));
      mesh.matrixAutoUpdate = false;
      const M = f.M;
      mesh.matrix.set(M[0], M[1], M[2], M[3], M[4], M[5], M[6], M[7], M[8], M[9], M[10], M[11], 0, 0, 0, 1);
      this.fantasmas.add(mesh);
      const bordes = new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry, 35), new THREE.LineBasicMaterial({ color: new THREE.Color(this.celeste) }));
      bordes.matrixAutoUpdate = false;
      bordes.matrix.copy(mesh.matrix);
      this.fantasmas.add(bordes);
    }
  }

  // ------------------------------------------------------------ cámara
  encuadrar(ids = null) {
    const b = ids && ids.length ? this.cajaDe(ids) : new THREE.Box3().setFromObject(this.raiz);
    if (b.isEmpty()) b.set(new THREE.Vector3(-40, -40, 0), new THREE.Vector3(40, 40, 30));
    const c = b.getCenter(new THREE.Vector3()), r = Math.max(20, b.getSize(new THREE.Vector3()).length() / 2);
    const dir = this.camera.position.clone().sub(this.orbit?.target || new THREE.Vector3()).normalize();
    const d = r / Math.sin((this.camera.fov * RAD) / 2) * 1.1;
    this.camera.position.copy(c.clone().add(dir.multiplyScalar(d)));
    if (this.orbit) { this.orbit.target.copy(c); this.orbit.update(); }
  }
  vista(cual) {
    const t = this.orbit ? this.orbit.target.clone() : new THREE.Vector3();
    const d = this.camera.position.distanceTo(t) || 300;
    const dirs = { frente: [0, -1, 0.0001], arriba: [0, -0.0001, 1], lado: [1, 0, 0.0001], libre: [0.45, -0.8, 0.55] };
    const v = new THREE.Vector3(...(dirs[cual] || dirs.libre)).normalize().multiplyScalar(d);
    this.camera.position.copy(t.clone().add(v));
    this.vistaActual = cual;
    this.encuadrar();
  }
  zoom(k) {
    if (!this.orbit) return;
    const t = this.orbit.target;
    this.camera.position.sub(t).multiplyScalar(1 / k).add(t);
    this.orbit.update();
  }
  // posición en pantalla (px) de un punto de la mesa — para los tests y las etiquetas
  aPantalla(p) {
    const v = new THREE.Vector3(...p).project(this.camera), r = this.host.getBoundingClientRect();
    return { x: r.left + (v.x + 1) / 2 * r.width, y: r.top + (1 - v.y) / 2 * r.height };
  }
  captura(ancho = 320) {
    if (!this.renderer) return "";
    this.renderer.render(this.scene, this.camera);
    const c = document.createElement("canvas"), src = this.renderer.domElement;
    c.width = ancho; c.height = Math.round(ancho * src.height / src.width);
    c.getContext("2d").drawImage(src, 0, 0, c.width, c.height);
    return c.toDataURL("image/webp", 0.8);
  }
}
