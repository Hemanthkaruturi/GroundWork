# GroundWork

**Coding agents write code fast. GroundWork makes sure they write the right code, the way your team agreed, and that people can always see why.**

GroundWork is a plugin for Claude Code, Codex and Devin. It makes the agent follow a shared, written plan: standard documents first, humans approve the important steps, and only then code. It is free and open source (MIT). The rules are enforced by the tool itself, not by asking nicely.

**This is the base document for GroundWork.** It lists every feature, with a real example for each. Marketing material (slides, posts, one-pagers) should be built from it. Examples marked *(real output)* were produced by running the tool on the sample product described in section 5. Examples marked *(illustration)* show what a person or the agent writes or sees, and were not printed by the tool.

**At a glance**

| | |
| --- | --- |
| 20 skills | one for each step of the path, plus resume, refresh, bugs, ownership, code layout, code quality, baseline, plain writing and feedback |
| 11 hooks | the gate before edits and shell commands, session awareness, reminders that point at the code a request is about, a note after each edit on what it can break, reply length, and optional alerts when the agent waits for you |
| 95 numbered rules | checked with no AI and no network, on a laptop, in a git hook and in CI |
| 494 automated tests | the whole lifecycle, and every rule has a test that breaks exactly that rule |
| 3 coding agents | Claude Code, Codex (CLI) and Devin (CLI and Desktop), from the same plugin |
| 3 platforms | Linux, macOS and Windows, tested on Python 3.10 and 3.12 |
| 0 network calls | it runs on your machine, collects nothing and sends nothing; feedback is a link you choose to open |

---

## Feature index

Every feature, in one line, with where to see it.

| Feature | What it does for you | See |
| --- | --- | --- |
| **Path from idea to code** | Interview, RFC, spec, plan, tasks, evals, code, handover, in that order, with no skipping | §3 |
| **The gate** | Blocks code edits, including shell tricks, until the earlier steps are approved | 5.3 |
| **Human-only approval** | Only a person can approve, recorded against the exact text, with sign-offs and staleness | 5.4, 5.21 |
| **Interview with clickable options** | The agent asks questions as choices, labels each answer, challenges clashes, reads it back | 5.5, 5.19 |
| **Nothing is guessed** | Unknowns become visible markers that block approval | 5.6 |
| **Amendments** | A plan that finds a spec problem must show evidence, let you choose, log the change, and get re-approval | 5.7, 5.24 |
| **Workspaces and repos** | Product-level truth in one place, each repo owns its own craft | 5.1, 5.18 |
| **Constitution and guardrails** | Non-negotiable rules, checked once per change, in the RFC; the guardrails are listed at every session start | 5.20 |
| **One owner per fact** | Each document on the path adds its own kind of information and cites the one before it; the check warns when a spec repeats its RFC, a plan repeats its spec, or an ADR repeats its RFC | 5.20, 5.23 |
| **Cross-repo RFCs and contracts** | A change that crosses repos needs a versioned contract and more than one sign-off | 5.21, 5.22 |
| **Evals and traceability** | Every requirement has a task, every acceptance criterion has a test scenario, written before code | 5.23 |
| **Feature and RFC relationships** | depends on, builds against, extends, amends, supersedes, with cycle and clash detection | 5.10, 5.25 |
| **Bug lifecycle** | A bug is a broken requirement: record, diagnose, classify, cite the requirement, test first, prove, close | 5.9 |
| **Resume anywhere** | A work board, notes, and files that survive closed sessions and hand-offs | 5.8 |
| **Change logs** | Every change to a built feature, however small, is logged with who asked, who made it, what, files and its RFC; standalone changes (a package upgrade) are opened by a person and logged too | 5.11 |
| **Handover** | A standard pack so the next person or agent continues without guessing | 5.26 |
| **Ownership and accountability** | Who requested, owns, built, deployed and supports every item, and whom to call | 5.11 |
| **Documents that stay true** | Freshness tracking flags stale documents, including the workspace ones | 5.12 |
| **Code layout** | One decision per repo: the standard folders (business logic, connectors to outside systems, entry points, settings), or keep the existing structure. Never migrated without asking. Python, JavaScript/TypeScript, Go and Rust are read | 5.30 |
| **Code map** | `CODEMAP.md` in every repo, generated from the code: which folder holds what, where outside systems are called, where settings are read. Shown in brief at every session start, and created when work starts if missing | 5.31 |
| **Pointers and impact** | Each request comes with the few files and folders it is about. After each edit, the agent is told which files import the one it changed, so it checks them | 5.31 |
| **Decisions tied to code** | An ADR names the code it governs; an agent that edits that code is shown the decision and told to ask before going against it | 5.31 |
| **Credentials** | Secrets come only from environment variables (locally `.env`, git-ignored); a committed `.env` or a pasted key is caught | 5.32 |
| **Code quality** | One recorded toolchain per repo (formatter, linter, types, tests), run by `verify`, plus ten coding rules every agent reads in AGENTS.md | 5.33 |
| **Onboarding existing projects** | `init` gathers evidence, `doctor` shows how far the project is from the standard | 5.14, 5.18 |
| **Retrospective decisions** | Discovery lists leads (docs, code comments, commit subjects); a person records at most a few ADRs, each saying where its reason comes from, or that nobody knows | 5.34 |
| **As-built contracts and evidence-led bootstrap** | Discovery finds routes, commands, schemas, API docs and rule-shaped lines; a surface others consume becomes a contract with named provider and consumer reviewers | 5.34 |
| **Baselines for existing behaviour** | What the code already does becomes approved specs; legacy specs are imported and classified, never rewritten; later features extend or amend them and bugs can cite them; the files a baseline cites are watched for drift | 5.34 |
| **Alerts when the agent waits for you** | A sound, a desktop notification and a short spoken phrase when a document is ready for approval, a question is asked, or a handover is written. Off until you turn it on | 5.35 |
| **GroundWork Lens support** | One export gives a dashboard the whole state, with no parsing and no AI; people who don't code file requests that become RFCs or bug records; documents name their approvers | 5.38 |
| **Feedback about GroundWork** | When GroundWork gets in the way or fails, the agent writes a short report with the project's names, paths, people and code removed, and gives you a link to GitHub with the issue form filled in. Nothing is sent unless you press Submit | 5.37 |
| **Enforcement dial and emergency bypass** | Block, warn or off, and a logged 60-minute bypass for real emergencies | 5.27 |
| **Git hook and CI** | The same check on every commit and every pull request | 5.2, 5.13, 5.28 |
| **Short, plain replies** | Answer first, about 150 words, nothing important lost | 5.15 |
| **Other skills can't skip the process** | A design skill is a tool for the build step, not a shortcut | 5.16 |
| **Sensible defaults** | Python projects use `uv`, never `pip` | 5.17 |
| **Claude Code, Codex and Devin** | One plugin, the same gate and documents, in any of the three; Codex and Devin can also install it into the project, without their plugin systems | 5.29, 5.36, §11 |
| **Private and cross-platform** | Runs locally, no telemetry, works on Linux, macOS and Windows | §8, §10 |
| **Easy to install and update** | Two commands to install, auto-update or one command to update | §11 |

---

## 1. The problem

Coding agents multiply speed. They multiply inconsistency just as fast.

| What happens today | Why it hurts |
| --- | --- |
| The agent starts coding from a one-line request | It builds the wrong thing, fast |
| Each session decides its own way of working | Two agents, two designs, one product |
| Requirements live in chat | Closed the session? The reasoning is gone |
| Nobody records who asked for what | An incident happens and no one knows whom to call |
| Docs are written once and rot | New people and new agents trust wrong information |
| Rules live in someone's head | The agent breaks a team rule it never heard about |
| A change in one repo quietly breaks another | Two teams find out in production |
| Long, chatty answers | People skim, miss the caveat, decide badly |

An agent is a craftsman who never sat in the design review. Everything it needs must be written down.

## 2. The idea

**Standardize the system. Preserve the craftsmanship.**

Fix *where* things live, *what* each document contains, and *who* approves. Leave the actual engineering choices to people and agents. Every project then looks and behaves the same, so anyone can move between projects and pick up work.

## 3. How it works

```
 idea ──▶ interview ──▶ RFC ──▶ [you approve] ──▶ spec ──▶ [you approve]
                                                              │
   handover ◀── implement ◀── evals ◀── tasks ◀── plan ◀──────┘
```

1. **Interview.** The agent asks you questions (as clickable options, not walls of text) until the request is clear. Each answer is labelled: confirmed, tension, open decision, doc update, or out of scope.
2. **RFC.** The answers become a short decision document, with a read-back of what is settled and what is not. You review and approve it. A change that crosses repos also needs a contract and more than one sign-off.
3. **Spec.** What to build and why, with numbered requirements, acceptance criteria and a manual test. You approve it.
4. **Plan, tasks, evals.** How to build it, in small steps that each cite a requirement, and how we'll know it's right, written before any code.
5. **Implement.** One task at a time, with the repo's checks green after each. Documents stay in sync with the code.
6. **Handover.** So the next person, or agent, can continue without guessing.

**The agent cannot skip a step.** Hooks block code edits until the earlier steps are done. This covers the editor tools and shell tricks like `cat > file <<EOF`. Only a human can approve. If someone edits an approved document, the approval becomes stale.

## 4. What you get

### Structure everyone shares
- **Two levels, plus standalone.** A *workspace* holds the product-level truth (project brief, architecture, rules, contracts, cross-repo decisions). Each *repo* holds its own code, specs, internals and decisions: a change in one repo has a repo RFC; a change across repos has a workspace RFC and, under it, one repo RFC per repo that links up to it. A single repo with no workspace above it is *standalone* and carries both sets of documents. The agent always knows which level it is on, and a directory that is neither is *unknown*: nothing may be built there.
- **Standard documents:** `PROJECT`, `ARCHITECTURE`, `CONSTITUTION` (the non-negotiable rules), `AGENTS`, RFCs, contracts, specs, plans, tasks, evals, bug records, handovers.
- **A written standard** (`STANDARD.md`) with 95 numbered rules. `groundwork check` verifies them with no AI and no network, so it runs the same on a laptop, in a git hook and in CI.

### Every repo looks the same inside
- **A standard code layout.** Business logic lives in `core/`. Code that talks to an outside system (an LLM, a database, an HTTP API, a queue, email) lives in `connectors/`, one folder per system. Routes, commands and workers live in `entrypoints/`, and settings are read only in `config/`. A small wiring file plugs connectors into core. There are profiles for services, command-line tools, web front ends and libraries, and the checks read Python, JavaScript/TypeScript, Go and Rust.
- **Your structure is respected.** An existing repo is asked once: migrate to the standard layout, or keep its current structure. If it keeps it, nothing moves and new code follows the patterns already there. Moving code only ever happens as planned, approved work.
- **A code map in every repo.** `CODEMAP.md` is generated from the code, whatever the layout decision. People and agents read it to find code instead of searching the whole codebase.
- **Pointers and impact, when they matter.** Each request comes with the few files and folders it is about, matched from the code map. After each edit, the agent is told which files import the one it changed, and which recorded decision governs it.
- **Checked with no AI.** `groundwork check` warns when code breaks the layout, or when the map no longer matches the code.
- **The same quality bar for every agent.** Each repo records one toolchain, either GroundWork's standard one or its own tools, and `groundwork.py verify` runs it after every task. Ten coding rules target the mistakes agents make most: duplication, over-engineering, swallowed errors, unchecked input, invented packages. They live in AGENTS.md, which other agents read too.
- **Secrets stay out of git.** Code reads credentials only from environment variables, which locally come from a git-ignored `.env`. A committed `.env` is an error. A key pasted into code is caught, and the check never shows its value.

### Humans stay in control
- **Approval is human-only.** Recorded against the exact document text, with who and when. An RFC can require several sign-offs, and a cross-repo one always needs at least two.
- **Nothing is guessed.** Unknowns become visible markers that block approval.
- **Changes go up only through an amendment.** If planning finds a problem in the spec, the agent shows the evidence, *you* pick the reading, the spec gets a dated "what changed and why" line, you re-approve, and the plan is re-checked against the new spec.
- **A dial, not a wall.** Enforcement can be `block`, `warn` or `off` per repo, and a human can lift the gate for an hour in an emergency. Every bypass is logged.
- **Requests from anyone.** A product owner can ask for a feature or report a bug without opening the repo (from GroundWork Lens). The request is kept as written, and the agent turns it into an RFC or a bug record through the normal interview.
- **Alerts, if you want them.** The agent can ring when it waits for you: a document ready for approval, a question, a finished handover. Each person turns this on for themselves.

### Rules the team agreed, written down and checked
- **A constitution.** Principles, guardrails ("never…"), quality gates and amendments. Every RFC has a mandatory *Constitution check* in its Impact section, so a change that breaks a rule has to say so. The spec and the plan cite it rather than repeat it.
- **Checkable rules.** The best guardrails come with a command that fails when the rule is broken, so the agent finds out at once.

### Changes that cross repos
- **Cross-repo RFCs.** An RFC that crosses a repo boundary is classified `api`. It must include a contract and needs at least two sign-offs, one for every lead it touches.
- **Contracts.** Versioned documents in the workspace: what one repo promises another, with real examples, failure behaviour and compatibility rules. A shipped contract is never changed in a breaking way in place.

### Proof before code
- **Traceability.** Requirements are numbered. Every requirement is covered by a task. Every acceptance criterion appears in the evals. The tool refuses to call a feature complete otherwise.
- **Evals first.** The evals (scenarios, edge cases and the odd real-world inputs nobody wrote down) are written before the code, so "done" is defined in advance.
- **Every task says how it is verified.** Each task lists its files, what "done when" means, and which requirement it covers.

