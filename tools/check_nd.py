import os, itertools, collections, json
import imagehash
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "data", "images")
import csv
meta = list(csv.DictReader(open(os.path.join(ROOT, "data", "metadata.csv"), encoding="utf-8")))
scene = {r["sample_id"]: r["scene_id"] for r in meta}

files = sorted(os.listdir(IMG))
H = {}
for f in files:
    with Image.open(os.path.join(IMG, f)) as im:
        H[f] = imagehash.phash(im.convert("RGB"), hash_size=8)

same, diff = [], []
for a, b in itertools.combinations(files, 2):
    d = int(H[a] - H[b])
    (same if scene[a] == scene[b] else diff).append((d, a, b))
same.sort(); diff.sort()
print("same-scene pairs:", len(same), " dist min/med/max:", same[0][0], same[len(same)//2][0], same[-1][0])
print("diff-scene pairs:", len(diff), " dist min/med/max:", diff[0][0], diff[len(diff)//2][0], diff[-1][0])

# per-scene consecutive distances
bys = collections.defaultdict(list)
for f in files:
    bys[scene[f]].append(f)
print("\nper scene (frames sorted by name):")
for s, fs in sorted(bys.items()):
    fs = sorted(fs)
    cons = [int(H[fs[i]] - H[fs[i+1]]) for i in range(len(fs)-1)]
    print(f"  {s}: n={len(fs)} consecutive dist min={min(cons)} max={max(cons)}")

# threshold sweep: TP = same-scene pair grouped, FP = diff-scene pair grouped
print("\nthreshold sweep (union-find):")
for th in (4, 6, 8, 10, 12, 14, 16):
    par = {f: f for f in files}
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    tp = fp = 0
    for d, a, b in same:
        if d <= th:
            tp += 1
            ra, rb = find(a), find(b)
            if ra != rb: par[ra] = rb
    for d, a, b in diff:
        if d <= th:
            fp += 1
            ra, rb = find(a), find(b)
            if ra != rb: par[ra] = rb
    print(f"  th={th:2d}  same-scene pairs caught {tp}/{len(same)}  diff-scene pairs wrongly merged {fp}")
