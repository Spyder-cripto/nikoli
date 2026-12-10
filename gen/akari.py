"""Generador de Akari (Light Up) con comprobacion de solucion unica."""
import json, random, sys

class Budget(Exception): pass

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def build_segments(w, h, walls):
    seg = {}
    for r in range(h):
        for c in range(w):
            if (r, c) in walls: continue
            cells = [(r, c)]
            for dr, dc in DIRS:
                rr, cc = r+dr, c+dc
                while 0 <= rr < h and 0 <= cc < w and (rr, cc) not in walls:
                    cells.append((rr, cc)); rr += dr; cc += dc
            seg[(r, c)] = cells
    return seg


def random_walls(w, h, rng, frac):
    n = int(round(w*h*frac))
    cells = [(r, c) for r in range(h) for c in range(w)]
    rng.shuffle(cells)
    walls = set()
    for p in cells:
        if len(walls) >= n: break
        walls.add(p)
    return walls


def random_solution(w, h, walls, seg, rng, tries=60):
    for _ in range(tries):
        bulbs = set()
        lit = set()
        ok = True
        while True:
            unlit = [p for p in seg if p not in lit]
            if not unlit: break
            p = rng.choice(unlit)
            cands = [q for q in seg[p] if all(x not in bulbs for x in seg[q])]
            if not cands: ok = False; break
            q = rng.choice(cands)
            bulbs.add(q)
            for x in seg[q]: lit.add(x)
        if ok: return bulbs
    return None


def count_solutions(w, h, walls, clues, seg, limit=2, node_limit=120000):
    whites = list(seg.keys())
    nb = {}
    for p in clues:
        r, c = p
        nb[p] = [q for q in ((r-1, c), (r+1, c), (r, c-1), (r, c+1)) if q in seg]
    state = {'n': 0, 'c': 0}

    def set_bulb(st, q):
        v = st.get(q, 0)
        if v == 2: return False
        if v == 1: return True
        st[q] = 1
        for x in seg[q]:
            if x == q: continue
            if st.get(x, 0) == 1: return False
            st[x] = 2
        return True

    def set_no(st, q):
        v = st.get(q, 0)
        if v == 1: return False
        st[q] = 2
        return True

    def propagate(st):
        changed = True
        while changed:
            changed = False
            for p, k in clues.items():
                b = 0; u = []
                for q in nb[p]:
                    v = st.get(q, 0)
                    if v == 1: b += 1
                    elif v == 0: u.append(q)
                if b > k: return False
                if b + len(u) < k: return False
                if u and b == k:
                    for q in u:
                        if not set_no(st, q): return False
                    changed = True
                elif u and b + len(u) == k:
                    for q in u:
                        if not set_bulb(st, q): return False
                    changed = True
            for p in whites:
                if any(st.get(x, 0) == 1 for x in seg[p]): continue
                cand = [x for x in seg[p] if st.get(x, 0) == 0]
                if not cand: return False
                if len(cand) == 1:
                    if not set_bulb(st, cand[0]): return False
                    changed = True
        return True

    def dfs(st):
        if state['c'] >= limit: return
        state['n'] += 1
        if state['n'] > node_limit: raise Budget()
        if not propagate(st): return
        best = None
        for p in whites:
            if any(st.get(x, 0) == 1 for x in seg[p]): continue
            cand = [x for x in seg[p] if st.get(x, 0) == 0]
            if best is None or len(cand) < len(best): best = cand
        if best is None:
            for p, k in clues.items():
                if sum(1 for q in nb[p] if st.get(q, 0) == 1) != k: return
            state['c'] += 1
            return
        for q in best:
            st2 = dict(st)
            if set_bulb(st2, q): dfs(st2)
            if state['c'] >= limit: return
            if not set_no(st, q): return
    try:
        dfs({})
    except Budget:
        return -1
    return state['c']


def make(w, h, frac, keep, rng, tries=60):
    for _ in range(tries):
        walls = random_walls(w, h, rng, frac)
        seg = build_segments(w, h, walls)
        if not seg: continue
        bulbs = random_solution(w, h, walls, seg, rng)
        if bulbs is None: continue
        full = {}
        for p in walls:
            r, c = p
            k = sum(1 for q in ((r-1, c), (r+1, c), (r, c-1), (r, c+1)) if q in bulbs)
            full[p] = k
        if count_solutions(w, h, walls, full, seg, 2) != 1: continue
        order = list(full.keys())
        rng.shuffle(order)
        clues = dict(full)
        target = int(round(len(full)*keep))
        for p in order:
            if len(clues) <= target: break
            k = clues.pop(p)
            if count_solutions(w, h, walls, clues, seg, 2) != 1:
                clues[p] = k
        grid = []
        for r in range(h):
            row = ""
            for c in range(w):
                if (r, c) in clues: row += str(clues[(r, c)])
                elif (r, c) in walls: row += "#"
                else: row += "."
            grid.append(row)
        return {"w": w, "h": h, "grid": grid,
                "sol": sorted([[r, c] for (r, c) in bulbs])}
    return None


LEVELS = {"medio": (7, 7, 0.22, 0.65, 10),
          "dificil": (10, 10, 0.20, 0.45, 10),
          "maestro": (12, 12, 0.18, 0.28, 10)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 11
    rng = random.Random(seed)
    out = {}
    for lv, (w, h, frac, keep, n) in LEVELS.items():
        lst = []
        guard = 0
        while len(lst) < n and guard < 300:
            guard += 1
            p = make(w, h, frac, keep, rng, tries=8)
            if p: lst.append(p)
        out[lv] = lst
        print("akari", lv, len(lst), file=sys.stderr)
    with open("bank_akari.json", "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
