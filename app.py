import streamlit as st
from knowledge_base import KnowledgeBase
import fpg_rpg,forward_chaining,backward_chaining
def init_kb():
    if "kb" not in st.session_state:
        st.session_state["kb"] = KnowledgeBase()
    return st.session_state["kb"]


def page_manage_kb(kb: KnowledgeBase):
    st.header("1. Quản lý Luật và Sự kiện")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Danh sách luật")
        if kb.rules:
            for rid, (left, right) in sorted(kb.rules.items()):
                st.write(f"r{rid}: {' ∧ '.join(left)} → {right}")
        else:
            st.info("Chưa có luật nào.")

    with col2:
        st.subheader("Các sự kiện (GT)")
        if kb.facts:
            st.write(", ".join(sorted(kb.facts)))
        else:
            st.info("Chưa có sự kiện nào.")

    st.markdown("---")

    st.subheader("Thêm luật mới")
    with st.form("add_rule_form", clear_on_submit=True):
        left_str = st.text_input("Tiền đề (phân tách bằng dấu phẩy)", placeholder="a,b")
        right_str = st.text_input("Hậu đề", placeholder="x")
        submit_add = st.form_submit_button("Thêm luật")

        if submit_add:
            left = [s.strip() for s in left_str.split(",") if s.strip()]
            try:
                rid = kb.add_rule(left, right_str)
                for fact in left:
                    kb.add_fact(fact)
                st.session_state["kb"] = kb
                st.success(f"Đã thêm luật r{rid} và cập nhật GT")
                st.rerun()
            except Exception as e:
                st.error(str(e))

    st.markdown("---")

    st.subheader("Sửa hoặc Xóa luật")
    if kb.rules:
        rule_id = st.number_input("Chọn rID để sửa hoặc xóa", min_value=1, max_value=max(kb.rules.keys()), step=1)
        if rule_id in kb.rules:
            left_old, right_old = kb.rules[rule_id]
            left_new = st.text_input("Tiền đề mới", value=",".join(left_old), key=f"edit_left_{rule_id}")
            right_new = st.text_input("Hậu đề mới", value=right_old, key=f"edit_right_{rule_id}")

            col_upd, col_del = st.columns(2)
            with col_upd:
                if st.button("Cập nhật luật", key=f"update_{rule_id}"):
                    kb.update_rule(rule_id, [s.strip() for s in left_new.split(",") if s.strip()], right_new)
                    kb.facts = set(f for _, (l, _) in kb.rules.items() for f in l)
                    st.session_state["kb"] = kb
                    st.success(f"Đã cập nhật luật r{rule_id} và đồng bộ GT")
                    st.rerun()

            with col_del:
                if st.button("Xóa luật", key=f"delete_{rule_id}"):
                    kb.delete_rule(rule_id)
                    kb.facts = set(f for _, (l, _) in kb.rules.items() for f in l)
                    st.session_state["kb"] = kb
                    st.warning(f"Đã xóa luật r{rule_id} và cập nhật GT")
                    st.rerun()
        else:
            st.info("Không tìm thấy rID này.")
    else:
        st.info("Chưa có luật để sửa hoặc xóa.")

    st.markdown("---")

    st.subheader("Lưu / Tải cơ sở tri thức")
    col_exp, col_imp = st.columns(2)
    with col_exp:
        if st.button("Xuất KB (JSON)"):
            st.code(kb.to_json(), language="json")

    with col_imp:
        uploaded = st.file_uploader("Tải KB từ file JSON", type=["json"])
        if uploaded and "kb_loaded" not in st.session_state:
            import json
            data = json.loads(uploaded.read().decode("utf-8"))
            kb.load_json(json.dumps(data))  # hoặc tùy hàm load_json của bạn

            # cập nhật facts
            kb.facts = set(f for _, (l, _) in kb.rules.items() for f in l)
            st.session_state["kb"] = kb
            st.session_state["kb_loaded"] = True  # tránh rerun nhiều lần

            st.success("Đã tải KB và cập nhật GT")
            st.rerun()

def page_draw_graph(kb):
    st.header("2. Vẽ đồ thị FPG / RPG")

    if not kb.rules:
        st.warning("Chưa có luật nào trong cơ sở tri thức.")
        return

    graph_type = st.radio("Chọn loại đồ thị:", ["FPG", "RPG"])

    if st.button("Vẽ đồ thị"):
        if graph_type == "FPG":
            G = fpg_rpg.build_fpg(kb.rules)
            html = fpg_rpg.draw_graph(G, highlight_nodes=kb.facts, title="Đồ thị FPG")
        else:
            G = fpg_rpg.build_rpg(kb.rules)
            html = fpg_rpg.draw_graph(G, title="Đồ thị RPG")

        # Hiển thị HTML PyVis ngay trong Streamlit
        st.components.v1.html(html, height=700, scrolling=True)