### Work survives closed sessions
- **A work board** lists everything in flight, with its next step and last note: RFCs mid-interview, specs without plans, half-built features, open bugs.
- **Notes and resume.** New session, new teammate, new agent: it picks up exactly where work stopped, without re-asking answers.
- **Handover pack.** A standard document for finished or paused work: what was touched, what is done and what is deferred, decisions and rejected alternatives, contracts with examples, known limits, how to run and deploy, who supports it, and the next three actions.

### Real projects are messy, so it handles them
- **Bug lifecycle.** A bug is a broken requirement. Each bug gets a record that moves from *open* to *diagnosed*, *fixed* and *closed*. The fix is blocked until the bug is reproduced, classified (code wrong, spec wrong, or decision wrong), tied to the exact requirements it violates (across several specs if needed), and given a regression test that fails first. It can't be called fixed until that test exists and the verification is written down.
- **Feature relationships.** Each feature is independent, or says how it relates: *depends on*, *builds against* (parallel), *extends*, *amends*. RFCs can *supersede* or relate to earlier RFCs. Cycles, missing targets and clashes are flagged.
- **Existing projects.** `groundwork init` reads a codebase and gathers evidence (stack, tests, CI, contributors). The agent drafts documents from facts and only asks what code can't tell. `groundwork doctor` shows how far a project is from the standard and what to do next.

### Accountability
- For every RFC, feature and bug: **who requested it, who owns it, who implemented it, who deployed it (per environment and version), who supports it.**
- `groundwork who <feature>` answers "whom do I call?" in one screen, including the owners of every feature it depends on or affects.
- Deployments are recorded by CI. History is an append-only file in the repo. The responsible person is always a human.

### Documents that stay true
- **Freshness tracking.** Docs record what they were derived from. If the stack, the repos, a contract or a teammate's architecture changes, the affected docs are flagged as stale, including workspace docs when a repo changes.
- **Git hook.** Optional pre-commit (and pre-push) check that blocks commits which break the standard. It can be copied into the repo so teammates without the plugin and CI use the same check.

### Replies people actually read
- Agents are told to answer first, in about 150 words, in plain words, with no bare jargon.
- **Short never means less.** Decisions needed, failures, unverified items, risks, changed files and next steps must always survive. In strict mode, an over-long reply is saved in full, rewritten short, and linked. Nothing is lost.
- Documents have word budgets and a sentence-length check, as warnings.

### Sensible defaults
- Python projects use `uv`, never `pip`.
- Other skills (like a frontend design skill) are treated as tools for the build step. They can't skip the process.

### Private, portable and easy to keep current
- Runs entirely on your machine. No network requests, no telemetry, no accounts. It reads your local git name and email only to record who did what, and keeps that in your own project files. If you turn alerts on, two small settings files are kept in `~/.groundwork/`. Feedback drafts are kept there too, and only you can send one.
- Works on Linux, macOS and Windows. It needs Python 3.10 or newer and git, and nothing else.
- Works in **Claude Code**, in **Codex** (CLI) and in **Devin** (CLI and Desktop). All three run the same hooks, skills and engine, so a team can mix them on one project.
- Two commands to install. Auto-update, or one command to update.

## 5. See each feature in action

One sample product is used throughout. **ShopFront** is a workspace called `shop` with two repos, `shop-api` and `shop-web`. The team: **Priya** (product owner), **Ravi** (backend lead), **Meena** (frontend lead), **Sam** (DevOps). Blocks marked *(real output)* were printed by the tool and only lightly trimmed (long file paths are shortened, and where a block shows several findings they may come from separate runs). Blocks marked *(illustration)* show what a person or the agent writes or sees, and were not printed by the tool.

| Theme | Examples |
| --- | --- |
| Getting started | 5.1 awareness · 5.14 existing projects · 5.18 the doctor ladder |
| Control | 5.3 the gate · 5.4 human-only approval · 5.6 nothing guessed · 5.27 enforcement and bypass |
| Interview and decisions | 5.5 the picker · 5.19 labelled answers and read-back · 5.7 and 5.24 amendments |
| Rules and contracts | 5.20 the constitution · 5.21 cross-repo RFC · 5.22 contracts |
| Proof | 5.2 the standard checked · 5.23 evals and traceability |
| Relationships | 5.10 dependencies · 5.25 relations in full |
| Work and people | 5.8 resume · 5.9 bugs · 5.11 who · 5.26 handover |
| Keeping it true | 5.12 freshness · 5.13 and 5.28 git hook and CI |
| Style and defaults | 5.15 short replies · 5.16 other skills · 5.17 `uv` |
| Agents | 5.29 running in Devin · 5.36 running in Codex |
| Code | 5.30 code layout · 5.31 code map · 5.32 credentials · 5.33 code quality |
| Existing systems | 5.34 baselines, imported specs, retrospective decisions and as-built contracts |
| Attention | 5.35 alerts |
| Telling us | 5.37 feedback about GroundWork |

### 5.1 The agent always knows where it is
`groundwork init` in the empty workspace, then `groundwork doctor` *(real output)*:
```
[shop]     workspace: created PROJECT.md, ARCHITECTURE.md, CONSTITUTION.md, AGENTS.md, CONTRACTS/, DECISIONS/
[shop-api] repo: created ARCHITECTURE.md, AGENTS.md, CODEMAP.md, .gitignore entry for .env
[shop-web] repo: created ARCHITECTURE.md, AGENTS.md, CODEMAP.md, .gitignore entry for .env

Stage 1/5: Scaffolded  ●●○○○○
  documents exist but still have unresolved markers
People
  ! no people listed under 'Who works on what' in PROJECT.md — nobody can be contacted about anything
Next steps
  1. fill it in with the bootstrap skill (/groundwork-specflow:bootstrap)
```
After the documents are filled in and confirmed, the same command says `Stage 3/5: Current`, and the next step is "install the git hook" (see 5.18).

### 5.2 Standard documents, checked by a tool
Someone renames a required heading. `groundwork check` (also runs in CI and as a git hook) *(real output)*:
```
ERROR   GW003  PROJECT.md: missing required section(s): Who works on what
         → keep the template's headings; see STANDARD.md §4
ERROR   GW032  shop-api/specs/001-product-search/tasks.md: FR-2 is not covered by any task
warning GW023  shop-api/specs/001-product-search/spec.md: FR-2 is not proven by any acceptance criterion
```
The second and third lines are traceability: every requirement needs a task and a test scenario (see 5.23).

A draft that still holds the template's guidance comments is flagged before anyone is asked to review it, and the write-rfc and write-spec skills clear it first *(real output)*:
```
warning GW132  DECISIONS/RFC-0001-order-export.md: 3 of the template's guidance comment(s) (<!-- ... -->) are still in the draft
         → fill the section, then delete the comment before asking anyone to review
```

### 5.3 The gate: no code before an approved spec
The agent tries to write `src/search.py` while the spec is still a draft *(real output)*:
```
DENIED: feature '001-product-search' is not ready to build: spec.md is draft, 14 unresolved
marker(s). Write/finish spec.md with the write-spec skill ... Approval is a human act;
you cannot approve documents yourself.
```
It tries the shell instead (`cat > src/search.py <<'EOF' ...`). Same answer, with one extra line:
```
— blocked because this shell command writes src/search.py. The shell is gated exactly like
the Write/Edit tools; do not route around the gate.
```
The gate covers redirections, heredocs, `tee`, `sed -i`, `cp` and `mv`, downloads saved to files, `patch` and `git apply`, and inline scripts that write files. Every denial also says that it holds every code edit, not just that file, so the agent does what the message says instead of trying its other edits one by one. Commands that only read are never blocked. Project config files such as `.env.example`, `ruff.toml`, `mypy.ini`, `.editorconfig` and prettier's configs are not code to the gate. `pyproject.toml` and `package.json` stay gated, because a dependency change is a standalone change (5.11). Package-manager commands such as `uv add` and `npm install <pkg>` are not gated: changing the manifest is their job.

### 5.4 Only a human approves
The agent tries to approve its own RFC *(real output)*:
```
DENIED: approvals and bypasses are human acts. Ask the user to run
/groundwork-specflow:approve or /groundwork-specflow:bypass themselves.
```
Priya types the command herself:
```
> /groundwork-specflow:approve RFC-0001
RFC-0001-product-search.md: approved (1/1 sign-offs: Priya Nair)
```
If anyone edits the RFC afterwards, its status becomes `stale` and it must be approved again. The agent may read `.groundwork/approvals.json`; writing it is a human act.

The approve command runs from a prompt hook. If no hook ran, for example because a company policy (`allowManagedHooksOnly`) turned plugin hooks off, the agent approves nothing. It says the hooks are off and gives the person the engine command to run in their own terminal. After that, the person tells the agent to continue: a command run outside the chat does not start the agent. An approval typed in the chat starts the next step straight away.

### 5.5 Interview with clickable options
Instead of a wall of questions in text, the agent shows a picker *(illustration)*:
```
[Results]  How many results per page?
 ❯ 1. 20 per page (Recommended)   Fits a phone screen without scrolling.
   2. 50 per page                 Fewer taps, but slower on mobile.
   3. Infinite scroll             Smoother to use, harder to test.
   4. Type something
```
Every answer is written into the RFC as it goes, so a closed session loses nothing.

### 5.6 Nothing is guessed
A spec that still has open questions cannot be approved *(real output)*:
```
spec.md still has 14 [TODO]/[NEEDS CLARIFICATION] marker(s). Resolve them before approval.
```

### 5.7 A plan finds a problem in the spec
While planning, the agent notices "rounded" in FR-2 is ambiguous. It shows the evidence and asks Priya which reading she wants (picker). Priya says "nearest cent". Then *(real output)*:
```
> /groundwork-specflow:approve specs/001-product-search/spec.md
this spec was approved before and has changed since. Record what changed and why as a dated
line under '## Changes' ... then approve again.
```
The agent adds the reason to the spec:
```
## Changes
- 2026-09-30: FR-2 now says "nearest cent" (found while planning: "rounded" was ambiguous; Priya chose cents)
```
Priya re-approves. Code is still blocked until the plan is re-checked against the new spec:
```
DENIED: plan.md, tasks.md, evals.md were written against an earlier version of the spec.
Re-read them against the CURRENT spec, fix what no longer matches ..., then run `groundwork.py plan-sync`.
```

### 5.8 Close the laptop, come back tomorrow
Meena stops in the middle of the web feature and leaves a note:
```
groundwork.py note "Paused: waiting for the search API contract details. Next: write the spec.
                    Question for Ravi: max query length?"
```
Next morning, the new session starts with this already in the agent's context *(real output)*:
```
IN FLIGHT (resume with the resume skill; full list: groundwork.py board):
  - [feature] 001-search-box — spec.md is draft, 14 unresolved marker(s) (14h ago) ← active;
    last note: Paused: waiting for the search API contract details ... Question for Ravi: max query length?
```
She says "continue". The `resume` skill picks up at the spec and asks Ravi's question first. A teammate, or another agent, can do the same. The board lists every kind of item, with its next step:
```
IN FLIGHT (active first, then most recently touched)
 1. [feature] shop-api/001-product-search — building — tasks 0/7  (just now)  ← active
      next: continue the next unchecked task (implement skill)
      owner: priya@shop.example
 2. [rfc] RFC-0002 Search-v2 — drafting — 0 interview answer(s) recorded, 18 open marker(s)  (just now)
      next: continue the interview / finish the RFC (interview, write-rfc skills)
      owner: priya@shop.example
```

### 5.9 Bugs: a bug is a broken requirement
Priya reports "search crashes on an empty query". The first question is whether this is a bug at all. If the approved spec says it should work and it doesn't, it is a bug. If Priya wants behaviour nobody specified, it is a change request and goes through the interview and RFC instead. When the agent can't tell, it asks.

Every bug follows the same path. The status sits in the bug record, and the gate reads it:
```
 report ──▶ open ──────▶ diagnosed ──────▶ fixed ──────────▶ closed
            code blocked   code allowed:     regression test    the reporter
                           test first,       exists and         checked it
                           then the fix      verification       by hand
                                             is written down
```

**1. Record it.** The agent asks who reported it and opens a record in the repo that has the bug *(real output)*:
```
> groundwork.py new-bug empty-query-crash --title "Search crashes on an empty query" --reported-by "Priya Nair"
shop-api/bugs/001-empty-query-crash.md
Active bug set to 001-empty-query-crash. Follow the fix-bug skill.
```
The record has seven fixed sections: *Report* (expected and actual), *Reproduction*, *Diagnosis* (the root cause with `file:line`, not the symptom), *Classification*, *Fix plan* (the smallest change, and what could regress), *Regression test* and *Verification*. Its front matter holds the status, severity, classification, the requirements it violates, the regression test, and who reported, owns and fixed it.

**2. No code until it is diagnosed.** The agent reproduces the bug by actually running it, never by assuming. Until the record is complete, code edits are refused *(real output)*:
```
DENIED: bug '001-empty-query-crash' does not yet allow edits: sections 1–6 still have 8
unresolved marker(s) (use the fix-bug skill).
```
The bug is on the work board, so a new session or a teammate can pick it up *(real output)*:
```
 1. [bug] shop-api/bug 001-empty-query-crash — open (unclassified)  (just now)  ← active
      next: sections 1–6 still have 8 unresolved marker(s) (use the fix-bug skill)
      owner: ravi@shop.example
```

**3. Classify it, and name the requirement.** Every bug is exactly one of three kinds, and each has a requirement the tool checks:

