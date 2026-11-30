---
name: fix-bug
description: The lifecycle for fixing a defect — reproduce, find the root cause, tie it to the requirement(s) or RFC it violates (possibly across several specs), classify it (code-bug / spec-gap / design-flaw), write a regression test first, fix, verify, refresh docs. Use whenever the user reports something broken, wrong, or "not working as expected" in existing behaviour.
---

# Fix a bug

This is for the user's project. If GroundWork itself is what misbehaves, use the **groundwork-feedback** skill instead.

A bug is a **violated or missing requirement**. Code edits for a fix are blocked until the bug record is *diagnosed*: complete, classified, tied to real approved specs (or RFC), and naming a regression test. That is what stops "fixes" that silently change behaviour.

## Ask questions the right way
Every question to the user goes through the `AskUserQuestion` tool (load with `ToolSearch select:AskUserQuestion` if needed): selectable options, up to 4 per round, recommendation first. Never put questions in reply text.

## Is it a bug at all?
Existing behaviour that the spec says should work differently, or does not work at all → bug. New or changed behaviour the user *wants* → not a bug: that is a feature/extension (interview skill). If unsure, ask (Bug / Change request).

## Steps
0. **Ask who reported it** (picker: people from PROJECT.md / a customer / "Someone else") and pass `--reported-by "<name>"` to `new-bug` (and `--from-request REQ-NNNN` if starting from an open request in `requests/`). After the fix: `groundwork.py record fixed --ref bugs/NNN-slug --via claude-code`.
1. **Record it.** `python3 "${CLAUDE_PLUGIN_ROOT}/engine/groundwork.py" new-bug <short-slug> --title "<what is wrong>" [--from-request REQ-NNNN]` (in the repo that has the bug). It creates `bugs/NNN-slug.md` and makes it active.
2. **Report + Reproduction (§1–2).** Reproduce it **for real** — run it; never assume. Exact steps, minimal input. Cannot reproduce → ask the user for what is missing; do not guess.
3. **Diagnosis (§3).** The root cause with `file:line`, not the symptom. Start from the code map the session start lists (`CODEMAP.md`: folder → what it holds, outside systems → where called) and go to the folder it names rather than searching the repo; if the map is missing or out of date, run `groundwork.py codemap` first. Read the code path; use a debugger or logging rather than theory. Read CONSTITUTION.md (repo and workspace) too: a bug that breaks a guardrail (a secret in a log, a cross-tenant read, a lost provenance) is a guardrail violation first, and the bug record says so.
4. **Find the requirement (§4).** Search the specs for what *should* happen: `grep -rn "FR-\|AC-" specs/`, across every repo the behaviour touches. Run `groundwork.py deps <feature>` to see extensions/dependents that share the behaviour.
   Then classify — exactly one:
   - **code-bug** — a requirement states the expected behaviour and the code violates it. Set `classification: code-bug` and list **every** violated requirement in `violates: [FR-2@001-widgets, AC-1@api/003-x]` (several, across features, is normal). Each must exist in an *approved* spec.
   - **spec-gap** — the spec is silent, ambiguous or wrong. Edit each spec to say what is right, add a dated line naming this bug under that spec's `## Changes` section (create it after the required sections), list the specs in `amends: [...]`, then **ask the user to re-approve** each (`/groundwork-specflow:approve <spec>`). The fix waits for that.
   - **design-flaw** — the RFC's decision itself is wrong. Write a new (or amending) RFC (write-rfc skill; `supersedes:`/`related_rfcs:`), set `rfc:` to it, get it approved, then amend specs as needed.
   - **No spec covers the behaviour at all** (adopted repo; the capability is deferred or its import is still pending) → reproduce and investigate first, establish the expected behaviour from existing docs, tests and the user's confirmation, then write a **bounded baseline** for that capability with the **baseline** skill (or classify and reconcile the pending import), get it approved, and cite it. Record the broken observation in the baseline's *Known discrepancies* (naming this bug) with the intended guarantee as the requirement. A baseline written during diagnosis does not make this a pre-existing violation: it is a `spec-gap` until the baseline is approved, then a `code-bug` against it. A baseline never repairs code, passes a test or grants approval.
   - **Requirements from different specs/RFCs contradict each other** → never pick a winner yourself. Ask the user which is right (`AskUserQuestion`), then treat it as spec-gap or design-flaw for the one that was wrong.
5. **Fix plan (§5)** — the smallest change that removes the root cause, within the constitution: a fix that works around a guardrail is not a fix; stop and propose an amendment to the user instead. Say what could regress and which downstream features (`deps`) need re-checking. **Regression test (§6)** — the test that fails now and passes after; set `regression_test: <path>` (relative to the repo). List the cases around the root cause (empty, first run, deleted or missing, concurrent or retried) and mark each covered by a named test or not covered with the reason. A case may be deferred; it may not be left unmentioned (GW126).
   When §1–6 have no open markers and the classification requirements are met, set `status: diagnosed`. The gate then opens; if it still refuses, its message names the unmet requirement — do that, don't route around it.
6. **Test first.** Write the regression test, run it, and watch it fail *for the right reason*. Then fix. Use the repo's normal test command (AGENTS.md).
7. **Verify.** The regression test passes; the whole suite passes; the constitution's quality gates pass; repeat the original reproduction by hand. Fill **§7 Verification** (what you ran, what you saw, docs updated/unchanged). Run the **refresh** skill if the fix changed anything the foundation docs describe. Set `status: fixed`; run `groundwork.py check`.
   **Spec-gap: re-read the changelog.** If the diagnosis changed while you worked, the `## Changes` line you wrote in each amended spec may still describe the first, wrong fix. `check` cannot see that. Rewrite it to match the final diagnosis, then ask the user to re-approve that spec before you call the bug fixed.
8. **Close.** Tell the user exactly how to verify by hand; when they are satisfied set `status: closed`. A bug record can be approved too, if the user wants a recorded sign-off (`/groundwork-specflow:approve bugs/NNN-slug.md`). That adds `approved_by` and leaves `status` as it is. It does not approve the amended specs: each one needs its own approval. If no "[groundwork approve]" result reaches you, the hook did not run; give the user the terminal command from the approve command and wait for them. If, midway, the fix turns out to be a real feature or a large redesign, stop, write a `note`, and switch to the interview/RFC path.

Emergencies: only the user can lift the gate (`/groundwork-specflow:bypass <reason>`); afterwards write the bug record retroactively so the reason and the regression test exist.

## Write for the reader
Replies and documents are short, plain and decision-first: answer/decision in the first line, about 150 words, short sentences, everyday words, no bare IDs or jargon (say what they mean), no re-telling of steps. See the **plain-writing** skill.
