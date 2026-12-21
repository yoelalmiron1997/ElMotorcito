# Sello de rodillo desde un logotipo

## Referencia y decisión mecánica

El archivo de referencia `Marcador_Rodillo.3mf` contiene dos conjuntos: rodillos de
aproximadamente Ø 56 × 34 mm y Ø 68 × 34 mm, más sus mangos. Se toma esa familia de diámetros
como punto de partida, pero el producto nuevo permite elegir un largo de 30 a 120 mm.

El mango mide 155 mm de largo y 12 mm de espesor. Sus dos brazos de 4 mm dejan
0,55 mm por lado. Cada pivote de radio 3,85 mm entra 2,6 mm en el alojamiento
de Ø 8,4 mm. Ambos diámetros usan el mismo mango para un largo dado.
La holgura y la flexión requieren validación física.

## Del logo a la pieza

La imagen se procesa en el navegador, con 1024 píxeles en su lado mayor. El fondo se estima
en las esquinas de la imagen antes de centrarla. Para fondos transparentes se usa el canal alfa.
El motor interpola los cruces de nivel de la máscara y une los contornos del cilindro y del
relieve con rampas de 1,1 mm de avance axial por mm de relieve. La marca se espeja y puede repetirse de una a cuatro veces.

El motor ajusta la imagen proporcionalmente al 86 % del largo y del arco por repetición.
El control de tamaño parte de ese ajuste (100 %). El máximo aprovecha los márgenes vacíos simétricos y reserva espacio para las rampas y la separación de las marcas.
Calcula el arco en la superficie de contacto, incluido el relieve. «Resultado estampado»
despliega los contornos de la propia malla sobre el papel durante una vuelta completa.
La simulación supone rodadura sin deslizamiento y transferencia de tinta uniforme.

La camisa se construye como una sola malla cerrada: superficie exterior, tubo interior y dos
coronas laterales cosidas por los mismos índices. El paso de muestreo junto a los bordes
es de 0,18 mm como máximo en ambas direcciones. Los tramos axiales lisos se simplifican.

## Salidas

- 3MF con rodillo de pie y mango plano en una cama de 180 × 180 mm.
- STL del rodillo para volver a usar un mango del mismo largo.
- STL del mango estándar adaptado al largo elegido.
