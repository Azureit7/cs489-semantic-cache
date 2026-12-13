"""Call the real LLM (Bedrock) for a seeded sample of test questions and record
token usage and latency. These measurements drive the cost model."""
import numpy as np
import pandas as pd

from _common import environment_info, save_json, setup
from semcache import storage
from semcache.llm import make_llm

cfg, P = setup()
llm = make_llm(cfg)
s = pd.read_parquet(P["processed"] / "stream_test.parquet")
sample = s.sample(n=min(cfg["llm_benchmark_n"], len(s)), random_state=cfg["seed"])
rows = []
for i, t in enumerate(sample.text):
    ans, tin, tout, ms = llm.generate(t)
    rows.append({"question": t, "answer": ans, "input_tokens": tin, "output_tokens": tout, "latency_ms": ms})
    if i % 10 == 0:
        print(f"{i}/{len(sample)} {ms:.0f} ms, {tin}/{tout} tokens")
df = pd.DataFrame(rows)
df.to_csv(P["results"] / "llm_benchmark_calls.csv", index=False)
lat = df.latency_ms.to_numpy()
out = {"env": environment_info(cfg), "backend": llm.name, "n_calls": len(df),
       "mean_input_tokens": float(df.input_tokens.mean()), "mean_output_tokens": float(df.output_tokens.mean()),
       "mean_latency_ms": float(lat.mean()), "p50_latency_ms": float(np.percentile(lat, 50)),
       "p95_latency_ms": float(np.percentile(lat, 95)),
       "total_input_tokens": int(df.input_tokens.sum()), "total_output_tokens": int(df.output_tokens.sum())}
out["actual_cost_of_this_benchmark_usd"] = (out["total_input_tokens"] / 1000 * cfg["price_input_per_1k_tokens"]
                                            + out["total_output_tokens"] / 1000 * cfg["price_output_per_1k_tokens"])
save_json(out, P["results"] / "llm_benchmark.json")
storage.upload_dir(cfg, P["results"], "results")