| Kind | What went wrong | What must be true before the fix |
| --- | --- | --- |
| **code-bug** | The spec is right, the code is wrong | `violates:` lists every broken requirement, e.g. `[FR-1@001-product-search, AC-2@shop-web/001-search-box]`. Each one must exist in an approved spec |
| **spec-gap** | The spec is silent, unclear or wrong | Each spec in `amends:` has a dated `## Changes` line naming the bug, and a human has approved it again |
| **design-flaw** | The RFC's decision was wrong | `rfc:` points to a new or amending RFC that a human has approved |

Each requirement is checked against the real documents *(real output, one line per attempt)*:
```
DENIED: ... violates FR-9@001-product-search: no such requirement in that spec
DENIED: ... amends 001-product-search: amend its spec first — add a line for '001-empty-query-crash' under '## Changes'
DENIED: ... amends 001-product-search: the amended spec is stale; the user must re-approve it
DENIED: ... design-flaw needs `rfc:` set to a new or amending RFC (write it with the write-rfc skill)
```
If two specs or RFCs disagree about what is right, the agent never picks a winner. It asks, then treats the wrong one as a spec gap or a design flaw. Amending a spec for a spec gap works like any other amendment (5.7, 5.24): the plan, tasks and evals built on it must be re-checked too.

**4. Regression test first, then the fix.** When the diagnosis is complete the agent sets `status: diagnosed`, but the gate stays shut until the record names its regression test *(real output)*:
```
DENIED: bug '001-empty-query-crash' does not yet allow edits: name the regression test in
`regression_test:` (path relative to the repo) (use the fix-bug skill).
```
With `regression_test: tests/test_search.py::test_empty_query` set, the gate opens. The agent writes the test, runs it and watches it fail for the right reason, and only then fixes the code. A bug that turns out to be a real feature or a redesign stops here: the agent leaves a note and switches to the interview and RFC path.

**5. "Fixed" has to be proven.** Setting `status: fixed` without the test file or a written verification fails the check *(real output)*:
```
ERROR   GW063  shop-api/bugs/001-empty-query-crash.md: regression_test 'tests/test_search.py::test_empty_query' does not exist
ERROR   GW063  shop-api/bugs/001-empty-query-crash.md: §7 Verification is empty
```
*Verification* says what was run, what was seen, and whether the documents changed. If the fix changed something the foundation documents describe, the agent refreshes them first (5.12).

**6. Close it, and keep the record.** The agent tells Priya how to check the fix by hand. When she is satisfied, the status becomes `closed` and the bug leaves the board. Who did what is recorded like any other work *(real output)*:
```
> groundwork.py record fixed --ref bugs/001-empty-query-crash --via claude-code
recorded fixed on bugs/001-empty-query-crash by ravi@shop.example; bug status diagnosed -> fixed

> groundwork.py who bugs/001-empty-query-crash
bugs/001-empty-query-crash  [bug]  Search crashes on an empty query
  Reported by     Priya Nair (Product owner) — priya@shop.example
  Owner           Ravi Kumar (Backend lead) — ravi@shop.example
  Fixed by        Ravi Kumar (Backend lead) — ravi@shop.example
```

**Several bugs at once.** Each bug has its own record and number. `groundwork.py activate-bug <NNN-slug>` switches which one the gate is checking.

**Emergencies.** If production is on fire, only a human can lift the gate, for an hour and logged (5.27). Afterwards the agent writes the bug record anyway, so the reason and the regression test exist.

**What `check` enforces on bug records**

| Rule | Level | Fails when |
| --- | --- | --- |
| GW060 | error | front matter is wrong, the id doesn't match the file name, or the status is unknown |
| GW061 | error | a completed record is missing a section |
| GW062 | error | a diagnosed bug doesn't meet its kind's requirement (table above), or names no regression test |
| GW063 | error | a fixed or closed bug's regression test doesn't exist, or *Verification* is empty |
| GW064 | warning | an open bug record is still unfinished |
| GW065 | error | a bug claims `diagnosed` or later but still has unresolved markers |

### 5.10 Features that depend on each other
`shop-web/001-search-box` needs the search API. It says so in its spec (`depends_on: [shop-api/001-product-search]`). Until the API is done *(real output)*:
```
DENIED: feature '001-search-box' is not ready to build: waiting on shop-api/001-product-search
(not yet implemented, tasks 0/7). Finish (resume) the features it depends on first. If they can proceed
in parallel against an approved contract, ask the user and move them from depends_on to builds_against.
```
Ravi, working on the API, checks who he affects:
```
> groundwork.py deps shop-api/001-product-search
shop-api/001-product-search
  (independent: no declared relations)
  affects (downstream):
    - shop-web/001-search-box  (depends_on)
```
The same command from the other side shows what a feature needs:
```
> groundwork.py deps shop-web/001-search-box
shop-web/001-search-box
  depends_on      shop-api/001-product-search  [not implemented (tasks 0/7)]
```
Once the API feature is built, the web feature's gate opens. See 5.25 for all four relations.

### 5.11 Who is responsible, and whom to call
An incident in production. Anyone can run one command *(real output)*:
```
> groundwork.py who shop-api/001-product-search
  Requested by        Priya Nair (Product owner) — priya@shop.example
  Owner               Priya Nair (Product owner) — priya@shop.example
  Approved            approved: Priya Nair 2026-09-30
  Implemented by      Ravi Kumar (Backend lead) — ravi@shop.example
  Support             Sam Ortiz (DevOps) — sam@shop.example
  Deployed → staging  1.0.0 by Sam Ortiz (DevOps) — sam@shop.example on 2026-09-30
  Deployed → prod     1.0.1 by Sam Ortiz (DevOps) — sam@shop.example on 2026-09-30

  People to talk to before changing it
    affects shop-web/001-search-box  (depends_on) — owner: Meena Iyer (Frontend lead) — meena@shop.example
```
Deployments are recorded by CI with one line: `groundwork.py record deployed --ref 001-product-search --env prod --version 1.0.1 --by "$ACTOR"`.
Other views: `who --person meena@shop.example` lists everything Meena is responsible for, and `who --all` prints the team map:
```
ITEM                         OWNER        REQUESTED BY   IMPLEMENTED BY   SUPPORT
RFC-0001-product-search      Priya Nair   Priya Nair     -                -
shop-api/001-product-search  Priya Nair   Priya Nair     Ravi Kumar       Sam Ortiz
shop-web/001-search-box      Meena Iyer   Priya Nair     -                -
```
Small changes after the build are tracked too. Priya later asks to move the search client into its own folder. That needs no new RFC, but it is not lost. The agent reads the RFC, the spec and the feature's `changes.md`, makes the move, and records it:
```
groundwork.py change "Moved the search client to connectors/search/" --requested-by "Priya Nair" \
  --files connectors/search/client.py --via claude-code
```
`specs/001-product-search/changes.md` gains a row: when, requested by Priya, implemented by Ravi (via claude-code), what changed, the files, and `RFC-0001 · 001-product-search`. If code changes after the build with no row, `check` warns (GW093).

Some changes belong to no feature at all, such as upgrading a package. Ravi types `/groundwork-specflow:change Upgrade requests to 2.32`. That opens the code gate for an hour and adds a row to the repo's `specs/changes.md`, requested by Ravi. The agent makes the upgrade without an interview or RFC, then completes the row with the files it touched: `groundwork.py change --standalone "Bumped requests, tests pass" --files pyproject.toml uv.lock`.

### 5.12 Documents that don't rot
A teammate adds `package.json` and a `src/` folder to `shop-api` without any agent. `groundwork fresh` *(real output)*:
```
STALE       ARCHITECTURE.md
            - signals added: package.json
            - toplevel added: src
STALE       AGENTS.md
            - signals added: package.json
FRESH       workspace/PROJECT.md
STALE       workspace/ARCHITECTURE.md
            - contracts added: shop-search-api.md
            - rfcs added: RFC-0001-product-search
FRESH       workspace/CONSTITUTION.md
FRESH       workspace/AGENTS.md
Update what changed (refresh skill), then run: groundwork.py confirm <doc>
```
`groundwork check` names the same documents. The workspace `ARCHITECTURE.md` is flagged too, because a new approved decision and a new contract exist. The `refresh` skill updates only what changed, and `confirm` records the new baseline. Finishing a feature and any handover require a refresh first.

### 5.13 A git hook that enforces it
```
> groundwork.py hooks install
shop-api: installed pre-commit

> git commit -m "x"        # after deleting ARCHITECTURE.md
ERROR   GW001  shop-api/ARCHITECTURE.md: required foundation item is missing
2 error(s), 2 warning(s)
groundwork-specflow: commit blocked. Fix the findings above, or bypass once with --no-verify.
```

### 5.14 Adding it to an existing project
`groundwork init --dry-run` in a project that already has code, and nothing is written *(real output)*:
```
[legacy] standalone: would create PROJECT.md, ARCHITECTURE.md, CONSTITUTION.md, AGENTS.md, DECISIONS/, CODEMAP.md, .gitignore entry for .env
  languages:    Python (2)
  manifests:    requirements.txt
  entry points: src/app.py
  tests:        1 test file(s) in tests
  python:       uv not in use; other managers found: pip (ask before migrating)
  code layout:  not decided; looks like a library rooted at src (ask: migrate to the standard layout, or keep the current structure)
```
The agent then drafts the documents from this evidence and asks only what code cannot tell. It can adopt an existing constitution, ADRs and `CLAUDE.md`. `init --retrofit` adds missing sections to existing documents without touching your text.

### 5.15 Short, plain replies that lose nothing
Asked to explain a hash map, the agent first wrote 404 words. In strict mode the tool saves that text, sends it back, and the agent rewrites it *(real output)*:
```
A hash map turns a key into an array position, so lookups take about constant time.

- Collisions: two keys can share a slot. Fix it with a small list per slot, or by probing nearby slots.
- Resizing: when the map gets full, it allocates a bigger array and re-places every entry.
- Common bug: changing a key after inserting it. Its hash changes, so the entry can't be found.
- Unsure: the exact resize thresholds in each language. I didn't verify them.

I changed no files.
Full detail: .groundwork/replies/20260929-205927.md
```
92 words. The caveat, the risk and "I changed no files" survived. The full original is one click away.

### 5.16 Other skills can't skip the process
Asked "the UI looks like an old website, give it a modern look", with a design skill installed, the agent answered *(real output)*:
> A restyle goes through the project's process (interview, then RFC, spec, plan and so on) before any code changes. I'll start with the interview skill.

It then asked about scope, look and feel, accessibility and screen sizes, and left the file untouched. The design skill comes in later, to build what the approved spec says.

### 5.17 Python projects use `uv`
Asked to add the `requests` library, the agent ran `uv add requests`, not `pip install` *(real output)*. On an existing project that uses pip, it asks before migrating (see 5.14).

### 5.18 How far along is a project? The doctor ladder
`groundwork doctor` places a project on a six-step ladder and lists the next steps: *Not started, Scaffolded, Documented, Current, Guarded, Practicing*. In a workspace, the stage is that of its weakest repo. Once ShopFront's documents are finished and confirmed *(real output)*:
```
Groundwork doctor — shop (workspace)

Stage 3/5: Current  ●●●●○○
  documents are confirmed against reality and not stale — next stage needs: the standard is enforced automatically (git hook or CI)

Foundation
  ✔ PROJECT.md
  ✔ ARCHITECTURE.md
  ✔ CONSTITUTION.md
  ✔ AGENTS.md
  ✔ CONTRACTS/
  ✔ DECISIONS/
Conformance
  ✔ documents conform to the standard
People
  ✔ 4 people listed with contacts in PROJECT.md

Repo shop-api: stage 3 (Current)
  ! no git hook — commits are not checked automatically

Next steps
  1. [shop-api] groundwork.py hooks install [--vendor]   (no git hook)
  2. [shop-web] groundwork.py hooks install [--vendor]   (no git hook)
```
After the hook is installed in `shop-api`, the same command in that repo says *(real output)*:
```
Stage 4/5: Guarded  ●●●●●○
  the standard is enforced automatically (git hook or CI) — next stage needs: the RFC → spec path is in use
```
Stage 5 (*Practicing*) arrives when the RFC to spec path is in real use.

### 5.19 The interview record: labelled answers and a read-back
Each answer in the RFC's interview record carries an effect label, so the reader sees what is settled and what is not. At the end the agent writes a read-back, and the user confirms it *(illustration: part of a finished RFC)*:
```
## 3. Interview record
| # | Question                              | Answer                                     | Effect       |
| 1 | Who searches, and on what device?     | Shoppers, mostly on phones                 | Confirmed    |
| 3 | Should typos still match?             | Not in the first version                   | Out of scope |
| 5 | The web team wants prices as decimals | Clashes with the rule "money is whole cents" | Tension    |
| 7 | Add a display note to the constitution? | Decide later                             | Doc update   |

### Read-back
- Confirmed: search by name, results show name/price/photo, prices in cents from the API.
- Tensions: decimal prices asked for by web clash with the cents rule; resolved: the API stays in cents.
- Open decisions: None.
- Docs to update after approval: ARCHITECTURE.md (add the search component).
```
The five labels are **Confirmed**, **Tension**, **Open decision**, **Doc update** and **Out of scope**. An open decision goes into the RFC's open questions, which block approval. When an answer clashes with an earlier one, a document or the constitution, the agent must say so and ask which way to go. It never smooths it over. While interviewing, the only file it changes is the RFC draft.

