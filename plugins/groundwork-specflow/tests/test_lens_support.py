"""Tests for GroundWork Lens support: requests, named approvals, git-dated board, export, GW127-GW130."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_check import CheckBase, check
from test_flow import ENV, ca, fill

GENV = {
    **ENV,
    "GIT_COMMITTER_NAME": "Lead Person",
    "GIT_COMMITTER_EMAIL": "lead@example.com",
    "GIT_AUTHOR_NAME": "Lead Person",
    "GIT_AUTHOR_EMAIL": "lead@example.com",
}


def git_commit_all(
    repo: Path, msg: str, date_iso: str = "2026-10-01T12:00:00Z"
) -> None:
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=GENV)
    env = {
        **GENV,
        "GIT_AUTHOR_DATE": date_iso,
        "GIT_COMMITTER_DATE": date_iso,
    }
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", msg], check=True, env=env)


class RequestsAndAnswers(CheckBase):
    def test_feature_request_attach_answer_and_convert(self):
        fields_file = self.root / "feat.json"
        fields_file.write_text(
            json.dumps(
                {
                    "title": "Invoice Export CSV",
                    "requested_by": "Lead Person",
                    "need": "Finance needs CSV exports of invoices.",
                    "done_looks_like": "Clicking Export downloads CSV.",
                    "why_now": "Quarter close.",
                    "product_area": "Billing",
                }
            ),
            encoding="utf-8",
        )
        img = self.root / "mockup.png"
        img.write_bytes(b"\x89PNG\r\n\x1a\n")

        r = ca(
            self.api,
            "new-request",
            "--kind",
            "feature",
            "--fields",
            str(fields_file),
            "--attach",
            str(img),
            "--via",
            "lens",
            "--json",
        )
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        req_meta = json.loads(r.stdout)
        self.assertEqual(req_meta["id"], "REQ-0001")
        self.assertEqual(req_meta["status"], "new")
        self.assertEqual(len(req_meta["attachments"]), 1)

        req_path = self.ws / req_meta["path"]
        self.assertTrue(req_path.is_file())
        self.assertTrue((self.ws / req_meta["attachments"][0]).is_file())

        # Add open questions and mark status: questions
        txt = req_path.read_text(encoding="utf-8")
        txt = txt.replace("status: new", "status: questions")
        txt += (
            "\n## Questions for Lead Person\n\n"
            "1. Which delimiter?\n"
            "   - Comma\n"
            "   - Semicolon\n"
        )
        req_path.write_text(txt, encoding="utf-8")

        board_res = ca(self.ws, "board", "--json")
        self.assertEqual(board_res.returncode, 0, board_res.stderr)
        board_items = json.loads(board_res.stdout)
        req_board = [x for x in board_items if x["kind"] == "request"]
        self.assertEqual(len(req_board), 1)
        self.assertIn("questions", req_board[0]["state"])

        ans_file = self.root / "ans.json"
        ans_file.write_text(json.dumps({"Q1": "Comma"}), encoding="utf-8")
        ans_r = ca(
            self.api,
            "answer",
            "REQ-0001",
            "--fields",
            str(ans_file),
            "--who",
            "Lead Person",
            "--via",
            "lens",
            "--json",
        )
        self.assertEqual(ans_r.returncode, 0, ans_r.stderr + ans_r.stdout)
        ans_out = json.loads(ans_r.stdout)
        self.assertEqual(ans_out["status"], "interviewing")
        self.assertEqual(ans_out["answered"], 1)

        # Convert into RFC and verify backlink + monotonic numbering
        rfc_r = ca(
            self.api,
            "new-rfc",
            "invoice-csv",
            "--from-request",
            "REQ-0001",
        )
        self.assertEqual(rfc_r.returncode, 0, rfc_r.stderr)
        rfc_path = Path(rfc_r.stdout.strip())
        self.assertIn("from_request: REQ-0001", rfc_path.read_text(encoding="utf-8"))
        self.assertIn("status: converted", req_path.read_text(encoding="utf-8"))
        self.assertIn("converted_to: RFC-0002", req_path.read_text(encoding="utf-8"))

        # Converted requests stay off default board, appear with --all
        default_board = json.loads(ca(self.ws, "board", "--json").stdout)
        self.assertFalse(any(x["kind"] == "request" for x in default_board))
        all_board = json.loads(ca(self.ws, "board", "--all", "--json").stdout)
        self.assertTrue(
            any(x["kind"] == "request" and "REQ-0001" in x["ref"] for x in all_board)
        )

        # Create bug request and verify number advances to REQ-0002 -> new-bug --from-request
        bug_fields = self.root / "bug.json"
        bug_fields.write_text(
            json.dumps(
                {
                    "title": "Total off by one",
                    "requested_by": "Dev Two",
                    "expected": "Subtotal matches line items.",
                    "actual": "Adds $1 fee twice.",
                    "where_when": "Checkout page today.",
                    "severity": "high",
                }
            ),
            encoding="utf-8",
        )
        br = ca(
            self.api,
            "new-request",
            "--kind",
            "bug",
            "--fields",
            str(bug_fields),
            "--json",
        )
        self.assertEqual(br.returncode, 0, br.stderr)
        breq = json.loads(br.stdout)
        self.assertEqual(breq["id"], "REQ-0002")

        nb = ca(
            self.api,
            "new-bug",
            "total-off-by-one",
            "--from-request",
            "REQ-0002",
        )
        self.assertEqual(nb.returncode, 0, nb.stderr)
        bug_req_text = (self.ws / breq["path"]).read_text(encoding="utf-8")
        self.assertIn("status: converted", bug_req_text)
        self.assertIn(
            "from_request: REQ-0002",
            (self.api / "bugs" / "001-total-off-by-one.md").read_text(encoding="utf-8"),
        )


class NamedApprovalsAndFlags(CheckBase):
    def test_named_approvers_hash_via_change_note_and_json(self):
        # Create second RFC with named approvers
        r = ca(self.api, "new-rfc", "named-approvals")
        self.assertEqual(r.returncode, 0, r.stderr)
        rfc2 = Path(r.stdout.strip())
        fill(rfc2)
        self.edit(
            rfc2,
            lambda t: t.replace(
                "signoffs_required: 1\napprovers: []",
                "signoffs_required: 2\napprovers: [Lead Person, Dev Two]",
            ),
        )

        # Non-approver is rejected
        bad = ca(self.api, "approve", str(rfc2), "--who", "Outsider", "--json")
        self.assertNotEqual(bad.returncode, 0)
        bad_json = json.loads(bad.stdout)
        self.assertFalse(bad_json["ok"])
        self.assertIn("named approvers", bad_json["error"])

        # Export to read body_hash
        snap = json.loads(ca(self.api, "export", "--json").stdout)
        rfc2_item = next(i for i in snap["items"] if i["id"] == "RFC-0002")
        doc_info = rfc2_item["documents"][0]
        self.assertEqual(doc_info["approvers"], ["Lead Person", "Dev Two"])
        self.assertEqual(doc_info["still_needed"], ["Lead Person", "Dev Two"])
        h = doc_info["body_hash"]

        # Mismatched expect-hash fails
        mismatch = ca(
            self.api,
            "approve",
            str(rfc2),
            "--who",
            "lead@example.com",
            "--expect-hash",
            "0000deadbeef",
            "--json",
        )
        self.assertNotEqual(mismatch.returncode, 0)
        self.assertIn("changed", json.loads(mismatch.stdout)["error"])

        # First named approver via alias + --via lens + matching hash -> in-review
        ok1 = ca(
            self.api,
            "approve",
            str(rfc2),
            "--who",
            "lead@example.com",
            "--via",
            "lens",
            "--expect-hash",
            h,
            "--json",
        )
        self.assertEqual(ok1.returncode, 0, ok1.stdout + ok1.stderr)
        d1 = json.loads(ok1.stdout)
        self.assertTrue(d1["ok"])
        self.assertEqual(d1["state"], "in-review")
        self.assertEqual(d1["still_needed"], ["Dev Two"])

        # Status mentions WAITING ON YOU for RFC-0002
        st_out = ca(self.api, "status").stdout
        self.assertIn("WAITING ON YOU:", st_out)
        self.assertIn("Dev Two", st_out)

        # Second named approver signs without --via -> terminal parity omits 'via'
        ok2 = ca(self.api, "approve", str(rfc2), "--as", "Dev Two", "--json")
        self.assertEqual(ok2.returncode, 0, ok2.stdout + ok2.stderr)
        d2 = json.loads(ok2.stdout)
        self.assertEqual(d2["state"], "approved")
        self.assertEqual(d2["still_needed"], [])
        approvals = json.loads(
            (self.api / ".groundwork" / "approvals.json").read_text(encoding="utf-8")
        )
        signers = approvals["DECISIONS/RFC-0002-named-approvals.md"]["signers"]
        self.assertEqual(signers[0].get("via"), "lens")
        self.assertNotIn("via", signers[1])

        # Stale spec re-approval with --change-note appends dated note atomically
        spec = self.fdir / "spec.md"
        self.edit(spec, lambda t: t + "\nExtra clarified detail.\n")
        re_app = ca(
            self.api,
            "approve",
            str(spec),
            "--who",
            "Lead Person",
            "--via",
            "lens",
            "--change-note",
            "Clarified detail after review",
            "--json",
        )
        self.assertEqual(re_app.returncode, 0, re_app.stdout + re_app.stderr)
        self.assertIn("Clarified detail after review", spec.read_text(encoding="utf-8"))


class BoardGitDatesAndExport(CheckBase):
    def test_board_uses_git_commit_dates_over_mtime(self):
        # Commit RFC-0001 with an old date and create a newer RFC with a newer commit date
        git_commit_all(self.api, "initial widgets", "2026-01-01T10:00:00Z")
        r = ca(self.api, "new-rfc", "newer-work")
        self.assertEqual(r.returncode, 0, r.stderr)
        rfc2 = Path(r.stdout.strip())
        fill(rfc2)
        git_commit_all(self.api, "add RFC-0002", "2026-06-01T10:00:00Z")

        # Set filesystem mtimes backwards (RFC-0001 newer on disk, RFC-0002 older on disk)
        os.utime(self.rfc, (1900000000, 1900000000))
        os.utime(rfc2, (1600000000, 1600000000))

        items = json.loads(ca(self.api, "board", "--json").stdout)
        rfcs = [i for i in items if i["kind"] == "rfc"]
        self.assertTrue(len(rfcs) >= 1)
        # RFC-0002 has a 2026-06-01 commit (> RFC-0001's 2026-01-01), regardless of backwards utime
        rfc2_item = next(i for i in rfcs if "RFC-0002" in i["ref"])
        self.assertGreater(rfc2_item["mtime"], 1770000000)

    def test_export_schema_redaction_stale_diff_and_workspace_subrepo(self):
        # Test export --paths
        paths_r = ca(self.api, "export", "--paths")
        self.assertEqual(paths_r.returncode, 0, paths_r.stderr)
        paths_out = paths_r.stdout.splitlines()
        for needed in (
            "DECISIONS/",
            "specs/",
            "requests/",
            ".groundwork/",
            "PROJECT.md",
        ):
            self.assertIn(needed, paths_out)

        # Add git commit, stale spec diff, waiting task, secret-shaped string, and legacy baseline
        git_commit_all(self.api, "baseline repo commit", "2026-05-01T10:00:00Z")

        # Add manual waiting task and secret in log.md
        self.edit(
            self.fdir / "tasks.md",
            lambda t: (
                t
                + "\n- [ ] **T002** — Configure staging credentials\n"
                + "  - **Waiting on:** Dev Two (staging portal)\n"
            ),
        )
        (self.fdir / "log.md").write_text(
            "# Log\n\n- 2026-05-02: Tested with token sk-ant-api03-1234567890123456789012345\n",
            encoding="utf-8",
        )

        # Edit approved spec after commit so export includes changes_since_approval
        self.edit(
            self.fdir / "spec.md", lambda t: t + "\n- Added post-approval bullet.\n"
        )

        # Create a legacy baseline spec
        bl = ca(self.api, "new-baseline", "legacy-auth", "--title", "Legacy Auth")
        self.assertEqual(bl.returncode, 0, bl.stderr)

        snap = json.loads(
            ca(
                self.ws,
                "export",
                "--sub-repo",
                f"api={self.api}",
                "--ref",
                "main",
                "--json",
            ).stdout
        )
        self.assertEqual(snap["schema_version"], "1.0")
        self.assertEqual(snap["engine_version"], "0.1.36")
        self.assertEqual(snap["kind"], "workspace")
        self.assertIn("api", snap["repos"])
        self.assertIn("api", snap["sub_repo_groundwork"])
        self.assertEqual(snap["sub_repo_errors"], {})
        self.assertIn("health", snap)
        self.assertIn("groundwork", snap)

        # People enriched with email alias
        lead = next(p for p in snap["people"] if p["name"] == "Lead Person")
        self.assertIn("lead@example.com", lead["aliases"])

        # Secrets never leak in log/events
        raw_dump = json.dumps(snap)
        self.assertNotIn("sk-ant-api03-1234567890123456789012345", raw_dump)
        self.assertIn("[redacted:", raw_dump)

        # Feature item includes waiting_on and stale changes_since_approval
        feat = next(i for i in snap["items"] if i["id"] == "api/001-widgets")
        self.assertTrue(
            any(
                w["person"] == "Dev Two" and w["task"] == "T002"
                for w in feat["waiting_on"]
            )
        )
        spec_doc = next(d for d in feat["documents"] if d["type"] == "spec")
        self.assertEqual(spec_doc["approval"], "stale")
        self.assertTrue(len(spec_doc["changes_since_approval"]) >= 1)
        self.assertEqual(feat["source_ref"], "main")

        # Legacy baseline is flagged legacy=True with calm plain state
        leg = next(i for i in snap["items"] if i["id"] == "api/002-legacy-auth")
        self.assertTrue(leg["legacy"])
        self.assertEqual(leg["state_plain"], "Being documented")

    def _feature(self):
        snap = json.loads(ca(self.api, "export", "--json").stdout)
        return next(i for i in snap["items"] if i["id"].endswith("001-widgets"))

    def test_written_handover_without_front_matter_is_done(self):
        # The handover template keeps "**Status:** open" in its body, not front matter
        (self.fdir / "tasks.md").write_text(
            "- [x] **T001** — Build it\n"
            "- [ ] **T903** — foundation docs updated; `groundwork.py fresh` is clean\n",
            encoding="utf-8",
        )
        (self.fdir / "handover.md").write_text(
            "# Handover — Widgets\n\n**Status:** open\n\nDeployed and checked.\n",
            encoding="utf-8",
        )
        self.assertEqual(self._feature()["stage"], "done")
        (self.fdir / "handover.md").write_text(
            "# Handover\n\n**Status:** open\n\n[TODO]\n", encoding="utf-8"
        )
        self.assertEqual(self._feature()["stage"], "build")

    def test_a_plan_not_yet_started_waits_on_nobody(self):
        tasks = (
            "- [ ] **T001** — [TODO]\n"
            "- [ ] **T902** — the spec's manual-test section was run by hand\n"
        )
        (self.fdir / "tasks.md").write_text(tasks, encoding="utf-8")
        self.assertEqual(self._feature()["waiting_on"], [])
        (self.fdir / "tasks.md").write_text(
            tasks.replace("[ ] **T001**", "[x] **T001**"), encoding="utf-8"
        )
        self.assertEqual([w["task"] for w in self._feature()["waiting_on"]], ["T902"])


class NextActionsAndContracts(CheckBase):
    CONTRACT = (
        "---\nid: billing-api\ntitle: Billing API\nprovider: api\nconsumers: [web]\n"
        "version: 1.0.0\nstatus: draft\nprovider_reviewer: Lead Person\n"
        "consumer_reviewers: [Dev Two]\nsignoffs_required: 2\n---\n\n"
        "# Contract: Billing API\n\n## 1. Provider and consumers\nThe API serves the web app.\n"
    )

    def snapshot(self):
        out = ca(self.ws, "export", "--sub-repo", f"api={self.api}", "--json")
        self.assertEqual(out.returncode, 0, out.stderr)
        return {i["id"]: i for i in json.loads(out.stdout)["items"]}

    def test_every_item_says_what_to_do_next(self):
        (self.fdir / "tasks.md").write_text(
            "- [x] **T001** — Build it\n", encoding="utf-8"
        )
        self.set_evals_status("passed")
        items = self.snapshot()
        self.assertEqual(
            items["api/001-widgets"]["next_action"],
            "Write the handover: specs/001-widgets/handover.md.",
        )
        for item in items.values():
            if item["kind"] in ("feature", "rfc", "bug", "contract"):
                self.assertIn("next_action", item, item["id"])

    def test_task_legend_is_not_an_open_task(self):
        (self.fdir / "tasks.md").write_text(
            "- [ ] not started · [~] in progress · [x] done\n\n- [x] **T001** — Build it\n",
            encoding="utf-8",
        )
        self.set_evals_status("passed")
        feat = self.snapshot()["api/001-widgets"]
        self.assertEqual(feat["progress"]["total"], 1)
        self.assertEqual(feat["stage"], "handover")
        # check counts tasks the same way: all done, so the missing handover is reported
        self.assertIn("GW038", check(self.api)[1])

    def test_built_feature_waits_for_its_evals(self):
        (self.fdir / "tasks.md").write_text(
            "- [x] **T001** — Build it\n", encoding="utf-8"
        )
        feat = self.snapshot()["api/001-widgets"]
        self.assertEqual(
            (feat["stage"], feat["state_plain"]), ("verify", "Built, evals pending")
        )
        self.assertEqual(
            feat["next_action"],
            "Run the evals in specs/001-widgets/evals.md, then set its status to passed.",
        )
        self.set_evals_status("failed")
        self.assertEqual(
            self.snapshot()["api/001-widgets"]["state_plain"], "Built, evals failing"
        )

    def test_unfinished_handover_is_not_still_being_built(self):
        (self.fdir / "tasks.md").write_text(
            "- [x] **T001** — Build it\n", encoding="utf-8"
        )
        self.set_evals_status("passed")
        (self.fdir / "handover.md").write_text(
            "# Handover\n\n[TODO]\n", encoding="utf-8"
        )
        feat = self.snapshot()["api/001-widgets"]
        self.assertEqual(
            (feat["stage"], feat["state_plain"]),
            ("handover", "Built, being handed over"),
        )

    def test_unsigned_contract_is_exported_once_and_waits_for_sign_off(self):
        (self.ws / "CONTRACTS").mkdir(exist_ok=True)
        (self.ws / "CONTRACTS" / "billing-api.md").write_text(
            self.CONTRACT, encoding="utf-8"
        )
        items = self.snapshot()
        contracts = [i for i in items.values() if i["kind"] == "contract"]
        self.assertEqual([c["id"] for c in contracts], ["contracts/billing-api"])
        doc = contracts[0]["documents"][0]
        self.assertEqual(doc["type"], "contract")
        self.assertTrue(doc["awaiting_approval"])
        self.assertEqual(doc["still_needed"], ["Lead Person", "Dev Two"])
        self.assertEqual(
            contracts[0]["next_action"],
            "Sign off (0 of 2 so far): waiting on Lead Person, Dev Two.",
        )


class NewCheckRules(CheckBase):
    def test_gw127_unknown_waiting_on_person(self):
        self.edit(
            self.fdir / "tasks.md",
            lambda t: t.replace(
                "**Waiting on:** Lead Person", "**Waiting on:** Ghost Person"
            ),
        )
        self.assertFires("GW127")

    def test_gw128_manual_task_missing_waiting_on(self):
        self.edit(
            self.fdir / "tasks.md",
            lambda t: t.replace("  - **Waiting on:** Lead Person\n", ""),
        )
        self.assertFires("GW128")

    def test_gw129_converted_request_missing_backlink(self):
        req_dir = self.ws / "requests"
        req_dir.mkdir(exist_ok=True)
        (req_dir / "REQ-0001-broken.md").write_text(
            "---\n"
            "id: REQ-0001\n"
            "kind: feature\n"
            "title: Broken link\n"
            "requested_by: Lead Person\n"
            "requested_at: 2026-01-01T00:00:00Z\n"
            "status: converted\n"
            "converted_to: RFC-0001\n"
            "---\n\n# REQ-0001: Broken link\n",
            encoding="utf-8",
        )
        self.assertFires("GW129")

    def test_gw130_unknown_named_approver(self):
        self.edit(
            self.rfc,
            lambda t: t.replace("approvers: []", "approvers: [Unknown Approver]"),
        )
        self.assertFires("GW130")


class ReadyForApproval(CheckBase):
    """export's approvals_waiting lists only documents waiting on a person's sign-off."""

    def waiting(self):
        snap = json.loads(ca(self.api, "export", "--json").stdout)
        return [a["document"] for a in snap["approvals_waiting"]]

    def test_ungated_drafts_are_not_waiting(self):
        # RFC and spec are approved; plan, tasks and evals never need sign-off.
        git_commit_all(self.api, "feature")
        self.assertEqual(self.waiting(), [])

    def test_finished_draft_rfc_waits_for_its_first_approval(self):
        created = ca(self.api, "new-rfc", "gadgets")
        rfc = Path(created.stdout.strip())
        git_commit_all(self.api, "unfinished rfc")
        rel = rfc.relative_to(self.api).as_posix()
        self.assertNotIn(rel, self.waiting())  # still has [TODO] markers
        fill(rfc)
        git_commit_all(self.api, "finished rfc")
        self.assertIn(rel, self.waiting())

    def test_edited_after_approval_waits_again(self):
        self.edit(self.fdir / "spec.md", lambda t: t + "\nOne more line.\n")
        git_commit_all(self.api, "edit spec")
        self.assertIn("specs/001-widgets/spec.md", self.waiting())


if __name__ == "__main__":
    unittest.main()
