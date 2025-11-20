from pyvis.network import Network
import networkx as nx
from typing import Dict, List, Tuple
import tempfile

def build_fpg(rules: Dict[int, Tuple[List[str], str]]):
    """Xây dựng đồ thị FPG (Fact-Production Graph)."""
    G = nx.DiGraph()
    for rid, (left, right) in rules.items():
        for fact in left:
            G.add_edge(fact, right, rule=f"r{rid}")
    return G


def build_rpg(rules: Dict[int, Tuple[List[str], str]]):
    """Xây dựng đồ thị RPG (Rule-Production Graph)."""
    G = nx.DiGraph()
    for rid in rules:
        G.add_node(f"r{rid}")

    for rid_i, (left_i, right_i) in rules.items():
        for rid_j, (left_j, right_j) in rules.items():
            if rid_i != rid_j and right_i in left_j:
                G.add_edge(f"r{rid_i}", f"r{rid_j}", fact=right_i)
    return G


def draw_graph(G, highlight_nodes=None, title="Đồ thị"):
    """
    Vẽ đồ thị PyVis chỉ hiển thị tên node (không có tên luật).
    Trả về HTML để nhúng vào Streamlit.
    """
    net = Network(height="650px", width="100%", directed=True)
    net.barnes_hut(gravity=-25000, central_gravity=0.3, spring_length=120, spring_strength=0.05)

    # Thêm node với màu tùy chọn
    for node in G.nodes():
        color = "lightgreen" if highlight_nodes and node in highlight_nodes else "lightblue"
        net.add_node(node, label=node, color=color)

    # Thêm cạnh nhưng không có nhãn hoặc title
    for u, v in G.edges():
        net.add_edge(u, v)

    # Cấu hình giao diện hiển thị
    net.set_options('''
    {
      "nodes": { "shape": "dot", "size": 20, "font": { "size": 16 } },
      "edges": {
        "arrows": { "to": { "enabled": true, "scaleFactor": 0.7 } }
      },
      "physics": { "stabilization": false }
    }
    ''')

    # Xuất HTML tạm để Streamlit hiển thị
    tmp_path = tempfile.NamedTemporaryFile(delete=False, suffix=".html").name
    net.save_graph(tmp_path)
    with open(tmp_path, "r", encoding="utf-8") as f:
        html = f.read()
    return html

