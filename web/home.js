// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// Inicio: catálogo (desde herramientas.js) con buscador y filtros, menú del celular,
// planes, pop-ups de cada herramienta y la cuenta (auth-ui.js, con el tema).
import { mountAccount, openLogin } from "./auth-ui.js";
import { onAuth } from "./auth.js";
import { HERRAMIENTAS, NECESIDADES, REDES } from "./herramientas.js";
import { buscar, indexar } from "./buscador.js";
import { LIMITE_DIARIO } from "./planes.js";

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const ico = (id) => `<svg class="tb-ico" aria-hidden="true"><use href="#i-${id}"/></svg>`;

// ------------------------------------------------------------------ catálogo
// "¿Qué querés crear?": tarjetas de producto terminado. La foto y el título abren el editor;
// "Ver detalles" abre el pop-up (y al cerrarlo el foco vuelve al botón). Los filtros son por
// necesidad (una herramienta puede tener varias) y el buscador está en buscador.js.
const nec = Object.fromEntries(NECESIDADES.map((n) => [n.id, n]));
const porId = Object.fromEntries(HERRAMIENTAS.map((h) => [h.id, h]));
const indices = HERRAMIENTAS.map((h) => indexar(h, { necesidades: (h.necesidades || []).map((n) => nec[n]?.nombre) }));
window.__buscador = { buscar: (q, f = "todos") => buscar(q, indices, f), porId };

