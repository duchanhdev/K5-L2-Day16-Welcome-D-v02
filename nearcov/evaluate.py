"""Giai đoạn 2 & 4: chọn ngưỡng trên dev, đo precision/recall theo cặp so với cảnh thật."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .grouping import components


def _c2(x) -> int:
    x = np.asarray(x, dtype=np.int64)
    return int((x * (x - 1) // 2).sum())


def pair_metrics(pred, true) -> dict:
    ct = pd.crosstab(np.asarray(pred), np.asarray(true)).to_numpy()
    tp, pp, tt = _c2(ct), _c2(ct.sum(1)), _c2(ct.sum(0))
    p = tp / pp if pp else np.nan
    r = tp / tt if tt else np.nan
    f1 = 2 * p * r / (p + r) if pp and tt and (p + r) > 0 else 0.0
    return {
        "n_cum": int(ct.shape[0]), "n_canh_that": int(ct.shape[1]),
        "tp": tp, "cap_da_gop": pp, "cap_that": tt,
        "precision": p, "recall": r, "f1": f1,
        "cum_gop_sai": int(((ct > 0).sum(1) > 1).sum()),     # cụm chứa > 1 cảnh thật
        "canh_bi_tach": int(((ct > 0).sum(0) > 1).sum()),    # cảnh thật bị chia > 1 cụm
    }


def frac(num: int, den: int) -> str:
    return f"{num}/{den} = {num / den:.3f}" if den else f"{num}/0"


def _grid(spec):
    a, b, s = spec
    return np.round(np.arange(a, b + s / 2, s), 6)


def select_thresholds(Dh, De, true, idx, cfg) -> tuple[dict, pd.DataFrame]:
    """Quét ngưỡng CHỈ trên tập dev (idx). Tiêu chí: F1 theo cặp cao nhất, hòa -> ngưỡng nhỏ nhất."""
    Dh, De, true = Dh[np.ix_(idx, idx)], De[np.ix_(idx, idx)], np.asarray(true)[idx]
    gh, ge = _grid(cfg["threshold_search"]["phash"]), _grid(cfg["threshold_search"]["dinov2"])
    rows = []
    for t in gh:
        rows.append({"method": "P1_phash", "t_hash": t, "t_emb": np.nan, **pair_metrics(components(Dh <= t), true)})
    for t in ge:
        rows.append({"method": "P2_dinov2", "t_hash": np.nan, "t_emb": t, **pair_metrics(components(De <= t), true)})
    for th in gh:
        for te in ge:
            rows.append({"method": "P3_phash_hoac_dinov2", "t_hash": th, "t_emb": te,
                         **pair_metrics(components((Dh <= th) | (De <= te)), true)})
    curve = pd.DataFrame(rows)
    best = {}
    for m, g in curve.groupby("method"):
        g = g.sort_values(["f1", "t_hash", "t_emb"], ascending=[False, True, True], na_position="first")
        best[m] = g.iloc[0]
    th = {"P1": float(best["P1_phash"].t_hash), "P2": float(best["P2_dinov2"].t_emb),
          "P3": (float(best["P3_phash_hoac_dinov2"].t_hash), float(best["P3_phash_hoac_dinov2"].t_emb))}
    th["dev_f1"] = {m: float(b.f1) for m, b in best.items()}
    return th, curve
