---
nombre: marca-en-transicion
tipo: referencia
---

La marca está en transición: TecnoBear / Eden3D Studio → **El Motorcito**.

- Las 14 páginas ya usan El Motorcito (encargo 044, rama `integracion/44-marca`): colores de `web/tokens.css`,
  Plus Jakarta Sans y JetBrains Mono, logo `web/assets/marca/elmotorcito-*` (se regenera con `tools/marca_exportar.py`).
  `DESIGN.md` es la autoridad (decisión D4).
- Los logos y las tipografías de TecnoBear ya no están en el repo (se borraron en el PR 7 del 044).
- Guardas en `tests/motor/test_guardas_marca.py`: HEX y rgb() solo en `tokens.css` y en la tabla `EXCEPCIONES`
  (pieza 3D, visor, botón de Google, imágenes de perfil), y "TecnoBear" solo en las redes, la clave del cotizador y
  el copyright. Un color nuevo de interfaz es un token, no una excepción.
- Siguen vivos a propósito: `eden_*`, `EDEN3D_SITE`, la marca de agua "Eden3D" y el prefijo `Eden3D-` de los
  archivos de macetas (#72), los enlaces a `@tecnobearr` y `@TecnoBearARG`, la clave `tecnobear.cotizador` del
  navegador (renombrarla borra los precios que guardó cada persona) y las cabeceras de copyright; dominio y repo, en #73.
- Pendiente (PR 8, si el dueño lo aprueba): esquinas cortadas en diagonal y bordes de 2 px (`clip-path`), que `DESIGN.md` prohíbe; y las imágenes de perfil en verde lima (`web/avatares.js`, pregunta P2), hoy en `EXCEPCIONES`. También los alias `--tb-lima*`, `--tb-acento` y `.tb-btn-lima` de `home.css`, que el diseño 3.1 manda a reemplazar por los tokens.

**Cómo aplicarlo:** no agregar un HEX ni "TecnoBear" de pasada: las guardas lo frenan. Si hace falta un color
que no es de la pieza, se pide un token al Arquitecto.
