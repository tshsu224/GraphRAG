"""GraphRAG over the STARLIGHT KINGDOM knowledge graph.

Pipeline (each step is shown in the demo):
  1. Entity linking   - find rooms / things / tag types named in the question
  2. Query planning   - pick a graph query from the question's intent; the
                        ontology decides whether "roller coaster" means the
                        Room or the Facility
  3. Graph retrieval  - run the multi-hop query on the graph (NetworkX);
                        the equivalent Neo4j Cypher is shown for reference
  4. Generation       - the LLM writes the answer from the retrieved facts
                        (template answer when no LLM key is set)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import networkx as nx

import llm
from kg import ParkKG

TAG_TYPES = {"pdf": "PDFTag", "video": "VideoTag", "image": "ImageTag", "web": "WebTag",
             "website": "WebTag", "single": "SingleTag", "multi": "MultiTag"}


@dataclass
class Retrieval:
    question: str
    intent: str
    entities: list = field(default_factory=list)   # (node_id, kind, matched text)
    plan: list = field(default_factory=list)       # human-readable steps
    cypher: str = ""
    facts: list = field(default_factory=list)      # (subject, relation, object) display strings
    nodes: set = field(default_factory=set)        # sub-graph to draw
    edges: list = field(default_factory=list)      # (u, v, rel) to draw
    template_answer: str = ""


class GraphRAG:
    def __init__(self, kg: ParkKG | None = None):
        self.kg = kg or ParkKG()
        self.alias = []  # (alias, node_id, kind)
        for n, d in self.kg.G.nodes(data=True):
            for a in d.get("aliases", []):
                self.alias.append((a.lower(), n, d["kind"]))
        self.alias.sort(key=lambda x: -len(x[0]))  # longest match first

    # ----------------------------------------------------------- 1. linking
    def link(self, question: str):
        q = question.lower()
        taken = [False] * len(q)
        found = []
        for a, node, kind in self.alias:
            is_ascii = a.isascii()
            pattern = r"\b" + re.escape(a) + r"s?\b" if is_ascii else re.escape(a)
            for m in re.finditer(pattern, q):
                if any(taken[m.start():m.end()]):
                    # same span may name a Room and a Thing ("roller coaster"): keep both
                    if any(f[2] == m.group(0) and f[3] == m.start() for f in found):
                        found.append((node, kind, m.group(0), m.start()))
                    continue
                for i in range(m.start(), m.end()):
                    taken[i] = True
                found.append((node, kind, m.group(0), m.start()))
        found.sort(key=lambda f: f[3])
        tag_types = [TAG_TYPES[w] for w in re.findall(r"\b(pdf|video|image|website|web|single|multi)\b", q)
                     if not re.search(r"multiple", q) or w != "multi"]
        return found, tag_types

    # ------------------------------------------------------------ 2. intent
    @staticmethod
    def _has(q, words):
        return any(w in q for w in words)

    def intent(self, q: str, rooms, things, tag_types) -> str:
        q = q.lower()
        if self._has(q, ["farthest", "furthest", "最遠"]):
            return "farthest"
        if self._has(q, ["dead end", "dead-end", "死路", "can't leave", "cannot leave", "go back to the entrance",
                         "return to the entrance", "回不去", "回到入口"]):
            return "dead_end"
        if self._has(q, ["only one room", "just one room", "a single room", "只出現在一個", "只在一個"]):
            return "appears_once"
        if self._has(q, ["several rooms", "multiple rooms", "more than one room", "多個房間", "different rooms"]):
            return "appears_multi"
        if len(rooms) >= 2 and self._has(q, ["get", " go", "route", "way", "reach", "walk", "怎麼", "路線", "到"]):
            return "path"
        if len(rooms) == 1 and self._has(q, ["get to", "go to", "way to", "route to", "reach", "怎麼去", "怎麼到"]):
            return "path"
        if len(rooms) >= 1 and self._has(q, ["how many clicks", "clicks", "幾下", "how far"]):
            return "clicks"
        if tag_types and not things:
            return "tags_by_type"
        if things and self._has(q, ["talk", "mention", "introduc", "about", "where can i", "which room",
                                    "what rooms", "learn", "介紹", "哪些房間", "哪裡", "提到"]):
            return "rooms_about_thing"
        if rooms:
            return "room_info"
        if things:
            return "rooms_about_thing"
        return "overview"

    # --------------------------------------------------------- 3. retrieval
    def retrieve(self, question: str) -> Retrieval:
        kg = self.kg
        found, tag_types = self.link(question)
        rooms = [f[0] for f in found if f[1] == "Room"]
        things = [f[0] for f in found if f[1] == "Thing"]
        intent = self.intent(question, rooms, things, tag_types)
        r = Retrieval(question=question, intent=intent,
                      entities=[(f[0], f[1], f[2]) for f in found])
        r.plan.append("Entity linking: " + (", ".join(f"'{t}' -> {kg.name(n)} [{k}]" for n, k, t, _ in found)
                                             or "no named entity") +
                      (f"; tag types: {', '.join(tag_types)}" if tag_types else ""))
        getattr(self, f"_q_{intent}")(r, rooms, things, tag_types)
        return r

    def _fact(self, r: Retrieval, u, rel, v, inferred=False):
        kg = self.kg
        r.facts.append((kg.name(u), rel + (" (inferred, R3)" if inferred else ""), kg.name(v)))
        r.nodes.update([u, v])
        r.edges.append((u, v, rel))

    def _tag_line(self, tag):
        d = self.kg.G.nodes[tag]
        return f"{d['cls'].replace('Tag', '')} tag '{d['en']}' ({d['zh']})"

    def _q_rooms_about_thing(self, r, rooms, things, tag_types):
        kg = self.kg
        thing = things[0]
        r.plan.append(f"Ontology: 'talk about' maps to talksAbout, whose range is Thing -> use the "
                      f"{kg.G.nodes[thing]['cls']} '{kg.name(thing, 'en')}', not the Room")
        r.plan.append("Graph query (2 hops): Room -hasTag-> Tag -talksAbout-> Thing")
        r.cypher = ("MATCH (r:Room)-[:HAS_TAG]->(t:Tag)-[rel]->(x:Thing {id:'%s'})\n"
                    "RETURN r.en AS room, labels(t) AS tagType, t.en AS tag, type(rel) AS relation;" % thing)
        lines = []
        for room in kg.appears_in(thing):
            via = []
            for tag in kg.tags_in(room):
                for th, rel in kg.things_of(tag):
                    if th == thing:
                        self._fact(r, room, "hasTag", tag)
                        self._fact(r, tag, rel, thing)
                        via.append(self._tag_line(tag))
            self._fact(r, thing, "appearsIn", room, inferred=True)
            lines.append(f"{kg.name(room)} through the {' and the '.join(via)}")
        n = len(lines)
        r.template_answer = (f"{n} room{'s' if n != 1 else ''} talk about the {kg.name(thing)}: "
                             + "; ".join(lines) + ".")

    def _path_facts(self, r, path):
        kg = self.kg
        for a, b in zip(path, path[1:]):
            self._fact(r, a, "hotspotTo", b)
        stops = []
        for room in path:
            tags = kg.tags_in(room)
            for t in tags:
                self._fact(r, room, "hasTag", t)
            stops.append((room, tags))
        return stops

    def _stops_text(self, stops):
        kg = self.kg
        parts = []
        for room, tags in stops:
            if tags:
                parts.append(f"at the {kg.name(room)} you can open the "
                             + " and the ".join(self._tag_line(t) for t in tags))
        empty = [kg.name(room) for room, tags in stops if not tags]
        text = "; ".join(parts)
        if empty:
            text += f". {' and '.join(empty)} {'has' if len(empty) == 1 else 'have'} no tags"
        return text

    def _q_farthest(self, r, rooms, things, tag_types):
        kg = self.kg
        nav, start = kg.nav(), kg.start()
        r.plan.append("Rule R1: clicksFromStart = shortest hotspot path from the start room")
        r.plan.append("Graph query (multi-hop): longest of all shortest paths from the start, then the tags on that path")
        r.cypher = ("MATCH (s:Room {isStart:true}), (r:Room)\n"
                    "MATCH p = shortestPath((s)-[:HOTSPOT_TO*]->(r))\n"
                    "WITH p, r ORDER BY length(p) DESC LIMIT 1\n"
                    "UNWIND nodes(p) AS stop OPTIONAL MATCH (stop)-[:HAS_TAG]->(t:Tag)\n"
                    "RETURN r.en, length(p) AS clicks, stop.en, collect(t.en) AS tags;")
        dist = nx.single_source_shortest_path_length(nav, start)
        far = max(dist, key=dist.get)
        path = nx.shortest_path(nav, start, far)
        stops = self._path_facts(r, path)
        others = [kg.name(x) for x, dd in dist.items() if dd == dist[far] and x != far]
        r.template_answer = (f"The farthest room is {kg.name(far)}, {dist[far]} clicks from the "
                             f"{kg.name(start)}: {' -> '.join(kg.name(p, 'en') for p in path)}. On the way, "
                             + self._stops_text(stops) + "."
                             + (f" {', '.join(others)} are equally far." if others else ""))

    def _q_clicks(self, r, rooms, things, tag_types):
        kg = self.kg
        nav, start, target = kg.nav(), kg.start(), rooms[-1]
        r.plan.append("Rule R1: shortest hotspot path from the start room")
        r.cypher = ("MATCH p = shortestPath((s:Room {isStart:true})-[:HOTSPOT_TO*]->(r:Room {id:'%s'}))\n"
                    "RETURN length(p) AS clicks, [n IN nodes(p) | n.en] AS route;" % target)
        path = nx.shortest_path(nav, start, target)
        self._path_facts(r, path)
        r.template_answer = (f"The {kg.name(target)} is {len(path) - 1} click(s) from the {kg.name(start)}: "
                             f"{' -> '.join(kg.name(p, 'en') for p in path)}.")

    def _q_path(self, r, rooms, things, tag_types):
        kg = self.kg
        nav = kg.nav()
        src, dst = (rooms[0], rooms[-1]) if len(rooms) >= 2 else (kg.start(), rooms[0])
        r.plan.append(f"Graph query (multi-hop): shortest hotspot path {kg.name(src, 'en')} -> {kg.name(dst, 'en')}, "
                      "then the tags in each room on the way")
        r.cypher = ("MATCH p = shortestPath((a:Room {id:'%s'})-[:HOTSPOT_TO*]->(b:Room {id:'%s'}))\n"
                    "UNWIND nodes(p) AS stop OPTIONAL MATCH (stop)-[:HAS_TAG]->(t:Tag)\n"
                    "RETURN length(p) AS clicks, stop.en, collect(t.en) AS tags;" % (src, dst))
        try:
            path = nx.shortest_path(nav, src, dst)
        except nx.NetworkXNoPath:
            r.template_answer = (f"There is no hotspot route from the {kg.name(src)} to the {kg.name(dst)}"
                                 + (" - no room links back to the entrance." if kg.G.nodes[dst]["isStart"] else "."))
            r.nodes.update([src, dst])
            return
        stops = self._path_facts(r, path)
        r.template_answer = (f"From the {kg.name(src)} to the {kg.name(dst)} takes {len(path) - 1} click(s): "
                             f"{' -> '.join(kg.name(p, 'en') for p in path)}. On the way, "
                             + self._stops_text(stops) + ".")

    def _q_dead_end(self, r, rooms, things, tag_types):
        kg = self.kg
        r.plan.append("Rule R2: a Room with no outgoing hotspotTo is a dead end; "
                      "a Room with no incoming hotspotTo can never be returned to")
        r.cypher = ("MATCH (r:Room) RETURN r.en,\n"
                    "  NOT (r)-[:HOTSPOT_TO]->() AS deadEnd,\n"
                    "  NOT ()-[:HOTSPOT_TO]->(r) AS oneWay;")
        nav = kg.nav()
        dead = [x for x in kg.rooms() if kg.G.nodes[x]["isDeadEnd"]]
        one_way = [x for x in kg.rooms() if kg.G.nodes[x]["isOneWay"]]
        for x in one_way:
            for b in nav.successors(x):
                self._fact(r, x, "hotspotTo", b)
        for x in kg.rooms():
            r.nodes.add(x)
        r.template_answer = ((f"Dead ends: {', '.join(kg.name(x) for x in dead)}. " if dead
                              else "There is no dead end: every room has at least one hotspot out. ")
                             + (f"However, no room links back to the {', '.join(kg.name(x) for x in one_way)}, "
                                "so visitors can never return to it." if one_way else ""))

    def _appears(self, r, want_once: bool):
        kg = self.kg
        r.plan.append("Rule R3: hasTag(room, tag) and talksAbout(tag, thing) -> appearsIn(thing, room)")
        r.plan.append("Graph query: count the rooms each Thing appears in")
        r.cypher = ("MATCH (x:Thing)-[:APPEARS_IN]->(r:Room)\n"
                    "WITH x, collect(DISTINCT r.en) AS rooms\n"
                    "WHERE size(rooms) %s 1\nRETURN x.en, rooms;" % ("=" if want_once else ">"))
        hits = []
        for th in kg.nodes_of("Thing"):
            where = kg.appears_in(th)
            if (len(where) == 1) == want_once:
                for room in where:
                    self._fact(r, th, "appearsIn", room, inferred=True)
                hits.append(f"the {kg.name(th)} ({', '.join(kg.name(x, 'en') for x in where)})")
        if want_once:
            if not hits:
                r.template_answer = "No thing appears in just one room."
            elif len(hits) == 1:
                r.template_answer = f"The only thing that appears in just one room is {hits[0]}."
            else:
                r.template_answer = "These things appear in just one room: " + "; ".join(hits) + "."
        else:
            r.template_answer = (f"{len(hits)} things appear in more than one room: " + "; ".join(hits) + "."
                                 if hits else "No thing appears in more than one room.")

    def _q_appears_once(self, r, *a):
        self._appears(r, True)

    def _q_appears_multi(self, r, *a):
        self._appears(r, False)

    def _q_tags_by_type(self, r, rooms, things, tag_types):
        kg = self.kg
        r.plan.append(f"Ontology: {', '.join(tag_types)} are subclasses of Tag")
        r.plan.append("Graph query: Room -hasTag-> Tag of that class -talksAbout-> Thing")
        r.cypher = ("MATCH (r:Room)-[:HAS_TAG]->(t:%s)-[rel]->(x:Thing)\n"
                    "RETURN r.en, t.en, type(rel), x.en;" % tag_types[0])
        lines = []
        for tag in kg.nodes_of("Tag"):
            if kg.G.nodes[tag]["cls"] in tag_types and (not rooms or kg.room_of(tag) in rooms):
                room = kg.room_of(tag)
                self._fact(r, room, "hasTag", tag)
                for th, rel in kg.things_of(tag):
                    self._fact(r, tag, rel, th)
                lines.append(f"{self._tag_line(tag)} in the {kg.name(room, 'en')}")
        r.template_answer = (f"There {'is' if len(lines) == 1 else 'are'} {len(lines)}: " + "; ".join(lines) + "."
                             if lines else "There is no such tag.")

    def _q_room_info(self, r, rooms, things, tag_types):
        kg = self.kg
        room = rooms[0]
        r.plan.append("Graph query (1-2 hops): the room's tags, what they talk about, and its hotspots")
        r.cypher = ("MATCH (r:Room {id:'%s'})\n"
                    "OPTIONAL MATCH (r)-[:HAS_TAG]->(t:Tag)-[rel]->(x:Thing)\n"
                    "OPTIONAL MATCH (r)-[:HOTSPOT_TO]->(n:Room)\n"
                    "RETURN t.en, type(rel), x.en, collect(DISTINCT n.en);" % room)
        tags = kg.tags_in(room)
        for t in tags:
            self._fact(r, room, "hasTag", t)
            for th, rel in kg.things_of(t):
                self._fact(r, t, rel, th)
        outs = kg.hotspots_from(room)
        for b in outs:
            self._fact(r, room, "hotspotTo", b)
        d = kg.G.nodes[room]
        r.template_answer = (f"The {kg.name(room)} is {d['clicksFromStart']} click(s) from the entrance. "
                             + (f"It has {len(tags)} tag(s): " + "; ".join(self._tag_line(t) for t in tags) + ". "
                                if tags else "It has no tags. ")
                             + f"Its hotspots lead to {', '.join(kg.name(b, 'en') for b in outs)}.")

    def _q_overview(self, r, rooms, things, tag_types):
        kg = self.kg
        r.plan.append("No entity found: retrieve the tour's room graph as context")
        r.cypher = "MATCH (a:Room)-[:HOTSPOT_TO]->(b:Room) RETURN a.en, collect(b.en);"
        for u, v, d in kg.G.edges(data=True):
            if d["rel"] == "hotspotTo":
                self._fact(r, u, "hotspotTo", v)
        r.template_answer = (f"STARLIGHT KINGDOM has {len(kg.rooms())} rooms, {len(kg.nodes_of('Tag'))} tags and "
                             f"{len(kg.nodes_of('Thing'))} things. Try asking about a room, a ride, or a tag type.")

    # -------------------------------------------------------- 4. generation
    def ask(self, question: str) -> dict:
        r = self.retrieve(question)
        context = "\n".join(f"{s} --{p}--> {o}" for s, p, o in r.facts)
        context += f"\n\nGraph query result: {r.template_answer}"
        answer = llm.generate(question, context)
        return {"answer": answer or r.template_answer, "used_llm": answer is not None,
                "llm_error": llm.last_error, "retrieval": r, "context": context}


if __name__ == "__main__":
    import sys
    rag = GraphRAG()
    q = " ".join(sys.argv[1:]) or "Which rooms talk about the roller coaster, and through which tags?"
    out = rag.ask(q)
    r = out["retrieval"]
    print("Q:", q, "\nIntent:", r.intent)
    for step in r.plan:
        print(" -", step)
    print("Cypher:\n" + r.cypher)
    print("Facts:")
    for f in r.facts:
        print("   ", " | ".join(f))
    print("\nA:", out["answer"], "(LLM)" if out["used_llm"] else "(template)")
