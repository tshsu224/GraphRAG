"""STARLIGHT KINGDOM GraphRAG demo page.

Run:  streamlit run app.py
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

import graph_ml
import llm
import viz
from compare import QUESTIONS
from graphrag import GraphRAG
from kg import ParkKG
from vector_rag import VectorRAG

st.set_page_config(page_title="STARLIGHT KINGDOM GraphRAG", layout="wide")


@st.cache_resource
def load():
    kg = ParkKG()
    return kg, GraphRAG(kg), VectorRAG(k=3)


kg, grag, vrag = load()

st.title("STARLIGHT KINGDOM: GraphRAG demo")
st.caption("Ask the virtual park. GraphRAG answers from the knowledge graph; the traditional RAG answers "
           "from text chunks of the same tour content.")

with st.sidebar:
    st.subheader("Answer generation")
    if llm.available():
        st.success(f"LLM on: {llm.model_name()}")
    else:
        st.info("No GEMINI_API_KEY set: GraphRAG shows its template answer, RAG shows the retrieved text.")
    show_rag = st.toggle("Compare with traditional RAG", value=True)
    st.subheader("Example questions")
    for i, item in enumerate(QUESTIONS, 1):
        if st.button(f"Q{i}. {item['q']}", width="stretch"):
            st.session_state["q"] = item["q"]

tab_ask, tab_ml, tab_kg = st.tabs(["Ask", "Graph analysis", "Knowledge graph & rules"])

with tab_ask:
    question = st.text_input("Your question", key="q",
                             placeholder="Which rooms talk about the roller coaster, and through which tags?")
    if question:
        cols = st.columns(2) if show_rag else [st.container()]
        with cols[0]:
            st.subheader("GraphRAG")
            out = grag.ask(question)
            r = out["retrieval"]
            st.markdown(f"**Answer** {'(LLM)' if out['used_llm'] else '(from graph query)'}")
            st.success(out["answer"])
            if out["llm_error"]:
                st.warning("LLM call failed, showing the graph answer instead: " + out["llm_error"])
            st.markdown("**How it was found**")
            for i, step in enumerate(r.plan, 1):
                st.markdown(f"{i}. {step}")
            with st.expander("Equivalent Neo4j Cypher query"):
                st.code(r.cypher, language="cypher")
            st.markdown(f"**Retrieved facts** ({len(r.facts)})")
            st.dataframe(pd.DataFrame(r.facts, columns=["subject", "relation", "object"]),
                         hide_index=True, width="stretch")
            st.pyplot(viz.draw(kg, r.nodes, r.edges, title="Retrieved sub-graph", figsize=(10, 4.2)))
        if show_rag:
            with cols[1]:
                st.subheader("Traditional RAG")
                vo = vrag.ask(question)
                st.markdown(f"**Answer** {'(LLM)' if vo['used_llm'] else '(retrieved text, no LLM)'}")
                st.info(vo["answer"])
                st.markdown("**Top-3 retrieved chunks** (TF-IDF cosine similarity)")
                for h in vo["hits"]:
                    st.markdown(f"- `{h['id']}` score {h['score']:.3f}: {h['text'].splitlines()[0]}")

with tab_ml:
    rows, text = graph_ml.run(write=False)
    st.subheader("Betweenness centrality of rooms")
    st.dataframe(pd.DataFrame(rows).drop(columns=["id"]), hide_index=True, width="stretch")
    st.markdown(text.split("## Findings", 1)[1].split("## Communities")[0])

with tab_kg:
    st.subheader("Full knowledge graph")
    st.caption("Blue = rooms, pink = tags, grey = things. Orange dashed = appearsIn, inferred by rule R3.")
    st.pyplot(viz.draw(kg, show_inferred=True, figsize=(11, 4.6)))
    st.subheader("Rules")
    st.markdown(
        "- **R1** reachability: clicksFromStart = shortest hotspot path from the entrance\n"
        "- **R2** a room with no hotspot out is a dead end; a room with no hotspot in can never be returned to\n"
        "- **R3** hasTag(room, tag) and talksAbout(tag, thing) -> appearsIn(thing, room)\n"
        "- **R4** every tag is in exactly one room; Single tags need a button; every relation respects its domain/range")
    st.markdown("**Constraint check (R4):** " + ("all passed" if not kg.violations else "; ".join(kg.violations)))
    rooms = [{"room": kg.name(x), "clicksFromStart": kg.G.nodes[x]["clicksFromStart"],
              "dead end": kg.G.nodes[x]["isDeadEnd"], "can't return": kg.G.nodes[x]["isOneWay"]}
             for x in kg.rooms()]
    st.dataframe(pd.DataFrame(rooms), hide_index=True, width="stretch")
