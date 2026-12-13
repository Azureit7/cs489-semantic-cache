"""The fast neighbour-list simulation must equal a brute-force cache simulation."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from semcache.simulate import causal_topk, simulate_semantic  # noqa: E402


def brute(X, cl, tau):
    cache, h, c = [], 0, 0
    for i in range(len(X)):
        if cache:
            s = X[cache] @ X[i]
            m = int(np.argmax(s))
            if s[m] >= tau:
                h += 1
                c += int(cl[cache[m]] == cl[i])
                continue
        cache.append(i)
    return h, c


def test_matches_bruteforce():
    rng = np.random.default_rng(1)
    cl = rng.integers(0, 100, 800)
    X = rng.normal(size=(100, 32))[cl] + rng.normal(scale=0.7, size=(800, 32))
    X = (X / np.linalg.norm(X, axis=1, keepdims=True)).astype(np.float32)
    for k in (4, 64):
        idx, sim = causal_topk(X, k, block=128)
        for tau in (0.5, 0.7, 0.85):
            r = simulate_semantic(X, cl, idx, sim, tau)
            assert (r["hits"], r["correct_hits"]) == brute(X, cl, tau)


if __name__ == "__main__":
    test_matches_bruteforce()
    print("ok")
