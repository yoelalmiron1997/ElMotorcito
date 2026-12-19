// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// "Makes y comentarios" (como en Printables): debajo del visor de cada generador, las fotos de lo
// que la gente imprimió con esa herramienta, comentarios con estrellas y un 👍 o 👎 para cada uno. Las ve cualquiera; para subir una hay que tener cuenta. La foto se achica en
// el navegador (1600 px + una miniatura de 480 px) y se vuelve a guardar como JPG, así sale sin
// los datos EXIF (la ubicación del celular, por ejemplo). Vive en Supabase: la tabla makes y el
// bucket público "makes" (supabase/esquema.sql); quién sube, borra y denuncia lo decide la base.
import { onAuth, snapshot, conexion, perfil, nombrePublico } from "./auth.js";
import { openLogin } from "./auth-ui.js";
import { caraHTML } from "./avatares.js";

const LARGO_TEXTO = 300, LARGO_COMENTARIO = 1000, POR_PAGINA = 8;
const MAX_LADO = 1600, MAX_MINI = 480;
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const iniciales = (n) => String(n || "?").split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("") || "?";
const NOMBRES = { macetas: "las macetas", mate: "los mates", sopa: "la sopa de letras", topper: "los toppers", chapita: "las chapitas",
  trofeo: "los trofeos", banda: "las bandas", llaveros: "los llaveros", medallas: "las medallas", logo: "el llavero desde tu logo" };

function hace(iso) {
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "recién";
  if (s < 3600) return `hace ${Math.floor(s / 60)} min`;
  if (s < 86400) return `hace ${Math.floor(s / 3600)} h`;
  if (s < 86400 * 30) { const d = Math.floor(s / 86400); return `hace ${d} día${d === 1 ? "" : "s"}`; }
  return new Date(iso).toLocaleDateString("es-AR", { day: "numeric", month: "short", year: "numeric" });
}

// ---------------------------------------------------------------- la foto: achicar y sin EXIF
async function leerImagen(file) {
  if (!file || !/^image\//.test(file.type)) throw new Error("Elegí una foto (JPG, PNG, WebP o HEIC del celular).");
  if (file.size > 25 * 1024 * 1024) throw new Error("La foto pesa más de 25 MB: probá con otra.");
  try {
    return await createImageBitmap(file, { imageOrientation: "from-image" });    // respeta la rotación del celular
  } catch {
    return await new Promise((res, rej) => {
      const img = new Image();
      img.onload = () => res(img);
      img.onerror = () => rej(new Error("No se pudo leer la foto. Probá sacándole una captura o pasándola a JPG."));
      img.src = URL.createObjectURL(file);
    });
  }
}
function aJpg(img, lado, calidad) {
  const w = img.width, h = img.height, k = Math.min(1, lado / Math.max(w, h));
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(w * k));
  c.height = Math.max(1, Math.round(h * k));
  const g = c.getContext("2d");
  g.fillStyle = "#fff";                                         // las transparencias van sobre blanco
  g.fillRect(0, 0, c.width, c.height);
  g.drawImage(img, 0, 0, c.width, c.height);
  return new Promise((res) => c.toBlob((b) => res(b), "image/jpeg", calidad));
}
export async function prepararFoto(file) {
  const img = await leerImagen(file);
  let foto = await aJpg(img, MAX_LADO, 0.85);
  for (const q of [0.75, 0.65]) if (foto.size > 1.9 * 1024 * 1024) foto = await aJpg(img, MAX_LADO, q);
  const mini = await aJpg(img, MAX_MINI, 0.8);
  return { foto, mini, ancho: img.width, alto: img.height };
}
const comoDataURL = (blob) => new Promise((res) => { const r = new FileReader(); r.onload = () => res(r.result); r.readAsDataURL(blob); });
const idAzar = () => (crypto.randomUUID ? crypto.randomUUID().replace(/-/g, "") : String(Date.now()) + Math.random().toString(36).slice(2)).slice(0, 24);

