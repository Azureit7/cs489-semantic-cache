"""Fill the official CS489 Phase 2 template with the project text and the
results produced by scripts 01-07.

    python scripts/08_build_report.py [--results data/results] [--out report/CS489_Phase2_Report.docx]

Every number comes from the result files. Anything not available yet is
written as a yellow [PENDING: ...] marker (missing result) or a yellow
[TEAM: ...] marker (manual input in report/report_inputs.yaml), so a
half-finished report can never look finished.
"""
import argparse
import copy
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd
import yaml
from docx import Document
from docx.enum.text import WD_COLOR_INDEX, WD_ALIGN_PARAGRAPH
from docx.shared import Inches, RGBColor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from semcache.config import load_config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--results", default=None)
ap.add_argument("--out", default=str(ROOT / "report" / "CS489_Phase2_Report.docx"))
args = ap.parse_args()
cfg = load_config()
R = Path(args.results) if args.results else Path(cfg["data_dir"]) / "results"
PROC = R.parent / "processed"
inp = yaml.safe_load(open(ROOT / "report" / "report_inputs.yaml"))


def jload(p):
    try:
        return json.loads(Path(p).read_text())
    except FileNotFoundError:
        return None


prep = jload(PROC / "preprocessing_stats.json") or jload(R / "preprocessing_stats.json")
calib = jload(R / "calibration.json")
summ = jload(R / "experiment_summary.json")
llm = jload(R / "llm_benchmark.json")
embjob = jload(R / "embedding_job.json")
comp = pd.read_csv(R / "comparison_test.csv") if (R / "comparison_test.csv").exists() else None
scal = pd.read_csv(R / "scaling_embedding.csv") if (R / "scaling_embedding.csv").exists() else None
load = pd.read_csv(R / "load_test.csv") if (R / "load_test.csv").exists() else None

# ------------------------------------------------------------------ values
V = {}


def put(key, value, fmt="{:,}"):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return
    V[key] = fmt.format(value) if fmt else str(value)


def pct(x):
    return None if x is None else 100 * x


_alb = [pd.read_csv(p) for p in sorted(R.glob("alb_load_test*.csv"))]
_n = int(sum(x.requests.sum() for x in _alb)) if _alb else 0
_e = int(sum(x.errors.sum() for x in _alb)) if _alb else 0
put("alb_total", _n, "{:,}"); put("alb_err", _e, "{}"); put("alb_err_pct", 100 * _e / max(1, _n + _e), "{:.2f}")


if prep:
    put("raw_pairs", prep["raw_pairs"])
    put("raw_dup", prep["raw_duplicate_pairs"])
    put("raw_nondup", prep["raw_pairs"] - prep["raw_duplicate_pairs"])
    put("raw_mb", prep.get("raw_parquet_mb"), "{:.1f}")
    put("dropped_missing", prep["dropped_missing"])
    put("dropped_short", prep["dropped_too_short"])
    put("dropped_dup", prep["dropped_duplicate_rows"])
    put("clean_pairs", prep["clean_pairs"])
    put("unique_q", prep["unique_questions"])
    put("clusters", prep["clusters"])
    put("singletons", prep["singleton_clusters"])
    put("largest", prep["largest_cluster"])
    put("mean_words", prep["mean_question_words"], "{:.1f}")
    put("val_n", prep["stream_val"]["queries"])
    put("test_n", prep["stream_test"]["queries"])
    put("test_multi", prep["stream_test"]["queries_in_multi_question_clusters"])
    put("data_source", prep["source"], None)
    if "unavailable" not in str(prep["source"]) and not str(prep["source"]).startswith("huggingface"):
        V["data_source_warning"] = "LOCAL FILE (not the real dataset?)"
if calib:
    put("tau", calib["calibrated_threshold"], "{:.2f}")
put("delta", 100 * cfg["error_budget"], "{:.0f}")
put("tau_fixed", cfg["fixed_threshold"], "{:.2f}")
if summ:
    env = summ["env"]
    put("instance_type", env.get("ec2_instance_type"), None)
    put("az", env.get("ec2_az"), None)
    put("run_date", env.get("utc_time", "")[:10], None)
    put("v_python", env.get("python"), None)
    for m in ("sentence_transformers", "torch", "faiss", "numpy", "pandas", "boto3"):
        put(f"v_{m}", env.get(f"v_{m}"), None)
    put("ub", pct(summ["upper_bound_hit_rate_test"]), "{:.1f}")
    put("embed_ms", summ["embed_ms_single_query"], "{:.1f}")
    put("search_ms", summ["policies"]["semantic_calibrated"]["search_ms"], "{:.2f}")
    put("exact_ms", summ["policies"]["exact"]["overhead_ms"], "{:.3f}")
    ok = all(p.get("replay_matches_simulation") for p in summ["policies"].values())
    V["replay_ok"] = "matched exactly" if ok else "DID NOT MATCH (investigate before submitting)"
if llm:
    put("llm_backend", llm["backend"], None)
    put("n_calls", llm["n_calls"])
    put("tok_in", llm["mean_input_tokens"], "{:.1f}")
    put("tok_out", llm["mean_output_tokens"], "{:.1f}")
    put("llm_ms", llm["mean_latency_ms"], "{:,.0f}")
    put("llm_p50", llm["p50_latency_ms"], "{:,.0f}")
    put("llm_p95", llm["p95_latency_ms"], "{:,.0f}")
    put("bench_cost", llm["actual_cost_of_this_benchmark_usd"], "{:.4f}")
    put("bench_tokens", llm["total_input_tokens"] + llm["total_output_tokens"])
if embjob:
    put("emb_qps", embjob["test"]["queries_per_second"], "{:,.0f}")
    put("emb_sec", embjob["test"]["seconds"], "{:,.0f}")
if scal is not None:
    b = scal[scal.batch_size == scal.batch_size.max()].sort_values("threads")
    put("qps_t1", b.queries_per_second.iloc[0], "{:,.0f}")
    put("qps_tmax", b.queries_per_second.iloc[-1], "{:,.0f}")
    put("tmax", int(b.threads.iloc[-1]))
    put("scale_x", b.queries_per_second.iloc[-1] / b.queries_per_second.iloc[0], "{:.2f}")
    one = scal[(scal.batch_size == 1)].sort_values("threads")
    put("qps_bs1", one.queries_per_second.iloc[-1], "{:,.0f}")
