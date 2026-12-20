// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Explorar: catálogo directo (desde herramientas.js) con App Shell, buscador, filtros por
// necesidad, ordenamiento, recientes, modales de herramientas y precarga del motor.
import { onAuth } from "./auth.js";
import { buscar, indexar } from "./buscador.js";
import { HERRAMIENTAS, NECESIDADES, REDES } from "./herramientas.js";
import { registrarReciente } from "./impresoras.js";
import { MAX_DISENOS_TOTAL, listarTodosLosDisenos } from "./planes.js";
import { montarShell } from "./shell.js";

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const ico = (id) => `<svg class="tb-ico" aria-hidden="true"><use href="#i-${id}"/></svg>`;

// ------------------------------------------------------------------ catálogo
const nec = Object.fromEntries(NECESIDADES.map((n) => [n.id, n]));
const porId = Object.fromEntries(HERRAMIENTAS.map((h) => [h.id, h]));
const indices = HERRAMIENTAS.map((h) => indexar(h, { necesidades: (h.necesidades || []).map((n) => nec[n]?.nombre) }));
window.__buscador = { buscar: (q, f = "todos") => buscar(q, indices, f), porId };

function tarjeta(h, i) {
  const titulo = h.producto || h.corto;
  const etiqueta = h.etiqueta || { texto: "" };
  const chips = [...(h.personaliza || []).slice(0, 3), ...(h.tags || []).slice(0, 2)];
  return `
    <li class="tb-card" data-id="${h.id}" data-testid="card-${h.id}">
      <a class="tb-card-foto aspect-video" href="${h.ruta}" tabindex="-1" aria-hidden="true" data-testid="foto-${h.id}">
        <img src="${h.imagen}" srcset="${h.imagen} 600w, ${h.imagen2x} 1200w" sizes="(max-width: 640px) 92vw, (max-width: 1180px) 46vw, 440px"
          alt="${esc(h.alt)}" width="600" height="338" ${i > 2 ? 'loading="lazy"' : ""} decoding="async"
          data-etiqueta="${esc(etiqueta.texto)}" data-testid="${h.testImagen}">
      </a>
      <div class="tb-card-cuerpo">
        <h3><a href="${h.ruta}" class="tb-card-tit" data-testid="ir-${h.id}">${esc(titulo)}</a></h3>
        <p class="tb-card-desc">${esc(h.descripcion)}</p>
        ${chips.length ? `<p class="tb-card-pers"><span class="tb-sr">Personalizás: </span>${chips.map((x) => `<span class="font-mono text-[11px]">${esc(x)}</span>`).join("")}</p>` : ""}
        <div class="tb-card-pie">
          <a class="tb-btn tb-btn-primario tb-card-accion" href="${h.ruta}" data-testid="accion-${h.id}">${esc(h.accion || "Abrir")}${ico("flecha")}</a>
          <button type="button" class="tb-btn tb-card-det" data-testid="tool-${h.id}" aria-haspopup="dialog" data-modal="${h.modal}">Ver detalles<span class="tb-sr">: ${esc(h.nombre)}</span></button>
        </div>
      </div>
    </li>`;
}

function armarCatalogo() {
  $("#tb-grilla").innerHTML = HERRAMIENTAS.map(tarjeta).join("");
  $("#tb-filtros").innerHTML = [{ id: "todos", nombre: "Todos", icono: "todas" }, ...NECESIDADES].map((c) => `
    <button type="button" class="tb-filtro" data-cat="${c.id}" aria-pressed="${c.id === "todos"}" data-testid="filtro-${c.id}">${ico(c.icono)}${esc(c.nombre)}</button>`).join("");
  $("#tb-redes").innerHTML = REDES.map((r) => `
    <a class="tb-red" href="${r.url}" target="_blank" rel="noopener noreferrer" data-testid="red-${r.id}">${ico(r.id)}
      <span><strong>${esc(r.nombre)}</strong> ${esc(r.usuario)}</span><span class="tb-sr"> (abre en otra pestaña)</span></a>`).join("");
  $("#tb-ejemplos").innerHTML = ["llavero", "maceta", "topper", "mascota"].map((q) =>
    `<button type="button" class="tb-ejemplo" data-q="${q}" data-testid="ejemplo-${q}">${q}</button>`).join("");
}

