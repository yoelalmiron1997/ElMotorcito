// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// "Makes y comentarios" (como en Printables): debajo del visor de cada generador, las fotos de lo
// que la gente imprimió con esa herramienta, comentarios con estrellas y un 👍 o 👎 para cada uno. Las ve cualquiera; para subir una hay que tener cuenta. La foto se achica en
// el navegador (1600 px + una miniatura de 480 px) y se vuelve a guardar como JPG, así sale sin
// los datos EXIF (la ubicación del celular, por ejemplo). Vive en Supabase: la tabla makes y el
// bucket público "makes" (supabase/esquema.sql); quién sube, borra y denuncia lo decide la base.
import { onAuth, snapshot, conexion, perfil, nombrePublico } from "./auth.js";
import { openLogin } from "./auth-ui.js";
import { caraHTML } from "./avatares.js";
import { t, onLang, fmtFechaRel, fmtNum } from "./i18n.js";
import { HERRAMIENTAS } from "./herramientas.js";
import { registrarReciente } from "./impresoras.js";

const LARGO_TEXTO = 300, LARGO_COMENTARIO = 1000, POR_PAGINA = 8;
const MAX_LADO = 1600, MAX_MINI = 480;
const IDS_HERRAMIENTAS = new Set(HERRAMIENTAS.map((h) => h.id));
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const iniciales = (n) => String(n || "?").split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("") || "?";

const hace = (iso) => fmtFechaRel(iso);

