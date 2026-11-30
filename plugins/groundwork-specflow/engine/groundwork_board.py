"""The work board: everything in flight, derived from files — so any session can resume any work.

Nothing here is remembered by an agent. RFCs being interviewed, approved RFCs with no spec yet, features
part-way through spec → plan → tasks → evals → build, and open bugs are all read from disk, ordered by
when they were last touched, each with the single next action.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import groundwork_bugs as B
import groundwork_core as C
import groundwork_requests as RQ

SKILL_FOR = {
    "rfc": "write-rfc",
    "spec": "write-spec",
    "plan": "write-plan",
    "tasks": "write-tasks",
    "evals": "write-evals",
    "implement": "implement",
    "verify": "implement",
    "handover": "handover",
    "deps": "resume",
    "bug": "fix-bug",
    "request": "interview",
    "classify": "baseline",
    "baseline": "baseline",
}


@dataclass
class Work:
    kind: str  # rfc | feature | bug
    ref: str  # RFC-0001 | repo/001-slug | repo/bugs/001-slug
    label: str
    state: str
    next: str
    skill: str
    mtime: float = 0.0
    active: bool = False
    note: str = ""
    blocked_by: list[str] = field(default_factory=list)
    repo: str = ""
    owner: str = ""

    def age(self) -> str:
        d = time.time() - self.mtime
        return (
            "just now"
            if d < 90
            else f"{int(d // 60)}m ago"
            if d < 5400
            else f"{int(d // 3600)}h ago"
            if d < 172800
            else f"{int(d // 86400)}d ago"
        )


def git_file_dates(root: Path, max_commits: int = 1000) -> dict[str, float]:
    """Single-pass git log returning {repo-relative POSIX path: newest commit epoch seconds}."""
    if not root or not (root / ".git").exists():
        return {}
    try:
        res = subprocess.run(
            [
                "git",
                "-c",
                "core.hooksPath=/dev/null",
                "-C",
                str(root),
                "log",
                f"-n{max_commits}",
                "--format=%ct",
                "--name-only",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if res.returncode != 0:
        return {}
    dates: dict[str, float] = {}
    cur_ts = 0.0
    for raw in res.stdout.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.isdigit():
            cur_ts = float(s)
        elif cur_ts > 0.0 and s not in dates:
            dates[s] = cur_ts
    return dates


def _newest(
    p: Path, dates: dict[str, float] | None = None, root: Path | None = None
) -> float:
    if dates and root:
        try:
            rel = p.resolve().relative_to(root.resolve()).as_posix()
            if p.is_file():
                if rel in dates:
                    return dates[rel]
            elif p.is_dir():
                pref = rel.rstrip("/") + "/"
                hits = [
                    dt
                    for fpath, dt in dates.items()
                    if fpath == rel or fpath.startswith(pref)
                ]
                if hits:
                    return max(hits)
        except ValueError:
            pass
    try:
        files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file()]
        return max((f.stat().st_mtime for f in files), default=0.0)
    except OSError:
        return 0.0


def last_note(path: Path) -> str:
    try:
        lines = [
            ln
            for ln in (path / "log.md").read_text(encoding="utf-8").splitlines()
            if ln.startswith("- ")
        ]
        return lines[-1][2:] if lines else ""
    except OSError:
        return ""


def _contexts(ctx: C.Ctx) -> list[C.Ctx]:
    if ctx.level == "workspace":
        return [C.detect(k, ctx.workspace) for k in C.child_repos(ctx.workspace)]
    return [ctx] if ctx.level in ("repo", "standalone") else []


def interview_rows(text: str) -> int:
    sec = re.search(r"^## 3\.[^\n]*\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    rows = [
        ln for ln in (sec.group(1).splitlines() if sec else []) if ln.startswith("|")
    ]
    rows = [r for r in rows[2:] if not C.PLACEHOLDER.search(r)]
    return len(rows)


def collect(ctx: C.Ctx, include_done: bool = False) -> list[Work]:
    if ctx.level == "unknown":
        return []
    out: list[Work] = []
    repos = _contexts(ctx)
    prefix = ctx.level == "workspace"
    git_dates: dict[Path, dict[str, float]] = {}

    def _dates_for(root: Path | None) -> tuple[dict[str, float], Path | None]:
        if not root:
            return {}, None
        rkey = root.resolve()
        if rkey not in git_dates:
            git_dates[rkey] = git_file_dates(rkey)
        return git_dates[rkey], rkey

    # every spec's RFC citation, for "does this RFC have a spec yet?" (keyed by the RFC file: a repo
    # and the workspace each number their own RFCs)
    cited: dict[Path, list[str]] = {}
    for rc in repos:
        for fdir in C.feature_dirs(rc):
            m, body = (
                C.split_fm((fdir / "spec.md").read_text(encoding="utf-8"))
                if (fdir / "spec.md").is_file()
                else ({}, "")
            )
            name = f"{rc.repo.name}/{fdir.name}" if prefix else fdir.name
            # An RFC that amends a built feature is carried by that spec's `## Changes` entry, not a new spec.
            changes = re.search(
                r"^## Changes\b(.*?)(?=^## |\Z)", body, re.MULTILINE | re.DOTALL
            )
            amending = (
                set(re.findall(r"(?:\bworkspace/)?\bRFC-\d{4}\b", changes.group(1)))
                if changes
                else set()
            )
            for rid in ({m["rfc"]} if m.get("rfc") else set()) | amending:
                rp = C.find_rfc(rc, rid)
                if rp and name not in cited.get(rp.resolve(), []):
                    cited.setdefault(rp.resolve(), []).append(name)
    # this level's RFCs, and from the workspace also each repo's own (labelled repo/RFC-000N)
    owners = [(ctx, "")] + (
        [(rc, rc.repo.name + "/") for rc in repos] if prefix else []
    )
    rf = [(oc, pre, r) for oc, pre in owners for r in C.rfcs(oc)]
    children: dict[
        Path, list[str]
    ] = {}  # workspace RFC -> the repo RFCs that are its shares
    superseded: set[Path] = set()
    for oc, pre, r in rf:
        _, par = C.rfc_parent(oc, r.meta)
        if par is not None:
            children.setdefault(par.resolve(), []).append(pre + C.rfc_id(r.path))
        if r.approved:
            for x in C.list_of(r.meta, "supersedes"):
                sp = C.find_rfc(oc, x)
                if sp:
                    superseded.add(sp.resolve())
    for oc, pre, r in rf:
        key = r.path.resolve()
        rid = pre + (r.meta.get("id") or r.path.stem)
        if key in superseded and not include_done:
            continue
        cross = oc.level == "workspace"
        pref, par = C.rfc_parent(oc, r.meta)
        text = r.path.read_text(encoding="utf-8")
        n = interview_rows(text)
        label = f"{rid} {r.meta.get('title', '')}".strip()
        if not r.approved:
            state = (
                "stale — edited after approval; needs re-approval (status shows what changed)"
                if r.status == "stale"
                else f"in review ({C.signoffs_label(r)} sign-offs)"
                if r.status == "in-review"
                else f"drafting — {n} interview answer(s) recorded, {r.placeholders} open marker(s)"
            )
            nxt = (
                ("ask the user to review and run /groundwork-specflow:approve " + rid)
                if r.status in ("in-review", "stale") or (r.placeholders == 0)
                else "continue the interview / finish the RFC (interview, write-rfc skills)"
            )
            blocked = []
            if par is not None and not C.doc_state(par, oc).approved:
                nxt = f"get {pref} approved first; this repo RFC is its share"
                blocked = [pref]
            oc_dates, oc_root = _dates_for(oc.rfc_home)
            out.append(
                Work(
                    "rfc",
                    rid,
                    label,
                    state,
                    nxt,
                    "write-rfc" if r.placeholders else "resume",
                    _newest(r.path, oc_dates, oc_root),
                    blocked_by=blocked,
                    owner=str(r.meta.get("owner", "")),
                )
            )
        elif cross and not cited.get(key) and not children.get(key):
            oc_dates, oc_root = _dates_for(oc.rfc_home)
            out.append(
                Work(
                    "rfc",
                    rid,
                    label,
                    "approved — no repo RFC yet",
                    f"in each repo it touches, write that repo's RFC: new-rfc <slug> --parent {rid} (write-rfc skill)",
                    "write-rfc",
                    _newest(r.path, oc_dates, oc_root),
                    owner=str(r.meta.get("owner", "")),
                )
            )
        elif not cross and not cited.get(key):
            oc_dates, oc_root = _dates_for(oc.rfc_home)
            out.append(
                Work(
                    "rfc",
                    rid,
                    label,
                    "approved — no spec yet",
                    "write the spec in this repo (write-spec skill)",
                    "write-spec",
                    _newest(r.path, oc_dates, oc_root),
                    owner=str(r.meta.get("owner", "")),
                )
            )
        elif include_done:
            oc_dates, oc_root = _dates_for(oc.rfc_home)
            done = ["specs: " + ", ".join(cited[key])] if cited.get(key) else []
            done += (
                ["repo RFCs: " + ", ".join(children[key])] if children.get(key) else []
            )
            out.append(
                Work(
                    "rfc",
                    rid,
                    label,
                    "approved, " + "; ".join(done),
                    "",
                    "",
                    _newest(r.path, oc_dates, oc_root),
                )
            )
    for rc in repos:
        rname = rc.repo.name
        act = C.active_slug(rc)
        rc_dates, rc_root = _dates_for(rc.repo)
        for fdir in C.feature_dirs(rc):
            if not (fdir / "spec.md").is_file():
                continue
            meta = C.spec_meta(fdir)
            if C.origin(meta):
                # baselines and imports are references, never implementation work; `--all` lists them
                if not include_done:
                    continue
                st = C.feature_steps(rc, fdir.name)[0]
                out.append(
                    Work(
                        "baseline" if C.is_baseline(meta) else "import",
                        f"{rname}/{fdir.name}" if prefix else fdir.name,
                        f"{rname}/{fdir.name}" if prefix else fdir.name,
                        st.detail,
                        "" if st.ok else C.INSTRUCTIONS.get(st.key, ""),
                        "baseline",
                        _newest(fdir, rc_dates, rc_root),
                        repo=rname,
                        owner=str(meta.get("owner", "")),
                    )
                )
                continue
            steps = C.feature_steps(rc, fdir.name)
            done, total = C.task_counts(rc, fdir.name)
            bad = next((s for s in steps if not s.ok), None)
            spec = C.doc_state(fdir / "spec.md", rc)
            blocked = C.dependency_problems(rc, spec)
            if bad:
                phase, state = bad.key, bad.detail
                nxt = C.INSTRUCTIONS.get(bad.key, "")
            elif total and done == total and C.evals_status(fdir) in ("pending", "failed"):
                evals = C.evals_status(fdir)
                phase, state = "verify", f"built — evals {evals} ({done}/{total})"
                nxt = C.EVALS_HOW.format(evals="evals.md")
            elif total and done == total:
                if not include_done:
                    continue
                phase, state, nxt = "done", f"implemented ({done}/{total})", ""
            else:
                phase, state = "implement", f"building — tasks {done}/{total}"
                nxt = "continue the next unchecked task (implement skill)"
            out.append(
                Work(
                    "feature",
                    f"{rname}/{fdir.name}" if prefix else fdir.name,
                    f"{rname}/{fdir.name}" if prefix else fdir.name,
                    state,
                    nxt,
                    SKILL_FOR.get(phase, "resume"),
                    _newest(fdir, rc_dates, rc_root),
                    active=(act == fdir.name),
                    note=last_note(fdir),
                    blocked_by=blocked,
                    repo=rname,
                    owner=str(spec.meta.get("owner", "")),
                )
            )
        abug = B.active_bug(rc)
        for bp in B.bug_paths(rc):
            b = B.bug_state(rc, bp.stem)
            if b.status == "closed" and not include_done:
                continue
            out.append(
                Work(
                    "bug",
                    f"{rname}/bugs/{bp.stem}" if prefix else f"bugs/{bp.stem}",
                    (f"{rname}/" if prefix else "") + f"bug {bp.stem}",
                    f"{b.status} ({b.classification})",
                    b.next,
                    "fix-bug",
                    _newest(bp, rc_dates, rc_root),
                    active=(abug == bp.stem),
                    repo=rname,
                    owner=str(
                        C.split_fm(bp.read_text(encoding="utf-8"))[0].get("owner", "")
                    ),
                )
            )
    # Non-technical requests (`requests/REQ-NNNN-*.md`)
    req_roots: list[tuple[Path, str]] = []
    if ctx.workspace:
        req_roots.append((ctx.workspace, ""))
    for rc in repos:
        if rc.repo and rc.repo not in [r for r, _ in req_roots]:
            req_roots.append((rc.repo, f"{rc.repo.name}/" if prefix else ""))
    for req_root, rpre in req_roots:
        rdates, rroot = _dates_for(req_root)
        for rp in RQ.request_paths(req_root):
            ri = RQ.request_info(rp)
            st = ri["status"]
            if st in ("converted", "declined") and not include_done:
                continue
            req_id = ri["id"]
            if st == "questions":
                n_q = len(ri["unanswered"]) or len(ri["questions"])
                state = (
                    f"questions ({n_q} open) — waiting on "
                    f"{ri['requested_by'] or 'requester'}"
                )
                nxt = f"answer questions (groundwork.py answer {req_id} --fields ...)"
            elif st == "interviewing":
                state = "interviewing"
                nxt = f"finish interview and convert (new-rfc/new-bug --from-request {req_id})"
            elif st == "converted":
                state = f"converted -> {ri['converted_to']}"
                nxt = ""
            elif st == "declined":
                reason = ri["declined_reason"]
                state = "declined" + (f" ({reason})" if reason else "")
                nxt = ""
            else:
                state = f"new ({ri['kind']}) — waiting for interview"
                nxt = (
                    "interview the requester (interview skill)"
                    if ri["kind"] == "feature"
                    else "triage bug request (fix-bug skill)"
                )
            out.append(
                Work(
                    "request",
                    f"{rpre}{req_id}",
                    f"{rpre}{req_id} {ri['title']}".strip(),
                    state,
                    nxt,
                    "interview" if ri["kind"] == "feature" else "fix-bug",
                    _newest(rp, rdates, rroot),
                    repo=req_root.name,
                    owner=ri["requested_by"],
                )
            )
    out.sort(key=lambda w: (not w.active, -w.mtime))
    return out


def render(items: list[Work], review: list[str] | None = None) -> str:
    if not items:
        return "\n".join(["Nothing in flight.", *(review or [])])
    lines = ["IN FLIGHT (active first, then most recently touched)"]
    for i, w in enumerate(items, 1):
        lines.append(
            f"{i:>2}. [{w.kind}] {w.label} — {w.state}  ({w.age()}){'  ← active' if w.active else ''}"
        )
        if w.next:
            lines.append(f"      next: {w.next}")
        if w.blocked_by:
            lines.append(f"      blocked by: {'; '.join(w.blocked_by)}")
        if w.owner:
            lines.append(f"      owner: {w.owner}")
        if w.note:
            lines.append(f"      last note: {w.note}")
    if review:
        lines += ["", *review]
    return "\n".join(lines)


def to_json(items: list[Work]) -> str:
    return json.dumps([{**w.__dict__} for w in items], indent=2)


def add_note(ctx: C.Ctx, text: str) -> Path:
    """Append a dated line to the active feature's log.md, else the active bug's, else the journal."""
    stamp = time.strftime("%F %H:%M")
    line = f"- {stamp} ({C.signer()}): {text.strip()}\n"
    if (
        ctx.repo
        and C.active_slug(ctx)
        and (ctx.repo / "specs" / C.active_slug(ctx)).is_dir()
    ):
        target = ctx.repo / "specs" / C.active_slug(ctx) / "log.md"
    else:
        target = (
            (ctx.workspace if ctx.level == "workspace" else (ctx.repo or ctx.root))
            / ".groundwork"
            / "journal.md"
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() and target.name == "log.md":
        target.write_text(
            "# Log\n\n> Append-only. Where work stopped, decisions taken on the way, what to do next.\n\n",
            encoding="utf-8",
        )
    with target.open("a", encoding="utf-8") as f:
        f.write(line)
    return target
