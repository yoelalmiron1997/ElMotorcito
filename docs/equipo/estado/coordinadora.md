# Estado — Consultor + Coordinadora

Tope: 60 líneas. Lo cerrado se borra (queda en git y en el PR).

## Vigente
- **Promoción a `main`**: PR #70, abierto por el team-leader, que lo revisa y mergea. Antes hay que correr
  `supabase/esquema.sql`. Mientras esté abierto, cada merge a `Mantra-Development` reinicia su CI:
  no integrar salvo arreglos de esa promoción. Excepción decidida por el dueño: las bolitas (#90) entran en la #70.
- **#44, marca en las páginas** (`docs/encargos/044-…`, `docs/disenos/044-…`): integrado (#85); falta publicar y los textos de Supabase y Google.
- **CI más rápido** (`docs/encargos/ci-mas-rapido.md`): integrado (#63, #77).
- **#40, bolitas de Navidad, etapa 1** (`docs/encargos/040-…`): entra por el #90 y sale en la #70. Al publicar va primero
  `supabase/esquema.sql` y después la web. Siguen sin encargo la etapa 2 (calado, reno y pino) y los otros adornos.

## Cola
1. #75, pantallas nuevas App-first (`../Proposals/FRONTEND_HANDOFF.md`): el dueño las pidió después de #44.
2. #39, inglés y español (después de #75: no traducir textos que cambian).
3. #72, marca de agua de las piezas (después de #44).

Arreglos heredados, sin issue: deshacer dentro de los 250 ms salta dos pasos (`web/historial.js`), y un cambio hecho durante una
descarga no se vuelve a armar (Medallas, Llaveros, Banda, Trofeo, Topper y Mate).

Sin fecha: #71 (logo imprimible) y #73 (dominio y repositorio).

## Quién espera a quién
- Promoción #70 ← team-leader.
