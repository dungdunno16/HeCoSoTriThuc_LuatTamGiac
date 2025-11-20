from typing import Dict, List, Tuple, Set, Optional, Iterable
import fpg_rpg
from collections import deque

def get_rule_list(rules, ev, mode="min"):
    """
    Lấy danh sách luật có vế phải = ev
    mode = "min" thì sắp xếp tăng, "max" thì sắp xếp giảm
    """
    lst = [rid for rid, (left, right) in rules.items() if right == ev]
    return sorted(lst) if mode == "min" else sorted(lst, reverse=True)


def prove(ev, rules, proved, trace, mode="min", rule_chain=None):
    """
    Đệ quy chứng minh ev dựa trên luật và tập giả thiết
    """
    if rule_chain is None:
        rule_chain = []

    trace.append(f"Xét kết luận: {ev}")

    if ev in proved:
        trace.append(f"{ev} đã được chứng minh (hoặc là giả thiết).")
        return True

    rule_list = get_rule_list(rules, ev, mode)
    if not rule_list:
        trace.append(f"Không có luật nào có vế phải là {ev}.")
        return False

    for rid in rule_list:
        left, right = rules[rid]
        trace.append(f"Thử luật r{rid}: {' ∧ '.join(left)} → {right}")

        ok = True
        for cond in left:
            if cond not in proved:
                trace.append(f"Cần chứng minh {cond}")
                if not prove(cond, rules, proved, trace, mode, rule_chain):
                    ok = False
                    trace.append(f"Thất bại khi chứng minh {cond} → r{rid} thất bại")
                    break

        if ok:
            proved.add(ev)
            rule_chain.append(rid)
            trace.append(f"{ev} được chứng minh nhờ r{rid}.")
            return True

    trace.append(f"Tất cả luật cho {ev} đều thất bại.")
    return False


def backward_chaining_minmax(rules, facts, goal, mode="min"):
    trace = []
    proved = set(facts)
    rule_chain = []

    # Bắt đầu chứng minh
    success = prove(goal, rules, proved, trace, mode, rule_chain)

    # tạo chuỗi vết luật
    if success:
        rule_chain_str = " <- ".join(f"r{rid}" for rid in reversed(rule_chain))
        trace.append(f"Vết suy diễn luật: {rule_chain_str}")
    else:
        trace.append("Không có vết suy diễn luật.")

    return proved, trace, success



def shortest_path_distance(G, start, goals: Iterable[str]):
    if goals is None:
        return 0

    goals_set = set(goals)
    # start trùng goal
    if start in goals_set:
        return 0

    # start không có trong đồ thị
    if start not in G:
        return float("inf")

    visited = set([start])
    q = deque([(start, 0)])

    while q:
        node, dist = q.popleft()
        # chọn hướng duyệt
        neighbors = G.predecessors(node)

        for nxt in neighbors:
            if nxt in goals_set:
                return dist + 1
            if nxt not in visited:
                visited.add(nxt)
                q.append((nxt, dist + 1))

    return float("inf")

def backward_chaining_graph(
    rules: Dict[int, Tuple[List[str], str]],
    facts: Set[str],
    goal: str,
    graph_type: str = "FPG"
):
    trace = []
    proved = set()
    to_prove = [goal]

    # lưu vết suy diễn dạng chuỗi các luật
    rule_trace = []

    G = fpg_rpg.build_fpg(rules)

    trace.append(f"Bắt đầu suy diễn lùi theo đồ thị {graph_type} từ kết luận: {goal}")

    while to_prove:
        current = to_prove.pop()
        trace.append(f"\nXét: {current}")

        if current in facts:
            trace.append(f"{current} là giả thiết (đã biết).")
            proved.add(current)
            continue

        # Các luật sinh current
        candidate_rules = [rid for rid, (left, right) in rules.items() if right == current]

        if not candidate_rules:
            trace.append(f"❌ Không có luật nào sinh ra {current}.")
            return proved, trace, False

        # Nếu chỉ có 1 luật
        if len(candidate_rules) == 1:
            chosen_rid = candidate_rules[0]
            trace.append(f"Chỉ có 1 luật r{chosen_rid} → chọn ngay.")
        else:
            trace.append("Có nhiều luật thỏa → tính hàm lượng giá h(r):")
            scored = []
            for rid in candidate_rules:
                left, _ = rules[rid]
                h_values = [
                    shortest_path_distance(G, f, facts)
                    for f in left
                ]
                h = max(h_values)
                scored.append((h, rid))
                trace.append(f"  - r{rid}: left={left}, h={h}")

            scored.sort(key=lambda x: (x[0], x[1]))
            chosen_h, chosen_rid = scored[0]
            trace.append(f"→ Chọn luật r{chosen_rid} với h={chosen_h}")

        # Ghi nhận luật đã dùng
        rule_trace.append(chosen_rid)

        left, right = rules[chosen_rid]
        trace.append(f"Áp dụng r{chosen_rid}: {' ∧ '.join(left)} → {right}")

        # Nếu toàn bộ vế trái đều thuộc GT → thành công tại node hiện tại
        if all(f in facts for f in left):
            trace.append(f"  Tất cả {left} đều là giả thiết")
            proved.add(current)
            continue

        # Nếu có sự kiện chưa chứng minh → thêm vào stack
        for f in left:
            if f not in proved and f not in facts:
                trace.append(f"  Thêm {f} vào danh sách cần chứng minh.")
                to_prove.append(f)

        proved.add(current)

    # Nếu đến đây mà to_prove rỗng → thành công
    if not to_prove:
        trace.append("\n=> Suy diễn lùi thành công.")

        # In vết suy diễn theo luật
        trace.append(
            "\nVết suy diễn (theo luật): " +
            " → ".join(f"r{rid}" for rid in rule_trace)
        )

        return proved, trace, True

    trace.append("\n❌ Không thể chứng minh được kết luận.")
    return proved, trace, False



