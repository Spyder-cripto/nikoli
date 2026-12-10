"""Mide cuanta deduccion hace falta en cada puzle de los cuatro bancos.

Resuelve cada puzle como lo haria una persona, en dos niveles de tecnica:

  tecnica 1  reglas directas: lo que esta forzado se ve mirando una pista,
             un vertice o una casilla.
  tecnica 2  prueba corta: suponer una cosa, ver que se contradice enseguida
             y quedarse con la contraria. Es lo que todo el mundo hace cuando
             las reglas directas se atascan.

Si ni con eso sale, cuenta cuantas veces hay que elegir a ciegas (tanteos).

Por puzle devuelve:
  nivel   1 = sale con reglas directas
          2 = hace falta prueba corta
          3 = hace falta tantear
  rondas  pasadas de razonamiento encadenadas
  pasos   deducciones directas
  pruebas deducciones conseguidas por prueba corta
  tanteos elecciones a ciegas
"""
import json, sys, io

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def resumen(nivel, rondas, pasos, pruebas, tanteos):
    return {"nivel": nivel, "rondas": rondas, "pasos": pasos,
            "pruebas": pruebas, "tanteos": tanteos}


# --------------------------------------------------------------- shikaku
def shikaku(p):
    w, h = p["w"], p["h"]
    clues = [tuple(x) for x in p["clues"]]
    cs = [(r, c) for r, c, v in clues]
    cands = []
    for (r, c, v) in clues:
        lst = []
        for hh in range(1, v+1):
            if v % hh: continue
            ww = v//hh
            if hh > h or ww > w: continue
            for r0 in range(max(0, r-hh+1), min(r, h-hh)+1):
                for c0 in range(max(0, c-ww+1), min(c, w-ww)+1):
                    if sum(1 for (rr, cc) in cs
                           if r0 <= rr < r0+hh and c0 <= cc < c0+ww) == 1:
                        lst.append((r0, c0, hh, ww))
        cands.append(lst)

    def libre(x, cov):
        r0, c0, hh, ww = x
        return all(not cov[r0+i][c0+j] for i in range(hh) for j in range(ww))

    def pon(x, cov):
        r0, c0, hh, ww = x
        for i in range(hh):
            for j in range(ww): cov[r0+i][c0+j] = True

    def opciones(r, c, cov, puesto):
        out = []
        for ci in range(len(clues)):
            if puesto[ci]: continue
            for x in cands[ci]:
                if x[0] <= r < x[0]+x[2] and x[1] <= c < x[1]+x[3] and libre(x, cov):
                    out.append((ci, x))
        return out

    def directas(cov, puesto):
        rondas = pasos = 0
        while True:
            hubo = False
            for ci in range(len(clues)):
                if puesto[ci]: continue
                vs = [x for x in cands[ci] if libre(x, cov)]
                if not vs: return None
                if len(vs) == 1:
                    pon(vs[0], cov); puesto[ci] = vs[0]; pasos += 1; hubo = True
            if not hubo:
                for r in range(h):
                    for c in range(w):
                        if cov[r][c]: continue
                        op = opciones(r, c, cov, puesto)
                        if not op: return None
                        if len(op) == 1:
                            ci, x = op[0]
                            pon(x, cov); puesto[ci] = x; pasos += 1; hubo = True
            if not hubo: return rondas, pasos
            rondas += 1

    def completo(puesto): return all(puesto)

    def prueba_corta(cov, puesto):
        """Descarta opciones que se contradicen enseguida. Devuelve nº de fijadas."""
        hechas = 0
        for r in range(h):
            for c in range(w):
                if cov[r][c]: continue
                op = opciones(r, c, cov, puesto)
                if len(op) < 2: continue
                buenas = []
                for ci, x in op:
                    c2 = [f[:] for f in cov]; p2 = list(puesto)
                    pon(x, c2); p2[ci] = x
                    if directas(c2, p2) is not None: buenas.append((ci, x))
                    if len(buenas) > 1: break
                if not buenas: return None
                if len(buenas) == 1:
                    ci, x = buenas[0]
                    pon(x, cov); puesto[ci] = x; hechas += 1
        return hechas

    def resolver(cov, puesto, tanteos, pruebas):
        while True:
            d = directas(cov, puesto)
            if d is None: return None
            if completo(puesto): return 0, 0, pruebas, tanteos
            n = prueba_corta(cov, puesto)
            if n is None: return None
            if n == 0: break
            pruebas += n
        mejor = None
        for r in range(h):
            for c in range(w):
                if cov[r][c]: continue
                op = opciones(r, c, cov, puesto)
                if not op: return None
                if mejor is None or len(op) < len(mejor): mejor = op
        if mejor is None: return None
        for ci, x in mejor:
            c2 = [f[:] for f in cov]; p2 = list(puesto)
            pon(x, c2); p2[ci] = x
            res = resolver(c2, p2, tanteos+1, pruebas)
            if res: return res
        return None

    cov = [[False]*w for _ in range(h)]; puesto = [None]*len(clues)
    d = directas(cov, puesto)
    if d is None: return resumen(0, 0, 0, 0, -1)
    if completo(puesto): return resumen(1, d[0], d[1], 0, 0)
    res = resolver(cov, puesto, 0, 0)
    if not res: return resumen(0, 0, 0, 0, -1)
    _, _, pruebas, tanteos = res
    return resumen(3 if tanteos else 2, d[0], d[1], pruebas, tanteos)


