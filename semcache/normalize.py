import re
import unicodedata

_ws = re.compile(r"\s+")
_punct = re.compile(r"[^\w\s]")


def normalize(text: str) -> str:
    """Normalisation used for exact-match keys: NFKC, lower case, no punctuation,
    single spaces. "What is AWS?" and "what is aws" map to the same key."""
    t = unicodedata.normalize("NFKC", str(text)).lower()
    t = _punct.sub(" ", t)
    return _ws.sub(" ", t).strip()
