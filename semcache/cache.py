"""Cache implementations used by the live prototype service.

ExactCache    - baseline: key = normalised prompt text (what a plain Redis /
                dictionary cache in front of an LLM does).
SemanticCache - embedding + FAISS nearest-neighbour lookup; a hit is returned
                when cosine similarity >= threshold.
"""
import threading
import time
from dataclasses import dataclass, field

import faiss
import numpy as np

from .normalize import normalize


@dataclass
class Lookup:
    hit: bool
    answer: str | None = None
    matched_prompt: str | None = None
    similarity: float | None = None
    embed_ms: float = 0.0
    search_ms: float = 0.0


class ExactCache:
    name = "exact"

    def __init__(self):
        self.store: dict[str, tuple[str, str]] = {}
        self.lock = threading.Lock()

    def lookup(self, prompt: str) -> Lookup:
        t0 = time.perf_counter()
        key = normalize(prompt)
        with self.lock:
            item = self.store.get(key)
        ms = (time.perf_counter() - t0) * 1000
        if item:
            return Lookup(True, item[1], item[0], 1.0, 0.0, ms)
        return Lookup(False, search_ms=ms)

    def insert(self, prompt: str, answer: str, vector=None):
        with self.lock:
            self.store[normalize(prompt)] = (prompt, answer)

    def __len__(self):
        return len(self.store)


class SemanticCache:
    name = "semantic"

    def __init__(self, embedder, threshold: float):
        self.embedder = embedder
        self.threshold = float(threshold)
        self.index = faiss.IndexFlatIP(embedder.dim)   # exact cosine search on normalised vectors
        self.prompts: list[str] = []
        self.answers: list[str] = []
        self.lock = threading.Lock()

    def embed(self, prompt: str):
        t0 = time.perf_counter()
        v = self.embedder.encode([prompt])
        return v, (time.perf_counter() - t0) * 1000

    def lookup(self, prompt: str, vector=None) -> Lookup:
        embed_ms = 0.0
        if vector is None:
            vector, embed_ms = self.embed(prompt)
        t0 = time.perf_counter()
        with self.lock:
            if self.index.ntotal == 0:
                return Lookup(False, embed_ms=embed_ms, search_ms=(time.perf_counter() - t0) * 1000)
            sims, ids = self.index.search(vector, 1)
        search_ms = (time.perf_counter() - t0) * 1000
        sim, idx = float(sims[0, 0]), int(ids[0, 0])
        if sim >= self.threshold:
            return Lookup(True, self.answers[idx], self.prompts[idx], sim, embed_ms, search_ms)
        return Lookup(False, None, self.prompts[idx], sim, embed_ms, search_ms)

    def insert(self, prompt: str, answer: str, vector=None):
        if vector is None:
            vector, _ = self.embed(prompt)
        with self.lock:
            self.index.add(vector)
            self.prompts.append(prompt)
            self.answers.append(answer)

    def __len__(self):
        return self.index.ntotal

    # persistence (snapshots are uploaded to S3 by the service)
    def save(self, path_prefix: str):
        import json
        faiss.write_index(self.index, path_prefix + ".faiss")
        with open(path_prefix + ".json", "w") as f:
            json.dump({"threshold": self.threshold, "prompts": self.prompts, "answers": self.answers}, f)

    def load(self, path_prefix: str):
        import json
        self.index = faiss.read_index(path_prefix + ".faiss")
        with open(path_prefix + ".json") as f:
            d = json.load(f)
        self.prompts, self.answers = d["prompts"], d["answers"]