# ----------------------------------------------------------------- akari
def akari(p):
    w, h = p["w"], p["h"]
    grid = p["grid"]
    muros = {(r, c) for r in range(h) for c in range(w) if grid[r][c] != "."}
    pistas = {(r, c): int(grid[r][c]) for r in range(h) for c in range(w)
              if grid[r][c].isdigit()}
    seg = {}
    for r in range(h):
        for c in range(w):
            if (r, c) in muros: continue
            vis = [(r, c)]
            for dr, dc in DIRS:
                rr, cc = r+dr, c+dc
                while 0 <= rr < h and 0 <= cc < w and (rr, cc) not in muros:
                    vis.append((rr, cc)); rr += dr; cc += dc
            seg[(r, c)] = vis
    blancas = list(seg.keys())
    nb = {q: [x for x in ((q[0]-1, q[1]), (q[0]+1, q[1]),
                          (q[0], q[1]-1), (q[0], q[1]+1)) if x in seg]
          for q in pistas}

    def bomb(st, q):
        v = st.get(q, 0)
        if v == 2: return False
        if v == 1: return True
        st[q] = 1
        for x in seg[q]:
            if x == q: continue
            if st.get(x, 0) == 1: return False
            st[x] = 2
        return True

    def nada(st, q):
        if st.get(q, 0) == 1: return False
        st[q] = 2
        return True

    def directas(st):
        rondas = pasos = 0
        while True:
            hubo = False
            for q, k in pistas.items():
                b = 0; u = []
                for x in nb[q]:
                    v = st.get(x, 0)
                    if v == 1: b += 1
                    elif v == 0: u.append(x)
                if b > k or b + len(u) < k: return None
                if u and b == k:
                    for x in u:
                        if not nada(st, x): return None
                    pasos += len(u); hubo = True
                elif u and b + len(u) == k:
                    for x in u:
                        if not bomb(st, x): return None
                    pasos += len(u); hubo = True
            for q in blancas:
                if any(st.get(x, 0) == 1 for x in seg[q]): continue
                cand = [x for x in seg[q] if st.get(x, 0) == 0]
                if not cand: return None
                if len(cand) == 1:
                    if not bomb(st, cand[0]): return None
                    pasos += 1; hubo = True
            if not hubo: return rondas, pasos
            rondas += 1

    def completo(st):
        return (all(any(st.get(x, 0) == 1 for x in seg[q]) for q in blancas) and
                all(sum(1 for x in nb[q] if st.get(x, 0) == 1) == k
                    for q, k in pistas.items()))

    def prueba_corta(st):
        hechas = 0
        for q in blancas:
            if st.get(q, 0) != 0: continue
            st1 = dict(st)
            ok1 = bomb(st1, q) and directas(st1) is not None
            st2 = dict(st)
            ok2 = nada(st2, q) and directas(st2) is not None
            if not ok1 and not ok2: return None
            if not ok1:
                if not nada(st, q): return None
                hechas += 1
            elif not ok2:
                if not bomb(st, q): return None
                hechas += 1
        return hechas

    def resolver(st, tanteos, pruebas):
        while True:
            if directas(st) is None: return None
            if completo(st): return pruebas, tanteos
            n = prueba_corta(st)
            if n is None: return None
            if n == 0: break
            pruebas += n
        mejor = None
        for q in blancas:
            if any(st.get(x, 0) == 1 for x in seg[q]): continue
            cand = [x for x in seg[q] if st.get(x, 0) == 0]
            if mejor is None or len(cand) < len(mejor): mejor = cand
        if not mejor: return None
        for q in mejor:
            st2 = dict(st)
            if bomb(st2, q):
                res = resolver(st2, tanteos+1, pruebas)
                if res: return res
            if not nada(st, q): return None
        return None

    st = {}
    d = directas(st)
    if d is None: return resumen(0, 0, 0, 0, -1)
    if completo(st): return resumen(1, d[0], d[1], 0, 0)
    res = resolver(st, 0, 0)
    if not res: return resumen(0, 0, 0, 0, -1)
    pruebas, tanteos = res
    return resumen(3 if tanteos else 2, d[0], d[1], pruebas, tanteos)