let categoria = "todos";
let ordenActual = "relevancia";

function ordenarIds(ids) {
  if (ordenActual === "relevancia") return ids;
  const nombre = (id) => (porId[id]?.producto || porId[id]?.corto || "").toLowerCase();
  const copia = [...ids];
  if (ordenActual === "az") return copia.sort((a, b) => nombre(a).localeCompare(nombre(b), "es"));
  if (ordenActual === "za") return copia.sort((a, b) => nombre(b).localeCompare(nombre(a), "es"));
  if (ordenActual === "categoria") {
    return copia.sort((a, b) => (porId[a]?.categoria || "").localeCompare(porId[b]?.categoria || "", "es")
      || nombre(a).localeCompare(nombre(b), "es"));
  }
  return copia;
}

function filtrar() {
  const inputQ = $("#tb-q");
  const q = inputQ ? inputQ.value : "";
  const r = buscar(q, indices, categoria);
  const ordenadas = q.trim() ? r.resultados : ordenarIds(r.resultados);
  const orden = new Map(ordenadas.map((id, i) => [id, i]));
  const grilla = $("#tb-grilla");

  for (const id of [...ordenadas, ...HERRAMIENTAS.map((h) => h.id).filter((id) => !orden.has(id))]) {
    const li = grilla.querySelector(`[data-id="${id}"]`);
    if (!li) continue;
    li.hidden = !orden.has(id);
    grilla.appendChild(li);
  }

  const n = r.resultados.length;
  $("#tb-n").textContent = String(n);
  $("#tb-n-txt").textContent = n === 1 ? "producto" : "productos";
  for (const b of document.querySelectorAll(".tb-filtro")) {
    b.setAttribute("aria-pressed", String(b.dataset.cat === categoria));
  }

  const fuera = n === 0 && r.fuera.length > 0;
  $("#tb-fuera").hidden = !fuera;
  if (fuera) {
    $("#tb-fuera-txt").textContent = `Hay ${r.fuera.length === 1 ? "1 producto" : r.fuera.length + " productos"} con «${q.trim()}» fuera de «${nec[categoria]?.nombre}».`;
  }

  const sug = r.sugerencias.filter((id) => categoria === "todos" || porId[id].necesidades.includes(categoria) || n === 0);
  $("#tb-sugeridos").hidden = !sug.length;
  $("#tb-sug-tit").textContent = n ? "También te puede servir" : `Para «${q.trim()}» te puede servir`;
  $("#tb-sug-lista").innerHTML = sug.map((id) => `<li><a href="${porId[id].ruta}" data-testid="sugerencia-${id}">${esc(porId[id].producto || porId[id].corto)}${ico("flecha")}</a></li>`).join("");
  $("#tb-vacio").hidden = n > 0 || fuera || sug.length > 0;
  guardarEstado();
}

// ------------------------------------------------------------------ estado en sessionStorage
const CLAVE = "tb-catalogo";
const ORDENES_VALIDOS = new Set(["relevancia", "az", "za", "categoria"]);

function guardarEstado() {
  const q = $("#tb-q") ? $("#tb-q").value : "";
  try {
    sessionStorage.setItem(CLAVE, JSON.stringify({ q, f: categoria, ord: ordenActual, y: Math.round(scrollY) }));
  } catch {}
}

function recuperarEstado() {
  const paramQ = new URLSearchParams(location.search).get("q");
  let e = null;
  try { e = JSON.parse(sessionStorage.getItem(CLAVE) || "null"); } catch {}
  if (paramQ !== null) {
    if ($("#tb-q")) $("#tb-q").value = paramQ;
    categoria = "todos";
    ordenActual = "relevancia";
    return { y: 0 };
  }
  if (!e) return false;
  if ($("#tb-q")) $("#tb-q").value = e.q || "";
  categoria = nec[e.f] ? e.f : "todos";
  ordenActual = ORDENES_VALIDOS.has(e.ord) ? e.ord : "relevancia";
  if ($("#tb-orden")) $("#tb-orden").value = ordenActual;
  return e;
}

