"""Generador de Slitherlink con comprobacion de solucion unica."""
import json, random, sys

class Budget(Exception): pass

D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def build_index(w, h):
    NH = (h+1)*w
    def hid(r, c): return r*w+c
    def vid(r, c): return NH + r*(w+1)+c
    E = NH + h*(w+1)
    nv = (h+1)*(w+1)
    def vtx(r, c): return r*(w+1)+c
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
        for c in range(w):
            everts[hid(r, c)] = (vtx(r, c), vtx(r, c+1))
    for r in range(h):
        for c in range(w+1):
            everts[vid(r, c)] = (vtx(r, c), vtx(r+1, c))
    cedges = []
    for r in range(h):
        for c in range(w):
            cedges.append((hid(r, c), hid(r+1, c), vid(r, c), vid(r, c+1)))
    ecells = [[] for _ in range(E)]
    for ci, es in enumerate(cedges):
        for e in es: ecells[e].append(ci)
    return E, nv, vinc, everts, cedges, ecells


def count_solutions(w, h, clues, limit=2, node_limit=30000):
    E, nv, vinc, everts, cedges, ecells = build_index(w, h)
    clue_arr = [-1]*(w*h)
    for (r, c), k in clues.items(): clue_arr[r*w+c] = k
    state = {'n': 0, 'c': 0}

    def set_edge(st, e, v, q):
        cur = st[e]
        if cur == v: return True
        if cur != 0: return False
        st[e] = v
        a, b = everts[e]
        q.append((0, a)); q.append((0, b))
        for ci in ecells[e]:
            if clue_arr[ci] >= 0: q.append((1, ci))
        return True

    def propagate(st, q):
        while q:
            kind, i = q.pop()
            if kind == 0:
                n1 = 0; un = []
                for e in vinc[i]:
                    v = st[e]
                    if v == 1: n1 += 1
                    elif v == 0: un.append(e)
                if n1 > 2: return False
                if n1 == 2:
                    for e in un:
                        if not set_edge(st, e, 2, q): return False
                elif n1 == 1:
                    if not un: return False
                    if len(un) == 1 and not set_edge(st, un[0], 1, q): return False
                else:
                    if len(un) == 1 and not set_edge(st, un[0], 2, q): return False
            else:
                k = clue_arr[i]
                n1 = 0; un = []
                for e in cedges[i]:
                    v = st[e]
                    if v == 1: n1 += 1
                    elif v == 0: un.append(e)
                if n1 > k: return False
                if n1 + len(un) < k: return False
                if un and n1 == k:
                    for e in un:
                        if not set_edge(st, e, 2, q): return False
                elif un and n1 + len(un) == k:
                    for e in un:
                        if not set_edge(st, e, 1, q): return False
        return True

    def loop_info(st):
        lines = [e for e in range(E) if st[e] == 1]
        if not lines: return 0, 0
        adj = {}
        for e in lines:
            a, b = everts[e]
            adj.setdefault(a, []).append(e)
            adj.setdefault(b, []).append(e)
        seen = set(); comps = 0; closed = 0
        for e0 in lines:
            if e0 in seen: continue
            comps += 1
            stack = [e0]; seen.add(e0); verts = set()
            while stack:
                x = stack.pop()
                a, b = everts[x]
                verts.add(a); verts.add(b)
                for v in (a, b):
                    for ee in adj[v]:
                        if ee not in seen:
                            seen.add(ee); stack.append(ee)
            if all(len(adj[v]) == 2 for v in verts): closed += 1
        return comps, closed

    def clues_ok(st):
        for i, k in enumerate(clue_arr):
            if k < 0: continue
            n1 = 0
            for e in cedges[i]:
                if st[e] == 1: n1 += 1
            if n1 != k: return False
        return True

    def dfs(st):
        if state['c'] >= limit: return
        state['n'] += 1
        if state['n'] > node_limit: raise Budget()
        comps, closed = loop_info(st)
        if closed > 0:
            if comps > 1 or closed > 1: return
            if clues_ok(st): state['c'] += 1
            return
        pick = None
        for v in range(nv):
            n1 = 0; un = []
            for e in vinc[v]:
                x = st[e]
                if x == 1: n1 += 1
                elif x == 0: un.append(e)
            if n1 == 1 and un:
                pick = un[0]; break
        if pick is None:
            best = None
            for i, k in enumerate(clue_arr):
                if k < 0: continue
                un = [e for e in cedges[i] if st[e] == 0]
                if un and (best is None or len(un) < len(best)): best = un
            if best: pick = best[0]
            else:
                for e in range(E):
                    if st[e] == 0: pick = e; break
        if pick is None: return
        for v in (1, 2):
            st2 = st[:]
            q = []
            if set_edge(st2, pick, v, q) and propagate(st2, q):
                dfs(st2)
            if state['c'] >= limit: return

    st = [0]*E
    q = [(0, i) for i in range(nv)] + [(1, i) for i in range(w*h) if clue_arr[i] >= 0]
    try:
        if not propagate(st, q): return 0
        dfs(st)
    except Budget:
        return -1
    return state['c']


