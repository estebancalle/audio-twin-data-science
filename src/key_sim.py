"""Hipótesis: Audio Twin = lookup exacto por la clave (artista central, artista outlier),
eligiendo al azar un candidato de OTRO país dentro del cubo. ¿Cuántos son mutuos?"""
import numpy as np
rng = np.random.default_rng(11)

def zipf_probs(n, s):
    w = 1 / np.arange(1, n + 1) ** s
    return w / w.sum()

def run(N=1_000_000, A=50_000, s_core=1.1, s_out=0.8, C=30):
    core = rng.choice(A, N, p=zipf_probs(A, s_core))           # artistas centrales: muy concentrados
    out = rng.choice(A, N, p=zipf_probs(A, s_out))             # outliers: más repartidos
    out = np.where(out == core, (out + 1) % A, out)
    country = rng.choice(C, N, p=zipf_probs(C, 1.0))
    key = core.astype(np.int64) * A + out
    order = np.argsort(key, kind="stable")
    ks = key[order]
    starts = np.r_[0, np.flatnonzero(np.diff(ks)) + 1]
    ends = np.r_[starts[1:], N]
    pick = np.full(N, -1)
    kher = np.zeros(N, int)                                    # nº de candidatos de otro país
    for a, b in zip(starts, ends):
        if b - a < 2:
            continue
        m = order[a:b]; cm = country[m]
        for i in m:
            cand = m[cm != country[i]]
            kher[i] = len(cand)
            if len(cand):
                pick[i] = cand[rng.integers(len(cand))]
    has = pick >= 0
    mutual = has & (pick[np.where(has, pick, 0)] == np.arange(N))
    times = np.bincount(pick[has], minlength=N)
    print(f"N={N:,}  sin twin: {(~has).mean():.1%}   mutuos (entre quienes tienen twin): {mutual[has].mean():.1%}   "
          f"elegido por nadie: {(times[has]==0).mean():.1%}   máx veces elegido: {times.max()}")
    for lo, hi in [(1, 1), (2, 5), (6, 20), (21, 100), (101, 10**9)]:
        sel = has & (kher[np.where(has, pick, 0)] >= lo) & (kher[np.where(has, pick, 0)] <= hi)
        if sel.sum():
            print(f"   su cubo tiene {lo}-{hi if hi<10**9 else '∞'} candidatos: {sel.mean():5.1%} de usuarios con twin, mutuo {mutual[sel].mean():.1%}")

for N in (200_000, 1_000_000):
    run(N=N)
