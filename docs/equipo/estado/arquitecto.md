# Estado — Arquitecto

Tope: 60 líneas. Lo cerrado se borra (queda en git y en el diseño).

## Vigente
- **#43 marca, logo y paleta**: diseño en `docs/disenos/043-marca-logo-y-paleta.md` (PR #50). 5 PR:
  1 `DESIGN.md` + specs IDV + contraste, 2 fuentes y 3 colores en `tokens.css`: integrados (#49, #48, #58).
  4 lámina `/marca/` (sonnet): PR #60. 5 logo (opus): opción de color A (D8).
- Decidido: tokens `--color-<clave de DESIGN.md>`, tema por `html[data-theme]`, info índigo,
  pressed claro `#38BDF8` / oscuro `#0088D1`, `hover-dark` `#113659`, prefijo de specs `IDV`.
- Logo (D7): se recolorea por pieza, sin redibujar; toda variante a color tiene versión clara y oscura.
  `DESIGN.md` ("ni recolorear") se cambia en PR 5, no antes.
- Preguntas al dueño: todas respondidas (D5, D6, D8, D9).
