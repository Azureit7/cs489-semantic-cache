"""Load test through the Application Load Balancer to trigger Auto Scaling.
Uses the 100 questions that every instance preloads, so each request is a cache hit (no LLM cost);
CPU load comes from embedding each question. Writes results/alb_load_test.csv (one row per 10 s).
    python scripts/10_alb_scale_test.py http://<alb-dns> --threads 48 --minutes 10"""
import argparse, csv, json, random, threading, time, urllib.request
import pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument("url"); ap.add_argument("--threads", type=int, default=48)
ap.add_argument("--minutes", type=float, default=10); ap.add_argument("--out", default="results/alb_load_test.csv")
ap.add_argument("--calls", default="results/llm_benchmark_calls.csv"); a = ap.parse_args()
qs = pd.read_csv(a.calls).question.tolist()
lock = threading.Lock(); lat, errs = [], [0]; stop = time.time() + a.minutes * 60


def worker():
    while time.time() < stop:
        body = json.dumps({"question": random.choice(qs)}).encode(); t = time.time()
        try:
            req = urllib.request.Request(a.url.rstrip("/") + "/ask", data=body, headers={"content-type": "application/json"})
            urllib.request.urlopen(req, timeout=30).read(); ok = True
        except Exception:
            ok = False
        with lock:
            (lat.append((time.time() - t) * 1000) if ok else errs.__setitem__(0, errs[0] + 1))


ths = [threading.Thread(target=worker, daemon=True) for _ in range(a.threads)]
[t.start() for t in ths]
rows = []; t0 = time.time()
with open(a.out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["elapsed_s", "requests", "errors", "req_per_s", "p50_ms", "p95_ms"])
    while time.time() < stop:
        time.sleep(10)
        with lock:
            L = sorted(lat); n = len(L); e = errs[0]; lat.clear(); errs[0] = 0
        row = [round(time.time() - t0), n, e, round(n / 10, 1), round(L[n // 2], 1) if n else "", round(L[int(n * .95) - 1], 1) if n else ""]
        w.writerow(row); f.flush(); print(row, flush=True)
