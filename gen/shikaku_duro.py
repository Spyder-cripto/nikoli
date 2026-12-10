"""Banco de Shikaku duro: sin areas pequenas y con el reparto de pistas mas exigente.

El banco anterior se caia solo. En maestro, 14 pistas eran unos (una casilla:
rectangulo resuelto sin pensar) y el 39% eran doses y treses, que apenas tienen
colocaciones posibles. Encadenando esas, el tablero se resolvia de corrido.

Dos cambios:

  1. Area minima por nivel. En maestro ningun rectangulo baja de 4 casillas, asi
     que ninguna pista se coloca sola. Se prefieren ademas las areas que admiten
     varias formas (4, 6, 8, 9, 12: cuadrado, tira, media tira...) frente a los
     primos, que solo dan tiras.
  2. Para cada reparto en rectangulos se prueban muchas colocaciones de las
     cifras y se mide cada una con logica.py. Gana la que obliga a usar prueba
     corta, y a igualdad, la de cadena de razonamiento mas larga.

El limite no cambia: solucion unica y resoluble con reglas directas y prueba
corta, sin tantear.
"""
import json, random, sys, io, time
import shikaku as K
import logica as L

RICAS = {4, 6, 8, 9, 12, 10, 16, 18}   # areas con varias formas posibles


def reparto(w, h, rng, mina, maxa):
    """Como gen_partition pero con area minima y prefiriendo areas ricas."""
    grid = [[-1]*w for _ in range(h)]
    rects = []

    def primera():
        for r in range(h):
            for c in range(w):
                if grid[r][c] < 0: return (r, c)
        return None

    def rec(prof=0):
        if prof > 400: return False
        pos = primera()
        if pos is None: return True
        r, c = pos
        opts = []
        for hh in range(1, h-r+1):
            if grid[r+hh-1][c] >= 0: break
            for ww in range(1, w-c+1):
                mal = False
                for i in range(hh):
                    if grid[r+i][c+ww-1] >= 0: mal = True; break
                if mal: break
                a = hh*ww
                if mina <= a <= maxa: opts.append((hh, ww))
        rng.shuffle(opts)
        opts.sort(key=lambda t: (t[0]*t[1] not in RICAS, t[0] == 1 or t[1] == 1))
        for hh, ww in opts:
            idx = len(rects); rects.append((r, c, hh, ww))
            for i in range(hh):
                for j in range(ww): grid[r+i][c+j] = idx
            if rec(prof+1): return True
            for i in range(hh):
                for j in range(ww): grid[r+i][c+j] = -1
            rects.pop()
        return False

    return rects if rec() else None


def candidato(w, h, mina, maxa, rng, repartos=30):
    rects = reparto(w, h, rng, mina, maxa)
    if not rects: return None
    mejor = None
    for _ in range(repartos):
        clues = []
        for (r, c, hh, ww) in rects:
            clues.append((r + rng.randrange(hh), c + rng.randrange(ww), hh*ww))
        if K.solve_count(w, h, clues, 2) != 1: continue
        p = {"w": w, "h": h, "clues": [[r, c, v] for (r, c, v) in clues],
             "sol": [[r, c, hh, ww] for (r, c, hh, ww) in rects]}
        st = L.shikaku(p)
        if st["nivel"] not in (1, 2): continue
        marca = (st["nivel"], st["rondas"], st["pruebas"])
        if mejor is None or marca > mejor[0]:
            mejor = (marca, p, st)
    if not mejor: return None
    _, p, st = mejor
    p["nivel"] = st["nivel"]; p["rondas"] = st["rondas"]; p["pruebas"] = st["pruebas"]
    return p


NIVELES = {"dificil": (10, 10, 3, 9, 10, 20), "maestro": (12, 12, 4, 12, 10, 20)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 404
    rng = random.Random(seed)
    banco = json.load(io.open("bank_shikaku.json", encoding="utf-8"))
    for niv, (w, h, mina, maxa, n, cand) in NIVELES.items():
        pool = []; t0 = time.time(); guard = 0
        while len(pool) < cand and guard < cand*40:
            guard += 1
            c = candidato(w, h, mina, maxa, rng)
            if c:
                pool.append(c)
                print("shikaku %s %2d/%d  nivel %d  %d rondas  %d pruebas (%.0fs)"
                      % (niv, len(pool), cand, c["nivel"], c["rondas"],
                         c["pruebas"], time.time()-t0), file=sys.stderr)
        pool.sort(key=lambda c: (-c["nivel"], -c["rondas"], -c["pruebas"]))
        elegidos = pool[:n]
        print(niv, "niveles:", [c["nivel"] for c in elegidos],
              "rondas:", [c["rondas"] for c in elegidos], file=sys.stderr)
        for c in elegidos:
            for k in ("nivel", "rondas", "pruebas"): c.pop(k, None)
        banco[niv] = elegidos
    json.dump(banco, io.open("bank_shikaku.json", "w", encoding="utf-8"),
              separators=(",", ":"))
    print("hecho")
