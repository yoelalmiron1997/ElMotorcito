// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// Funciones Premium (cuenta Pro): el render (Foto) y el PDF con consideraciones de
// impresión. Con una cuenta gratis el botón muestra "Pro" y al tocarlo explica el plan.
import { onAuth } from "./auth.js";
import { openLogin } from "./auth-ui.js";
import { t } from "./i18n.js";

const INSTAGRAM = "https://www.instagram.com/elmotorcito3d/";
let dlg = null;

function dialogo() {
  if (dlg) dlg.remove();
  dlg = document.createElement("dialog");
  dlg.className = "modal";
  dlg.dataset.testid = "premium";
  dlg.innerHTML = `
    <div class="modal-box">
      <button type="button" class="modal-x" aria-label="${t("common.close")}" data-close>×</button>
      <h2>Premium <span class="badge-pro">Pro</span></h2>
      <p id="premium-que"></p>
      <ul class="tm-list">
        <li>${t("premium.b1")}</li>
        <li>${t("premium.b2")}</li>
        <li>${t("premium.b3")}</li>
        <li>${t("premium.b4")}</li>
      </ul>
      <div class="tm-actions">
        <a class="btn primary" href="${INSTAGRAM}" target="_blank" rel="noopener noreferrer" data-testid="premium-quiero">${t("premium.want")}</a>
        <a class="btn" href="./#planes" data-testid="premium-planes">${t("premium.see_plans")}</a>
      </div>
      <p class="muted small" id="premium-login" hidden>${t("premium.already")}</p>
    </div>`;
  document.body.appendChild(dlg);
  dlg.querySelector("[data-close]").addEventListener("click", () => dlg.close());
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
  dlg.querySelector("[data-testid=premium-ingresar]").addEventListener("click", () => { dlg.close(); openLogin(t("premium.login_why")); });
  return dlg;
}

export function pedirPremium(que, auth, texto = null) {
  const d = dialogo();
  d.querySelector("#premium-que").textContent = texto || t("premium.part_of", { que });
  d.querySelector("#premium-login").hidden = !!(auth && auth.user);
  d.showModal();
}

// botones: [{ el, que, accion }] — con Premium hace la acción; sin Premium, explica el plan
export function botonesPremium(estado, botones) {
  for (const b of botones) {
    if (!b.el) continue;
    if (b.el.dataset.i18n) {
      const lbl = document.createElement("span");
      lbl.dataset.i18n = b.el.dataset.i18n;
      lbl.textContent = b.el.textContent;
      delete b.el.dataset.i18n;
      b.el.textContent = "";
      b.el.append(lbl);
    }
    const marca = document.createElement("span");
    marca.className = "badge-pro";
    marca.textContent = "Pro";
    marca.hidden = true;
    b.el.append(" ", marca);
    b.el.addEventListener("click", () => {
      if (estado.auth && !estado.auth.perms.premium) pedirPremium(b.que, estado.auth);
      else b.accion();
    });
  }
  onAuth((a) => {
    for (const b of botones) {
      const badge = b.el && b.el.querySelector(".badge-pro");
      if (badge) badge.hidden = !!a.perms.premium;
    }
  });
}

// la cuenta gratis llegó a las descargas del día en esta herramienta
export function avisarLimite(auth) {
  pedirPremium("", auth, t("premium.limit_msg"));
}
