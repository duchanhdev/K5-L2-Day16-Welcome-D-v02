"""Giai đoạn 1: nạp dữ liệu, chia dev/test theo video, gán ô cho 2 ma trận độ phủ."""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from . import ROOT

UNKNOWN = "unknown"


def load_samples(cfg: dict) -> pd.DataFrame:
    meta = pd.read_csv(ROOT / cfg["data"]["metadata"], dtype=str, keep_default_na=False)
    df = pd.DataFrame({
        "sample_id": meta["sample_id"].str.rsplit(".", n=1).str[0],   # bỏ đuôi .jpg
        "file_name": meta["sample_id"],
        "path": meta["path"],
        "video_id": meta["scene_id"],                                  # đáp án cảnh (verified)
        "timeofday": meta["timeofday"],
        "weather": meta["weather"],
        "scene_type": meta["scene"],
    })
    df["abs_path"] = [str(ROOT / cfg["data"]["images_dir"] / p) for p in df["path"]]
    df["frame"] = df["sample_id"].str.rsplit("-", n=1).str[-1].astype(int)
    df["timestamp"] = df["frame"] / float(cfg["data"]["fps"])
    missing = [p for p in df["abs_path"] if not (ROOT / p).exists()]
    if missing:
        raise FileNotFoundError(f"Thiếu {len(missing)} tệp ảnh, ví dụ {missing[0]}")
    return df.sort_values(["video_id", "frame"]).reset_index(drop=True)


def split_dev_test(df: pd.DataFrame, seed: int) -> dict[str, str]:
    """Chia theo VIDEO, phân tầng theo tổ hợp nhãn gốc (timeofday, weather):
    mỗi tổ hợp chia đều video cho dev/test -> hai tập có cùng phân bố điều kiện, không rò rỉ khung."""
    rng = np.random.default_rng(seed)
    videos = df.groupby("video_id")[["timeofday", "weather"]].first().reset_index()
    role, flip = {}, 0
    for _, g in videos.groupby(["timeofday", "weather"], sort=True):
        vids = sorted(g["video_id"])
        rng.shuffle(vids)
        for v in vids:
            role[v] = "dev" if flip % 2 == 0 else "test"
            flip += 1
    return role


def all_cells(mkey: str, mcfg: dict) -> list[str]:
    vals = [ax["values"] for ax in mcfg["axes"].values()]
    return [f"{mkey}_" + "_".join(c) for c in itertools.product(*vals)]


def assign_cells(df: pd.DataFrame, mkey: str, mcfg: dict, occlusion: dict[str, str] | None = None) -> pd.Series:
    """Trả về cell_id cho mỗi ảnh; thiếu hoặc không ánh xạ được ở bất kỳ trục nào -> unknown."""
    parts = []
    for ax in mcfg["axes"].values():
        if "constant" in ax:
            col = pd.Series(ax["constant"], index=df.index)
        elif ax["source"] == "occlusion":
            col = df["video_id"].map(occlusion or {}).fillna("")
        else:
            col = df[ax["source"]].map(ax.get("map", {})).fillna("")
        col = col.where(col.isin(ax["values"]), "")
        parts.append(col)
    ok = pd.concat(parts, axis=1).ne("").all(axis=1)
    cell = (f"{mkey}_" + pd.concat(parts, axis=1).agg("_".join, axis=1)).where(ok, UNKNOWN)
    return cell


def quota_table(cfg: dict) -> pd.DataFrame:
    over = cfg["quota"].get("overrides", {}) or {}
    rows = []
    for mkey, mcfg in cfg["matrices"].items():
        for c in all_cells(mkey, mcfg):
            rows.append({"cell_id": c, "target": int(over.get(c, cfg["quota"]["default"])), "matrix": mkey})
    return pd.DataFrame(rows)
