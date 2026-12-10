"""Comprueba banco a banco: la solucion guardada es valida y la solucion es unica."""
import json, sys
import shikaku, akari, slither, herugolf

bad = 0
def fail(msg):
    global bad
    bad += 1
    print("  FALLO:", msg)

# ---------------- shikaku ----------------
d = json.load(open("bank_shikaku.json"))
for lv, lst in d.items():
    for i, p in enumerate(lst):
        w, h = p["w"], p["h"]
        cov = [[0]*w for _ in range(h)]
        clues = {(r, c): v for r, c, v in p["clues"]}
        for (r, c, hh, ww) in p["sol"]:
            n = 0
            for a in range(hh):
                for b in range(ww):
                    cov[r+a][c+b] += 1
                    if (r+a, c+b) in clues:
                        n += 1
                        if clues[(r+a, c+b)] != hh*ww: fail("shikaku %s#%d area" % (lv, i))
            if n != 1: fail("shikaku %s#%d %d pistas en un rectangulo" % (lv, i, n))
        if any(x != 1 for row in cov for x in row): fail("shikaku %s#%d no teselada" % (lv, i))
        n = shikaku.solve_count(w, h, [tuple(x) for x in p["clues"]], 2)
        if n != 1: fail("shikaku %s#%d soluciones=%s" % (lv, i, n))
    print("shikaku", lv, len(lst), "ok")

# ---------------- akari ----------------
d = json.load(open("bank_akari.json"))
for lv, lst in d.items():
    for i, p in enumerate(lst):
        w, h = p["w"], p["h"]
        walls = set(); clues = {}
        for r, row in enumerate(p["grid"]):
            for c, ch in enumerate(row):
                if ch != ".":
                    walls.add((r, c))
                    if ch != "#": clues[(r, c)] = int(ch)
        seg = akari.build_segments(w, h, walls)
        bulbs = set((r, c) for r, c in p["sol"])
        lit = set()
        for b in bulbs:
            if b in walls: fail("akari %s#%d bombilla en pared" % (lv, i))
            for x in seg[b]:
                if x != b and x in bulbs: fail("akari %s#%d dos bombillas se ven" % (lv, i))
                lit.add(x)
        for q in seg:
            if q not in lit: fail("akari %s#%d casilla a oscuras" % (lv, i))
        for (r, c), k in clues.items():
            n = sum(1 for q in ((r-1, c), (r+1, c), (r, c-1), (r, c+1)) if q in bulbs)
            if n != k: fail("akari %s#%d numero %d != %d" % (lv, i, n, k))
        n = akari.count_solutions(w, h, walls, clues, seg, 2)
        if n != 1: fail("akari %s#%d soluciones=%s" % (lv, i, n))
    print("akari", lv, len(lst), "ok")

# ---------------- slitherlink ----------------
d = json.load(open("bank_slither.json"))
for lv, lst in d.items():
    for i, p in enumerate(lst):
        w, h = p["w"], p["h"]
        deg = {}
        edges = set()
        for t, r, c in p["sol"]:
            if t == 0: a, b = (r, c), (r, c+1)
            else: a, b = (r, c), (r+1, c)
            edges.add((t, r, c))
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        if any(v != 2 for v in deg.values()): fail("slither %s#%d grado != 2" % (lv, i))
        # conectividad del bucle
        adj = {}
        for t, r, c in edges:
            a, b = ((r, c), (r, c+1)) if t == 0 else ((r, c), (r+1, c))
            adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
        start = next(iter(adj)); seen = {start}; stack = [start]
        while stack:
            x = stack.pop()
            for y in adj[x]:
                if y not in seen: seen.add(y); stack.append(y)
        if len(seen) != len(adj): fail("slither %s#%d bucle partido" % (lv, i))
        clues = {}
        for r, row in enumerate(p["grid"]):
            for c, ch in enumerate(row):
                if ch != ".": clues[(r, c)] = int(ch)
        for (r, c), k in clues.items():
            n = 0
            if (0, r, c) in edges: n += 1
            if (0, r+1, c) in edges: n += 1
            if (1, r, c) in edges: n += 1
            if (1, r, c+1) in edges: n += 1
            if n != k: fail("slither %s#%d pista %d != %d" % (lv, i, n, k))
        n = slither.count_solutions(w, h, clues, 2, 200000)
        if n != 1: fail("slither %s#%d soluciones=%s" % (lv, i, n))
    print("slither", lv, len(lst), "ok")

# ---------------- herugolf ----------------
d = json.load(open("bank_herugolf.json"))
for lv, lst in d.items():
    for i, p in enumerate(lst):
        w, h = p["w"], p["h"]
        holes = set(); bunk = set(); balls = []
        for r, row in enumerate(p["grid"]):
            for c, ch in enumerate(row):
                if ch == "H": holes.add((r, c))
                elif ch == "~": bunk.add((r, c))
                elif ch.isdigit(): balls.append((r, c, int(ch)))
        used = set(); hit = set()
        for plan in p["sol"]:
            pts = [tuple(q) for q in plan]
            start = pts[0]
            ball = [b for b in balls if (b[0], b[1]) == start]
            if not ball: fail("herugolf %s#%d salida sin bola" % (lv, i)); continue
            n = ball[0][2]
            cells = [start]
            for k in range(1, len(pts)):
                a, b = pts[k-1], pts[k]
                d_ = n - (k - 1)
                dr = (b[0] > a[0]) - (b[0] < a[0]); dc = (b[1] > a[1]) - (b[1] < a[1])
                if dr and dc: fail("herugolf %s#%d golpe en diagonal" % (lv, i))
                dist = abs(b[0]-a[0]) + abs(b[1]-a[1])
                if dist != d_: fail("herugolf %s#%d distancia %d != %d" % (lv, i, dist, d_))
                for s in range(1, d_+1):
                    cells.append((a[0]+dr*s, a[1]+dc*s))
                if k < len(pts)-1 and b in holes: fail("herugolf %s#%d no se detuvo en el hoyo" % (lv, i))
                if b in bunk: fail("herugolf %s#%d cae en bunker" % (lv, i))
            if pts[-1] not in holes: fail("herugolf %s#%d no acaba en hoyo" % (lv, i))
            if pts[-1] in hit: fail("herugolf %s#%d dos bolas al mismo hoyo" % (lv, i))
            hit.add(pts[-1])
            for q in cells:
                if q in used: fail("herugolf %s#%d caminos cruzados" % (lv, i))
                used.add(q)
        if len(p["sol"]) != len(balls): fail("herugolf %s#%d faltan caminos" % (lv, i))
        n = herugolf.count_solutions(w, h, bunk, holes, balls, 2, 400000)
        if n != 1: fail("herugolf %s#%d soluciones=%s" % (lv, i, n))
    print("herugolf", lv, len(lst), "ok")

print("\nFALLOS:", bad)
sys.exit(1 if bad else 0)