// ---------------------------------------------------------------- datos (Supabase o modo de prueba)
const mock = { lista: null, seq: 500, denuncias: new Set(), coms: null, reac: new Map() };
function mockComs() {
  if (!mock.coms) {
    mock.coms = (window.__EDEN_COMENTARIOS_MOCK || []).map((m, i) => ({ id: 900 + i, autor: "otro", nombre: "Alguien", avatar: "",
      estrellas: null, likes: 0, dislikes: 0, denuncias: 0, oculto: false, creado: new Date(Date.now() - (i + 1) * 5400e3).toISOString(), ...m }));
  }
  return mock.coms;
}
function mockLista() {
  if (!mock.lista) {
    mock.lista = (window.__EDEN_MAKES_MOCK || []).map((m, i) => ({ id: i + 1, autor: "otro", nombre: "Alguien", avatar: "",
      texto: "", impresora: "", estrellas: null, likes: 0, dislikes: 0, denuncias: 0, oculto: false, creado: new Date(Date.now() - (i + 1) * 3600e3).toISOString(), ...m }));
  }
  return mock.lista;
}
function falla(error) {
  if (!error) return;
  const m = error.message || "";
  if (/limite_makes/.test(m)) throw new Error("Ya subiste 5 fotos hoy. ¡Gracias! Mañana podés subir más.");
  if (/limite_comentarios/.test(m)) throw new Error("Ya escribiste 20 comentarios hoy. ¡Gracias! Mañana podés escribir más.");
  if (/reaccion_propia/.test(m)) throw new Error("No podés votar lo tuyo.");
  if (/reaccion_sin_objeto/.test(m)) throw new Error("Eso ya no está.");
  if (/row-level security/i.test(m)) throw new Error("No tenés permiso para hacer eso.");
  if (/duplicate|unique/i.test(m)) throw new Error("Ya lo denunciaste.");
  if (/does not exist|schema cache|bucket not found/i.test(m) || ["42P01", "PGRST205"].includes(error.code))
    throw new Error("Los makes todavía no están activados: falta correr supabase/esquema.sql en Supabase.");
  if (/exceeded the maximum|too large|payload/i.test(m)) throw new Error("La foto es muy pesada: probá con otra.");
  throw new Error(m || "No se pudo conectar. Probá de nuevo en un rato.");
}
const url = (c, path) => (c.mock ? path : c.client.storage.from("makes").getPublicUrl(path).data.publicUrl);

