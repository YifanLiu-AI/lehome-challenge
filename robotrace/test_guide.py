"""Check examples against real CLI arguments and the simulator's observation keys."""

import ast
import contextlib
import io
import json
import re
import runpy
import shlex
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

from trace_plan import ROOT, as_markdown, check_path, compare, main, plan, read_result

HERE = Path(__file__).resolve().parent
GUIDE = (ROOT / "docs/policy_eval.md").read_text(encoding="utf-8")


class ReaderExamples(unittest.TestCase):
    def test_demo_matches_homepage(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            main(["demo"])
        text = output.getvalue()
        self.assertIn("Synthetic example", text)
        self.assertIn("+20 percentage points", text)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cells = [line for line in text.splitlines() if line.startswith("|")]
        self.assertEqual(len(cells), 4)
        for line in cells:
            self.assertIn(line, readme)

    def test_markdown_preserves_table(self):
        a = read_result(HERE / "examples/act.json")
        b = dict(a, revision="new", policy="test\nA|B")
        text = as_markdown(compare(a, b))
        self.assertIn("different code revisions", text)
        self.assertIn("test A&#124;B", text)
        self.assertNotIn("A|B", text)

    def test_json_stays_the_default(self):
        args = [str(HERE / "examples" / name) for name in ("act.json", "dp.json")]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            main(["compare", *args])
        self.assertEqual(json.loads(output.getvalue())["right_minus_left_pp"], 20)

    def test_episode_budget(self):
        with (
            patch("trace_plan.release_file", return_value=HERE / "examples/act.json"),
            patch.object(
                Path, "read_text", return_value="blue\n\nwhite\nolive\nsand\n"
            ),
        ):
            p = plan("act", episodes=5)
            self.assertEqual(p["garment_count"], 4)
            self.assertEqual(p["total_episodes"], 20)
        with patch("trace_plan.release_file", return_value=HERE / "unused.txt"):
            self.assertIsNone(plan("act")["total_episodes"])
        with (
            patch("trace_plan.release_file", return_value=HERE / "examples/act.json"),
            patch.object(Path, "read_text", return_value="\n"),
            self.assertRaisesRegex(ValueError, "empty"),
        ):
            plan("act")

    def test_invalid_inputs(self):
        for keyword in ("episodes", "max_steps", "seed"):
            with self.subTest(keyword=keyword), self.assertRaises(ValueError):
                plan("act", **{keyword: True})
        for path in (r"C:\work\demo", r"..\folder", " ", ".", " data"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                check_path(path)

    def test_evaluation_command(self):
        command = re.search(
            r"```bash\n(python -m scripts\.eval.*?)\n```", GUIDE, re.DOTALL
        )[1]
        tokens = shlex.split(command.replace("\\\n", " "))
        parser = runpy.run_path(str(ROOT / "scripts/utils/parser.py"))[
            "setup_eval_parser"
        ]()
        for flag in ("--enable_cameras", "--headless"):
            parser.add_argument(flag, action="store_true")
        parser.add_argument("--device")
        self.assertEqual(tokens[:3], ["python", "-m", "scripts.eval"])
        self.assertEqual(
            parser.parse_args(tokens[3:]), parser.parse_args(plan("act")["argv"][3:])
        )

    def test_observations_and_registry(self):
        source = ROOT / "source/lehome/lehome/tasks/bedroom/garment_bi_v2.py"
        module = ast.parse(source.read_text(encoding="utf-8"))
        method = next(
            n
            for n in ast.walk(module)
            if isinstance(n, ast.FunctionDef) and n.name == "_get_observations"
        )
        fields = {
            key.value
            for d in ast.walk(method)
            if isinstance(d, ast.Dict)
            for key in d.keys
            if isinstance(key, ast.Constant)
            and str(key.value).startswith("observation.")
        }
        self.assertEqual(len(fields), 5)
        for key in fields:
            self.assertIn("`" + key + "`", GUIDE)
        snippet = re.search(r"```python\n(.*?)\n```", GUIDE, re.DOTALL)[1]
        code = ast.parse(snippet)
        cls = next(node for node in code.body if isinstance(node, ast.ClassDef))
        self.assertIn(f"--policy_type {cls.decorator_list[0].args[0].value}", GUIDE)
        self.assertIn(f"import {cls.name}", GUIDE)

    def test_local_document_links(self):
        paths = [ROOT / "README.md", HERE / "README.md", *(ROOT / "docs").glob("*.md")]
        for doc in paths:
            for target in re.findall(
                r"\]\(([^)\s]+)\)", doc.read_text(encoding="utf-8")
            ):
                url = urlsplit(target)
                if url.scheme or url.netloc or not url.path:
                    continue
                dest = (doc.parent / unquote(url.path)).resolve()
                self.assertTrue(
                    dest.is_relative_to(ROOT) and dest.exists(), (doc.name, target)
                )