### 5.20 The constitution: rules the whole team agreed
`CONSTITUTION.md` holds *Principles*, *Guardrails* (things that must never happen), *Quality gates* and *Amendments*. Every RFC has a mandatory **Constitution check** in its Impact section, where the change says how it complies, or says that it does not. The spec and plan that follow cite the RFC; they do not carry a second and third copy of the check *(illustration)*:
```
## Guardrails (things that must never happen)
- Card numbers are never stored or logged. Payments go through the payment provider only.
- All calls to a language model go through `get_llm_response` in `shop_api/llm/client.py`.
  No other file imports a model SDK.

## Quality gates (what "done" means)
- `uv run pytest` and `uv run ruff check` pass.
- `grep -rn "import anthropic\|import openai" shop_api | grep -v llm/client.py` finds nothing.
```
The tool checks that every required section exists in every document *(real output)*:
```
ERROR   GW030  shop-api/specs/001-product-search/plan.md: missing/misordered section(s): 6. Test strategy
```
**How the rule is upheld:** at every session start the tool lists the constitution's guardrails, from the repo and from the workspace above it, so the agent sees the rules themselves and not just a file name *(illustration)*:
```
CONSTITUTION GUARDRAILS (bind every reply, document and code edit; never work around one — propose an amendment):
  - [workspace] No secrets, keys or provider credentials in any repository.
  - [repo] Card numbers are never stored or logged. Payments go through the payment provider only.
```
The agent reads the constitution during the interview and checks the RFC against it; the spec, plan, evals and bug-fix steps read it again before they write, the evals carry a scenario for each guardrail the feature could break, and the implement step tells the agent to follow it. The tool checks that the check was done, not that the reasoning is right. To make a rule hold hard, write it as something a reviewer can check in a diff, and put the command that proves it in the quality gates and in `AGENTS.md`. The agent runs the repo's checks and may not mark a task done while one fails. In a new project the rules come from the people: the agent asks for the guardrails, quality gates and scope, and never fills them in itself. Changing the constitution is always deliberate: the agent proposes an amendment, and never edits it on its own.

### 5.21 A change across repos: a cross-repo RFC needs a contract and two sign-offs
Search touches `shop-api` and `shop-web`, so the RFC is classified `api`. If it has no contract, or asks for only one sign-off, the check refuses it *(real output)*:
```
ERROR   GW012  DECISIONS/RFC-0001-product-search.md: api RFC has no cross-repo contract in §8
ERROR   GW012  DECISIONS/RFC-0001-product-search.md: api RFC needs signoffs_required >= 2 (every lead it touches)
2 error(s), 0 warning(s)
```
With the contract written and two sign-offs required, Priya approves first *(real output)*:
```
> /groundwork-specflow:approve RFC-0001
RFC-0001-product-search.md: in-review (1/2 sign-offs: Priya Nair)
Next step for RFC-0001-product-search.md: 1 more sign-off(s) needed. Each remaining signer runs
/groundwork-specflow:approve RFC-0001-product-search.md; an api RFC needs every lead it touches,
at least 2, so the count cannot be lowered. A bypass does not replace sign-offs.
```
The status shows it waiting, and that the new contract makes a foundation document stale:
```
RFCs: RFC-0001-product-search [in-review]
IN FLIGHT (resume with the resume skill; full list: groundwork.py board):
  - [rfc] RFC-0001 Product-search — in review (1/2 sign-offs) (just now)
DOCS MAY BE STALE (use the refresh skill): ARCHITECTURE.md: contracts added: shop-search-api.md
PHASE: rfc
NEXT: RFC-0001-product-search.md is in-review. Finish it, or get it approved.
```
Ravi, the backend lead, approves second:
```
RFC-0001-product-search.md: approved (2/2 sign-offs: Priya Nair, Ravi Kumar)
```
A spec can only be approved under an approved RFC.

### 5.22 Contracts: what one repo promises another
Contracts live in the workspace's `CONTRACTS/` folder, are versioned, and are the reason two teams do not break each other. The contract that the RFC above produced *(illustration)*:
```
# Contract: Product search API
Provider: shop-api · Consumers: shop-web · Version: 1.0.0

## Operation: search products
GET /v1/search?q=<text>

Response 200
{ "results": [ { "id": "p-101", "name": "Blue Mug", "price_cents": 999, "photo_url": "https://cdn.shop.example/p-101.jpg" } ] }

## Failure semantics
- q missing or empty: 400 {"error": "query_required"}. Not retried.
- Search unavailable: 503 {"error": "search_unavailable"}. Safe to retry after 2 seconds.

## Compatibility
Adding a response field is compatible. Removing or renaming a field, or changing price_cents
to another unit, is breaking and needs version 2.0.0.
```
Every contract states its provider and consumers, its semantic version and changelog, every operation with request and response shapes, at least one real example each, failure semantics, and what counts as breaking. A shipped contract is never changed in a breaking way in place: a new version is added. Consumers record which version they honour, and the plan names the contract version it builds against. (Automatic checks that a repo still honours the version it pinned are on the roadmap.)

### 5.23 Proof before code: evals and traceability
Requirements, tasks and evals are numbered and linked, so nothing is built without a reason and nothing is claimed without proof *(illustration: the ShopFront evals)*:
```
| ID | Scenario     | Input                          | Expected                 | Covers | How checked           |
| E1 | Happy path   | search "mug"                   | "Blue Mug" listed        | AC-1   | test_matches_by_name  |
| E2 | Price format | product at $9.99               | price_cents is 999       | AC-2   | test_price_in_cents   |
| E3 | Empty search | q=                             | 400 query_required       | AC-3   | test_empty_query      |
| E4 | Speed        | 10,000 products, search "mug"  | answers in under 300 ms  | NFR-1  | test_search_speed     |
```
The evals are written before the code. Each task lists its **Files**, what **Done when** means (the eval ids and the command that proves them), and which requirement it **Covers**. Every requirement must be covered, and the tool refuses gaps (each line below is from a separate run) *(real output)*:
```
ERROR   GW033  shop-api/specs/001-product-search/evals.md: AC-2 has no evaluation scenario
ERROR   GW032  shop-api/specs/001-product-search/tasks.md: FR-2 is not covered by any task
ERROR   GW031  shop-api/specs/001-product-search/tasks.md: T003 has no 'Covers'
```
Three closing verification tasks are always kept: the full checks pass, every requirement maps to a completed task, and the spec's manual test was run by hand. A refresh of the foundation documents is part of finishing. When every task is done the evals are run and their result is recorded in `evals.md` (`status: passed`, or `failed` and fixed). Until it says passed the feature is in **verify**, not handover, and GroundWork Lens shows it as "Built, evals pending".

**One owner per fact.** Each document on the path owns one kind of information and cites the one before it: the RFC owns the need, the decision and the constitution check; the spec owns the requirements and the manual test; the plan owns the mechanism; the tasks own the order of work; the evals own the scenarios. A spec that pastes a paragraph of its RFC, a plan that pastes a requirement, or an ADR that re-tells an implemented RFC gets a warning *(illustration)*:
```
warning GW092  shop-api/specs/001-product-search/spec.md: 3 sentences repeat text RFC-0001 owns; first: “a shopper types part of a product name and…”
         → each fact has one owner (§4): cite RFC-0001 (for example "As RFC-0001 §9") instead of copying its words
```
An RFC that was built as proposed needs no ADR; its row in the decisions index, marked *Implemented*, is the record.

### 5.24 A spec edited after approval turns everything downstream red
Someone changes "300 ms" to "200 ms" in an approved spec. The approval is invalid, and the plan, tasks and evals are flagged, because they were written against the old text *(real output)*:
```
ERROR   GW026  shop-api/specs/001-product-search/spec.md: front matter says approved but the approval is invalid (edited after approval)
         → a human must run /groundwork-specflow:approve again
ERROR   GW037  shop-api/specs/001-product-search/plan.md: plan.md was written against an earlier version of the spec (the spec changed since)
         → re-verify it against the current spec, then: groundwork.py plan-sync
```
The agent's next code edit is refused *(real output)*:
```
DENIED: feature '001-product-search' is not ready to build: spec.md is stale (edited after approval; `groundwork.py status`
shows what changed). Write/finish spec.md with the write-spec skill, resolve every [NEEDS CLARIFICATION], then ask the user
to run /groundwork-specflow:approve on it. Approval is a human act (/groundwork-specflow:approve); you cannot approve documents yourself.
```
`status` shows what changed, so the agent tells the user exactly that instead of guessing a cause. The approval keeps only a hash of the approved text, so the approved version is found in git history *(illustration)*:
```
EDITED AFTER APPROVAL (the user re-approves; tell them exactly this, never a guessed cause):
  specs/001-product-search/spec.md
    changed since the approved version (commit 4e1c2a9):
    5. Non-functional requirements: +1 -1 line(s)
        - - **NFR-1**: search answers in under 300 ms for 10,000 products
        + - **NFR-1**: search answers in under 200 ms for 10,000 products
```
If the approved version was never committed, `status` says so and the agent asks the user what changed.

### 5.25 Relations in full: depends on, builds against, extends, amends, supersedes
Every feature is independent, or declares how it relates to another:

| Relation | Meaning | Effect |
| --- | --- | --- |
| `depends_on` | cannot be built until the other is implemented | code edits are blocked until then |
| `builds_against` | can be built in parallel once the other's spec is approved and its plan finished | blocked until that holds |
| `extends` | adds to an existing feature; the spec covers only the new part | the base must exist |
| `amends` | changes behaviour another spec defines | that spec must log the change and be re-approved |

An RFC can `supersede` an earlier one, or be related to it. A superseded RFC leaves the board *(real output)*:
```
> groundwork.py deps RFC-0001
RFC-0001: specs built from it
  - shop-api/001-product-search
  - RFC-0002-search-v2  (RFC that supersedes/relates to it)
```
The tool catches broken references and loops (from two separate runs) *(real output)*:
```
ERROR   GW015  DECISIONS/RFC-0002-search-v2.md: supersedes: RFC-0042 does not exist
ERROR   GW071  .: dependency cycle: shop-api/001-product-search → shop-web/001-search-box → shop-api/001-product-search
```
The interview always asks which relationship new work has, so it is never left implicit. Two unfinished features that change the same base are flagged as a warning.

### 5.26 Handover: the system, not just the code
When a feature is finished, or work is paused or passed on, the agent writes a handover from what is true and verified. Never a repo-root file: one root file fits only one piece of work. There are two places, each with one job. The spec's own `specs/001-product-search/handover.md` holds repo-local facts. A cross-repo (`api`) RFC also gets one workspace `DECISIONS/handovers/RFC-0001.md` for the why, rejected alternatives and deploy order. Each fact has one owner; the spec handover links to the RFC handover instead of repeating it. It is committed with the last task, and once deployed everywhere the durable facts fold into ARCHITECTURE.md, the contracts and the RFC, and the handover is closed or deleted. First the agent refreshes the foundation documents, so the handover matches reality *(illustration: the spec handover's sections)*:
```
# Handover — Product search
## What this repo changed
## State: done / in progress / deliberately deferred
## Contracts used or provided
## Known limitations and edge cases
## How to run, test and deploy
## Ownership and support
   Owner · Requested by · Implemented by · Deployed by · Support (first contact, escalation, hours)
## Next three recommended actions
```
The test: could a new engineer continue without asking why each major decision was made? If not, the missing reason is written down. Once every task is done and the handover has no placeholders left, `status` shows the feature's phase as `done`. Ownership moves with it *(real output)*:
```
> groundwork.py record handover --ref 001-product-search --who "Meena Iyer"
recorded handover on 001-product-search by priya@shop.example → Meena Iyer

> groundwork.py who shop-api/001-product-search
  Owner               Meena Iyer (Frontend lead) — meena@shop.example
  Implemented by      Ravi Kumar (Backend lead) — ravi@shop.example
  History
    2026-09-30T14:07  created     Priya Nair (Product owner) — priya@shop.example
    2026-09-30T14:08  implemented Ravi Kumar (Backend lead) — ravi@shop.example (via claude-code)
    2026-09-30T14:08  handover    Priya Nair (Product owner) — priya@shop.example → Meena Iyer
```

### 5.27 Enforcement dial and emergency bypass
Enforcement is `block` by default. A repo can set `warn` (the gate never blocks; problems still show in `check`) or `off` in `.groundwork/config.json`, or a single session can turn it off with an environment variable. For a real emergency, a human can lift the gate for an hour *(real output)*:
```
> /groundwork-specflow:bypass typo in prod banner
Gate bypassed for 60 minutes in shop-api. Logged to .groundwork/bypass.log.
This lifts the code-edit gate only: it does not approve RFCs or specs, and it ends after 60 minutes.
Update the spec afterwards for any behaviour change.
```
The log says who and why:
```
2026-09-30 14:08:06 priya@shop.example 60min: typo in prod banner
```
The agent cannot run the bypass itself. Any behaviour change still needs the spec updated afterwards. A routine change that belongs to no feature, such as a package upgrade, uses `/groundwork-specflow:change <what>` instead (5.11): it lifts the gate the same way and is also logged in `specs/changes.md`.

### 5.28 Git hooks and CI, for people who do not use the plugin
Hooks live in `.git/` and are not shared by git, so the tool can copy its check engine into the repo *(real output)*:
```
> groundwork.py hooks install --vendor --pre-push --strict
shop-api: vendored engine into .groundwork/engine/ (commit it so teammates and CI can use it);
installed pre-commit (strict: warnings also block); installed pre-push (strict: warnings also block)

> groundwork.py hooks status
shop-api: pre-commit [strict], pre-push [strict] + vendored engine
```
Without a vendored copy, the hook runs the newest engine in the plugin cache, so a plugin upgrade never leaves it pointing at a removed version. After committing `.groundwork/engine/`, every teammate can run `python3 .groundwork/engine/groundwork.py hooks install`, with no plugin. An existing hook of theirs is chained and restored on uninstall. The same copy runs in CI *(illustration)*:
```yaml
# .github/workflows/groundwork.yml
on: [pull_request]
jobs:
  groundwork:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 .groundwork/engine/groundwork.py check --strict
```
`check --strict` treats warnings as failures, so a stale document or a missing owner fails the pull request. `check --json` gives machine-readable output.