# ----------------------------------------------------------- slitherlink
def slither(p, cap=None):
    """Con cap=1 o 2 devuelve solo la tecnica necesaria (1, 2 o None), sin tantear."""
    w, h = p["w"], p["h"]
    NH = (h+1)*w
    hid = lambda r, c: r*w+c
    vid = lambda r, c: NH + r*(w+1)+c
    E = NH + h*(w+1)
    vtx = lambda r, c: r*(w+1)+c
    vinc = []
    for r in range(h+1):
        for c in range(w+1):
            es = []
            if c > 0: es.append(hid(r, c-1))
            if c < w: es.append(hid(r, c))
            if r > 0: es.append(vid(r-1, c))
            if r < h: es.append(vid(r, c))
            vinc.append(es)
    everts = [None]*E
    for r in range(h+1):
        for c in range(w): everts[hid(r, c)] = (vtx(r, c), vtx(r, c+1))
    for r in range(h):
        for c in range(w+1): everts[vid(r, c)] = (vtx(r, c), vtx(r+1, c))
    cedges = [(hid(r, c), hid(r+1, c), vid(r, c), vid(r, c+1))
              for r in range(h) for c in range(w)]
    pista = [-1]*(w*h)
    for r in range(h):
        for c in range(w):
            ch = p["grid"][r][c]
            if ch.isdigit(): pista[r*w+c] = int(ch)
    cont = {"pasos": 0}

    def marca(st, e, v):
        if st[e] == v: return True
        if st[e] != 0: return False
        st[e] = v; cont["pasos"] += 1
        return True

    def cerrado_antes(st):
        """True si ya hay un bucle cerrado que no puede ser la solucion."""
        lineas = [e for e in range(E) if st[e] == 1]
        if not lineas: return False
        adj = {}
        for e in lineas:
            a, b = everts[e]
            adj.setdefault(a, []).append(e); adj.setdefault(b, []).append(e)
        vistos = set()
        for e0 in lineas:
            if e0 in vistos: continue
            pila = [e0]; vistos.add(e0); comp = {e0}; verts = set()
            while pila:
                x = pila.pop()
                for v in everts[x]:
                    verts.add(v)
                    for ee in adj[v]:
                        if ee not in vistos:
                            vistos.add(ee); comp.add(ee); pila.append(ee)
            if all(len(adj[v]) == 2 for v in verts):
                if len(comp) != len(lineas): return True
                for i, k in enumerate(pista):
                    if k >= 0 and sum(1 for e in cedges[i] if st[e] == 1) != k:
                        return True
        return False

    def directas(st):
        rondas = 0
        while True:
            hubo = False
            for i in range(len(vinc)):
                n1 = 0; un = []
                for e in vinc[i]:
                    if st[e] == 1: n1 += 1
                    elif st[e] == 0: un.append(e)
                if n1 > 2: return None
                if n1 == 2 and un:
                    for e in un:
                        if not marca(st, e, 2): return None
                    hubo = True
                elif n1 == 1 and not un: return None
                elif n1 == 1 and len(un) == 1:
                    if not marca(st, un[0], 1): return None
                    hubo = True
                elif n1 == 0 and len(un) == 1:
                    if not marca(st, un[0], 2): return None
                    hubo = True
            for i, k in enumerate(pista):
                if k < 0: continue
                n1 = 0; un = []
                for e in cedges[i]:
                    if st[e] == 1: n1 += 1
                    elif st[e] == 0: un.append(e)
                if n1 > k or n1 + len(un) < k: return None
                if un and n1 == k:
                    for e in un:
                        if not marca(st, e, 2): return None
                    hubo = True
                elif un and n1 + len(un) == k:
                    for e in un:
                        if not marca(st, e, 1): return None
                    hubo = True
            if cerrado_antes(st): return None
            if not hubo: return rondas
            rondas += 1

    def resuelto(st):
        if any(v == 0 for v in st): return False
        lineas = [e for e in range(E) if st[e] == 1]
        if not lineas: return False
        adj = {}
        for e in lineas:
            a, b = everts[e]
            adj.setdefault(a, []).append(e); adj.setdefault(b, []).append(e)
        if any(len(v) != 2 for v in adj.values()): return False
        vistos = {lineas[0]}; pila = [lineas[0]]
        while pila:
            x = pila.pop()
            for v in everts[x]:
                for ee in adj[v]:
                    if ee not in vistos: vistos.add(ee); pila.append(ee)
        if len(vistos) != len(lineas): return False
        return all(k < 0 or sum(1 for e in cedges[i] if st[e] == 1) == k
                   for i, k in enumerate(pista))

    def prueba_corta(st):
        hechas = 0
        for e in range(E):
            if st[e] != 0: continue
            a = list(st); a[e] = 1
            ok1 = directas(a) is not None
            b = list(st); b[e] = 2
            ok2 = directas(b) is not None
            if not ok1 and not ok2: return None
            if not ok1:
                st[e] = 2; hechas += 1
                if directas(st) is None: return None
            elif not ok2:
                st[e] = 1; hechas += 1
                if directas(st) is None: return None
        return hechas

    def resolver(st, tanteos, pruebas, prof=0):
        while True:
            if directas(st) is None: return None
            if resuelto(st): return pruebas, tanteos
            if all(v != 0 for v in st): return None
            n = prueba_corta(st)
            if n is None: return None
            if n == 0: break
            pruebas += n
        if prof > 30: return None
        libres = [e for e in range(E) if st[e] == 0]
        if not libres: return None
        e = max(libres, key=lambda e: sum(1 for v in everts[e]
                                          for ee in vinc[v] if st[ee] == 1))
        for v in (1, 2):
            st2 = list(st); st2[e] = v
            res = resolver(st2, tanteos+1, pruebas, prof+1)
            if res: return res
        return None

    st = [0]*E
    ron = directas(st)
    if cap is not None:
        if ron is None: return None
        if resuelto(st): return 1
        if cap < 2: return None
        while True:
            n = prueba_corta(st)
            if n is None: return None
            if directas(st) is None: return None
            if resuelto(st): return 2
            if n == 0: return None
    if ron is None: return resumen(0, 0, 0, 0, -1)
    if resuelto(st): return resumen(1, ron, cont["pasos"], 0, 0)
    pasos1 = cont["pasos"]
    res = resolver(st, 0, 0)
    if not res: return resumen(0, 0, 0, 0, -1)
    pruebas, tanteos = res
    return resumen(3 if tanteos else 2, ron, pasos1, pruebas, tanteos)


