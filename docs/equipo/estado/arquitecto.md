# Estado — Arquitecto

Tope: 60 líneas. Lo cerrado se borra (queda en git y en el diseño).

## Vigente
- **#43 marca, logo y paleta**: diseño en `docs/disenos/043-marca-logo-y-paleta.md` (PR #50). 5 PR:
  1 `DESIGN.md` + specs IDV + contraste, 2 fuentes y 3 colores en `tokens.css`: integrados (#49, #48, #58).
  4 lámina `/marca/` (sonnet): sin PR abierto al 2026-12-12. 5 logo (opus): espera la elección del dueño.
- Decidido: tokens `--color-<clave de DESIGN.md>`, tema por `html[data-theme]`, info índigo,
  pressed claro `#38BDF8` / oscuro `#0088D1`, `hover-dark` `#113659`, prefijo de specs `IDV`.
- Logo (D7): se recolorea por pieza, sin redibujar; toda variante a color tiene versión clara y oscura.
  `DESIGN.md` ("ni recolorear") se cambia en PR 5, no antes.
- Esperando al dueño (vía Coordinadora): opción de color del logo, A (recomendada), B o C. Bloquea solo
  PR 5. Formato del logo y tema de la primera visita: respondidos (D5, D6).
