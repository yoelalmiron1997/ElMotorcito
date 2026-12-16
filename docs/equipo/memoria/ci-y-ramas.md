---
nombre: ci-y-ramas
tipo: trampa
---

`.github/workflows/calidad.yml` corre en `push` a `main` y en todo `pull_request`; publica GitHub
Pages solo desde `main`. Desde el encargo [ci-mas-rapido](../../disenos/ci-mas-rapido.md) ya no es
un solo job: el job `cambios` decide; si hay baterías, el motor corre en 2 shards y la web en 6, en
paralelo, y el job `calidad` junta los reportes en el gate (≈ 11 min). Un PR de **solo docs** corre
solo `cambios` + `control-docs` (chequeo del equipo y control de specs por colección, ≈ 2 min).

«Solo docs» (decisiones del encargo): cambios solo en `docs/`, `Proposals/` o `*.md`, salvo
`specs/`, `.github/`, los `.md` de `engine/` y `web/` (D5) y los `.md` que leen los tests o el armado
de la web, como `DESIGN.md` (D7, lista `MD_DEL_PRODUCTO` en `tools/ci_cambios.py`). El `push` a
`main` y todo PR hacia `main` corren la batería completa siempre (D2).

**Por qué importa:** un push directo a `Mantra-Development` no corre el CI. El CI que vale para
integrar es el del PR, sobre el SHA exacto que aprobó el Analista. Un PR de solo docs integrado con
el CI corto recién se prueba entero en la promoción a `main`.

**Cómo aplicarlo:** a `Mantra-Development` se entra siempre por PR; nunca push directo. Nosotros
nunca mergeamos a `main`: se abre un PR **nuevo, en borrador** `Mantra-Development` → `main` (no se
le cambia la base a un PR existente: el CI no se vuelve a correr) y el team-leader lo revisa y lo
mergea (decisión D5 del método). Si un test nuevo lee un `.md`, sumalo a `MD_DEL_PRODUCTO` (el test
de QA-005 lo pide).
