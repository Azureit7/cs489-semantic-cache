# Runbook: running the Phase 2 experiments on AWS

Everything below happens in the AWS account in **Europe (Stockholm) eu-north-1**.
Expected spend for the whole run is a few US dollars at most (see step 9). Screenshot
each step marked 📸; the report appendix needs them, with the account name and date visible.

## 0. Before you start (5 min)
1. Console top-right, check the region says **Europe (Stockholm)**.
2. Billing → Budgets → **Create budget** → "Zero spend" or a $10 monthly budget with e-mail alert. 📸

## 1. Check Bedrock access (5 min)
1. Open **Amazon Bedrock** → *Playgrounds → Chat / Text*.
2. Pick **Amazon → Nova Micro** (it shows as a cross-region "EU" profile). Send "hello".
   If it answers, model access works. (This also completes the "use a foundation model in
   the Bedrock playground" credit activity on your dashboard.) 📸
3. If Nova Micro is not offered, open *Model catalog*, choose another cheap text model that
   works in the playground, and write its model / inference-profile ID into `config.yaml`
   (`bedrock_model_id`) and its prices into the two `price_*` lines.

## 2. Create the S3 bucket (3 min)
1. **S3 → Create bucket**. Name: `cs489-semcache-<your-student-id>` (must be globally unique).
   Region eu-north-1. Keep **Block all public access ON**, default encryption SSE-S3. 📸
2. You do not need to create folders: the scripts create `raw/`, `processed/`,
   `embeddings/`, `results/`, `logs/`, `cache-snapshots/`.

## 3. Create the IAM role for the instance (5 min)
1. **IAM → Policies → Create policy → JSON**, paste `deploy/iam_policy.json`, replace both
   `BUCKET_NAME` with your bucket name. Name it `cs489-semcache-policy`.
2. **IAM → Roles → Create role** → trusted entity *AWS service → EC2* → attach
   `cs489-semcache-policy` → name `cs489-semcache-ec2-role`. 📸
   No access keys are created or stored anywhere; the instance gets temporary credentials from this role.

## 4. Launch the EC2 instance (5 min)
**EC2 → Launch instance**
- Name `cs489-semcache`; AMI **Ubuntu Server 24.04 LTS (x86_64)**.
- Instance type **m7i-flex.large** (2 vCPU, 8 GiB; free-plan eligible). If not offered, use
  c7i-flex.large. Do not use t3.micro: 1 GiB RAM is too small for the embedding model.
- Key pair: create one (`.pem`), keep it safe.
- Network: allow **SSH (22) from My IP** and add a rule **Custom TCP 8000 from My IP** (demo page).
- Storage **30 GiB gp3**.
- Advanced details → IAM instance profile → `cs489-semcache-ec2-role`.
Launch, wait for "Running", note the **Public IPv4 address**. 📸 (instance details page)

## 5. Copy the code to the instance
Either clone the GitHub repo:
```bash
ssh -i cs489.pem ubuntu@<PUBLIC-IP>
git clone <REPO-URL> semcache && cd semcache
```
or, from your laptop (PowerShell works on Windows):
```bash
scp -i cs489.pem semcache.zip ubuntu@<PUBLIC-IP>:~
ssh -i cs489.pem ubuntu@<PUBLIC-IP>
sudo apt-get install -y unzip && unzip semcache.zip && cd semcache
```

## 6. Configure
Edit `config.yaml` (`nano config.yaml`):
- `s3_bucket:` your bucket name
- `ec2_price_per_hour:` on-demand price of your instance type in eu-north-1 from
  https://aws.amazon.com/ec2/pricing/on-demand/ (write down the date you checked)
- check `price_input_per_1k_tokens` / `price_output_per_1k_tokens` for your Bedrock model at
  https://aws.amazon.com/bedrock/pricing/ (EU prices can differ from US prices)

## 7. Install and run (about 20 to 40 minutes, unattended)
```bash
bash deploy/setup_ec2.sh            # ~5-10 min
source ~/venv/bin/activate
python scripts/00_check_aws.py      # must print S3 bucket OK and Bedrock OK
tmux new -s run                     # keeps running if SSH drops (reattach: tmux attach -t run)
bash deploy/run_all.sh
```
📸 the terminal while it runs and when it finishes, and the S3 bucket showing the
`raw/`, `processed/`, `embeddings/`, `results/`, `logs/` folders.

## 8. Live demo
The service keeps running after `run_all.sh`. Open `http://<PUBLIC-IP>:8000` in your browser.
Demo script: ask "How can I learn Python quickly?" (LLM CALL, about a second), then a close
paraphrase such as "How can I learn Python fast?" (CACHE HIT in a few ms, similarity shown),
then an unrelated question (LLM CALL). If a paraphrase misses, point at the similarity score:
the calibrated threshold is deliberately strict to keep wrong answers rare.
The page starts with ~100 cached answers from the benchmark step (warm cache). Switch the dropdown to *Exact-match* to show it misses the
paraphrase. Click **Snapshot cache to S3** and show the new `cache-snapshots/` folder. 📸
To restart the service later: `cd ~/semcache && source ~/venv/bin/activate && nohup uvicorn app.server:app --host 0.0.0.0 --port 8000 &`

## 9. Collect results and stop paying
```bash
ls data/results data/results/figures
```
Download `data/results/` (S3 console → results/ → Download, or `scp -r`), and send the
whole folder back so the report tables and figures can be filled from it.
Afterwards: **EC2 → Instance state → Stop** (keeps the disk, stops compute billing;
Terminate when the project is graded). Billing → Bills: 📸 the cost for the report.

## Troubleshooting
- `AccessDeniedException` from Bedrock: the role is missing the inference-profile ARN, or
  the model is not enabled; redo steps 1 and 3.
- `NoCredentialsError`: the IAM role is not attached (EC2 → Actions → Security → Modify IAM role).
- Killed / out of memory: use an instance with at least 8 GiB, or lower `max_stream_test`.
- Hugging Face download slow: re-run; the dataset and model are cached after the first time.
