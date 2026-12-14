"""Traditional RAG vs GraphRAG on the same 5 questions (3 need multi-hop reasoning).

Run:  python compare.py   (writes results/comparison.md and results/comparison.csv)

Scoring: each question lists the facts a correct answer must contain (from the
team's room and tag tables); only what the question asks for is required
(e.g. a route question does not require the click count). "Facts covered" counts how many of them appear in
the answer. For the RAG we also check which of the needed chunks its top-3
retrieval actually found, which explains most wins and losses.
Set GEMINI_API_KEY first to get LLM-written answers for both systems.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import llm
from graphrag import GraphRAG
from vector_rag import VectorRAG

OUT = Path(__file__).parent / "results"

QUESTIONS = [
    {"q": "What tags are in the Castle Gift Shop?", "hops": "1 hop",
     "facts": ["shelf product", "product series list"],
     "chunks": ["tag-shelf", "tag-list"],
     "why": "Single hop, but the two tags sit in two separate chunks. GraphRAG reads both from the room's hasTag "
            "edges; RAG gets them only if similarity search ranks both chunks into its top-3."},
    {"q": "Which rooms talk about the roller coaster, and through which tags?", "hops": "2 hops",
     "facts": ["entrance", "website", "ride rules", "ride video"],
     "chunks": ["tag-web", "tag-coaster-pdf", "tag-coaster-video"],
     "why": "Needs Room -> Tag -> Thing across 3 chunks (website, ride rules, ride video). The website text says "
            "'rides', not 'roller coaster'; GraphRAG still links it through Web tag -introduces-> roller coaster, "
            "and collects all three tags through talksAbout edges. RAG gets only what its top-3 search returns."},
    {"q": "What is the farthest room from the entrance, and which tags can I open on the way?", "hops": "multi-hop + path",
     "facts": ["starlight bay", "ticket price", "website", "ferris wheel ride rules"],
     "chunks": ["room-entrance", "room-hall", "room-coaster", "room-ferris", "room-giftshop", "room-bay",
                "tag-ticket", "tag-web", "tag-ferris-pdf"],
     "why": "The answer is computed, not written anywhere: it needs every room's hotspots (6 chunks) plus "
            "the tags on the path, far more than a top-3 retrieval returns. GraphRAG runs a shortest-path query (rule R1)."},
    {"q": "Which things appear in only one room?", "hops": "inference (R3) + counting",
     "facts": ["ticket price"],
     "wrong": ["roller coaster", "ferris wheel", "gift shop product"],
     "chunks": ["tag-ticket", "tag-web", "tag-coaster-pdf", "tag-coaster-video", "tag-ferris-pdf", "tag-shelf", "tag-list"],
     "why": "Needs all 7 tags to count rooms per thing. GraphRAG uses the appearsIn facts inferred by rule R3; "
            "text retrieval sees only part of the tags, so it cannot tell 'only one'."},
    {"q": "How do I get from Starlight Bay to the Castle Gift Shop?", "hops": "multi-hop path",
     "facts": ["ferris wheel", "main hall"],
     "chunks": ["room-bay", "room-ferris", "room-hall"],
     "why": "Three rooms' hotspots must be chained in order. GraphRAG follows hotspotTo edges; RAG must find "
            "and chain three separate chunks."},
]


def covered(answer: str, facts, wrong=()):
    """Facts found in the answer. A wrong item named in the answer (a thing that does
    NOT belong in it) cancels one fact. This is a rough automatic check: read the answers too."""
    a = answer.lower().replace("three click", "3 click")
    hit = [f for f in facts if f in a]
    bad = [w for w in wrong if w in a]
    return hit[: max(0, len(hit) - len(bad))]


def run():
    g, v = GraphRAG(), VectorRAG(k=3)
    rows = []
    for i, item in enumerate(QUESTIONS, 1):
        go, vo = g.ask(item["q"]), v.ask(item["q"])
        gh = covered(go["answer"], item["facts"], item.get("wrong", ()))
        vh = covered(vo["answer"], item["facts"], item.get("wrong", ()))
        found = [h["id"] for h in vo["hits"] if h["id"] in item["chunks"]]
        n = len(item["facts"])
        winner = "GraphRAG" if len(gh) > len(vh) else "RAG" if len(vh) > len(gh) else "Tie"
        rows.append({
            "#": i, "question": item["q"], "hops": item["hops"],
            "rag_answer": vo["answer"], "graphrag_answer": go["answer"],
            "rag_facts": f"{len(vh)}/{n}", "graphrag_facts": f"{len(gh)}/{n}", "winner": winner,
            "rag_chunks_found": f"{len(found)}/{len(item['chunks'])} needed chunks in top-3",
            "graphrag_query": go["retrieval"].intent,
            "rag_by": "LLM" if vo["used_llm"] else ("fallback: " + vo["llm_error"] if vo["llm_error"] else "no LLM"),
            "graphrag_by": "LLM" if go["used_llm"] else ("fallback: " + go["llm_error"] if go["llm_error"] else "no LLM"),
            "why": item["why"],
        })
    return rows


def write(rows):
    OUT.mkdir(exist_ok=True)
    mode = (f"LLM answers by {llm.model_name()}" if llm.available()
            else "No LLM key: RAG answer = retrieved text, GraphRAG answer = template from the graph query")
    md = ["# Traditional RAG vs GraphRAG: 5 questions", "", f"Mode: {mode}.", "",
          "| # | Question | Hops | RAG facts | GraphRAG facts | Better |",
          "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        md.append(f"| {r['#']} | {r['question']} | {r['hops']} | {r['rag_facts']} | {r['graphrag_facts']} | {r['winner']} |")
    md += ["", "## Answers and explanation", ""]
    for r in rows:
        md += [f"### Q{r['#']}. {r['question']}", "",
               f"- **Traditional RAG** ({r['rag_facts']} facts; {r['rag_chunks_found']}; answer by {r['rag_by']}): {r['rag_answer']}",
               f"- **GraphRAG** ({r['graphrag_facts']} facts; query type `{r['graphrag_query']}`; answer by {r['graphrag_by']}): {r['graphrag_answer']}",
               f"- **Why:** {r['why']}", ""]
    (OUT / "comparison.md").write_text("\n".join(md), encoding="utf-8")
    with open(OUT / "comparison.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    rows = run()
    write(rows)
    for r in rows:
        print(f"Q{r['#']} [{r['hops']}] RAG {r['rag_facts']} vs GraphRAG {r['graphrag_facts']} -> {r['winner']}"
              f"   ({r['rag_chunks_found']}) | RAG answer by {r['rag_by'][:40]} | GraphRAG answer by {r['graphrag_by'][:40]}")
    print("\nWrote results/comparison.md and results/comparison.csv")
