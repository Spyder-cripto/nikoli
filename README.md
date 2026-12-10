# Cuatro de Nikoli

Cuatro puzles japoneses en el navegador, en pixel art multicolor, con tres niveles cada uno:
**Medio**, **Difícil** y **Maestro**.

👉 **[Jugar](https://spyder-cripto.github.io/nikoli/)**

## Los juegos

| Juego | De qué va |
|---|---|
| **Shikaku** | Partir la cuadrícula en rectángulos; cada uno contiene un solo número, que es su área. |
| **Slitherlink** | Unir puntos hasta formar un único bucle cerrado; cada número dice cuántos de sus cuatro lados lo forman. |
| **Herugolf** | Meter cada bola en un hoyo. El número es la distancia del primer golpe, y cada golpe siguiente mide uno menos. |
| **Akari** | Colocar bombillas hasta iluminar toda la sala, sin que dos se vean entre sí. |

## Los puzles

120 puzles, 10 por juego y nivel. Ninguno está copiado: se generan y después se comprueban
uno a uno con solucionadores propios. Los 120 pasan dos pruebas distintas:

1. **Solución única.** Un contador de soluciones recorre el puzle entero y se detiene en
   cuanto encuentra una segunda. Ninguno la tiene.
2. **Se resuelve razonando.** Un segundo solucionador juega como una persona, con dos
   técnicas: *reglas directas* (lo que está forzado mirando una pista, un vértice o una
   casilla) y *prueba corta* (suponer algo, ver que se contradice enseguida y quedarse con
   lo contrario). Los 120 se terminan así, **sin elegir nunca a ciegas**.

Son dos cosas distintas: un puzle puede tener solución única y aun así no haber manera de
llegar a ella razonando. La dificultad de cada nivel está medida con la segunda prueba,
no con el número de pistas. En Slitherlink, de hecho, se quitan todas las pistas que el
razonamiento aguante, empezando por los unos y doses, que es lo que deja tableros de
ceros y treses:

| Juego | Medio | Difícil | Maestro |
|---|---|---|---|
| Shikaku | 3,2 rondas · 15 deducciones | 4,5 · 22 | 6,1 · 29 |
| Slitherlink | solo reglas directas | prueba corta · 22 pistas de 64 | prueba corta · 33 pistas de 100 |
| Herugolf | 4 golpes forzados | 5,6 | 8 |
| Akari | 2,8 rondas · 17 deducciones | 36 | 50 |

- En `gen/` están los generadores, el verificador y `logica.py`, que es el que mide las
  deducciones; producen `puzles.js` ya comprobado.
- Cada puzle guarda también su solución, que es lo que usan los botones **Pista** y **Solución**.

## Detalles

- Sin dependencias ni instalación: HTML, CSS y JavaScript a pelo.
- Tablero en `<canvas>`, con ratón o dedo. En Shikaku se arrastra; en Slitherlink se puede
  arrastrar para encadenar líneas.
- Tema oscuro y claro, efectos de sonido chiptune generados en el navegador, y marcas de
  tiempo guardadas en el propio navegador.

## Ficheros

```
index.html   estructura y estilos
juego.js     los cuatro juegos: reglas, dibujo y comprobación
puzles.js    los 120 puzles con su solución
gen/         generadores y verificador (Python)
```

Hecho con [Claude Code](https://claude.com/claude-code).
