"""Giai đoạn 3 & 4: ma trận độ phủ trước/sau gộp, kết luận theo ô, kế hoạch thu bù."""
from __future__ import annotations

import numpy as np
import pandas as pd

UNKNOWN = "unknown"
VERDICT_VI = {"du": "đủ", "bi_che": "bị che", "thieu": "thiếu", "trong": "trống"}


def verdict(n_images: int, n_scenes: int, target: int) -> str:
    if n_images == 0:
        return "trong"
    if n_scenes >= target:
        return "du"
    if n_images >= target:
        return "bi_che"          # đếm ảnh thì đủ, đếm cảnh thì thiếu
    return "thieu"


def coverage_table(df: pd.DataFrame, cell_col: str, quota: pd.DataFrame, algo_col: str | None = None) -> pd.DataFrame:
    """Một dòng mỗi ô của quota + dòng unknown. Cảnh trải nhiều ô được tính 1 lượt mỗi ô."""
    g = df.groupby(cell_col)
    agg = pd.DataFrame({"n_anh": g.size(), "n_canh": g["video_id"].nunique()})
    if algo_col:
        agg["n_cum_thuat_toan"] = g[algo_col].nunique()
    out = quota.merge(agg, left_on="cell_id", right_index=True, how="left")
    extra = agg.loc[[c for c in agg.index if c not in set(quota.cell_id)]].reset_index(names="cell_id")
    if len(extra):
        extra["target"] = np.nan
        out = pd.concat([out, extra], ignore_index=True)
    for c in ["n_anh", "n_canh"] + (["n_cum_thuat_toan"] if algo_col else []):
        out[c] = out[c].fillna(0).astype(int)
    has = out["target"].notna()
    t = out["target"].fillna(0)
    out["thieu_neu_dem_anh"] = np.where(has, np.maximum(0, t - out.n_anh), np.nan)
    out["thieu_neu_dem_canh"] = np.where(has, np.maximum(0, t - out.n_canh), np.nan)
    out["ket_luan"] = [verdict(a, s, int(tt)) if h else "" for a, s, tt, h in zip(out.n_anh, out.n_canh, t, has)]
    if algo_col:
        out["ket_luan_thuat_toan"] = [verdict(a, s, int(tt)) if h else ""
                                      for a, s, tt, h in zip(out.n_anh, out.n_cum_thuat_toan, t, has)]
    out["ket_luan_neu_dem_anh"] = [("trong" if a == 0 else "du" if a >= tt else "thieu") if h else ""
                                   for a, tt, h in zip(out.n_anh, t, has)]
    return out


def cell_verdict_accuracy(cov: pd.DataFrame) -> tuple[int, int]:
    q = cov[cov.target.notna()]
    return int((q.ket_luan_thuat_toan == q.ket_luan).sum()), len(q)


def collection_plan(cov: pd.DataFrame, scenes_per_trip: int = 1) -> pd.DataFrame:
    prio = {"trong": 1, "bi_che": 2, "thieu": 3}
    rows = []
    for r in cov[cov.target.notna() & (cov.thieu_neu_dem_canh > 0)].itertuples():
        need = int(r.thieu_neu_dem_canh)
        rows.append({
            "cell_id": r.cell_id, "target": int(r.target), "n_anh": r.n_anh, "n_canh": r.n_canh,
            "ket_luan": VERDICT_VI[r.ket_luan], "uu_tien": prio[r.ket_luan],
            "can_them_canh": need, "so_chuyen_moi_toi_thieu": int(np.ceil(need / scenes_per_trip)),
            "huong_dan": (f"Thu {need} cảnh mới từ {int(np.ceil(need / scenes_per_trip))} chuyến xe KHÁC "
                          f"(tối đa {scenes_per_trip} cảnh/chuyến), mỗi cảnh 1 chuỗi khung ngắn; "
                          "không thu thêm khung từ video đã có."),
        })
    plan = pd.DataFrame(rows)
    return plan.sort_values(["uu_tien", "can_them_canh"], ascending=[True, False]).reset_index(drop=True) if len(plan) else plan
