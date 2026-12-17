"""Independent data and result check. Run from a folder holding questions.parquet, stream_val.parquet, stream_test.parquet,
stream_test.npy (download them from s3://<bucket>/processed and /embeddings). Checks the split has no leakage
and re-counts hits and wrong answers with a plain brute-force cache replay (no FAISS, no simulator code).
    python scripts/09_verify_data.py   ->  verification.json"""
import json, time, numpy as np, pandas as pd
q = pd.read_parquet("questions.parquet"); t = pd.read_parquet("stream_test.parquet"); v = pd.read_parquet("stream_val.parquet")
res = {}
res["questions"] = len(q); res["unique_qid"] = int(q.qid.nunique()); res["clusters"] = int(q.cluster.nunique())
res["empty_text"] = int((q.text.str.strip().str.len() == 0).sum()); res["null_text"] = int(q.text.isna().sum())
res["split_counts"] = q.split.value_counts().to_dict()
# every cluster lives in exactly one split
cs = q.groupby("cluster").split.nunique(); res["clusters_in_multiple_splits"] = int((cs > 1).sum())
# streams do not share clusters or questions
res["val_test_shared_clusters"] = len(set(v.cluster) & set(t.cluster)); res["val_test_shared_qids"] = len(set(v.qid) & set(t.qid))
res["stream_splits"] = {"val": v.split.unique().tolist(), "test": t.split.unique().tolist()}
res["stream_dup_qids_within"] = {"val": int(v.qid.duplicated().sum()), "test": int(t.qid.duplicated().sum())}
# normalisation is the lowercase/collapsed text
E = np.load("stream_test.npy"); res["emb_shape"] = list(E.shape); res["emb_norm_min_max"] = [float(np.linalg.norm(E, axis=1).min()), float(np.linalg.norm(E, axis=1).max())]
res["emb_rows_match_stream"] = bool(E.shape[0] == len(t))
cl = t.cluster.to_numpy()
def replay(tau):
    store = np.zeros_like(E); sc = np.zeros(len(E), dtype=np.int64); m = 0; hits = wrong = 0
    for i in range(len(E)):
        if m:
            s = store[:m] @ E[i]; j = int(s.argmax())
            if s[j] >= tau:
                hits += 1; wrong += int(sc[j] != cl[i]); continue
        store[m] = E[i]; sc[m] = cl[i]; m += 1
    return hits, wrong
rep = {}
for tau in (0.80, 0.87):
    t0 = time.time(); h, w = replay(tau); rep[str(tau)] = {"hits": h, "wrong": w, "hit_rate": h / len(E), "wrong_rate": w / len(E), "sec": round(time.time() - t0, 1)}
res["independent_replay_test"] = rep
print(json.dumps(res, indent=1))
json.dump(res, open("verification.json", "w"), indent=1)
