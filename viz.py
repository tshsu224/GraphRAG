"""Drawing helpers: the knowledge graph in three layers (rooms, tags, things),
with a retrieved sub-graph highlighted. Same colours as the team's figure:
rooms blue, tags pink, things grey."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC",
                                   "Heiti TC", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

COLOR = {"Room": ("#dbe8f8", "#2f6fd0"), "Tag": ("#f9e0e8", "#c84a7a"), "Thing": ("#ececec", "#9a9a9a")}
ROOM_ORDER = ["entrance", "hall", "giftshop", "coaster_room", "ferris_room", "bay"]
THING_ORDER = ["th_ticket", "th_products", "th_coaster", "th_ferris"]


def layout(kg):
    pos = {}
    for i, r in enumerate(ROOM_ORDER):
        pos[r] = (i * 2.0, 2.0)
    for r in ROOM_ORDER:
        tags = kg.tags_in(r)
        x0 = pos[r][0] - 0.45 * (len(tags) - 1)
        for j, t in enumerate(tags):
            pos[t] = (x0 + 0.9 * j, 0.9)
    for i, th in enumerate(THING_ORDER):
        pos[th] = (0.6 + i * 2.6, -0.2)
    return pos


def label(kg, n):
    d = kg.G.nodes[n]
    if d["kind"] == "Tag":
        return d["cls"].replace("Tag", "")
    return d["zh"].split("（")[0]


def draw(kg, highlight_nodes=None, highlight_edges=None, title=None, show_inferred=False, figsize=(11, 4.6)):
    hn = set(highlight_nodes or [])
    he = {(u, v) for u, v, *_ in (highlight_edges or [])}
    focus = bool(hn)
    pos = layout(kg)
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_axis_off()

    for u, v, d in kg.G.edges(data=True):
        rel = d["rel"]
        if rel == "depicts" or (rel == "appearsIn" and not (show_inferred or (u, v) in he)):
            continue
        on = (u, v) in he
        alpha = 1.0 if (on or not focus) else 0.12
        if rel == "hotspotTo":
            color, rad = "#2f6fd0", 0.25
        elif rel == "hasTag":
            color, rad = "#c84a7a", 0.0
        elif rel == "appearsIn":
            color, rad = "#e08a00", -0.3
        else:
            color, rad = "#9a9a9a", 0.0
        ax.add_patch(FancyArrowPatch(pos[u], pos[v], arrowstyle="-|>", mutation_scale=11,
                                     color=color, lw=2.2 if on else 1.1, alpha=alpha,
                                     linestyle="--" if rel == "appearsIn" else "-",
                                     connectionstyle=f"arc3,rad={rad}", shrinkA=16, shrinkB=16))

    for n, (x, y) in pos.items():
        kind = kg.G.nodes[n]["kind"]
        fill, edge = COLOR[kind]
        on = n in hn
        alpha = 1.0 if (on or not focus) else 0.25
        ax.text(x, y, label(kg, n), ha="center", va="center", fontsize=10 if kind != "Tag" else 9,
                alpha=alpha, fontweight="bold" if on else "normal",
                bbox=dict(boxstyle="round,pad=0.45", fc=fill, ec=edge, lw=2.4 if on else 1.2, alpha=alpha))

    ax.set_xlim(-0.9, 10.9)
    ax.set_ylim(-0.7, 2.6)
    if title:
        ax.set_title(title, fontsize=12, loc="left")
    fig.tight_layout()
    return fig
