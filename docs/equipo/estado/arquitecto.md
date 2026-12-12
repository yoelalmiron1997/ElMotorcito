# Estado — Arquitecto

Tope: 60 líneas. Lo cerrado se borra (queda en git y en el diseño).

## Vigente
- **#43 marca, logo y paleta**: diseño escrito en `docs/disenos/043-marca-logo-y-paleta.md`
  (2026-12-12, sin commit). 5 PR: 1 `DESIGN.md` + specs IDV + test de contraste (opus);
  2 fuentes + `web/tokens.css` (sonnet); 3 colores en `tokens.css` (sonnet); 4 lámina `/marca/`
  (sonnet); 5 logo (opus, espera D2). Orden: 1 ‖ 2 → 3 → 4 → 5.
- Decidido: tokens `--color-<clave de DESIGN.md>`, tema por `html[data-theme]`, info índigo,
  pressed claro `#38BDF8` / oscuro `#0088D1`, `hover-dark` `#113659`, prefijo de specs `IDV`.
- Esperando al dueño (vía Coordinadora): formato del logo (bloquea PR 5) y tema por defecto (#44).
