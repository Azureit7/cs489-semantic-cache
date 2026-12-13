"""Prototype service: a semantic cache in front of Amazon Bedrock.

    uvicorn app.server:app --host 0.0.0.0 --port 8000

POST /ask {"question": "...", "policy": "semantic"|"exact"|"none"}
GET  /stats            running totals (hits, LLM calls, tokens, cost, cost saved)
POST /snapshot         save the cache index to S3 (s3://bucket/cache-snapshots/)
GET  /                 demo web page
"""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from semcache import storage  # noqa: E402
from semcache.cache import ExactCache, SemanticCache  # noqa: E402
from semcache.config import load_config, paths  # noqa: E402
from semcache.costmodel import llm_cost_per_call  # noqa: E402
from semcache.embedder import make_embedder  # noqa: E402
from semcache.llm import make_llm  # noqa: E402

cfg = load_config()
P = paths(cfg)
threshold = cfg.get("service_threshold")
if threshold is None:
    calib = P["results"] / "calibration.json"
    threshold = json.loads(calib.read_text())["calibrated_threshold"] if calib.exists() else cfg["fixed_threshold"]
embedder = make_embedder(cfg)
llm = make_llm(cfg)
caches = {"semantic": SemanticCache(embedder, threshold), "exact": ExactCache()}
lock = threading.Lock()
# warm start: answers already produced by Bedrock in scripts/03_llm_benchmark.py
_warm = P["results"] / "llm_benchmark_calls.csv"
if _warm.exists() and os.environ.get("PRELOAD", "1") == "1":
    import csv
    with open(_warm, newline="") as f:
        for row in csv.DictReader(f):
            for c in caches.values():
                c.insert(row["question"], row["answer"])
    print(f"preloaded {len(caches['semantic'])} cached answers")
stats = {"requests": 0, "hits": 0, "llm_calls": 0, "input_tokens": 0, "output_tokens": 0,
         "llm_cost_usd": 0.0, "avoided_cost_usd": 0.0, "llm_ms_total": 0.0}
app = FastAPI(title="CS489 semantic cache")


class Ask(BaseModel):
    question: str
    policy: str = "semantic"


@app.post("/ask")
def ask(req: Ask):
    t0 = time.perf_counter()
    cache = caches.get(req.policy)
    look = cache.lookup(req.question) if cache is not None else None
    if look is not None and look.hit:
        answer, source, tin, tout, llm_ms = look.answer, "cache", 0, 0, 0.0
    else:
        answer, tin, tout, llm_ms = llm.generate(req.question)
        source = "llm"
        if cache is not None:
            cache.insert(req.question, answer)
    total_ms = (time.perf_counter() - t0) * 1000
    with lock:
        stats["requests"] += 1
        if source == "cache":
            stats["hits"] += 1
            n = max(stats["llm_calls"], 1)
            stats["avoided_cost_usd"] += llm_cost_per_call(cfg, stats["input_tokens"] / n, stats["output_tokens"] / n)
        else:
            stats["llm_calls"] += 1
            stats["input_tokens"] += tin
            stats["output_tokens"] += tout
            stats["llm_cost_usd"] += llm_cost_per_call(cfg, tin, tout)
            stats["llm_ms_total"] += llm_ms
    return {"answer": answer, "cache_hit": source == "cache", "policy": req.policy, "threshold": threshold,
            "similarity": None if look is None else look.similarity,
            "matched_question": None if look is None else look.matched_prompt,
            "embed_ms": None if look is None else round(look.embed_ms, 2),
            "search_ms": None if look is None else round(look.search_ms, 2),
            "llm_ms": round(llm_ms, 1), "total_ms": round(total_ms, 1), "tokens": [tin, tout]}


@app.get("/stats")
def get_stats():
    with lock:
        s = dict(stats)
    s.update(hit_rate=s["hits"] / s["requests"] if s["requests"] else 0.0, threshold=threshold,
             semantic_entries=len(caches["semantic"]), exact_entries=len(caches["exact"]),
             llm=llm.name, embedder=embedder.name, region=cfg["aws_region"])
    return s


@app.post("/snapshot")
def snapshot():
    d = Path(tempfile.mkdtemp())
    caches["semantic"].save(str(d / "semantic_cache"))
    uris = storage.upload_dir(cfg, d, f"cache-snapshots/{time.strftime('%Y%m%dT%H%M%S')}")
    return {"uploaded": uris}


@app.get("/")
def index():
    return FileResponse(ROOT / "app" / "static" / "index.html")
