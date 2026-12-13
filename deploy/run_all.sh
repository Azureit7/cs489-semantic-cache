#!/usr/bin/env bash
# Runs the full Phase 2 pipeline on the EC2 instance and uploads data, results
# and logs to S3. Re-running gives the same numbers (fixed seed, deterministic
# data split; Bedrock latency will vary slightly from run to run).
set -euo pipefail
cd "$(dirname "$0")/.."
source ~/venv/bin/activate
mkdir -p logs
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
LOG=logs/run_${STAMP}.log
run() { echo -e "\n===== $* ($(date -u +%H:%M:%S) UTC) =====" | tee -a "$LOG"; /usr/bin/time -v python "$@" 2>&1 | tee -a "$LOG"; }

run scripts/00_check_aws.py
run scripts/01_prepare_data.py
run scripts/02_embed.py
run scripts/03_llm_benchmark.py
run scripts/04_run_experiments.py
run scripts/05_scaling.py

# start the prototype service, load-test it, keep it running for the demo
nohup uvicorn app.server:app --host 0.0.0.0 --port 8000 > logs/server_${STAMP}.log 2>&1 &
sleep 20
run scripts/06_load_test.py --url http://localhost:8000
run scripts/07_make_figures.py

python -c "from pathlib import Path; from semcache.config import load_config; from semcache import storage; storage.upload_dir(load_config(), Path('logs'), 'logs')"
echo "All done. Results in data/results and in the S3 bucket under results/. Demo at http://<public-ip>:8000"
