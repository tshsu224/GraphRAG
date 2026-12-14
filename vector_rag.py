"""Traditional RAG baseline: vector search over text chunks.

Each chunk of data/tour_corpus.md is turned into a TF-IDF vector
(character 2-4-grams, so English and Chinese both work). The question is
embedded the same way, the top-k chunks by cosine similarity are retrieved,
and the LLM answers from those chunks only. Without an LLM key, the answer is
the retrieved text itself (extractive), so you can still see what retrieval found.
"""
from __future__ import annotations

import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import llm

CORPUS = Path(__file__).parent / "data" / "tour_corpus.md"


def load_chunks(path: Path = CORPUS):
    text = Path(path).read_text(encoding="utf-8")
    body = "\n".join(l for l in text.splitlines() if not l.startswith("#"))
    chunks = []
    for part in body.split("\n---"):
        part = part.strip()
        m = re.match(r"\[([^\]]+)\]\s*(.*)", part, re.S)
        if m:
            chunks.append({"id": m.group(1), "text": m.group(2).strip()})
    return chunks


class VectorRAG:
    def __init__(self, k: int = 3):
        self.k = k
        self.chunks = load_chunks()
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), lowercase=True)
        self.M = self.vec.fit_transform(c["text"] for c in self.chunks)

    def retrieve(self, question: str):
        sims = cosine_similarity(self.vec.transform([question]), self.M)[0]
        order = sims.argsort()[::-1][: self.k]
        return [{**self.chunks[i], "score": float(sims[i])} for i in order]

    def ask(self, question: str) -> dict:
        hits = self.retrieve(question)
        context = "\n\n".join(h["text"] for h in hits)
        answer = llm.generate(question, context)
        extractive = " ".join(h["text"].splitlines()[0] for h in hits)
        return {"answer": answer or extractive, "used_llm": answer is not None,
                "llm_error": llm.last_error, "hits": hits, "context": context}


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "Which rooms talk about the roller coaster, and through which tags?"
    out = VectorRAG().ask(q)
    print("Q:", q)
    for h in out["hits"]:
        print(f"  [{h['score']:.3f}] {h['id']}")
    print("A:", out["answer"], "(LLM)" if out["used_llm"] else "(extractive, no LLM key)")
