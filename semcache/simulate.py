"""Trace-driven evaluation of cache policies on a labelled query stream.

The stream is processed in order. On a miss the LLM is "called" and the query
is inserted into the cache (unbounded cache, no eviction). A hit is CORRECT when
the matched cached question belongs to the same duplicate cluster as the
incoming question, otherwise it is a WRONG answer served to the user.

For speed, the K nearest earlier neighbours of every query are computed once;
the per-threshold simulation walks that list and falls back to an exact search
whenever the list cannot decide (so results equal a brute-force simulation).
"""
import numpy as np


def causal_topk(X: np.ndarray, k: int, block: int = 1024):
    n = X.shape[0]
    k = min(k, max(n - 1, 1))
    nb_idx = np.full((n, k), -1, dtype=np.int64)
    nb_sim = np.full((n, k), -np.inf, dtype=np.float32)
    for a in range(0, n, block):
        b = min(a + block, n)
        S = X[a:b] @ X[:b].T                       # (b-a, b)
        rows = np.arange(a, b)[:, None]
        cols = np.arange(b)[None, :]
        S[cols >= rows] = -np.inf                  # only earlier queries
        kk = min(k, b)
        part = np.argpartition(-S, kk - 1, axis=1)[:, :kk]
        ps = np.take_along_axis(S, part, axis=1)
        order = np.argsort(-ps, axis=1)
        nb_idx[a:b, :kk] = np.take_along_axis(part, order, axis=1)
        nb_sim[a:b, :kk] = np.take_along_axis(ps, order, axis=1)
    nb_idx[~np.isfinite(nb_sim)] = -1
    return nb_idx, nb_sim


def simulate_semantic(X, clusters, nb_idx, nb_sim, tau: float):
    n = len(clusters)
    cached = np.zeros(n, dtype=bool)
    cached_list = []
    hits = correct = exact_fallbacks = 0
    K = nb_idx.shape[1]
    for i in range(n):
        best_j, best_s = -1, -np.inf
        for t in range(K):
            j = nb_idx[i, t]
            if j < 0:
                break
            if cached[j]:
                best_j, best_s = j, nb_sim[i, t]
                break
        else:
            # every listed neighbour was a non-cached query: the true nearest
            # cached item may be outside the list -> exact search if it matters
            if i > K and nb_sim[i, K - 1] >= tau and cached_list:
                exact_fallbacks += 1
                ids = np.fromiter(cached_list, dtype=np.int64)
                s = X[ids] @ X[i]
                m = int(np.argmax(s))
                best_j, best_s = int(ids[m]), float(s[m])
        if best_j >= 0 and best_s >= tau:
            hits += 1
            correct += int(clusters[best_j] == clusters[i])
        else:
            cached[i] = True
            cached_list.append(i)
    return {"threshold": round(float(tau), 4), "n": n, "hits": hits, "correct_hits": correct,
            "wrong_hits": hits - correct, "llm_calls": n - hits, "exact_fallbacks": exact_fallbacks}


def simulate_exact(norm_texts, clusters):
    seen = {}
    hits = correct = 0
    for t, c in zip(norm_texts, clusters):
        if t in seen:
            hits += 1
            correct += int(seen[t] == c)
        else:
            seen[t] = c
    n = len(clusters)
    return {"threshold": None, "n": n, "hits": hits, "correct_hits": correct,
            "wrong_hits": hits - correct, "llm_calls": n - hits, "exact_fallbacks": 0}


def reusable_upper_bound(clusters):
    """Fraction of queries whose duplicate cluster already appeared earlier:
    the best hit rate any error-free cache could reach on this stream."""
    seen, r = set(), 0
    for c in clusters:
        r += c in seen
        seen.add(c)
    return r / len(clusters)


def add_rates(r):
    n = r["n"]
    r["hit_rate"] = r["hits"] / n
    r["error_rate"] = r["wrong_hits"] / n                     # wrong answers per request
    r["hit_precision"] = r["correct_hits"] / r["hits"] if r["hits"] else float("nan")
    return r


def calibrate(sweep, budget):
    """Lowest threshold (=most reuse) whose wrong-answer rate stays within budget."""
    ok = [r for r in sweep if r["error_rate"] <= budget]
    if not ok:
        return max(sweep, key=lambda r: r["threshold"])["threshold"]
    return min(ok, key=lambda r: r["threshold"])["threshold"]