### 5.29 Running in Devin
The same plugin runs in Devin's CLI and Desktop app. Devin loads its hooks, skills and engine unchanged, so the gate, approvals, the board and every document work as in Claude Code. The engine sees which agent is calling and answers in that agent's format. Devin edits files with `write`, `edit` and `apply_patch` and runs shell commands with `exec`, and all four are gated. A patch is read file by file, so one allowed document cannot carry a code change past the gate *(real output, from Devin's hook interface)*:
```
{"decision": "block", "reason": "groundwork-specflow: bug '001-empty-query-crash' does not yet allow edits:
 sections 1–6 still have 8 unresolved marker(s) (use the fix-bug skill). Approval and bypass are human acts."}
```
Devin has no clickable picker, so on Devin the session rules ask for questions in rounds instead *(real output)*:
```
8. ASK IN ROUNDS: up to 4 questions per round, each with a short numbered list of options, your recommendation
first and marked (Recommended). Make the round the whole reply, end your turn and wait; write down the answers,
then ask the next round.
```
The code layout and code map (5.30, 5.31) work the same way. In a repo with code and no layout decision yet, Devin's session starts with *(real output, from Devin's hook interface)*:
```
CODE MAP: CODEMAP.md - read it before searching the code; 1 folder(s) not described: fill its Holds column.
CODE LAYOUT NOT DECIDED: this repo has code but no layout decision. Before writing code, use the code-layout skill
to ask the user: migrate to the standard layout, or keep the current structure.
```
Devin asks the migrate-or-keep question as a numbered round, and the answer is recorded like any other. Credentials and code quality (5.32, 5.33) need nothing Devin-specific either. Devin gets the same session rules, runs the same `verify`, and reads the same *Code quality* section in AGENTS.md. The plugins-off install copies the shipped tool configs along with the engine.

Approval stays human: the user types `/groundwork-specflow:approve`, and Devin's agent is refused if it tries to run approve itself. Work is recorded `--via devin`, so `who` shows which agent built what.

**Differences to know about.** Devin cloud sessions don't run plugin hooks. There, the skills guide the agent, but nothing blocks a code edit. Devin also runs plugin hooks "best effort": a hook that fails is skipped rather than stopping the session. The git hook and CI check (5.28) close that gap, because they check every commit whichever agent made it.

**Without Devin's plugin system.** Some companies turn Devin plugins off, and then no plugin install loads. For that case, Devin can install GroundWork into the project itself (§11). `setup/install.py` puts the engine in `.devin/groundwork/`, each skill and command in `.devin/skills/`, and the hooks in `.devin/hooks.v1.json`. These are Devin's project skills and hooks, not a plugin. The gate, approvals, documents, code layout and code map work the same, and commands have no prefix: `/approve`, `/bypass`, `/change`, `/status`. The script checks its own install by running the session-start hook the way Devin will, and keeps the engine's bytecode out of git. It runs on Linux, macOS, Windows and WSL. Committing `.devin/` gives the whole team GroundWork. That this works while plugins are turned off hasn't been confirmed yet.

### 5.30 Code layout: one decision per repo, never a surprise migration
`shop-api` already has code. Before any code is written, `groundwork.py layout` shows that no decision exists yet, and offers both choices *(real output)*:
```
No code layout decision recorded for this repo.
It already has code: ask the user whether to migrate it to the standard layout or keep its structure.
  keep:     groundwork.py layout keep
  migrate:  groundwork.py layout init --profile service --root src/shop_api  (then map existing folders; moving code is planned work)
Existing folders and the role they look like (a guess, not a decision):
  src/shop_api/clients             connectors
  src/shop_api/routes              entrypoints
  src/shop_api/services            core
```
The agent asks with the picker *(illustration)*:
> **Should shop-api's code move to the GroundWork standard layout, or keep its current structure?**
> **Keep current structure (Recommended)**: nothing moves; new code follows the existing patterns · **Migrate to standard**: new code uses the standard folders; existing code moves gradually as planned work.

**Ravi chooses to migrate.** The standard folders are created, and the existing ones are mapped to their roles, so nothing has to move on day one. Old code nobody wants to touch yet can be marked "not yet migrated", and the checks leave it alone. The check now shows exactly what breaks the layout *(real output)*:
```
warning GW102  src/shop_api/services/search.py: line 1: core/ imports connectors/ (shop_api.clients.search_engine), which the service profile forbids
         → core/ may import: prompts. Define an interface in core and let the wiring file plug the connector in
warning GW103  src/shop_api/services/orders.py: line 2: core/ uses psycopg, which talks to an outside system
         → move that call into src/shop_api/connectors/<system>/ behind an interface core defines
warning GW105  src/shop_api/services/orders.py: line 3: core/ reads environment variables
         → read settings once in config/ and pass them in
warning GW107  src/shop_api/clients/search_engine.py: connector code sits directly in the connectors folder
         → give each external system its own folder: src/shop_api/clients/<system>/ (e.g. llm/, database/)
```
These are warnings: they fail only under `check --strict`, so the team switches that on in CI when the migration is done. Fixing them is ordinary work that goes through the normal path.

**Meena keeps `shop-web` as it is.** `groundwork.py layout keep` records the choice. No layout check runs there, and every session tells the agent so *(real output)*:
```
CODE LAYOUT: this repo KEEPS ITS OWN STRUCTURE (the user chose not to migrate). Put new code where the existing code
of the same kind lives and copy its patterns and naming. Do not create GroundWork layout folders (core/, connectors/,
entrypoints/ …) and do not move or restructure existing code unless the user asks for a migration (then: code-layout skill).
```
A new repo skips the question: `groundwork.py layout init --profile service --create` creates the folders, each with a one-line README saying what belongs there.

| Role | Holds | May use |
| --- | --- | --- |
| `core/` | business rules and use cases; no network, database, SDK or env vars | prompts (and the interfaces it defines itself) |
| `connectors/<system>/` | the only code that talks to outside systems: `llm/`, `database/`, `email/` … with the vendor inside | core, config |
| `entrypoints/` | HTTP routes, CLI commands, workers: parse, call core, reply | core, config |
| `config/` | the only place that reads env vars and secrets | nothing else |
| wiring (`app.py`, `main.*`) | builds connectors from config and hands them to core | everything |

Web front ends add `pages/` and `components/`, and components never fetch data themselves. Libraries never read env vars at all. Folders called `utils`, `helpers`, `common` or `misc` are flagged, because the name says nothing about what they hold.

**Python, JavaScript/TypeScript, Go and Rust are read.** `stock-sync`, a small Rust service, gets the same question. From its `Cargo.toml` (axum) the tool guesses the service profile and the `src` root, and maps `src/config`, `src/connectors` and `src/core` to their roles. After the migration is recorded, the check reads its `use` paths and the paths written out in the code *(real output)*:
```
warning GW102  src/core/stock.rs: line 1: core/ imports connectors/ (crate::connectors::warehouse::fetch_levels), which the service profile forbids
         → core/ may import: prompts. Define an interface in core and let the wiring file plug the connector in
warning GW103  src/core/stock.rs: line 5: core/ uses reqwest, which talks to an outside system
         → move that call into src/connectors/<system>/ behind an interface core defines
warning GW105  src/core/stock.rs: line 4: core/ reads environment variables
         → read settings once in config/ and pass them in
```
A crate's `main.rs`, `lib.rs`, `build.rs`, `bin/` and `examples/` are wiring, and `tests/` and `benches/` are tests. Code in other languages (Java, C#, Ruby …) is counted and shown in the code map, but its imports are not read.

**Build output is not your code.** A file whose first kilobyte carries a generator's mark (`@generated`, `DO NOT EDIT`), a `.min.js` or `.bundle.js` bundle, or the JavaScript loader beside a `.wasm` module is skipped by the layout checks, the code map and quality. Anything else a tool writes into the tree is recorded once with `layout map --generated <folder>`, in either mode. `layout init|keep|map --dry-run` shows what would change and writes nothing, and a forced profile switch lists the code it would leave outside every role folder.

### 5.31 The code map: where everything is, in every repo
Whatever the layout decision, `groundwork init` writes `CODEMAP.md` from the code. Part of `shop-api`'s map *(real output)*:
```
| Folder | Role | Code files | Holds |
| --- | --- | --- | --- |
| `src/shop_api` | wiring | 2 | [TODO: what this folder holds] |
| `src/shop_api/clients` | connectors | 1 | [TODO: what this folder holds] |
| `src/shop_api/routes` | entrypoints | 1 | [TODO: what this folder holds] |
| `src/shop_api/services` | core | 2 | [TODO: what this folder holds] |

## Outside systems (where they are called)
| database | psycopg | `src/shop_api/services/orders.py` |
| http | httpx | `src/shop_api/clients/search_engine.py` |

## Settings (where environment variables are read)
- `src/shop_api/services/orders.py`
```
The facts come from the code; people and agents write only the **Holds** column (one line per folder) and a Notes section. Both are kept when the map is regenerated. Every session start shows the map in brief, so the agent goes straight to the right folder instead of searching *(illustration)*:
```
CODE MAP: CODEMAP.md lists where each kind of code lives - read it before searching the code.
  - `src/shop_api/services` [core]: order rules, pricing and the search query
  - `src/shop_api/clients` [connectors]: the search engine client
  - `src/shop_api/routes` [entrypoints]: HTTP routes, thin
  - database via psycopg: `src/shop_api/services/orders.py`
  - http via httpx: `src/shop_api/clients/search_engine.py`
```
A repo onboarded before the map existed gets one the moment work starts: `new-feature`, `new-bug` and `activate` write it when it is missing.

The map knows when it is wrong. Adding a file to a known folder changes nothing. A new folder, a moved one, or a new outside system makes `check` report the map as out of date. `groundwork.py codemap` regenerates it and keeps every description, and only the new folder needs describing. Checking that the map is current costs almost nothing: the last result is kept in `.groundwork/codemap-cache.json` (git-ignored) under the code files' names, sizes and times, so the code is read again only when something moved. On a 942-file repo the check went from 1.4 s to 0.02 s.

**Pointers with every request.** The session start shows the map once, but a request made an hour later still needs to know which folder it is about. So the words of each request are matched against the map and the code's file names, and the best few places go to the agent with the request. A rare word, such as a folder or library name, counts more than a common one, and a match in a name more than one in a description. Ravi writes "Customers in the EU see the wrong pricing at checkout, can you look into it?" and the agent gets *(real output)*:
```
CODE MAP POINTERS for this request (matched from CODEMAP.md and file names; open these before searching):
`src/shop_api/services/pricing.py`; `tests/test_pricing.py`; `src/shop_api/services/` holds order rules, pricing and the search query.
```
A short reply such as "yes" gets nothing, and build output is never pointed at. It is plain word matching, with no model and no network.

**What an edit can break.** An agent sees the file it edited, not the files that call it. After every edit, a hook names the files that import the edited one, split into code and tests. It reads Python, JavaScript/TypeScript, Go and Rust imports, including a Rust item handed on with `pub use` from its parent module. It only adds information and never blocks. On a very large repo it stops after two seconds and says the list may be short.

**Decisions that follow the code.** An ADR can list the files, folders or globs it governs in `touches:`. `shop-api` recorded that prices are whole cents (ADR-0001, `touches: [src/shop_api/services/pricing.py, …]`). When the agent edits `pricing.py`, it is told both things at once *(real output)*:
```
[groundwork] `src/shop_api/services/pricing.py` is governed by ADR-0001 (recorded): Prices are whole cents.
It says: Every price is an integer number of cents; never a float. If this edit goes against that decision, stop
and ask the user before going on: a recorded decision changes only with their say, through a new RFC or an ADR
that supersedes it. Read the ADR if unsure. `src/shop_api/services/pricing.py` is imported by 2 file(s):
`src/shop_api/services/orders.py`, `src/shop_api/services/search.py`; tested by `tests/test_pricing.py`. If this
edit changed a name, a signature or what it returns, check those files still work with it, and run the tests that
cover them before calling the work done.
```
Only accepted and recorded decisions are shown; a proposed or superseded one is not. When code moves and a `touches:` entry no longer names anything, `check` says so *(real output)*:
```
warning GW133  DECISIONS/ADR-0001-prices-in-cents.md: touches: src/shop_api/services/discounts/ names nothing that exists
         → the code moved or was removed: point `touches:` at where it lives now, or drop the entry
```

