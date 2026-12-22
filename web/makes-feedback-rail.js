// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Rail lateral de Feedback e Ideas en makes.html: respeta RLS (solo consulta feedback con
// sesión iniciada), sincroniza con el modal vía motorcito:feedback-cambio y maneja timeout CUE-017.
import { onAuth, snapshot } from "./auth.js";
import { openLogin } from "./auth-ui.js";
import {
  datos as fbDatos,
  abrirFeedback,
  tipoLabel,
  herrLabel,
  ESPERA_MS,
} from "./feedback.js";
import { t, onLang, fmtFechaRel } from "./i18n.js";
import { mostrarToast } from "./shell.js";

const MAX_ITEMS = 6;
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function claseTipo(tipo) {
  if (tipo === "idea") return "bg-info-soft border-info-soft text-info-text";
  if (tipo === "error") return "bg-error-soft border-error-soft text-error-text";
  return "bg-panel border-border text-text-muted";
}

function infoEstado(estado) {
  if (estado === "resuelto") {
    return {
      cls: "bg-success-soft border-success-soft text-success-text",
      label: t("makespage.fb_status_resolved"),
    };
  }
  return {
    cls: "bg-warning-soft border-warning-soft text-warning-text",
    label: t("makespage.fb_status_open"),
  };
}

