"""Generador de Shikaku con comprobacion de solucion unica."""
import json, random, sys

class Budget(Exception): pass

def gen_partition(w, h, rng, maxa):
    grid = [[-1]*w for _ in range(h)]
    rects = []
    def first_free():
        for r in range(h):
            for c in range(w):
                if grid[r][c] < 0: return (r, c)
        return None
    def rec():
        pos = first_free()
        if pos is None: return True
        r, c = pos
        opts = []
        for hh in range(1, h-r+1):
            if grid[r+hh-1][c] >= 0: break
            for ww in range(1, w-c+1):
                bad = False
                for i in range(hh):
                    if grid[r+i][c+ww-1] >= 0: bad = True; break
                if bad: break
                if hh*ww <= maxa: opts.append((hh, ww))
        rng.shuffle(opts)
        opts.sort(key=lambda t: (t[0]*t[1] == 1))
        for hh, ww in opts:
            idx = len(rects); rects.append((r, c, hh, ww))
            for i in range(hh):
                for j in range(ww): grid[r+i][c+j] = idx
            if rec(): return True
            for i in range(hh):
                for j in range(ww): grid[r+i][c+j] = -1
            rects.pop()
        return False
    return rects if rec() else None


def solve_count(w, h, clues, limit=2, node_limit=400000):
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
                    n = 0
                    for (rr, cc) in cs:
                        if r0 <= rr < r0+hh and c0 <= cc < c0+ww:
                            n += 1
                            if n > 1: break
                    if n == 1: lst.append((r0, c0, hh, ww))
        if not lst: return 0
        cands.append(lst)
    cell_opts = [[[] for _ in range(w)] for _ in range(h)]
    for ci, lst in enumerate(cands):
        for (r0, c0, hh, ww) in lst:
            for i in range(hh):
                for j in range(ww):
                    cell_opts[r0+i][c0+j].append((ci, r0, c0, hh, ww))
    cover = [[False]*w for _ in range(h)]
    used = [False]*len(clues)
    state = {'n': 0, 'c': 0}
    def fits(r0, c0, hh, ww):
        for i in range(hh):
            row = cover[r0+i]
            for j in range(ww):
                if row[c0+j]: return False
        return True
    def dfs():
        if state['c'] >= limit: return
        state['n'] += 1
        if state['n'] > node_limit: raise Budget()
        best = None
        for r in range(h):
            for c in range(w):
                if cover[r][c]: continue
                opts = [o for o in cell_opts[r][c] if not used[o[0]] and fits(o[1], o[2], o[3], o[4])]
                if not opts: return
                if best is None or len(opts) < len(best): best = opts
                if len(best) == 1: break
            if best is not None and len(best) == 1: break
        if best is None:
            state['c'] += 1
            return
        for (ci, r0, c0, hh, ww) in best:
            used[ci] = True
            for i in range(hh):
                for j in range(ww): cover[r0+i][c0+j] = True
            dfs()
            used[ci] = False
            for i in range(hh):
                for j in range(ww): cover[r0+i][c0+j] = False
            if state['c'] >= limit: return
    try:
        dfs()
    except Budget:
        return -1
    return state['c']


def make(w, h, maxa, rng, tries=400):
    for _ in range(tries):
        rects = gen_partition(w, h, rng, maxa)
        if not rects: continue
        if sum(1 for (r, c, hh, ww) in rects if hh*ww == 1) > max(1, len(rects)//8): continue
        for _ in range(12):
            clues = []
            sol = []
            for (r, c, hh, ww) in rects:
                i = rng.randrange(hh); j = rng.randrange(ww)
                clues.append((r+i, c+j, hh*ww))
                sol.append((r, c, hh, ww))
            n = solve_count(w, h, clues, 2)
            if n == 1:
                return {"w": w, "h": h,
                        "clues": [[r, c, v] for (r, c, v) in clues],
                        "sol": [[r, c, hh, ww] for (r, c, hh, ww) in sol]}
    return None


LEVELS = {"medio": (7, 7, 6, 10), "dificil": (10, 10, 9, 10), "maestro": (12, 12, 12, 10)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    rng = random.Random(seed)
    out = {}
    for lv, (w, h, maxa, n) in LEVELS.items():
        lst = []
        guard = 0
        while len(lst) < n and guard < 600:
            guard += 1
            p = make(w, h, maxa, rng, tries=30)
            if p: lst.append(p)
        out[lv] = lst
        print("shikaku", lv, len(lst), file=sys.stderr)
    with open("bank_shikaku.json", "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