def region_ok(reg, w, h):
    if not reg: return False
    start = next(iter(reg)); seen = {start}; stack = [start]
    while stack:
        r, c = stack.pop()
        for dr, dc in D4:
            p = (r+dr, c+dc)
            if p in reg and p not in seen: seen.add(p); stack.append(p)
    if len(seen) != len(reg): return False
    start = (-1, -1); seen2 = {start}; stack = [start]
    while stack:
        r, c = stack.pop()
        for dr, dc in D4:
            p = (r+dr, c+dc)
            if -1 <= p[0] <= h and -1 <= p[1] <= w and p not in reg and p not in seen2:
                seen2.add(p); stack.append(p)
    if len(seen2) != (h+2)*(w+2) - len(reg): return False
    for r in range(-1, h):
        for c in range(-1, w):
            a = (r, c) in reg; b = (r, c+1) in reg
            d = (r+1, c) in reg; e = (r+1, c+1) in reg
            if (a and e and not b and not d) or (b and d and not a and not e): return False
    return True


def gen_region(w, h, rng, target):
    reg = {(h//2, w//2)}
    for _ in range(target*60):
        if len(reg) >= target: break
        cands = set()
        for (r, c) in reg:
            for dr, dc in D4:
                p = (r+dr, c+dc)
                if 0 <= p[0] < h and 0 <= p[1] < w and p not in reg: cands.add(p)
        if not cands: break
        p = rng.choice(sorted(cands))
        if region_ok(reg | {p}, w, h): reg.add(p)
    for _ in range(target*8):
        if rng.random() < 0.5 and len(reg) > target*0.6:
            p = rng.choice(sorted(reg))
            r2 = set(reg); r2.discard(p)
            if region_ok(r2, w, h): reg = r2
        else:
            cands = set()
            for (r, c) in reg:
                for dr, dc in D4:
                    p = (r+dr, c+dc)
                    if 0 <= p[0] < h and 0 <= p[1] < w and p not in reg: cands.add(p)
            if not cands: continue
            p = rng.choice(sorted(cands))
            if len(reg) < target*1.25 and region_ok(reg | {p}, w, h): reg.add(p)
    return reg


def clues_from(reg, w, h):
    cl = {}
    for r in range(h):
        for c in range(w):
            ins = (r, c) in reg
            k = 0
            for dr, dc in D4:
                if ((r+dr, c+dc) in reg) != ins: k += 1
            cl[(r, c)] = k
    return cl


def loop_edges(reg, w, h):
    """lista de aristas del bucle: ('h',r,c) arriba de la celda / ('v',r,c) a la izquierda."""
    out = []
    for r in range(h+1):
        for c in range(w):
            a = (r-1, c) in reg; b = (r, c) in reg
            if a != b: out.append([0, r, c])
    for r in range(h):
        for c in range(w+1):
            a = (r, c-1) in reg; b = (r, c) in reg
            if a != b: out.append([1, r, c])
    return out


def make(w, h, keep, rng, tries=40, node_limit=30000):
    for _ in range(tries):
        reg = gen_region(w, h, rng, int(w*h*0.42))
        if len(reg) < 4 or not region_ok(reg, w, h): continue
        full = clues_from(reg, w, h)
        if count_solutions(w, h, full, 2, node_limit) != 1: continue
        order = sorted(full.keys()); rng.shuffle(order)
        clues = dict(full)
        target = int(round(w*h*keep))
        for p in order:
            if len(clues) <= target: break
            k = clues.pop(p)
            if count_solutions(w, h, clues, 2, node_limit) != 1:
                clues[p] = k
        grid = []
        for r in range(h):
            grid.append("".join(str(clues[(r, c)]) if (r, c) in clues else "." for c in range(w)))
        return {"w": w, "h": h, "grid": grid, "sol": loop_edges(reg, w, h)}
    return None


LEVELS = {"medio": (6, 6, 0.62, 10), "dificil": (8, 8, 0.50, 10), "maestro": (10, 10, 0.40, 10)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 23
    only = sys.argv[2] if len(sys.argv) > 2 else None
    rng = random.Random(seed)
    out = {}
    for lv, (w, h, keep, n) in LEVELS.items():
        if only and lv != only: continue
        lst = []
        guard = 0
        while len(lst) < n and guard < 200:
            guard += 1
            p = make(w, h, keep, rng, tries=4)
            if p:
                lst.append(p)
                print("slither", lv, len(lst), file=sys.stderr)
        out[lv] = lst
    name = "bank_slither.json" if not only else "bank_slither_%s.json" % only
    with open(name, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
