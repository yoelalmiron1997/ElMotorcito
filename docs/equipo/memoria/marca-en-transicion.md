---
nombre: marca-en-transicion
tipo: referencia
---

La marca está en transición: TecnoBear / Eden3D Studio → **El Motorcito**.

- La web publicada todavía usa el sistema visual TecnoBear (verde lima, `web/style.css`, `web/home.css`).
- `DESIGN.md` y `PRODUCT.md` describen el sistema **objetivo** El Motorcito (decisión D4), tomado de
  `../Proposals/BRAND_BRIEFING.md` y `FRONTEND_HANDOFF.md` (fuera del repo, junto a él).
- La marca nueva ya está en el repo, pero ninguna página la usa salvo la lámina `web/marca/`: tokens en
  `web/tokens.css`, logo en `web/assets/marca/elmotorcito-*` (se regenera con `tools/marca_exportar.py`).
- Las miniaturas de `web/assets/herramientas/miniaturas/` pueden traer el lima de TecnoBear pintado en
  la imagen (visto en `macetas_600.webp`): cambiar los tokens no lo saca.
- Nombres internos `eden_*`, `EDEN3D_SITE` y la marca de agua "Eden3D" siguen vivos a propósito.

**Cómo aplicarlo:** pantallas nuevas siguen `DESIGN.md`; no "arreglar" la marca vieja de pasada en
un PR que no es de marca. El cambio de marca en la web se sigue en la issue #44.
