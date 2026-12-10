"""Sube la dificultad de Akari y Herugolf: ningun nivel sale con reglas directas.

El criterio nuevo para los cuatro juegos es el mismo: todos los puzles deben
exigir prueba corta (suponer algo y ver que se contradice), y los niveles se
distinguen por el tamano del tablero y por la longitud de la cadena, no por
cuantas pistas se regalan.

  Akari     menos paredes numeradas. Con muchas cifras el tablero se ilumina
            solo; quitandolas hay que razonar que casillas quedan a oscuras.
  Herugolf  menos bunkers y mas bolas. Los bunkers eran la muleta que hacia
            unica la solucion y de paso la volvia evidente: cada bola tenia un
            solo camino posible. Con menos, hay que descartar caminos.

De cada tanda de candidatos se queda el que mas prueba corta exige, y a
igualdad, el de cadena mas larga. Todos siguen siendo de solucion unica y
resolubles sin tantear.
"""
import json, random, sys, io, time
import akari as A
import herugolf as H
import logica as L


def marca(st):
    """Para ordenar: primero los que exigen prueba corta, luego cadena larga."""
    return (st["nivel"], st["pruebas"], st["rondas"])


def tanda(nombre, fn, n, cand, etiqueta):
    pool = []; t0 = time.time(); guard = 0
    while len(pool) < cand and guard < cand*60:
        guard += 1
        c = fn()
        if c: pool.append(c)
    pool.sort(key=lambda c: (-c["_m"][0], -c["_m"][1], -c["_m"][2]))
    elegidos = pool[:n]
    print("%s  %d candidatos, elegidos %d  niveles %s  pruebas %s  (%.0fs)"
          % (etiqueta, len(pool), len(elegidos), [c["_m"][0] for c in elegidos],
             [c["_m"][1] for c in elegidos], time.time()-t0), file=sys.stderr)
    for c in elegidos: c.pop("_m", None)
    return elegidos


# ------------------------------------------------------------------ akari
def akari_cand(w, h, frac, keep, rng):
    p = A.make(w, h, frac, keep, rng, tries=20)
    if not p: return None
    st = L.akari(p)
    if st["nivel"] not in (1, 2): return None
    p["_m"] = marca(st)
    return p


# --------------------------------------------------------------- herugolf
def herugolf_cand(w, h, nb, maxn, nbunk, rng):
    p = H.make(w, h, nb, maxn, nbunk, rng, tries=30)
    if not p: return None
    st = L.herugolf(p)
    if st["nivel"] not in (1, 2): return None
    p["_m"] = marca(st)
    return p


AKARI = {"medio": (8, 8, 0.20, 0.34, 10, 22),
         "dificil": (10, 10, 0.18, 0.22, 10, 22),
         "maestro": (12, 12, 0.16, 0.14, 10, 22)}

HERUGOLF = {"medio": (8, 8, 5, 5, 3, 22),
            "dificil": (10, 10, 7, 6, 4, 22),
            "maestro": (12, 12, 9, 6, 5, 22)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 505
    rng = random.Random(seed)

    banco = json.load(io.open("bank_akari.json", encoding="utf-8"))
    for niv, (w, h, frac, keep, n, cand) in AKARI.items():
        banco[niv] = tanda("akari", lambda: akari_cand(w, h, frac, keep, rng),
                           n, cand, "akari " + niv)
    json.dump(banco, io.open("bank_akari.json", "w", encoding="utf-8"),
              separators=(",", ":"))

    banco = json.load(io.open("bank_herugolf.json", encoding="utf-8"))
    for niv, (w, h, nb, maxn, nbunk, cand) in HERUGOLF.items():
        banco[niv] = tanda("herugolf",
                           lambda: herugolf_cand(w, h, nb, maxn, nbunk, rng),
                           10, cand, "herugolf " + niv)
    json.dump(banco, io.open("bank_herugolf.json", "w", encoding="utf-8"),
              separators=(",", ":"))
    print("hecho")
