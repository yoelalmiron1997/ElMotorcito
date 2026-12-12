# Diseño: <título>

Encargo: `docs/encargos/…` · Autor: Arquitecto · Fecha: AAAA-MM-DD

## 1. Requerimiento
Problema de negocio, decisiones cerradas (D…), supuestos, fuera de alcance y criterios verificables (CA…).

## 2. Dominio y contratos
Entidades, estados e invariantes que no se pueden romper (mallas cerradas, holguras, cuotas
y permisos de Supabase/RLS, `data-testid`, formato 3MF/STL, specs existentes).

## 3. Diseño técnico
Dónde vive cada responsabilidad (`engine/`, `web/`, `supabase/`, `tools/`), concurrencia
(worker/Pyodide), compatibilidad hacia atrás, errores y permisos. Dependencias nuevas: ninguna o justificadas.

## 4. Riesgos y alternativas
Qué puede salir mal y por qué se eligió esta opción.

## 5. Fases y pruebas
| PR | Qué entra | Specs (ID) | Test automático por criterio | Prueba a mano | Modelo |
|---|---|---|---|---|---|
| 1 | … | … | … | … | sonnet / opus / haiku |

Orden de integración y dependencias entre PR.

## 6. Impacto en el usuario
README / Novedades, textos de la web, aviso al dueño.
