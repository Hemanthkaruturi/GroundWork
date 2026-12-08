"""Decisions tied to code (STANDARD.md §4 ADR `touches`): an agent editing governed code is shown the decision."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import groundwork_decisions as AD
from test_check import check
from test_flow import Base, ca, git_init, hook


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class Touches(Base):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        git_init(self.repo)
        ca(self.repo, "init")
        write(self.repo, "lib/http/retry.py", "MAX_RETRIES = 4\n")
        write(self.repo, "lib/http/client.py", "x = 1\n")
        write(self.repo, "lib/money.py", "x = 1\n")
        r = ca(
            self.repo,
            "new-adr",
            "retries",
            "--title",
            "Keep retries at 4",
            "--retrospective",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.adr = self.repo / "DECISIONS" / "ADR-0001-retries.md"

    def set(self, touches, status="recorded"):
        t = self.adr.read_text(encoding="utf-8")
        t = t.replace("touches: []", f"touches: [{touches}]")
        t = t.replace("status: recorded", f"status: {status}")
        t = t.replace(
            "[TODO: what was chosen, in one or two sentences]",
            "Keep MAX_RETRIES at 4: ten retries can hold one call for over an hour.",
        )
        self.adr.write_text(t, encoding="utf-8")

    def edit(self, rel):
        o = hook(self.repo, "after-edit", {"file_path": str(self.repo / rel)})
        return (o or {}).get("additionalContext", "")

    def test_the_template_offers_touches(self):
        self.assertIn("touches: []", self.adr.read_text(encoding="utf-8"))

    def test_editing_governed_code_shows_the_decision(self):
        self.set("lib/http/")
        ctx = self.edit("lib/http/retry.py")
        self.assertIn(
            "`lib/http/retry.py` is governed by ADR-0001 (recorded): Keep retries at 4.",
            ctx,
        )
        self.assertIn("It says: Keep MAX_RETRIES at 4", ctx)
        self.assertIn("stop and ask the user", ctx)
        self.assertNotIn("ADR-0001", self.edit("lib/money.py"))

    def test_files_and_globs(self):
        self.set("lib/http/retry.py, lib/*.py")
        self.assertIn("ADR-0001", self.edit("lib/http/retry.py"))
        self.assertIn("ADR-0001", self.edit("lib/money.py"))
        self.assertNotIn("ADR-0001", self.edit("lib/http/client.py"))

    def test_only_settled_decisions_govern(self):
        for status in ("proposed", "superseded"):
            self.set("lib/http/", status=status)
            self.assertNotIn("ADR-0001", self.edit("lib/http/retry.py"), status)
            self.adr.write_text(
                self.adr.read_text(encoding="utf-8").replace(
                    f"status: {status}", "status: recorded"
                ),
                encoding="utf-8",
            )

    def test_a_touches_entry_that_names_nothing_is_reported(self):
        self.set("lib/http/, lib/gone.py, src/**/*.go")
        found = [f for f in check(self.repo)[2] if f["id"] == "GW133"]
        self.assertEqual(
            sorted(f["message"] for f in found),
            [
                "touches: lib/gone.py names nothing that exists",
                "touches: src/**/*.go names nothing that exists",
            ],
        )

    def test_covers(self):
        self.assertTrue(AD.covers("lib/http/", "lib/http/a/b.py"))
        self.assertTrue(AD.covers("lib/http", "lib/http/a.py"))
        self.assertFalse(AD.covers("lib/http", "lib/httpx/a.py"))
        self.assertTrue(AD.covers("lib/*.py", "lib/a.py"))
        self.assertTrue(AD.covers("src/**", "src/a/b.py"))


if __name__ == "__main__":
    unittest.main()
