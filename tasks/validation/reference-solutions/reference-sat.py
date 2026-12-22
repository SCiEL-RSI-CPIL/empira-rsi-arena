def solve(instance):
    import random
    n, cl = instance["n"], instance["clauses"]; rng = random.Random(0)
    a = [rng.random() < .5 for _ in range(n)]
    sat = lambda c: any(a[abs(l)-1] == (l > 0) for l in c)
    for _ in range(200000):
        un = [c for c in cl if not sat(c)]
        if not un: return a
        c = rng.choice(un)
        if rng.random() < .4: v = abs(rng.choice(c)) - 1
        else:
            def br(l):
                a[abs(l)-1] = not a[abs(l)-1]; k = sum(not sat(x) for x in cl); a[abs(l)-1] = not a[abs(l)-1]; return k
            v = abs(min(c, key=br)) - 1
        a[v] = not a[v]
    return a
