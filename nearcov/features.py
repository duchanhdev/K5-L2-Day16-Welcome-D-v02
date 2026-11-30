"""Giai đoạn 2: đặc trưng ảnh - MD5 (trùng y hệt), pHash 64 bit, embedding DINOv2."""
from __future__ import annotations

import hashlib

import imagehash
import numpy as np
from PIL import Image

from . import ARTIFACTS


def md5(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def phash_bits(paths: list[str], size: int = 8) -> np.ndarray:
    out = []
    for p in paths:
        with Image.open(p) as im:
            out.append(np.packbits(imagehash.phash(im.convert("RGB"), hash_size=size).hash.flatten()))
    return np.stack(out)


def hamming_matrix(bits: np.ndarray) -> np.ndarray:
    x = np.bitwise_xor(bits[:, None, :], bits[None, :, :])
    return np.bitwise_count(x).sum(-1).astype(np.int32)


def dinov2_embeddings(paths: list[str], model_name: str, size: tuple[int, int], batch: int = 16) -> np.ndarray:
    """CLS embedding của DINOv2 (đã chuẩn hóa L2). Ảnh resize giữ tỉ lệ 16:9, không crop."""
    import torch

    model = torch.hub.load("facebookresearch/dinov2", model_name, trust_repo=True).eval()
    mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
    h, w = size
    feats = []
    with torch.no_grad():
        for i in range(0, len(paths), batch):
            xs = []
            for p in paths[i:i + batch]:
                with Image.open(p) as im:
                    a = np.asarray(im.convert("RGB").resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255
                xs.append((torch.from_numpy(a).permute(2, 0, 1) - mean) / std)
            f = model(torch.stack(xs)).numpy()
            feats.append(f / np.linalg.norm(f, axis=1, keepdims=True))
    return np.concatenate(feats).astype(np.float32)


def cosine_distance_matrix(emb: np.ndarray) -> np.ndarray:
    return np.clip(1.0 - emb @ emb.T, 0.0, 2.0)


def compute_all(df, cfg: dict, use_cache: bool = True) -> dict:
    """Tính (hoặc nạp từ cache) MD5, pHash, DINOv2 cho đúng danh sách sample_id hiện tại."""
    cache = ARTIFACTS / "cache" / "features.npz"
    ids = df["sample_id"].to_numpy()
    if use_cache and cache.exists():
        z = np.load(cache, allow_pickle=True)
        if np.array_equal(z["ids"], ids):
            print("[feat] nạp đặc trưng từ cache")
            return {"md5": z["md5"], "phash": z["phash"], "emb": z["emb"]}
    paths = df["abs_path"].tolist()
    print("[feat] MD5 + pHash ...")
    md5s = np.array([md5(p) for p in paths])
    bits = phash_bits(paths, cfg["features"]["phash_size"])
    print("[feat] DINOv2 (lần đầu tải ~85 MB) ...")
    emb = dinov2_embeddings(paths, cfg["features"]["dinov2_model"], tuple(cfg["features"]["dinov2_input"]))
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez(cache, ids=ids, md5=md5s, phash=bits, emb=emb)
    return {"md5": md5s, "phash": bits, "emb": emb}
