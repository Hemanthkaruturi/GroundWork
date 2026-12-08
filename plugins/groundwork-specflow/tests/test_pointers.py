"""Code map pointers (STANDARD.md §5g): each request is told where in the code to look first."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import groundwork_pointers as PT
from test_flow import Base, ca, git_init


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class Pointers(Base):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        git_init(self.repo)
        write(self.repo, "lib/billing/invoice.py", "import stripe\n")
        write(self.repo, "lib/billing/refund_policy.py", "x = 1\n")
        write(self.repo, "lib/store/db.py", "import psycopg\n")
        write(self.repo, "lib/store/orders.py", "x = 1\n")
        write(self.repo, "web/dist/app.min.js", "x\n")
        write(self.repo, "tests/test_invoice.py", "import requests\n")
        ca(self.repo, "codemap")
        m = self.repo / "CODEMAP.md"
        m.write_text(
            m.read_text(encoding="utf-8").replace(
                "| `lib/billing` | — | 2 | [TODO: what this folder holds] |",
                "| `lib/billing` | — | 2 | invoices and refunds for customers |",
            ),
            encoding="utf-8",
        )

    def prompt(self, text):
        r = ca(
            self.repo,
            "prompt-reminder",
            stdin=json.dumps({"cwd": str(self.repo), "prompt": text}),
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]

    def test_a_request_names_the_matching_folder_and_file(self):
        ctx = self.prompt("The refund amount is wrong for partial refunds")
        self.assertIn("CODE MAP POINTERS", ctx)
        self.assertIn("`lib/billing/` holds invoices and refunds for customers", ctx)
        self.assertIn("`lib/billing/refund_policy.py`", ctx)
        self.assertNotIn("lib/store", ctx.split("CODE MAP POINTERS")[1].split(".")[0])

    def test_an_outside_system_points_at_its_callers(self):
        found = PT.pointers(self.repo, "add a column to the database table")
        self.assertEqual(found[0], "database via psycopg: `lib/store/db.py`")

    def test_a_file_name_match_is_enough(self):
        found = PT.pointers(self.repo, "orders are saved twice after checkout")
        self.assertIn("`lib/store/orders.py`", found)

    def test_short_or_unmatched_prompts_get_nothing(self):
        self.assertNotIn("CODE MAP POINTERS", self.prompt("yes go ahead"))
        self.assertEqual(PT.pointers(self.repo, "what is the weather like today"), [])

    def test_build_output_is_never_a_pointer(self):
        found = PT.pointers(self.repo, "the app bundle is too large to load")
        self.assertFalse(any("app.min.js" in f for f in found), found)

    def test_no_map_no_pointers(self):
        (self.repo / "CODEMAP.md").unlink()
        self.assertEqual(PT.pointers(self.repo, "the refund amount is wrong"), [])

    def test_words_split_names_and_drop_filler(self):
        self.assertEqual(
            PT.words("Fix refundPolicy in the order_items files"),
            ["refund", "policy", "order", "item"],
        )


if __name__ == "__main__":
    unittest.main()
