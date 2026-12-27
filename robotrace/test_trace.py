import json
import unittest
from pathlib import Path

from trace_plan import POLICIES, check_path, compare, inspect_config, plan

HERE = Path(__file__).parent


class Plans(unittest.TestCase):
    def test_configs(self):
        for name, kind in POLICIES.items():
            with self.subTest(name=name):
                self.assertEqual(inspect_config(name)["policy"], kind)

    def test_contract(self):
        a = plan("act")
        self.assertEqual(a, plan("act"))
        self.assertEqual(a["argv"][a["argv"].index("--num_episodes") + 1], "5")
        self.assertIn(
            "outputs/train/act_top_long/checkpoints/last/pretrained_model", a["argv"]
        )
        self.assertEqual(len(a["config_sha256"]), 64)

    def test_invalid_plan(self):
        for kw in (
            {"seed": -1},
            {"episodes": 0},
            {"max_steps": 0},
            {"garment": "other"},
        ):
            with self.assertRaises(ValueError):
                plan("dp", **kw)

    def test_relative_paths(self):
        for path in ("../data", "/tmp/data", ""):
            with self.assertRaises(ValueError):
                check_path(path)

    def test_sample_comparison(self):
        a, b = [
            json.loads((HERE / "examples" / f"{n}.json").read_text())
            for n in ("act", "dp")
        ]
        self.assertEqual(compare(a, b)["right_minus_left_pp"], 20)
        self.assertEqual(compare(b, a)["right_minus_left_pp"], -20)
        self.assertTrue(compare(a, b)["synthetic"])

    def test_incompatible_runs(self):
        a = json.loads((HERE / "examples/act.json").read_text())
        for key, value in {
            "seed": 7,
            "dataset_revision": "v2",
            "episodes": 0,
            "max_steps": 100,
            "successes": 6,
            "garment": "pant_short",
            "simulator": "other",
            "synthetic": False,
            "checkpoint": "",
            "episodes_bool": True,
        }.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(
                    a, dict(a, **{"episodes" if key == "episodes_bool" else key: value})
                )


if __name__ == "__main__":
    unittest.main()
