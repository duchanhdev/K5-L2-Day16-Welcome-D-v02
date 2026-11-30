"""Giai đoạn 4: chọn ~40 cặp để kiểm bằng mắt - 4 tầng, lọc trước bằng điểm DINOv2.

Mỗi tầng = (per_stratum - random_controls) cặp ƯU TIÊN theo DINOv2 (cặp khó, đáng xem)
         + random_controls cặp NGẪU NHIÊN (đối chứng, để ước lượng không bị lệch vì lọc trước).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

STRATA = {
    "xa_nhat_trong_cum": "Cặp xa nhất (DINOv2) trong mỗi cụm đã gộp - bắt gộp sai",
    "da_gop": "Cặp đã gộp, ít giống nhất theo DINOv2 - bắt gộp sai",
    "sat_nguong_chua_gop": "Cặp CHƯA gộp nhưng giống nhất theo DINOv2 - bắt bỏ sót",
    "khac_video_giong_nhau": "Cặp KHÁC video nhưng giống nhất theo DINOv2 - kiểm giả định 'khác video = khác cảnh'",
}


def sample_review_pairs(df: pd.DataFrame, Dh: np.ndarray, De: np.ndarray, prop: np.ndarray,
                        cfg: dict, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    per, nr = cfg["review"]["per_stratum"], cfg["review"]["random_controls"]
    n = len(df)
    iu, ju = np.triu_indices(n, 1)
    de, dh = De[iu, ju], Dh[iu, ju]
    grouped = prop[iu] == prop[ju]
    vid = df["video_id"].to_numpy()
    same_video = vid[iu] == vid[ju]

    farthest = {}
    for k in np.nonzero(grouped)[0]:
        c = prop[iu[k]]
        if c not in farthest or de[k] > de[farthest[c]]:
            farthest[c] = k
    far = np.array(sorted(farthest.values(), key=lambda k: -de[k]), dtype=int)
    g_idx = np.nonzero(grouped)[0]
    ng_idx = np.nonzero(~grouped)[0]
    dv_idx = np.nonzero(~same_video)[0]
    pools = {
        "xa_nhat_trong_cum": (far, far),
        "da_gop": (g_idx[np.argsort(-de[g_idx], kind="stable")], g_idx),
        "sat_nguong_chua_gop": (ng_idx[np.argsort(de[ng_idx], kind="stable")], ng_idx),
        "khac_video_giong_nhau": (dv_idx[np.argsort(de[dv_idx], kind="stable")], dv_idx),
    }
    taken, rows = set(), []
    for stratum, (ranked, pool) in pools.items():
        picked = []
        for k in ranked:
            if len(picked) >= per - nr:
                break
            if k not in taken:
                picked.append((k, "uu_tien_dinov2"))
                taken.add(k)
        rest = [k for k in pool if k not in taken]
        for k in rng.permutation(rest)[: per - len(picked)]:
            picked.append((int(k), "ngau_nhien_doi_chung"))
            taken.add(int(k))
        for k, how in picked:
            i, j = iu[k], ju[k]
            rows.append({
                "left_id": df.at[i, "sample_id"], "right_id": df.at[j, "sample_id"],
                "stratum": stratum, "selection": how,
                "phash_dist": int(dh[k]), "dinov2_dist": round(float(de[k]), 4),
                "grouped": bool(grouped[k]), "same_video": bool(same_video[k]),
                "left_path": df.at[i, "path"], "right_path": df.at[j, "path"],
            })
    out = pd.DataFrame(rows)
    out = out.iloc[rng.permutation(len(out))].reset_index(drop=True)   # xáo thứ tự: người kiểm không đoán được tầng
    out.insert(0, "pair_id", [f"P{k + 1:02d}" for k in range(len(out))])
    return out
