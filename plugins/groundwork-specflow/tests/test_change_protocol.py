"""Discoveries flow upstream only through an explicit, logged, re-approved amendment; downstream is then re-verified."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_check import CheckBase, check
from test_flow import ca, denied


class ChangeProtocol(CheckBase):
    def code(self):
        return self.api / "src" / "x.py"

    def amend_spec(self, note=None, text="\nFR-1 now means exact, unrounded.\n"):
        p = self.fdir / "spec.md"
        body = p.read_text(encoding="utf-8") + text
        if note:
            if not re.search(r"^## Changes\b", body, re.MULTILINE):
                body = body.rstrip() + "\n\n## Changes\n"
            body = body.rstrip() + f"\n- 2026-09-30: {note}\n"
        p.write_text(body, encoding="utf-8")
        return p

    def test_first_approval_needs_no_changelog(self):
        self.assertFalse(
            re.search(
                r"^## Changes\b",
                (self.fdir / "spec.md").read_text(encoding="utf-8"),
                re.MULTILINE,
            )
        )
        self.assertFalse(denied(self.api, self.code())[0])

    def test_reapproval_without_explanation_is_refused(self):
        p = self.amend_spec()
        r = ca(self.api, "approve", str(p), "--as", "lead")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("## Changes", r.stderr + r.stdout)
        self.assertIn("what changed and why", r.stderr + r.stdout)

    def test_reapproval_with_explanation_is_accepted_and_each_change_needs_its_own_line(
        self,
    ):
        p = self.amend_spec(
            "FR-1 means the exact, unrounded payment (found while planning; user chose this reading)"
        )
        self.assertEqual(ca(self.api, "approve", str(p), "--as", "lead").returncode, 0)
        p.write_text(
            p.read_text(encoding="utf-8") + "\nAnother tweak.\n", encoding="utf-8"
        )  # changed again, no new line
        self.assertNotEqual(
            ca(self.api, "approve", str(p), "--as", "lead").returncode, 0
        )
        p.write_text(
            p.read_text(encoding="utf-8").rstrip()
            + "\n- 2026-10-01: clarified the empty-result case\n",
            encoding="utf-8",
        )
        self.assertEqual(ca(self.api, "approve", str(p), "--as", "lead").returncode, 0)

    def test_a_numbered_or_differently_written_changes_section_counts(self):
        # #17: the dated line was written, but under a heading the engine did not read.
        p = self.fdir / "spec.md"
        p.write_text(
            p.read_text(encoding="utf-8").rstrip()
            + "\n\n## 10. Changes\n\n1. 2026-12-04: FR-1 now rounds to the cent (user chose this)\n",
            encoding="utf-8",
        )
        r = ca(self.api, "approve", str(p), "--as", "lead")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_refusal_says_what_it_counted_and_what_changed(self):
        p = self.amend_spec(text="\n- **FR-9**: a new rule nobody logged\n")
        r = ca(self.api, "approve", str(p), "--as", "lead")
        self.assertNotEqual(r.returncode, 0)
        out = r.stderr + r.stdout
        self.assertIn("It has no Changes section", out)
        self.assertIn("changed since the approved version (kept at approval)", out)
        self.assertIn("FR-9", out)

    def test_changes_entries_are_counted_however_they_are_written(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
        import groundwork_core as C

        for text, n in (
            ("## Changes\n- 2026-01-01: a\n- 2026-01-02: b\n", 2),
            ("## 10. Changes\n1. 2026-01-01: a\n", 1),
            ("### Changelog\n| Date | What |\n| --- | --- |\n| 2026-01-01 | a |\n", 1),
            ("## Changes\n### 2026-01-01\nFR-1 changed.\n## Next\n- x\n", 1),
            ("## Changes\n_None yet._\n<!-- - 2026-01-01: example -->\n", 0),
            ("## Changes\n- 2026-01-01: a\n## 2. Other\n- not a change\n", 1),
            ("No section here.\n- 2026-01-01: a\n", 0),
            # a subsection that merely starts with the word is not the Changes section
            ("### Changes to the API\n- new field\n## Changes\n- 2026-01-01: a\n", 1),
        ):
            self.assertEqual(C.changes_count(text), n, text)
        noted = C.append_change_note(
            "## Requirements\n### Changes to the API\n- x\n\n## Changes\n\n- 2026-01-01: a\n",
            "b",
        )
        self.assertLess(noted.index("## Changes\n"), noted.index(": b"))

    def test_after_the_spec_changes_downstream_must_be_reverified_before_code(self):
        self.assertFalse(denied(self.api, self.code())[0])
        p = self.amend_spec("FR-1 reworded (found while planning)")
        ca(self.api, "approve", str(p), "--as", "lead")  # human re-approved
        d, why = denied(self.api, self.code())
        self.assertTrue(d)
        self.assertIn("earlier version of the spec", why)
        self.assertIn("plan-sync", why)
        self.assertEqual(ca(self.api, "plan-sync").returncode, 0)
        self.assertFalse(denied(self.api, self.code())[0])

    def test_check_reports_pinned_to_old_spec_as_error_and_unpinned_as_warning(self):
        p = self.amend_spec("reworded")
        ca(self.api, "approve", str(p), "--as", "lead")
        code, ids, _ = check(self.ws)
        self.assertIn("GW037", ids)
        self.assertEqual(code, 1)
        ca(self.api, "plan-sync")
        self.assertNotIn("GW037", check(self.ws)[1])
        pl = self.fdir / "plan.md"
        pl.write_text(
            re.sub(
                r"^spec_version:.*$",
                "spec_version:",
                pl.read_text(encoding="utf-8"),
                flags=re.MULTILINE,
            ),
            encoding="utf-8",
        )  # unpin it
        self.assertIn("GW036", check(self.ws)[1])

    def test_plan_sync_refuses_an_unapproved_spec(self):
        self.amend_spec("reworded")  # edited, not re-approved
        r = ca(self.api, "plan-sync")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("APPROVED", r.stderr + r.stdout)

    def test_status_shows_the_sync_step(self):
        p = self.amend_spec("reworded")
        ca(self.api, "approve", str(p), "--as", "lead")
        self.assertIn("earlier version of the spec", ca(self.api, "status").stdout)


if __name__ == "__main__":
    unittest.main()


class HandoverCheck(CheckBase):
    def finish_tasks(self):
        p = self.fdir / "tasks.md"
        p.write_text(
            re.sub(r"- \[[ ~]\]", "- [x]", p.read_text(encoding="utf-8")),
            encoding="utf-8",
        )

    def test_finished_work_without_a_handover_warns_and_a_filled_one_clears_it(self):
        self.assertNotIn("GW038", check(self.ws)[1])  # tasks not all done yet
        self.finish_tasks()
        self.assertIn("GW038", check(self.ws)[1])
        (self.fdir / "handover.md").write_text("# Handover\n[TODO]\n", encoding="utf-8")
        self.assertIn("GW038", check(self.ws)[1])  # unfinished
        (self.fdir / "handover.md").write_text("# Handover\nDone.\n", encoding="utf-8")
        self.assertNotIn("GW038", check(self.ws)[1])

    def test_a_repo_root_handover_warns(self):
        self.assertNotIn("GW039", check(self.ws)[1])
        (self.api / "HANDOVER.md").write_text("# old\n", encoding="utf-8")
        self.assertIn("GW039", check(self.ws)[1])
