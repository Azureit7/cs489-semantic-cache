"""Lambda: runs whenever results/comparison_test.csv is uploaded to S3 (end of script 04).
Reads the comparison table, picks the cheapest approach that keeps the wrong-answer rate within the budget,
and writes results/summary.json next to it, so every run leaves a machine-readable verdict."""
import csv, io, json, os, boto3

s3 = boto3.client("s3")
BUDGET = float(os.environ.get("ERROR_BUDGET", "0.02"))


def handler(event, context):
    rec = event["Records"][0]["s3"]
    bucket, key = rec["bucket"]["name"], rec["object"]["key"]
    body = s3.get_object(Bucket=bucket, Key=key)["Body"].read().decode()
    rows = list(csv.DictReader(io.StringIO(body)))
    ok = [r for r in rows if float(r["error_rate"] or 0) <= BUDGET]
    best = min(ok, key=lambda r: float(r["cost_per_1k_requests_usd"])) if ok else None
    out = {"source": key, "error_budget": BUDGET, "approaches": len(rows),
           "within_budget": [r["approach"] for r in ok],
           "cheapest_within_budget": best and {k: best[k] for k in ("approach", "threshold", "hit_rate", "error_rate", "cost_per_1k_requests_usd", "cost_saved_pct")}}
    s3.put_object(Bucket=bucket, Key=key.rsplit("/", 1)[0] + "/summary.json", Body=json.dumps(out, indent=1).encode(), ContentType="application/json")
    print(json.dumps(out))
    return out
