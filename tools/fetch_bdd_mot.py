"""Download a small BDD100K MOT val subset for Day 16 - De D.

Random 3-6 CONTIGUOUS frames per video sequence, spread over 24 sequences so
that the coverage cells (weather x timeofday) stay diverse. Contiguous frames
of a 5 Hz video are genuine near-duplicates - which is exactly what De D
measures. `video` id = scene_id (verified ground truth, straight from the
dataset).

Source : dronefreak/BDD100K-MOT (repack of BDD100K MOT 2020, val split)
License: BDD100K data license (non-commercial research/education)
Metadata (weather/timeofday/scene) joined from dgural/bdd100k samples.json
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import csv
import io
import json
import os
import random
import time

import requests
from PIL import Image

REPO = "dronefreak/BDD100K-MOT"
CDN = f"https://huggingface.co/datasets/{REPO}/resolve/main/"
API = f"https://huggingface.co/api/datasets/{REPO}/tree/main/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
IMG = os.path.join(OUT, "images")
N_SEQ = 24          # how many video sequences to sample from
MIN_F, MAX_F = 3, 6 # random frames per sequence
SEED = 16
WORKERS = 24

os.makedirs(IMG, exist_ok=True)
sess = requests.Session()
sess.mount("https://", requests.adapters.HTTPAdapter(pool_connections=32, pool_maxsize=64))
sess.headers["User-Agent"] = "day16-lab/1.0"


def tree(path):
    r = sess.get(API + path, params={"limit": 1000}, timeout=60)
    r.raise_for_status()
    return r.json()


def get_bytes(path, tries=4):
    for i in range(tries):
        try:
            r = sess.get(CDN + path, timeout=60)
            if r.status_code == 200:
                return r.content
        except Exception:
            pass
        time.sleep(0.4 * (i + 1))
    raise RuntimeError(f"failed {path}")


def main():
    t0 = time.time()
    rng = random.Random(SEED)

    print("[1/4] MOT val metadata ...", flush=True)
    raw = get_bytes("data/metadata_validation.jsonl")
    recs = [json.loads(l) for l in raw.decode("utf-8", "replace").splitlines() if l.strip()]
    by_seq = collections.defaultdict(list)
    for x in recs:
        by_seq[x["video"]].append(x)
    print(f"      {len(recs)} frames / {len(by_seq)} seqs  ({time.time()-t0:.0f}s)", flush=True)

    print("[2/4] BDD100K attribute index ...", flush=True)
    from huggingface_hub import hf_hub_download
    p = hf_hub_download("dgural/bdd100k", "samples.json", repo_type="dataset")
    S = json.load(open(p, encoding="utf-8"))["samples"]

    def lab(x, k):
        v = x.get(k) or {}
        return v.get("label", "undefined") if isinstance(v, dict) else str(v)

    meta = {x["filepath"].split("/")[-1].rsplit(".", 1)[0]: x for x in S}
    print(f"      {len(meta)} videos  ({time.time()-t0:.0f}s)", flush=True)

    print("[3/4] picking sequences (round-robin over coverage cells) ...", flush=True)
    cells = collections.defaultdict(list)
    for q, v in by_seq.items():
        m = meta.get(q)
        if not m or len(v) < MAX_F:
            continue
        cell = (lab(m, "weather"), lab(m, "timeofday"))
        if cell[0] == "undefined" or cell[1] == "undefined":
            continue
        cells[cell].append(q)

    # round-robin over cells so the picked set spans many conditions
    order = sorted(cells)
    rng.shuffle(order)
    picked = []
    while len(picked) < N_SEQ:
        added = False
        for c in order:
            if cells[c]:
                picked.append((cells[c].pop(), c[0], c[1]))
                added = True
                if len(picked) >= N_SEQ:
                    break
        if not added:
            break

    print(f"      {len(picked)} sequences:")
    for q, w, t in picked:
        print(f"        {q}  {w:16s} x {t}")

    jobs = []
    for q, w, t in picked:
        sc = lab(meta[q], "scene")
        files = sorted(tree(f"data/images/track/val/{q}"), key=lambda z: z["path"])
        k = rng.randint(MIN_F, MAX_F)
        # take a CONTIGUOUS burst of k frames so they are genuine near-duplicates
        start = rng.randint(0, len(files) - k)
        for f in files[start:start + k]:
            jobs.append((q, w, t, sc, f["path"]))

    todo = [j for j in jobs if not os.path.exists(os.path.join(IMG, j[4].split("/")[-1]))]
    print(f"      {len(jobs)} target, {len(todo)} to download", flush=True)

    print(f"[4/4] downloading with {WORKERS} threads ...", flush=True)
    done = 0

    def one(job):
        nonlocal done
        q, w, t, sc, path = job
        fid = path.split("/")[-1]
        dst = os.path.join(IMG, fid)
        if not os.path.exists(dst):
            b = get_bytes(path)
            im = Image.open(io.BytesIO(b)).convert("RGB")
            im.save(dst, format="JPEG", quality=95)
        done += 1
        if done % 30 == 0:
            print(f"      {done}/{len(todo)}  ({time.time()-t0:.0f}s)", flush=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))

    rows = []
    for q, w, t, sc, path in jobs:
        fid = path.split("/")[-1]
        rows.append({"sample_id": fid, "path": f"images/{fid}", "scene_id": q,
                     "weather": w, "timeofday": t, "scene": sc})
    rows.sort(key=lambda r: r["sample_id"])

    cols = ["sample_id", "path", "scene_id", "weather", "timeofday", "scene"]
    with open(os.path.join(OUT, "metadata.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    print(f"\nDONE in {time.time()-t0:.0f}s -> {OUT}")
    print(f"  images: {len(rows)}   scenes: {len({r['scene_id'] for r in rows})}")
    for k, v in sorted(collections.Counter((r['weather'], r['timeofday']) for r in rows).items()):
        print(f"  {k[0]:16s} x {k[1]:10s} = {v} images")
    per = collections.Counter(r["scene_id"] for r in rows)
    print(f"  frames/scene: min={min(per.values())} max={max(per.values())}")


if __name__ == "__main__":
    main()
