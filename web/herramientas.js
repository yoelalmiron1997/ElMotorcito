// © 2026 TecnoBear — Yoel Almirón. Todos los derechos reservados.
// Catálogo del inicio: una entrada por herramienta, en el orden en que se muestran (primero el
// llavero con tu logo, el producto estrella). Para sumar una herramienta nueva,
// agregá su entrada acá (y su pop-up en index.html si querés uno con detalles).
// La imagen de la tarjeta es la miniatura 16:9: miniaturas/<id>.webp (1200×675) y <id>_600.webp.
// Las miniaturas ya traen dibujado su cartelito arriba a la izquierda ("Impresión 3D", "Nuevo"…),
// por eso la tarjeta no le superpone otro. rubros: los dos de abajo, con su ícono.
// "¿Qué querés crear?": filtros por lo que la persona quiere hacer. Cada herramienta lleva una o
// más (necesidades) y el buscador usa además sus alias (nombres con los que se la busca) y sus
// intenciones (para qué la busca: "empresa", "souvenir"…, que se muestran como sugerencias).
export const NECESIDADES = [
  { id: "logo", nombre: "Con mi logo", icono: "destello" },
  { id: "nombres", nombre: "Con nombres", icono: "lapiz" },
  { id: "eventos", nombre: "Eventos", icono: "copa" },
  { id: "hogar", nombre: "Hogar y plantas", icono: "planta" },
  { id: "mascotas", nombre: "Mascotas", icono: "pata" },
  { id: "juegos", nombre: "Juegos y educación", icono: "pieza" },
];

export const CATEGORIAS = [
  { id: "impresion", nombre: "Impresión 3D", icono: "cubo" },
  { id: "personalizacion", nombre: "Personalización", icono: "lapiz" },
  { id: "entretenimiento", nombre: "Entretenimiento", icono: "pieza" },
];

