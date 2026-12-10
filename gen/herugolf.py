"""Generador de Herugolf con comprobacion de solucion unica."""
import json, random, sys

class Budget(Exception): pass

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def try_path(start, n, used, w, h, rng):
    local = [start]
    landings = []
    r, c = start
    d = n
    while d > 0:
        dirs = list(DIRS); rng.shuffle(dirs)
        moved = False
        for dr, dc in dirs:
            cells = []; good = True
            for i in range(1, d+1):
                rr, cc = r+dr*i, c+dc*i
                if not (0 <= rr < h and 0 <= cc < w): good = False; break
                p = (rr, cc)
                if p in used or p in local: good = False; break
                cells.append(p)
            if not good: continue
            land = cells[-1]
            local.extend(cells); landings.append(land)
            if d == 1 or rng.random() < (0.3 if d > 2 else 0.55):
                return local, landings, land
            r, c = land; d -= 1; moved = True
            break
        if not moved: return None
    return None


def count_solutions(w, h, bunkers, holes, balls, limit=2, node_limit=150000):
    state = {'n': 0, 'c': 0}

    def paths_for(idx, used, holes_free):
        r0, c0, n = balls[idx]
        out = []
        def rec(r, c, d, path):
            if d <= 0: return
            for dr, dc in DIRS:
                cells = []; good = True
                for i in range(1, d+1):
                    rr, cc = r+dr*i, c+dc*i
                    if not (0 <= rr < h and 0 <= cc < w): good = False; break
                    p = (rr, cc)
                    if p in used or p in path: good = False; break
                    cells.append(p)
                if not good: continue
                land = cells[-1]
                if land in bunkers: continue
                np = path | set(cells)
                if land in holes_free:
                    out.append((np, land))
                else:
                    rec(land[0], land[1], d-1, np)
        rec(r0, c0, n, frozenset([(r0, c0)]))
        return out

    def dfs(used, holes_free, left):
        if state['c'] >= limit: return
        state['n'] += 1
        if state['n'] > node_limit: raise Budget()
        if not left:
            state['c'] += 1
            return
        best = None; bidx = None
        for idx in left:
            ps = paths_for(idx, used, holes_free)
            if not ps: return
            if best is None or len(ps) < len(best):
                best = ps; bidx = idx
            if len(best) == 1: break
        rest = [x for x in left if x != bidx]
        for (cells, hole) in best:
            dfs(used | cells, holes_free - {hole}, rest)
            if state['c'] >= limit: return

    try:
        dfs(frozenset(), frozenset(holes), list(range(len(balls))))
    except Budget:
        return -1
    return state['c']


def make(w, h, nballs, maxn, nbunk, rng, tries=250):
    for _ in range(tries):
        used = set(); holes = set(); balls = []; landings = set(); starts = set()
        plans = []
        ok = True
        for _b in range(nballs):
            free = [(r, c) for r in range(h) for c in range(w) if (r, c) not in used]
            rng.shuffle(free)
            got = False
            for start in free[:40]:
                n = rng.randint(2, maxn)
                res = try_path(start, n, used, w, h, rng)
                if res:
                    path, lands, hole = res
                    used.update(path)
                    holes.add(hole)
                    landings.update(lands)
                    starts.add(start)
                    balls.append((start[0], start[1], n))
                    plans.append([list(start)] + [list(p) for p in lands])
                    got = True
                    break
            if not got: ok = False; break
        if not ok or len(holes) != nballs: continue
        cand = [(r, c) for r in range(h) for c in range(w)
                if (r, c) not in landings and (r, c) not in starts]
        rng.shuffle(cand)
        bunkers = set(cand[:nbunk])
        extra = cand[nbunk:]
        n = count_solutions(w, h, bunkers, holes, balls, 2)
        k = 0
        while n != 1 and k < 10 and extra:
            bunkers.add(extra.pop())
            k += 1
            n = count_solutions(w, h, bunkers, holes, balls, 2)
        if n != 1: continue
        grid = []
        for r in range(h):
            row = ""
            for c in range(w):
                p = (r, c)
                b = [x for x in balls if (x[0], x[1]) == p]
                if b: row += str(b[0][2])
                elif p in holes: row += "H"
                elif p in bunkers: row += "~"
                else: row += "."
            grid.append(row)
        return {"w": w, "h": h, "grid": grid, "sol": plans}
    return None


LEVELS = {"medio": (7, 7, 4, 4, 6, 10),
          "dificil": (9, 9, 6, 5, 10, 10),
          "maestro": (10, 10, 8, 5, 12, 10)}

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 31
    rng = random.Random(seed)
    out = {}
    for lv, (w, h, nb, maxn, nbunk, n) in LEVELS.items():
        lst = []
        guard = 0
        while len(lst) < n and guard < 150:
            guard += 1
            p = make(w, h, nb, maxn, nbunk, rng, tries=20)
            if p:
                lst.append(p)
                print("herugolf", lv, len(lst), file=sys.stderr)
        out[lv] = lst
    with open("bank_herugolf.json", "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
