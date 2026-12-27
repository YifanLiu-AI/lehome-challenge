"""The same outcomes must tell the same story in every output format."""

import copy
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from xml.etree import ElementTree

from records import release_file
from trace_plan import as_markdown, compare, main, read_result, render

EXAMPLES = Path(__file__).parent / "examples"


class GarmentChecks(unittest.TestCase):
    def setUp(self):
        self.a = read_result(EXAMPLES / "shirts-act.json")
        self.b = read_result(EXAMPLES / "shirts-dp.json")

    def test_regression_hidden_by_totals(self):
        result = compare(self.a, self.b)
        self.assertEqual(result["right_minus_left_pp"], 20)
        self.assertEqual([row["gain"] for row in result["garments"]], [-1, 3])
        text = as_markdown(result)
        self.assertIn("| Blue shirt | 3/5 | 2/5 | -1 |", text)
        self.assertIn("| Striped shirt | 1/5 | 4/5 | +3 |", text)
        self.assertEqual(compare(self.b, self.a)["garments"][0]["gain"], 1)

    def test_both_old_and_new_reports_can_be_read(self):
        del self.a["garments"]
        self.assertNotIn("garments", compare(self.a, self.b))

    def test_corrupt_breakdowns_never_appear_in_a_report(self):
        mutations = [
            lambda d: d["garments"].reverse(),
            lambda d: d["garments"][0]["outcomes"].pop(),
            lambda d: d.update(successes=3),
            lambda d: d["garments"][1]["outcomes"].__setitem__(0, 1),
            lambda d: d.update(garments=[]),
            lambda d: d["garments"][1].update(name="alternate"),
        ]
        for change in mutations:
            row = copy.deepcopy(self.a)
            change(row)
            with self.assertRaises(ValueError):
                compare(row, self.b)

    def test_custom_manifest_and_standard_release(self):
        self.assertEqual(
            release_file("data", "custom"), Path("data/Release/Release_test_list.txt")
        )
        self.assertEqual(
            release_file("data", "pant_long"),
            Path("data/Release/Pant_Long/Pant_Long.txt"),
        )

    def test_chart_is_the_actual_cli_output(self):
        output = io.StringIO()
        with redirect_stdout(output):
            main(
                [
                    "compare",
                    str(EXAMPLES / "shirts-act.json"),
                    str(EXAMPLES / "shirts-dp.json"),
                    "--format",
                    "svg",
                ]
            )
        self.assertEqual(
            output.getvalue(), (EXAMPLES / "shirts.svg").read_text(encoding="utf-8")
        )
        ElementTree.fromstring(output.getvalue())

    def test_policy_names_are_plain_text(self):
        text = render(compare(dict(self.a, policy="<name> & variant"), self.b))
        self.assertIn("&lt;name&gt; &amp; variant", text)
        self.assertNotIn("<name>", text)
        ElementTree.fromstring(text)