// ---------------------------------------------------------------- la foto: achicar y sin EXIF
async function leerImagen(file) {
  if (!file || !/^image\//.test(file.type)) throw new Error(t("makes.err_photo_type"));
  if (file.size > 25 * 1024 * 1024) throw new Error(t("makes.err_photo_size"));
  try {
    return await createImageBitmap(file, { imageOrientation: "from-image" });    // respeta la rotación del celular
  } catch {
    return await new Promise((res, rej) => {
      const img = new Image();
      img.onload = () => res(img);
      img.onerror = () => rej(new Error(t("makes.err_photo_read")));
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
  if (/limite_makes/.test(m)) throw new Error(t("makes.err_limit_photos"));
  if (/limite_comentarios/.test(m)) throw new Error(t("makes.err_limit_coms"));
  if (/reaccion_propia/.test(m)) throw new Error(t("makes.err_own_vote"));
  if (/reaccion_sin_objeto/.test(m)) throw new Error(t("makes.err_gone"));
  if (/row-level security/i.test(m)) throw new Error(t("makes.err_perm"));
  if (/duplicate|unique/i.test(m)) throw new Error(t("makes.err_dup_report"));
  if (/does not exist|schema cache|bucket not found/i.test(m) || ["42P01", "PGRST205"].includes(error.code))
    throw new Error(t("makes.err_not_enabled"));
  if (/exceeded the maximum|too large|payload/i.test(m)) throw new Error(t("makes.err_payload"));
  throw new Error(m || t("makes.err_connect"));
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
  async listarTodos({ limite = 120 } = {}) {
    const c = conexion();
    const max = Number.isFinite(limite) && limite > 0 ? Math.floor(limite) : 120;
    let filas;
    if (c.mock) {
      const yo = c.user && c.user.id, admin = c.role === "admin";
      filas = mockLista().filter((m) => !m.oculto || (yo && m.autor === yo) || admin)
        .sort((a, b) => b.creado.localeCompare(a.creado))
        .slice(0, max);
    } else {
      const r = await c.client.from("makes").select("id,autor,nombre,avatar,herramienta,foto,miniatura,texto,impresora,estrellas,likes,dislikes,denuncias,oculto,creado")
        .order("creado", { ascending: false }).limit(max);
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
      if (hoy >= 5 && c.role !== "admin") throw new Error(t("makes.err_limit_photos"));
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
      if (mock.denuncias.has(k)) throw new Error(t("makes.err_dup_report_photo"));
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
    const txt = String(texto || "").trim().slice(0, LARGO_COMENTARIO);
    if (!txt) throw new Error(t("makes.err_empty_comment"));
    const p = perfil();
    const fila = { nombre: (nombrePublico() || "Alguien").slice(0, 60), avatar: (p.foto || "").slice(0, 40000), herramienta: h,
      texto: txt, estrellas: estrellas >= 1 && estrellas <= 5 ? estrellas : null };
    if (c.mock) {
      const hoy = mockComs().filter((m) => m.autor === c.user.id && Date.now() - new Date(m.creado) < 864e5).length;
      if (hoy >= 20 && c.role !== "admin") throw new Error(t("makes.err_limit_coms"));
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
      if (mock.denuncias.has(k)) throw new Error(t("makes.err_dup_report_com"));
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
      if (!x || x.oculto) throw new Error(t("makes.err_gone"));
      if (x.autor === c.user.id) throw new Error(t("makes.err_own_vote"));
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
export const estrellasHTML = (n, chica = true) => n ? `<span class="estrellas${chica ? " chica" : ""}" aria-label="${esc(t("makes.stars_of_5", { n }))}">${"★".repeat(n)}<span class="apagadas">${"★".repeat(5 - n)}</span></span>` : "";
const promedio = (xs) => {
  const v = xs.map((x) => x.estrellas).filter((e) => e >= 1);
  return v.length ? { prom: v.reduce((a, b) => a + b, 0) / v.length, n: v.length } : null;
};
export function votosHTML(tipo, x, mia, mio) {
  if (x.oculto) return "";
  const b = (val, icono, n, nombre) => `<button type="button" class="voto${mia === val ? " activo" : ""}" data-voto="${val}" data-tipo="${tipo}"
    data-id="${x.id}" aria-pressed="${mia === val}" aria-label="${esc(nombre)}" data-testid="voto-${val > 0 ? "like" : "dislike"}"${mio ? ` disabled title="${esc(t("makes.own_no_vote"))}"` : ""}>${icono} <span>${n || 0}</span></button>`;
  return `<span class="votos">${b(1, "👍", x.likes, t("makes.like"))}${b(-1, "👎", x.dislikes, t("makes.dislike"))}</span>`;
}
// un segundo toque confirma (sin diálogos del navegador)
export function confirmar(b, texto = t("makes.confirm_delete")) {
  if (b.dataset.ok) return true;
  b.dataset.ok = "1";
  b.dataset.antes = b.textContent;
  b.textContent = texto;
  setTimeout(() => { if (b.isConnected) { delete b.dataset.ok; b.textContent = b.dataset.antes; } }, 4000);
  return false;
}
function selectorEstrellas(testid) {
  return `<span class="elegir-estrellas" role="radiogroup" aria-label="${esc(t("makes.stars_aria"))}" data-testid="${testid}">${[1, 2, 3, 4, 5].map((k) =>
    `<button type="button" role="radio" aria-checked="false" data-estrella="${k}" data-testid="${testid}-${k}" aria-label="${esc(k === 1 ? t("makes.star_one") : t("makes.star_many", { n: k }))}">★</button>`).join("")}</span>`;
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

// ---------------------------------------------------------------- diálogos reutilizables (subir y ver en grande)
export function crearDialogoSubirMake({
  herramientaFija = null,
  selectorHerramienta = false,
  obtenerImpresoraDefault = () => perfil().impresora || "",
  onSubido = () => {},
} = {}) {
  const dlg = document.createElement("dialog");
  dlg.className = "modal makes-dlg";
  dlg.dataset.testid = "makes-dialogo";
  dlg.innerHTML = `
    <form method="dialog" class="modal-box">
      <button type="button" class="modal-x" aria-label="${esc(t("common.close"))}" data-i18n-aria="common.close" data-close>×</button>
      <h2 data-i18n="makes.dlg_title">${esc(t("makes.dlg_title"))}</h2>
      ${selectorHerramienta ? `<label><span data-i18n="fb.about">${esc(t("fb.about"))}</span>
        <select data-testid="makes-herramienta">${HERRAMIENTAS.map((h) => `<option value="${esc(h.id)}">${esc(t("tool." + h.id))}</option>`).join("")}</select></label>` : ""}
      <label class="makes-elegir">
        <input type="file" accept="image/*" data-testid="makes-archivo">
        <span class="makes-previa" data-testid="makes-previa">${esc(t("makes.pick_photo"))}</span>
      </label>
      <div class="com-fila"><span><span data-i18n="makes.how_went_opt">${esc(t("makes.how_went_opt"))}</span> <span class="hint" data-i18n="common.optional">${esc(t("common.optional"))}</span></span>${selectorEstrellas("makes-estrellas")}</div>
      <label><span data-i18n="makes.say_something">${esc(t("makes.say_something"))}</span> <span class="hint" data-i18n="makes.say_hint">${esc(t("makes.say_hint"))}</span>
        <textarea rows="3" maxlength="${LARGO_TEXTO}" data-testid="makes-texto"></textarea></label>
      <label><span data-i18n="makes.printer">${esc(t("makes.printer"))}</span> <span class="hint" data-i18n="common.optional">${esc(t("common.optional"))}</span>
        <input type="text" maxlength="60" data-testid="makes-impresora" autocomplete="off"></label>
      <p class="hint small" data-i18n="makes.privacy">${esc(t("makes.privacy"))}</p>
      <p class="makes-error" role="alert" data-testid="makes-error" hidden></p>
      <button type="submit" class="primary" data-testid="makes-publicar" disabled data-i18n="makes.publish">${esc(t("makes.publish"))}</button>
    </form>`;
  document.body.appendChild(dlg);
  const d = (q) => dlg.querySelector(q);
  const estrellasMake = montarEstrellas(d("[data-testid=makes-estrellas]"));
  const selHerr = d("[data-testid=makes-herramienta]");
  let archivo = null, subiendo = false;
  const errorSubir = (m) => { d("[data-testid=makes-error]").hidden = !m; d("[data-testid=makes-error]").textContent = m || ""; };
  onLang(() => {
    if (selHerr) {
      for (const opt of selHerr.options) opt.textContent = t("tool." + opt.value);
    }
    const lblAbout = d('[data-i18n="fb.about"]');
    if (lblAbout) lblAbout.textContent = t("fb.about");
    if (!archivo) d("[data-testid=makes-previa]").textContent = t("makes.pick_photo");
    if (!subiendo) d("[data-testid=makes-publicar]").textContent = t("makes.publish");
  });
  d("[data-close]").addEventListener("click", () => dlg.close());
  d("[data-testid=makes-archivo]").addEventListener("change", async (e) => {
    archivo = e.target.files[0] || null;
    errorSubir("");
    const previa = d("[data-testid=makes-previa]");
    d("[data-testid=makes-publicar]").disabled = !archivo;
    if (!archivo) { previa.textContent = t("makes.pick_photo"); return; }
    try {
      const { mini } = await prepararFoto(archivo);
      previa.innerHTML = `<img src="${URL.createObjectURL(mini)}" alt="${esc(t("makes.your_photo"))}">`;
    } catch (err) { archivo = null; d("[data-testid=makes-publicar]").disabled = true; errorSubir(err.message); }
  });
  dlg.querySelector("form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!archivo) return;
    const h = selHerr ? selHerr.value : herramientaFija;
    if (!h) { errorSubir(t("makes.err_connect")); return; }
    const b = d("[data-testid=makes-publicar]");
    subiendo = true;
    b.disabled = true;
    b.textContent = t("makes.publishing");
    errorSubir("");
    try {
      const creado = await datos.subir(h, archivo, d("[data-testid=makes-texto]").value, d("[data-testid=makes-impresora]").value, estrellasMake.valor);
      dlg.close();
      await onSubido(creado, h);
    } catch (err) { errorSubir(err.message); }
    finally { subiendo = false; b.textContent = t("makes.publish"); b.disabled = !archivo; }
  });
  function abrir({ texto = "", herramienta = null, estrellasIniciales = null } = {}) {
    const a = snapshot();
    if (!a.user) { openLogin(t("makes.login_upload")); return; }
    archivo = null;
    dlg.querySelector("form").reset();
    estrellasMake.borrar();
    const k = Number(estrellasIniciales);
    if (k >= 1 && k <= 5) {
      const btnEst = d(`[data-testid=makes-estrellas-${k}]`);
      if (btnEst) btnEst.click();
    }
    if (selHerr) {
      selHerr.value = IDS_HERRAMIENTAS.has(herramienta)
        ? herramienta
        : (IDS_HERRAMIENTAS.has(herramientaFija) ? herramientaFija : HERRAMIENTAS[0].id);
    }
    d("[data-testid=makes-texto]").value = String(texto || "").slice(0, LARGO_TEXTO);
    d("[data-testid=makes-previa]").textContent = t("makes.pick_photo");
    d("[data-testid=makes-publicar]").disabled = true;
    d("[data-testid=makes-impresora]").value = (obtenerImpresoraDefault && obtenerImpresoraDefault()) || "";
    errorSubir("");
    dlg.showModal();
  }
  return { dlg, abrir };
}

export function crearVisorMake({ mostrarLinkGenerador = false, onVotar = null, onCambio = null } = {}) {
  const vis = document.createElement("dialog");
  vis.className = "modal makes-ver";
  vis.dataset.testid = "makes-ver";
  document.body.appendChild(vis);
  let actual = null;
  vis.addEventListener("click", (e) => {
    if (e.target === vis) { vis.close(); return; }
    const b = e.target.closest("[data-voto]");
    if (b && onVotar) onVotar(b, actual);
  });
  function abrir(m, mias = new Map()) {
    if (!m) return;
    actual = m;
    vis.dataset.id = String(m.id);
    const a = snapshot(), mio = a.user && a.user.id === m.autor, admin = a.role === "admin";
    const linkGen = mostrarLinkGenerador && IDS_HERRAMIENTAS.has(m.herramienta)
      ? `<a class="link makes-abrir-gen" href="${esc(m.herramienta)}.html" data-abrir-generador="${esc(m.herramienta)}">${esc(t("cat.macetas.m_open"))} →</a>`
      : "";
    vis.innerHTML = `
      <div class="modal-box">
        <button type="button" class="modal-x" aria-label="${esc(t("common.close"))}" data-close>×</button>
        <img class="makes-grande" src="${esc(m.fotoUrl)}" alt="${esc(m.texto || t("makes.printed_by", { nombre: m.nombre }))}" data-testid="makes-foto">
        <div class="makes-pie">
          <span class="makes-cara">${caraHTML(m.avatar, iniciales(m.nombre))}</span>
          <div><strong>${esc(m.nombre)}</strong><span class="muted small">${esc(hace(m.creado))}${m.impresora ? " · " + esc(m.impresora) : ""}</span></div>
          <span class="makes-pie-der">${estrellasHTML(m.estrellas, false)}${votosHTML("make", m, mias.get("make:" + m.id), mio)}</span>
        </div>
        ${m.texto ? `<p class="makes-texto">${esc(m.texto)}</p>` : ""}
        ${m.oculto ? `<p class="makes-oculto" data-testid="makes-oculto">${esc(t("makes.hidden_msg", { extra: admin ? "" : t("makes.hidden_until_admin") }))}</p>` : ""}
        <p class="makes-error" role="alert" hidden></p>
        <div class="makes-acc">
          ${linkGen}
          ${a.user && !mio ? `<button type="button" class="link" data-acc="denunciar" data-testid="makes-denunciar">${esc(t("makes.report"))}</button>` : ""}
          ${admin && m.oculto ? `<button type="button" data-acc="mostrar" data-testid="makes-mostrar">${esc(t("makes.show_again"))}</button>` : ""}
          ${mio || admin ? `<button type="button" data-acc="borrar" data-testid="makes-borrar">${esc(t("common.delete"))}</button>` : ""}
        </div>
      </div>`;
    vis.querySelector("[data-close]").addEventListener("click", () => vis.close());
    const link = vis.querySelector("[data-abrir-generador]");
    if (link) link.addEventListener("click", () => registrarReciente(m.herramienta));
    const err = vis.querySelector(".makes-error");
    vis.querySelectorAll("[data-acc]").forEach((b) => b.addEventListener("click", async () => {
      const acc = b.dataset.acc;
      if (acc === "borrar" && !confirmar(b)) return;
      if (acc === "denunciar" && !confirmar(b, t("makes.confirm_report"))) return;
      err.hidden = true;
      try {
        await datos[acc](m);
        if (acc === "denunciar") { b.replaceWith(Object.assign(document.createElement("span"), { className: "muted small", textContent: t("makes.report_thanks") })); }
        else vis.close();
        if (onCambio) await onCambio(acc, m);
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    }));
    if (!vis.open) vis.showModal();
  }
  return { vis, abrir };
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
        <h2 id="makes-titulo"><span data-i18n="makes.title">${esc(t("makes.title"))}</span> <span class="muted makes-n" data-testid="makes-n"></span></h2>
        <p class="muted" id="makes-subtitulo">${esc(t("makes.subtitle", { tool: t("makes.tool_" + herramienta) }))}</p>
        <p class="makes-prom" data-testid="makes-promedio" hidden></p>
      </div>
      <button type="button" class="primary" data-testid="makes-subir" data-i18n="makes.upload_btn">${esc(t("makes.upload_btn"))}</button>
    </div>
    <p class="makes-msg muted" data-testid="makes-msg" hidden></p>
    <h3 class="makes-sub"><span data-i18n="makes.sub_makes">${esc(t("makes.sub_makes"))}</span> <span class="muted" data-testid="makes-fotos-n"></span></h3>
    <ul class="makes-grilla" data-testid="makes-lista"></ul>
    <button type="button" class="link makes-mas" data-testid="makes-mas" hidden data-i18n="makes.see_more">${esc(t("makes.see_more"))}</button>
    <h3 class="makes-sub" data-i18n="makes.sub_comments">${esc(t("makes.sub_comments"))}</h3>
    <form class="com-form" data-testid="com-form">
      <div class="com-fila"><span class="muted small" data-i18n="makes.how_went">${esc(t("makes.how_went"))}</span>${selectorEstrellas("com-estrellas")}</div>
      <textarea rows="3" maxlength="${LARGO_COMENTARIO}" placeholder="${esc(t("makes.comment_ph"))}" data-i18n-placeholder="makes.comment_ph" data-testid="com-texto" aria-label="${esc(t("makes.comment_aria"))}" data-i18n-aria="makes.comment_aria"></textarea>
      <div class="com-fila">
        <button type="button" class="link" data-testid="com-foto" data-i18n="makes.attach_photo">${esc(t("makes.attach_photo"))}</button>
        <span class="makes-error" role="alert" data-testid="com-error" hidden></span>
        <button type="submit" class="primary" data-testid="com-publicar" data-i18n="makes.publish">${esc(t("makes.publish"))}</button>
      </div>
    </form>
    <div class="com-barra">
      <label class="check small"><input type="checkbox" data-testid="com-solo-makes"> <span data-i18n="makes.only_makes">${esc(t("makes.only_makes"))}</span></label>
      <label class="small"><span data-i18n="makes.sort">${esc(t("makes.sort"))}</span>
        <select data-testid="com-orden"><option value="nuevos" data-i18n="makes.sort_new">${esc(t("makes.sort_new"))}</option><option value="votados" data-i18n="makes.sort_voted">${esc(t("makes.sort_voted"))}</option>
          <option value="estrellas" data-i18n="makes.sort_stars">${esc(t("makes.sort_stars"))}</option></select></label>
    </div>
    <ul class="com-lista" data-testid="com-lista"></ul>`;
  if (dentro) dentro.appendChild(sec); else pie.parentNode.insertBefore(sec, pie);
  const $ = (q) => sec.querySelector(q);
  let lista = [], coms = [], mias = new Map(), verTodas = false;
  const estrellasCom = montarEstrellas($("[data-testid=com-estrellas]"));

  // ----- subir
  const subidor = crearDialogoSubirMake({
    herramientaFija: herramienta,
    onSubido: () => cargar(),
  });
  $("[data-testid=makes-subir]").addEventListener("click", () => subidor.abrir({ estrellasIniciales: estrellasCom.valor }));
  $("[data-testid=com-foto]").addEventListener("click", () => subidor.abrir({ texto: $("[data-testid=com-texto]").value, estrellasIniciales: estrellasCom.valor }));

  // ----- comentar
  const errorCom = (m) => { $("[data-testid=com-error]").hidden = !m; $("[data-testid=com-error]").textContent = m || ""; };
  $("[data-testid=com-form]").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!snapshot().user) { openLogin(t("makes.login_comment")); return; }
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
    if (!snapshot().user) { openLogin(t("makes.login_vote")); return; }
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
      if (visor.vis.open && visor.vis.dataset.i !== undefined) abrir(+visor.vis.dataset.i);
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
  const visor = crearVisorMake({
    onVotar: (b) => votar(b),
    onCambio: () => cargar(),
  });
  function abrir(i) {
    const m = lista[i];
    if (!m) return;
    visor.vis.dataset.i = i;
    visor.abrir(m, mias);
  }

  // ----- la grilla y los comentarios
  function pintar() {
    const a = snapshot(), yo = a.user && a.user.id;
    const ul = $("[data-testid=makes-lista]");
    const ver = verTodas ? lista : lista.slice(0, POR_PAGINA);
    ul.innerHTML = lista.length ? ver.map((m, i) => `
      <li class="make${m.oculto ? " oculto" : ""}">
        <button type="button" data-i="${i}" data-testid="make-${i}" aria-label="${esc(t("makes.view_photo_of", { nombre: m.nombre }))}">
          <img src="${esc(m.miniUrl)}" alt="${esc(m.texto || t("makes.printed_by", { nombre: m.nombre }))}" loading="lazy">
          <span class="make-cara">${caraHTML(m.avatar, iniciales(m.nombre))}</span>
          <span class="make-pie"><strong>${esc(m.nombre)}</strong>${m.impresora ? `<span>${esc(m.impresora)}</span>` : ""}
            <span class="make-datos">${estrellasHTML(m.estrellas)}${m.likes ? `<span class="make-likes">👍 ${m.likes}</span>` : ""}</span></span>
          ${m.oculto ? `<span class="make-marca">${esc(t("makes.hidden_badge"))}</span>` : ""}
        </button>
      </li>`).join("")
      : `<li class="makes-vacia muted" data-testid="makes-vacia">${esc(t("makes.empty"))}</li>`;
    $("[data-testid=makes-mas]").hidden = verTodas || lista.length <= POR_PAGINA;
    $("[data-testid=makes-mas]").textContent = t("makes.see_all_n", { n: lista.length });
    $("[data-testid=makes-fotos-n]").textContent = lista.length ? `(${lista.length === 1 ? t("makes.photos_one") : t("makes.photos_many", { n: lista.length })})` : "";
    $("[data-testid=makes-n]").textContent = lista.length + coms.length ? `(${lista.length + coms.length})` : "";
    const p = promedio([...lista, ...coms]);
    const pr = $("[data-testid=makes-promedio]");
    pr.hidden = !p;
    if (p) pr.innerHTML = `${estrellasHTML(Math.round(p.prom), false)} <strong>${fmtNum(p.prom, { minimumFractionDigits: 1, maximumFractionDigits: 1 })}</strong>
      <span class="muted">· ${p.n === 1 ? t("makes.reviews_one") : t("makes.reviews_many", { n: p.n })}</span>`;
    pintarComs(yo);
  }
  function pintarComs(yo = (snapshot().user || {}).id) {
    const solo = $("[data-testid=com-solo-makes]").checked, orden = $("[data-testid=com-orden]").value;
    // los makes con texto también son opiniones, con su foto (en "Sólo makes", todos)
    let items = [...(solo ? [] : coms.map((c) => ({ tipo: "comentario", x: c }))),
      ...lista.map((m, i) => ({ tipo: "make", x: m, i })).filter((o) => o.x.texto || solo)];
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
          ${o.tipo === "make" ? `<button type="button" class="com-foto" data-i="${o.i}" aria-label="${esc(t("makes.view_photo"))}"><img src="${esc(x.miniUrl)}" alt="" loading="lazy"></button>` : ""}
          ${x.oculto ? `<p class="makes-oculto">${esc(t("makes.hidden_comment"))}</p>` : ""}
          <div class="com-acc">${votosHTML(o.tipo, x, mias.get(o.tipo + ":" + x.id), mio)}
            ${o.tipo === "comentario" && a.user && !mio ? `<button type="button" class="link small" data-com="denunciar" data-id="${x.id}" data-testid="com-denunciar">${esc(t("makes.report"))}</button>` : ""}
            ${o.tipo === "comentario" && (mio || admin) ? `<button type="button" class="link small" data-com="borrar" data-id="${x.id}" data-testid="com-borrar">${esc(t("common.delete"))}</button>` : ""}
          </div>
        </div>
      </li>`;
    }).join("") : `<li class="makes-vacia muted" data-testid="com-vacio">${esc(t("makes.empty_coms"))}</li>`;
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
    if (!confirmar(b, acc === "borrar" ? t("makes.confirm_delete") : t("makes.confirm_report"))) return;
    try {
      await datos[acc === "borrar" ? "borrarComentario" : "denunciarComentario"](x);
      if (acc === "denunciar") b.replaceWith(Object.assign(document.createElement("span"), { className: "muted small", textContent: t("makes.report_thanks_com") }));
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
  onLang(() => {
    $("#makes-subtitulo").textContent = t("makes.subtitle", { tool: t("makes.tool_" + herramienta) });
    if (!sec.hidden) pintar();
  });
  return { recargar: cargar, get lista() { return lista; }, get comentarios() { return coms; } };
}
