"""Cost and latency model. All inputs are MEASURED on the cloud (LLM tokens and
latency from Bedrock, cache overhead from the EC2 instance); prices come from
config.yaml and must be checked against the AWS price pages."""


def llm_cost_per_call(cfg, mean_in, mean_out):
    return mean_in / 1000 * cfg["price_input_per_1k_tokens"] + mean_out / 1000 * cfg["price_output_per_1k_tokens"]


def evaluate_policy(cfg, sim, llm, overhead_ms):
    """sim: simulation result with rates; llm: dict from llm_benchmark.json;
    overhead_ms: measured cache lookup time per request for this policy."""
    n = sim["n"]
    c_call = llm_cost_per_call(cfg, llm["mean_input_tokens"], llm["mean_output_tokens"])
    c_overhead = overhead_ms / 3.6e6 * cfg["ec2_price_per_hour"]     # compute time of the cache instance
    total = sim["llm_calls"] * c_call + n * c_overhead
    nocache_total = n * c_call
    miss_rate = sim["llm_calls"] / n
    mean_latency_ms = overhead_ms + miss_rate * llm["mean_latency_ms"]
    return {
        "cost_total_usd": total,
        "cost_per_1k_requests_usd": total / n * 1000,
        "cost_saved_pct": 100 * (1 - total / nocache_total),
        "mean_latency_ms": mean_latency_ms,
        "overhead_ms": overhead_ms,
    }
