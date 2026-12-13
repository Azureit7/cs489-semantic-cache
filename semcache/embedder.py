"""Sentence embedders. All return L2-normalised float32 vectors, so the inner
product equals cosine similarity."""
import numpy as np


class MiniLMEmbedder:
    def __init__(self, model_name: str, batch_size: int = 256):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name, device="cpu")
        self.batch_size = batch_size
        self.dim = self.model.get_sentence_embedding_dimension()
        self.name = model_name

    def encode(self, texts) -> np.ndarray:
        v = self.model.encode(list(texts), batch_size=self.batch_size, normalize_embeddings=True,
                              convert_to_numpy=True, show_progress_bar=False)
        return v.astype(np.float32)


class TfidfEmbedder:
    """Offline fallback used ONLY for smoke tests where model downloads are blocked."""

    def __init__(self, corpus=None, dim: int = 256):
        from sklearn.feature_extraction.text import HashingVectorizer

        self.vec = HashingVectorizer(n_features=dim, ngram_range=(1, 2), alternate_sign=False, norm="l2")
        self.dim = dim
        self.name = "hashing-tfidf (test only)"

    def encode(self, texts) -> np.ndarray:
        return self.vec.transform(list(texts)).toarray().astype(np.float32)


def make_embedder(cfg):
    if cfg["embedder"] == "minilm":
        return MiniLMEmbedder(cfg["embedding_model"], cfg["embed_batch_size"])
    if cfg["embedder"] == "tfidf":
        return TfidfEmbedder()
    raise ValueError(cfg["embedder"])
