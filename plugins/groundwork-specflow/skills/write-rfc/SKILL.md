---
name: write-rfc
description: Turn a completed interview into an RFC document in DECISIONS/ and request human review. Use after the interview skill, before any spec.
---

# Write the RFC

## How to ask the user anything (mandatory)
**Every question to the user goes through the `AskUserQuestion` tool. Never write questions in your reply text, and never end a reply with a list of questions.** The user answers by selecting, not by typing paragraphs.
- Up to 4 questions per call, each with 2–4 concrete options that *you* derived from context (the code, the docs, common practice). Put your recommended option first and label it "(Recommended)". The tool adds "Type something" and "Chat about this" itself.
- One short `header` per question (≤12 chars); the question is ONE sentence. Each option: a label of at most 5 words and a description of what happens if chosen (at most 15 words); your recommendation first with its reason. Use `multiSelect` when choices are not mutually exclusive.
- Ask, wait for the answers, write them into the document immediately, then ask the next round. Repeat until nothing is unknown. Do not batch everything into one giant list or stop and hand the questions back.
- Options are proposals, not facts: record what the user *selected or typed*, nothing more. If they choose "Chat about this", discuss, then ask again.
- If `AskUserQuestion` is not loaded yet, load it first with `ToolSearch` query `select:AskUserQuestion`, then call it. Only if the tool truly does not exist in this session (e.g. non-interactive `-p` mode) may you fall back to plain text, and then ask at most one short round, numbered.
- Confirmations count as questions too ("Is this PROJECT.md right?" → ask with options: Looks right / Change something).

An RFC records **a decision** — the need, the proposal, the alternatives and the objections — so
that the people it touches can sign it. It is the input to the spec.

1. Confirm the interview is complete (the user said "yes, that's it"). If not, go back to **interview**.
1b. **Where it goes.** Every repo owns its RFCs in its own `DECISIONS/`.
   - The change touches **one repo** → a repo RFC only: run `new-rfc` inside that repo, even in a workspace.
   - It spans **two or more repos** → first the **workspace RFC** (run `new-rfc` at the workspace root): the whole need, the interview, the cross-repo contract. After the user approves it, write **one repo RFC per repo touched**, run inside each repo with `--parent RFC-000N` (the workspace RFC's id). Each repo RFC says only what changes in that repo; its first line links up to the workspace RFC so a reader knows a higher-level decision exists.
2. Create it (or open the draft the interview already created — never start a second one): `python3 "${CLAUDE_PLUGIN_ROOT}/engine/groundwork.py" new-rfc <short-slug> --title "<title>" [--parent RFC-000N] [--from-request REQ-NNNN]`
   (creates `DECISIONS/RFC-000N-slug.md` where you run it; with `--parent`, the repo RFC template with `parent: workspace/RFC-000N`; with `--from-request`, links `from_request` and marks `REQ-NNNN` converted).
   If specific people must sign off, list their names from `PROJECT.md` under `approvers: [...]` in front matter.
2b. **A repo RFC with a parent** does not repeat its parent (one owner per fact): §2, §3, §5, §8 and §9 begin "As workspace/RFC-000N §N." and add only this repo's part; §3 gets rows only for repo questions the workspace interview did not settle (ask them with the picker). §4 is this repo's change; §7 is the check against this repo's CONSTITUTION.md. `classification: internal`, `signoffs_required: 1` (the repo owner). It cannot be approved before its workspace RFC.
3. Fill every section from the interview. §3 is the Q&A log with an effect label on every row, plus the read-back. Copy every **Open decision** to §10 and every **Out of scope** item to §9. Be concrete about behaviour; leave code out.
3b. **§4 is the decision, not the spec or the plan.** State the chosen option as behaviour a user would notice. No numbered requirements, no exact UI wording, no mechanism (attributes, components, libraries): the spec and the plan own those, and they will cite this RFC rather than copy it. The RFC owns the need (§2), the alternatives (§5), the risks (§6), the constitution check (§7) and the boundary (§9); say each once, here.
4. **Classification.** If the change crosses a repo boundary (a workspace RFC), set `classification: api`, fill §8
   (use **write-contract**) and set `signoffs_required` to the number of leads it touches. Otherwise `internal`.
4b. If it replaces an earlier decision set `supersedes: [RFC-000N]`; if it merely relates, `related_rfcs: [...]`. State in §7 which existing features it extends, amends or depends on.
5. Check it against CONSTITUTION.md and fill the constitution check in §7. If it conflicts, say so in the RFC.
6. Anything still unknown stays an unresolved marker in §10 — never guess. Approval is blocked while any remain.
7. Add a row to `DECISIONS/README.md` (state: draft).
7b. **Finish the draft before anyone sees it.** A reviewer who opens a half-filled file stops reading.
   - Every section §1–§9 holds the interview's answers. No `[TODO]` is left anywhere; an answer nobody has
     given yet is a `[NEEDS CLARIFICATION: …]` marker listed in §10, never an empty or template line.
   - Delete every template guidance comment (`<!-- … -->`): they are instructions to you, not part of the decision.
   - Run `python3 "${CLAUDE_PLUGIN_ROOT}/engine/groundwork.py" check` and fix every error, and every warning that
     names this file: GW025 (unresolved markers outside §10) and GW132 (template comments left). Repeat until none is left.
   - Read the file once from top to bottom as the reviewer will. If anything still reads as unfinished, fill it now
     rather than waiting to be asked.
8. Only then tell the user the file path, summarise it in five lines, and ask them to review it and run
   `/groundwork-specflow:approve RFC-000N`. If §10 has open questions, say so: approval waits for their answers.
   **Stop.** Do not start the spec until it is approved.

If the user requests changes, edit the RFC; the earlier approval (if any) goes stale automatically and
must be given again. Run step 7b again before asking them to look.

## Write for the reader
Replies and documents are short, plain and decision-first: answer/decision in the first line, about 150 words, short sentences, everyday words, no bare IDs or jargon (say what they mean), no re-telling of steps. See the **plain-writing** skill.