# -------------------------------------------------------------- herugolf
def herugolf(p):
    w, h = p["w"], p["h"]
    grid = p["grid"]
    bunkers = set(); hoyos = set(); bolas = []
    for r in range(h):
        for c in range(w):
            ch = grid[r][c]
            if ch == "~": bunkers.add((r, c))
            elif ch == "H": hoyos.add((r, c))
            elif ch.isdigit(): bolas.append((r, c, int(ch)))

    def caminos(idx, usado, libres):
        r0, c0, n = bolas[idx]
        out = []
        def rec(r, c, d, path):
            if d <= 0: return
            for dr, dc in DIRS:
                cells = []; bien = True
                for i in range(1, d+1):
                    rr, cc = r+dr*i, c+dc*i
                    if not (0 <= rr < h and 0 <= cc < w): bien = False; break
                    q = (rr, cc)
                    if q in usado or q in path: bien = False; break
                    cells.append(q)
                if not bien: continue
                land = cells[-1]
                if land in bunkers: continue
                np = path | set(cells)
                if land in libres: out.append((np, land))
                else: rec(land[0], land[1], d-1, np)
        rec(r0, c0, n, frozenset([(r0, c0)]))
        return out

    def directas(usado, libres, falta):
        rondas = pasos = 0
        while True:
            hubo = False
            opc = {}
            for idx in falta:
                ps = caminos(idx, usado, libres)
                if not ps: return None
                opc[idx] = ps
            for idx, ps in opc.items():
                if len(ps) == 1:
                    cells, hoyo = ps[0]
                    usado = usado | cells; libres = libres - {hoyo}
                    falta = [x for x in falta if x != idx]
                    pasos += 1; hubo = True
                    break
            if not hubo:
                for hoyo in libres:
                    quien = [(idx, [x for x in ps if x[1] == hoyo])
                             for idx, ps in opc.items()]
                    quien = [(i, l) for i, l in quien if l]
                    if not quien: return None
                    if len(quien) == 1 and len(quien[0][1]) == 1:
                        idx = quien[0][0]; cells, hoyo = quien[0][1][0]
                        usado = usado | cells; libres = libres - {hoyo}
                        falta = [x for x in falta if x != idx]
                        pasos += 1; hubo = True
                        break
            if not hubo: return rondas, pasos, usado, libres, falta
            rondas += 1

    def prueba_corta(usado, libres, falta):
        hechas = 0
        cambio = True
        while cambio and falta:
            cambio = False
            for idx in list(falta):
                ps = caminos(idx, usado, libres)
                if not ps: return None
                buenas = []
                for cells, hoyo in ps:
                    resto = [x for x in falta if x != idx]
                    if directas(usado | cells, libres - {hoyo}, resto) is not None:
                        buenas.append((cells, hoyo))
                    if len(buenas) > 1: break
                if not buenas: return None
                if len(buenas) == 1:
                    cells, hoyo = buenas[0]
                    usado = usado | cells; libres = libres - {hoyo}
                    falta = [x for x in falta if x != idx]
                    hechas += 1; cambio = True
        return hechas, usado, libres, falta

    def resolver(usado, libres, falta, tanteos, pruebas):
        while True:
            d = directas(usado, libres, falta)
            if d is None: return None
            _, _, usado, libres, falta = d
            if not falta: return pruebas, tanteos
            pc = prueba_corta(usado, libres, falta)
            if pc is None: return None
            n, usado, libres, falta = pc
            if not falta: return pruebas+n, tanteos
            if n == 0: break
            pruebas += n
        mejor = None; bidx = None
        for idx in falta:
            ps = caminos(idx, usado, libres)
            if not ps: return None
            if mejor is None or len(ps) < len(mejor): mejor, bidx = ps, idx
        resto = [x for x in falta if x != bidx]
        for cells, hoyo in mejor:
            res = resolver(usado | cells, libres - {hoyo}, resto, tanteos+1, pruebas)
            if res: return res
        return None

    d = directas(frozenset(), frozenset(hoyos), list(range(len(bolas))))
    if d is None: return resumen(0, 0, 0, 0, -1)
    if not d[4]: return resumen(1, d[0], d[1], 0, 0)
    res = resolver(frozenset(), frozenset(hoyos), list(range(len(bolas))), 0, 0)
    if not res: return resumen(0, 0, 0, 0, -1)
    pruebas, tanteos = res
    return resumen(3 if tanteos else 2, d[0], d[1], pruebas, tanteos)


# ------------------------------------------------------------------ main
JUEGOS = [("shikaku", shikaku), ("slither", slither),
          ("herugolf", herugolf), ("akari", akari)]
NIVELES = ["medio", "dificil", "maestro"]

if __name__ == "__main__":
    salida = {}
    for nombre, fn in JUEGOS:
        banco = json.load(io.open("bank_%s.json" % nombre, encoding="utf-8"))
        salida[nombre] = {}
        for nivel in NIVELES:
            filas = []
            for i, pz in enumerate(banco[nivel]):
                filas.append(fn(pz))
                print("%s %s %d %s" % (nombre, nivel, i, filas[-1]), file=sys.stderr)
            salida[nombre][nivel] = filas
    json.dump(salida, io.open("logica.json", "w", encoding="utf-8"))
    print("hecho")