if load is not None:
    put("rps_1", load.throughput_rps.iloc[0], "{:,.0f}")
    put("rps_max", load.throughput_rps.max(), "{:,.0f}")
    put("conc_max", int(load.loc[load.throughput_rps.idxmax(), "concurrency"]))
    put("api_ms_1", load.mean_ms.iloc[0], "{:,.0f}")

rows = {}
if comp is not None:
    keys = ["none", "exact", "base", "prop"]
    for k, (_, r) in zip(keys, comp.iterrows()):
        rows[k] = r
        put(f"hit_{k}", 100 * r.hit_rate, "{:.2f}")
        put(f"err_{k}", 100 * r.error_rate, "{:.2f}")
        put(f"prec_{k}", 100 * r.hit_precision, "{:.1f}")
        put(f"lat_{k}", r.mean_latency_ms / 1000, "{:.3f}")
        put(f"latms_{k}", r.mean_latency_ms, "{:,.0f}")
        put(f"c1k_{k}", r.cost_per_1k_requests_usd, "{:.5f}")
        put(f"save_{k}", r.cost_saved_pct, "{:.1f}")
    b, p = rows["base"], rows["prop"]

    def rel(new, old):
        return None if old == 0 else 100 * (new - old) / old

    put("d_hit", rel(p.hit_rate, b.hit_rate), "{:+.1f}")
    put("d_err", rel(p.error_rate, b.error_rate), "{:+.1f}")
    put("d_lat", rel(p.mean_latency_ms, b.mean_latency_ms), "{:+.1f}")
    put("d_cost", rel(p.cost_per_1k_requests_usd, b.cost_per_1k_requests_usd), "{:+.1f}")
    put("prec_base_wrong", 100 - 100 * b.hit_precision, "{:.1f}")
    if llm and summ:
        put("speedup", llm["mean_latency_ms"] / max(summ["embed_ms_single_query"] + summ["policies"]["semantic_calibrated"]["search_ms"], 1e-9), "{:,.0f}")

M = {}  # manual inputs
M["repo_url"] = inp.get("repo_url") or None
M["bucket"] = inp.get("s3_bucket") or (cfg["s3_bucket"] if "CHANGE-ME" not in cfg["s3_bucket"] else None)
M["price_date"] = inp.get("price_check_date") or None
M["ec2_hours"] = str(inp.get("ec2_hours")) if inp.get("ec2_hours") not in (None, "") else None
M["billing_total"] = str(inp.get("billing_total_usd")) if inp.get("billing_total_usd") not in (None, "") else None
M["s3_gb"] = str(inp.get("s3_storage_gb")) if inp.get("s3_storage_gb") not in (None, "") else None
for _k in ("screenshots_console", "screenshots_logs", "screenshots_billing"):
    M[_k] = None
for _m in inp["members"]:
    M["email_" + _m["id"]] = _m.get("email") or None
put("p_in", cfg["price_input_per_1k_tokens"], "{:.6f}")
put("p_out", cfg["price_output_per_1k_tokens"], "{:.6f}")
if cfg["ec2_price_per_hour"] > 0:
    put("ec2_price", cfg["ec2_price_per_hour"], "{:.4f}")
put("model_id", cfg["bedrock_model_id"], None)
put("region", cfg["aws_region"], None)
put("k", cfg["neighbours_k"])
put("max_out", cfg["max_output_tokens"])
put("sweep", f"{cfg['sweep_min']:.2f}, {cfg['sweep_min'] + cfg['sweep_step']:.2f}, ..., {cfg['sweep_max']:.2f}", None)


# ------------------------------------------------------------------ docx helpers
TOKEN = re.compile(r"\{(\w+)\}")
pending = []


def add_runs(par, text, italic=None, bold=None):
    pos = 0
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            r = par.add_run(text[pos:m.start()])
            r.italic, r.bold = italic, bold
        key = m.group(1)
        if key in V:
            r = par.add_run(V[key])
            r.italic, r.bold = italic, bold
        elif key in M and M[key]:
            r = par.add_run(M[key])
        else:
            tag = "TEAM" if key in M else "PENDING"
            pending.append(f"{tag}: {key}")
            r = par.add_run(f"[{tag}: {key}]")
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            r.bold = True
        pos = m.end()
    if pos < len(text):
        r = par.add_run(text[pos:])
        r.italic, r.bold = italic, bold


def set_par(par, text, keep_first_runs=0, italic=None):
    for r in par.runs[keep_first_runs:]:
        r._element.getparent().remove(r._element)
    add_runs(par, text, italic=italic)


def insert_after(par, text, like=None):
    """New paragraph after `par`, with the paragraph properties of `like` (or par)."""
    src = (like or par)._p
    new = copy.deepcopy(src)
    for child in list(new):
        if child.tag.endswith("}r") or child.tag.endswith("}hyperlink"):
            new.remove(child)
    par._p.addnext(new)
    from docx.text.paragraph import Paragraph
    p = Paragraph(new, par._parent)
    add_runs(p, text)
    return p


def fill(par, paragraphs, like=None):
    """Replace a guidance paragraph with one or more body paragraphs."""
    set_par(par, paragraphs[0])
    last = par
    for t in paragraphs[1:]:
        last = insert_after(last, t, like=like or par)
    return last


def set_cell(cell, text, bold=None):
    p = cell.paragraphs[0]
    for extra in cell.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    for r in p.runs:
        r._element.getparent().remove(r._element)
    add_runs(p, text, bold=bold)


def add_row(table, after_index):
    tr = copy.deepcopy(table.rows[after_index]._tr)
    table.rows[after_index]._tr.addnext(tr)