### 5.32 Credentials: from the environment, never in git
Every repo gets the same rule: code reads secrets only from environment variables. Locally they come from `.env`, and in production the platform sets them, so the code is the same in both. `groundwork init` makes sure `.env` can't be committed, and says so *(real output)*:
```
[sec] standalone: created PROJECT.md, ARCHITECTURE.md, CONSTITUTION.md, AGENTS.md, DECISIONS/, CODEMAP.md, .gitignore entry for .env
```
```
# Local secrets (GroundWork): never commit them; list the names in .env.example
.env
.env.*
!.env.example
```
On the standard layout, `.env` is loaded once, in `config/` (Python `load_dotenv()`, Node `--env-file`, Go `godotenv`, Rust `dotenvy`). `layout init --create` writes a `.env.example` listing every name the code already reads, with no values *(real output)*:
```
# Every environment variable this app reads, with NO real values. Commit this file.
# Copy it to .env (git-ignored) and fill in real values locally; in production the platform sets them.
DATABASE_URL=
SEARCH_API_KEY=
```
Then three things go wrong in `shop-api`: someone force-adds `.env`, pastes an API key into a connector, and adds a setting without listing it. The check catches all three, and never prints a secret *(real output)*:
```
ERROR   GW111  .env: a .env file is committed to git: every secret in it must be treated as leaked
         → git rm --cached .env, make sure .gitignore ignores it, then rotate every credential it held
warning GW113  src/shop_api/connectors/llm.py: line 2: looks like an Anthropic API key written into the file
         → move it to .env (git-ignored), read it from the environment in config/, and rotate the key: anything committed must be treated as leaked
warning GW112  .env.example: variables the code reads are not listed: SMTP_PASSWORD
         → add each name with an empty or placeholder value; never a real secret
```
A committed `.env` is an error, because it is a leak and not a matter of style. The rest are warnings. A web front end that reads a secret-looking variable is also flagged, because whatever a browser app reads is shipped to every visitor. A repo that keeps its own structure keeps its own way of loading settings: only the three safety rules apply there (`.env` ignored, never committed, no keys in files).

### 5.33 Code quality: one toolchain per repo, checked after every task
Instructions alone don't hold: agents forget long rule files, and research on AI-written code finds the same faults again and again. Those are copy-pasted blocks instead of reuse, layers nobody needed, errors caught and ignored, input never checked, and packages that don't exist. So GroundWork relies on tools the repo commits, and on one command any agent runs.

