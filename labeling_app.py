"""Ứng dụng gán nhãn siêu nhẹ cho đề D (chạy cục bộ).

    streamlit run labeling_app.py

Tab 1 - Cặp ảnh : kiểm MÙ ~40 cặp đã lọc trước bằng DINOv2 (ẩn quyết định thuật toán, mã video, điểm số).
Tab 2 - Che khuất: gán mức che khuất cho từng cảnh (Ít / Một phần / Nặng).
Tab 3 - Đồng thuận: Cohen's kappa giữa người kiểm, chốt các mục tranh chấp.
Mỗi người kiểm lưu tệp riêng trong labels/. Sau khi xong: python -m nearcov report
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from nearcov import ARTIFACTS, ROOT, labels

st.set_page_config(page_title="Gán nhãn - Đề D", layout="wide")

PAIR_RULE = ("**Gần trùng** = cùng một cảnh: cùng địa điểm, chụp cách nhau tối đa vài giây, chỉ khác chút ít "
             "do xe/người di chuyển, rung máy, ánh sáng. **Không** = khác địa điểm hoặc khác chuyến, "
             "dù trông giống nhau (cùng là đường cao tốc, cùng ban đêm...).")
OCC_RULE = ("Xét các đối tượng chính (xe, người, biển báo gần):  \n"
            "**Ít**: không đối tượng chính nào bị che quá 30%  \n"
            "**Một phần**: có ít nhất một đối tượng chính bị che 30-70%  \n"
            "**Nặng**: có đối tượng bị che trên 70%, hoặc xe chồng lấn dày đặc")
OCC_LABELS = {"it": "Ít (<30%)", "mot_phan": "Một phần (30-70%)", "nang": "Nặng (>70% / dày đặc)",
              "unsure": "Không chắc"}
PAIR_LABELS = {"true": "✅ Gần trùng", "false": "❌ Không", "unsure": "❓ Không chắc"}


@st.cache_data
def load_pairs() -> pd.DataFrame:
    return pd.read_csv(ARTIFACTS / "review_pairs.csv", dtype={"pair_id": str})


@st.cache_data
def load_scenes() -> pd.DataFrame:
    return pd.read_csv(ARTIFACTS / "scenes.csv")


def img(path: str) -> str:
    return str(ROOT / "data" / path)


if not (ARTIFACTS / "review_pairs.csv").exists():
    st.error("Chưa có artifacts/review_pairs.csv. Chạy trước: python -m nearcov prepare")
    st.stop()

pairs, scenes = load_pairs(), load_scenes()
reviewer = st.sidebar.text_input("Tên người kiểm (bắt buộc)", key="reviewer").strip()
st.sidebar.markdown("Mỗi người lưu tệp riêng trong `labels/`. Có thể dừng giữa chừng và quay lại.")
if not reviewer:
    st.info("Nhập tên người kiểm ở thanh bên trái để bắt đầu.")
    st.stop()

mine_p = labels.read_one("pairs", reviewer)
mine_o = labels.read_one("occlusion", reviewer)
done_p = dict(zip(mine_p.get("pair_id", []), mine_p.get("label", [])))
done_o = dict(zip(mine_o.get("video_id", []), mine_o.get("label", [])))
st.sidebar.metric("Cặp ảnh đã gán", f"{len(done_p)}/{len(pairs)}")
st.sidebar.metric("Cảnh đã gán che khuất", f"{len(done_o)}/{len(scenes)}")

tab1, tab2, tab3 = st.tabs(["1. Cặp ảnh (kiểm mù)", "2. Mức che khuất", "3. Đồng thuận & chốt"])

# ------------------------------------------------------------------ tab 1
with tab1:
    st.markdown(PAIR_RULE)
    only_todo = st.checkbox("Chỉ hiện cặp chưa gán", value=True, key="todo_p")
    view = pairs[~pairs.pair_id.isin(done_p)] if only_todo else pairs
    if view.empty:
        st.success("Đã gán hết các cặp. Sang tab 2 hoặc tab 3.")
    else:
        i = st.session_state.setdefault("ip", 0) % len(view)
        r = view.iloc[i]
        st.subheader(f"Cặp {r.pair_id}  ({i + 1}/{len(view)})")
        c1, c2 = st.columns(2)
        c1.image(img(r.left_path), caption="Ảnh A")
        c2.image(img(r.right_path), caption="Ảnh B")
        if r.pair_id in done_p:
            st.caption(f"Nhãn hiện tại của bạn: {PAIR_LABELS[done_p[r.pair_id]]}")
        b = st.columns(5)
        item = {"pair_id": r.pair_id, "left_id": r.left_id, "right_id": r.right_id}
        for col, (lab, text) in zip(b[:3], PAIR_LABELS.items()):
            if col.button(text, key=f"p_{lab}", use_container_width=True):
                labels.save_label("pairs", reviewer, item, lab)
                if not only_todo:
                    st.session_state.ip = i + 1
                st.rerun()
        if b[3].button("◀ Trước", use_container_width=True):
            st.session_state.ip = i - 1
            st.rerun()
        if b[4].button("Bỏ qua ▶", use_container_width=True):
            st.session_state.ip = i + 1
            st.rerun()

# ------------------------------------------------------------------ tab 2
with tab2:
    st.markdown(OCC_RULE)
    only_todo_o = st.checkbox("Chỉ hiện cảnh chưa gán", value=True, key="todo_o")
    view = scenes[~scenes.video_id.isin(done_o)] if only_todo_o else scenes
    if view.empty:
        st.success("Đã gán hết các cảnh.")
    else:
        j = st.session_state.setdefault("io", 0) % len(view)
        s = view.iloc[j]
        st.subheader(f"Cảnh {j + 1}/{len(view)}  ({s.n_frames} khung)")
        cols = st.columns(3)
        for c, p, cap in zip(cols, s.frames.split(";"), ["Khung đầu", "Khung giữa", "Khung cuối"]):
            c.image(img(p), caption=cap)
        if s.video_id in done_o:
            st.caption(f"Nhãn hiện tại của bạn: {OCC_LABELS[done_o[s.video_id]]}")
        b = st.columns(6)
        for col, (lab, text) in zip(b[:4], OCC_LABELS.items()):
            if col.button(text, key=f"o_{lab}", use_container_width=True):
                labels.save_label("occlusion", reviewer, {"video_id": s.video_id}, lab)
                if not only_todo_o:
                    st.session_state.io = j + 1
                st.rerun()
        if b[4].button("◀ Trước", key="o_prev", use_container_width=True):
            st.session_state.io = j - 1
            st.rerun()
        if b[5].button("Bỏ qua ▶", key="o_next", use_container_width=True):
            st.session_state.io = j + 1
            st.rerun()

# ------------------------------------------------------------------ tab 3
with tab3:
    st.markdown("Tab này **mở thông tin thuật toán**. Chỉ dùng sau khi mọi người đã gán xong ở tab 1-2.")
    for kind, title in [("pairs", "Cặp ảnh"), ("occlusion", "Che khuất")]:
        st.markdown(f"#### {title}")
        k = labels.kappa_table(kind)
        st.dataframe(k if len(k) else pd.DataFrame({"ghi_chu": ["Cần >= 2 người kiểm để tính kappa"]}),
                     hide_index=True)
        cons = labels.consolidate(kind)
        if cons.empty:
            continue
        st.write(cons.cach_chot.value_counts().rename("so_muc").to_frame().T)
        disputed = cons[cons.label.isin(["tranh_chap", "unsure"])]
        if disputed.empty:
            st.success("Không còn mục tranh chấp.")
            continue
        allv = labels.read_all(kind)
        key = labels.KEYS[kind][0]
        for _, d in disputed.iterrows():
            with st.expander(f"{d[key]} - {d.cach_chot}"):
                votes = allv[allv[key] == d[key]][["reviewer", "label"]]
                st.dataframe(votes, hide_index=True)
                if kind == "pairs":
                    r = pairs[pairs.pair_id == d[key]].iloc[0]
                    c1, c2 = st.columns(2)
                    c1.image(img(r.left_path))
                    c2.image(img(r.right_path))
                    st.caption(f"pHash={r.phash_dist} · DINOv2={r.dinov2_dist} · thuật toán gộp={r.grouped} "
                               f"· cùng video={r.same_video} · tầng={r.stratum}")
                    opts = ["true", "false"]
                else:
                    s = scenes[scenes.video_id == d[key]].iloc[0]
                    cs = st.columns(3)
                    for c, p in zip(cs, s.frames.split(";")):
                        c.image(img(p))
                    opts = ["it", "mot_phan", "nang"]
                choice = st.radio("Nhãn thống nhất", opts, horizontal=True, key=f"fin_{kind}_{d[key]}")
                if st.button("Chốt", key=f"btn_{kind}_{d[key]}"):
                    labels.save_final(kind, d[key], choice, reviewer)
                    st.rerun()
