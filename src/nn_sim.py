"""¿Es simétrica el 'alma gemela'? Vecino más cercano mutuo en embeddings de gusto musical simulados."""
import json
from pathlib import Path
import numpy as np
rng = np.random.default_rng(7)

def nn(X):
    X = X / np.linalg.norm(X, axis=1, keepdims=True)          # similitud coseno
    out = np.empty(len(X), int)
    for i in range(0, len(X), 2000):
        S = X[i:i+2000] @ X.T
        S[np.arange(S.shape[0]), np.arange(i, i+S.shape[0])] = -np.inf
        out[i:i+2000] = S.argmax(1)
    return out

def stats(X):
    n = nn(X); N = len(X)
    mutual = (n[n] == np.arange(N)).mean()
    k = np.bincount(n, minlength=N)                            # de cuántos soy el alma gemela
    return dict(mutual=float(mutual), nobody=float((k == 0).mean()),
                p99=int(np.percentile(k, 99)), max=int(k.max()))

N = 20000
res = {}
for d in (2, 8, 32, 128):
    res[f"isotropo_d{d}"] = stats(rng.normal(size=(N, d)))
    C = rng.normal(size=(40, d)) * 2.0                         # 40 'escenas' musicales
    w = rng.dirichlet(np.ones(40) * 0.5)                        # unas mucho más grandes que otras
    lab = rng.choice(40, N, p=w)
    scale = rng.uniform(0.5, 1.5, 40)[lab][:, None]            # escenas más o menos dispersas
    res[f"clusters_d{d}"] = stats(C[lab] + rng.normal(size=(N, d)) * scale)
for k, v in res.items():
    print(f"{k:16s} mutuo {v['mutual']:.1%}  nadie te elige {v['nobody']:.1%}  p99 {v['p99']}  máx {v['max']}")
json.dump(res, open(Path(__file__).resolve().parent.parent / "results" / "nn_results.json", "w"), indent=1)
