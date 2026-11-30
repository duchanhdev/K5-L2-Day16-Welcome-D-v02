"""Một lệnh chạy cho đề D.

  python -m nearcov prepare      # GĐ 2-3: đặc trưng, chia dev/test, chọn ngưỡng, gộp, chọn ~40 cặp cần kiểm
  streamlit run labeling_app.py  # GĐ 4: nhóm gán nhãn cặp ảnh + mức che khuất
  python -m nearcov report       # GĐ 3-4: ma trận trước/sau, kiểm chứng, thu bù, xuất tệp nộp bài
  python -m nearcov all          # prepare + report
"""
from __future__ import annotations

import argparse
import json
import platform

import numpy as np
import pandas as pd

from . import ARTIFACTS, REPORTS, load_config
from . import coverage, data, evaluate, features, grouping, labels, report, sampling


def _md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        cells = []
        for v in r:
            if isinstance(v, float):
                cells.append("" if np.isnan(v) else str(int(v)) if v.is_integer() else f"{v:.3f}")
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def _load(cfg):
    df = data.load_samples(cfg)
    roles = data.split_dev_test(df, cfg["seed"])
    df["role"] = df.video_id.map(roles)
    f = features.compute_all(df, cfg)
    Dh = features.hamming_matrix(f["phash"])
    De = features.cosine_distance_matrix(f["emb"])
    return df, roles, f, Dh, De


