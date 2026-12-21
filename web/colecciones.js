// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// "Mi colección" (Premium): guardar hasta 5 diseños por herramienta (los valores del
// generador, con un nombre y una miniatura) y volver a abrirlos. El botón vive en la barra
// del historial, sobre el visor. Con la cuenta gratis el botón muestra "Pro" y explica el plan.
import { onAuth, snapshot } from "./auth.js";
import { openLogin } from "./auth-ui.js";
import { pedirPremium } from "./premium.js";
import { MAX_DISENOS, listarDisenos, guardarDiseno, borrarDiseno } from "./planes.js";
import { t, onLang, fmtFecha } from "./i18n.js";

const esc = (tStr) => String(tStr ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/**
 * herramienta: id ("llaveros"); capturar(): {c, x} del generador; abrir(datos): los vuelve a poner
 * (y arma el modelo); viewer: para la miniatura; barra: dónde va el botón.
 */
export function montarColecciones({ herramienta, capturar, abrir, viewer, barra, alTaller = null }) {
  if (!herramienta || !barra) return null;
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "btn-coleccion";
  btn.dataset.testid = "btn-coleccion";
  const pintarBtn = () => {
    btn.title = t("col.btn_title", { n: MAX_DISENOS });
    btn.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true" width="15" height="15"><path d="M6 3h12v18l-6-4-6 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>
      ${esc(t("col.title_short"))} <span class="badge-pro" hidden>Pro</span>`;
  };
  pintarBtn();
  barra.appendChild(btn);

  let lista = [];
  const dlg = document.createElement("dialog");
  dlg.className = "modal coleccion";
  dlg.dataset.testid = "coleccion";
  dlg.setAttribute("aria-labelledby", "col-titulo");
  dlg.innerHTML = `
    <div class="modal-box">
      <button type="button" class="modal-x" aria-label="${esc(t("common.close"))}" data-close>×</button>
      <h2 id="col-titulo">${esc(t("col.modal_title", { tool: t("tool." + herramienta) }))} <span class="badge-pro">Pro</span></h2>
      <p class="muted" data-testid="col-conteo"></p>
      <form class="col-guardar" data-testid="col-form">
        <label class="visually-hidden" for="col-nombre">${esc(t("col.name_label"))}</label>
        <input id="col-nombre" data-testid="col-nombre" maxlength="60" placeholder="${esc(t("col.name_ph"))}" autocomplete="off">
        <button type="submit" class="primary" data-testid="col-guardar">${esc(t("col.save_current"))}</button>
      </form>
      <p class="col-error" data-testid="col-error" role="alert" hidden></p>
      <ul class="col-grilla" data-testid="col-lista"></ul>
    </div>`;
  document.body.appendChild(dlg);
  const $ = (s) => dlg.querySelector(s);
  dlg.querySelector("[data-close]").addEventListener("click", () => dlg.close());
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });

  const error = (m) => { $("[data-testid=col-error]").hidden = !m; $("[data-testid=col-error]").textContent = m || ""; };

  function pintar() {
    const n = lista.length;
    $("[data-testid=col-conteo]").textContent = t("col.count", { n, max: MAX_DISENOS });
    const lleno = n >= MAX_DISENOS;
    $("[data-testid=col-guardar]").disabled = lleno;
    $("#col-nombre").disabled = lleno;
    $("#col-nombre").placeholder = lleno ? t("col.name_full_ph") : t("col.name_ph");
    const fecha = (d) => fmtFecha(d, { day: "numeric", month: "short" });
    $("[data-testid=col-lista]").innerHTML = n ? lista.map((d, i) => `
      <li class="col-item" data-testid="col-item-${i}">
        ${d.miniatura ? `<img src="${esc(d.miniatura)}" alt="" width="160" height="90">` : `<span class="col-sin-foto" aria-hidden="true"></span>`}
        <div class="col-txt"><strong>${esc(d.nombre)}</strong><span class="muted small">${fecha(d.creado)}</span></div>
        <div class="col-acc">
          <button type="button" class="primary" data-abrir="${i}" data-testid="col-abrir-${i}">${esc(t("col.open"))}</button>
          ${alTaller ? `<button type="button" data-taller="${i}" data-testid="col-taller-${i}">${esc(t("col.to_taller"))}</button>` : ""}
          <button type="button" data-borrar="${i}" data-testid="col-borrar-${i}" aria-label="${esc(t("col.delete_aria", { nombre: d.nombre }))}">${esc(t("common.delete"))}</button>
        </div>
      </li>`).join("") : `<li class="col-vacia muted">${esc(t("col.empty"))}</li>`;
  }

  onLang(() => {
    const proHidden = btn.querySelector(".badge-pro")?.hidden;
    pintarBtn();
    if (btn.querySelector(".badge-pro")) btn.querySelector(".badge-pro").hidden = proHidden;
    dlg.querySelector("[data-close]").setAttribute("aria-label", t("common.close"));
    $("#col-titulo").innerHTML = `${esc(t("col.modal_title", { tool: t("tool." + herramienta) }))} <span class="badge-pro">Pro</span>`;
    dlg.querySelector('label[for="col-nombre"]').textContent = t("col.name_label");
    $("[data-testid=col-guardar]").textContent = t("col.save_current");
    pintar();
  });

  async function cargar() {
    error("");
    try { lista = await listarDisenos(herramienta); } catch (e) { lista = []; error(e.message); }
    pintar();
  }

  function miniatura() {
    try {
      const r = viewer && viewer.photo ? viewer.photo(320, 180, "image/jpeg") : null;
      return r && r.url ? r.url : "";
    } catch { return ""; }
  }

  $("[data-testid=col-form]").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    error("");
    const b = $("[data-testid=col-guardar]");
    b.disabled = true;
    try {
      await guardarDiseno(herramienta, $("#col-nombre").value, capturar(), miniatura());
      $("#col-nombre").value = "";
      await cargar();
    } catch (e) {
      error(e.message);
      b.disabled = lista.length >= MAX_DISENOS;
    }
  });
  $("[data-testid=col-lista]").addEventListener("click", async (ev) => {
    const a = ev.target.closest("[data-abrir]");
    const x = ev.target.closest("[data-borrar]");
    const tl = ev.target.closest("[data-taller]");
    if (tl && alTaller) {
      tl.disabled = true;
      error("");
      try { await alTaller(lista[+tl.dataset.taller].datos); dlg.close(); } catch (e) { error(e.message); tl.disabled = false; }
      return;
    }
    if (a) {
      dlg.close();
      abrir(lista[+a.dataset.abrir].datos);
    } else if (x) {
      const d = lista[+x.dataset.borrar];
      if (!d) return;
      error("");
      try { await borrarDiseno(d.id); } catch (e) { error(e.message); }
      await cargar();
    }
  });

  btn.addEventListener("click", async () => {
    const a = snapshot();
    if (a.configured && !a.user) { openLogin(t("col.login_why")); return; }
    if (!a.perms.premium) {
      pedirPremium("", a, t("col.premium_msg", { n: MAX_DISENOS }));
      return;
    }
    await cargar();
    dlg.showModal();
    if (lista.length < MAX_DISENOS) $("#col-nombre").focus();
  });
  onAuth((a) => {
    btn.hidden = !a.configured;                          // sin cuentas no hay dónde guardar
    btn.querySelector(".badge-pro").hidden = !!a.perms.premium;
  });

  return { abrirDialogo: () => btn.click(), get lista() { return lista; } };
}
