"""Đọc nhãn của nhiều người kiểm, gộp nhãn, tính độ đồng thuận (Cohen's kappa).

labels/pairs_<nguoi>.csv      : pair_id, left_id, right_id, label (true/false/unsure), reviewer, time
labels/occlusion_<nguoi>.csv  : video_id, label (it/mot_phan/nang/unsure), reviewer, time
labels/pairs_final.csv, labels/occlusion_final.csv : nhãn đã thống nhất cho các mục tranh chấp (ưu tiên cao nhất)
"""
from __future__ import annotations

import itertools
import re
from datetime import datetime

import pandas as pd

from . import LABELS

KEYS = {"pairs": ["pair_id"], "occlusion": ["video_id"]}


def safe_name(name: str) -> str:
    return re.sub(r"[^0-9A-Za-z_-]+", "_", name.strip())[:40] or "an_danh"


def path_for(kind: str, reviewer: str):
    return LABELS / f"{kind}_{safe_name(reviewer)}.csv"


def read_one(kind: str, reviewer: str) -> pd.DataFrame:
    p = path_for(kind, reviewer)
    return pd.read_csv(p, dtype=str, keep_default_na=False) if p.exists() else pd.DataFrame()


def save_label(kind: str, reviewer: str, item: dict, label: str) -> None:
    LABELS.mkdir(exist_ok=True)
    df = read_one(kind, reviewer)
    key = KEYS[kind][0]
    if len(df):
        df = df[df[key] != item[key]]
    row = {**item, "label": label, "reviewer": reviewer, "time": datetime.now().isoformat(timespec="seconds")}
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(path_for(kind, reviewer), index=False, encoding="utf-8")


def save_final(kind: str, item_key: str, label: str, decided_by: str) -> None:
    """Nhãn đã thống nhất cho một mục tranh chấp (ghi đè mọi phiếu)."""
    LABELS.mkdir(exist_ok=True)
    key = KEYS[kind][0]
    p = LABELS / f"{kind}_final.csv"
    df = pd.read_csv(p, dtype=str, keep_default_na=False) if p.exists() else pd.DataFrame(columns=[key])
    df = df[df[key] != item_key]
    row = {key: item_key, "label": label, "decided_by": decided_by,
           "time": datetime.now().isoformat(timespec="seconds")}
    pd.concat([df, pd.DataFrame([row])], ignore_index=True).to_csv(p, index=False, encoding="utf-8")


def read_all(kind: str) -> pd.DataFrame:
    frames = [pd.read_csv(p, dtype=str, keep_default_na=False)
              for p in sorted(LABELS.glob(f"{kind}_*.csv")) if not p.stem.endswith("_final")]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=KEYS[kind] + ["label", "reviewer"])


def kappa_table(kind: str) -> pd.DataFrame:
    from sklearn.metrics import cohen_kappa_score

    df = read_all(kind)
    key = KEYS[kind][0]
    rows = []
    for a, b in itertools.combinations(sorted(df.reviewer.unique()), 2):
        m = df[df.reviewer == a][[key, "label"]].merge(df[df.reviewer == b][[key, "label"]], on=key)
        if len(m) == 0:
            continue
        agree = int((m.label_x == m.label_y).sum())
        k = cohen_kappa_score(m.label_x, m.label_y) if m.label_x.nunique() + m.label_y.nunique() > 2 else float("nan")
        rows.append({"nguoi_1": a, "nguoi_2": b, "so_muc_chung": len(m), "dong_y": f"{agree}/{len(m)}",
                     "kappa": round(k, 3) if k == k else "n/a (chỉ 1 loại nhãn)"})
    return pd.DataFrame(rows)


def consolidate(kind: str) -> pd.DataFrame:
    """Nhãn cuối: final > đồng thuận > đa số; hòa -> 'tranh_chap'; 'unsure' không tính phiếu."""
    key = KEYS[kind][0]
    df = read_all(kind)
    final_p = LABELS / f"{kind}_final.csv"
    final = pd.read_csv(final_p, dtype=str, keep_default_na=False).set_index(key)["label"] if final_p.exists() else {}
    rows = []
    for item, g in df.groupby(key):
        votes = g[g.label != "unsure"].label.value_counts()
        if item in final:
            lab, how = final[item], "thong_nhat"
        elif len(votes) == 0:
            lab, how = "unsure", "khong_chac"
        elif len(votes) == 1:
            lab, how = votes.index[0], "dong_thuan" if g.reviewer.nunique() > 1 else "mot_nguoi"
        elif votes.iloc[0] > votes.iloc[1]:
            lab, how = votes.index[0], "da_so"
        else:
            lab, how = "tranh_chap", "tranh_chap"
        rows.append({key: item, "label": lab, "cach_chot": how, "so_nguoi": g.reviewer.nunique(),
                     "nguoi_kiem": ";".join(sorted(g.reviewer.unique()))})
    return pd.DataFrame(rows, columns=[key, "label", "cach_chot", "so_nguoi", "nguoi_kiem"])
