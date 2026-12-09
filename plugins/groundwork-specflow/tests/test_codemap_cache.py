"""The code map's freshness probe (STANDARD.md §5g): an unchanged repo is not read again to know the map is current."""

import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import groundwork_codemap as M
from test_flow import ENV, Base, ca, git_init


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class Probe(Base):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        git_init(self.repo)
        write(self.repo, "lib/billing/invoice.py", "import stripe\n")
        ca(self.repo, "init")

    def test_an_unchanged_repo_reuses_the_fingerprint(self):
        self.assertTrue((self.repo / ".groundwork" / M.CACHE).is_file())
        with mock.patch.object(
            M, "facts", side_effect=AssertionError("read the code again")
        ):
            self.assertEqual(M.state(self.repo)[0], "unfinished")

    def test_any_change_reads_the_code_again(self):
        time.sleep(0.01)
        write(self.repo, "lib/email/send.py", "import smtplib\n")
        self.assertEqual(M.state(self.repo)[0], "outdated")
        ca(self.repo, "codemap")
        write(self.repo, "lib/billing/invoice.py", "import stripe\nimport redis\n")
        self.assertEqual(M.state(self.repo)[0], "outdated")

    def test_the_cache_stays_out_of_git(self):
        r = subprocess.run(
            ["git", "check-ignore", "-q", f".groundwork/{M.CACHE}"],
            cwd=self.repo,
            env=ENV,
            check=False,
        )
        self.assertEqual(r.returncode, 0)
        ignore = (
            (self.repo / ".groundwork" / ".gitignore")
            .read_text(encoding="utf-8")
            .split()
        )
        for line in ("active", "bypass.json", "discovery.json", M.CACHE):
            self.assertIn(line, ignore)

    def test_a_repo_without_groundwork_gets_no_cache_folder(self):
        other = self.root / "other"
        git_init(other)
        write(other, "a.py", "x = 1\n")
        M.write(other)
        self.assertEqual(M.state(other)[0], "unfinished")
        self.assertFalse((other / ".groundwork").exists())


if __name__ == "__main__":
    unittest.main()
