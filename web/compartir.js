// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Compartir un diseño (WEB-043): «Compartir» en la barra de arriba del visor manda una foto de la
// pieza y un link que abre el generador con ese mismo diseño armado (los valores de los controles,
// comprimidos, en el #d= del link: no pasa por ningún servidor). En el celular abre el menú de
// compartir del sistema (WhatsApp recibe la foto y el link juntos); en la compu, una ventana con la
// foto, «Enviar por WhatsApp» (el link), copiar el link y bajar la foto para adjuntarla.
import { t } from "./i18n.js";

const MAX_LINK = 7000;                       // más largo, WhatsApp y algunos navegadores lo cortan

const b64url = (bytes) => {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};
const desdeB64url = (s) => {
  const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(bin, (c) => c.charCodeAt(0));
};
async function pasar(bytes, stream) {
  const r = new Response(new Blob([bytes]).stream().pipeThrough(stream));
  return new Uint8Array(await r.arrayBuffer());
}

// diseño -> texto para el link ("z…" comprimido; "j…" sin comprimir si el navegador no puede)
export async function codificar(diseno) {
  const crudo = new TextEncoder().encode(JSON.stringify(diseno));
  if (typeof CompressionStream === "function") {
    try { return "z" + b64url(await pasar(crudo, new CompressionStream("deflate-raw"))); } catch { /* sigue sin comprimir */ }
  }
  return "j" + b64url(crudo);
}

export async function decodificar(texto) {
  const tipo = texto[0], bytes = desdeB64url(texto.slice(1));
  const crudo = tipo === "z" ? await pasar(bytes, new DecompressionStream("deflate-raw")) : bytes;
  const d = JSON.parse(new TextDecoder().decode(crudo));
  return d && typeof d === "object" && d.c && typeof d.c === "object" ? { c: d.c, x: "x" in d ? d.x : null } : null;
}

// el diseño que vino en el link (#d=…), una sola vez: se saca del link para que recargar no lo repita
export async function disenoDelLink() {
  const m = /(?:^#|&)d=([A-Za-z0-9_-]+)/.exec(location.hash);
  if (!m) return null;
  history.replaceState(null, "", location.pathname + location.search);
  try { return await decodificar(m[1]); } catch { return null; }
}

function dataUrlABlob(url) {
  const [cab, datos] = url.split(",");
  const mime = /data:([^;]+)/.exec(cab)[1];
  return new Blob([desdeB64url(datos.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""))], { type: mime });
}

let dialogo = null;
function ventana({ foto, link, texto, nombre }) {
  if (!dialogo) {
    dialogo = document.createElement("dialog");
    dialogo.className = "modal compartir";
    dialogo.dataset.testid = "compartir-dialogo";
    document.body.appendChild(dialogo);
    dialogo.addEventListener("click", (e) => { if (e.target === dialogo) dialogo.close(); });
  }
  const wa = "https://wa.me/?text=" + encodeURIComponent(texto + "\n" + link);
  dialogo.innerHTML = `
    <div class="modal-box compartir-caja">
      <h2>${t("share.title")}</h2>
      <img src="${foto}" alt="${t("share.photo_alt")}" data-testid="compartir-foto">
      <a class="btn primary" href="${wa}" target="_blank" rel="noopener noreferrer" data-testid="compartir-whatsapp">${t("share.whatsapp")}</a>
      <p class="hint small">${t("share.desktop_hint")}</p>
      <label class="compartir-link"><span>${t("share.link")}</span>
        <input type="text" readonly value="${link.replace(/"/g, "&quot;")}" data-testid="compartir-link"></label>
      <div class="row2">
        <button type="button" class="btn" data-testid="compartir-copiar">${t("share.copy")}</button>
        <a class="btn" href="${foto}" download="${nombre}.jpg" data-testid="compartir-bajar">${t("share.download")}</a>
      </div>
      <button type="button" class="btn" data-close>${t("share.close")}</button>
    </div>`;
  dialogo.querySelector("[data-close]").addEventListener("click", () => dialogo.close());
  const copiar = dialogo.querySelector("[data-testid=compartir-copiar]");
  copiar.addEventListener("click", async () => {
    const inp = dialogo.querySelector("input");
    try { await navigator.clipboard.writeText(link); } catch { inp.select(); document.execCommand && document.execCommand("copy"); }
    copiar.textContent = t("share.copied");
  });
  dialogo.showModal();
  return dialogo;
}

// arma la foto y el link y los comparte; devuelve lo que hizo (para los tests)
export async function compartir({ capturar, viewer, nombre, herramienta }) {
  const foto = viewer.photo(1200, 900, "image/jpeg").url;            // 4:3, como el visor: no corta la pieza
  const base = location.origin + location.pathname;
  let link = base + "#d=" + (await codificar(capturar()));
  if (link.length > MAX_LINK) link = base;               // muy largo: va el generador, sin el diseño
  const texto = t("share.text", { herramienta: nombre });
  const archivo = typeof File === "function" ? new File([dataUrlABlob(foto)], `${herramienta || "diseno"}.jpg`, { type: "image/jpeg" }) : null;
  if (archivo && navigator.share && navigator.canShare && navigator.canShare({ files: [archivo] })) {
    try {
      await navigator.share({ files: [archivo], text: texto + "\n" + link, title: nombre });
      return { modo: "sistema", link };
    } catch (e) {
      if (e && e.name === "AbortError") return { modo: "cancelado", link };
    }
  }
  ventana({ foto, link, texto, nombre: herramienta || "diseno" });
  return { modo: "ventana", link };
}