export const HERRAMIENTAS = [
  {
    id: "logo", ruta: "logo.html", modal: "logo-modal", categoria: "personalizacion",
    nombre: "Llavero desde tu logo", corto: "Llavero desde tu logo",
    descripcion: "Subí el logo redondo de tu marca y el de atrás: sale el llavero de dos caras, plano o en relieve, para la A1 mini.",
    imagen: "assets/herramientas/miniaturas/logo_600.webp", imagen2x: "assets/herramientas/miniaturas/logo.webp",
    alt: "Dos llaveros redondos impresos en 3D: el frente celeste dice Santa Teresita, Costa Acuática, con un pulpo rojo, y el dorso tiene el ícono de Instagram y el usuario Costa.acuatica, sobre una mesa de madera",
    testImagen: "tool-imagen-logo", foco: "50% 50%",
    etiqueta: { icono: "destello", texto: "Nuevo" }, rubros: [{ icono: "lapiz", texto: "Personalización" }, { icono: "cubo", texto: "Multicolor" }],
    tags: ["3MF", "STL", "Multicolor"],
    producto: "Llavero con tu logo", necesidades: ["logo"], accion: "Crear llavero con mi logo", personaliza: ["Logo", "Forma", "Tamaño", "Dorso"], alias: ["llavero con logo", "llavero de marca", "llavero con mi logo", "llavero", "logo", "marca", "sticker"], intenciones: ["empresa", "negocio", "emprendimiento", "emprendedor", "comercio", "souvenir", "merchandising", "merch", "regalo empresarial", "local", "pyme"],
  },
  {
    id: "rodillo", ruta: "rodillo.html", modal: "rodillo-modal", categoria: "personalizacion",
    nombre: "Sello de rodillo desde tu logo", corto: "Sello de rodillo",
    descripcion: "Subí tu logo y armá un rodillo del largo que necesites, con relieve espejado y mango adaptable.",
    imagen: "assets/herramientas/miniaturas/rodillo_600.jpg", imagen2x: "assets/herramientas/miniaturas/rodillo.jpg",
    alt: "Sello de rodillo azul con mango recto y una huella estampada sobre papel kraft",
    testImagen: "tool-imagen-rodillo", foco: "50% 50%",
    etiqueta: { icono: "destello", texto: "Nuevo" }, rubros: [{ icono: "lapiz", texto: "Personalización" }, { icono: "engranaje", texto: "Herramientas" }],
    tags: ["3MF", "STL", "Logo"],
    producto: "Sellos de rodillo", necesidades: ["logo"], accion: "Crear sello de rodillo", personaliza: ["Logo", "Largo", "Relieve", "Repeticiones"], alias: ["sello", "rodillo", "sello de rodillo", "rodillo con logo", "tampón", "estampador"], intenciones: ["empresa", "negocio", "emprendimiento", "packaging", "cajas", "papel", "arcilla", "galletitas"],
  },
  {
    id: "llaveros", ruta: "llaveros.html", modal: "llaveros-modal", categoria: "personalizacion",
    nombre: "Llaveros con nombre", corto: "Llaveros con nombre",
    descripcion: "Escribí la lista de nombres con su cantidad y bajá todos los llaveros acomodados en la cama.",
    imagen: "assets/herramientas/miniaturas/llaveros_600.webp", imagen2x: "assets/herramientas/miniaturas/llaveros.webp",
    alt: "Llaveros impresos en 3D con los nombres Lucas, Sofía, Mateo, Emma, Valentín, Roma y Olivia en letras blancas en relieve sobre bases de colores, con sus argollas, sobre una mesa de madera",
    testImagen: "tool-imagen-llaveros", foco: "50% 50%",
    etiqueta: { icono: "destello", texto: "Nuevo" }, rubros: [{ icono: "lapiz", texto: "Personalización" }, { icono: "cubo", texto: "Por cantidad" }],
    tags: ["3MF", "STL", "Por cantidad"],
    producto: "Llaveros con nombre", necesidades: ["nombres"], accion: "Crear llaveros", personaliza: ["Nombres", "Cantidades", "Tipografía", "Colores"], alias: ["llavero", "llaveros con nombre", "llavero con nombre", "llaveros personalizados", "nombres", "nombre"], intenciones: ["souvenir", "regalo", "cumpleaños", "egresados", "evento", "fiesta"],
  },
  {
    id: "mate", ruta: "mate.html", modal: "mate-modal", categoria: "impresion",
    nombre: "Mate con hueco", corto: "Mate con hueco",
    descripcion: "Elegí el modelo de mate y generá el hueco exacto para tu polímero escalonado o polímero base.",
    imagen: "assets/herramientas/miniaturas/mate_600.webp", imagen2x: "assets/herramientas/miniaturas/mate.webp",
    alt: "Mate impreso en 3D color terracota con su bombilla, sobre una mesa de madera en el jardín",
    testImagen: "tool-imagen-mate", foco: "50% 45%",
    etiqueta: { icono: "cubo", texto: "Impresión 3D" }, rubros: [{ icono: "cubo", texto: "Impresión 3D" }, { icono: "engranaje", texto: "Accesorios" }],
    tags: ["3MF", "STL", "Guía PDF"],
    producto: "Mates", necesidades: ["hogar"], accion: "Diseñar mate", personaliza: ["Modelo", "Hueco", "Texto o SVG", "Color"], alias: ["mate", "mate con hueco", "mate imperial", "polimero", "yerba"], intenciones: ["regalo", "souvenir", "argentina"],
  },
  {
    id: "macetas", ruta: "macetas.html", modal: "tool-modal", categoria: "impresion",
    nombre: "Generador de macetas con autorriego", corto: "Macetas con autorriego",
    descripcion: "Diseñá macetas en 3D con autorriego, listas para imprimir y con su guía de cuidados.",
    imagen: "assets/herramientas/miniaturas/macetas_600.webp", imagen2x: "assets/herramientas/miniaturas/macetas.webp",
    alt: "Maceta clara impresa en 3D con una suculenta, sobre su plato con agua, en una mesa de madera en el jardín",
    testImagen: "tool-imagen", foco: "50% 50%",
    etiqueta: { icono: "cubo", texto: "Impresión 3D" }, rubros: [{ icono: "cubo", texto: "Impresión 3D" }, { icono: "planta", texto: "Hogar y plantas" }],
    tags: ["3MF", "STL", "Guía PDF"],
    producto: "Macetas", necesidades: ["hogar"], accion: "Diseñar maceta", personaliza: ["Modelo", "Tamaño", "Plato", "Color"], alias: ["maceta", "macetas con autorriego", "autorriego", "planta", "suculenta", "maceta autorriego", "plato"], intenciones: ["regalo", "hogar", "jardin", "deco", "decoracion", "vivero"],
  },
  {
    id: "topper", ruta: "topper.html", modal: "topper-modal", categoria: "personalizacion",
    nombre: "Topper para tortas", corto: "Topper para tortas",
    descripcion: "Escribí el texto, elegí la tipografía y generá tu topper listo para imprimir.",
    imagen: "assets/herramientas/miniaturas/topper_600.webp", imagen2x: "assets/herramientas/miniaturas/topper.webp",
    alt: "Topper impreso en 3D que dice Feliz Cumpleaños y un número 1 con estrellas, clavado en una torta",
    testImagen: "tool-imagen-topper", foco: "50% 50%",
    etiqueta: { icono: "lapiz", texto: "Personalización" }, rubros: [{ icono: "lapiz", texto: "Personalización" }, { icono: "torta", texto: "Eventos" }],
    tags: ["3MF", "STL", "Guía PDF"],
    producto: "Toppers", necesidades: ["eventos", "nombres"], accion: "Crear topper", personaliza: ["Texto", "Tipografía", "Número", "Marco"], alias: ["topper", "toppers para tortas", "torta", "cumpleaños", "adorno de torta", "feliz cumple"], intenciones: ["fiesta", "evento", "casamiento", "bautismo", "cumple", "regalo"],
  },
  {
    id: "chapita", ruta: "chapita.html", modal: "chapita-modal", categoria: "personalizacion",
    nombre: "Chapitas para collares", corto: "Chapitas para collares",
    descripcion: "Creá la chapita de tu mascota con su nombre, patitas y la forma que quieras.",
    imagen: "assets/herramientas/miniaturas/chapita_600.webp", imagen2x: "assets/herramientas/miniaturas/chapita.webp",
    alt: "Chapita impresa en 3D con forma de hueso, azul con el nombre Roma, borde y patitas en blanco, sobre una mesa de madera",
    testImagen: "tool-imagen-chapita", foco: "50% 50%",
    etiqueta: { icono: "destello", texto: "Nuevo" }, rubros: [{ icono: "lapiz", texto: "Personalización" }, { icono: "pata", texto: "Mascotas" }],
    tags: ["3MF", "STL", "Guía PDF"],
    producto: "Chapitas para mascotas", necesidades: ["mascotas", "nombres"], accion: "Crear chapita", personaliza: ["Nombre", "Teléfono", "Forma", "Colores"], alias: ["chapita", "chapa", "collar", "mascota", "perro", "gato", "identificacion", "placa"], intenciones: ["regalo", "veterinaria", "petshop"],
  },
  {
    id: "trofeo", ruta: "trofeo.html", modal: "trofeo-modal", categoria: "personalizacion",
    nombre: "Trofeos para eventos", corto: "Trofeos para eventos",
    descripcion: "Diseñá trofeos con figura, texto y base, listos para imprimir en 3D.",
    imagen: "assets/herramientas/miniaturas/trofeo_600.webp", imagen2x: "assets/herramientas/miniaturas/trofeo.webp",
    alt: "Trofeo impreso en 3D: una estrella dorada sobre una base negra que dice Campeón, Torneo 2026, en una oficina",
    testImagen: "tool-imagen-trofeo", foco: "60% 50%",
    etiqueta: { icono: "destello", texto: "Nuevo" }, rubros: [{ icono: "lapiz", texto: "Personalización" }, { icono: "copa", texto: "Eventos" }],
    tags: ["3MF", "STL", "Guía PDF"],
    producto: "Trofeos", necesidades: ["eventos"], accion: "Diseñar trofeo", personaliza: ["Figura", "Texto", "Base"], alias: ["trofeo", "copa", "premio", "trofeos para eventos"], intenciones: ["torneo", "competencia", "premiacion", "deporte", "evento"],
  },
  {
    id: "medallas", ruta: "medallas.html", modal: "medallas-modal", categoria: "personalizacion",
    nombre: "Medallas", corto: "Medallas",
    descripcion: "Texto arriba y abajo, el número o una pelota en el centro, y toda la tanda acomodada en la cama.",
    imagen: "assets/herramientas/miniaturas/medallas_600.webp", imagen2x: "assets/herramientas/miniaturas/medallas.webp",
    alt: "Medallas doradas impresas en 3D: una de la Escuela de Fútbol La Gloria con una pelota y la palabra Campeón, y otra con el número 1 entre laureles",
    testImagen: "tool-imagen-medallas", foco: "50% 40%",
    etiqueta: { icono: "destello", texto: "Nuevo" }, rubros: [{ icono: "lapiz", texto: "Personalización" }, { icono: "cubo", texto: "Por cantidad" }],
    tags: ["3MF", "STL", "Por cantidad"],
    producto: "Medallas", necesidades: ["eventos"], accion: "Diseñar medallas", personaliza: ["Textos", "Centro", "Cantidad"], alias: ["medalla", "medallas", "premio"], intenciones: ["torneo", "deporte", "futbol", "evento", "escuela", "competencia"],
  },
  {
    id: "banda", ruta: "banda.html", modal: "banda-modal", categoria: "personalizacion",
    nombre: "Banda de recibida", corto: "Banda de recibida",
    descripcion: "Armá el collar de cuentas con ME RECIBÍ, el nombre o la carrera, listo para imprimir.",
    imagen: "assets/herramientas/miniaturas/banda_600.webp", imagen2x: "assets/herramientas/miniaturas/banda.webp",
    alt: "Collar de recibida impreso en 3D: discos blancos con letras negras que dicen ME RECIBÍ, corazones rosas y pelotitas fucsia",
    testImagen: "tool-imagen-banda", foco: "50% 40%",
    etiqueta: { icono: "destello", texto: "Nuevo" }, rubros: [{ icono: "lapiz", texto: "Personalización" }, { icono: "birrete", texto: "Egresados" }],
    tags: ["3MF", "STL", "Guía PDF"],
    producto: "Banda de recibida", necesidades: ["eventos", "nombres"], accion: "Armar banda", personaliza: ["Texto", "Nombre", "Colores"], alias: ["banda", "recibida", "collar de recibida", "me recibi", "egreso"], intenciones: ["egresados", "graduacion", "universidad", "regalo"],
  },
  {
    id: "sopa", ruta: "sopa.html", modal: "sopa-modal", categoria: "entretenimiento",
    nombre: "Sopa de letras 3D", corto: "Sopa de letras 3D",
    descripcion: "Escribí tus palabras, generá tu sopa de letras y bajá las piezas listas para imprimir.",
    imagen: "assets/herramientas/miniaturas/sopa_600.webp", imagen2x: "assets/herramientas/miniaturas/sopa.webp",
    alt: "Sopa de letras impresa en 3D, blanca con letras rojas en relieve, con la lista de palabras",
    testImagen: "tool-imagen-sopa", foco: "50% 50%",
    etiqueta: { icono: "pieza", texto: "Entretenimiento" }, rubros: [{ icono: "pieza", texto: "Entretenimiento" }, { icono: "birrete", texto: "Educativo" }],
    tags: ["3MF", "STL", "Guía PDF"],
    producto: "Sopa de letras", necesidades: ["juegos"], accion: "Armar sopa de letras", personaliza: ["Palabras", "Dificultad", "Piezas"], alias: ["sopa de letras", "sopa", "juego", "rompecabezas", "puzzle"], intenciones: ["educativo", "escuela", "docente", "chicos", "aula"],
  }
];

export const REDES = [
  { id: "youtube", nombre: "YouTube", usuario: "@TecnoBearARG", url: "https://www.youtube.com/@TecnoBearARG" },
  { id: "instagram", nombre: "Instagram", usuario: "@elmotorcito3d", url: "https://www.instagram.com/elmotorcito3d/" },
];