export const datos = {
  async listar(h) {
    const c = conexion();
    let filas;
    if (c.mock) {
      const yo = c.user && c.user.id, admin = c.role === "admin";
      filas = mockLista().filter((m) => m.herramienta === h && (!m.oculto || m.autor === yo || admin))
        .sort((a, b) => b.creado.localeCompare(a.creado));
    } else {
      const r = await c.client.from("makes").select("id,autor,nombre,avatar,herramienta,foto,miniatura,texto,impresora,estrellas,likes,dislikes,denuncias,oculto,creado")
        .eq("herramienta", h).order("creado", { ascending: false }).limit(60);
      falla(r.error);
      filas = r.data;
    }
    return filas.map((m) => ({ ...m, fotoUrl: url(c, m.foto), miniUrl: url(c, m.miniatura) }));
  },
  async subir(h, archivo, texto, impresora, estrellas = null) {
    const c = conexion();
    const { foto, mini } = await prepararFoto(archivo);
    const p = perfil();
    const fila = { nombre: (nombrePublico() || "Alguien").slice(0, 60), avatar: (p.foto || "").slice(0, 40000), herramienta: h,
      texto: String(texto || "").trim().slice(0, LARGO_TEXTO), impresora: String(impresora || "").trim().slice(0, 60),
      estrellas: estrellas >= 1 && estrellas <= 5 ? estrellas : null };
    if (c.mock) {
      const hoy = mockLista().filter((m) => m.autor === c.user.id && Date.now() - new Date(m.creado) < 864e5).length;
      if (hoy >= 5 && c.role !== "admin") throw new Error("Ya subiste 5 fotos hoy. ¡Gracias! Mañana podés subir más.");
      const m = { ...fila, id: ++mock.seq, autor: c.user.id, foto: await comoDataURL(foto), miniatura: await comoDataURL(mini),
        likes: 0, dislikes: 0, denuncias: 0, oculto: false, creado: new Date().toISOString(), bytes: foto.size };
      mockLista().push(m);
      return m;
    }
    const base = `${c.user.id}/${idAzar()}`;
    const st = c.client.storage.from("makes");
    for (const [path, blob] of [[base + ".jpg", foto], [base + "_t.jpg", mini]]) {
      const { error } = await st.upload(path, blob, { contentType: "image/jpeg", cacheControl: "31536000", upsert: false });
      falla(error);
    }
    const r = await c.client.from("makes").insert({ ...fila, foto: base + ".jpg", miniatura: base + "_t.jpg" }).select().single();
    if (r.error) { await st.remove([base + ".jpg", base + "_t.jpg"]); falla(r.error); }
    return r.data;
  },
  async borrar(m) {
    const c = conexion();
    if (c.mock) { const l = mockLista(); const i = l.findIndex((x) => x.id === m.id); if (i >= 0) l.splice(i, 1); return; }
    const r = await c.client.from("makes").delete().eq("id", m.id);
    falla(r.error);
    await c.client.storage.from("makes").remove([m.foto, m.miniatura]);
  },
  async denunciar(m) {
    const c = conexion();
    if (c.mock) {
      const k = m.id + ":" + c.user.id;
      if (mock.denuncias.has(k)) throw new Error("Ya denunciaste esta foto.");
      mock.denuncias.add(k);
      const x = mockLista().find((y) => y.id === m.id);
      x.denuncias++;
      if (x.denuncias >= 3) x.oculto = true;
      return;
    }
    falla((await c.client.from("makes_denuncias").insert({ make_id: m.id })).error);
  },
  async mostrar(m) {                                   // el admin vuelve a mostrar una oculta
    const c = conexion();
    if (c.mock) { const x = mockLista().find((y) => y.id === m.id); x.oculto = false; return; }
    falla((await c.client.from("makes").update({ oculto: false }).eq("id", m.id)).error);
  },
  // ---- comentarios
  async comentarios(h) {
    const c = conexion();
    if (c.mock) {
      const yo = c.user && c.user.id, admin = c.role === "admin";
      return mockComs().filter((m) => m.herramienta === h && (!m.oculto || m.autor === yo || admin))
        .sort((a, b) => b.creado.localeCompare(a.creado));
    }
    const r = await c.client.from("comentarios").select("id,autor,nombre,avatar,herramienta,texto,estrellas,likes,dislikes,denuncias,oculto,creado")
      .eq("herramienta", h).order("creado", { ascending: false }).limit(200);
    falla(r.error);
    return r.data;
  },
  async comentar(h, texto, estrellas) {
    const c = conexion();
    const t = String(texto || "").trim().slice(0, LARGO_COMENTARIO);
    if (!t) throw new Error("Escribí algo antes de publicar.");
    const p = perfil();
    const fila = { nombre: (nombrePublico() || "Alguien").slice(0, 60), avatar: (p.foto || "").slice(0, 40000), herramienta: h,
      texto: t, estrellas: estrellas >= 1 && estrellas <= 5 ? estrellas : null };
    if (c.mock) {
      const hoy = mockComs().filter((m) => m.autor === c.user.id && Date.now() - new Date(m.creado) < 864e5).length;
      if (hoy >= 20 && c.role !== "admin") throw new Error("Ya escribiste 20 comentarios hoy. ¡Gracias! Mañana podés escribir más.");
      const m = { ...fila, id: ++mock.seq, autor: c.user.id, likes: 0, dislikes: 0, denuncias: 0, oculto: false, creado: new Date().toISOString() };
      mockComs().push(m);
      return m;
    }
    const r = await c.client.from("comentarios").insert(fila).select().single();
    falla(r.error);
    return r.data;
  },
  async borrarComentario(m) {
    const c = conexion();
    if (c.mock) { const l = mockComs(); const i = l.findIndex((x) => x.id === m.id); if (i >= 0) l.splice(i, 1); return; }
    falla((await c.client.from("comentarios").delete().eq("id", m.id)).error);
  },
  async denunciarComentario(m) {
    const c = conexion();
    if (c.mock) {
      const k = "c" + m.id + ":" + c.user.id;
      if (mock.denuncias.has(k)) throw new Error("Ya denunciaste este comentario.");
      mock.denuncias.add(k);
      const x = mockComs().find((y) => y.id === m.id);
      if (++x.denuncias >= 3) x.oculto = true;
      return;
    }
    falla((await c.client.from("comentarios_denuncias").insert({ comentario_id: m.id })).error);
  },
  // ---- reacciones: 1 (👍), -1 (👎) o 0 (sacarla). Devuelve el nuevo valor.
  async misReacciones() {
    const c = conexion();
    const out = new Map();
    if (!c.user) return out;
    if (c.mock) { for (const [k, v] of mock.reac) if (k.endsWith(":" + c.user.id)) out.set(k.split(":").slice(0, 2).join(":"), v); return out; }
    const r = await c.client.from("reacciones").select("tipo,objeto,valor").eq("autor", c.user.id).limit(1000);
    falla(r.error);
    for (const x of r.data) out.set(x.tipo + ":" + x.objeto, x.valor);
    return out;
  },
  async reaccionar(tipo, obj, valor, antes = 0) {
    const c = conexion();
    if (c.mock) {
      const x = (tipo === "make" ? mockLista() : mockComs()).find((y) => y.id === obj.id);
      if (!x || x.oculto) throw new Error("Eso ya no está.");
      if (x.autor === c.user.id) throw new Error("No podés votar lo tuyo.");
      const k = `${tipo}:${obj.id}:${c.user.id}`;
      if (antes === 1) x.likes--; if (antes === -1) x.dislikes--;
      if (valor === 1) x.likes++; if (valor === -1) x.dislikes++;
      if (valor) mock.reac.set(k, valor); else mock.reac.delete(k);
      return valor;
    }
    const q = c.client.from("reacciones");
    let r;
    if (!valor) r = await q.delete().eq("tipo", tipo).eq("objeto", obj.id).eq("autor", c.user.id);
    else if (antes) r = await q.update({ valor }).eq("tipo", tipo).eq("objeto", obj.id).eq("autor", c.user.id);
    else r = await q.insert({ tipo, objeto: obj.id, valor });
    falla(r.error);
    return valor;
  },
};