function tarjeta(h, i) {
  const titulo = h.producto || h.corto;
  const etiqueta = h.etiqueta || { texto: "" };
  return `
    <li class="tb-card" data-id="${h.id}" data-testid="card-${h.id}">
      <a class="tb-card-foto" href="${h.ruta}" tabindex="-1" aria-hidden="true" data-testid="foto-${h.id}">
        <img src="${h.imagen}" srcset="${h.imagen} 600w, ${h.imagen2x} 1200w" sizes="(max-width: 640px) 92vw, (max-width: 1180px) 46vw, 440px"
          alt="${esc(h.alt)}" width="600" height="338" ${i > 2 ? 'loading="lazy"' : ""} decoding="async"
          data-etiqueta="${esc(etiqueta.texto)}" data-testid="${h.testImagen}">
      </a>
      <div class="tb-card-cuerpo">
        <h3><a href="${h.ruta}" class="tb-card-tit" data-testid="ir-${h.id}">${esc(titulo)}</a></h3>
        <p class="tb-card-desc">${esc(h.descripcion)}</p>
        ${h.personaliza ? `<p class="tb-card-pers"><span class="tb-sr">Personalizás: </span>${h.personaliza.map((x) => `<span>${esc(x)}</span>`).join("")}</p>` : ""}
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
  $("#tb-pie-herr").innerHTML = HERRAMIENTAS.map((h) => `<a href="${h.ruta}">${esc(h.nombre)}</a>`).join("");
  $("#tb-redes").innerHTML = REDES.map((r) => `
    <a class="tb-red" href="${r.url}" target="_blank" rel="noopener noreferrer" data-testid="red-${r.id}">${ico(r.id)}
      <span><strong>${esc(r.nombre)}</strong> ${esc(r.usuario)}</span><span class="tb-sr"> (abre en otra pestaña)</span></a>`).join("");
  $("#tb-ejemplos").innerHTML = ["llavero", "maceta", "topper", "mascota"].map((q) =>
    `<button type="button" class="tb-ejemplo" data-q="${q}" data-testid="ejemplo-${q}">${q}</button>`).join("");
  for (const el of document.querySelectorAll("[data-limite]")) el.textContent = String(LIMITE_DIARIO);
}

let categoria = "todos";
let ultimo = { resultados: [], fuera: [], sugerencias: [] };
function filtrar() {
  const q = $("#tb-q").value;
  const r = buscar(q, indices, categoria);
  ultimo = r;
  const orden = new Map(r.resultados.map((id, i) => [id, i]));
  const grilla = $("#tb-grilla");
  // los resultados en su orden de relevancia (los demás quedan ocultos)
  for (const id of [...r.resultados, ...HERRAMIENTAS.map((h) => h.id).filter((id) => !orden.has(id))]) {
    const li = grilla.querySelector(`[data-id="${id}"]`);
    li.hidden = !orden.has(id);
    grilla.appendChild(li);
  }
  const n = r.resultados.length;
  $("#tb-n").textContent = String(n);
  $("#tb-n-txt").textContent = n === 1 ? "producto" : "productos";
  for (const b of document.querySelectorAll(".tb-filtro")) b.setAttribute("aria-pressed", String(b.dataset.cat === categoria));
  // coinciden, pero el filtro los tapa
  const fuera = n === 0 && r.fuera.length > 0;
  $("#tb-fuera").hidden = !fuera;
  if (fuera) $("#tb-fuera-txt").textContent = `Hay ${r.fuera.length === 1 ? "1 producto" : r.fuera.length + " productos"} con «${q.trim()}» fuera de «${nec[categoria]?.nombre}».`;
  // sugerencias: sirven para lo buscado, aparte de las coincidencias
  const sug = r.sugerencias.filter((id) => categoria === "todos" || porId[id].necesidades.includes(categoria) || n === 0);
  $("#tb-sugeridos").hidden = !sug.length;
  $("#tb-sug-tit").textContent = n ? "También te puede servir" : `Para «${q.trim()}» te puede servir`;
  $("#tb-sug-lista").innerHTML = sug.map((id) => `<li><a href="${porId[id].ruta}" data-testid="sugerencia-${id}">${esc(porId[id].producto || porId[id].corto)}${ico("flecha")}</a></li>`).join("");
  $("#tb-vacio").hidden = n > 0 || fuera || sug.length > 0;
  guardarEstado();
}

// al volver del editor (Atrás) se recuperan la búsqueda, el filtro y la posición
const CLAVE = "tb-catalogo";
function guardarEstado() {
  try { sessionStorage.setItem(CLAVE, JSON.stringify({ q: $("#tb-q").value, f: categoria, y: Math.round(scrollY) })); } catch {}
}
function recuperarEstado() {
  let e = null;
  try { e = JSON.parse(sessionStorage.getItem(CLAVE) || "null"); } catch {}
  if (!e) return false;
  $("#tb-q").value = e.q || "";
  categoria = nec[e.f] ? e.f : "todos";
  return e;
}

// ------------------------------------------------------------------ menú del celular
function menu() {
  const head = $(".tb-nav"), btn = $(".tb-hamb");
  const set = (abierto) => {
    head.dataset.abierto = String(abierto);
    btn.setAttribute("aria-expanded", String(abierto));
    btn.querySelector("use").setAttribute("href", abierto ? "#i-cerrar" : "#i-menu");
    btn.querySelector(".tb-sr").textContent = abierto ? "Cerrar menú" : "Abrir menú";
  };
  btn.addEventListener("click", () => set(head.dataset.abierto !== "true"));
  $("#tb-menu").addEventListener("click", (e) => { if (e.target.closest("a")) set(false); });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && head.dataset.abierto === "true") { set(false); btn.focus(); }
  });
  matchMedia("(min-width: 1241px)").addEventListener("change", (m) => { if (m.matches) set(false); });
}

// ------------------------------------------------------------------ planes
// Con cuentas: "Crear cuenta gratis" abre el registro (o, con la sesión iniciada, lleva a
// las herramientas). Sin cuentas configuradas todo es libre: "Empezar gratis".
function planes() {
  const cta = $("#tb-plan-gratis-cta");
  const txt = cta.firstChild;
  let registro = false;
  onAuth((a) => {
    registro = a.configured && !a.user;
    txt.textContent = registro ? "Crear cuenta gratis" : "Empezar gratis";
  });
  cta.addEventListener("click", (e) => {
    if (!registro) return;
    e.preventDefault();
    openLogin("Creá tu cuenta gratis para descargar los archivos.", "up");
  });
}

// ------------------------------------------------------------------ pop-ups
function modales() {
  for (const d of document.querySelectorAll("dialog.modal")) {
    d.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", () => d.close()));
    d.addEventListener("click", (e) => { if (e.target === d) d.close(); });
  }
  $("#tb-grilla").addEventListener("click", (e) => {
    const b = e.target.closest("[data-modal]");
    if (!b) return;
    const d = document.getElementById(b.dataset.modal);
    d.showModal();
    d.addEventListener("close", () => b.focus(), { once: true });     // el foco vuelve a "Ver detalles"
  });
  // los pop-ups se abren sólo al tocar una tarjeta: al entrar se ve la página, sin nada encima
}

// ------------------------------------------------------------------ aparición
// El contenido se ve siempre; si hay movimiento, entra con un desplazamiento corto.
function aparicion() {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) return;
  const io = new IntersectionObserver((es) => {
    for (const e of es) if (e.isIntersecting) { e.target.classList.add("tb-visto"); io.unobserve(e.target); }
  }, { rootMargin: "0px 0px -8% 0px" });
  document.querySelectorAll(".tb-card, .tb-ben li, .tb-pasos li").forEach((el, i) => {
    if (el.getBoundingClientRect().top > innerHeight) {
      el.classList.add("tb-entra");
      el.style.setProperty("--tb-retraso", `${(i % 4) * 70}ms`);
      io.observe(el);
    }
  });
}

armarCatalogo();
const previo = recuperarEstado();
filtrar();
if (previo && previo.y) requestAnimationFrame(() => scrollTo(0, previo.y));
$("#tb-q").addEventListener("input", filtrar);
$("#tb-filtros").addEventListener("click", (e) => {
  const b = e.target.closest(".tb-filtro");
  if (!b) return;
  categoria = b.dataset.cat;
  filtrar();
});
$("#tb-limpiar").addEventListener("click", () => {
  $("#tb-q").value = "";
  categoria = "todos";
  filtrar();
  $("#tb-q").focus();
});
$("#tb-ver-todos").addEventListener("click", () => { categoria = "todos"; filtrar(); $("#tb-grilla a.tb-card-tit")?.focus(); });
$("#tb-ejemplos").addEventListener("click", (e) => {
  const b = e.target.closest("[data-q]");
  if (!b) return;
  $("#tb-q").value = b.dataset.q;
  categoria = "todos";
  filtrar();
});
// la posición se guarda al irse (a un editor o a otra página)
addEventListener("pagehide", guardarEstado);
let tScroll = 0;
addEventListener("scroll", () => { clearTimeout(tScroll); tScroll = setTimeout(guardarEstado, 200); }, { passive: true });
$("#tb-anio").textContent = String(new Date().getFullYear());
menu();
planes();
modales();
aparicion();
mountAccount($("#account"));

// ------------------------------------------------------------------ precarga del motor
// Mientras la persona mira el inicio, se bajan en segundo plano Python (Pyodide) y three.js:
// al entrar a cualquier generador ya están en la caché y sólo falta iniciarlos. No se hace
// con "ahorro de datos" ni en conexiones lentas.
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
