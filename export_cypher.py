"""Export the knowledge graph (including facts inferred by rule R3) as a Neo4j
Cypher script, for teams that want to show the graph in Neo4j Browser.

Run:  python export_cypher.py      -> results/neo4j_import.cypher
Then paste the file into Neo4j Browser (or AuraDB Free) and run it.
"""
from pathlib import Path

from kg import ParkKG

OUT = Path(__file__).parent / "results" / "neo4j_import.cypher"


def q(s):
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'") + "'"


def main():
    kg = ParkKG()
    lines = ["// STARLIGHT KINGDOM knowledge graph", "MATCH (n) DETACH DELETE n;", ""]
    for n, d in kg.G.nodes(data=True):
        labels = d["kind"] if d["cls"] == d["kind"] else f"{d['kind']}:{d['cls']}"
        props = {"id": n, "zh": d["zh"], "en": d["en"]}
        for k in ("isStart", "clicksFromStart", "isDeadEnd", "isOneWay", "hasButton", "url"):
            if d.get(k) is not None:
                props[k] = d[k]
        body = ", ".join(f"{k}: {str(v).lower() if isinstance(v, bool) else v if isinstance(v, int) else q(v)}"
                         for k, v in props.items())
        lines.append(f"CREATE (:{labels} {{{body}}});")
    lines.append("")
    for u, rel, v, inferred in kg.triples():
        t = "".join("_" + c if c.isupper() else c.upper() for c in rel).lstrip("_")
        extra = " {inferred: true}" if inferred else ""
        lines.append(f"MATCH (a {{id:{q(u)}}}), (b {{id:{q(v)}}}) CREATE (a)-[:{t}{extra}]->(b);")
    lines += ["", "// Example queries", "// Farthest room (R1):",
              "// MATCH (s:Room {isStart:true}), (r:Room) MATCH p = shortestPath((s)-[:HOTSPOT_TO*]->(r))",
              "// RETURN r.en, length(p) AS clicks ORDER BY clicks DESC LIMIT 1;",
              "// Rooms that talk about the roller coaster (2 hops):",
              "// MATCH (r:Room)-[:HAS_TAG]->(t:Tag)-[]->(x:Facility {id:'th_coaster'}) RETURN r.en, t.en;"]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({kg.G.number_of_nodes()} nodes, {kg.G.number_of_edges()} relationships)")


if __name__ == "__main__":
    main()
