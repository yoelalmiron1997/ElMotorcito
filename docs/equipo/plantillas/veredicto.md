**SHA aprobado: `<sha>` — PR #N PASA**   (o: **SHA revisado: `<sha>` — PR #N NO PASA**)

**Qué trae:** una o dos líneas.

**Las 6 preguntas**
1. Trazabilidad: decisión y criterio que cubre, con qué test y qué spec.
2. Riesgo: invariantes que toca y quién más usa esto (buscado en el código).
3. Diseño de pruebas: límites, ceros, negativos, redondeos, transiciones inválidas. ¿Se mostró el rojo?
4. Calidad del código según CLAUDE.md.
5. No funcionales: rendimiento, permisos/RLS, secretos, móvil 390 px.
6. Terminado: CI verde en este SHA, gate de specs, README / Novedades.

**Hallazgos**
- **BLOQUEA** — `archivo:línea` — qué está mal + evidencia (comando y salida). Frena siempre.
- **DEBE** — … Frena salvo que el Arquitecto lo acepte por escrito.
- **PODRÍA** — … No frena.

**Qué probar a mano:** …
