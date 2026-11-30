"""python -m unittest discover -s tests -v"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from nearcov import coverage, data, evaluate, grouping, labels

CFG_M1 = {"axes": {
    "thoi_diem": {"source": "timeofday", "values": ["ngay", "dem"],
                  "map": {"daytime": "ngay", "night": "dem", "dawn/dusk": "dem"}},
    "thoi_tiet": {"source": "weather", "values": ["quang", "mua", "suong"],
                  "map": {"clear": "quang", "overcast": "quang", "partly cloudy": "quang", "rainy": "mua",
                          "foggy": "suong"}}}}


class TestGrouping(unittest.TestCase):
    def test_components_chain(self):
        adj = np.zeros((4, 4), bool)
        adj[0, 1] = adj[1, 2] = True
        lab = grouping.components(adj | adj.T)
        self.assertEqual(len({lab[0], lab[1], lab[2]}), 1)
        self.assertNotEqual(lab[0], lab[3])

    def test_pair_metrics(self):
        m = evaluate.pair_metrics([0, 0, 0, 1], ["a", "a", "b", "b"])
        self.assertEqual((m["tp"], m["cap_da_gop"], m["cap_that"]), (1, 3, 2))
        self.assertEqual((m["cum_gop_sai"], m["canh_bi_tach"]), (1, 1))

    def test_threshold_tie_picks_smallest(self):
        Dh = np.array([[0, 2, 20], [2, 0, 20], [20, 20, 0]])
        De = np.array([[0, .1, .9], [.1, 0, .9], [.9, .9, 0]])
        cfg = {"threshold_search": {"phash": [0, 10, 1], "dinov2": [0, .5, .05]}}
        th, _ = evaluate.select_thresholds(Dh, De, ["v1", "v1", "v2"], np.arange(3), cfg)
        self.assertEqual(th["P1"], 2.0)          # 2..10 đều F1=1 -> lấy 2
        self.assertAlmostEqual(th["P2"], 0.1)


class TestData(unittest.TestCase):
    def test_assign_cells_mapping(self):
        df = pd.DataFrame({"timeofday": ["dawn/dusk", "daytime", "night"],
                           "weather": ["overcast", "snowy", "rainy"], "video_id": ["a", "b", "c"]})
        cells = data.assign_cells(df, "m1", CFG_M1).tolist()
        self.assertEqual(cells, ["m1_dem_quang", "unknown", "m1_dem_mua"])

    def test_occlusion_axis(self):
        m2 = {"axes": {"goc_camera": {"constant": "truoc", "values": ["truoc", "ben"]},
                       "che_khuat": {"source": "occlusion", "values": ["it", "nang"]}}}
        df = pd.DataFrame({"video_id": ["a", "b"]})
        self.assertEqual(data.assign_cells(df, "m2", m2, {"a": "nang"}).tolist(), ["m2_truoc_nang", "unknown"])

    def test_split_by_video_stratified(self):
        df = pd.DataFrame({"video_id": list("aabbccdd"), "timeofday": ["x"] * 4 + ["y"] * 4,
                           "weather": ["w"] * 8})
        roles = data.split_dev_test(df, 16)
        self.assertEqual(sorted(roles.values()), ["dev", "dev", "test", "test"])
        self.assertEqual({roles["a"], roles["b"]}, {"dev", "test"})   # mỗi tổ hợp chia đều


class TestCoverage(unittest.TestCase):
    def test_verdicts(self):
        self.assertEqual(coverage.verdict(9, 2, 4), "bi_che")
        self.assertEqual(coverage.verdict(3, 2, 4), "thieu")
        self.assertEqual(coverage.verdict(0, 0, 4), "trong")
        self.assertEqual(coverage.verdict(9, 4, 4), "du")

    def test_table_and_plan(self):
        df = pd.DataFrame({"cell": ["c1"] * 9 + ["unknown"], "video_id": list("aaaaabbbbz"), "_a": [0] * 10})
        q = pd.DataFrame({"cell_id": ["c1", "c2"], "target": [4, 4]})
        cov = coverage.coverage_table(df, "cell", q, algo_col="_a").set_index("cell_id")
        self.assertEqual(cov.at["c1", "ket_luan"], "bi_che")
        self.assertEqual(cov.at["c1", "ket_luan_neu_dem_anh"], "du")
        self.assertEqual(cov.at["c2", "ket_luan"], "trong")
        self.assertIn("unknown", cov.index)
        plan = coverage.collection_plan(cov.reset_index()).set_index("cell_id")
        self.assertEqual(plan.at["c1", "can_them_canh"], 2)
        self.assertEqual(plan.index[0], "c2")                         # ô trống ưu tiên trước


class TestLabels(unittest.TestCase):
    def test_consolidate_and_final(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(labels, "LABELS", Path(d)):
            for who, labs in [("an", ["true", "true", "false"]), ("binh", ["true", "false", "unsure"])]:
                for pid, lab in zip(["P01", "P02", "P03"], labs):
                    labels.save_label("pairs", who, {"pair_id": pid, "left_id": "x", "right_id": "y"}, lab)
            c = labels.consolidate("pairs").set_index("pair_id")
            self.assertEqual(c.at["P01", "cach_chot"], "dong_thuan")
            self.assertEqual(c.at["P02", "label"], "tranh_chap")
            self.assertEqual(c.at["P03", "label"], "false")             # 'unsure' không tính phiếu
            labels.save_final("pairs", "P02", "true", "an")
            self.assertEqual(labels.consolidate("pairs").set_index("pair_id").at["P02", "label"], "true")
            k = labels.kappa_table("pairs")
            self.assertEqual(k.iloc[0]["dong_y"], "1/3")


if __name__ == "__main__":
    unittest.main()