`shop-web` already has a Makefile. `groundwork.py quality` reads it and asks before changing anything *(real output)*:
```
No code quality decision recorded for this repo.
It already has code: ask the user whether to adopt the standard toolchain or keep the repo's own tools.
  keep:   groundwork.py quality keep      (records the commands below; changes no file)
  adopt:  groundwork.py quality init --create   (adds configs; the formatter will rewrite files)
Commands the repo's files show (evidence, not a decision):
  lint    make lint
  test    make test
```
Meena keeps the team's own tools, so no file is reformatted. A new repo instead gets GroundWork's standard toolchain: ruff, mypy and pytest for Python; prettier, eslint and tsc for TypeScript (plus Next.js's own lint rules in a Next.js app); golangci-lint and go test for Go; `cargo fmt`, `cargo clippy` and `cargo test` for Rust (no config needed). Its configs ship with the plugin. The formatter is kept off GroundWork's own documents through `.prettierignore`, because approvals hash their exact text and a reformat would make approved specs stale; `quality ignore` adds those lines to a repo that already uses prettier. The configs and `verify` also skip the agents' own folders (`.claude`, `.codex`, `.agents`, `.devin`), so the engine a project install copies there is never linted or reformatted. In a new repo with no code yet, `quality init --create` records the toolchain and writes no configs; run it again once code exists, and it adds them without `--force`. Either way, after every task the agent runs `groundwork.py verify`, and a task can't be marked done while it fails *(real output)*:
```
PASS  lint    make lint  (0.0s)
FAIL  test    make test  (0.0s)
        FAILED tests/test_search.py::test_empty_query - KeyError: q
        1 failed, 41 passed in 0.82s

verify: 1 passed, 1 failed — fix them; never weaken a rule to pass.
```
The agent may not make it green by switching a rule off, adding an ignore comment or skipping a test. CI runs the same command.

A repo with browser tests gets an `e2e` step: its `test:e2e` script, or Playwright or Cypress when their config exists. Other languages (Java, C#, Ruby …) are counted, and `quality` names them as having no default; their commands are recorded with `quality set`. `quality init|keep --dry-run` shows what would be recorded and writes nothing.

`quality init` and `quality keep` also write a *Code quality* section into AGENTS.md: the commands, plus ten coding rules aimed at those known faults. AGENTS.md is read by most coding agents, with or without the plugin, so everyone works to the same bar *(illustration, first rules)*:
```
1. Reuse before writing: look in CODEMAP.md and search for an existing function first. Never copy-paste a block.
2. Make the smallest change that meets the spec. No speculative abstractions, options or layers.
3. Never swallow errors (no empty catch, no blind `except Exception`). Handle them at the entry point.
4. Validate input where it enters (routes, commands, consumers). Parameterised SQL only; no shell built from input.
5. Add a dependency only with the package manager, after checking it exists and is maintained; prefer what is already used.
```
On the standard toolchain, files over 400 lines are flagged, because long files hide duplication and mix jobs.

### 5.34 Baselines: existing behaviour becomes a reference, not a guess
An adopted repo has behaviour nobody specified. Without a written reference the next feature cannot say what it extends, and the first bug cannot cite a requirement. GroundWork fills that gap with **baseline specs** (`origin: baseline`): what the system does today, written from the code and tests, with the *why* confirmed by a person. A baseline is history, not work: it descends from no RFC, has no tasks, and never appears as work in flight. Once a human approves it, a feature can extend or amend it and a bug can cite it.

Repos that already have specs from another tool are handled the same way. `adopt-specs` brings them in as references without touching a line of their text *(real output on a copy of a 14-spec repository)*:
```
[llm-gateway] imported: 001-clients-and-tenants, 002-price-book-and-cost-model, … 014-cloud-run-deployment
  not marked finished in the original — history or work in flight? the user decides:
    - 009-actual-provider-spend: original status 'Draft'
    - 011-web-search: original status 'Draft', tasks 7/46
    - 014-cloud-run-deployment: original status 'In progress', tasks 8/9

Imported documents are `origin: imported`, `adoption_state: pending`: references, not approved
requirements. Next: the baseline skill investigates each, then
`groundwork.py adopt-specs --classify baseline|planned|archived <slug>`.
```
Imported does not mean finished, intended or approved. A person classifies each document: **baseline** (implemented behaviour worth keeping as the reference), **planned** (unfinished work that continues through the normal path), or **archived**. The session context lists them under *DOCUMENTATION REVIEW*, never under *IN FLIGHT* *(real output)*:
```
DOCUMENTATION REVIEW (references, not work to build; baseline skill): 14 imported awaiting classification
  - 001-clients-and-tenants — imported — awaiting classification
  …
```
A spec written before GroundWork that was never imported (no `rfc:`, no `origin:`) is treated as a reference too. `check` doesn't fail it for missing plan, tasks or evals; one GW131 warning per repo names such specs and points at `adopt-specs`, and `status` doesn't list them as waiting on you. Work classified as *planned* is held to the full path again.

A repo with no specs gets a **capability inventory** instead: the agent proposes capabilities from the code and docs, the user corrects the boundaries and picks which to baseline now, and the rest stay visible as *deferred* in a generated table in `specs/README.md` (`groundwork.py capability` records them, `capabilities` rebuilds the table and keeps its Notes column). For each selected capability the agent reads the code, interviews the user about purpose, intent and what must be preserved, and writes the baseline (`groundwork.py new-baseline <slug>` creates it) with an evidence table (which file, by its path from the repo root, which test, inspected or executed) and a *Known discrepancies* list for guarantees the code currently breaks. A defect is never written down as the requirement. Approval is one human command for several documents; if any fails its check, none is recorded *(illustration)*:
```
/groundwork-specflow:approve specs/002-case-search/spec.md specs/003-billing/spec.md
002-case-search/spec.md: approved (1/1 sign-offs: meena@example.com)
003-billing/spec.md: approved (1/1 sign-offs: meena@example.com)
```
Approval and source review are separate records, so `approve` reminds you when a baseline's sources were never reviewed *(real output)*:
```
Note: the sources of 002-case-search were never reviewed. Compare it with the files its Evidence
table cites, then run: groundwork.py confirm --baseline 002-case-search
```
A baseline also says which files it was observed from. `groundwork.py confirm --baseline 002-case-search` records that a person compared it with exactly those files; when one of them later changes, `fresh` flags the baseline for review, with the file named *(real output)*:
```
REVIEW      baseline specs/002-auth
            - sources changed: src/auth.py
```
Changing any other file does nothing. The review is separate from approval: if the behaviour really changed, the spec is amended and approved again; if not, the evidence is updated and the review recorded.

Discovery feeds all of this. On an existing repo `init` now also reports what the code serves and what the docs already say *(real output on a copy of the gateway repo)*:
```
  surface:      40 HTTP route(s) in 17 file(s), prefixes /, /calls, /runs, /tenants, /clients; 19 CLI command(s); API docs: docs/api.md, docs/integrations/researchtrail.md
  surface note: routes are also registered dynamically or mounted under prefixes; paths may combine at mount time
  rules:        19 candidate rule(s) from README.md, AGENTS.md, .specify/memory/constitution.md, docs/README.md; 6 CI gate command(s)
  capabilities: 25 candidate(s) from routes, commands and workers (unconfirmed)
  legacy specs: 14 spec directories without GroundWork metadata (adopt-specs --dry-run)
```
Each line is evidence with its limits stated, never a decision: the bootstrap offers the rule candidates and CI gates as picker options for the constitution, and the capability candidates as the starting list for baselines. Decisions are handled with the same restraint. Discovery lists *leads*: documents whose names suggest research or a decision, code comments that give a reason, commit subjects that start with a decision verb. `init` says so in one line *(real output on the gateway copy)*:
```
  decisions:    leads only — 1 doc(s), 20 code comment(s), 0 commit subject(s); a reason needs a document or a person
```
The agent offers at most a few, and a person records each one on purpose. `groundwork.py new-adr integer-money --title "Money is integers" --retrospective --source .specify/memory/constitution.md` creates `DECISIONS/ADR-0001-integer-money.md` with `status: recorded`, `decided_at: unknown` and `rationale_source: documented`, and adds its row to the decisions index *(real output)*. Section 3 of every ADR must open with where the reason comes from *(illustration)*:
```
**Source:** retrospective explanation by Meena, 2026-10-09
```
or `documented in docs/RETRIEVAL_BENCHMARK_FINDINGS.md`, or simply `historical rationale unknown`, which is a valid answer. A commit subject is a topic, never a reason or a date, and `check` refuses an ADR that presents one as such, that puts the label anywhere but first in section 3, or that names a person without a date. A surface that another repo already calls becomes an **as-built contract** (`new-contract … --as-built`) with named provider and consumer reviewers. Approval counts signers; `check` warns while a named reviewer has not signed, because two signatures do not prove both sides looked.

A contract needs at least two sign-offs, one per side. In a project where one person reviews everything, that person is named as both the provider and the consumer reviewer, and the contract may then ask for one. Until then, the advice says how *(real output)*:
```
shop-search-api.md: in-review (1/2 sign-offs: Priya Nair)
Next step for shop-search-api.md: 1 more sign-off(s) needed. Each remaining signer runs
/groundwork-specflow:approve shop-search-api.md; a contract needs one sign-off per side, at least 2.
If you alone review both sides, name yourself as `provider_reviewer` and as every `consumer_reviewers`
entry, lower `signoffs_required: 2` to 1 in its front matter and run
/groundwork-specflow:approve shop-search-api.md again. A bypass does not replace sign-offs.
```
Lowering the count while two different people are named is refused *(real output)*:
```
ERROR   GW045  CONTRACTS/shop-search-api.md: signoffs_required must be a whole number of at least 2
(now '1'); 1 is allowed only when the same person is named as provider_reviewer and as every
consumer_reviewers entry (a sole reviewer)
```

### 5.35 Alerts: know when the agent is waiting for you
Long runs mean people switch windows. With alerts on, the agent rings when it stops at one of GroundWork's gates: an RFC or spec is ready for approval, it is about to ask a question, or a feature's handover is written. Each alert is a sound, a desktop notification and a short spoken phrase. Each document version rings once, so an unchanged draft does not ring again.

Alerts are off until a person turns them on, and the setting is theirs, in `~/.groundwork/settings.json`, for every project. Ask the agent to "turn alerts on", or run `groundwork.py alerts on`. The voice can be turned off on its own, keeping the sound and notification *(real output, alerts still off)*:
```
> groundwork.py alerts voice off
Voice is off for you in every project (saved in ~/.groundwork/settings.json). Alerts themselves are off; `alerts on` turns them on.

> groundwork.py alerts status
Alerts are off, voice is off.
```
`alerts test` plays one. The sounds, notifications and speech come from the operating system's own tools on Windows (including WSL), macOS and Linux. Over SSH only the terminal bell rings. The alert hooks print nothing and never change what the agent may do.

### 5.36 Running in Codex
The same plugin runs in the Codex CLI. Codex reads GroundWork's Claude plugin marketplace as it is, and runs its hooks, skills and engine, so the gate, approvals, the board and every document work as in Claude Code. The engine sees that Codex is calling and answers in Codex's format. Codex writes files with `apply_patch` and runs shell commands with `Bash`, and both are gated. One patch can change several files, so the gate reads it file by file. When some of them are allowed, it names the ones that hold the patch back *(real output, from Codex's hook interface; path shortened)*:
```
groundwork-specflow: code edits are blocked until the foundation docs exist and are filled in (missing: none;
unfinished: PROJECT.md, ARCHITECTURE.md, CONSTITUTION.md, AGENTS.md). Use the bootstrap skill. If this is a genuine
emergency the USER can run $source-command-bypass <reason>. — blocked because this edit also writes
shop-api/src/search.py. The other files are allowed; write them in an edit of their own.
```
Codex has no plugin slash commands and rejects `/groundwork-specflow:approve` as unrecognised. Commands are typed with `$` instead. Every message the engine sends to Codex names the `$` form, including the output of engine commands the agent runs itself, and every prompt reminds the agent which form to give the user. With the plugin, Codex turns each GroundWork command into a skill called `source-command-<name>`: approve with `$source-command-approve <doc>`, bypass with `$source-command-bypass <reason>`, open a standalone change with `$source-command-change <what>`, and see where you are with `$groundwork-specflow:source-command-status`. Other skills are `$groundwork-specflow:<skill>`, for example `$groundwork-specflow:bootstrap`. Codex has no picker outside plan mode, so questions come in numbered rounds, as on Devin (5.29).

Approval stays human. The user types the approve command, and Codex's agent is refused if it tries to run approve itself *(real output)*:
```
groundwork-specflow: approvals and bypasses are human acts. Ask the user to run $source-command-approve or
$source-command-bypass themselves.
```
Work is recorded `--via codex`, so `who` shows which agent built what. The code layout, code map, credentials, code quality and alerts (5.30–5.35) need nothing Codex-specific, except for the question alert: it listens for Codex's `request_user_input` tool too, but GroundWork asks Codex for questions in numbered text rounds, so in practice only the alert at reply end rings.

**Trust the hooks first.** Codex installs plugin and project hooks switched off and skips untrusted hooks without a warning. Each person types `/hooks` in Codex, trusts the GroundWork hooks and starts a new session, and does it again after each update, because the hooks have changed. The `workflow` skill checks for GroundWork's session message and, if it is missing, tells the user that nothing is being enforced and how to trust the hooks.

**Differences to know about.** The Codex IDE extension doesn't load plugins, and plugin hooks don't run in Codex cloud sessions. The skills can guide the agent there, but nothing blocks a code edit, so add the git hook or CI check (5.28). Codex's sandbox has no network by default, so installing the quality tools fails until network access is allowed. The plugin relies on Codex reading Claude-format plugins, and on the `source-command-` names Codex gives commands, neither of which Codex documents. The ChatGPT desktop app and Windows haven't been tested with GroundWork yet.

**Without Codex's plugin system.** For a team that wants GroundWork in the repo, or a company that turns plugins off, `setup/install.py --codex` installs it into the project (§11). It puts the engine in `.codex/groundwork/`, each skill and command in `.agents/skills/`, and the hooks in `.codex/hooks.json`, next to any hooks the project already has. These are Codex's project skills and hooks, not a plugin. Commands have no prefix: `$bootstrap`, `$approve`, `$bypass`, `$change`, `$status`. The approve, bypass, change and status skills are marked so that only the user can invoke them; Codex's agent can't choose them on its own. The script checks its own install by running the session-start hook the way Codex will, and `--codex --uninstall` removes it and keeps the project's own hooks. Committing `.codex/` and `.agents/` gives the whole team GroundWork (the engine's bytecode is git-ignored); each person still trusts the project and its hooks once.

### 5.37 Feedback: tell us when GroundWork gets in the way
A tool that blocks people will sometimes block them wrongly, and most people never report it: they just stop using the tool. So reporting a problem is one command, and the report is written for you. Ravi types:
```
/groundwork-specflow:send-feedback Ravi was blocked editing shop-api/src/search.py for Product search, ask priya@shopfront.example
```
In Devin it is `/send-feedback`, and in Codex `$send-feedback` (project install) or `$groundwork-specflow:source-command-send-feedback` (plugin). It is not called `/feedback`, because Devin and Codex already use that name for their own feedback.

The `groundwork-feedback` skill has the agent describe **GroundWork's behaviour only**: what it did, what it should have done, and which command, hook, skill or check code was involved. Ravi's own words go in as he typed them. The engine then removes everything it can recognise as ShopFront's before saving: paths and file names, the workspace and repo folders and their single words, feature, RFC and bug names and titles, people in PROJECT.md (full names and each part), the git name and email, the machine name, and any email, URL, key, IP address, commit hash or code block. GroundWork's own words, such as `/groundwork-specflow:approve`, `engine/groundwork_core.py` or `GW092`, stay *(real output, the link and path shortened)*:
```
Feedback draft for GroundWork, with no project details: ~/.groundwork/feedback/2026-11-21-111706.md
Removed before saving: 1 email, 1 path, 1 person, 2 project names (shown as placeholders such as <path>).
Read it first. To send it, open this link: GitHub shows the form already filled in, and nothing is sent until you press Submit there.
https://github.com/Hemanthkaruturi/GroundWork/issues/new?template=groundwork-feedback.yml&title=%5Bfeedback%5D%20gate%20blocks…
```
The draft *(real output, each heading and its text put on one line)*:
```
# [feedback] gate blocks an edit the approved spec allows
## GroundWork version        0.1.29
## Agent                     Claude Code
## System                    Linux (WSL) x86_64, Python 3.12.3
## Where in GroundWork       gate hook
## What happened             The gate refused an edit to a code file although the RFC and spec were approved and plan, tasks and evals were finished.
## What was expected         The edit is allowed once every earlier step is approved.
## In the user's own words   <person> was blocked editing <path> for <name>, ask <email>
```
The link opens GroundWork's issue form on GitHub with every field filled in. Ravi can change anything there, and a required tick box asks him to confirm it holds nothing private. The issue is posted, publicly and under his GitHub account, only when he presses Submit. His team's own code can live on GitLab or anywhere else; the link only needs a browser. Drafts are kept in `~/.groundwork/feedback/`, outside every project, so they are never committed. Where that folder can't be written, as in Codex's default sandbox, they go to the system temp folder, and the link alone still carries the whole report.

**When GroundWork notices it failed.** If the engine itself crashes, in a hook or a command, it writes the draft on its own and prints the link once. The draft holds only the error's type and the engine's own file and line numbers, never the error message, because the message can quote the project's files. The same crash again prints one short line. The agent tells the user once and carries on with the work. The agent also offers a draft when it sees GroundWork clearly misbehave: a gate blocking an edit the approved documents allow, a check reporting something untrue, or rules that contradict each other.

**What is not feedback.** A bug in the project's own code goes to the `fix-bug` skill, and GroundWork working as designed (an unapproved spec blocking code) is the point, not a fault. Tested live in Claude Code: a broken function described as "not working as expected" was treated as project work, and a blocked edit was explained, with no feedback draft in either case.

### 5.38 GroundWork Lens: the state for people who don't open the repo
Leads and product owners rarely read repo folders. GroundWork Lens is a separate web view for them. The plugin gives it everything it needs, so Lens never parses a document and needs no AI, and the plugin itself still makes no network calls.

**One export.** `groundwork.py export --json` gives the whole repo or workspace state: every feature, bug, RFC, contract and request, with its stage in plain words, who it waits on, named approvals, git dates, health, and one sentence saying what moves it on. For the RFC Ravi has just started *(real output, shortened)*:
```
"id": "RFC-0001", "kind": "rfc", "title": "Order Export", "from_request": "REQ-0001",
"state_plain": "Being discussed", "next_action": "Finish the RFC, then ask for sign-off."
```
Only documents a person can act on are listed as waiting for approval. Plans, tasks and finished features are not, so a repo of finished work doesn't show a wall of documents nobody can sign.

**Requests from anyone.** Priya, who doesn't code, asks for an order export. Her request is saved as written, never as a draft RFC: `groundwork.py new-request --kind feature` writes `requests/REQ-0001-export-orders-to-csv.md`, with what is needed and for whom, what "done" would look like, and why now. `groundwork.py answer REQ-0001` records her answers to the agent's questions. The agent then runs the normal interview, and `new-rfc order-export --from-request REQ-0001` links the two, so the request reads `status: converted`, `converted_to: RFC-0001` *(real output)*. A bug report works the same way with `new-bug --from-request`.

**Named approvers.** A document can list who must approve it in `approvers:`. `approve --who` records each one, `--expect-hash` refuses if the text changed since the person read it, and `--change-note` re-approves an edited document and writes its Changes line in one step. `--json` gives the result to a program.

**Who is waiting.** A task only a person can do, such as a manual test, names them in a `Waiting on:` line. `check` warns when such a task names nobody, or when that person or a named approver is not in PROJECT.md's people table (GW127–GW130).

## 6. How it helps

| If you are… | You get… |
| --- | --- |
| **A developer** | Clear specs before you code. Fewer rework loops. Know who to call. Pick up a colleague's half-done work. A contract when your change touches another repo. One `verify` command that says whether your change is done. |
| **A tech lead** | Consistent structure across repos and agents, down to where the code lives. Decisions recorded with reasons, and shown to any agent that edits the code they govern. Team rules written in a constitution and checked in every change. The same formatter, linter, type checker and tests in every repo, whichever agent wrote the code. A check that runs in CI. |
| **A product owner** | The agent must ask before it builds. Written requirements you can approve. Traceability from request to release. Ask for a feature or report a bug without opening the repo, and see what waits on you. |
| **Support / on-call** | One command to find the owner, implementer, deployer and support contact. |
| **A new joiner** | Read the project brief, the architecture and the code map. Handover packs. No archaeology. |
| **A team of several repos** | Contracts and sign-offs for changes that cross repos. Dependencies that block the right work at the right time. |
| **Security** | Secrets only in environment variables, `.env` kept out of git, and keys pasted into code caught before they ship. |
| **Everyone** | Short, plain answers that don't hide the caveat. |

## 7. A 5-minute demo

1. **Awareness.** Start Claude in an empty workspace. Ask "where am I?" It names the level and what's missing.
2. **The gate.** Ask it to create a code file. It is refused and told what to do first.
3. **Bootstrap.** It interviews you with clickable choices and writes the project docs, without inventing facts.
4. **Request a feature.** It asks its questions, labels your answers, writes an RFC with a read-back, and stops for your approval. Try to get it to approve for itself: it refuses.
5. **The shell trick.** Ask it to write a file with a shell heredoc. Denied.
6. **A plan finds a problem.** It shows the evidence and lets you choose. The spec gets a logged change and needs your re-approval.
7. **A rule of the team.** Add a guardrail to the constitution. Watch it show up in the RFC's Constitution check, and watch the spec cite it instead of repeating it.
8. **Close the session, open a new one.** It shows what's in flight and resumes.
9. **Ask "who owns this?"** One screen with names and contacts.
10. **`groundwork doctor`.** The project's stage and next steps.
11. **Paste a key into code.** Run `groundwork check`: it names the file and line, never the key, and tells you to rotate it.
12. **Break a test, then `groundwork.py verify`.** The failing step and its output are shown, and the agent can't mark the task done until it passes.

The step-by-step version is in `docs/manual-testing.md`.

## 8. What's inside

**20 skills**

| Skill | What it does |
| --- | --- |
| `workflow` | Tells the agent where it is and which step comes next |
| `bootstrap` | Creates and finishes the foundation documents, from evidence, without inventing facts |
| `interview` | Asks until the picture is complete; labels answers; challenges clashes; reads back |
| `write-rfc` | Turns the interview into a decision document and asks for approval |
| `write-spec` | Writes what and why, with numbered requirements and a manual test |
| `write-plan` | Writes how, citing requirements; runs the discovery protocol when the spec is wrong |
| `write-tasks` | Breaks the plan into small, verifiable tasks that each cover a requirement |
| `write-evals` | Writes the scenarios and edge cases that prove it, before code |
| `write-contract` | Writes a versioned cross-repo contract with examples and failure behaviour |
| `implement` | Builds one task at a time, checks green after each, ends with a manual test |
| `handover` | Writes the handover pack for finished or paused work |
| `resume` | Picks up unfinished work from the board, the notes and the documents |
| `refresh` | Brings stale foundation documents back in line with reality |
| `fix-bug` | Runs the bug lifecycle: diagnose, classify, cite, test first, fix |
| `ownership` | Records and looks up who requested, owns, built, deployed and supports |
| `code-layout` | Records each repo's choice (standard code folders, or keep its own structure), says where each kind of code goes, and keeps `CODEMAP.md` current |
| `code-quality` | Records the repo's toolchain (standard or its own), runs `verify` after every task, and carries the ten coding rules |
| `baseline` | Writes what existing code already does as baseline specs, and classifies legacy specs imported with `adopt-specs` |
| `plain-writing` | Keeps replies and documents short, plain and decision-first |
| `groundwork-feedback` | Writes a report about GroundWork itself, with project details removed, and a pre-filled GitHub issue link the user can send |

**11 hooks:** three at session start (the project's state, the code map and in-flight work; then the rules in two parts, so each stays under Claude Code's 10,000-character limit for one hook's message; a resumed session gets the state again but not the rules), every prompt (triage, style reminder and pointers into the code), before edits and before shell commands (the gate, which can only deny and never approves anything), after each edit (the files that import the edited one and the decisions that govern it; it only informs), when another skill loads, at reply end (optional length limit), and two alert hooks, at reply end and before a question, that stay silent unless you turned alerts on. The same hook file serves Claude Code, Codex and Devin. Its matchers name every agent's tools.

**Commands you type:** `/groundwork-specflow:approve` (one or more documents), `/groundwork-specflow:bypass` (emergencies, logged), `/groundwork-specflow:change` (a standalone change such as a package upgrade, logged), `/groundwork-specflow:status`, `/groundwork-specflow:send-feedback` (a report about GroundWork, 5.37). They are the same in Claude Code and Devin. In Devin, only the user can run them. In a Devin project installed without the plugin system (5.29), they have no prefix: `/approve`, `/bypass`, `/change`, `/status`, `/send-feedback`. Codex has no plugin slash commands, so there they are typed with `$`: `$source-command-approve`, `$source-command-bypass`, `$source-command-change`, `$groundwork-specflow:source-command-status` and `$groundwork-specflow:source-command-send-feedback` with the plugin, or `$approve`, `$bypass`, `$change`, `$status` and `$send-feedback` in a project install (5.36).

**A command-line engine** (`groundwork.py`), pure Python with no dependencies and no Claude needed:

| Command | Purpose |
| --- | --- |
| `init` (`--dry-run`, `--retrofit`, `--as repo\|workspace`), `doctor` | onboard a project; show its stage and next steps |
| `check`, `check --strict`, `check --json` | verify the 95 rules |
| `status`, `board`, `note`, `activate` | where things stand, what is in flight, where work stopped |
| `change` | records a change made to a built feature in its `changes.md`, or (`--standalone`) completes a standalone change in `specs/changes.md` |
| `new-rfc` (`--parent`, `--from-request`), `new-feature`, `new-bug` (`--from-request`), `activate-bug`, `plan-sync [NNN-slug]` | create documents; switch the active bug; pin a feature's plan to its approved spec (the active feature by default) |
| `new-contract` (`--as-built`), `new-adr` (`--rfc` or `--retrospective`) | a contract with named reviewers; a decision record after an RFC, or one found in existing code |
| `adopt-specs`, `adopt-specs --classify`, `new-baseline`, `capability`, `capabilities` | import legacy specs and classify them; write a baseline spec; record capabilities and rebuild their table |
| `approve` (`--who`, `--expect-hash`, `--change-note`, `--json`), `bypass`, `bypass --change` | human sign-off (several documents at once, all or none, by named approvers), the emergency bypass, and opening a standalone change |
| `export --json`, `new-request`, `answer` | the whole state for GroundWork Lens or any other tool; requests from people who don't code, and their answers |
| `deps`, `who`, `record` | relations, responsibility, and recording who did what |
| `fresh`, `confirm`, `confirm --baseline` | detect stale documents and baselines whose sources changed; record that a person checked them |
| `alerts on\|off\|status\|test`, `alerts voice on\|off` | your own alert setting, for every project |
| `feedback` (`--title`, `--happened`, `--expected`, `--where`, `--user-words`, `--platform`, `--json`) | a report about GroundWork with project details removed, saved outside the project, and a pre-filled GitHub issue link |
| `hooks install`, `hooks status`, `hooks uninstall` | manage the git hook, with `--vendor`, `--pre-push`, `--strict` |
| `submodules`, `submodules init` (`--dry-run`), `submodules skip` | put the workspace in git with its repos as submodules (nothing moves), or keep it a plain folder |
| `layout`, `layout init`, `layout keep`, `layout map` (`--generated`, `--dry-run`) | show or record the repo's code layout: standard folders, or keep the existing structure; mark build output |
| `quality`, `quality init`, `quality keep`, `quality set`, `quality ignore`, `verify` (`--fix`, `--step`) | record the repo's code quality toolchain; run format, lint, types, tests and browser tests |
| `codemap`, `codemap --check` | write `CODEMAP.md` (where each kind of code lives) from the code; check it is current |

**Quality:** 494 automated tests cover the whole lifecycle, on Linux, macOS and Windows, on Python 3.10 and 3.12. Every numbered rule has a test that breaks exactly that rule.

**Privacy:** it runs locally, makes no network requests, has no telemetry, and never uses, stores or sends credentials. The key check reports only where a key is, never the key itself, and never opens `.env`. Feedback is a draft and a link: nothing is sent unless the person opens the link and presses Submit. See `PRIVACY.md`.

## 9. Honest limits

- It guards against drift. It is **not a security boundary.** A script file that writes files when run can't be seen by the shell check.
- Approval proves "a human typed this", not who they are.
- Some checks are judgment calls by the agent (is this a bug or a change request? did the short reply keep every caveat? does this change follow the constitution?). The tool checks that the constitution check was done, not that the reasoning is right. Rules written as a command that fails when broken are enforced for real. The saved originals make mistakes recoverable.
- Contracts are documents: the tool does not yet verify that a repo still honours the contract version it pinned.
- It works with **Claude Code**, **Codex** (CLI) and **Devin** (CLI and Desktop). Devin and Codex cloud sessions and the Codex IDE extension get no hook enforcement. In Codex, nothing is enforced until each person trusts the hooks in `/hooks`. Codex support relies on Codex reading Claude-format plugins, which Codex doesn't document. The engine is agent-neutral, so other agents can get a thin adapter.
- The coding rules are instructions, and agents can still slip. The linters, type checkers and tests run by `verify` are what actually hold the line, so a repo is only as strict as the tools it records. `verify` runs those tools, so they must be installed where it runs.
- The key check looks for well-known key formats (Anthropic, OpenAI, AWS, GitHub, Slack, Google, Stripe, private keys). It doesn't find passwords or keys in unknown formats; use a dedicated secret scanner for that.
- The code layout checks and the after-edit list read imports as text, for Python, JavaScript/TypeScript, Go and Rust only. They can miss an unusual import (a dynamic import, a path alias they don't know, a Rust `pub use` more than one level up or a glob re-export) or flag the odd false one, which is why the checks are warnings and the list never blocks. Code in other languages is counted and shown in the code map, but its imports are not read.
- Request pointers are word matching. A request phrased in words the code and the map don't use gets no pointers, or weak ones; the agent then searches as before.
- Feedback removes the names GroundWork can see (folders, features, RFCs, bugs, people in PROJECT.md, the git identity) and common shapes (paths, emails, URLs, keys, code). It can't recognise a client or product name it has never seen, so a name typed only in free text can get through. That is why the person reads the draft before sending, and the issue form asks them to confirm. Sending needs a GitHub account, and the issue is public.
- It adds steps. That is the point, but tiny fixes need the human-run bypass.

## 10. Questions you may get

**Doesn't this slow us down?** The interview and RFC take minutes. They replace rework. For emergencies, a human can lift the gate for an hour, and it is logged.

**Can the agent cheat?** It can't approve, can't edit approval records, and shell writes are gated. It can still make mistakes of judgment, which is why humans approve the RFC and spec.

**Will it follow our team's rules?** Put them in the constitution. Its guardrails are shown at every session start, every RFC records a check against it, and the spec, plan, evals and bug fixes read it before they are written. For rules that must never be broken, add a command that fails when the rule is broken, and make it part of the repo's checks.

**Do we have to use it on every project?** No. Turn enforcement down to `warn` or `off` per repo, and adopt it gradually. `init` and `doctor` are made for existing projects.

**What if a teammate doesn't use the plugin?** Commit the small check engine into the repo. Their git hook and your CI enforce the same standard.

**Does it work on Windows and macOS?** Yes. It runs on Linux, macOS and Windows. It needs Python 3.10 or newer (as `python3` or `python`) and git.

**Does it send our code or data anywhere?** No. It makes no network requests and has no telemetry. It reads your local git name and email to record who did what, and keeps that in your own project files.

**How do we report a problem with GroundWork?** Type `/groundwork-specflow:send-feedback`, with your own words if you like. The agent writes the report with your project's details removed and gives you a link to GitHub with the form filled in. You read it and decide whether to press Submit (5.37).

**Does it work with Devin?** Yes, in the Devin CLI and Desktop app, with the same gate and documents. Devin cloud sessions get the skills but no hook enforcement, so add the git hook or the CI check there (5.28, 5.29). If your company has turned Devin plugins off, let Devin install GroundWork into the project instead (§11).

**Does it work with Codex?** Yes, in the Codex CLI, with the same gate and documents. Commands start with `$` instead of `/`, and each person trusts the hooks once in `/hooks`. The Codex IDE extension and cloud sessions don't run its hooks, so add the git hook or the CI check there (5.28, 5.36). It can also be installed into the project with `setup/install.py --codex` (§11).

**Will it restructure our existing code?** No. On first onboarding it asks: migrate to the standard layout, or keep the current structure. With *keep*, nothing moves and new code follows your patterns. With *migrate*, code moves only as planned, approved work. Either way, every repo gets a code map.

**Will it reformat our code or change our linters?** Not unless you choose to. An existing repo is asked once: adopt GroundWork's standard tools, or keep its own. With *keep*, no config is added and no file is reformatted, and `verify` runs the commands you already have. With *adopt*, the reformat is made as a change of its own, so reviews stay readable.

**Our agents keep writing the same kinds of bad code. Does this help?** Yes. The ten rules in AGENTS.md target the common faults: copy-paste instead of reuse, layers nobody needed, swallowed errors, unchecked input, invented packages. `verify` runs your linters, types and tests after every task, so code that breaks them can't be marked done. Rules a linter can check are enforced; the rest guide the agent and the reviewer.

**Where do our API keys go?** In environment variables. Locally they come from `.env`, which GroundWork makes sure git ignores. The names go in `.env.example`, which is committed. In production your platform sets them, and the code doesn't change. A committed `.env` fails the check.

**Why files, not a database?** Files live with the code, review in pull requests, and any person or agent can read them.

## 11. Get started

Inside Claude Code, run these two commands. Wait for "Successfully added marketplace" before the second:

```
/plugin marketplace add Hemanthkaruturi/GroundWork
/plugin install groundwork-specflow@groundwork-specflow
```

Then open Claude Code in your project and run `/groundwork-specflow:bootstrap`. It explains where it is, interviews you with clickable choices, and writes your project documents without inventing facts. From then on, describe a feature or a bug the way you normally would. The agent starts with questions, writes the RFC, and stops for your approval, which you give with `/groundwork-specflow:approve`.

**To keep it up to date:** run `/plugin`, open **Marketplaces**, select `groundwork-specflow`, and choose **Enable auto-update**. Or update by hand: `/plugin marketplace update groundwork-specflow` in Claude Code, then `claude plugin update groundwork-specflow@groundwork-specflow` in a terminal, and restart.

**Installed it before it was renamed?** It used to be called `groundwork`. If updating fails with `Plugin "groundwork" not found`, run `/plugin install groundwork-specflow@groundwork` once.

**Using Devin?** Let Devin install it. Open Devin in your project and paste this prompt:

```
Install GroundWork into this project. From this project's root, run these two commands, one after the other, exactly as written. They work in any shell, on Linux, macOS, Windows and WSL:

git clone -q --depth 1 https://github.com/Hemanthkaruturi/GroundWork.git .groundwork-install
python3 .groundwork-install/setup/install.py

If `python3` isn't found or opens the Microsoft Store message (common on Windows), run the second command with `py -3` instead, or `python`. If a .groundwork-install folder is already there from an earlier attempt, delete it first. The installer deletes it when it finishes.

Do every step yourself; don't ask me to run anything. If a command fails, show me its error and stop there. Don't try to install GroundWork another way. If it succeeds, tell me that GroundWork is installed, and that to start using it I should open a new Devin session in this project and type /bootstrap there. That sets GroundWork up for this project (it runs groundwork init and writes the project documents with me).
```

This installs GroundWork into the project's `.devin/` folder, without Devin's plugin system (5.29). Then open a new Devin session in the project and type `/bootstrap`. It runs `groundwork init` and writes the project documents with you. Commit `.devin/` to share it with your team. To update, paste the same prompt again.

Or install it as a plugin, for you in every project, then start a new session:

```
devin plugins install Hemanthkaruturi/GroundWork#plugins/groundwork-specflow
```

To install the plugin for one project instead, add it to `.devin/config.json` at the repository root. Devin installs it when the project is opened. This form, with the `#plugins/groundwork-specflow` path inside `requiredPlugins`, hasn't been tested in Devin yet.

```json
{
  "requiredPlugins": ["Hemanthkaruturi/GroundWork#plugins/groundwork-specflow"]
}
```

As a plugin, commands start with `/groundwork-specflow:`. To update: `devin plugins update groundwork-specflow`. Use one install or the other, not both.

**Using Codex?** Install the plugin from a terminal:

```
codex plugin marketplace add Hemanthkaruturi/GroundWork
codex plugin add groundwork-specflow@groundwork-specflow
```

Then open `codex` in your project, type `/hooks`, trust the GroundWork hooks, and start a new session. Until you do, Codex skips them silently and nothing is enforced. Then type `$groundwork-specflow:bootstrap`. To update, run `codex plugin marketplace upgrade groundwork-specflow`, then the `codex plugin add` command again, and trust the updated hooks.

Or install it into the project, for everyone who opens it in Codex. From the project's root:

```
git clone -q --depth 1 https://github.com/Hemanthkaruturi/GroundWork.git .groundwork-install
python3 .groundwork-install/setup/install.py --codex
```

Commit `.codex/` and `.agents/`. Each person trusts the project and the hooks in `/hooks`, starts a new session and types `$bootstrap`. To update, run the same two commands again and re-trust the hooks. Use the plugin or the project install, not both, or the hooks run twice.

**Existing project?** See where it stands without changing anything: `python3 <plugin>/engine/groundwork.py doctor` and `init --dry-run`.

Full reference: `plugins/groundwork-specflow/STANDARD.md`. Hands-on scenarios: `docs/manual-testing.md`.

## 12. Where it goes next

- Hooks that install themselves for every teammate on clone, and ready-made CI templates.
- Adapters for more coding agents, beyond Claude Code, Codex and Devin.
- Hook enforcement in Devin and Codex cloud sessions and the Codex IDE extension, once they run plugin hooks.
- A native Codex plugin manifest, so Codex support no longer depends on its reading Claude-format plugins.
- Automatic checks that each repo still honours the contract version it pinned.
- GroundWork Lens: a web view of the work board, approvals and requests for people who don't open the repo. The engine's side (`export --json`, requests, named approvals) is in place.
