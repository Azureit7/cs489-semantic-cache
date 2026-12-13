"""Main experiment: threshold sweep, calibration, baseline vs proposed, timed
replay through the real cache classes, cost model. Writes results/*.json|csv."""
import time

import numpy as np
import pandas as pd

from _common import environment_info, load_json, save_json, setup
from semcache import storage
from semcache.cache import ExactCache, SemanticCache
from semcache.costmodel import evaluate_policy
from semcache.embedder import make_embedder
from semcache.simulate import (add_rates, calibrate, causal_topk, reusable_upper_bound,
                               simulate_exact, simulate_semantic)

cfg, P = setup()
R = P["results"]
env = environment_info(cfg)
taus = np.round(np.arange(cfg["sweep_min"], cfg["sweep_max"] + 1e-9, cfg["sweep_step"]), 4)
streams = {}
for split in ("val", "test"):
    s = pd.read_parquet(P["processed"] / f"stream_{split}.parquet")
    X = np.load(P["embeddings"] / f"stream_{split}.npy")
    assert len(s) == len(X)
    streams[split] = (s, X)

# ---------- 1. threshold sweep on both streams ----------
sweeps = {}
for split, (s, X) in streams.items():
    t0 = time.perf_counter()
    nb_idx, nb_sim = causal_topk(X, cfg["neighbours_k"])
    clusters = s.cluster.to_numpy()
    rows = [add_rates(simulate_semantic(X, clusters, nb_idx, nb_sim, t)) for t in taus]
    sweeps[split] = rows
    pd.DataFrame(rows).to_csv(R / f"sweep_{split}.csv", index=False)
    print(f"sweep {split}: {len(rows)} thresholds in {time.perf_counter() - t0:.1f}s, "
          f"upper bound hit rate {reusable_upper_bound(clusters):.4f}")

# ---------- 2. calibration on the validation stream only ----------
tau_star = calibrate(sweeps["val"], cfg["error_budget"])
calib = {"error_budget": cfg["error_budget"], "calibrated_threshold": tau_star,
         "fixed_threshold": cfg["fixed_threshold"], "calibrated_on": "val stream"}
save_json(calib, R / "calibration.json")
print("calibrated threshold:", tau_star)

# ---------- 3. timed replay through the real cache classes on the test stream ----------
s, X = streams["test"]
texts, clusters = s.text.tolist(), s.cluster.to_numpy()


def replay(cache, vectors=None):
    hits = correct = 0
    t_lookup = []
    for i, t in enumerate(texts):
        v = None if vectors is None else vectors[i:i + 1]
        t0 = time.perf_counter()
        r = cache.lookup(t, v) if vectors is not None else cache.lookup(t)
        t_lookup.append((time.perf_counter() - t0) * 1000)
        if r.hit:
            hits += 1
            correct += int(clusters[i] == cluster_of[r.matched_prompt])
        else:
            cache.insert(t, f"answer#{i}", v)
    return hits, correct, float(np.mean(t_lookup))


cluster_of = dict(zip(texts, clusters))
emb = make_embedder(cfg)
# single-query embedding latency (the part of the semantic lookup not covered by replay)
sample = s.text.sample(n=min(500, len(s)), random_state=cfg["seed"]).tolist()
emb.encode(sample[:20])  # warm-up
t0 = time.perf_counter()
for t in sample:
    emb.encode([t])
embed_ms = (time.perf_counter() - t0) * 1000 / len(sample)

policies = {}
ex = ExactCache()
h, c, ms = replay(ex)
policies["exact"] = {"sim": add_rates(simulate_exact(s.norm.tolist(), clusters)), "replay_hits": h, "overhead_ms": ms}
for name, tau in (("semantic_fixed", cfg["fixed_threshold"]), ("semantic_calibrated", tau_star)):
    sc = SemanticCache(emb, tau)
    h, c, ms = replay(sc, X)
    sim = add_rates(simulate_semantic(X, clusters, *causal_topk(X, cfg["neighbours_k"]), tau))
    policies[name] = {"sim": sim, "replay_hits": h, "replay_correct": c, "overhead_ms": embed_ms + ms,
                      "search_ms": ms, "embed_ms": embed_ms}
for name, p in policies.items():   # consistency check: fast simulation == real cache behaviour
    p["replay_matches_simulation"] = p["replay_hits"] == p["sim"]["hits"]
    print(name, "hits sim/replay:", p["sim"]["hits"], p["replay_hits"])

# ---------- 4. cost / latency model with measured LLM numbers ----------
llm = load_json(R / "llm_benchmark.json")
n = len(s)
rows = [{"approach": "No cache", "threshold": None, "hit_rate": 0.0, "error_rate": 0.0, "hit_precision": float("nan"),
         "llm_calls": n, **evaluate_policy(cfg, {"n": n, "llm_calls": n}, llm, 0.0)}]
labels = {"exact": "Exact-match cache", "semantic_fixed": f"Semantic cache, fixed tau={cfg['fixed_threshold']} (baseline)",
          "semantic_calibrated": f"Semantic cache, calibrated tau={tau_star} (proposed)"}
for name, p in policies.items():
    sim = p["sim"]
    rows.append({"approach": labels[name], "threshold": sim["threshold"], "hit_rate": sim["hit_rate"],
                 "error_rate": sim["error_rate"], "hit_precision": sim["hit_precision"],
                 "llm_calls": sim["llm_calls"], **evaluate_policy(cfg, sim, llm, p["overhead_ms"])})
table = pd.DataFrame(rows)
table.to_csv(R / "comparison_test.csv", index=False)
print(table.to_string())

# cost/latency for every threshold of the test sweep (for the trade-off figure)
cs = pd.DataFrame([{**r, **evaluate_policy(cfg, r, llm, policies["semantic_fixed"]["overhead_ms"])} for r in sweeps["test"]])
cs.to_csv(R / "sweep_test_costed.csv", index=False)

save_json({"env": env, "n_test": n, "n_val": len(streams["val"][0]),
           "upper_bound_hit_rate_test": reusable_upper_bound(clusters),
           "upper_bound_hit_rate_val": reusable_upper_bound(streams["val"][0].cluster.to_numpy()),
           "embed_ms_single_query": embed_ms, "calibration": calib, "policies": policies,
           "llm": {k: v for k, v in llm.items() if k != "env"}}, R / "experiment_summary.json")
storage.upload_dir(cfg, R, "results")
