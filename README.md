# STARLIGHT KINGDOM GraphRAG

A small, working GraphRAG system for our iStaging virtual amusement park
**STARLIGHT KINGDOM** (NTUST DMKD final project). It answers multi-hop visitor
questions from an ontology-based knowledge graph of the tour, and compares the
answers with a traditional (vector-search) RAG on the same content.

## What is inside

| File | What it does |
| --- | --- |
| `data/kg.json` | Ontology (classes, relations with domain/range) and the tour data: 6 rooms, 11 hotspots, 7 tags, 4 things |
| `data/tour_corpus.md` | The same tour content as text chunks, for the traditional RAG |
| `kg.py` | Builds the graph and runs the rules R1-R4 |
| `graphrag.py` | GraphRAG: entity linking -> query planning -> graph retrieval -> answer |
| `vector_rag.py` | Traditional RAG: TF-IDF vectors + cosine similarity, top-3 chunks -> answer |
| `llm.py` | Optional Gemini call that writes the final answer from the retrieved context |
| `compare.py` | Runs the same 5 questions on both systems -> `results/comparison.md` / `.csv` |
| `graph_ml.py` | Betweenness centrality, click distance, communities, what-if test -> `results/graph_ml.md`, `results/centrality.png` |
| `export_cypher.py` | Exports the graph to `results/neo4j_import.cypher` for Neo4j Browser |
| `app.py` | Streamlit demo page (use this for the live demo and the video) |
| `viz.py` | Drawing of the graph and the retrieved sub-graph |

## Setup

Python 3.10 or newer.

```bash
pip install -r requirements.txt
```

### Optional: LLM answers (Gemini)

Without a key everything still runs: GraphRAG shows its answer built from the
graph query, and the RAG shows the text it retrieved. With a key, both systems
let the LLM write the final answer from what they retrieved, which is the
fairest comparison.

```powershell
# Windows PowerShell
$env:GEMINI_API_KEY = "your-key"
# optional: $env:GEMINI_MODEL = "gemini-2.5-flash"
```

```bash
# macOS / Linux
export GEMINI_API_KEY="your-key"
```

Get a free key at Google AI Studio. If the call fails (quota, wrong model name,
no network) the app shows the graph answer and the error, so a live demo never stalls.

## Run

```bash
streamlit run app.py          # demo page in the browser
python graphrag.py "How do I get from Starlight Bay to the Castle Gift Shop?"
python vector_rag.py "How do I get from Starlight Bay to the Castle Gift Shop?"
python compare.py             # 5-question comparison table
python graph_ml.py            # graph analysis + figure
python export_cypher.py       # Neo4j script
python kg.py                  # rule results and constraint check
```

## Ontology

Classes (is-a): `Room`; `Tag` with subclasses `SingleTag`, `MultiTag`, `ImageTag`,
`VideoTag`, `WebTag`, `PDFTag`; `Thing` with subclasses `Facility`, `Product`,
`TicketPrice` (aligned with schema.org TouristAttraction, Product, PriceSpecification).

| Relation | Domain -> Range |
| --- | --- |
| hotspotTo | Room -> Room (directed) |
| hasTag | Room -> Tag (each tag in exactly one room) |
| talksAbout | Tag -> Thing, with sub-relations showsPrice, introduces, regulates, showsRide, describes, lists |
| depicts | Room -> Facility (proposed) |
| appearsIn | Thing -> Room (inferred by R3) |

Rules:

- **R1** reachability: `clicksFromStart` = shortest hotspot path from the entrance
- **R2** no hotspot out = dead end; no hotspot in = can never be returned to
- **R3** `hasTag(r, t)` and `talksAbout(t, x)` -> `appearsIn(x, r)` (new facts, never typed by hand)
- **R4** constraints: one room per tag, Single tags need a button, every edge respects domain/range

## How GraphRAG answers

1. **Entity linking**: names in the question (English or Chinese) are matched to rooms, things and tag types.
2. **Query planning**: the question's intent picks a graph query. The ontology resolves
   ambiguity: "talk about the roller coaster" uses `talksAbout`, whose range is `Thing`, so it
   means the Facility, while "go to the roller coaster" means the Room.
3. **Graph retrieval**: the multi-hop query runs on the graph (NetworkX). The page also shows
   the equivalent Neo4j Cypher.
4. **Generation**: the LLM writes the answer from the retrieved facts only.

## Comparison method

Both systems get the same tour content (the team document's room and tag tables).
The document's own answers (click counts, Part 3) are left out of the RAG text,
otherwise it would copy the answers instead of finding them. Each question lists
the facts a correct answer must contain; `compare.py` counts them in each answer
and also reports which needed chunks the RAG's top-3 search found. The count is
a rough automatic check: read the answers as well.

## Limits

- The graph is small (17 nodes), so centrality and communities describe this tour only.
- Entity linking and intent detection are rule-based (keywords and aliases); questions far
  from the supported types fall back to a general answer.
- TF-IDF is a simple vector model; a neural embedding model would retrieve better, but would
  still not compute paths or counts.