def page_forward_chaining(kb):
    st.header("3. Suy diễn tiến")

    if not kb.rules:
        st.warning("Chưa có luật nào trong cơ sở tri thức.")
        return

    if not kb.facts:
        st.warning("Chưa có sự kiện (GT).")
        return

    selected_facts = st.multiselect(
        "Chọn 1 hoặc nhiều sự kiện làm giả thiết:",
        options=sorted(kb.facts),
        default=[],
        placeholder="Chọn giả thiết..."
    )

    if not selected_facts:
        st.info("Vui lòng chọn ít nhất một sự kiện để bắt đầu suy diễn.")
        return

    st.write(f"Giả thiết ban đầu: **{', '.join(selected_facts)}**")

    goal = st.text_input("Kết luận", "")
    method = st.radio(
        "Chọn phương pháp suy diễn:",
        ["Chỉ số min/max", "Tập THOA (stack/queue)", "Theo đồ thị FPG/RPG"]
    )
    inferred = trace = success = used_rules = None

    if method == "Chỉ số min/max":
        mode = st.radio("Cách chọn luật", ["min", "max"], horizontal=True)
        if st.button("Chạy suy diễn (chỉ số min/max)"):
            inferred, trace, success, used_rules = forward_chaining.forward_chaining_minmax(
                kb.rules, set(selected_facts), mode=mode, goal=goal or None
            )

    elif method == "Tập THOA (stack/queue)":
        structure = st.radio("Cấu trúc THOA", ["queue", "stack"], horizontal=True)
        if st.button("Chạy suy diễn (THOA)"):
            inferred, trace, success, used_rules = forward_chaining.forward_chaining_thoa(
                kb.rules, set(selected_facts), structure=structure, goal=goal or None
            )

    else:
        graph_type = st.radio("Chọn đồ thị", ["FPG", "RPG"], horizontal=True)
        if st.button("Chạy suy diễn (đồ thị)"):
            inferred, trace, success, used_rules = forward_chaining.forward_chaining_graph(
                kb.rules, set(selected_facts), graph_type=graph_type, goal=goal or None
            )

    if inferred is not None:
        st.subheader("Vết suy diễn")
        for step in trace:
            st.write("- " + step)
        rul = "->".join(f"r{i}"for i in used_rules)
        st.write("Vết: " + rul)
        if goal:
            if success:
                st.success(f"Đạt kết luận: {goal}")
            else:
                st.warning(f"Không suy ra được kết luận: {goal}")


def page_backward_chaining(kb):
    st.header("4. Suy diễn lùi")

    if not kb.rules:
        st.warning("Chưa có luật nào trong cơ sở tri thức.")
        return
    if not kb.facts:
        st.warning("Chưa có sự kiện (GT).")
        return

    selected_facts = st.multiselect(
        "Chọn 1 hoặc nhiều sự kiện:",
        options=sorted(kb.facts),
        default=[],
        placeholder="Chọn các sự kiện khởi đầu..."
    )
    if not selected_facts:
        st.info("Vui lòng chọn ít nhất một sự kiện làm giả thiết.")
        return

    st.write(f"Giả thiết ban đầu: **{', '.join(selected_facts)}**")

    # --- nhập kết luận ---
    goal = st.text_input("Nhập kết luận cần chứng minh:")
    if not goal:
        st.info("Vui lòng nhập kết luận (goal).")
        return

    # --- chọn phương pháp ---
    method = st.radio(
        "Chọn phương pháp suy diễn lùi:",
        ["Chỉ số min/max", "Đồ thị FPG"]
    )

    inferred, trace, success = set(selected_facts), [], False

    if method == "Chỉ số min/max":
        mode = st.radio("Cách chọn luật", ["min", "max"], horizontal=True)
        if st.button("Chạy suy diễn lùi (min/max)"):
            inferred, trace, success = backward_chaining.backward_chaining_minmax(
                kb.rules, set(selected_facts), goal, mode
            )

    elif method == "Đồ thị FPG":
        if st.button("Chạy suy diễn lùi (FPG)"):
            inferred, trace, success = backward_chaining.backward_chaining_graph(
                kb.rules, set(selected_facts), goal, "FPG"
            )

    # --- hiển thị kết quả ---
    if trace:
        st.subheader("Kết quả suy diễn")
        for step in trace:
            st.write("- " + step)

        if success:
            st.success(f"Suy diễn thành công: {goal} có thể chứng minh từ giả thiết.")
        else:
            st.warning(f"Không thể chứng minh được kết luận: {goal}")


def main():
    st.set_page_config(page_title="Hệ cơ sở tri thức", layout="wide")
    st.title("HỆ CƠ SỞ TRI THỨC (Knowledge Base System)")

    kb = init_kb()

    st.sidebar.title("Chức năng")
    page = st.sidebar.radio(
        "Chọn chức năng:",
        [
            "1 Quản lý Luật & Sự kiện",
            "2 Vẽ đồ thị FPG / RPG",
            "3 Suy diễn TIẾN",
            "4 Suy diễn LÙI",
        ],
    )

    if page.startswith("1"):
        page_manage_kb(kb)
    elif page.startswith("2"):
        page_draw_graph(kb)
    elif page.startswith("3"):
        page_forward_chaining(kb)
    elif page.startswith("4"):
        page_backward_chaining(kb)




if __name__ == "__main__":
    main()