export function montarFeedbackRail(host) {
  if (!host) return;

  let ordenActual = "votadas";
  let items = [];
  let cargando = false;
  let estadoError = null;
  let cargaSeq = 0;
  let ultimoUsuario = null;

  function ordenar(lista) {
    const copia = [...lista];
    copia.sort((a, b) => {
      if (ordenActual === "recientes") {
        return String(b.creado || "").localeCompare(String(a.creado || ""));
      }
      return (b.votos || 0) - (a.votos || 0) || String(b.creado || "").localeCompare(String(a.creado || ""));
    });
    return copia;
  }

  function renderLista() {
    if (cargando && !items.length) {
      return `<p class="text-xs text-text-muted m-0 py-2" role="status">${esc(t("common.loading"))}</p>`;
    }
    if (estadoError) {
      const msg = estadoError === "tarde" ? t("fb.timeout") : t("makespage.fb_error");
      return `<div role="alert" class="rounded-md border border-error-soft bg-error-soft p-3 grid gap-2.5">
        <p class="text-xs font-medium text-error-text m-0">${esc(msg)}</p>
        <button type="button" data-testid="fb-rail-reintentar"
          class="inline-flex items-center justify-center min-h-[44px] px-3 py-1.5 rounded-md bg-primary text-on-primary text-xs font-semibold border-0 cursor-pointer hover:bg-primary-hover focus-ring">${esc(t("makespage.fb_retry"))}</button>
      </div>`;
    }
    if (!items.length) {
      return `<p class="text-xs text-text-muted m-0 py-2">${esc(t("makespage.fb_empty"))}</p>`;
    }

    const visibles = ordenar(items).slice(0, MAX_ITEMS);
    return `<ul data-testid="fb-rail-lista" class="grid gap-2.5 list-none p-0 m-0">
      ${visibles.map((f) => {
        const est = infoEstado(f.estado);
        return `<li data-testid="fb-rail-item-${f.id}" class="rounded-md border border-border bg-canvas p-3 grid gap-2">
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="inline-flex items-center px-2 py-0.5 rounded-full border text-[11px] font-semibold ${claseTipo(f.tipo)}">${esc(tipoLabel(f.tipo))}</span>
            <span class="inline-flex items-center px-2 py-0.5 rounded-full border border-border bg-panel text-[11px] font-medium text-text-muted">${esc(herrLabel(f.herramienta))}</span>
            <span class="inline-flex items-center px-2 py-0.5 rounded-full border text-[11px] font-semibold ${est.cls}">${esc(est.label)}</span>
          </div>
          <p class="text-xs text-text m-0 line-clamp-2">${esc(f.texto)}</p>
          <div class="flex items-center justify-between gap-2 pt-1">
            <span class="text-[11px] text-text-muted truncate">${esc(fmtFechaRel(f.creado))}</span>
            <button type="button" data-votar-fb="${f.id}" data-testid="fb-rail-votar-${f.id}" aria-pressed="${!!f.yoVoto}"
              class="inline-flex items-center justify-center gap-1.5 shrink-0 min-h-[44px] min-w-[44px] px-3 rounded-md border text-xs font-semibold cursor-pointer focus-ring ${f.yoVoto ? "border-primary bg-primary text-on-primary hover:bg-primary-hover" : "border-border bg-input text-text hover:bg-hover"}">
              <span>${esc(t("fb.upvote"))}</span>
              <span class="font-mono tabular-nums">${f.votos || 0}</span>
            </button>
          </div>
        </li>`;
      }).join("")}
    </ul>`;
  }

  function pintar() {
    const a = snapshot();
    if (!a.configured) {
      host.hidden = true;
      host.innerHTML = "";
      return;
    }

    host.hidden = false;
    if (!a.user) {
      host.innerHTML = `<section data-testid="fb-rail" class="rounded-lg border border-border bg-panel p-4 grid gap-3">
        <h2 class="text-base font-bold text-text m-0">${esc(t("makespage.fb_title"))}</h2>
        <div data-testid="fb-rail-ingresar" class="rounded-md border border-border bg-canvas p-3.5 grid gap-3">
          <p class="text-xs text-text-muted m-0">${esc(t("makespage.fb_guest_desc"))}</p>
          <button type="button" data-testid="fb-rail-btn-ingresar"
            class="inline-flex items-center justify-center min-h-[44px] px-4 py-2 rounded-md bg-primary text-on-primary text-xs font-semibold border-0 cursor-pointer hover:bg-primary-hover focus-ring">${esc(t("makespage.fb_signin"))}</button>
        </div>
      </section>`;
      return;
    }

    host.innerHTML = `<section data-testid="fb-rail" class="rounded-lg border border-border bg-panel p-4 grid gap-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h2 class="text-base font-bold text-text m-0">${esc(t("makespage.fb_title"))}</h2>
        <select data-testid="fb-rail-orden" aria-label="${esc(t("makespage.fb_sort_aria"))}"
          class="min-h-[44px] px-2.5 rounded-md border border-border bg-input text-text text-xs font-medium focus-ring">
          <option value="votadas"${ordenActual === "votadas" ? " selected" : ""}>${esc(t("makespage.fb_sort_voted"))}</option>
          <option value="recientes"${ordenActual === "recientes" ? " selected" : ""}>${esc(t("makespage.fb_sort_recent"))}</option>
        </select>
      </div>
      ${renderLista()}
      <div class="grid gap-2 pt-2 border-t border-border">
        <button type="button" data-testid="fb-rail-publicar"
          class="inline-flex items-center justify-center min-h-[44px] px-4 py-2 rounded-md bg-primary text-on-primary text-xs font-semibold border-0 cursor-pointer hover:bg-primary-hover focus-ring">${esc(t("makespage.fb_publish"))}</button>
        <button type="button" data-testid="fb-rail-ver-todo"
          class="inline-flex items-center justify-center min-h-[44px] px-4 py-2 rounded-md border border-border bg-input text-text text-xs font-semibold cursor-pointer hover:bg-hover focus-ring">${esc(t("makespage.fb_see_all"))}</button>
      </div>
    </section>`;
  }

  async function cargar() {
    const a = snapshot();
    if (!a.configured || !a.user) return;
    const seq = ++cargaSeq;
    cargando = true;
    estadoError = null;
    if (!items.length) pintar();

    let tm;
    try {
      const reloj = new Promise((_, rej) => {
        tm = setTimeout(() => rej(new Error("tarde")), ESPERA_MS());
      });
      const lista = await Promise.race([fbDatos.listar(), reloj]);
      if (seq !== cargaSeq) return;
      items = Array.isArray(lista) ? lista : [];
      cargando = false;
      estadoError = null;
    } catch (err) {
      if (seq !== cargaSeq) return;
      cargando = false;
      estadoError = err && err.message === "tarde" ? "tarde" : "error";
    } finally {
      clearTimeout(tm);
    }
    pintar();
  }

  host.addEventListener("click", async (e) => {
    const btnIngresar = e.target.closest('[data-testid="fb-rail-btn-ingresar"]');
    if (btnIngresar) {
      openLogin(t("fb.login_why"));
      return;
    }
    const btnReintentar = e.target.closest('[data-testid="fb-rail-reintentar"]');
    if (btnReintentar) {
      cargar();
      return;
    }
    const btnModal = e.target.closest('[data-testid="fb-rail-publicar"], [data-testid="fb-rail-ver-todo"]');
    if (btnModal) {
      abrirFeedback();
      return;
    }
    const btnVoto = e.target.closest("[data-votar-fb]");
    if (btnVoto) {
      const item = items.find((x) => String(x.id) === String(btnVoto.dataset.votarFb));
      if (!item) return;
      btnVoto.disabled = true;
      try {
        await fbDatos.votar(item.id, !item.yoVoto);
      } catch (err) {
        btnVoto.disabled = false;
        mostrarToast((err && err.message) || t("makespage.toast_error"), "error");
      }
    }
  });

  host.addEventListener("change", (e) => {
    const sel = e.target.closest('[data-testid="fb-rail-orden"]');
    if (!sel) return;
    ordenActual = sel.value || "votadas";
    pintar();
  });

  document.addEventListener("motorcito:feedback-cambio", () => {
    const a = snapshot();
    if (a.configured && a.user) cargar();
  });

  onLang(() => {
    pintar();
  });

  onAuth((a) => {
    if (!a.configured || !a.user) {
      ++cargaSeq;
      items = [];
      cargando = false;
      estadoError = null;
      ultimoUsuario = null;
      pintar();
      return;
    }
    if (ultimoUsuario !== a.user.id) {
      ultimoUsuario = a.user.id;
      cargar();
    } else {
      pintar();
    }
  });
}