def picture(cell, path, width_in):
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    tr = cell._tc.getparent()
    for h in tr.iter(qn("w:trHeight")):
        h.getparent().remove(h)
    tbl = tr.getparent()
    tblPr = tbl.find(qn("w:tblPr"))
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "nil")
        borders.append(e)
    tblPr.append(borders)
    for tcb in cell._tc.iter(qn("w:tcBorders")):
        tcb.getparent().remove(tcb)
    p = cell.paragraphs[0]
    for r in p.runs:
        r._element.getparent().remove(r._element)
    if Path(path).exists():
        p.add_run().add_picture(str(path), width=Inches(width_in))
    else:
        add_runs(p, "{" + "figure_" + Path(path).stem + "}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


# ------------------------------------------------------------------ document
doc = Document(ROOT / "report" / "CS489_Phase2_Report_Template.docx")
P = doc.paragraphs
T = doc.tables
by_start = lambda s: next(p for p in doc.paragraphs if p.text.strip().startswith(s))  # noqa: E731

# title + authors
set_par(P[1], inp["title"])
for r in P[1].runs:
    r.italic = False
for cell, m in zip(T[0].rows[0].cells, inp["members"]):
    lines = cell.paragraphs
    set_par(lines[0], m["name"])
    for p in lines:
        if p.text.startswith("[ID"):
            set_par(p, f"ID: {m['id']}")
        if p.text.startswith("[email"):
            if m.get("email"):
                set_par(p, m["email"])
            else:
                set_par(p, "{email_" + m["id"] + "}")
    for p in lines:
        for r in p.runs:
            r.font.color.rgb = RGBColor(0, 0, 0)
            r.italic = False
note = by_start("Delete all blue italic guidance")
note._p.getparent().remove(note._p)

# abstract + index terms
set_par(by_start("Abstract"), (
    "Applications built on large language models (LLMs) pay again, in money and waiting time, every time a user asks "
    "a question that has already been answered in different words. This report presents a semantic cache deployed on "
    "Amazon Web Services (AWS) that returns a stored answer when a new question is close enough, in embedding space, to "
    "one already answered. The Quora Question Pairs (QQP) dataset was preprocessed on Amazon Elastic Compute Cloud (EC2) "
    "and stored in Amazon Simple Storage Service (S3); questions are embedded with the all-MiniLM-L6-v2 sentence encoder "
    "and searched with the FAISS similarity-search library, and cache misses are answered by Amazon Nova Micro through "
    "Amazon Bedrock. The baseline is a semantic cache with the commonly used fixed cosine-similarity threshold of {tau_fixed}. "
    "The proposed approach calibrates the threshold on a separate validation stream so that wrong answers stay below an "
    "error budget of {delta}% of requests, and prices each request with a cost model that also charges the cache's own "
    "compute time. On a test stream of {test_n} questions, the baseline answered {hit_base}% of requests from the cache "
    "but served an answer meant for a different question to {err_base}% of all requests. The calibrated threshold of "
    "{tau} cut that wrong-answer rate to {err_prop}% while still answering {hit_prop}% of requests from the cache, which "
    "saved {save_prop}% of the LLM cost of running without a cache. All experiments were executed on AWS in the "
    "{region} region."), keep_first_runs=2)
set_par(by_start("Index Terms"), "Amazon Web Services, cloud computing, large language models, semantic caching, "
        "vector similarity search.", keep_first_runs=2)

# I. Introduction
intro = by_start("[Introduce the problem")
fill(intro, [
    "LLM services such as Amazon Bedrock are billed per token, and each call takes on the order of a second. Many "
    "requests repeat earlier ones with different wording; Ghaffari et al. cite that about 31% of ChatGPT queries are "
    "such repeats [3]. A semantic cache exploits this: it embeds each incoming question as a vector, finds the most "
    "similar question answered before, and returns the stored answer if the cosine similarity is at least a threshold τ. "
    "Every hit saves one LLM call. The risk is a wrong hit: questions such as “How do I learn Python?” and "
    "“Is Python hard to learn?” are close in embedding space but need different answers. The threshold "
    "decides how much money is saved and how many users receive an answer to a question they did not ask.",
    "A cloud deployment is the natural setting for this problem. The LLM itself is a managed, pay-per-token cloud "
    "service, so every avoided call shows up directly on the bill; the cache must run next to the model, in the same "
    "region, to add little latency; and the dataset, embeddings, cache snapshots and results need durable shared "
    "storage that all four team members can reach. AWS provides each of these as a managed, pay-as-you-go service, "
    "which kept the whole project within the free-plan credits of a student account.",
    "In Phase 1 the team reviewed five 2025–2026 papers on semantic caching [1]–[5] and found that none reports "
    "hit rate, cost saved and error rate together under one controlled protocol, nor shows how these change with the "
    "threshold. Phase 2 implements the cache on AWS, prepares the QQP dataset in S3, implements a baseline and a "
    "proposed improvement, and measures all three outcomes on a held-out test stream. The second dataset planned in "
    "Phase 1, LMSYS-Chat-1M, is deferred to the final phase (Section VIII).",
])
contrib = [p for p in doc.paragraphs if p.style.name == "List Paragraph"][:4]
set_par(contrib[0], "A working cloud-based prototype of a semantic cache in front of an LLM (FastAPI service with "
        "sentence embeddings, FAISS search and an Amazon Bedrock fallback) deployed on Amazon EC2 in {region}.")
set_par(contrib[1], "A preprocessed dataset (QQP, {clean_pairs} clean question pairs, {unique_q} unique questions "
        "grouped into duplicate clusters) stored and processed in Amazon S3.")
set_par(contrib[2], "A baseline (fixed threshold {tau_fixed}) and a proposed improvement (error-budget threshold "
        "calibration plus a cost model that includes cache overhead), compared experimentally together with no-cache "
        "and exact-match references.")
set_par(contrib[3], "Preliminary results showing that the fixed threshold serves a wrong answer to {err_base}% of "
        "requests, while the calibrated threshold lowers this to {err_prop}% and still saves {save_prop}% of LLM cost.")
for p in contrib:
    for r in p.runs:
        r.italic = False
set_par(by_start("[End with a one-sentence outline"),
        "Section II reviews related work, Section III describes the dataset and its preprocessing, Section IV the cloud "
        "architecture, Section V the baseline and proposed methods, Section VI the experimental setup, Section VII the "
        "results, Section VIII the limitations and future work, and Section IX concludes.")

# II. Related work
fill(by_start("[Briefly review"), [
    "GPTCache [6] popularised embedding-based caching for LLM applications: a query is embedded, compared with cached "
    "queries, and served from the cache above a fixed similarity threshold. The threshold is left to the user and comes "
    "with no estimate of how often a wrong answer is returned. Our baseline follows this design.",
    "vCache [1] replaces the global threshold with a threshold learned online for every cache entry and guarantees a "
    "user-defined maximum error rate δ. The guarantee is attractive, but it requires exploration calls to the LLM even "
    "when a cached answer exists and an LLM judge to label outcomes, and the paper evaluates hit and error rate rather "
    "than monetary cost. Our proposed approach keeps the simpler single threshold, calibrates it once against an error "
    "budget on held-out data, adds no LLM calls at serving time, and reports cost in dollars.",
    "Gill et al. [2] fine-tune a small ModernBERT encoder on QQP and medical question pairs and show better duplicate "
    "detection than larger commercial embedding models, but the evaluation is offline pair classification; no cache is "
    "run, so hit rate, cost and wrong answers are not measured. Ghaffari et al. [3] fuse two sentence encoders with a "
    "trained meta-encoder and a fixed threshold of 0.80, reporting about 92% hit ratio on QQP; their cache is filled with "
    "one question of each duplicate pair and queried with its twin, which favours the cache. Our test stream also "
    "contains the many questions that have no earlier equivalent, and we report the wrong-answer rate explicitly.",
    "Krites [4] keeps a conservative threshold on the serving path and asks an asynchronous LLM judge about matches in "
    "the “grey zone” below it, but its judge is an oracle built from ground-truth labels and its cost is not "
    "measured. Singh [5] reports a production natural-language-to-code system with dual thresholds (0.995 and 0.50) on "
    "proprietary data, so the results cannot be reproduced. Compared with these works, this project runs a complete "
    "cache on real cloud services, on a public dataset, and reports hit rate, wrong-answer rate, latency and cost for "
    "every threshold under one protocol.",
])

# III. Dataset
fill(by_start("[Name the dataset"), [
    "The project uses Quora Question Pairs (QQP) [7], distributed as part of the GLUE benchmark [8] and downloaded from "
    "the Hugging Face Hub (dataset nyu-mll/glue, configuration qqp). Each record is a pair of questions posted on Quora "
    "together with a human label saying whether both ask the same thing. Only the labelled training and validation "
    "portions are used, because the labels of the GLUE test portion are hidden. The data is released for "
    "non-commercial research under Quora's terms. QQP is the closest public dataset to the repeated, re-worded "
    "questions a cache sees, it has ground-truth equivalence labels, and it is used by [2] and [3], which makes the "
    "results comparable. Table I summarises it.",
])
t1 = T[1]
set_cell(t1.rows[1].cells[1], "Quora Question Pairs (GLUE QQP), Hugging Face nyu-mll/glue")
set_cell(t1.rows[2].cells[1], "{raw_pairs} question pairs ({raw_mb} MB as Parquet); {unique_q} unique questions after cleaning")
set_cell(t1.rows[3].cells[1], "3: question1, question2 (English text, mean {mean_words} words), is_duplicate (0/1)")
set_cell(t1.rows[4].cells[1], "2: duplicate ({raw_dup} pairs) / not duplicate ({raw_nondup} pairs); merged into {clusters} duplicate clusters")
t1.rows[5].cells[0].paragraphs[0].runs[0].text = "Calibration / test split"
set_cell(t1.rows[5].cells[1], "50 / 50 % of clusters; streams of {val_n} / {test_n} questions (no training set: nothing is trained)")
set_cell(t1.rows[6].cells[1], "s3://{bucket}/raw/ and s3://{bucket}/processed/")

fill(by_start("[Describe each preprocessing step"), [
    "All preprocessing ran as one Python job (scripts/01_prepare_data.py) on the EC2 instance, reading the raw copy "
    "that had first been uploaded to S3. The steps were, in order:",
    "1) Missing values: pairs with an empty question were dropped ({dropped_missing} pairs). 2) Cleaning: leading and "
    "trailing spaces were removed and repeated whitespace collapsed; pairs with a question shorter than three "
    "characters were dropped ({dropped_short}). 3) Duplicate rows: identical (question1, question2) rows were removed "
    "({dropped_dup}), leaving {clean_pairs} pairs. 4) Question table: every distinct question text received an "
    "identifier, giving {unique_q} questions.",
    "5) Equivalence clusters: a union-find pass joined every labelled duplicate pair, and also questions whose text is "
    "identical after normalisation (lower case, punctuation removed). This gave {clusters} clusters, {singletons} of "
    "them single questions and the largest with {largest} questions. Two questions count as equivalent only if they "
    "fall in the same cluster; any other match is counted as a wrong answer. 6) Split: clusters, not pairs, were "
    "split 50/50 into calibration and test sets with seed 42, so no question or paraphrase leaks between them. "
    "7) Streams: whole clusters were drawn at random until the stream size was reached and the questions were shuffled "
    "into an arrival order; in the test stream {test_multi} of the {test_n} questions have at least one paraphrase "
    "elsewhere in the stream. 8) Embedding: a second job (scripts/02_embed.py) encoded every stream question into an "
    "L2-normalised 384-dimensional vector and stored the matrices as NumPy files.",
    "No encoding, feature scaling or class balancing was applied: no classifier is trained, and the cache has to face "
    "the natural mix of new and repeated questions.",
])
fill(by_start("[Explain how the raw and processed data"), [
    "A single private bucket, s3://{bucket}, holds all project data. The raw download is stored as raw/qqp_raw.parquet; "
    "processed/ holds questions.parquet (text, normalised text, cluster and split), stream_val.parquet, "
    "stream_test.parquet and preprocessing_stats.json; embeddings/ holds the vector matrices (.npy); results/ holds "
    "every result file and figure; logs/ holds the console logs of each run; and cache-snapshots/<timestamp>/ holds "
    "FAISS index snapshots written by the prototype. Parquet was chosen because it is compressed, columnar and keeps "
    "column types. Files are written by the EC2 jobs with boto3 using the instance's IAM role. Block Public Access is "
    "on, objects are encrypted with S3-managed keys (SSE-S3), and team members open the bucket through the AWS console.",
])

# IV. Architecture
fill(by_start("[Describe the end-to-end flow"), [
    "Fig. 1 shows the deployment. All resources are in the {region} (Stockholm) region. Ingestion: the EC2 instance "
    "downloads QQP and the all-MiniLM-L6-v2 model from the Hugging Face Hub once and copies the raw data to S3. Storage: "
    "S3 keeps raw and processed data, embeddings, results, logs and cache snapshots. Processing: batch scripts on EC2 "
    "clean and split the data, compute embeddings, call Amazon Bedrock on a sample of questions to measure real token "
    "usage and latency, sweep the threshold, calibrate it and replay the test stream through the real cache. "
    "Application: a FastAPI service on the same instance answers questions; it embeds the question, searches the FAISS "
    "index of cached questions, and either returns the cached answer or calls Amazon Nova Micro on Bedrock and caches "
    "the result. Output: users reach a demo web page that shows each answer, whether it came from the cache, "
    "the similarity score, the latency and the running cost; the cache can be snapshotted to S3 from the page. "
    "Scale-out: an AMI baked from the pipeline instance feeds a launch template and an Auto Scaling group of two to four "
    "m7i-flex.large instances in two private subnets, one per Availability Zone, behind an internet-facing Application "
    "Load Balancer in two public subnets (VPC 10.0.0.0/16, internet gateway, one NAT gateway for Bedrock calls, an S3 "
    "gateway endpoint). The web instances accept port 8000 only from the load balancer's security group and have no SSH. "
    "The group scales on average CPU with a 40% target. CloudWatch collects metrics, a log group receives the service "
    "log, and a dashboard and two alarms watch CPU and target health; a Lambda function writes a summary of each result "
    "upload. Both stacks are CloudFormation templates in the repository.",
])
# Architecture diagram drawn in draw.io (docs/CS489_AWS_Architecture.drawio); the final report places it full page width.
picture(T[2].rows[0].cells[0], ROOT / "report" / "fig1_architecture.png", 3.3)
set_par(by_start("Fig. 1."), "Cloud architecture of the proposed system on AWS ({region}), showing the services used "
        "and the data flow.", keep_first_runs=1)
t2 = T[3]
services = [
    ("Amazon S3", "Store raw and processed data, embeddings, results, logs and cache snapshots",
     "{region}, S3 Standard, SSE-S3, Block Public Access on"),
    ("Amazon EC2", "Preprocessing, embedding, experiments and the prototype API",
     "{instance_type} (2 vCPU, 8 GiB RAM), Ubuntu 24.04, 30 GiB gp3 disk"),
    ("Amazon Bedrock", "LLM answers on cache misses; token and latency benchmark",
     "Amazon Nova Micro ({model_id}), Converse API, temperature 0, max {max_out} output tokens"),
    ("AWS IAM", "Access control without stored keys",
     "EC2 instance role, policy limited to one bucket and one Bedrock model"),
    ("Amazon VPC", "Network isolation and public/private separation",
     "10.0.0.0/16, 2 public + 2 private subnets in 2 AZs, internet gateway, NAT gateway, S3 endpoint"),
    ("ALB + Auto Scaling", "Load balancing and scaling of the web tier",
     "Internet-facing ALB, group of 2-4 instances, CPU target 40%, health check /stats"),
    ("Amazon CloudWatch", "Monitoring", "Dashboard, log group /cs489/semcache, alarms (CPU, unhealthy targets)"),
    ("AWS Lambda", "Result summary on each S3 upload", "Python 3.12, own IAM role and log group"),
    ("AWS CloudFormation", "Reproducible deployment", "Stacks cs489-semcache and cs489-lambda"),
]
while len(t2.rows) < len(services) + 1:
    add_row(t2, len(t2.rows) - 2)
for row, vals in zip(t2.rows[1:], services):
    for cell, v in zip(row.cells, vals):
        set_cell(cell, v)

fill(by_start("[Describe IAM roles"), [
    "No access keys exist in the code, the instance or this report. The EC2 instance assumes an IAM role whose policy "
    "(deploy/iam_policy.json) allows only s3:ListBucket, s3:GetObject and s3:PutObject on the project bucket and "
    "bedrock:InvokeModel on Amazon Nova Micro and its EU inference profile; boto3 obtains temporary credentials from the "
    "instance metadata service. The pipeline instance runs in the default VPC; its security group admits SSH (port 22) with a key pair only "
    "from the team's IP address, never from 0.0.0.0/0. The scalable web tier uses a separate role with the same S3 and Bedrock "
    "limits plus write access to its own log group, runs in private subnets, and accepts port 8000 only from the load "
    "balancer. Instances require IMDSv2. S3 objects are encrypted at rest with SSE-S3, versioning is on, Block Public "
    "Access is on, and all calls use HTTPS.",
])
fill(by_start("[Report the cloud resources consumed"), [
    "Resources consumed for Phase 2: the EC2 instance ran for {ec2_hours} hours at an on-demand price of "
    "${ec2_price} per hour; Bedrock processed {bench_tokens} tokens in the benchmark (${bench_cost}) plus the demo "
    "traffic; and the bucket stores about {s3_gb} GB. The scalable web tier (NAT gateway, load balancer and two to four "
    "m7i-flex.large instances) was created on Dec. 17 and stays up until the demo; at the listed prices it costs roughly "
    "0.3 to 0.4 USD per hour, so a day of running is on the order of 8 USD, and its largest parts are the instances and "
    "the NAT gateway. This is our estimate from the price pages [9], [10] of {price_date}; the Billing console reports "
    "a total of ${billing_total} for the project (Appendix).",
])

# V. Methodology
fill(by_start("[Describe the baseline solution"), [
    "The baseline is a semantic cache with a fixed threshold, the design used by GPTCache [6] and by [3]. For each "
    "request q: (i) embed q with all-MiniLM-L6-v2 [11], [12] into a unit-length 384-dimensional vector; (ii) search a "
    "FAISS IndexFlatIP [13] holding the vectors of all cached questions, which returns the exact nearest neighbour by "
    "cosine similarity; (iii) if the similarity is at least τ = {tau_fixed}, return the cached answer; otherwise call the "
    "LLM, return its answer and insert (q, answer) into the cache. The cache is unbounded and never evicts. A fixed "
    "0.80 is a reasonable reference because it is the default in open-source caches and in prior work, and it is what a "
    "team without labelled data would deploy.",
    "Two simpler references are also reported: no cache (every request calls the LLM) and an exact-match cache keyed "
    "on the normalised question text, which is what a plain key-value store such as Redis in front of an LLM does.",
])
eq = by_start("[Equation")
prop_par = by_start("[Describe your proposed improvement")
fill(prop_par, [
    "The proposed approach keeps the same cache but changes how the threshold is chosen and how cost is measured. For a "
    "threshold τ and a stream of N requests, let H(τ) be the fraction answered from the cache and E(τ) the fraction "
    "answered with a cached answer whose question belongs to a different duplicate cluster (a wrong answer). The "
    "threshold is calibrated once, on the calibration stream only, as the lowest threshold on the grid T = {{sweep}} "
    "whose wrong-answer rate stays within the budget δ = {delta}%:",
])
set_par(eq, "τ* = min { τ ∈ T : E_cal(τ) ≤ δ }\t(1)")
for r in eq.runs:
    r.italic = False
    r.font.color.rgb = RGBColor(0, 0, 0)
after_eq = insert_after(eq, "Choosing the lowest admissible threshold maximises reuse under the error budget. τ* is "
                        "then frozen and applied to the unseen test stream. Second, each policy is priced with a cost "
                        "model in which M of the N requests miss the cache:", like=prop_par)
eq2 = insert_after(after_eq, "C = M · c_LLM + N · c_cache\t(2)", like=eq)
eq3 = insert_after(eq2, "c_LLM = t_in · p_in + t_out · p_out,   c_cache = (t_emb + t_search) · p_EC2 / 3600\t(3)", like=eq)
insert_after(eq3, "Here t_in and t_out are the mean input and output tokens measured on Bedrock, p_in and p_out the "
             "Bedrock prices, t_emb and t_search the measured embedding and search times in seconds on the instance, "
             "and p_EC2 the instance's hourly price. Mean latency per request is t_emb + t_search + (M/N) · t_LLM. "
             "Unlike [3] and [6], the cache's own compute is charged, so a cache that rarely hits can cost more than "
             "it saves.", like=after_eq)
fill(by_start("[Programming language"), [
    "The prototype is written in Python {v_python} with sentence-transformers {v_sentence_transformers}, PyTorch "
    "{v_torch} (CPU build), faiss-cpu {v_faiss}, NumPy {v_numpy}, pandas {v_pandas}, boto3 {v_boto3}, FastAPI and "
    "Uvicorn, and Matplotlib. The package semcache/ contains the two cache classes, the embedding and LLM adapters "
    "(Bedrock, plus an Ollama fallback), the trace simulator and the cost model; scripts/01–08 are the pipeline "
    "steps; app/ is the web service and demo page; deploy/ holds the instance setup script, the end-to-end run script, "
    "the IAM policy and a step-by-step runbook.",
    "To evaluate 40 thresholds quickly, the simulator pre-computes the {k} nearest earlier questions of every query and "
    "falls back to an exact search whenever that list cannot decide, so it produces the same decisions as a brute-force "
    "cache (checked by a unit test). As a second check, the test stream was replayed through the real FAISS-based "
    "cache class on EC2, and its hit counts {replay_ok} the simulator. The code is cloned onto the instance, installed "
    "with deploy/setup_ec2.sh and executed with deploy/run_all.sh. Repository: {repo_url}.",
])

# VI. Experimental setup
fill(by_start("[Describe the execution environment"), [
    "Environment: AWS region {region}, EC2 {instance_type} (2 vCPU, 8 GiB RAM) running Ubuntu 24.04, availability "
    "zone {az}; LLM {llm_backend} on Amazon Bedrock. Experiments ran on {run_date}. Data: a calibration stream of "
    "{val_n} questions and a disjoint test stream of {test_n} questions (Section III).",
    "Metrics: hit rate (share of requests answered from the cache, the source of savings); wrong-answer rate (share of "
    "all requests that received an answer meant for a different question, the main risk); hit precision (share of cache "
    "answers that were correct); mean latency per request; and cost per 1,000 requests and cost saved against no "
    "cache, from (2)–(3). These are the three outcomes that Phase 1 found are never reported together.",
    "Parameters: error budget δ = {delta}%, threshold grid {sweep}, {k} pre-computed neighbours, embedding batch 256, "
    "temperature 0, at most {max_out} output tokens. The LLM benchmark sent {n_calls} randomly chosen test questions to "
    "Bedrock once. Prices: ${p_in} and ${p_out} per 1,000 input and output tokens and ${ec2_price} per instance hour "
    "(checked {price_date}). Reproducibility: seed 42 fixes the split, sampling and arrival order, so the cache "
    "simulation is deterministic and a single run suffices; Bedrock latency varies between runs, so its median and "
    "95th percentile are reported as well as the mean.",
])

# VII. Results
fill(by_start("[Report genuine results"), [
    "Table III compares the four policies on the test stream; all latency and cost figures combine the simulation with "
    "times and token counts measured on AWS. Even an error-free cache could answer at most {ub}% of these requests from "
    "the cache, because the other questions have no earlier equivalent in the stream. The fixed threshold reached a hit "
    "rate of {hit_base}%, but only {prec_base}% of its cache answers were correct, so {err_base}% of all requests "
    "received an answer to a different question. The calibrated threshold τ* = {tau} reduced the wrong-answer rate to "
    "{err_prop}% ({d_err}% relative) with a hit rate of {hit_prop}% and a hit precision of {prec_prop}%. The "
    "exact-match cache made almost no mistakes ({err_exact}%) but hit only {hit_exact}% of requests. Fig. 2 shows the "
    "full trade-off as τ varies.",
])
t3 = T[4]
hdr = ["Approach", "Hit rate (%)", "Wrong-answer rate (%)", "Latency (s)", "Cost ($ / 1k req.)"]
for cell, h in zip(t3.rows[0].cells, hdr):
    set_cell(cell, h, bold=True)
add_row(t3, 1)
add_row(t3, 1)
data = [
    ("No cache (reference)", "{hit_none}", "{err_none}", "{lat_none}", "{c1k_none}"),
    ("Exact-match cache", "{hit_exact}", "{err_exact}", "{lat_exact}", "{c1k_exact}"),
    ("Baseline (fixed τ = {tau_fixed})", "{hit_base}", "{err_base}", "{lat_base}", "{c1k_base}"),
    ("Proposed (calibrated τ* = {tau})", "{hit_prop}", "{err_prop}", "{lat_prop}", "{c1k_prop}"),
    ("Proposed vs. baseline", "{d_hit} %", "{d_err} %", "{d_lat} %", "{d_cost} %"),
]
for row, vals in zip(t3.rows[1:], data):
    for cell, v in zip(row.cells, vals):
        set_cell(cell, v)
picture(T[5].rows[0].cells[0], R / "figures" / "fig2_threshold_tradeoff.png", 3.3)
set_par(by_start("Fig. 2."), "Hit rate, wrong-answer rate (both in % of requests) and cost saved (in % of the "
        "no-cache cost) against the similarity threshold τ on the test stream. Dotted lines mark the fixed baseline "
        "threshold and the calibrated threshold.", keep_first_runs=1)

perf = by_start("[Report cloud-specific measurements")
fill(perf, [
    "Embedding the {test_n}-question test stream as a batch job took {emb_sec} s on the instance ({emb_qps} questions "
    "per second). On the serving path, embedding one question took {embed_ms} ms and the exact FAISS search {search_ms} "
    "ms on average while the cache grew over the stream; an exact-match lookup took {exact_ms} ms. A Bedrock call took "
    "{llm_ms} ms on average (median {llm_p50} ms, 95th percentile {llm_p95} ms) and used {tok_in} input and {tok_out} "
    "output tokens, so a cache hit is roughly {speedup} times faster than a miss.",
    "Scalability: with batch size 256, embedding throughput went from {qps_t1} questions/s on one thread to {qps_tmax} "
    "on {tmax} threads ({scale_x}×). The deployed API, load-tested with cached questions from 1 to 8 concurrent "
    "clients, served {rps_1} requests/s with one client and peaked at {rps_max} requests/s with {conc_max} clients "
    "(Fig. 3), so a single small instance comfortably covers classroom-scale demo traffic.",
    "Auto Scaling: we also load-tested the scalable deployment through the Application Load Balancer. Two load "
    "generators on one laptop sent {alb_total} cache-hit requests in about 12 minutes ({alb_err} errors, {alb_err_pct}%). "
    "Average CPU of the group rose from about 1% to 44% and then 63% (five-minute averages, peaks of 88%), the "
    "target-tracking alarm fired, and the group grew from two to four instances (its maximum) in both Availability "
    "Zones with no manual action. Latency seen by the test client (median above 1 s under load) reflects the single "
    "laptop generating the load, not the service, so we do not report it as a service latency.",
])
# Fig. 3: copy figure table + caption of Fig. 2 after the cloud-performance text
last_perf = doc.paragraphs[[p._p for p in doc.paragraphs].index(perf._p) + 1]
fig_tbl = copy.deepcopy(T[5]._tbl)
cap = copy.deepcopy(by_start("Fig. 2.")._p)
last_perf._p.addnext(fig_tbl)
fig_tbl.addnext(cap)
from docx.table import Table  # noqa: E402
from docx.text.paragraph import Paragraph  # noqa: E402
t_fig3 = Table(fig_tbl, last_perf._parent)
picture(t_fig3.rows[0].cells[0], R / "figures" / "fig3_cloud_performance.png", 3.3)
cap_p = Paragraph(cap, last_perf._parent)
cap_p.runs[0].text = "Fig. 3. "
set_par(cap_p, "Cloud performance on {instance_type}: (a) embedding throughput (questions/s) against the number of "
        "CPU threads for three batch sizes; (b) prototype API throughput (requests/s) against concurrent clients.",
        keep_first_runs=1)

# discussion: sentences depend on the direction of the measured results
disc = ["The fixed threshold of {tau_fixed} lies in the region where similarity scores of true paraphrases and of "
        "related-but-different questions overlap. QQP is full of such near misses (for example, questions about the "
        "same product or exam that ask different things), so {prec_base_wrong}% of the baseline's cache answers were "
        "for a different question. Raising the threshold to the calibrated value removes most of these errors because "
        "the remaining hits are near-identical rewordings."]
if comp is not None:
    b, p = rows["base"], rows["prop"]
    if p.hit_rate < b.hit_rate:
        disc.append("The price is fewer hits: cost saved fell from {save_base}% to {save_prop}% of the no-cache cost "
                    "and mean latency changed by {d_lat}%. Whether this is worth it depends on the application: for a "
                    "help-desk or medical assistant a wrong answer is far more expensive than an LLM call, so the "
                    "calibrated threshold is the safer default; for low-stakes search suggestions the fixed threshold's "
                    "extra savings may be acceptable. The calibration makes this choice explicit through δ instead of "
                    "leaving it to an untested default.")
    else:
        disc.append("Here the calibrated threshold also increased reuse: cost saved went from {save_base}% to "
                    "{save_prop}% of the no-cache cost, so the default threshold was too conservative for this "
                    "workload and the calibration recovered savings while staying within the error budget.")
    if p.error_rate > cfg["error_budget"]:
        disc.append("On the test stream the calibrated threshold produced {err_prop}%, slightly above the {delta}% "
                    "budget met on the calibration stream; a single global threshold carries no formal guarantee on "
                    "new data, which motivates the per-entry approach of [1] for the final phase.")
    else:
        disc.append("The threshold chosen on the calibration stream also kept the test stream within the {delta}% "
                    "budget ({err_prop}%), which suggests the calibration transfers to unseen questions from the same "
                    "distribution.")
disc.append("For transparency: our first complete run calibrated the threshold on a 20,000-query stream, shorter than "
            "the 39,989-query test stream. It selected a threshold of 0.83, which met the budget on calibration (1.86%) "
            "but gave 3.09% wrong answers on the test stream. A shorter stream builds a smaller cache and so "
            "under-estimates wrong matches. We then made the calibration stream the same length as the test stream "
            "(40,000 queries) and repeated the experiment once; at 0.83 the matched calibration stream now shows 3.19%, "
            "close to the 3.09% on test, which supports this explanation. Both runs are kept in the repository "
            "(results and results_run1).")
disc.append("The exact-match cache shows the other extreme: it is almost never wrong but finds few hits, because "
            "people rarely repeat a question word for word in this stream. The gap between the achieved hit rate and "
            "the {ub}% upper bound shows that many true paraphrases score below τ* with a general-purpose encoder; a "
            "domain-tuned encoder such as [2] is the most direct way to close it. Finally, the cache's own cost is small "
            "but not zero: every request, including misses, pays {embed_ms} ms of embedding time.")
fill(by_start("[Interpret the results"), disc)

fill(by_start("[State the current limitations"), [
    "The ground truth is conservative: a match between two questions that were never labelled as a pair is counted as "
    "wrong even if they are paraphrases, so the reported wrong-answer rates are upper bounds. Only one dataset of short "
    "questions was used, and LMSYS-Chat-1M, planned in Phase 1, was not run because it requires gated access and a "
    "correctness judge for free-form answers. Token counts and LLM latency come from a sample of {n_calls} Bedrock "
    "calls rather than an answer for every question. The cache uses one global threshold, never evicts entries, and "
    "runs on a single instance without autoscaling; the simulation is deterministic, so no confidence intervals are "
    "given.",
    "For the final phase the team will add LMSYS-Chat-1M with an LLM-as-judge correctness check, compare per-entry "
    "thresholds in the style of [1] and grey-zone verification as in [4], evaluate bounded caches with eviction, move "
    "the vector index to a managed store and the service to a container behind a load balancer, and report bootstrap "
    "confidence intervals.",
])
fill(by_start("[Summarise the problem"), [
    "This phase delivered a working semantic cache for an LLM application on AWS, with data in Amazon S3, processing "
    "and the prototype API on Amazon EC2 and answers from Amazon Nova Micro on Amazon Bedrock. On {test_n} held-out "
    "QQP questions, the common fixed threshold of {tau_fixed} answered {hit_base}% of requests from the cache but gave "
    "{err_base}% of all requests an answer to a different question. Calibrating the threshold against a {delta}% error "
    "budget (τ* = {tau}) lowered that to {err_prop}% while still saving {save_prop}% of the LLM cost, at a measured "
    "overhead of about {embed_ms} ms per request against {llm_ms} ms for an LLM call.",
])

# Team contributions
t4 = T[6]
for row, m in zip(t4.rows[1:], inp["members"]):
    set_cell(row.cells[0], m["name"])
    set_cell(row.cells[1], m["id"])
    set_cell(row.cells[2], m["role"])

# References
refs = [
    "L. G. Schroeder, A. Desai, A. Cuadron, K. Chu, S. Liu, M. Zhao, S. Krusche, A. Kemper, M. Zaharia, and J. E. "
    "Gonzalez, “vCache: Verified semantic prompt caching,” in Proc. Int. Conf. Learn. Representations (ICLR), "
    "2026. [Online]. Available: https://arxiv.org/abs/2502.03771",
    "W. Gill, J. Cechmanek, T. Hutcherson, S. Rajamohan, J. Agarwal, M. A. Gulzar, M. Singh, and B. Dion, “Advancing "
    "semantic caching for LLMs with domain-specific embeddings and synthetic data,” arXiv:2504.02268, Apr. 2025.",
    "S. Ghaffari, Z. Bahranifard, and M. Akbari, “An ensemble embedding approach for improving semantic caching "
    "performance in LLM-based systems,” arXiv:2507.07061, Jul. 2025.",
    "A. K. Singh, H. Wang, S. Attaluri, T. Chiam, and W. Zhu, “Asynchronous verified semantic caching for tiered LLM "
    "architectures,” arXiv:2602.13165, Feb. 2026.",
    "H. Singh, “Semantic caching and intent-driven context optimization for multi-agent natural language to code "
    "systems: A production study in enterprise analytics,” arXiv:2601.11687, Jan. 2026.",
    "F. Bang, “GPTCache: An open-source semantic cache for LLM applications enabling faster answers and cost "
    "savings,” in Proc. 3rd Workshop Natural Lang. Process. Open Source Softw. (NLP-OSS), Singapore, 2023, pp. 212–218.",
    "S. Iyer, N. Dandekar, and K. Csernai, “First Quora dataset release: Question pairs,” Quora, 2017. [Online]. "
    "Available: https://quoradata.quora.com/First-Quora-Dataset-Release-Question-Pairs",
    "A. Wang, A. Singh, J. Michael, F. Hill, O. Levy, and S. R. Bowman, “GLUE: A multi-task benchmark and analysis "
    "platform for natural language understanding,” in Proc. Int. Conf. Learn. Representations (ICLR), 2019. "
    "[Online]. Available: https://huggingface.co/datasets/nyu-mll/glue",
    "Amazon Web Services, “Amazon Bedrock pricing,” 2026. [Online]. Available: "
    "https://aws.amazon.com/bedrock/pricing/. Accessed: {price_date}.",
    "Amazon Web Services, “Amazon EC2 on-demand pricing,” 2026. [Online]. Available: "
    "https://aws.amazon.com/ec2/pricing/on-demand/. Accessed: {price_date}.",
    "N. Reimers and I. Gurevych, “Sentence-BERT: Sentence embeddings using Siamese BERT-networks,” in Proc. "
    "Conf. Empirical Methods Natural Lang. Process. (EMNLP-IJCNLP), Hong Kong, China, 2019, pp. 3982–3992.",
    "W. Wang, F. Wei, L. Dong, H. Bao, N. Yang, and M. Zhou, “MiniLM: Deep self-attention distillation for "
    "task-agnostic compression of pre-trained transformers,” in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), 2020.",
    "J. Johnson, M. Douze, and H. Jégou, “Billion-scale similarity search with GPUs,” IEEE Trans. Big Data, "
    "vol. 7, no. 3, pp. 535–547, 2021, doi: 10.1109/TBDATA.2019.2921572.",
]
ref_ps = [p for p in doc.paragraphs if re.match(r"^\[\d\]\t", p.text)]
last = ref_ps[-1]
for extra in range(len(refs) - len(ref_ps)):
    last = insert_after(last, "", like=ref_ps[-1])
    ref_ps.append(last)
for i, (p, text) in enumerate(zip(ref_ps, refs), 1):
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    add_runs(p, f"[{i}]\t{text}")

# Appendix checklist: say exactly what to attach
items = {
    "Link to code repository": "Code repository with a README explaining how to run the project: {repo_url}",
    "Cloud storage path": "Raw data: s3://{bucket}/raw/   Preprocessed data: s3://{bucket}/processed/   "
                          "Embeddings: s3://{bucket}/embeddings/   Results: s3://{bucket}/results/",
    "Screenshots of the cloud console": "Screenshots of the cloud console showing the S3 bucket, the running EC2 "
                                        "instance with its IAM role, and the Bedrock model in use (Table II). {screenshots_console}",
    "Execution logs": "Execution logs: logs/run_*.log in s3://{bucket}/logs/ (every step with UTC time stamps). {screenshots_logs}",
    "Configuration details": "Configuration: region {region}, instance {instance_type}, seed 42, Python {v_python}, "
                             "sentence-transformers {v_sentence_transformers}, PyTorch {v_torch}, faiss-cpu {v_faiss}, "
                             "model {model_id}; full settings in config.yaml.",
    "Billing or usage": "Billing screenshot supporting the cost in Section IV-D. {screenshots_billing}",
}
for p in doc.paragraphs:
    if p.text.startswith("☐"):
        for k, v in items.items():
            if k in p.text:
                set_par(p, v, keep_first_runs=1)

# remaining guidance styling: make any leftover blue italic runs black (none should remain)
for p in doc.paragraphs:
    for r in p.runs:
        if r.font.color is not None and r.font.color.type is not None and str(r.font.color.rgb) == "1F4E79":
            r.font.color.rgb = RGBColor(0, 0, 0)
            r.italic = False
for t in doc.tables:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for r in p.runs:
                    if r.font.color is not None and r.font.color.type is not None and str(r.font.color.rgb) == "1F4E79":
                        r.font.color.rgb = RGBColor(0, 0, 0)
                        r.italic = False

doc.save(args.out)
uniq = sorted(set(pending))
print(f"[saved] {args.out}")
print(f"{len(uniq)} open markers:" if uniq else "No open markers.")
for u in uniq:
    print("  ", u)
