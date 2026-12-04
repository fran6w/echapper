"""
Draws the search space of a PuzzleSolver with networkx + Graphviz.

The solver's `graph` dict maps  position -> (parent position, move)  : it is the BFS tree of
everything that was discovered, one parent per position. Each position becomes a dot and each
tree edge carries the move that leads from the parent position to the child position.
"""
from pathlib import Path

import networkx as nx
from pygraphviz import AGraph

START, FINAL, PATH, OTHER = "#2e7d32", "#d62828", "#d62828", "#7a7a7a"


def build_graph(graph: dict[str, tuple[str, str]], final: str | None = None) -> nx.DiGraph:
    """
    graph: solver.graph, in discovery order (the start position first, its parent is "")
    final: position that ended the search (solver.final_board), None if there is no solution
    Nodes are integers 0..n-1 in discovery order; the FEN-like string is kept as `fen`.
    """
    ids = {position: i for i, position in enumerate(graph)}
    parent_id: dict[int, int] = {}
    G = nx.DiGraph()
    for position, (parent, move) in graph.items():
        i = ids[position]
        if parent:
            parent_id[i] = ids[parent]
            G.add_edge(parent_id[i], i, move=move, on_path=False)
        G.add_node(i, fen=position, role="other",
                   depth=G.nodes[parent_id[i]]["depth"] + 1 if parent else 0)

    G.nodes[0]["role"] = "start"
    if final is not None:                                   # walk back from the final position
        i = ids[final]
        if i != 0:
            G.nodes[i]["role"] = "final"
        while i in parent_id:
            G.edges[parent_id[i], i]["on_path"] = True
            i = parent_id[i]
            if i != 0:
                G.nodes[i]["role"] = "path"
    return G


def to_agraph(G: nx.DiGraph, labels: str = "auto", layout_attrs: dict | None = None) -> AGraph:
    """
    labels: "all" labels every edge with its move, "path" only the solution path,
            "auto" = "all" up to 60 edges, otherwise "path" (more than that is unreadable)
    """
    if labels == "auto":
        labels = "all" if G.number_of_edges() <= 60 else "path"

    H = nx.DiGraph()
    H.graph["graph"] = {"bgcolor": "white", "ranksep": 0.5, "nodesep": 0.15, **(layout_attrs or {})}
    H.graph["node"] = {"shape": "point", "width": 0.07, "color": OTHER}
    H.graph["edge"] = {"color": "#bbbbbb", "arrowsize": 0.4, "fontsize": 9, "fontname": "Helvetica", "fontcolor": "#444444"}

    for i, data in G.nodes(data=True):
        attrs = {"tooltip": data["fen"]}                      # hover in the SVG shows the position
        if data["role"] == "start":
            attrs.update(width=0.2, color=START)
        elif data["role"] == "final":
            attrs.update(width=0.2, color=FINAL)
        elif data["role"] == "path":
            attrs.update(width=0.11, color=PATH)
        H.add_node(i, **attrs)

    for u, v, data in G.edges(data=True):
        attrs = {"tooltip": data["move"]}
        if data["on_path"]:
            attrs.update(color=PATH, penwidth=2.2)
        if labels == "all" or (labels == "path" and data["on_path"]):
            attrs["label"] = data["move"]
        H.add_edge(u, v, **attrs)

    return nx.nx_agraph.to_agraph(H)     # H = the styled networkx graph


def draw(graph, final=None, path="search_graph.svg", prog="dot", labels="auto", layout_attrs=None) -> int:
    """
    Writes the picture and returns the number of positions drawn. The format follows the extension.
    prog: Graphviz layout engine
          "dot"   : levels = depth (best for a few hundred nodes)
          "twopi" : radial, the start position in the centre and one ring per depth
          "fdp"  : force directed, for thousands of nodes
    """
    G = build_graph(graph, final)
    attrs = dict(layout_attrs or {})
    if prog == "twopi":
        attrs.setdefault("root", 0)
        attrs.setdefault("ranksep", 1.2)
    to_agraph(G, labels, attrs).draw(path, prog=prog, format=Path(path).suffix.lstrip(".").lower())
    return G.number_of_nodes()
