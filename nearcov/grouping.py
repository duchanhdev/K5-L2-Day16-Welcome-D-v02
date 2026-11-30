"""Giai đoạn 3: gộp ảnh thành cụm (ước lượng cảnh) theo các phương pháp đối chứng."""
from __future__ import annotations

import numpy as np


def components(adj: np.ndarray) -> np.ndarray:
    """Thành phần liên thông của đồ thị 'gần trùng' (single linkage / union-find). Nhãn 0..k-1."""
    n = len(adj)
    parent = np.arange(n)

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in zip(*np.nonzero(np.triu(adj, 1))):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    roots = np.array([find(i) for i in range(n)])
    _, lab = np.unique(roots, return_inverse=True)
    return lab


def by_key(keys) -> np.ndarray:
    _, lab = np.unique(np.asarray(keys), return_inverse=True)
    return lab


def run_methods(Dh: np.ndarray, De: np.ndarray, md5s, videos, th: dict) -> dict[str, np.ndarray]:
    """th: {'P1': t_hash, 'P2': t_emb, 'P3': (t_hash, t_emb)}."""
    n = len(Dh)
    same_video = np.asarray(videos)[:, None] == np.asarray(videos)[None, :]
    t3h, t3e = th["P3"]
    return {
        "B0_dem_anh": np.arange(n),
        "B1_md5": by_key(md5s),
        "P1_phash": components(Dh <= th["P1"]),
        "P2_dinov2": components(De <= th["P2"]),
        "P3_phash_hoac_dinov2": components((Dh <= t3h) | (De <= t3e)),
        "A1_phash_cung_video (dùng đáp án)": components((Dh <= th["P1"]) & same_video),
    }