// ---------------------------------------------------------------- estrellas y votos
const estrellasHTML = (n, chica = true) => n ? `<span class="estrellas${chica ? " chica" : ""}" aria-label="${n} de 5 estrellas">${"★".repeat(n)}<span class="apagadas">${"★".repeat(5 - n)}</span></span>` : "";
const promedio = (xs) => {
  const v = xs.map((x) => x.estrellas).filter((e) => e >= 1);
  return v.length ? { prom: v.reduce((a, b) => a + b, 0) / v.length, n: v.length } : null;
};
function votosHTML(tipo, x, mia, mio) {
  if (x.oculto) return "";
  const b = (val, icono, n, nombre) => `<button type="button" class="voto${mia === val ? " activo" : ""}" data-voto="${val}" data-tipo="${tipo}"
    data-id="${x.id}" aria-pressed="${mia === val}" aria-label="${nombre}" data-testid="voto-${val > 0 ? "like" : "dislike"}"${mio ? " disabled title=\"Lo tuyo no se vota\"" : ""}>${icono} <span>${n || 0}</span></button>`;
  return `<span class="votos">${b(1, "👍", x.likes, "Me gusta")}${b(-1, "👎", x.dislikes, "No me gusta")}</span>`;
}
function selectorEstrellas(testid) {
  return `<span class="elegir-estrellas" role="radiogroup" aria-label="Estrellas" data-testid="${testid}">${[1, 2, 3, 4, 5].map((k) =>
    `<button type="button" role="radio" aria-checked="false" data-estrella="${k}" data-testid="${testid}-${k}" aria-label="${k} estrella${k > 1 ? "s" : ""}">★</button>`).join("")}</span>`;
}
function montarEstrellas(raiz) {
  let valor = null;
  const pintar = () => raiz.querySelectorAll("[data-estrella]").forEach((b) => {
    const on = valor && +b.dataset.estrella <= valor;
    b.classList.toggle("on", !!on);
    b.setAttribute("aria-checked", String(+b.dataset.estrella === valor));
  });
  raiz.addEventListener("click", (e) => {
    const b = e.target.closest("[data-estrella]");
    if (!b) return;
    const k = +b.dataset.estrella;
    valor = valor === k ? null : k;                    // tocar la misma la saca
    pintar();
  });
  return { get valor() { return valor; }, borrar() { valor = null; pintar(); } };
}

