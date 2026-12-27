"""Exercise the real simulator CLI parser and result format without Isaac Lab."""

import contextlib
import io
import json
import runpy
import sys
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, mock_open, patch

import records
from trace_plan import compare, main, plan

HERE = Path(__file__).resolve().parent
PARSER = runpy.run_path(str(HERE.parent / "scripts/utils/parser.py"))[
    "setup_eval_parser"
]


class Recording(unittest.TestCase):
    def setUp(self):
        parser = PARSER()
        parser.add_argument("--enable_cameras", action="store_true")
        parser.add_argument("--headless", action="store_true")
        parser.add_argument("--device")
        self.args = parser.parse_args(plan("act", episodes=2)["argv"][3:])
        self.meta = {
            "policy": "act",
            "dataset": "mini",
            "dataset_revision": "v1",
            "simulator": "mock",
            "checkpoint": "mock-1",
            "revision": "test",
        }
        self.groups = [
            {"garment_name": name, "metrics": [{"success": True}, {"success": False}]}
            for name in ("one", "two")
        ]

    def test_existing_commands_do_not_require_metadata(self):
        self.assertIsNone(records.load_metadata(self.args))
        self.assertEqual(self.args.num_episodes, 2)
        self.assertEqual(self.args.device, "cpu")

    def test_provenance_before_launch(self):
        args = self.args
        args.result_json = "new.json"
        with self.assertRaises(ValueError):
            records.load_metadata(args)
        args.run_metadata = "info.json"
        with (
            patch.object(Path, "exists", return_value=False),
            patch.object(Path, "read_text", return_value=json.dumps(self.meta)),
            patch.object(records, "revision", return_value="test"),
        ):
            self.assertEqual(records.load_metadata(args), self.meta)
            args.use_random_seed = True
            with self.assertRaises(ValueError):
                records.load_metadata(args)

    def test_past_runs_are_preserved(self):
        self.args.result_json = str(HERE / "examples/act.json")
        self.args.run_metadata = "info.json"
        with self.assertRaises(ValueError):
            records.load_metadata(self.args)

    def test_record_can_be_compared(self):
        self.args.result_json = "new.json"
        with (
            patch.object(Path, "read_text", return_value="one\n\ntwo\n"),
            patch.object(Path, "open", mock_open()) as out,
        ):
            record = records.save_record(self.args, self.meta, self.groups)
            out.assert_called_once_with("x", encoding="utf-8")
            self.assertEqual(json.loads(out().write.call_args.args[0]), record)
        self.assertEqual((record["successes"], record["episodes"]), (2, 4))
        self.assertFalse(record["synthetic"])
        self.assertEqual(compare(record, record)["right_minus_left_pp"], 0.0)
        for field, changed in (("release_sha256", "a" * 64), ("step_hz", 30)):
            with self.assertRaises(ValueError):
                compare(record, dict(record, **{field: changed}))

    def test_reject_partial_and_misordered_runs(self):
        self.args.result_json = "new.json"
        with (
            patch.object(Path, "read_text", return_value="one\ntwo"),
            patch.object(Path, "open", mock_open()) as out,
        ):
            for groups in (self.groups[::-1], self.groups[:1]):
                with self.assertRaises(ValueError):
                    records.save_record(self.args, self.meta, groups)
            self.groups[0]["metrics"].pop()
            with self.assertRaises(ValueError):
                records.save_record(self.args, self.meta, self.groups)
            out.assert_not_called()

    def test_failure_reaches_shell_after_cleanup(self):
        import importlib.util

        names = [
            "isaaclab",
            "isaaclab.app",
            "scripts",
            "scripts.utils",
            "scripts.utils.common",
            "scripts.utils.parser",
            "scripts.utils.evaluation",
            "lehome",
            "lehome.tasks",
            "lehome.tasks.bedroom",
            "lehome.utils.logger",
            "robotrace",
            "robotrace.records",
        ]
        modules = {n: ModuleType(n) for n in names}
        modules["robotrace.records"] = records
        modules["isaaclab.app"].AppLauncher = Mock()
        modules["lehome.utils.logger"].get_logger = Mock()
        modules["scripts.utils.parser"].setup_eval_parser = PARSER
        common = modules["scripts.utils.common"]
        app = object()
        common.launch_app_from_args = Mock(return_value=app)
        common.close_app = Mock()
        modules["scripts.utils.evaluation"].eval = Mock(
            side_effect=RuntimeError("failed run")
        )
        spec = importlib.util.spec_from_file_location(
            "scripts.eval", HERE.parent / "scripts/eval.py"
        )
        module = importlib.util.module_from_spec(spec)
        with (
            patch.dict(sys.modules, modules),
            patch.object(sys, "argv", ["eval.py"]),
            patch("multiprocessing.get_start_method", return_value="spawn"),
        ):
            spec.loader.exec_module(module)
            with self.assertRaisesRegex(RuntimeError, "failed run"):
                module.main()
        common.close_app.assert_called_once_with(app)

    def test_strict_asset_check(self):
        err = io.StringIO()
        with (
            patch.object(Path, "is_file", return_value=False),
            contextlib.redirect_stderr(err),
            self.assertRaises(SystemExit) as exc,
        ):
            main(["plan", "act", "--require-files"])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("Top_Long/Top_Long.txt", err.getvalue())


if __name__ == "__main__":
    unittest.main()
