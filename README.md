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
llegar a ella razonando.

**Ningún nivel se resuelve solo con reglas directas**, tampoco el medio. Lo que distingue a
los tres es el tamaño del tablero y cuánta prueba corta hace falta. Y la dificultad no se
busca quitando pistas, sino quitando las que regalan: un cero en Slitherlink da cuatro
cruces gratis y un rectángulo de una casilla en Shikaku se coloca solo, así que se retiran
primero esos y quedan tableros de unos y doses, que dicen mucho menos cada uno.

| Juego | Medio (8×8) | Difícil (10×10) | Maestro (12×12) |
|---|---|---|---|
| Shikaku | 4 deducciones por prueba corta | 9 | 10 |
| Slitherlink | 27 | 46 | 64 |
| Herugolf | 4 caminos descartados | 5 | 7 |
| Akari | 22 deducciones por prueba corta | 33 | 37 |

En Slitherlink maestro, las reglas directas no aportan **nada**: el 100% de las marcas sale
de suponer y comprobar.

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
