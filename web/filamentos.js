// © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
// Filamentos para la guía PDF (IDV-019): con qué material se imprime la pieza, a qué temperatura
// y qué cuidar. Sin DOM: lo usan el navegador y server/pdf.mjs. Los ids son los del cotizador.
// Los gramos que calcula el motor son de PLA (1,24 g/cm³): se pasan a cada material por densidad.
export const FILAMENTOS = [
  { id: "PLA", nombre: "PLA", densidad: 1.24, boquilla: "200 a 215 °C", cama: "55 a 60 °C",
    notas: ["Es el más fácil de imprimir: no necesita cerramiento.",
      "Se ablanda cerca de los 55 °C: no dejes la pieza al sol dentro de un auto ni cerca de una estufa."] },
  { id: "PETG", nombre: "PETG", densidad: 1.27, boquilla: "230 a 245 °C", cama: "75 a 85 °C",
    notas: ["Aguanta mejor el calor, el agua y los golpes que el PLA.",
      "Pegá la primera capa con un poco más de distancia que el PLA (no la aplastes) y bajá el ventilador al 30–50 %.",
      "Tiende a hacer hilitos: activá la retracción y secá el filamento si está húmedo."] },
  { id: "ABS", nombre: "ABS", densidad: 1.04, boquilla: "240 a 255 °C", cama: "95 a 105 °C",
    notas: ["Imprimilo con cerramiento y sin ventilador: si se enfría rápido se despega o se raja.",
      "Ventilá el lugar: larga olor al imprimir."] },
  { id: "ASA", nombre: "ASA", densidad: 1.07, boquilla: "240 a 260 °C", cama: "95 a 105 °C",
    notas: ["Como el ABS pero resiste el sol: ideal para piezas al aire libre.",
      "Necesita cerramiento y poco ventilador."] },
  { id: "TPU", nombre: "TPU (flexible)", densidad: 1.21, boquilla: "220 a 235 °C", cama: "40 a 60 °C",
    notas: ["Imprimilo despacio (20 a 30 mm/s) y mejor con extrusor directo.",
      "Retracción corta o nula: si no, el filamento se traba.",
      "La pieza queda flexible: las holguras y los encastres se sienten más justos."] },
  { id: "PLA-CF", nombre: "PLA con fibra de carbono", densidad: 1.29, boquilla: "210 a 230 °C", cama: "55 a 60 °C",
    notas: ["Usá boquilla de acero endurecido: la fibra gasta las de bronce.",
      "Queda mate y más rígido, pero más frágil a los golpes."] },
  { id: "PETG-CF", nombre: "PETG con fibra de carbono", densidad: 1.30, boquilla: "240 a 260 °C", cama: "75 a 85 °C",
    notas: ["Usá boquilla de acero endurecido.", "Secá el filamento antes de imprimir."] },
  { id: "PA", nombre: "Nylon (PA)", densidad: 1.14, boquilla: "250 a 270 °C", cama: "70 a 90 °C",
    notas: ["Secalo antes de imprimir (4 a 6 h a 70 °C): absorbe humedad del aire y sale con burbujas.",
      "Necesita cerramiento; en la cama, pegamento o una superficie para nylon.",
      "Queda muy resistente y algo flexible: ideal para piezas que trabajan."] },
  { id: "PC", nombre: "Policarbonato (PC)", densidad: 1.20, boquilla: "260 a 290 °C", cama: "100 a 110 °C",
    notas: ["Necesita cerramiento caliente y boquilla de metal; secalo antes.",
      "Es el más resistente al calor y a los golpes de la lista."] },
];

export function filamento(id) {
  return FILAMENTOS.find((f) => f.id === id) || FILAMENTOS[0];
}

// gramos del material a partir de los gramos de PLA que da el motor
export function gramosDe(gPla, id) {
  return Math.round((+gPla || 0) * filamento(id).densidad / FILAMENTOS[0].densidad * 10) / 10;
}

// la marca que va en el PDF: texto limpio, corto, o nada
export function marcaPdf(m) {
  return String(m ?? "").replace(/\s+/g, " ").trim().slice(0, 40);
}
