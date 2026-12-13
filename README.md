# Semantic Caching for Cloud-Hosted LLM Applications (CS489 Phase 2)

A semantic cache in front of an LLM on AWS. Repeated or paraphrased questions
are answered from the cache instead of calling the model, which saves money and
time; the cost is the risk of returning an answer meant for a *different*
question. The project measures both sides on real data.

| Component | AWS service |
|---|---|
| Raw and processed dataset, embeddings, results, logs, cache snapshots | Amazon S3 |
| Preprocessing, embedding, experiments, prototype API + demo page | Amazon EC2 (m7i-flex.large, Ubuntu 24.04) |
| LLM answers on cache misses | Amazon Bedrock (Amazon Nova Micro, EU inference profile) |
| Credentials | IAM role attached to the instance (no keys stored) |

**Approaches compared** (test stream of Quora Question Pairs):
1. No cache (reference cost)
2. Exact-match cache (normalised text key)
3. **Baseline**: semantic cache with the common fixed threshold τ = 0.80
4. **Proposed**: semantic cache whose threshold is calibrated on a separate validation
   stream to keep wrong answers under an error budget δ (default 2 % of requests), with a
   cost model that includes the cache's own embedding and search overhead.

Metrics: hit rate, wrong-answer rate, hit precision, mean latency, cost per 1k
requests and cost saved, using Bedrock token usage and latency measured on AWS.

## Layout
```
config.yaml            all settings (bucket, region, model, prices, thresholds, seed)
semcache/              library: cache classes, embedder, LLM adapters, simulation, cost model
scripts/00..07         pipeline steps (check AWS, prepare data, embed, LLM benchmark,
                       experiments, scaling, API load test, figures)
app/                   FastAPI prototype + demo web page
deploy/                EC2 setup, run_all.sh, IAM policy, RUNBOOK.md (step by step)
tests/                 offline smoke-test fixture and a correctness test of the simulator
```

## Run on AWS
Follow `deploy/RUNBOOK.md`. In short: create bucket + IAM role + EC2 instance, then
```bash
bash deploy/setup_ec2.sh && source ~/venv/bin/activate && bash deploy/run_all.sh
```

## Offline smoke test (no AWS, synthetic data; numbers are meaningless)
```bash
python tests/make_fixture.py /tmp/fixture.csv
export DATA_DIR=/tmp/smoke EMBEDDER=tfidf LLM_BACKEND=echo NO_S3=1 EC2_PRICE_PER_HOUR=0.1
python scripts/01_prepare_data.py --csv /tmp/fixture.csv && python scripts/02_embed.py \
 && python scripts/03_llm_benchmark.py && python scripts/04_run_experiments.py && python scripts/07_make_figures.py
python tests/test_simulate.py
```

## Reproducibility
Seed 42 for splitting, sampling and stream order; the data split is by duplicate
cluster so no question appears in both the calibration and test streams. Every
result file stores the instance type, region, UTC time and library versions.

## Two runs (13 December 2026)
- `results_run1/`: first full run. Calibration stream 20,000 queries, calibrated threshold 0.83, wrong answers 3.09% on the test stream.
- `results/`: final run. Calibration stream matched to the test length (40,000 queries), calibrated threshold 0.87, wrong answers 1.65% on the test stream (budget 2%). Embedding, experiments and figures were re-run; the Bedrock benchmark, scaling and load test are from the first run on the same instance.
