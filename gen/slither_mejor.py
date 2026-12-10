"""Banco de Slitherlink con pocas pistas y cadenas largas, sin dejar de ser logico.

La version anterior quitaba pistas en orden aleatorio y se paraba en cuanto
ninguna mas salia. Eso daba tableros resolubles pero cargados de pistas.

Aqui se aprieta por tres lados:

  1. Se intentan quitar primero los UNOS y DOSES, y solo despues los ceros y
     treses. Un cero o un tres restringe mucho mas, asi que conservarlos deja
     tableros con menos pistas y mas mordiente.
  2. Se generan muchos candidatos (bucles distintos y barajas distintas) y se
     puntuan: gana el que menos pistas deja; a igualdad, el que exige cadena
     mas larga.
  3. El limite sigue siendo el mismo: todo puzle debe terminarse con reglas
     directas y prueba corta. Nunca a ciegas.
"""
import json, random, sys, io, time
import slither as S
import logica as L


def rejilla(w, h, clues):
    return ["".join("." if (r, c) not in clues else str(clues[(r, c)])
                    for c in range(w)) for r in range(h)]


def candidato(w, h, cap, rng):
    reg = S.gen_region(w, h, rng, target=(w*h)//2)
    if not reg: return None
    todas = S.clues_from(reg, w, h)
    if L.slither({"w": w, "h": h, "grid": rejilla(w, h, todas)}, cap) is None:
        return None
    # primero los poco informativos, luego los ceros y treses
    flojas = [p for p, k in todas.items() if k in (1, 2)]
    fuertes = [p for p, k in todas.items() if k in (0, 3, 4)]
    rng.shuffle(flojas); rng.shuffle(fuertes)
    clues = dict(todas)
    for p0 in flojas + fuertes:
        k = clues.pop(p0)
        if L.slither({"w": w, "h": h, "grid": rejilla(w, h, clues)}, cap) is None:
            clues[p0] = k
    g = rejilla(w, h, clues)
    st = L.slither({"w": w, "h": h, "grid": g})
    if st["nivel"] not in (1, 2): return None
    return {"w": w, "h": h, "grid": g, "sol": S.loop_edges(reg, w, h),
            "pistas": len(clues), "rondas": st["rondas"],
            "cadena": st["rondas"] + st["pruebas"], "nivel": st["nivel"]}


def tanda(w, h, cap, rng, n, candidatos, etiqueta):
    pool = []
    t0 = time.time()
    while len(pool) < candidatos:
        c = candidato(w, h, cap, rng)
        if c:
            pool.append(c)
            print("%s  %2d/%d  %2d pistas  cadena %d  (%.0fs)"
                  % (etiqueta, len(pool), candidatos, c["pistas"], c["cadena"],
                     time.time()-t0), file=sys.stderr)
    pool.sort(key=lambda c: (c["pistas"], -c["cadena"]))
    return pool[:n]


NIVELES = {"dificil": (8, 8, 2, 10, 26), "maestro": (10, 10, 2, 10, 26)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 202
    rng = random.Random(seed)
    banco = json.load(io.open("bank_slither.json", encoding="utf-8"))
    for niv, (w, h, cap, n, cand) in NIVELES.items():
        mejores = tanda(w, h, cap, rng, n, cand, "slither " + niv)
        for p in mejores:
            for k in ("rondas", "cadena", "nivel"): p.pop(k, None)
        banco[niv] = mejores
        print(niv, "pistas:", [p["pistas"] for p in mejores], file=sys.stderr)
    for niv in banco:
        for p in banco[niv]: p.pop("pistas", None)
    json.dump(banco, io.open("bank_slither.json", "w", encoding="utf-8"),
              separators=(",", ":"))
    print("hecho")