// ---------------------------------------------------------------- la sección
// Va dentro de la columna del visor (debajo del visor y del resumen), así queda pegada al
// generador; si la página no tiene columna, antes del pie.
export function montarMakes(herramienta, dentro = document.querySelector("main .column")) {
  const pie = document.querySelector("footer.foot");
  if (!herramienta || (!dentro && !pie) || document.querySelector("[data-testid=makes]")) return null;
  const sec = document.createElement("section");
  sec.className = "makes" + (dentro ? " en-columna" : "");
  sec.dataset.testid = "makes";
  sec.setAttribute("aria-labelledby", "makes-titulo");
  sec.hidden = true;
  sec.innerHTML = `
    <div class="makes-cab">
      <div>
        <h2 id="makes-titulo">Makes y comentarios <span class="muted makes-n" data-testid="makes-n"></span></h2>
        <p class="muted">Makes de la comunidad: cómo les salió impreso a otros con ${esc(NOMBRES[herramienta] || "esta herramienta")}. ¿Imprimiste uno? Mostralo.</p>
        <p class="makes-prom" data-testid="makes-promedio" hidden></p>
      </div>
      <button type="button" class="primary" data-testid="makes-subir">Subir mi impresión</button>
    </div>
    <p class="makes-msg muted" data-testid="makes-msg" hidden></p>
    <h3 class="makes-sub">Makes <span class="muted" data-testid="makes-fotos-n"></span></h3>
    <ul class="makes-grilla" data-testid="makes-lista"></ul>
    <button type="button" class="link makes-mas" data-testid="makes-mas" hidden>Ver más</button>
    <h3 class="makes-sub">Comentarios</h3>
    <form class="com-form" data-testid="com-form">
      <div class="com-fila"><span class="muted small">¿Qué tal te salió?</span>${selectorEstrellas("com-estrellas")}</div>
      <textarea rows="3" maxlength="${LARGO_COMENTARIO}" placeholder="Contá cómo te fue, qué ajustes usaste o qué mejorarías…" data-testid="com-texto" aria-label="Comentario"></textarea>
      <div class="com-fila">
        <button type="button" class="link" data-testid="com-foto">📷 Adjuntar foto</button>
        <span class="makes-error" role="alert" data-testid="com-error" hidden></span>
        <button type="submit" class="primary" data-testid="com-publicar">Publicar</button>
      </div>
    </form>
    <div class="com-barra">
      <label class="check small"><input type="checkbox" data-testid="com-solo-makes"> Sólo makes</label>
      <label class="small">Ordenar
        <select data-testid="com-orden"><option value="nuevos">Más nuevos</option><option value="votados">Más votados</option>
          <option value="estrellas">Más estrellas</option></select></label>
    </div>
    <ul class="com-lista" data-testid="com-lista"></ul>`;
  if (dentro) dentro.appendChild(sec); else pie.parentNode.insertBefore(sec, pie);
  const $ = (q) => sec.querySelector(q);
  let lista = [], coms = [], mias = new Map(), verTodas = false;
  const estrellasCom = montarEstrellas($("[data-testid=com-estrellas]"));

  // ----- subir
  const dlg = document.createElement("dialog");
  dlg.className = "modal makes-dlg";
  dlg.dataset.testid = "makes-dialogo";
  dlg.innerHTML = `
    <form method="dialog" class="modal-box">
      <button type="button" class="modal-x" aria-label="Cerrar" data-close>×</button>
      <h2>Mostrá cómo te salió</h2>
      <label class="makes-elegir">
        <input type="file" accept="image/*" data-testid="makes-archivo">
        <span class="makes-previa" data-testid="makes-previa">Elegí una foto de tu pieza impresa</span>
      </label>
      <div class="com-fila"><span>¿Qué tal salió? <span class="hint">(opcional)</span></span>${selectorEstrellas("makes-estrellas")}</div>
      <label>Contá algo <span class="hint">(opcional: filamento, ajustes, para quién era…)</span>
        <textarea rows="3" maxlength="${LARGO_TEXTO}" data-testid="makes-texto"></textarea></label>
      <label>Impresora <span class="hint">(opcional)</span>
        <input type="text" maxlength="60" data-testid="makes-impresora" autocomplete="off"></label>
      <p class="hint small">Se ve con tu nombre del perfil. Antes de subirla la achicamos y le sacamos los datos ocultos de la foto (como la ubicación).</p>
      <p class="makes-error" role="alert" data-testid="makes-error" hidden></p>
      <button type="submit" class="primary" data-testid="makes-publicar" disabled>Publicar</button>
    </form>`;
  document.body.appendChild(dlg);
  const d = (q) => dlg.querySelector(q);
  const estrellasMake = montarEstrellas(d("[data-testid=makes-estrellas]"));
  let archivo = null;
  const errorSubir = (m) => { d("[data-testid=makes-error]").hidden = !m; d("[data-testid=makes-error]").textContent = m || ""; };
  d("[data-close]").addEventListener("click", () => dlg.close());
  d("[data-testid=makes-archivo]").addEventListener("change", async (e) => {
    archivo = e.target.files[0] || null;
    errorSubir("");
    const previa = d("[data-testid=makes-previa]");
    d("[data-testid=makes-publicar]").disabled = !archivo;
    if (!archivo) { previa.textContent = "Elegí una foto de tu pieza impresa"; return; }
    try {
      const { mini } = await prepararFoto(archivo);
      previa.innerHTML = `<img src="${URL.createObjectURL(mini)}" alt="Tu foto">`;
    } catch (err) { archivo = null; d("[data-testid=makes-publicar]").disabled = true; errorSubir(err.message); }
  });
  dlg.querySelector("form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!archivo) return;
    const b = d("[data-testid=makes-publicar]");
    b.disabled = true;
    b.textContent = "Subiendo…";
    errorSubir("");
    try {
      await datos.subir(herramienta, archivo, d("[data-testid=makes-texto]").value, d("[data-testid=makes-impresora]").value, estrellasMake.valor);
      dlg.close();
      await cargar();
    } catch (err) { errorSubir(err.message); }
    finally { b.textContent = "Publicar"; b.disabled = !archivo; }
  });
  function abrirSubir(texto = "") {
    const a = snapshot();
    if (!a.user) { openLogin("Ingresá para mostrar cómo te salió tu impresión."); return; }
    archivo = null;
    dlg.querySelector("form").reset();
    estrellasMake.borrar();
    if (estrellasCom.valor) d(`[data-testid=makes-estrellas-${estrellasCom.valor}]`).click();
    d("[data-testid=makes-texto]").value = texto.slice(0, LARGO_TEXTO);
    d("[data-testid=makes-previa]").textContent = "Elegí una foto de tu pieza impresa";
    d("[data-testid=makes-publicar]").disabled = true;
    d("[data-testid=makes-impresora]").value = perfil().impresora || "";
    errorSubir("");
    dlg.showModal();
  }
  $("[data-testid=makes-subir]").addEventListener("click", () => abrirSubir());
  $("[data-testid=com-foto]").addEventListener("click", () => abrirSubir($("[data-testid=com-texto]").value));

  // ----- comentar
  const errorCom = (m) => { $("[data-testid=com-error]").hidden = !m; $("[data-testid=com-error]").textContent = m || ""; };
  $("[data-testid=com-form]").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!snapshot().user) { openLogin("Ingresá para comentar."); return; }
    const b = $("[data-testid=com-publicar]");
    b.disabled = true;
    errorCom("");
    try {
      await datos.comentar(herramienta, $("[data-testid=com-texto]").value, estrellasCom.valor);
      $("[data-testid=com-texto]").value = "";
      estrellasCom.borrar();
      await cargar();
    } catch (err) { errorCom(err.message); }
    finally { b.disabled = false; }
  });
  $("[data-testid=com-orden]").addEventListener("change", () => pintarComs());
  $("[data-testid=com-solo-makes]").addEventListener("change", () => pintarComs());
  $("[data-testid=makes-mas]").addEventListener("click", () => { verTodas = true; pintar(); });

  // ----- votar (en la grilla, en los comentarios y en la vista grande)
  async function votar(b) {
    if (!snapshot().user) { openLogin("Ingresá para votar."); return; }
    const tipo = b.dataset.tipo, id = +b.dataset.id, val = +b.dataset.voto;
    const x = (tipo === "make" ? lista : coms).find((y) => y.id === id);
    if (!x) return;
    const antes = mias.get(tipo + ":" + id) || 0;
    const nuevo = antes === val ? 0 : val;              // tocar el mismo lo saca
    try {
      await datos.reaccionar(tipo, x, nuevo, antes);
      if (nuevo) mias.set(tipo + ":" + id, nuevo); else mias.delete(tipo + ":" + id);
      if (conexion().mock) await recontarMock();         // la "base" de prueba ya sumó
      else {                                             // la base recuenta; acá se refleja al toque
        if (antes === 1) x.likes--; if (antes === -1) x.dislikes--;
        if (nuevo === 1) x.likes++; if (nuevo === -1) x.dislikes++;
      }
      pintar();
      if (vis.open && vis.dataset.i) abrir(+vis.dataset.i);
    } catch (e) { errorCom(e.message); }
  }
  async function recontarMock() {
    lista = await datos.listar(herramienta);
    coms = await datos.comentarios(herramienta);
  }
  sec.addEventListener("click", (e) => {
    const b = e.target.closest("[data-voto]");
    if (b) { e.stopPropagation(); votar(b); }
  });

  // ----- ver en grande
  const vis = document.createElement("dialog");
  vis.className = "modal makes-ver";
  vis.dataset.testid = "makes-ver";
  document.body.appendChild(vis);
  vis.addEventListener("click", (e) => {
    if (e.target === vis) { vis.close(); return; }
    const b = e.target.closest("[data-voto]");
    if (b) votar(b);
  });
  function abrir(i) {
    const m = lista[i];
    if (!m) return;
    vis.dataset.i = i;
    const a = snapshot(), mio = a.user && a.user.id === m.autor, admin = a.role === "admin";
    vis.innerHTML = `
      <div class="modal-box">
        <button type="button" class="modal-x" aria-label="Cerrar" data-close>×</button>
        <img class="makes-grande" src="${esc(m.fotoUrl)}" alt="${esc(m.texto || "Pieza impresa por " + m.nombre)}" data-testid="makes-foto">
        <div class="makes-pie">
          <span class="makes-cara">${caraHTML(m.avatar, iniciales(m.nombre))}</span>
          <div><strong>${esc(m.nombre)}</strong><span class="muted small">${esc(hace(m.creado))}${m.impresora ? " · " + esc(m.impresora) : ""}</span></div>
          <span class="makes-pie-der">${estrellasHTML(m.estrellas, false)}${votosHTML("make", m, mias.get("make:" + m.id), mio)}</span>
        </div>
        ${m.texto ? `<p class="makes-texto">${esc(m.texto)}</p>` : ""}
        ${m.oculto ? `<p class="makes-oculto" data-testid="makes-oculto">Oculta por denuncias: no la ven los demás${admin ? "" : " hasta que la revise un administrador"}.</p>` : ""}
        <p class="makes-error" role="alert" hidden></p>
        <div class="makes-acc">
          ${a.user && !mio ? `<button type="button" class="link" data-acc="denunciar" data-testid="makes-denunciar">Denunciar</button>` : ""}
          ${admin && m.oculto ? `<button type="button" data-acc="mostrar" data-testid="makes-mostrar">Volver a mostrar</button>` : ""}
          ${mio || admin ? `<button type="button" data-acc="borrar" data-testid="makes-borrar">Borrar</button>` : ""}
        </div>
      </div>`;
    vis.querySelector("[data-close]").addEventListener("click", () => vis.close());
    const err = vis.querySelector(".makes-error");
    vis.querySelectorAll("[data-acc]").forEach((b) => b.addEventListener("click", async () => {
      const acc = b.dataset.acc;
      if (acc === "borrar" && !confirmar(b)) return;
      if (acc === "denunciar" && !confirmar(b, "¿Seguro? Tocá de nuevo para denunciar")) return;
      err.hidden = true;
      try {
        await datos[acc](m);
        if (acc === "denunciar") { b.replaceWith(Object.assign(document.createElement("span"), { className: "muted small", textContent: "Gracias, la vamos a revisar." })); }
        else vis.close();
        await cargar();
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    }));
    if (!vis.open) vis.showModal();
  }
  // un segundo toque confirma (sin diálogos del navegador)
  function confirmar(b, texto = "¿Seguro? Tocá de nuevo para borrar") {
    if (b.dataset.ok) return true;
    b.dataset.ok = "1";
    b.dataset.antes = b.textContent;
    b.textContent = texto;
    setTimeout(() => { delete b.dataset.ok; b.textContent = b.dataset.antes; }, 4000);
    return false;
  }

  // ----- la grilla y los comentarios
  function pintar() {
    const a = snapshot(), yo = a.user && a.user.id;
    const ul = $("[data-testid=makes-lista]");
    const ver = verTodas ? lista : lista.slice(0, POR_PAGINA);
    ul.innerHTML = lista.length ? ver.map((m, i) => `
      <li class="make${m.oculto ? " oculto" : ""}">
        <button type="button" data-i="${i}" data-testid="make-${i}" aria-label="Ver la foto de ${esc(m.nombre)}">
          <img src="${esc(m.miniUrl)}" alt="${esc(m.texto || "Pieza impresa por " + m.nombre)}" loading="lazy">
          <span class="make-cara">${caraHTML(m.avatar, iniciales(m.nombre))}</span>
          <span class="make-pie"><strong>${esc(m.nombre)}</strong>${m.impresora ? `<span>${esc(m.impresora)}</span>` : ""}
            <span class="make-datos">${estrellasHTML(m.estrellas)}${m.likes ? `<span class="make-likes">👍 ${m.likes}</span>` : ""}</span></span>
          ${m.oculto ? `<span class="make-marca">Oculta</span>` : ""}
        </button>
      </li>`).join("")
      : `<li class="makes-vacia muted" data-testid="makes-vacia">Todavía nadie subió una foto. ¡Sé la primera persona en mostrar cómo te salió!</li>`;
    $("[data-testid=makes-mas]").hidden = verTodas || lista.length <= POR_PAGINA;
    $("[data-testid=makes-mas]").textContent = `Ver las ${lista.length} fotos`;
    $("[data-testid=makes-fotos-n]").textContent = lista.length ? `(${lista.length} foto${lista.length === 1 ? "" : "s"})` : "";
    $("[data-testid=makes-n]").textContent = lista.length + coms.length ? `(${lista.length + coms.length})` : "";
    const p = promedio([...lista, ...coms]);
    const pr = $("[data-testid=makes-promedio]");
    pr.hidden = !p;
    if (p) pr.innerHTML = `${estrellasHTML(Math.round(p.prom), false)} <strong>${p.prom.toFixed(1).replace(".", ",")}</strong>
      <span class="muted">· ${p.n} ${p.n === 1 ? "opinión" : "opiniones"}</span>`;
    pintarComs(yo);
  }
  function pintarComs(yo = (snapshot().user || {}).id) {
    const solo = $("[data-testid=com-solo-makes]").checked, orden = $("[data-testid=com-orden]").value;
    // los makes con texto o estrellas también son opiniones, con su foto
    let items = [...(solo ? [] : coms.map((c) => ({ tipo: "comentario", x: c }))),
      ...lista.map((m, i) => ({ tipo: "make", x: m, i })).filter((o) => o.x.texto || o.x.estrellas || solo)];
    const k = { nuevos: (o) => o.x.creado, votados: (o) => String(1e6 + (o.x.likes || 0) - (o.x.dislikes || 0)).padStart(8, "0") + o.x.creado,
      estrellas: (o) => String(o.x.estrellas || 0) + o.x.creado }[orden];
    items.sort((a, b) => k(b).localeCompare(k(a)));
    const a = snapshot(), admin = a.role === "admin";
    $("[data-testid=com-lista]").innerHTML = items.length ? items.map((o, n) => {
      const x = o.x, mio = yo && yo === x.autor;
      return `
      <li class="com${x.oculto ? " oculto" : ""}" data-testid="com-${n}" data-tipo="${o.tipo}">
        <span class="makes-cara">${caraHTML(x.avatar, iniciales(x.nombre))}</span>
        <div class="com-cuerpo">
          <div class="com-cab"><strong>${esc(x.nombre)}</strong><span class="muted small">${esc(hace(x.creado))}${o.tipo === "make" ? " · make" : ""}</span>
            ${estrellasHTML(x.estrellas)}</div>
          ${x.texto ? `<p class="com-texto">${esc(x.texto)}</p>` : ""}
          ${o.tipo === "make" ? `<button type="button" class="com-foto" data-i="${o.i}" aria-label="Ver la foto"><img src="${esc(x.miniUrl)}" alt="" loading="lazy"></button>` : ""}
          ${x.oculto ? `<p class="makes-oculto">Oculto por denuncias.</p>` : ""}
          <div class="com-acc">${votosHTML(o.tipo, x, mias.get(o.tipo + ":" + x.id), mio)}
            ${o.tipo === "comentario" && a.user && !mio ? `<button type="button" class="link small" data-com="denunciar" data-id="${x.id}" data-testid="com-denunciar">Denunciar</button>` : ""}
            ${o.tipo === "comentario" && (mio || admin) ? `<button type="button" class="link small" data-com="borrar" data-id="${x.id}" data-testid="com-borrar">Borrar</button>` : ""}
          </div>
        </div>
      </li>`;
    }).join("") : `<li class="makes-vacia muted" data-testid="com-vacio">Todavía no hay comentarios. ¡Contá cómo te fue!</li>`;
  }
  $("[data-testid=makes-lista]").addEventListener("click", (e) => {
    const b = e.target.closest("[data-i]");
    if (b) abrir(+b.dataset.i);
  });
  $("[data-testid=com-lista]").addEventListener("click", async (e) => {
    const f = e.target.closest(".com-foto[data-i]");
    if (f) { abrir(+f.dataset.i); return; }
    const b = e.target.closest("[data-com]");
    if (!b) return;
    const x = coms.find((c) => c.id === +b.dataset.id);
    const acc = b.dataset.com;
    if (!confirmar(b, acc === "borrar" ? "¿Seguro? Tocá de nuevo para borrar" : "¿Seguro? Tocá de nuevo para denunciar")) return;
    try {
      await datos[acc === "borrar" ? "borrarComentario" : "denunciarComentario"](x);
      if (acc === "denunciar") b.replaceWith(Object.assign(document.createElement("span"), { className: "muted small", textContent: "Gracias, lo vamos a revisar." }));
      else await cargar();
    } catch (err) { errorCom(err.message); }
  });
  async function cargar() {
    const msg = $("[data-testid=makes-msg]");
    // si los comentarios o las reacciones fallan (p. ej. la base todavía sin actualizar), las
    // fotos se siguen viendo
    const [a, b, c] = await Promise.allSettled([datos.listar(herramienta), datos.comentarios(herramienta), datos.misReacciones()]);
    lista = a.status === "fulfilled" ? a.value : [];
    coms = b.status === "fulfilled" ? b.value : [];
    mias = c.status === "fulfilled" ? c.value : new Map();
    const err = [a, b].find((r) => r.status === "rejected");
    msg.hidden = !err;
    if (err) msg.textContent = err.reason.message;
    pintar();
  }
  // sin cuentas (Supabase sin configurar) no hay dónde guardarlas; al entrar o salir se recarga
  // (el autor y el admin ven además sus fotos ocultas)
  onAuth((a) => {
    sec.hidden = !a.configured;
    if (a.configured) cargar();
  });
  return { recargar: cargar, get lista() { return lista; }, get comentarios() { return coms; } };
}
