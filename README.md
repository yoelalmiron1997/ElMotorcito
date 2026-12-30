# El Motorcito 🇦🇷

[![Calidad y GitHub Pages](https://github.com/yoelalmiron1997/ElMotorcito/actions/workflows/calidad.yml/badge.svg)](https://github.com/yoelalmiron1997/ElMotorcito/actions/workflows/calidad.yml)

**El Motorcito** es una plataforma web de **generadores 3D paramétricos para impresión 3D**
(FDM, PLA): elegís el modelo, lo personalizás, lo ves en 3D y bajás el 3MF o STL listo para
la impresora. Todo corre en el navegador: no hay que instalar nada.

🌐 **Web:** https://yoelalmiron1997.github.io/ElMotorcito/

📸 **Instagram:** [@elmotorcito3d](https://www.instagram.com/elmotorcito3d/)

> Antes se llamaba *TecnoBear / Eden3D Studio*. El repositorio pasó de `eden3d` a
> `ElMotorcito`, y la web, de `/eden3d/` a `/ElMotorcito/`. Las páginas, los archivos que se descargan y los
> PDF ya dicen El Motorcito. Conservan el nombre anterior, a propósito: los nombres internos (archivos `eden_*`,
> la variable `EDEN3D_SITE`), la marca de agua "Eden3D" y el nombre de los archivos de macetas (issue #72),
> el canal de YouTube (`@TecnoBearARG`, hasta que haya uno nuevo) y
> el dominio y el repositorio (issue #73).

## Novedades

* **Home (`index.html`)**: presenta El Motorcito y cómo funciona en tres pasos, con un botón directo al catálogo.
* **Interfaz App-first — Explorar (`herramientas.html`)**: el catálogo de los 10 generadores, con buscador instantáneo (`⌘K` / `Ctrl+K`), filtros por necesidad, ordenamiento (relevancia, A–Z, Z–A, categoría) y acceso rápido en el menú a tus últimos 3 generadores (**Recientes**).
* **App Shell compartido (`web/shell.js`)**: menú lateral fijo en escritorio, barra superior con selector de **impresora 3D local** (`localStorage`), selector de idioma **ES / EN** (`web/i18n.js`), tema claro/oscuro, feedback y cuenta; en celular, menú desplegable y barra inferior fija de **5 accesos** (Explorar, Colecciones, Makes, Planes, Ayuda). Incluye resolución automática de rutas relativas para subcarpetas (`calidad/`).
* **Mis Colecciones (`colecciones.html`)**: vista unificada para administrar tus diseños guardados en las 9 herramientas con colección (tope real **n / 45**, hasta 5 por herramienta; `logo.html` todavía no tiene colección), con resumen real de guardados y descargas de hoy, filtros, búsqueda, reapertura directa en el estudio (`?diseno=1`) y borrado con confirmación en dos toques.
* **Makes de la comunidad (`makes.html`)**: feed público multi-herramienta con fotos reales de piezas impresas en los 10 generadores, filtros reales (herramienta, impresora, búsqueda y orden por recientes, más votados o estrellas), enlace directo al generador origen (`Abrir base →`, que actualiza **Recientes**), subida de foto eligiendo herramienta (con borrado automático de EXIF/GPS y tope de 5 por día) y **rail derecho de Feedback e Ideas** visible solo con sesión iniciada por RLS (`public.feedback` restringido a `authenticated`; visitantes ven el feed público de Makes y un aviso para ingresar).
* **Tablero de Calidad en App Shell (`calidad/index.html`)**: migrado al App Shell compartido y Tailwind compilado (con `⌘K` sincronizado con la matriz de trazabilidad e historial reciente de ejecuciones), manteniendo el control **`solo-admin`** cuando hay cuentas configuradas (`CUE-005`; abierto si no hay cuentas configuradas).
* **Planes y Ayuda en modales**: toda la información de Gratis / Premium (`#planes`) y Cómo funciona / preguntas frecuentes (`#ayuda` / `#como-funciona`), con tutoriales y licencia, a un clic desde cualquier vista del App Shell.
* **Idioma español / inglés (`ES / EN`)**: selector en la barra superior que traduce la interfaz (ahora en las **16 páginas** de la marca) y recuerda la preferencia en el navegador (y en tu perfil si tenés cuenta).

## Generadores

| Generador | Qué hace | Abrir |
|---|---|---|
| Macetas | Macetas paramétricas con plato de autorriego, plantas y patitas | [macetas.html](https://yoelalmiron1997.github.io/ElMotorcito/macetas.html) |
| Mate con hueco | Mates imperiales con el hueco exacto del inserto | [mate.html](https://yoelalmiron1997.github.io/ElMotorcito/mate.html) |
| Sopa de letras 3D | Sopas de letras en piezas de rompecabezas que encastran | [sopa.html](https://yoelalmiron1997.github.io/ElMotorcito/sopa.html) |
| Topper para tortas | Toppers de una sola pieza, con años y vista en la torta | [topper.html](https://yoelalmiron1997.github.io/ElMotorcito/topper.html) |
| Chapitas | Chapitas con el nombre de tu perro o gato | [chapita.html](https://yoelalmiron1997.github.io/ElMotorcito/chapita.html) |
| Trofeos | Trofeos de dos piezas para torneos y eventos | [trofeo.html](https://yoelalmiron1997.github.io/ElMotorcito/trofeo.html) |
| Banda de recibida | El collar de cuentas con tu texto | [banda.html](https://yoelalmiron1997.github.io/ElMotorcito/banda.html) |
| Llaveros con nombre | Tandas de llaveros por cantidad, acomodados en placas | [llaveros.html](https://yoelalmiron1997.github.io/ElMotorcito/llaveros.html) |
| Medallas | Tandas de medallas con estrellas, texto adelante y atrás | [medallas.html](https://yoelalmiron1997.github.io/ElMotorcito/medallas.html) |
| Llavero desde tu logo | Llavero de dos caras a partir de una imagen | [logo.html](https://yoelalmiron1997.github.io/ElMotorcito/logo.html) |

Y además: **[Mis Colecciones](https://yoelalmiron1997.github.io/ElMotorcito/colecciones.html)** para ver y reabrir tus diseños guardados, **[Makes de la comunidad](https://yoelalmiron1997.github.io/ElMotorcito/makes.html)** para explorar fotos reales impresas y votar feedback, y el **[tablero de calidad](https://yoelalmiron1997.github.io/ElMotorcito/calidad/)** (enlazado en el menú solo para administradores) con cada requisito y los tests que lo verifican.

## Cuentas, planes y comunidad

* **Cuentas** con Supabase: registro con email (nombre, apellido, cumpleaños e impresora) o
  con **Google**. Roles: usuario, **Pro / Premium** y **admin** (panel `admin.html`).
  Configuración: [docs/SUPABASE.md](docs/SUPABASE.md); esquema y permisos (RLS) en
  `supabase/esquema.sql`.
* **Planes**: gratis, 5 descargas por día en cada herramienta; **Premium**, sin límite y con
  **colecciones** de hasta 5 diseños guardados por herramienta (45 en total entre las 9
  herramientas con colección). Los límites los controla la base de datos, no la web.
* **Mis Colecciones (`colecciones.html`)**: listado unificado de tus diseños guardados en todas las
  herramientas con colección, con filtros, orden, KPIs reales, reapertura en el generador (`?diseno=1`)
  y borrado en dos toques. Si venció tu plan Pro, conservás el acceso para ver, abrir y borrar lo que ya guardaste.
* **Preferencias locales e idioma**: selector de impresora 3D e historial de los últimos 3 generadores
  (**Recientes**) en `localStorage`, más selector de idioma **ES / EN** en la barra superior.
* **Historial** en cada generador: deshacer y rehacer los cambios.
* **Makes de la comunidad (`makes.html`)**: feed público multi-herramienta con fotos de lo que otros imprimieron en los 10 generadores, filtros reales por herramienta/impresora y orden, más la sección de Makes debajo de cada generador. Para subir hace falta una cuenta (hasta 5 por día en total entre todas las herramientas, eligiendo herramienta en `makes.html`); la foto se achica y se le borran los datos EXIF/GPS antes de subirla; con 3 denuncias se oculta sola y el admin decide.
* **Feedback**: botón en el topbar del App Shell (y en las demás páginas) para dejar ideas, avisar errores, votar y responder. En `makes.html` además hay un rail derecho de Feedback e Ideas visible únicamente con sesión iniciada (por RLS, `public.feedback` solo permite lectura con sesión).

## Macetas

Configurador de **macetas paramétricas**: elegís diseño, tamaño, plato con autorriego y
drenaje, lo ves en 3D y bajás el 3MF.

* **20 plantas en 3D**, agrupadas por tipo (**una por tipo**, hasta 4 por maceta):
  * suculentas: echeveria, haworthia, aloe, jade, lithops;
  * cactus: cactus columnar, mammillaria, opuntia y **cardón**;
  * colgantes: rosario, potus; follaje: sansevieria;
  * **nativas argentinas**: ceibo, jacarandá, ombú, lapacho y arrayán (árboles, como
    ejemplar joven o bonsái), yerba mate, cortadera y espinillo/aromo.

  Cada una trae su **ficha de cuidados** (luz, riego por estación, cómo usar el
  autorriego con los ml de tu maceta, sustrato, plagas, señales de problemas y
  toxicidad para mascotas con fuente) y aviso si combinás plantas con cuidados distintos.
* Las plantas **nacen** desde la tierra al elegirlas y se **mueven con el viento**
  según qué tan flexibles son.
* **Tipo de tierra**: piedritas blancas, tierra negra, arcilla expandida, corteza de
  pino, piedra volcánica o musgo (por defecto, la sugerida para el riego de la planta).
* **Escenarios**: estudio, oficina, **jardín** (mesa de madera al aire libre con una
  foto real de jardín desenfocada atrás, de Poly Haven, CC0) y taller de trabajo, con **iluminación** ajustable (estudio,
  mañana, atardecer, noche) y dirección del sol.
* **Agua interactiva** en el plato de autorriego: olas, vaivén y una simulación de
  ondas; tocás el agua y cae una gota que salpica, y hay lluvia y "hacer olas".
* **Patitas articuladas** (`engine/eden_patitas.py`, diseño propio): patitas, bracitos o
  los dos, con **zapatillas**, botitas o patas de pato, de 2 a 5 eslabones y holgura
  ajustable. Se imprimen **ya armadas** (print in place) acostadas en la cama: bisagras de
  anillo y barra, sin restas booleanas, con la holgura exacta entre eslabones. Van siempre
  en la maceta **sin plato**, **clavadas a la base**: un zócalo abraza el pie de la
  maceta y de ahí salen las caderas. En
  la web, "Sentarla en el borde" la pone sobre un estante con las patas colgando y los
  bracitos saludando.
* **Despiece animado**: plato, agua, maceta, tierra y plantas se separan y se vuelven
  a armar en loop, con el nombre de cada pieza.
* **Impresión 3D**: la maceta o el plato sobre la cama de la impresora, capa por capa
  (0,2 mm), con el cabezal recorriendo el contorno de cada capa.
* **Guía de uso en PDF**: foto, medidas, cómo usar el autorriego con los ml reales,
  cuidados de cada planta y de la pieza de PLA.
* Panel con textos cortos y secciones plegables, pensado para el celular.
* **Foto** de producto 1080×1350 (formato Instagram) con un clic.

* **Cuentas y roles**: usuario, **Pro** (además cambia el texto de
  la marca de agua) y **admin** (panel `admin.html` con roles y cobertura de la marca
  en cada maceta). Configuración: [docs/SUPABASE.md](docs/SUPABASE.md).
* **Perfil** (nombre, dónde vive, oficio, impresora, Instagram, "Sobre vos" y una foto o
  una de 16 imágenes minimalistas prediseñadas).
* **Marca de agua personalizada**: texto libre (letras, números, acentos, ñ y signos)
  grabado en la base; un test arma los 17 diseños con textos de prueba y verifica que
  ninguna pieza se rompa.

### Mate con hueco

Segunda herramienta: **mates imperiales para imprimir en 3D con el hueco exacto del
inserto** (`web/mate.html`, motor `engine/mate_core.py`).

* **17 modelos**, todos lisos: imperial clásico, camionero, torpedo, copa y pera, moderno
  cilíndrico, **cohete** (con aletas y banda para la guarda), **vaso redondeado**,
  **camionero anillado**, **facetado** (caras triangulares alternadas), **triangular**, **con patitas**, **low poly
  torcido** e **irregular** (caras planas de verdad), **vaso cónico**, **labio grueso** y
  **cubos 3D** (relieve de cubos en perspectiva).
* **Hueco para** el **polímero escalonado**, el **polímero base**, **los dos juntos** o **un STL
  propio** (de revolución: el motor lee el perfil y verifica el volumen).
* El hueco sale del perfil exacto de los STL de los insertos, con **holgura** ajustable.
* **Autoajuste**: el mate crece en alto y ancho hasta cumplir la **pared** y el **fondo**
  mínimos (medidos de verdad, incluso en las facetas y los medallones).
* Una sola **malla cerrada** sin booleanas (piel → boca → hueco), descarga en **STL o
  3MF** con la licencia en los metadatos. Vista con el inserto adentro, corte y capas.
* **Relieve de texto o SVG** proyectado sobre la piel (`engine/mate_deco.py`): el SVG se
  rellena sólido (paths, formas básicas, transform, fill-rule) y se apoya en el radio
  real del mate. En la web se acomoda con un **gumball** (mover sobre la superficie,
  girar y escalar; atajos G, R y S) que lo vuelve a apoyar sobre la piel mientras se
  arrastra.
* **9 tipografías** para el texto (`engine/mate_fuentes.py`): la de trazos de Eden3D y 8
  libres y gruesas, fáciles de imprimir (Archivo Black, Anton, Fredoka, Lilita One, Russo
  One, Bungee, Luckiest Guy y Pacifico; licencias en `engine/fuentes/LICENCIAS.md`,
  convertidas con `tools/fuentes.py`), más un **grosor** para engordar letras y dibujos.
* **Cebar el mate** (`web/mate-cebado.js`): animación de la yerba que cae adentro del
  inserto, el mate que se inclina para armar la **montañita** (ángulo ajustable), el agua
  caliente y transparente que entra por el costado bajo (el agua interactiva del plato de las macetas:
  gotas, olas y ondas al tocarla), la bombilla (5 estilos argentinos: resorte, resorte de
  color, filtro cuadrado, cuchara y pala) y el vapor. **Separar** saca el inserto
  con todo adentro, con animación en loop. El motor le pasa a la web la cavidad del
  inserto (`summary.cavidad`).
* **Medallón encastrable**: el diseño va en una pieza circular aparte que entra en un
  bolsillo del mate (fondo plano, proyectado sobre la piel). La pieza se imprime con la
  base plana en la cama y se descarga como `_MEDALLON.stl` (o en el 3MF).
* **Marca de agua grabada debajo de la base** ("Eden3D" por defecto; con **Pro** se cambia
  el texto o se saca).
* **Cuña** opcional (10–45°, 45° por defecto) con un hueco para el pie, para dejar el
  mate inclinado y armar la montañita; se descarga aparte (`_CUNA.stl`) o en el 3MF.
* Componente de Grasshopper: `grasshopper/gh_mate_hueco.py` (mismo motor con
  booleanas de Rhino y mates propios en Brep/Mesh).

### Sopa de letras 3D

Tercera herramienta: **sopas de letras para imprimir, cortadas en piezas que encastran**
(`web/sopa.html`, motor `engine/sopa_core.py`).

* Escribís las palabras (con Ñ, acentos y espacios: se limpian solas) y la dificultad:
  fácil (→ ↓), media (+ diagonales) o difícil (también al revés). "Otra mezcla" cambia
  la semilla; con la misma semilla sale siempre la misma sopa.
* Tablero con **letras en relieve** (fuente de trazos de `eden_font`) y placa opcional
  con la **lista de palabras**.
* Se corta en **piezas de rompecabezas** según la cama de la impresora (mínimo 2 × 2):
  los cortes van entre celdas (ninguna letra queda partida) y las **lengüetas** van en
  la franja libre entre letras, con **holgura** ajustable (cada lado se corre la mitad).
  Las lengüetas son robustas: tamaño adaptado al espacio libre de cada corte (cuello de
  ≥ 3 mm, cabeza 1,55 veces el cuello), filetes en la raíz y base de 4,5 mm.
* **Bloques para marcar**: todos iguales, uno por letra (se imprimen tantos como letras
  tiene la palabra más larga). Cada bloque encastra en **cualquier** letra: todas las
  letras del tablero miden lo mismo de alto (la Ñ y la Q se aplastan un poco) y el
  hueco del bloque las agarra por arriba y por abajo con el *ajuste*. Se ponen sobre la
  palabra encontrada y se reusan; como son iguales, no delatan dónde está cada palabra.
  En la web, tocar una palabra pone los bloques sobre sus letras.
* Vista 3D con piezas separables y la **solución** resaltada; vista 2D de la sopa.
  Descarga en 3MF (una pieza por objeto, acomodadas en la cama) o STL. Para letras de
  otro color: cambio de filamento a la altura de la base.

### Topper para tortas

Cuarta herramienta: **toppers para tortas en una sola pieza** (`web/topper.html`, motor
`engine/topper_core.py`).

* Hasta **3 líneas** (por ejemplo Feliz / Cumpleaños / el nombre), cada una con su
  **tipografía** y su tamaño: 16 tipografías libres, 11 cursivas (Great Vibes, Dancing
  Script, Lobster, Pacifico, Satisfy, Allura, Cookie, Yellowtail, Kaushan Script,
  Parisienne, Alex Brush) y 5 gruesas. Licencias en `engine/fuentes/LICENCIAS.md`.
* **Siempre unido**: el texto se dibuja en una grilla fina, se le pone el **contorno**
  (primero se cierran las luces entre letras y después se engorda sólo lo pedido, así no
  quedan gordas), se suma el **marco** (círculo, corazón, flor, rombo o sol) y lo que
  queda suelto (tildes, puntos, palabras separadas) se une con **puentes** cortos; un test
  verifica que la pieza es una sola región.
* **Los huecos de las letras quedan abiertos** (la panza de la a, el ojo de la e, el 8):
  el contorno no los tapa.
* **Colores**: un color; **dos alturas** (letras en relieve arriba de la base: en cualquier
  impresora, pausa y cambio de filamento a mano en esa capa, que el reporte indica); o
  **misma altura** (letras al ras, de color en las últimas capas, para AMS / multicolor).
  El 3MF trae base y letras como partes de un objeto para asignar un filamento a cada una.
* **Más de un punto de apoyo**: las líneas se apilan por su perfil (se tocan donde se
  cruzan las letras) y cada una se apoya en la de abajo en al menos dos lugares (si no se
  tocan, un pilar corto en la columna de menos luz); las piezas sueltas grandes se unen
  con dos puentes.
* 1 o 2 **palitos** con punta que bajan `largo` mm por debajo de lo más bajo de la pieza
  (en un corazón se clavan cerca de la punta) y se clavan en material macizo.
* **Años**: el número que cumple (1 a 3 cifras) en cualquier tipografía, solo o con
  estrellas, corazones, corona o "años" abajo; en una pieza aparte, con sus palitos y los
  mismos colores. El 3MF trae el topper y el número uno al lado del otro.
* Vista **en la torta** (`web/torta.js`): crema, chocolate, chocotorta, Oreo, pasta frola,
  rogel, frutillas o selva negra, con texturas dibujadas en el navegador, apoyada en la
  mesa; el topper y el número entran desde arriba y se clavan. O plano, como se imprime.
  **🎉 Cumpleaños**: velitas prendidas, ráfagas y lluvia de confeti que se apoya en la
  torta y la mesa, y la cámara girando. Descarga en 3MF o STL.

### Chapitas para collares

Quinta herramienta: **chapitas con el nombre de tu perro o gato** (`web/chapita.html`,
motor `engine/chapita_core.py`, que reusa la grilla y las tipografías del topper).

* Formas: **hueso, gato, corazón, círculo, óvalo, pescado, huella, estrella, escudo, casita,
  nube y cara de perro**, del ancho pedido, con un
  ojal arriba al centro y el agujero para la argolla del collar (la argolla se ve en el visor).
* El **nombre** (hasta 14 letras) y una **segunda línea** opcional (teléfono, apellido)
  salen lo más grandes que entran sin pisar el borde, el ojal ni las patitas; si la letra
  queda de menos de 4 mm, se avisa.
* Letras **en relieve** (con borde y patitas en el hueso y el óvalo) o **grabadas**.
* Colores: uno; **dos** (las letras arriba, cambio de filamento a mano en la altura que
  indica el reporte); o **al ras, los dos colores en la misma capa, para AMS / AMS lite**. El
  3MF se centra en la cama de la impresora elegida (A1 mini, A1 / P1 / X1 u otra) y ya trae la
  placa en el filamento 1 y las letras en el 2 para Bambu Studio. También se baja en STL.
* **Llavero en el visor** (`web/llavero.js`): argolla partida, cadenita y ganchito. Puesto, la
  chapita cuelga y se hamaca; "Sacar la argolla" anima todo hasta quedar en la mesa con el
  ganchito abierto, y "Poner la argolla" lo vuelve a colgar.

### Trofeos para eventos

Sexta herramienta: **trofeos para torneos y eventos** (`web/trofeo.html`, motor
`engine/trofeo_core.py`, que reusa la grilla y las tipografías del topper).

* Figuras: **estrella, copa, llama, rayo, hojas, pelota** (con su dibujo en relieve) o un
  **número / letra** (hasta 3; las cifras sueltas se unen con un zócalo).
* Dos piezas que encastran: la **figura** se imprime acostada y tiene abajo una espiga
  exacta; la **base** (recta o escalonada) se imprime parada, con la ranura de la espiga
  más la holgura (0,25 mm por defecto) y al menos 4 mm de pared.
* El **texto del evento** en una o dos líneas, lo más grande que entra en el frente de la
  base, en relieve o grabado; opcional, un texto corto en la figura ("1°", "MVP") y un
  borde en relieve.
* Colores: uno, o **dos** (los detalles de la figura con cambio de filamento a la altura
  del grosor y el texto de la base como parte aparte para AMS). Descarga en 3MF (figura y
  base en la cama, cada una con sus partes) o STL por pieza.

### Banda de recibida

Séptima herramienta: **el collar de cuentas de recibida con tu texto** (`web/banda.html`, motor
`engine/banda_core.py`), sacado del modelo de Rhino `Collar_ME_RECIBI`.

* **Un disco por letra** (Ø 38 × 14 mm, borde redondeado) con la letra incrustada 1 mm en las
  dos caras (la de abajo espejada, así se lee al darlo vuelta) y el agujero del hilo de lado a lado.
* Entre palabras un **corazón**, una **pelotita** o nada; el resto del collar con pelotitas y
  corazones alternados (o de un solo tipo) hasta el **largo** pedido, con el texto adelante.
* Todo escala con el diámetro del disco; el agujero se elige para el hilo o elástico (y se
  achica solo si no deja pared hasta la letra).
* Sin booleanas: el disco y el corazón son un "campo de alturas" en y sobre el plano x-z, con
  el tubo del agujero cosido en sus bordes (mallas cerradas de género 1).
* Vista del **collar armado** (acostado en la mesa, con su hilo) o de las **piezas**. Descarga
  en 3MF (todas las cuentas; cada disco con sus partes disco y letras para AMS) o un ZIP con
  un STL por pieza y un LEEME con las cantidades.

### Llaveros con nombre

Octava herramienta: **tandas de llaveros por cantidad** (`web/llaveros.html`, motor
`engine/llavero_core.py`).

* Una **lista de nombres con su cantidad** (`Lucas x10`): genera todos de una vez.
* El llavero **sigue el contorno del nombre**, con el ojal a la izquierda.
* **En relieve** o con los dos colores **en la misma capa** (A1 mini con AMS lite).
* Todo **acomodado en la cama**, en una o varias placas, con vista de cada placa en la impresora.
* Descarga en **3MF por placa** o STL.

### Medallas

Novena herramienta: **tandas de medallas para eventos** (`web/medallas.html`, motor
`engine/medalla_core.py`).

* Por **cantidad**, con estrellas y texto como en la foto de referencia, y el espacio entre estrellas ajustable.
* Un color, el relieve de otro color, o **los dos colores en la misma capa** (AMS).
* **Texto atrás** de la medalla.
* Placas, 3MF, STL y cotizador; **doble clic** en la vista para verla en grande.

### Llavero desde tu logo

Décima herramienta: **un llavero de dos caras a partir de una imagen** (`web/logo.html`,
motor `web/logo-motor.js`).

* Se sube el logo, se separan los colores y se arma el llavero con el **agujero debajo del
  contorno**, sin tocar el dibujo.
* **Bordes lisos**: contornos suavizados, sin escalones de grilla, para menos retracciones.
* Misma capa (AMS) o en relieve.
* Trae un ejemplo y el texto para pedirle el logo a ChatGPT.

En todas las herramientas la vista 3D se mira **desde todos los ángulos**: la cámara gira
libre (también por debajo; la mesa y el escenario se esconden para ver la base) y hay
botones Frente, Atrás, Izq., Der., Arriba, Abajo, 3/4 y 360°.

## Cómo funciona

```
engine/          motor paramétrico en Python puro (el mismo que usa Grasshopper)
                 mate_core.py / mate_web.py: motor del Mate con hueco
                 sopa_core.py / sopa_web.py: motor de la Sopa de letras 3D
                 topper_core.py / topper_web.py: motor del Topper para tortas
                 chapita_core.py / chapita_web.py: motor de las Chapitas para collares
                 trofeo_core.py / trofeo_web.py: motor de los Trofeos para eventos
                 banda_core.py / banda_web.py: motor de la Banda de recibida
                 llavero_core.py / medalla_core.py: Llaveros y Medallas
web/             página estática: App Shell (shell.js), Inicio (index.html), Explorar (herramientas.html), Mis Colecciones
                 (colecciones.html), Makes de la comunidad (makes.html + makes-pagina.js +
                 makes-feedback-rail.js), Tablero de Calidad (calidad/), i18n ES/EN (i18n.js),
                 impresora/recientes (impresoras.js), visor three.js + motor corriendo en el navegador (Pyodide)
supabase/        esquema de la base: cuentas, planes, colecciones, feedback y makes
specs/           requisitos con ID (Spec-Driven Development)
tests/motor/     pytest: geometría, autorriego (booleanas exactas), exportación, licencia
tests/web/       Playwright: la web de punta a punta, con el motor real
tools/           build de la página (incluye Tailwind v3 sin CDN), matriz de trazabilidad, generadores de fondos
grasshopper/     componente de Rhino 8 (Eden3D Studio en Grasshopper)
```

GitHub Pages sólo sirve archivos estáticos, así que **el motor corre dentro del
navegador** con [Pyodide](https://pyodide.org) en un Web Worker: no hay servidor ni
se sube nada. El mismo módulo (`engine/eden_web.py`) se testea con CPython en
`tests/motor`, así que lo que valida la suite es lo que ve el cliente.

## Marca

La identidad visual de El Motorcito (paleta, tipografías, reglas) está en [DESIGN.md](DESIGN.md); sus valores
se consumen desde CSS con [web/tokens.css](web/tokens.css) (`--color-*`, `--font-*`). La **lámina de marca**
(`/marca/`, página interna sin enlace en el menú) muestra la paleta, las tipografías, el logo y ejemplos en tema
claro y oscuro a la vez: [web/marca/index.html](web/marca/index.html). Las variantes del logo están en
`web/assets/marca/elmotorcito-*` y salen de `tools/marca_exportar.py`.

Dos guardas de la batería cuidan que la marca no se ensucie (`tests/motor/test_guardas_marca.py`): ningún color de
interfaz fuera de `web/tokens.css` (lo único que se permite está en la tabla `EXCEPCIONES`, con su motivo: la pieza
3D, el visor, el botón de Google y las paletas de las imágenes de perfil) y el nombre TecnoBear solo en los enlaces a las redes, la
clave del cotizador y el copyright. `tests/web/test_contraste_paginas.py` mide el contraste (AA) de las 16 páginas
en los dos temas y que ninguna desborde a 390 px. Las esquinas son las de `DESIGN.md` (4, 8 y 12 px y la píldora, desde
`--radius-*` de `web/tokens.css`, sin recortes en diagonal) y `tests/web/test_esquinas.py` mira lo pintado: el anillo de
foco entero en los botones principales y ningún texto metido en una esquina.

## Calidad: specs → tests → tablero

1. Cada requisito vive en `specs/*.yml` con un ID (`AUT-001`, `WEB-004`, …) y un
   criterio de aceptación. Ver [specs/README.md](specs/README.md).
2. Cada test declara qué verifica: `@pytest.mark.spec("AUT-001")`.
3. En cada PR, GitHub Actions corre los tests en paralelo (motor en 2 partes y los e2e en 6),
   arma la **matriz de trazabilidad** y aplica el **gate**: falla si una spec activa no tiene
   tests, si un test no está atado a una spec, si referencia un ID inexistente, si falta el
   resultado de alguna parte o si algo falla.
   Un PR de **solo docs** (`docs/`, `Proposals/` y `*.md`) saltea las baterías: corre el chequeo
   de la memoria del equipo y el control de specs por colección, en unos 2 minutos. Corre la
   batería completa, aunque sea un `.md`, lo que toca `specs/` o `.github/`, los `.md` de
   `engine/` y `web/`, `DESIGN.md` y cualquier `.md` que lean los tests o el armado de la web
   (la lista `MD_DEL_PRODUCTO` de `tools/ci_cambios.py`). `main` y el PR hacia `main` corren todo.
4. En `main` se publica la web y el tablero de calidad (con historial por versión).

## Correr en local

```bash
npm ci                                   # Pyodide, three.js y Tailwind para armar la web
pip install -r requirements-dev.txt
python -m playwright install chromium

python tools/build_site.py --out _site   # arma la web
python -m http.server 8000 -d _site      # http://localhost:8000

python -m pytest tests/motor --resultados reports/motor.json
EDEN3D_SITE=_site python -m pytest tests/web --resultados reports/web.json
python tools/spec_matrix.py --strict --resultados reports/motor.json reports/web.json

# opcional: partir una suite en N partes y correr solo la K (como hace el CI)
python -m pytest tests/motor --shard 1/2 --resultados reports/motor-1.json
```

`EDEN3D_TODO=1` corre los tests del motor sobre los 17 diseños (por defecto, una muestra de 4).

## Activar GitHub Pages (una sola vez)

*Settings → Pages → Build and deployment → Source: **GitHub Actions***.

## Licencia

© 2026 Yoel Almirón — El Motorcito. **Todos los derechos reservados.** El repositorio es
público para poder verse, pero no es código abierto.


Propietaria, todos los derechos reservados: [LICENSE](LICENSE). Las bibliotecas de
terceros conservan sus licencias: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
