"""STARLIGHT KINGDOM knowledge graph: loading, ontology rules R1-R4, helpers.

The graph is stored as a NetworkX MultiDiGraph. Every node has a `cls`
(ontology class) and a `kind` (Room / Tag / Thing). Every edge has a `rel`
(relation name from the ontology).
"""
from __future__ import annotations

import json
from pathlib import Path

import networkx as nx

DATA = Path(__file__).parent / "data" / "kg.json"

KIND_OF = {
    "Room": "Room",
    "SingleTag": "Tag", "MultiTag": "Tag", "ImageTag": "Tag",
    "VideoTag": "Tag", "WebTag": "Tag", "PDFTag": "Tag",
    "Facility": "Thing", "Product": "Thing", "TicketPrice": "Thing",
}


class ParkKG:
    def __init__(self, path: Path = DATA):
        self.raw = json.loads(Path(path).read_text(encoding="utf-8"))
        self.onto = self.raw["ontology"]
        self.G = nx.MultiDiGraph()
        self._build()
        self.violations = self.apply_rules()

    # ------------------------------------------------------------------ build
    def _build(self):
        r = self.raw
        for room in r["rooms"]:
            self.G.add_node(room["id"], cls="Room", kind="Room", zh=room["zh"], en=room["en"],
                            isStart=room["isStart"], aliases=room["aliases"])
        for a, b in r["hotspots"]:
            self.G.add_edge(a, b, rel="hotspotTo")
        for t in r["tags"]:
            self.G.add_node(t["id"], cls=t["class"], kind="Tag", zh=t["zh"], en=t["en"],
                            hasButton=t.get("hasButton", False), url=t.get("url"))
            self.G.add_edge(t["room"], t["id"], rel="hasTag")
        for th in r["things"]:
            self.G.add_node(th["id"], cls=th["class"], kind="Thing", zh=th["zh"], en=th["en"],
                            aliases=th["aliases"])
        for tag, rel, thing in r["talks_about"]:
            self.G.add_edge(tag, thing, rel=rel)
        for room, thing in r["depicts"]:
            self.G.add_edge(room, thing, rel="depicts")

    # ------------------------------------------------------------------ rules
    def apply_rules(self) -> list[str]:
        """Run the ontology rules. Adds inferred facts to the graph and
        returns a list of constraint violations (empty when all is well)."""
        nav = self.nav()
        start = self.start()

        # R1 reachability (transitive closure of hotspotTo) -> clicksFromStart
        dist = nx.single_source_shortest_path_length(nav, start)
        for room in self.rooms():
            self.G.nodes[room]["clicksFromStart"] = dist.get(room)  # None = unreachable

        # R2 dead end / one-way start
        for room in self.rooms():
            self.G.nodes[room]["isDeadEnd"] = nav.out_degree(room) == 0
            self.G.nodes[room]["isOneWay"] = nav.in_degree(room) == 0

        # R3 hasTag(r, t) and talksAbout(t, x) -> appearsIn(x, r)
        for u, v, k, d in list(self.G.edges(keys=True, data=True)):
            if d["rel"] == "appearsIn":
                self.G.remove_edge(u, v, k)
        for room in self.rooms():
            for tag in self.tags_in(room):
                for thing, rel in self.things_of(tag):
                    if not self._has_edge(thing, room, "appearsIn"):
                        self.G.add_edge(thing, room, rel="appearsIn", inferred=True)

        # R4 constraints
        problems = []
        for tag in self.nodes_of("Tag"):
            rooms = [u for u, _, d in self.G.in_edges(tag, data=True) if d["rel"] == "hasTag"]
            if len(rooms) != 1:
                problems.append(f"R4: tag {tag} is in {len(rooms)} rooms (must be exactly 1)")
            if self.G.nodes[tag]["cls"] == "SingleTag" and not self.G.nodes[tag]["hasButton"]:
                problems.append(f"R4: SingleTag {tag} has no button")
        for u, v, d in self.G.edges(data=True):  # domain / range check
            spec = self.onto["relations"].get(d["rel"])
            if spec and not (self._is_a(u, spec["domain"]) and self._is_a(v, spec["range"])):
                problems.append(f"R4: {u} -{d['rel']}-> {v} breaks domain/range")
        return problems

    # ---------------------------------------------------------------- helpers
    def _has_edge(self, u, v, rel):
        return any(d["rel"] == rel for d in self.G.get_edge_data(u, v, default={}).values())

    def _is_a(self, node, cls):
        c = self.G.nodes[node]["cls"]
        classes = self.onto["classes"]
        while c is not None:
            if c == cls:
                return True
            c = classes.get(c, {}).get("parent")
        return False

    def nav(self) -> nx.DiGraph:
        """Room-to-room hotspot graph."""
        g = nx.DiGraph()
        g.add_nodes_from(self.rooms())
        g.add_edges_from((u, v) for u, v, d in self.G.edges(data=True) if d["rel"] == "hotspotTo")
        return g

    def nodes_of(self, kind):
        return [n for n, d in self.G.nodes(data=True) if d["kind"] == kind]

    def rooms(self):
        return self.nodes_of("Room")

    def start(self):
        return next(n for n in self.rooms() if self.G.nodes[n]["isStart"])

    def tags_in(self, room):
        return [v for _, v, d in self.G.out_edges(room, data=True) if d["rel"] == "hasTag"]

    def room_of(self, tag):
        return next(u for u, _, d in self.G.in_edges(tag, data=True) if d["rel"] == "hasTag")

    def things_of(self, tag):
        """(thing, sub-relation) pairs a tag talks about."""
        talk = {k for k, v in self.onto["relations"].items() if v.get("parent") == "talksAbout"}
        return [(v, d["rel"]) for _, v, d in self.G.out_edges(tag, data=True) if d["rel"] in talk]

    def hotspots_from(self, room):
        return [v for _, v, d in self.G.out_edges(room, data=True) if d["rel"] == "hotspotTo"]

    def appears_in(self, thing):
        return [v for _, v, d in self.G.out_edges(thing, data=True) if d["rel"] == "appearsIn"]

    def name(self, node, lang="both"):
        d = self.G.nodes[node]
        if lang == "zh":
            return d["zh"]
        if lang == "en":
            return d["en"]
        return f"{d['en']} ({d['zh']})"

    def triples(self, include_inferred=True):
        out = []
        for u, v, d in self.G.edges(data=True):
            if d.get("inferred") and not include_inferred:
                continue
            out.append((u, d["rel"], v, bool(d.get("inferred"))))
        return out


if __name__ == "__main__":
    kg = ParkKG()
    print(f"Nodes: {kg.G.number_of_nodes()}  Edges: {kg.G.number_of_edges()}")
    for kind in ("Room", "Tag", "Thing"):
        print(f"  {kind}: {len(kg.nodes_of(kind))}")
    print("Constraint violations:", kg.violations or "none")
    print("\nclicksFromStart:")
    for r in sorted(kg.rooms(), key=lambda r: kg.G.nodes[r]["clicksFromStart"]):
        n = kg.G.nodes[r]
        print(f"  {kg.name(r):32s} {n['clicksFromStart']}  deadEnd={n['isDeadEnd']} oneWay={n['isOneWay']}")
    print("\nInferred appearsIn (R3):")
    for th in kg.nodes_of("Thing"):
        print(f"  {kg.name(th):32s} -> {', '.join(kg.name(r) for r in kg.appears_in(th))}")
