"""Regenera el banco de Slitherlink exigiendo que se resuelva razonando.

El generador anterior quitaba pistas hasta una fraccion fija y solo comprobaba
que la solucion fuera unica. Solucion unica no es lo mismo que resoluble: habia
puzles a los que solo se llegaba tanteando.

Aqui se parte del tablero con TODAS las pistas y se van quitando de una en una,
devolviendo la pista en cuanto el puzle deja de salir con las tecnicas que le
tocan a su nivel:

    medio    solo reglas directas
    dificil  reglas directas + prueba corta
    maestro  igual, pero quitando todas las que aguante

Un puzle que se resuelve con esas tecnicas tiene solucion unica por
construccion: cada marca se deduce, ninguna se elige.
"""
import json, random, sys, io
import slither as S
import logica as L


def nivel_de(w, h, grid, cap):
    """1 si sale con reglas directas, 2 si hace falta prueba corta, None si no sale.

    cap limita la tecnica permitida (1 o 2); por encima devuelve None.
    """
    p = {"w": w, "h": h, "grid": grid}
    return L.slither(p, cap)


def rejilla(w, h, clues):
    g = []
    for r in range(h):
        fila = ""
        for c in range(w):
            k = clues.get((r, c))
            fila += "." if k is None else str(k)
        g.append(fila)
    return g


def make(w, h, cap, rng, tries=40):
    for _ in range(tries):
        reg = S.gen_region(w, h, rng, target=(w*h)//2)
        if not reg: continue
        todas = S.clues_from(reg, w, h)
        if nivel_de(w, h, rejilla(w, h, todas), cap) is None:
            continue
        orden = list(todas.keys())
        rng.shuffle(orden)
        clues = dict(todas)
        for p0 in orden:
            k = clues.pop(p0)
            if nivel_de(w, h, rejilla(w, h, clues), cap) is None:
                clues[p0] = k
        sol = S.loop_edges(reg, w, h)
        return {"w": w, "h": h, "grid": rejilla(w, h, clues), "sol": sol,
                "pistas": len(clues)}
    return None


NIVELES = {"medio": (6, 6, 1, 10), "dificil": (8, 8, 2, 10), "maestro": (10, 10, 2, 10)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 101
    rng = random.Random(seed)
    out = {}
    for niv, (w, h, cap, n) in NIVELES.items():
        lst = []
        guard = 0
        while len(lst) < n and guard < 400:
            guard += 1
            p = make(w, h, cap, rng, tries=10)
            if p:
                lst.append(p)
                print("slither %s %d/%d  %d pistas" % (niv, len(lst), n, p["pistas"]),
                      file=sys.stderr)
        out[niv] = lst
    json.dump(out, io.open("bank_slither.json", "w", encoding="utf-8"),
              separators=(",", ":"))
    print("hecho")
