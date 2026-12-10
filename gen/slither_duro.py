"""Banco de Slitherlink duro: tableros de unos y doses.

Que un puzle tenga pocas pistas no lo hace dificil. Un cero regala cuatro
cruces y un tres da entrada inmediata, asi que un tablero despejado pero
lleno de ceros y treses se resuelve casi de corrido.

Aqui se quitan PRIMERO los ceros y los treses, y solo despues los unos y
doses. Quedan mas pistas sobre el tablero, pero cada una dice mucho menos:
medido sobre 10x10, las reglas directas bajan del 56% al 15% de las
deducciones, y el resto hay que sacarlo con prueba corta.

El limite sigue intacto: todo puzle debe terminarse con reglas directas y
prueba corta, nunca a ciegas.

    medio    6x6   sin tocar: solo reglas directas, para entrar
    dificil  8x8   casi todo prueba corta
    maestro  12x12 casi todo prueba corta, tablero grande
"""
import json, random, sys, io, time
import slither as S
import logica as L


def rejilla(w, h, clues):
    return ["".join("." if (r, c) not in clues else str(clues[(r, c)])
                    for c in range(w)) for r in range(h)]


def candidato(w, h, rng):
    reg = S.gen_region(w, h, rng, target=(w*h)//2)
    if not reg: return None
    todas = S.clues_from(reg, w, h)
    if L.slither({"w": w, "h": h, "grid": rejilla(w, h, todas)}, 2) is None:
        return None
    fuertes = [p for p, k in todas.items() if k in (0, 3, 4)]
    flojas = [p for p, k in todas.items() if k in (1, 2)]
    rng.shuffle(fuertes); rng.shuffle(flojas)
    clues = dict(todas)
    for p0 in fuertes + flojas:          # primero las que mas regalan
        k = clues.pop(p0)
        if L.slither({"w": w, "h": h, "grid": rejilla(w, h, clues)}, 2) is None:
            clues[p0] = k
    g = rejilla(w, h, clues)
    st = L.slither({"w": w, "h": h, "grid": g})
    if st["nivel"] not in (1, 2): return None
    total = st["pasos"] + st["pruebas"]
    return {"w": w, "h": h, "grid": g, "sol": S.loop_edges(reg, w, h),
            "pistas": len(clues),
            "regaladas": sum(1 for k in clues.values() if k in (0, 3)),
            "duro": st["pruebas"] / total if total else 0,
            "pruebas": st["pruebas"]}


NIVELES = {"dificil": (8, 8, 10, 14), "maestro": (12, 12, 10, 12)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 303
    rng = random.Random(seed)
    banco = json.load(io.open("bank_slither.json", encoding="utf-8"))
    for niv, (w, h, n, cand) in NIVELES.items():
        pool = []; t0 = time.time()
        while len(pool) < cand:
            c = candidato(w, h, rng)
            if c:
                pool.append(c)
                print("slither %s %2d/%d  %d pistas, %d regaladas, %.0f%% prueba corta (%.0fs)"
                      % (niv, len(pool), cand, c["pistas"], c["regaladas"],
                         100*c["duro"], time.time()-t0), file=sys.stderr)
        # gana el que mas depende de la prueba corta; a igualdad, menos pistas
        pool.sort(key=lambda c: (-c["duro"], c["pistas"]))
        elegidos = pool[:n]
        print(niv, "dureza:", ["%.0f%%" % (100*c["duro"]) for c in elegidos],
              file=sys.stderr)
        for c in elegidos:
            for k in ("pistas", "regaladas", "duro", "pruebas"): c.pop(k, None)
        banco[niv] = elegidos
    json.dump(banco, io.open("bank_slither.json", "w", encoding="utf-8"),
              separators=(",", ":"))
    print("hecho")
