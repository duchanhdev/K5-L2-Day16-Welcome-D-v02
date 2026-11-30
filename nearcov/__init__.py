"""nearcov - Đề D: tìm lỗ hổng độ phủ bị che bởi ảnh gần trùng."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
LABELS = ROOT / "labels"
REPORTS = ROOT / "reports"


def load_config(path: str | Path = ROOT / "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)