def prepare(cfg: dict, resample: bool = False) -> None:
    ARTIFACTS.mkdir(exist_ok=True)
    df, roles, f, Dh, De = _load(cfg)
    dev = np.nonzero(df.role.eq("dev").to_numpy())[0]
    print(f"[data] {len(df)} ảnh, {df.video_id.nunique()} video; dev {len(dev)} ảnh / test {len(df) - len(dev)} ảnh")

    th, curve = evaluate.select_thresholds(Dh, De, df.video_id.to_numpy(), dev, cfg)
    curve.to_csv(ARTIFACTS / "threshold_curve_dev.csv", index=False, encoding="utf-8")
    cands = {"P1": "P1_phash", "P2": "P2_dinov2", "P3": "P3_phash_hoac_dinov2"}
    if cfg.get("proposed", "auto") == "auto":
        best = max(cands, key=lambda k: (round(th["dev_f1"][cands[k]], 6), -list(cands).index(k)))
    else:
        best = cfg["proposed"]
    methods = grouping.run_methods(Dh, De, f["md5"], df.video_id, th)
    proposed = next(m for m in methods if m.startswith(best))
    print(f"[thr] P1 pHash<={th['P1']:g} | P2 DINOv2<={th['P2']:g} | P3 {th['P3']} | F1 dev {th['dev_f1']}")
    print(f"[thr] phương pháp đề xuất (F1 dev cao nhất): {proposed}")

    clusters = pd.DataFrame({"sample_id": df.sample_id, **{m: lab for m, lab in methods.items()}})
    clusters.to_csv(ARTIFACTS / "clusters.csv", index=False, encoding="utf-8")
    state = {"thresholds": {"P1": th["P1"], "P2": th["P2"], "P3": list(th["P3"])}, "dev_f1": th["dev_f1"],
             "proposed": proposed, "roles": roles}
    (ARTIFACTS / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    rp = ARTIFACTS / "review_pairs.csv"
    pairs = sampling.sample_review_pairs(df, Dh, De, methods[proposed], cfg, cfg["seed"])
    if rp.exists() and not resample:
        old = pd.read_csv(rp)
        if set(zip(old.left_id, old.right_id)) != set(zip(pairs.left_id, pairs.right_id)):
            print("[warn] mẫu cặp mới khác mẫu đã có; GIỮ mẫu cũ để không mất nhãn (dùng --resample để thay)")
    else:
        pairs.to_csv(rp, index=False, encoding="utf-8")
        print(f"[review] {len(pairs)} cặp -> {rp}")
    sc = []
    for v, g in df.groupby("video_id"):
        fr = g.sort_values("frame")
        pick = fr.iloc[[0, len(fr) // 2, len(fr) - 1]]
        sc.append({"video_id": v, "n_frames": len(fr), "frames": ";".join(pick.path)})
    pd.DataFrame(sc).to_csv(ARTIFACTS / "scenes.csv", index=False, encoding="utf-8")
    print("[done] prepare xong. Tiếp theo: streamlit run labeling_app.py")


def report_cmd(cfg: dict) -> None:
    df, roles, f, Dh, De = _load(cfg)
    state = json.loads((ARTIFACTS / "state.json").read_text(encoding="utf-8"))
    th = {**state["thresholds"], "P3": tuple(state["thresholds"]["P3"])}
    proposed = state["proposed"]
    methods = grouping.run_methods(Dh, De, f["md5"], df.video_id, th)
    out = REPORTS
    out.mkdir(exist_ok=True)

    # ---- nhãn bằng mắt
    occ = labels.consolidate("occlusion")
    occ_map = dict(zip(occ.video_id, occ.label))
    occ_map = {k: v for k, v in occ_map.items() if v in ("it", "mot_phan", "nang")}
    pl = labels.consolidate("pairs")
    kappa_p, kappa_o = labels.kappa_table("pairs"), labels.kappa_table("occlusion")

    # ---- ô của 2 ma trận
    quota = data.quota_table(cfg)
    df["cell_m1"] = data.assign_cells(df, "m1", cfg["matrices"]["m1"])
    df["cell_m2"] = data.assign_cells(df, "m2", cfg["matrices"]["m2"], occ_map)

    covs = {}
    for mk in ("m1", "m2"):
        q = quota[quota.matrix == mk].drop(columns="matrix")
        d = df.assign(_algo=methods[proposed])
        covs[mk] = coverage.coverage_table(d, f"cell_{mk}", q, algo_col="_algo")
        covs[mk].to_csv(out / f"coverage_{mk}.csv", index=False, encoding="utf-8")
        report.heatmap(covs[mk][covs[mk].target.notna()], cfg["matrices"][mk], mk, out / f"coverage_{mk}.png")
    cov_all = pd.concat(covs.values(), ignore_index=True)
    plan = coverage.collection_plan(cov_all, cfg["plan"]["scenes_per_trip"])
    plan.to_csv(out / "collection_plan.csv", index=False, encoding="utf-8")

    # ---- so sánh phương pháp: cặp (test) + kết luận theo ô (toàn bộ)
    test = df.role.eq("test").to_numpy()
    rows = []
    for m, lab in methods.items():
        pm = evaluate.pair_metrics(lab[test], df.video_id[test])
        ok = tot = 0
        for mk in ("m1", "m2"):
            q = quota[quota.matrix == mk].drop(columns="matrix")
            c = coverage.coverage_table(df.assign(_a=lab), f"cell_{mk}", q, algo_col="_a")
            a, b = coverage.cell_verdict_accuracy(c)
            ok, tot = ok + a, tot + b
        pa = evaluate.pair_metrics(lab, df.video_id)   # toàn bộ: gồm cả cặp xuyên dev-test
        rows.append({"phuong_phap": m, "so_cum_toan_bo": len(np.unique(lab)),
                     "precision_test": evaluate.frac(pm["tp"], pm["cap_da_gop"]),
                     "recall_test": evaluate.frac(pm["tp"], pm["cap_that"]),
                     "f1_test": round(pm["f1"], 3),
                     "precision_toan_bo": evaluate.frac(pa["tp"], pa["cap_da_gop"]),
                     "recall_toan_bo": evaluate.frac(pa["tp"], pa["cap_that"]),
                     "cum_gop_sai_toan_bo": pa["cum_gop_sai"], "canh_bi_tach_toan_bo": pa["canh_bi_tach"],
                     "ket_luan_o_dung": evaluate.frac(ok, tot)})
    comp = pd.DataFrame(rows)
    comp.to_csv(out / "method_comparison.csv", index=False, encoding="utf-8")
    curve = pd.read_csv(ARTIFACTS / "threshold_curve_dev.csv")
    report.threshold_plot(curve, th, out / "threshold_dev.png")

    # ---- cặp kiểm bằng mắt
    rp = pd.read_csv(ARTIFACTS / "review_pairs.csv")
    rp = rp.merge(pl[["pair_id", "label", "cach_chot", "nguoi_kiem"]], on="pair_id", how="left")
    lab_p = methods[proposed]
    pos = dict(zip(df.sample_id, range(len(df))))
    rp["grouped"] = [bool(lab_p[pos[a]] == lab_p[pos[b]]) for a, b in zip(rp.left_id, rp.right_id)]
    refs = []
    for r in rp.itertuples():
        sheet = out / "pair_sheets" / f"{r.pair_id}_{r.left_id}__{r.right_id}.jpg"
        report.pair_sheet(r.left_path, r.right_path, f"{r.pair_id} | {r.stratum} | pHash={r.phash_dist} "
                          f"DINOv2={r.dinov2_dist} | grouped={r.grouped}", sheet)
        refs.append(sheet.relative_to(out.parent).as_posix())
    rp["reference"] = refs
    rp.to_csv(out / "pairs_review_full.csv", index=False, encoding="utf-8")
    done = rp[rp.label.isin(["true", "false"])].copy()
    done["near_duplicate"] = done.label.eq("true")

    # ---- xuất tệp nộp bài
    obs = pd.concat([df.assign(cell_id=df.cell_m1), df.assign(cell_id=df.cell_m2)])
    obs = obs.assign(scene_id=obs.video_id).sort_values(["sample_id", "cell_id"])
    report.write_manifest(df, f["md5"], roles, cfg["manifest"])
    report.write_evidence(quota, obs, done)
    report.write_submission(cfg, th, proposed, len(rp))

    # ---- tóm tắt
    def strata_tbl(d):
        if not len(d):
            return pd.DataFrame()
        g = d.groupby(["stratum", "selection"])
        return pd.DataFrame({"so_cap_da_kiem": g.size(), "gan_trung_that": g.near_duplicate.sum(),
                             "thuat_toan_gop": g.grouped.sum()}).reset_index()

    gp = done[done.grouped]
    ng = done[~done.grouped]
    s = {
        "n_anh": len(df), "n_canh_that": df.video_id.nunique(), "phuong_phap_de_xuat": proposed,
        "nguong": state["thresholds"], "f1_dev": state["dev_f1"],
        "n_cum_de_xuat": int(len(np.unique(lab_p))),
        "o_bi_che": cov_all.loc[cov_all.ket_luan == "bi_che", "cell_id"].tolist(),
        "o_trong": cov_all.loc[cov_all.ket_luan == "trong", "cell_id"].tolist(),
        "tong_thieu_dem_anh": int(np.nansum(cov_all.thieu_neu_dem_anh)),
        "tong_thieu_dem_canh": int(np.nansum(cov_all.thieu_neu_dem_canh)),
        "cap_da_kiem": f"{len(done)}/{len(rp)}",
        "precision_mau_kiem": evaluate.frac(int(gp.near_duplicate.sum()), len(gp)),
        "bo_sot_trong_mau": evaluate.frac(int(ng.near_duplicate.sum()), len(ng)),
        "mat_khop_gia_dinh_video": evaluate.frac(int((done.near_duplicate == done.same_video).sum()), len(done)),
        "canh_co_nhan_che_khuat": f"{len(occ_map)}/{df.video_id.nunique()}",
        "python": platform.python_version(),
    }
    (out / "summary.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    cols = ["cell_id", "target", "n_anh", "n_canh", "n_cum_thuat_toan", "thieu_neu_dem_anh",
            "thieu_neu_dem_canh", "ket_luan_neu_dem_anh", "ket_luan", "ket_luan_thuat_toan"]
    md = f"""# Báo cáo chạy - Đề D

- {s['n_anh']} ảnh, {s['n_canh_that']} cảnh thật (video). Phương pháp đề xuất: `{proposed}` -> {s['n_cum_de_xuat']} cụm.
- Ngưỡng (chọn trên dev): {s['nguong']} · F1 dev: {s['f1_dev']}
- Tổng thiếu nếu đếm ẢNH: {s['tong_thieu_dem_anh']} · nếu đếm CẢNH: **{s['tong_thieu_dem_canh']}**
- Ô bị che: **{', '.join(s['o_bi_che']) or 'không'}** · Ô trống: {', '.join(s['o_trong']) or 'không'}
- Cặp đã kiểm bằng mắt: {s['cap_da_kiem']} · precision trong mẫu: {s['precision_mau_kiem']} · bỏ sót trong mẫu: {s['bo_sot_trong_mau']}
- Nhãn mắt khớp giả định "cùng video = gần trùng": {s['mat_khop_gia_dinh_video']} · cảnh có nhãn che khuất: {s['canh_co_nhan_che_khuat']}

## So sánh phương pháp
Cặp: tập TEST (12 video chưa dùng để chọn ngưỡng) và TOÀN BỘ (gồm cặp xuyên dev-test - nơi lộ ra gộp sai giữa 2 tập).
Kết luận ô: 15 ô của 2 ma trận.

{_md(comp)}

## Ma trận 1 - {cfg['matrices']['m1']['title']}
{_md(covs['m1'][cols])}

## Ma trận 2 - {cfg['matrices']['m2']['title']}
{_md(covs['m2'][cols])}

## Kế hoạch thu bù
{_md(plan) if len(plan) else 'Không có ô thiếu.'}

## Mẫu kiểm bằng mắt theo tầng
{_md(strata_tbl(done)) if len(done) else 'Chưa có nhãn - chạy: streamlit run labeling_app.py'}

## Độ đồng thuận người kiểm
Cặp ảnh:
{_md(kappa_p) if len(kappa_p) else 'Chưa có >= 2 người kiểm.'}

Che khuất:
{_md(kappa_o) if len(kappa_o) else 'Chưa có >= 2 người kiểm.'}

Hình: coverage_m1.png, coverage_m2.png, threshold_dev.png · Cặp: pairs_review_full.csv, pair_sheets/
"""
    (out / "summary.md").write_text(md, encoding="utf-8")
    print(md)


def main() -> None:
    ap = argparse.ArgumentParser(prog="nearcov")
    ap.add_argument("cmd", choices=["prepare", "report", "all"])
    ap.add_argument("--config", default=None)
    ap.add_argument("--resample", action="store_true", help="lấy lại mẫu cặp cần kiểm (mất liên kết nhãn cũ)")
    a = ap.parse_args()
    cfg = load_config(a.config) if a.config else load_config()
    if a.cmd in ("prepare", "all"):
        prepare(cfg, a.resample)
    if a.cmd in ("report", "all"):
        report_cmd(cfg)


if __name__ == "__main__":
    main()
