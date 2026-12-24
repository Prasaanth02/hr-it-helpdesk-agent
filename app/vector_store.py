"""Local vector store for RAG.

Honest implementation note: to run with zero paid API keys and zero heavy
downloads, documents are embedded with TF-IDF vectors (a real sparse vector
representation) and searched by cosine similarity. The interface
(add/search) is the same shape as Chroma/FAISS, so swapping in Chroma +
sentence-transformers embeddings is a drop-in change in this one file.
"""
import math
import re
from collections import Counter
from pathlib import Path

STOP = set("a an the is are was were be been to of in on for and or i you we "
           "my me do does how what when where who can will with at by from".split())


def tokenize(text: str):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1]


def chunk_text(text: str, source: str, max_chars: int = 600):
    """Split a policy doc into heading-aware chunks."""
    chunks, current, heading = [], [], source
    for line in text.splitlines():
        if line.startswith("#"):
            if current:
                chunks.append((heading, "\n".join(current).strip()))
                current = []
            heading = f"{source} — {line.lstrip('# ').strip()}"
        elif line.strip():
            current.append(line.strip())
        if sum(len(c) for c in current) > max_chars:
            chunks.append((heading, "\n".join(current).strip()))
            current = []
    if current:
        chunks.append((heading, "\n".join(current).strip()))
    return [(h, c) for h, c in chunks if len(c) > 30]


class TfidfVectorStore:
    def __init__(self):
        self.docs = []          # list of {source, text, tf}
        self.idf = {}

    def add(self, source: str, text: str):
        self.docs.append({"source": source, "text": text, "tf": Counter(tokenize(text))})

    def build(self):
        n = len(self.docs)
        df = Counter()
        for d in self.docs:
            df.update(d["tf"].keys())
        self.idf = {w: math.log((n + 1) / (c + 1)) + 1 for w, c in df.items()}
        for d in self.docs:
            d["vec"] = self._vec(d["tf"])

    def _vec(self, tf: Counter):
        vec = {w: (1 + math.log(c)) * self.idf.get(w, 1.0) for w, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {w: v / norm for w, v in vec.items()}

    def search(self, query: str, top_k: int = 3):
        qvec = self._vec(Counter(tokenize(query)))
        scored = []
        for d in self.docs:
            score = sum(qvec.get(w, 0.0) * v for w, v in d["vec"].items())
            scored.append((score, d))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [(s, d["source"], d["text"]) for s, d in scored[:top_k] if s > 0]


def load_policies(policy_dir: Path) -> TfidfVectorStore:
    store = TfidfVectorStore()
    for path in sorted(policy_dir.glob("*.md")):
        for heading, chunk in chunk_text(path.read_text(encoding="utf-8"), path.name):
            store.add(heading, chunk)
    store.build()
    return store
