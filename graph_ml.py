"""Graph analysis on the tour: betweenness centrality, degrees, click distance,
community detection, and a what-if test of the improvement suggested in the
team document (add hotspots hall -> entrance and hall -> Starlight Bay).

Run:  python graph_ml.py      (writes results/graph_ml.md and results/centrality.png)
"""
from __future__ import annotations

from pathlib import Path

import networkx as nx

from kg import ParkKG

OUT = Path(__file__).parent / "results"


def room_metrics(kg: ParkKG, nav: nx.DiGraph):
    start = kg.start()
    dist = nx.single_source_shortest_path_length(nav, start)
    bc = nx.betweenness_centrality(nav, normalized=True)
    rows = []
    for r in nav.nodes:
        rows.append({"room": kg.name(r), "id": r, "clicks": dist.get(r), "betweenness": round(bc[r], 3),
                     "in": nav.in_degree(r), "out": nav.out_degree(r)})
    rows.sort(key=lambda x: -x["betweenness"])
    return rows, dist


def draw_centrality(kg: ParkKG, nav: nx.DiGraph, rows, path: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import viz  # noqa: F401  (sets CJK fonts)

    bc = {x["id"]: x["betweenness"] for x in rows}
    pos = {"entrance": (0, 0), "hall": (1.6, 0), "giftshop": (1.6, -1.2), "coaster_room": (3.2, 0.7),
           "ferris_room": (3.2, -0.7), "bay": (4.8, -0.7)}
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.set_axis_off()
    nodes = list(nav.nodes)
    sizes = [2600 + 6000 * bc[n] for n in nodes]
    nx.draw_networkx_edges(nav, pos, ax=ax, nodelist=nodes, node_size=sizes, edge_color="#7d8ba0",
                           arrows=True, arrowsize=16, width=1.3, connectionstyle="arc3,rad=0.12")
    colors = [bc[n] for n in nodes]
    nx.draw_networkx_nodes(nav, pos, ax=ax, nodelist=nodes, node_size=sizes, node_color=colors, cmap="Blues",
                           vmin=-0.15, vmax=0.6, edgecolors="#2f6fd0")
    for n, (x, y) in pos.items():
        ink = "white" if bc[n] > 0.25 else "#1b2a3d"
        ax.text(x, y + 0.07, kg.G.nodes[n]["zh"].split("（")[0], ha="center", va="center", fontsize=10,
                color=ink, fontweight="bold")
        ax.text(x, y - 0.16, f"{bc[n]:.2f}", ha="center", va="center", fontsize=9, color=ink)
    ax.set_title("Betweenness centrality of rooms (bigger, darker = more paths pass through)", loc="left", fontsize=11)
    ax.set_xlim(-0.6, 5.4)
    ax.set_ylim(-1.7, 1.2)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def run(write=True):
    kg = ParkKG()
    nav = kg.nav()
    rows, dist = room_metrics(kg, nav)

    # what happens if Ferris wheel disappeared?
    cut = nav.copy()
    cut.remove_node("ferris_room")
    lost = [kg.name(r) for r in cut.nodes if r not in nx.descendants(cut, kg.start()) | {kg.start()}]

    # what-if: the team's improvement
    better = nav.copy()
    better.add_edges_from([("hall", "entrance"), ("hall", "bay")])
    rows2, dist2 = room_metrics(kg, better)

    # communities on the whole KG (undirected), Louvain
    und = nx.Graph()
    und.add_edges_from((u, v) for u, v, d in kg.G.edges(data=True) if d["rel"] != "appearsIn")
    comms = nx.community.louvain_communities(und, seed=42)

    lines = ["# Graph analysis: STARLIGHT KINGDOM", "",
             "## Rooms (hotspot graph, 6 rooms, %d hotspots)" % nav.number_of_edges(), "",
             "| Room | Clicks from entrance | Betweenness | Hotspots in | Hotspots out |",
             "| --- | --- | --- | --- | --- |"]
    for x in rows:
        lines.append(f"| {x['room']} | {x['clicks']} | {x['betweenness']:.2f} | {x['in']} | {x['out']} |")
    far = max(dist, key=dist.get)
    lines += ["", "## Findings", "",
              f"- Only two rooms are bridges: {rows[0]['room']} ({rows[0]['betweenness']:.2f}) and "
              f"{rows[1]['room']} ({rows[1]['betweenness']:.2f}); every other room scores 0.",
              f"- Without the Ferris Wheel area, these rooms can no longer be reached: {', '.join(lost) or 'none'}.",
              f"- The entrance has 0 incoming hotspots: once visitors leave it they cannot return.",
              f"- Farthest room: {kg.name(far)}, {dist[far]} clicks.",
              "", "## What-if: the team's improvement (add hall -> entrance, hall -> Starlight Bay)", "",
              f"- Farthest distance drops from {max(dist.values())} to {max(dist2.values())} clicks.",
              f"- Entrance incoming hotspots: {nav.in_degree('entrance')} -> {better.in_degree('entrance')}.",
              f"- Betweenness after the change: " + ", ".join(f"{x['room']} {x['betweenness']:.2f}" for x in rows2[:3]) + ".",
              "", "## Communities on the full knowledge graph (Louvain, seed 42)", ""]
    for i, c in enumerate(sorted(comms, key=lambda c: -len(c)), 1):
        lines.append(f"- Group {i}: " + ", ".join(f"{kg.name(n, 'zh')} [{kg.G.nodes[n]['cls']}]" for n in sorted(c)))
    text = "\n".join(lines) + "\n"
    if write:
        OUT.mkdir(exist_ok=True)
        (OUT / "graph_ml.md").write_text(text, encoding="utf-8")
        draw_centrality(kg, nav, rows, OUT / "centrality.png")
    return rows, text


if __name__ == "__main__":
    _, text = run()
    print(text)
    print("Wrote results/graph_ml.md and results/centrality.png")
