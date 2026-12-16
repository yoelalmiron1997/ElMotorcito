# Cómo trabajamos: el equipo de agentes

Adaptación a El Motorcito del instructivo *Cómo trabajamos con Claude* (diciembre de 2026).
La idea: un equipo con roles fijos, donde cada rol habla solo con el de al lado, todo se
decide con preguntas cerradas, todo se revisa con evidencia y lo que aprendemos queda escrito.

## Roles (arranque chico: decisión D1)

| Rol | Quién | Qué hace | Qué NO hace |
|---|---|---|---|
| **Dueño del producto** | La persona | Decide el negocio y aprueba encargos. | No programa ni revisa código. |
| **Team-leader** | Persona, fuera de este equipo | Revisa el PR en borrador `Mantra-Development` → `main` y hace el merge a `main`. | — |
| **Consultor + Coordinadora** | La sesión principal de Claude | Madura ideas con el dueño, escribe el encargo, lleva la cola, pasa encargos al Arquitecto, integra a `Mantra-Development` lo aprobado. | No diseña lo técnico ni programa piezas del encargo. |
| **Arquitecto** | Agente [`arquitecto`](../../.claude/agents/arquitecto.md) | Por encargo, escribe el diseño en 6 partes, lo parte en PR chicos y elige modelo por PR. Decide lo técnico. | No revisa PR. |
| **Obreros** | Agente [`obrero`](../../.claude/agents/obrero.md), uno por PR | Implementan un PR chico con sus tests, en su worktree. | No deciden alcance: preguntan hacia arriba. |
| **Analista** | Agente [`analista`](../../.claude/agents/analista.md) | Revisa cada PR contra diseño y criterios; PASA / NO PASA sobre un SHA exacto. | No integra ni edita código ajeno. |

Regla de oro: **quien revisa nunca es quien escribió el código.**

Los roles que el instructivo suma después (Diseñador UX/UI, guardianes, revisores de rama,
prototipador) se agregan cuando un problema real lo pida, con su decisión en
[decisiones.md](decisiones.md).

## El ciclo de un encargo

1. **Idea** (Dueño + Consultor) → `docs/ideas/AAAA-MM-DD-titulo.md`: cómo está hoy (medido en
   el código), qué se propone, qué falta decidir.
2. **Decisiones** (Dueño) → preguntas cerradas; cada respuesta queda numerada (D1, D2…) en la idea.
3. **Encargo** (Consultor) → [plantilla](plantillas/encargo.md) en `docs/encargos/`, con criterios
   «Dado / cuando / entonces» y lo que queda «a definir por arquitectura».
4. **Diseño** (Arquitecto) → [plantilla](plantillas/diseno.md) en `docs/disenos/`, partido en PR chicos con su orden.
5. **Implementación** (Obreros) → un PR por pieza contra `Mantra-Development`, con tests y specs.
6. **Revisión** (Analista) → [veredicto](plantillas/veredicto.md) como comentario en el PR, sobre el SHA exacto.
7. **Integración** (Coordinadora) → merge a `Mantra-Development` en el orden del diseño, solo con
   PASA + CI verde sobre ese mismo SHA.
8. **Promoción** (Coordinadora + team-leader) → la Coordinadora abre un PR **en borrador**
   `Mantra-Development` → `main`; el team-leader lo revisa y hace el merge (publica la web).
   Nosotros nunca mergeamos a `main`.
9. **Al usuario** → README / Novedades actualizados en el mismo PR: no hay «terminado» sin eso.

## Ramas (decisión D3)

`feature/…` → PR → **`Mantra-Development`** (integra la Coordinadora; único merge nuestro) →
PR en borrador → **`main`** (revisa y mergea el team-leader).

## Memoria del proyecto

| Capa | Dónde | Cómo se usa |
|---|---|---|
| Convenciones | [CLAUDE.md](../../CLAUDE.md) | Se carga sola en toda sesión. |
| Memorias | [memoria/](memoria/INDICE.md) | Un hecho por archivo (decisión, trampa ya pagada, referencia) con el porqué y cómo aplicarlo. Índice corto (tope 40 líneas). |
| Estado por rol | [estado/](estado/) | Lo vigente de cada rol: encargos, quién espera a quién. Tope 60 líneas; lo viejo se archiva. |
| Decisiones | [decisiones.md](decisiones.md) | Decisiones del dueño sobre el método, numeradas. |
| Specs | [specs/](../../specs/README.md) | Requisitos con ID y su trazabilidad a tests. |

`python tools/equipo_check.py` verifica los topes y que cada memoria esté en el índice; corre en CI.

Cuando un módulo nos muerda dos veces, la trampa va a una memoria (o a una skill del módulo
en `.claude/skills/` si ya son varias).

## Reglas

- **«Verificado» quiere decir medido.** Lo que otra sesión reporta se cita como reportado.
- **El SHA aprobado es la llave.** Si entra otro commit, el PASA no vale.
- **Conflictos: se mergea la base en la rama**, sin rebase ni force-push. El SHA nuevo necesita CI y veredicto nuevos.
- **Mostrá el rojo.** Al entregar, se rompe a propósito cada guarda y se muestra qué test se pone en rojo.
- **La batería corre sobre el merge**, con instalación limpia.
- **Preguntas cerradas, la recomendación primero.** Máximo 4 opciones.
- **Citas textuales vs. relevadas.** Solo va entre comillas lo que la persona escribió.
- **Sin datos de personas ni secretos**, en ningún lado.
- **Las sesiones delegadas avisan al terminar**, con un resumen: nadie lee transcripts ajenos.

## Cuidar el costo

- Un mensaje por PR entre roles, no uno por paso; el veredicto va una sola vez, en el PR.
- Modelo según la tarea: el más capaz para diseñar y revisar; uno intermedio para obreros con
  diseño claro; uno liviano solo para tareas mecánicas. Fijalo siempre al delegar (los subagentes
  heredan el del padre).
- Subagentes para búsquedas y lecturas amplias: vuelve la conclusión, no los archivos.
- Estado y memoria cortos; compactar a tiempo.