// ------------------------------------------------------------------ pop-ups de herramientas
function modales() {
  for (const d of document.querySelectorAll("dialog.modal")) {
    d.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", () => d.close()));
    d.addEventListener("click", (e) => { if (e.target === d) d.close(); });
  }
  $("#tb-grilla").addEventListener("click", (e) => {
    const b = e.target.closest("[data-modal]");
    if (!b) return;
    const d = document.getElementById(b.dataset.modal);
    if (!d) return;
    d.showModal();
    d.addEventListener("close", () => b.focus(), { once: true });
  });
}

// ------------------------------------------------------------------ inicio
const shell = montarShell({
  paginaActiva: "explorar",
  onBuscar: () => filtrar(),
});

armarCatalogo();
const previo = recuperarEstado();
filtrar();
if (previo && previo.y) requestAnimationFrame(() => scrollTo(0, previo.y));

$("#tb-filtros").addEventListener("click", (e) => {
  const b = e.target.closest(".tb-filtro");
  if (!b) return;
  categoria = b.dataset.cat;
  filtrar();
});

$("#tb-orden").addEventListener("change", (e) => {
  ordenActual = ORDENES_VALIDOS.has(e.target.value) ? e.target.value : "relevancia";
  filtrar();
});

$("#tb-grilla").addEventListener("click", (e) => {
  const enlace = e.target.closest("a[href]");
  if (!enlace) return;
  const card = enlace.closest("[data-id]");
  if (card && porId[card.dataset.id]) {
    registrarReciente(card.dataset.id);
    shell.refrescarRecientes();
  }
});

$("#tb-limpiar").addEventListener("click", () => {
  if ($("#tb-q")) $("#tb-q").value = "";
  categoria = "todos";
  ordenActual = "relevancia";
  if ($("#tb-orden")) $("#tb-orden").value = "relevancia";
  filtrar();
  $("#tb-q")?.focus();
});

$("#tb-ver-todos").addEventListener("click", () => {
  categoria = "todos";
  filtrar();
  $("#tb-grilla a.tb-card-tit")?.focus();
});

$("#tb-ejemplos").addEventListener("click", (e) => {
  const b = e.target.closest("[data-q]");
  if (!b) return;
  if ($("#tb-q")) $("#tb-q").value = b.dataset.q;
  categoria = "todos";
  filtrar();
});

addEventListener("pagehide", guardarEstado);
let tScroll = 0;
addEventListener("scroll", () => { clearTimeout(tScroll); tScroll = setTimeout(guardarEstado, 200); }, { passive: true });
$("#tb-anio").textContent = String(new Date().getFullYear());
modales();

onAuth((a) => {
  const res = $("#tb-col-resumen");
  if (!res) return;
  if (!a.configured || !a.user || !a.perms.premium) {
    res.hidden = true;
    return;
  }
  listarTodosLosDisenos().then((lista) => {
    if (!res.isConnected) return;
    res.textContent = `${lista.length}/${MAX_DISENOS_TOTAL}`;
    res.hidden = false;
  }).catch(() => {});
});

// ------------------------------------------------------------------ precarga del motor
const PRECARGA = ["vendor/pyodide/pyodide.js", "vendor/pyodide/pyodide.asm.js", "vendor/pyodide/pyodide.asm.wasm",
  "vendor/pyodide/python_stdlib.zip", "vendor/pyodide/pyodide-lock.json", "vendor/three/three.module.js"];
function precargarMotor() {
  const c = navigator.connection;
  if (c && (c.saveData || /(^|-)2g|3g/.test(c.effectiveType || ""))) return;
  for (const href of PRECARGA) {
    if (document.querySelector(`link[rel=prefetch][href="${href}"]`)) continue;
    const l = Object.assign(document.createElement("link"), { rel: "prefetch", href });
    document.head.appendChild(l);
  }
}
window.__precargaMotor = PRECARGA;
const enCalma = window.requestIdleCallback || ((f) => setTimeout(f, 1500));
if (document.readyState === "complete") enCalma(precargarMotor);
else window.addEventListener("load", () => enCalma(precargarMotor), { once: true });
