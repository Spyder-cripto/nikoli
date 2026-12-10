# Cuatro de Nikoli

Cuatro puzles japoneses en el navegador, en pixel art multicolor, con tres niveles cada uno:
**Medio**, **Difícil** y **Maestro**.

👉 **[Jugar](https://spyder-cripto.github.io/cuatro-de-nikoli/)**

## Los juegos

| Juego | De qué va |
|---|---|
| **Shikaku** | Partir la cuadrícula en rectángulos; cada uno contiene un solo número, que es su área. |
| **Slitherlink** | Unir puntos hasta formar un único bucle cerrado; cada número dice cuántos de sus cuatro lados lo forman. |
| **Herugolf** | Meter cada bola en un hoyo. El número es la distancia del primer golpe, y cada golpe siguiente mide uno menos. |
| **Akari** | Colocar bombillas hasta iluminar toda la sala, sin que dos se vean entre sí. |

## Los puzles

120 puzles, 10 por juego y nivel. Ninguno está copiado: se generan y después se comprueban
uno a uno con un solucionador propio, de modo que **todos tienen una única solución** y se
pueden sacar por lógica, sin probar al azar.

- En `gen/` están los generadores y el verificador (Python); producen `puzles.js` ya comprobado.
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
