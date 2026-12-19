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
| Network and scaling | Custom VPC (2 public + 2 private subnets, 2 AZs), internet gateway, NAT gateway, Application Load Balancer, Auto Scaling group + launch template (CloudFormation) |
| Results summary on upload | AWS Lambda `cs489-results-summary` (own role and log group) |
| Monitoring | CloudWatch dashboard `cs489-semcache`, log group `/cs489/semcache`, alarms `cs489-high-cpu` and `cs489-unhealthy-targets` |

Architecture diagram (as deployed): [`docs/aws_architecture.png`](docs/aws_architecture.png); editable draw.io source: `docs/CS489_AWS_Architecture.drawio`.

Final submission files (report, slides, rubric sheet, AWS console screenshots): [`submission/`](submission/).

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

## AWS configuration (what is deployed, eu-north-1)
1. **S3** bucket `cs489-semcache-247963`: Block Public Access on, default encryption, **versioning on**; layout `raw/ processed/ embeddings/ results/ logs/ cache-snapshots/ deploy/`.
2. **Pipeline EC2** (default VPC): m7i-flex.large, Ubuntu 24.04, 30 GiB gp3, key pair `cs489-key`, IMDSv2 required, instance profile `cs489-semcache-ec2-role`, user data = `deploy/userdata.sh`. SSH (22) only from the team's IP. It is stopped when idle.
3. **AMI** `cs489-semcache-app-v1` created from the pipeline instance (code, Python venv, embedding model, results).
4. **Stack** `cs489-semcache` from `deploy/cloudformation/stack.yaml`:
```bash
aws cloudformation create-stack --stack-name cs489-semcache --template-body file://deploy/cloudformation/stack.yaml \
  --parameters ParameterKey=AmiId,ParameterValue=<ami-id> --capabilities CAPABILITY_IAM
aws s3 cp deploy/ship_logs.py s3://cs489-semcache-247963/deploy/ship_logs.py   # log shipper fetched by the user data
aws cloudformation describe-stacks --stack-name cs489-semcache --query "Stacks[0].Outputs"   # load balancer URL
```
Web instances sit in the private subnets, accept port 8000 only from the load balancer's security group, have no SSH, and use an instance role limited to this bucket, Nova Micro and their log group.
5. **Delete the stack when finished** (NAT gateway, load balancer and instances cost money): `aws cloudformation delete-stack --stack-name cs489-semcache`.

## Commands that re-run each result
| Result | Command (from the repo root on the pipeline instance, venv active) |
|---|---|
| Dataset, clusters, streams | `python scripts/01_prepare_data.py` |
| Embeddings | `python scripts/02_embed.py` |
| Bedrock benchmark (100 calls) | `python scripts/03_llm_benchmark.py` |
| Baseline vs proposed, sweep, calibration, comparison table | `python scripts/04_run_experiments.py` |
| Embedding scaling | `python scripts/05_scaling.py` |
| API load test (single instance) | `python scripts/06_load_test.py --url http://localhost:8000` |
| Figures | `python scripts/07_make_figures.py` |
| Report | `python scripts/08_build_report.py` |
| Independent check of the split and of the hit/wrong counts | `python scripts/09_verify_data.py` (writes `results/verification.json`) |
| Auto Scaling test through the load balancer | `python scripts/10_alb_scale_test.py http://<alb-dns> --threads 64 --minutes 12` |
All of 01-07 run with `bash deploy/run_all.sh`. Results land in `data/results` and in `s3://<bucket>/results/`.
