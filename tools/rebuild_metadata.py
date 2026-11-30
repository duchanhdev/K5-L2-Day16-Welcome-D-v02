"""Rebuild data/metadata.csv from the already-downloaded frames + MOT val metadata."""
import collections
import csv
import json
import os

import requests
from huggingface_hub import hf_hub_download

ROOT = r"C:\Hanh\Lab\K5-L2-Day16-Welcome-D-v02"
IMG = os.path.join(ROOT, "data", "images")
OUT = os.path.join(ROOT, "data", "metadata.csv")
REPO = "dronefreak/BDD100K-MOT"

raw = requests.get(f"https://huggingface.co/datasets/{REPO}/resolve/main/data/metadata_validation.jsonl", timeout=300).content
recs = [json.loads(l) for l in raw.decode("utf-8", "replace").splitlines() if l.strip()]
frame_of = {(x["video"], x["file_name"].split("/")[-1]): x["frame"] for x in recs}

p = hf_hub_download("dgural/bdd100k", "samples.json", repo_type="dataset")
S = json.load(open(p, encoding="utf-8"))["samples"]


def lab(x, k):
    v = x.get(k) or {}
    return v.get("label", "undefined") if isinstance(v, dict) else str(v)


meta = {x["filepath"].split("/")[-1].rsplit(".", 1)[0]: x for x in S}

rows = []
for fid in sorted(os.listdir(IMG)):
    video = fid.rsplit("-", 1)[0]
    m = meta.get(video)
    rows.append({
        "sample_id": fid,
        "path": f"images/{fid}",
        "scene_id": video,
        "frame": frame_of.get((video, fid), ""),
        "weather": lab(m, "weather") if m else "undefined",
        "timeofday": lab(m, "timeofday") if m else "undefined",
        "scene": lab(m, "scene") if m else "undefined",
    })

cols = ["sample_id", "path", "scene_id", "frame", "weather", "timeofday", "scene"]
tmp = OUT + ".tmp"
with open(tmp, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
os.replace(tmp, OUT)

print("wrote", OUT, len(rows), "rows")
print("scenes:", len({r['scene_id'] for r in rows}))
per = collections.Counter(r["scene_id"] for r in rows)
print("frames/scene:", dict(sorted(collections.Counter(per.values()).items())))
for k, v in sorted(collections.Counter((r['weather'], r['timeofday']) for r in rows).items()):
    print(f"  {k[0]:16s} x {k[1]:10s} = {v}")
