# Encargo: Bolitas de Navidad

Fecha: 2026-12-13 · Pedido por: dueño del producto (issue #40) · Estado: etapa 1 integrada
Idea de origen: issue #40 de yoelalmiron1997/ElMotorcito

## Cómo está hoy (medido)
Sobre `f51d439`: no hay ningún generador de Navidad ni la herramienta `navidad` en el repo. Hay 10
generadores en `web/herramientas.js`. El más parecido en uso es Medallas (`engine/medalla_core.py`,
`engine/medalla_web.py`, `web/medallas.*`): lista de nombres con cantidad, piezas acomodadas en la
cama y opción "misma capa". Ningún generador arma una esfera hueca en dos mitades.

## Decisiones del dueño
- D1: Se hace ya, antes que #75, y **solo con las bolitas**. Los demás adornos quedan para después.
- D2: La tarjeta queda en su lugar, con una imagen de portada hecha para las bolitas. (La escena, tres bolitas en un pino, la armó la Coordinadora.)
- D3 (2026-12-13): Las bolitas se suman a la promoción #70, aunque esté abierta, para salir en una sola publicación.

## Supuestos de la Coordinadora (el dueño puede cambiarlos)
- S1: La primera entrega es la versión más chica que sirve para vender o regalar: bolita con nombre y
  motivo. Lo calado para poner una luz va en la etapa 2.
- S2: Nombre visible: «Bolitas de Navidad». Página `navidad.html`, herramienta `navidad`, para que los
  otros adornos se sumen a la misma página.
- S3: Categoría «Personalización», con la etiqueta «Nuevo».

## Propuesta por etapas
1. **Bolitas (este diseño):** diámetro de 50 a 100 mm; dos mitades que encastran; argolla para colgar;
   nombre o texto en relieve; al menos los motivos copo de nieve, estrella y rayas, o ninguno; color
   separado para el texto y el motivo; lista de nombres con cantidad (`Lucas x2`), acomodada en la cama.
2. **Más bolitas:** calado para una luz, motivos reno y pino. Se diseña ahora solo lo necesario para no cerrarle la puerta.
3. **Otros adornos del #40:** planos, estrella para la punta y cartel de mesa. Encargo aparte.

## Criterios de aceptación
- **CA1.** Dado cualquier diámetro entre 50 y 100 mm, con y sin texto y con cada motivo, cuando se genera
  la bolita, entonces todas las mallas son cerradas y ninguna parte queda suelta.
- **CA2.** Dadas las dos mitades, cuando se arman, entonces encastran con la holgura definida en el
  diseño, sin superponerse, en todo el rango de diámetros.
- **CA3.** Dada cada pieza en la posición en que se descarga, entonces apoya en la cama y se imprime sin
  soportes: los voladizos y los puentes quedan dentro de los límites que fije el diseño.
- **CA4.** Dada la bolita armada, entonces la argolla queda unida a una mitad, con la sección mínima que fije el diseño.
- **CA5.** Dado un texto con acentos y ñ, entonces entra en la bolita, se lee y respeta el trazo mínimo
  imprimible; si no entra, la web lo avisa y no corta letras en silencio.
- **CA6.** Dada la lista `Lucas x2` y `Sofía`, cuando se genera, entonces salen 3 bolitas (6 mitades)
  dentro de la cama elegida, sin pisarse; si no entran en una, se reparten o se avisa, como en Medallas.
- **CA7.** Dada la descarga, entonces hay 3MF con el color del texto y el motivo separado, y STL, con la autoría de El Motorcito.
- **CA8.** Dada la página, entonces tiene lo mismo que los demás generadores: vista 3D y vista grande,
  historial, 5 descargas gratis por día, colecciones Premium, feedback preseleccionado y makes.
- **CA9.** Dada la portada, entonces aparece la tarjeta con su miniatura y abre la página.
- **CA10.** Dado el repo, entonces web, base y servidor aceptan `navidad` en todas sus listas, y correr de
  nuevo `supabase/esquema.sql` no pierde datos.
- **CA11.** Dados los dos temas y el celular, entonces la página usa solo los colores de la marca y cumple contraste AA.

## Fuera de alcance
Adornos planos, estrella para la punta, cartel de mesa, traducción (#39), pantallas nuevas (#75) y marca grabada (#72).

## A definir por arquitectura
- Cómo se imprime cada mitad sin soportes: una cúpula hueca apoyada en el ecuador tiene el techo casi horizontal.
- Cómo se proyecta texto y motivo sobre la esfera sin romper la malla, solo con la biblioteca estándar.
- Encastre, holguras, espesor y dónde va la argolla para que no necesite soportes.
- Qué significa «misma capa» (AMS) en una superficie curva; si no tiene sentido, se saca y se dice.
- Tiempo de armado en el navegador con la lista llena.
- Miniatura: cómo se hace sin una foto real y sin hacerla pasar por una.
- Sin una impresión de prueba no se puede dar por probado el encastre. (Resuelto: el dueño imprimió una con holgura
  0,20 y encastra bien.)

## Integración
Los PR fueron a `integracion/40-navidad` y entran completos a `Mantra-Development` por el #90, con la promoción #70 abierta (D3).
Antes de mergear la #70 hay que correr `supabase/esquema.sql` con la versión que incluye `navidad`.
