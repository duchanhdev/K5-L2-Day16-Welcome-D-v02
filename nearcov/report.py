"""Hình minh họa và xuất các tệp nộp bài đúng mẫu đề D."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from . import ROOT  # noqa: E402

MANIFEST_COLS = ["sample_id", "source_name", "source_url", "source_version", "source_item_id", "access_date",
                 "license_ref", "rights_status", "approved_use", "rights_checked_on", "rights_checked_by",
                 "share_allowed", "transformations", "checksum", "role", "group_id"]


def heatmap(cov: pd.DataFrame, mcfg: dict, mkey: str, path: Path) -> None:
    (r_name, r_ax), (c_name, c_ax) = list(mcfg["axes"].items())
    rows, cols = r_ax["values"], c_ax["values"]
    idx = cov.set_index("cell_id")
    panels = [("n_anh", "Số ẢNH (trước gộp)", "Blues"), ("n_canh", "Số CẢNH (sau gộp, đã xác minh)", "Greens"),
              ("thieu_neu_dem_canh", "Thiếu so với chỉ tiêu (cảnh)", "Reds")]
    fig, axs = plt.subplots(1, 3, figsize=(4.2 * 3, 1.3 * len(rows) + 1.8))
    for ax, (col, title, cmap) in zip(axs, panels):
        m = np.array([[idx.at[f"{mkey}_{r}_{c}", col] for c in cols] for r in rows], dtype=float)
        tg = np.array([[idx.at[f"{mkey}_{r}_{c}", "target"] for c in cols] for r in rows], dtype=float)
        ax.imshow(m, cmap=cmap, vmin=0, vmax=max(1, m.max()))
        for i in range(len(rows)):
            for j in range(len(cols)):
                v = idx.at[f"{mkey}_{rows[i]}_{cols[j]}", "ket_luan"]
                txt = f"{int(m[i, j])}" if col == "thieu_neu_dem_canh" else f"{int(m[i, j])}/{int(tg[i, j])}"
                if col == "n_canh" and v == "bi_che":
                    txt += "\nBỊ CHE"
                ax.text(j, i, txt, ha="center", va="center", fontsize=10,
                        color="white" if m[i, j] > 0.6 * max(1, m.max()) else "black")
        ax.set_xticks(range(len(cols)), cols)
        ax.set_yticks(range(len(rows)), rows)
        ax.set_xlabel(c_name)
        ax.set_ylabel(r_name)
        ax.set_title(title, fontsize=10)
    fig.suptitle(f"{mcfg['title']} (giá trị/chỉ tiêu)")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def threshold_plot(curve: pd.DataFrame, th: dict, path: Path) -> None:
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, m, col, t, lab in [(axs[0], "P1_phash", "t_hash", th["P1"], "Ngưỡng Hamming pHash"),
                               (axs[1], "P2_dinov2", "t_emb", th["P2"], "Ngưỡng cosine distance DINOv2")]:
        g = curve[curve.method == m]
        for k, sty in [("precision", "-"), ("recall", "--"), ("f1", "-")]:
            ax.plot(g[col], g[k], sty, label=k, lw=2.2 if k == "f1" else 1.2)
        ax.axvline(t, color="red", ls=":", label=f"chọn = {t:g}")
        ax.set_xlabel(lab)
        ax.set_ylim(-0.02, 1.02)
        ax.set_title(f"{m} trên tập DEV")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def pair_sheet(left: str, right: str, caption: str, path: Path, h: int = 200) -> None:
    ims = []
    for p in (left, right):
        with Image.open(ROOT / "data" / p) as im:
            im = im.convert("RGB")
            ims.append(im.resize((int(im.width * h / im.height), h)))
    sheet = Image.new("RGB", (ims[0].width + ims[1].width + 10, h + 26), "white")
    sheet.paste(ims[0], (0, 26))
    sheet.paste(ims[1], (ims[0].width + 10, 26))
    ImageDraw.Draw(sheet).text((4, 6), caption, fill="black")
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=88)


def write_manifest(df: pd.DataFrame, md5s, roles: dict, mcfg: dict) -> pd.DataFrame:
    m = pd.DataFrame({
        "sample_id": df.sample_id,
        "source_item_id": "track/val/" + df.video_id + "/" + df.file_name,
        "checksum": ["md5:" + h for h in md5s],
        "role": df.video_id.map(roles),          # dev/test chia theo video
        "group_id": df.video_id,                 # trùng scene_id vì 1 video = 1 cảnh
    })
    for c in ["source_name", "source_url", "source_version", "access_date", "license_ref", "rights_status",
              "approved_use", "rights_checked_on", "rights_checked_by", "share_allowed", "transformations"]:
        m[c] = mcfg[c]
    m.loc[m.rights_status != "allowed", "role"] = "excluded"
    m = m[MANIFEST_COLS]
    m.to_csv(ROOT / "data_manifest.csv", index=False, encoding="utf-8", lineterminator="\n")
    return m


def write_evidence(quota: pd.DataFrame, obs: pd.DataFrame, pairs: pd.DataFrame) -> None:
    ev = ROOT / "evidence"
    quota[["cell_id", "target"]].to_csv(ev / "quota.csv", index=False, encoding="utf-8", lineterminator="\n")
    obs[["sample_id", "cell_id", "scene_id"]].to_csv(ev / "observations.csv", index=False, encoding="utf-8",
                                                     lineterminator="\n")
    p = pairs.copy()
    for c in ["grouped", "near_duplicate"]:
        p[c] = p[c].map(lambda v: "true" if v else "false")
    p[["left_id", "right_id", "grouped", "near_duplicate", "reference"]].to_csv(
        ev / "pairs.csv", index=False, encoding="utf-8", lineterminator="\n")


def write_submission(cfg: dict, th: dict, proposed: str, n_pairs: int) -> None:
    path = ROOT / "submission.json"
    sub = json.loads(path.read_text(encoding="utf-8"))
    axes = [a for m in cfg["matrices"].values() for a in m["axes"]]
    sub["status"] = cfg["status"]
    sub["protocol"] = {
        "pool": cfg["pool_name"],
        "evaluation_unit": "scene",
        "baseline": {"name": "B0: đếm ảnh trước khi gộp (mỗi ảnh = 1 cảnh)", "seed": None},
        "proposed": {"name": f"{proposed}: gộp ảnh gần trùng, đếm cảnh sau khi gộp", "seed": cfg["seed"]},
        "split_rule": (f"Chia 24 video thành dev/test 12/12 theo video, phân tầng theo tổ hợp nhãn gốc "
                       f"(timeofday, weather), seed {cfg['seed']}. Ngưỡng chọn trên dev (F1 theo cặp cao nhất), "
                       "báo kết quả trên test; ma trận độ phủ tính trên toàn bộ 109 ảnh."),
        "verification_rule": (f"Cảnh thật = mã video BDD100K (1 video = 1 chuỗi khung liên tiếp). "
                              f"Kiểm bằng mắt {n_pairs} cặp chia 4 tầng, lọc trước bằng DINOv2 + 3 cặp ngẫu nhiên "
                              "đối chứng mỗi tầng, kiểm mù qua ứng dụng Streamlit, nhiều người kiểm, Cohen's kappa."),
        "scene_basis": "verified",
        "coverage_axes": axes,
        "grouping_rule": (f"Đồ thị gần trùng + thành phần liên thông. P1 pHash 64 bit Hamming <= {th['P1']:g}; "
                          f"P2 DINOv2 ViT-S/14 cosine distance <= {th['P2']:g}; "
                          f"P3 pHash <= {th['P3'][0]:g} HOẶC DINOv2 <= {th['P3'][1]:g}. "
                          "Thuật toán không dùng mã video."),
    }
    path.write_text(json.dumps(sub, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
