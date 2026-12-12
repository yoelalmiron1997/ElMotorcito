---
nombre: ci-y-ramas
tipo: trampa
---

`.github/workflows/calidad.yml` corre en `push` a `main` y en **todo** `pull_request`; publica
GitHub Pages solo desde `main`.

**Por qué importa:** un push directo a `Mantra-Development` no corre el CI. El CI que vale para
integrar es el del PR, sobre el SHA exacto que aprobó el Analista.

**Cómo aplicarlo:** a `Mantra-Development` se entra siempre por PR; nunca push directo. Nosotros
nunca mergeamos a `main`: se abre un PR **en borrador** `Mantra-Development` → `main` y el
team-leader lo revisa y lo mergea (decisión D5).
