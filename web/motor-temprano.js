// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// El motor (Pyodide, ~13 MB) arranca desde el <head> de cada generador, con un script
// mínimo, sin esperar a que bajen y se ejecuten three.js y el resto de los módulos (eso
// demoraba ~2,5 s el arranque). Acá la página toma ese worker y repite los avisos de
// progreso que llegaron antes de que la pantalla de carga estuviera escuchando.
//
// En el <head> de cada generador va el script que crea window.__motor = { url, pasos, w }.
//
// Cancelar (WEB-042): la página habla con un "motor" que envuelve al Worker. Mientras hay una
// generación en curso, el cartel de "Calculando…" muestra «Cancelar»: corta el worker (Python no
// se puede interrumpir de otra forma sin cabeceras COOP/COEP, que GitHub Pages no manda),
// levanta uno nuevo con la misma URL y responde los pedidos pendientes con «cancelado». La pieza
// anterior queda en el visor y el próximo pedido espera a que el motor nuevo esté listo.
import { t } from "./i18n.js";

export const CANCELADO = "__cancelado__";

class Motor {
  constructor(w, url) {
    this.url = url;
    this.w = w;
    this.escuchas = [];                       // [tipo, fn, opciones] para volver a enganchar
    this._onmessage = null;
    this._onerror = null;
    this.enCurso = new Map();                 // id -> tipo de pedido
    this.cancelados = 0;
    this._enganchar(w);
  }
  _enganchar(w) {
    w.addEventListener("message", (ev) => {
      const id = ev.data && ev.data.id;
      if (id != null) this.enCurso.delete(id);
      this._cambio();
    });
    for (const [tipo, fn, op] of this.escuchas) w.addEventListener(tipo, fn, op);
    if (this._onmessage) w.onmessage = this._onmessage;
    if (this._onerror) w.onerror = this._onerror;
  }
  set onmessage(fn) { this._onmessage = fn; this.w.onmessage = fn; }
  get onmessage() { return this._onmessage; }
  set onerror(fn) { this._onerror = fn; this.w.onerror = fn; }
  get onerror() { return this._onerror; }
  addEventListener(tipo, fn, op) { this.escuchas.push([tipo, fn, op]); this.w.addEventListener(tipo, fn, op); }
  removeEventListener(tipo, fn, op) {
    this.escuchas = this.escuchas.filter((e) => e[0] !== tipo || e[1] !== fn);
    this.w.removeEventListener(tipo, fn, op);
  }
  dispatchEvent(ev) { return this.w.dispatchEvent(ev); }
  postMessage(msg, transfer) {
    if (msg && msg.id != null) this.enCurso.set(msg.id, msg.type || "");
    this._cambio();
    return transfer ? this.w.postMessage(msg, transfer) : this.w.postMessage(msg);
  }
  terminate() { this.w.terminate(); }
  // hay algo para cancelar: un pedido que no sea el arranque
  get cancelable() { return [...this.enCurso.values()].some((tipo) => tipo !== "init"); }
  cancelar() {
    if (!this.cancelable) return false;
    const ids = [...this.enCurso.keys()];
    this.enCurso.clear();
    this.w.terminate();
    this.w = new Worker(this.url);
    this._enganchar(this.w);
    this.cancelados++;
    // los pedidos que esperaban se resuelven con error «cancelado», como si los hubiera contestado el motor
    const responder = this._onmessage;
    for (const id of ids) {
      const ev = new MessageEvent("message", { data: { id, ok: false, error: t("gen.cancelled") } });
      if (responder) responder.call(this, ev);
    }
    this._cambio();
    return true;
  }
  _cambio() { if (this.alCambiar) this.alCambiar(this.cancelable); }
}

// el botón «Cancelar» dentro del cartel de "Calculando…" (#busy) del generador
function montarCancelar(motor) {
  const busy = document.getElementById("busy");
  if (!busy || busy.querySelector("[data-testid=cancelar-generacion]")) return;
  const b = document.createElement("button");
  b.type = "button";
  b.className = "busy-cancelar";
  b.dataset.testid = "cancelar-generacion";
  b.textContent = t("gen.cancel");
  b.hidden = true;
  busy.appendChild(b);
  const estado = document.querySelector("[data-testid=estado]");
  // la página marca el pedido cancelado como error ("Error: Generación cancelada…") cuando le toca,
  // que puede ser varias vueltas después: mientras dure, ese mensaje se reescribe neutro
  let neutro = null;
  const limpiar = () => {
    if (!estado) return;
    const msg = t("gen.cancelled");
    if (estado.textContent.includes(msg) && (estado.textContent !== msg || /\berr\b/.test(estado.className))) {
      estado.textContent = msg;
      estado.className = "status";
    }
  };
  b.addEventListener("click", () => {
    if (!motor.cancelar()) return;
    b.hidden = true;
    if (estado && !neutro) {
      neutro = new MutationObserver(limpiar);
      neutro.observe(estado, { childList: true, characterData: true, subtree: true, attributes: true, attributeFilter: ["class"] });
    }
    limpiar();
    setTimeout(limpiar, 0);
  });
  motor.alCambiar = (puede) => { b.hidden = !puede; b.textContent = t("gen.cancel"); };
}

export function tomarWorker(url) {
  const m = window.__motor;
  window.__motor = null;
  const w = m && m.w && m.url === url ? m.w : new Worker(url);
  const pasos = (m && m.pasos) || [];
  if (m) m.pasos = null;                      // primero se corta el registro: si no, se repetiría solo
  const motor = new Motor(w, url);
  window.__motorActual = motor;
  const montar = () => montarCancelar(motor);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", montar, { once: true });
  else montar();
  // los que escuchan se enganchan en esta misma vuelta; después se reproducen los avisos
  setTimeout(() => {
    for (const paso of pasos) w.dispatchEvent(new MessageEvent("message", { data: { type: "progreso", paso } }));
  }, 0);
  return motor;
}
