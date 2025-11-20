from typing import Dict, List, Tuple, Set, Optional
import fpg_rpg

def forward_chaining_minmax(
    rules: Dict[int, Tuple[List[str], str]],
    facts: Set[str],
    mode: str = "min",  # "min" hoặc "max"
    goal: Optional[str] = None,
):
    """Suy diễn tiến chọn luật theo chỉ số min hoặc max."""
    known_facts = set(facts)
    trace = []
    used_rules = set()
    success = False

    while True:
        # tìm các luật có thể áp dụng
        applicable = [
            rid for rid, (left, right) in rules.items()
            if rid not in used_rules and all(p in known_facts for p in left)
        ]
        if not applicable:
            break

        # chọn luật theo chỉ số
        rid = min(applicable) if mode == "min" else max(applicable)
        left, right = rules[rid]
        trace.append(f"Áp dụng luật r{rid}: {' ∧ '.join(left)} → {right}")
        used_rules.add(rid)

        if right not in known_facts:
            known_facts.add(right)
            trace.append(f"Thêm {right} vào GT")
        else:
            trace.append(f"{right} đã có trong GT")

        if goal and right == goal:
            success = True
            trace.append(f"Đạt kết luận {goal}")
            break

    return known_facts, trace, success, used_rules

def forward_chaining_thoa(
    rules: Dict[int, Tuple[List[str], str]],
    facts: Set[str],
    structure: str = "queue",  # "stack" hoặc "queue"
    goal: Optional[str] = None,
):
    """Suy diễn tiến dùng tập THOA (stack hoặc queue)."""
    known_facts = set(facts)
    trace = []
    thoa = list(facts)
    used_rules = set()
    success = False

    while thoa:
        current = thoa.pop(0) if structure == "queue" else thoa.pop()
        trace.append(f"Xét sự kiện: {current}")

        for rid, (left, right) in rules.items():
            if rid in used_rules:
                continue
            if all(p in known_facts for p in left):
                trace.append(f"Áp dụng luật r{rid}: {' ∧ '.join(left)} → {right}")
                used_rules.add(rid)
                if right not in known_facts:
                    known_facts.add(right)
                    thoa.append(right)
                    trace.append(f"Thêm {right} vào GT")
                    if goal and right == goal:
                        success = True
                        trace.append(f"Đạt kết luận {goal}")
                        return known_facts, trace, success,used_rules
    return known_facts, trace, success,used_rules

def shortest_path_distance(G, start, goal):
    """
    Tính khoảng cách ngắn nhất từ node start đến node goal
    trên đồ thị có hướng không trọng số (networkx.DiGraph).
    Nếu không có đường đi → trả về vô cùng.
    """
    from collections import deque

    # Trường hợp không có mục tiêu
    if goal is None:
        return 0

    # Nếu start == goal
    if start == goal:
        return 0

    # Nếu node không có trong đồ thị
    if start not in G:
        return float("inf")

    visited = set([start])
    queue = deque([(start, 0)])  # node, distance

    while queue:
        node, dist = queue.popleft()

        # Duyệt các node kề theo hướng đi ra
        for nxt in G.successors(node):
            if nxt == goal:
                return dist + 1
            if nxt not in visited:
                visited.add(nxt)
                queue.append((nxt, dist + 1))

    return float("inf")


def forward_chaining_graph(
    rules: Dict[int, Tuple[List[str], str]],
    facts: Set[str],
    graph_type: str = "FPG",
    goal: Optional[str] = None,
):
    """Suy diễn tiến dựa theo đồ thị FPG hoặc RPG."""
    trace = []
    success = False
    known_facts = set(facts)
    used_rules = set()

    G = fpg_rpg.build_fpg(rules) if graph_type == "FPG" else fpg_rpg.build_rpg(rules)
    trace.append(f"Duyệt theo đồ thị {graph_type}")

    # Duyệt dần theo đồ thị
    if graph_type == "FPG":
        while True:
            # 1. Tìm tập luật thỏa (THOA)
            thoa = []
            for rid, (left, right) in rules.items():
                if rid in used_rules:
                    continue
                if all(p in known_facts for p in left) and right not in known_facts:
                    thoa.append((rid, left, right))

            if not thoa:
                break  # không còn luật nào áp dụng được

            # 3. Tính heuristic h(r)
            scored = []
            for rid, left, right in thoa:
                h = shortest_path_distance(G, right, goal)
                scored.append((h, rid, left, right))

            if len(scored) > 1:
                trace.append("Có nhiều luật thỏa → tính hàm lượng giá h(r):")
                for h, rid, left, right in scored:
                    trace.append(f"r{rid}: left={left}, h={h}")
            else:
                only = scored[0]
                trace.append(f"Chỉ có 1 luật r{only[1]} → chọn ngay.")

            # 4. Chọn luật có h nhỏ nhất
            scored.sort(key=lambda x: (x[0], x[1]))
            h, rid, left, right = scored[0]

            if len(scored) > 1:
                trace.append(f"→ Chọn luật r{rid} với h={h}")

            # 4. Áp dụng luật đó
            used_rules.add(rid)
            known_facts.add(right)

            trace.append(f"Áp dụng r{rid}: {' ∧ '.join(left)} → {right}")

            # 5. Kiểm tra đạt KL
            if goal and right == goal:
                trace.append(f"Đạt kết luận {goal}")
                return known_facts, trace, True, used_rules

        return known_facts, trace, False, used_rules
    else:
        # Tập luật kết luận
        r_goal_list = [rid for rid, (left, right) in rules.items() if right == goal]

        if len(r_goal_list) > 1:
            r_goal = max(r_goal_list)
        elif len(r_goal_list) == 1:
            r_goal = r_goal_list[0]
        else:
            return known_facts, trace, False, used_rules

        r_goal_node = f"r{r_goal}"

        while True:

            # 1. Tìm luật thỏa
            thoa = []
            for rid, (left, right) in rules.items():
                if rid in used_rules:
                    continue
                if all(p in known_facts for p in left) and right not in known_facts:
                    thoa.append((rid, left, right))

            if not thoa:
                break

            # 2. Tính heuristic h(r)
            scored = []
            for rid, left, right in thoa:
                h = shortest_path_distance(G, f"r{rid}", r_goal_node)
                scored.append((h, rid, left, right))

            # Hiển thị trace
            if len(scored) == 1:
                h, rid, left, right = scored[0]
                trace.append(f"Chỉ có 1 luật r{rid} → chọn ngay.")
            else:
                trace.append("Có nhiều luật thỏa → tính hàm lượng giá h(r):")
                for h, rid, left, right in scored:
                    trace.append(f"r{rid}: left={left}, h={h}")

            # 3. Chọn luật: h min, rid min
            scored.sort(key=lambda x: (x[0], x[1]))
            h, rid, left, right = scored[0]

            if len(scored) > 1:
                trace.append(f"→ Chọn luật r{rid} với h={h}")

            # 4. Áp dụng r
            used_rules.add(rid)
            known_facts.add(right)
            trace.append(f"Áp dụng r{rid}: {' ∧ '.join(left)} → {right}")

            # 5. Kiểm tra đạt KL
            if right == goal:
                trace.append(f"Đạt kết luận {goal}")
                return known_facts, trace, True, used_rules
    return known_facts, trace, success, used_rules
