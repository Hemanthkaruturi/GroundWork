"""GroundWork JSON snapshot exporter (schema_version 1.0)."""

from __future__ import annotations

import difflib
import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import groundwork_bugs as B
import groundwork_check as K
import groundwork_contracts as CT
import groundwork_core as C
import groundwork_doctor as D
import groundwork_next as NEXT
import groundwork_people as P
import groundwork_requests as RQ
import groundwork_secrets as S
import groundwork_stale as ST

SCHEMA_VERSION = "1.0"

EXPORT_PATHS = [
    "DECISIONS/",
    "specs/",
    "bugs/",
    "requests/",
    ".groundwork/",
    "PROJECT.md",
    "ARCHITECTURE.md",
    "AGENTS.md",
    "CONSTITUTION.md",
    "CONTRACTS/",
    ".gitmodules",
]

MANUAL_TASK_RE = re.compile(
    r"\b(?:by hand|manual(?:ly)?|go-live|sign-?off|browser look|buy a plan|credentials)\b",
    re.IGNORECASE,
)


def engine_version() -> str:
    """Read plugin version from .claude-plugin/plugin.json, falling back gracefully."""
    plugin_json = Path(__file__).resolve().parents[1] / ".claude-plugin" / "plugin.json"
    try:
        data = json.loads(plugin_json.read_text(encoding="utf-8"))
        return str(data.get("version") or "0.1.36")
    except (OSError, ValueError):
        return "0.1.36"


def _redact_line(line: str) -> str:
    for label, pat in S.KEY_PATTERNS:
        if pat.search(line):
            return f"[redacted: {label}]"
    return line


def redact_lines(text: str) -> str:
    """Replace any line matching a secret pattern with a safe redaction notice."""
    if not text:
        return ""
    return "\n".join(_redact_line(ln) for ln in text.replace("\r\n", "\n").splitlines())


def _is_secret_line(line: str) -> bool:
    return any(pat.search(line) for _, pat in S.KEY_PATTERNS)


def _extract_section(body: str, heading_pattern: str) -> str:
    lines = (body or "").replace("\r\n", "\n").splitlines()
    rx = re.compile(heading_pattern, re.IGNORECASE)
    capture = False
    buf: list[str] = []
    for line in lines:
        hm = re.match(r"^(#{1,3})\s+(.*)$", line.strip())
        if hm:
            if capture:
                break
            if rx.search(hm.group(2).strip()):
                capture = True
            continue
        if capture:
            buf.append(line)
    # Strip HTML comments and placeholder lines so summaries stay crisp
    cleaned = [
        ln
        for ln in buf
        if not ln.strip().startswith("<!--") and not ln.strip().startswith("> ")
    ]
    return "\n".join(cleaned).strip()


def _utc_now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _run_git(root: Path, args: list[str]) -> subprocess.CompletedProcess[str] | None:
    if not (root / ".git").exists():
        return None
    try:
        return subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", "-C", str(root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=25,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _git_head_and_branch(root: Path) -> tuple[str, str]:
    sha = ""
    branch = "main"
    r1 = _run_git(root, ["rev-parse", "--short", "HEAD"])
    if r1 and r1.returncode == 0:
        sha = r1.stdout.strip()
    r2 = _run_git(root, ["rev-parse", "--abbrev-ref", "HEAD"])
    if r2 and r2.returncode == 0:
        b = r2.stdout.strip()
        if b and b != "HEAD":
            branch = b
    return sha, branch


def scan_git_history(
    root: Path, max_commits: int = 1000
) -> tuple[dict[str, str], list[dict[str, Any]]]:
    """Single-pass git log returning ({path: last_commit_iso}, commit_dicts)."""
    res = _run_git(
        root,
        [
            "log",
            f"-n{max_commits}",
            "--format=%h%x1f%aI%x1f%an%x1f%ae%x1f%s",
            "--name-only",
        ],
    )
    if not res or res.returncode != 0:
        return {}, []
    file_dates: dict[str, str] = {}
    commits: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for raw in res.stdout.splitlines():
        if "\x1f" in raw:
            if cur is not None:
                commits.append(cur)
            parts = raw.split("\x1f", 4)
            if len(parts) == 5:
                h, at_iso, author, email, subj = parts
                cur = {
                    "hash": h.strip(),
                    "at": at_iso.strip(),
                    "author": author.strip(),
                    "email": email.strip(),
                    "subject": _redact_line(subj.strip()),
                    "files": [],
                }
            else:
                cur = None
        else:
            fpath = raw.strip()
            if fpath and cur is not None:
                cur["files"].append(fpath)
                if fpath not in file_dates:
                    file_dates[fpath] = cur["at"]
    if cur is not None:
        commits.append(cur)
    return file_dates, commits


def _last_date_for_paths(
    file_dates: dict[str, str], paths: list[str], prefixes: list[str] | None = None
) -> str:
    cands = [file_dates[p] for p in paths if p in file_dates]
    for pref in prefixes or []:
        norm = pref.rstrip("/") + "/"
        cands.extend(
            dt for fp, dt in file_dates.items() if fp == pref or fp.startswith(norm)
        )
    return max(cands) if cands else ""


def _link_commits(
    commits: list[dict[str, Any]],
    prefixes: list[str],
    tokens: list[str],
    limit: int = 20,
) -> list[dict[str, str]]:
    pats = [
        re.compile(rf"\b{re.escape(tok)}\b", re.IGNORECASE) for tok in tokens if tok
    ]
    out: list[dict[str, str]] = []
    for c in commits:
        matched = False
        for fp in c.get("files", []):
            for pref in prefixes:
                norm = pref.rstrip("/")
                if fp == norm or fp.startswith(norm + "/"):
                    matched = True
                    break
            if matched:
                break
        if not matched:
            subj = c.get("subject", "")
            matched = any(p.search(subj) for p in pats)
        if matched:
            out.append(
                {
                    "hash": c["hash"],
                    "at": c["at"],
                    "author": c["author"],
                    "subject": c["subject"],
                }
            )
            if len(out) >= limit:
                break
    return out


def awaits_approval(doc: dict[str, Any], item_stage: str = "") -> bool:
    """Whether a document is waiting on a person's sign-off ("Ready for approval").

    Waiting: some sign-offs given but not all (in-review), or edited after approval
    (stale). A draft waits only when it is a gated document (RFC or spec), finished
    enough that approve would accept it, and its work has not started building.
    Drafts of plans, tasks, evals and handovers are never gated, and documents of
    work that is built or done are leftovers, not requests for sign-off.
    """
    state = doc.get("approval")
    if state in ("in-review", "stale"):
        return True
    return (
        state == "draft"
        and doc.get("type") in ("rfc", "spec")
        and bool(doc.get("can_approve"))
        and item_stage not in ("build", "verify", "handover", "signoff", "done")
    )


def _doc_type_for_path(rel_path: str) -> str:
    p = rel_path.replace("\\", "/")
    if p.startswith("DECISIONS/RFC-"):
        return "rfc"
    if p.startswith("DECISIONS/ADR-"):
        return "adr"
    if p.startswith("bugs/"):
        return "bug"
    if p.startswith("requests/"):
        return "request"
    if p.startswith("CONTRACTS/"):
        return "contract"
    stem = Path(p).stem.lower()
    if stem in ("spec", "plan", "tasks", "evals", "handover", "log", "changes"):
        return stem
    return "document"


def _people_records(ctx: C.Ctx) -> list[dict[str, Any]]:
    ppl = P.people(ctx)
    records = []
    for p in ppl:
        aliases: list[str] = []
        if p.contact:
            for tok in re.split(r"[\s,;<>()]+", p.contact):
                t = tok.strip()
                if t and "@" in t and t not in aliases:
                    aliases.append(t)
        records.append(
            {
                "name": p.name,
                "role": p.role,
                "owns": p.owns,
                "contact": p.contact,
                "aliases": aliases,
            }
        )
    return records


def _resolve_name(raw: str, ppl_objects: list[P.Person]) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    hit = P.resolve(ppl_objects, s)
    return hit.name if hit else s


def _enrich_aliases(
    records: list[dict[str, Any]],
    ppl_objects: list[P.Person],
    approvals: dict[str, Any],
    ledger: list[dict[str, Any]],
    commits: list[dict[str, Any]],
) -> None:
    by_name = {r["name"]: r for r in records}

    def _add(candidate: str, extra: str = "") -> None:
        c = (candidate or "").strip()
        if not c:
            return
        hit = P.resolve(ppl_objects, c)
        if hit is None and extra:
            hit = P.resolve(ppl_objects, extra)
        if hit is None:
            return
        rec = by_name.get(hit.name)
        if not rec:
            return
        for val in (c, extra):
            v = (val or "").strip()
            if v and v != hit.name and v not in rec["aliases"]:
                rec["aliases"].append(v)

    for arec in approvals.values():
        if isinstance(arec, dict):
            for s in arec.get("signers", []):
                if isinstance(s, dict) and s.get("who"):
                    _add(str(s["who"]))
    for ev in ledger:
        for k in ("by", "who"):
            v = ev.get(k)
            if isinstance(v, list):
                for item in v:
                    _add(str(item))
            elif v:
                _add(str(v))
    for c in commits:
        _add(str(c.get("author") or ""), str(c.get("email") or ""))


def _load_ledger_lines(root: Path) -> list[dict[str, Any]]:
    f = root / ".groundwork" / "ledger.jsonl"
    if not f.is_file():
        return []
    out: list[dict[str, Any]] = []
    for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            obj = json.loads(ln)
            if isinstance(obj, dict):
                out.append(obj)
        except ValueError:
            continue
    return out


def _changes_since_approval(
    doc_path: Path, recorded_hash: str, current_text: str
) -> list[dict[str, Any]]:
    if not recorded_hash:
        return []
    found = ST.approved_version(doc_path, recorded_hash)
    if not found:
        return [
            {
                "section": "Document",
                "added": [],
                "removed": [],
                "added_count": 0,
                "removed_count": 0,
                "note": "Approved revision not found in local git history",
            }
        ]
    _, old_text = found
    old_secs = ST._sections(C.split_fm(old_text)[1])
    new_secs = ST._sections(C.split_fm(current_text)[1])
    old_map = dict(old_secs)
    ordered = [h for h, _ in new_secs] + [
        h for h, _ in old_secs if h not in {x for x, _ in new_secs}
    ]
    new_map = dict(new_secs)
    diffs: list[dict[str, Any]] = []
    for sec_name in ordered:
        a = old_map.get(sec_name, [])
        b = new_map.get(sec_name, [])
        if a == b:
            continue
        added: list[str] = []
        removed: list[str] = []
        for dl in difflib.ndiff(a, b):
            if dl.startswith("+ ") and dl[2:].strip() and not _is_secret_line(dl[2:]):
                added.append(dl[2:])
            elif dl.startswith("- ") and dl[2:].strip() and not _is_secret_line(dl[2:]):
                removed.append(dl[2:])
        if added or removed:
            diffs.append(
                {
                    "section": sec_name,
                    "added": added,
                    "removed": removed,
                    "added_count": len(added),
                    "removed_count": len(removed),
                }
            )
    return diffs


def _eval_document(
    doc_path: Path,
    owner_root: Path,
    doc_ctx: C.Ctx,
    approvals: dict[str, Any],
    ppl_objects: list[P.Person],
) -> dict[str, Any]:
    rel = doc_path.resolve().relative_to(owner_root.resolve()).as_posix()
    text = doc_path.read_text(encoding="utf-8", errors="replace")
    meta, _ = C.split_fm(text)
    st = C.doc_state(doc_path, doc_ctx)
    why = C.approve_preflight(doc_path, doc_ctx)
    approvers = C.named_approvers(meta)
    rec = approvals.get(rel) or {}
    raw_signers = rec.get("signers", []) if isinstance(rec, dict) else []
    signed: list[dict[str, Any]] = []
    for s in raw_signers:
        if isinstance(s, dict):
            entry: dict[str, Any] = {
                "who": _resolve_name(str(s.get("who") or ""), ppl_objects),
                "when": str(s.get("at") or s.get("when") or ""),
            }
            if s.get("via"):
                entry["via"] = str(s["via"])
            signed.append(entry)
        elif isinstance(s, str):
            signed.append({"who": _resolve_name(s, ppl_objects), "when": ""})

    if approvers:
        approvers_canon = [_resolve_name(a, ppl_objects) for a in approvers]
        still_needed: Any = (
            []
            if st.approved
            else [
                a
                for a in approvers_canon
                if not any(C.approver_matches(s, [a], doc_ctx) for s in st.signers)
            ]
        )
    else:
        still_needed = (
            0
            if st.approved
            else max(
                0,
                (st.needed or 1)
                - (0 if st.status == "stale" else len(set(st.signers))),
            )
        )

    changes_diff: list[dict[str, Any]] = []
    if st.status == "stale" and rec.get("hash"):
        changes_diff = _changes_since_approval(doc_path, str(rec["hash"]), text)

    entry = {
        "type": _doc_type_for_path(rel),
        "path": rel,
        "title": str(meta.get("title") or doc_path.stem),
        "author": _resolve_name(
            str(meta.get("owner") or meta.get("requested_by") or ""), ppl_objects
        ),
        "approval": st.status,
        "approvers": approvers,
        "signoffs_required": st.needed or 1,
        "signers": st.signers,
        "signed": signed,
        "still_needed": still_needed,
        "can_approve": why is None,
        "preflight_reason": why or "",
        "body_hash": C.body_hash(text),
        "changes_since_approval": changes_diff,
    }
    entry["awaiting_approval"] = awaits_approval(entry)
    return entry


def _parse_tasks_list(tasks_text: str) -> list[dict[str, str]]:
    tasks: list[dict[str, str]] = []
    cur: dict[str, str] | None = None
    for raw in (tasks_text or "").replace("\r\n", "\n").splitlines():
        m = re.match(r"^\s*-\s*\[([ xX~])\]\s*(.+)$", raw)
        if m and re.search(r"\[[ xX~]\]", m.group(2)):
            continue  # a legend such as "- [ ] not started · [~] in progress · [x] done"
        if m:
            if cur is not None:
                tasks.append(cur)
            mark = m.group(1).lower()
            state = (
                "done" if mark == "x" else ("in_progress" if mark == "~" else "todo")
            )
            rest = m.group(2).strip()
            tm = re.match(r"^\*\*(T\d+)\*\*\s*[—–:-]?\s*(.+)$", rest) or re.match(
                r"^(T\d+)\s*[—–:-]?\s*(.+)$", rest
            )
            tid = tm.group(1) if tm else ""
            title = tm.group(2).strip() if tm else rest
            cur = {
                "id": tid,
                "title": redact_lines(title),
                "state": state,
                "waiting_on": "",
                "waiting_note": "",
                "done_when": "",
            }
            continue
        if cur is not None:
            wm = re.match(r"^\s*-\s*\*\*Waiting on:\*\*\s*(.+)$", raw, re.IGNORECASE)
            if wm:
                wraw = wm.group(1).strip()
                pm = re.match(r"^([^()]+?)(?:\s*\(([^)]+)\))?$", wraw)
                if pm:
                    cur["waiting_on"] = pm.group(1).strip()
                    cur["waiting_note"] = redact_lines((pm.group(2) or "").strip())
                else:
                    cur["waiting_on"] = wraw
                continue
            dm = re.match(r"^\s*-\s*\*\*Done when:\*\*\s*(.+)$", raw, re.IGNORECASE)
            if dm:
                cur["done_when"] = redact_lines(dm.group(1).strip())
    if cur is not None:
        tasks.append(cur)
    return tasks


def _parse_log_notes(log_text: str) -> list[dict[str, str]]:
    notes: list[dict[str, str]] = []
    for raw in (log_text or "").replace("\r\n", "\n").splitlines():
        s = raw.strip()
        m = re.match(
            r"^(?:[-*]\s+)?(\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?)\s*[—–:-]?\s*(.+)$",
            s,
        )
        if m:
            at = m.group(1).strip()
            if len(at) == 10:
                at += "T00:00:00Z"
            elif " " in at and "T" not in at:
                at = at.replace(" ", "T")
                if not at.endswith("Z") and "+" not in at[10:]:
                    at += "Z"
            txt = redact_lines(m.group(2).strip())
            if txt:
                notes.append({"at": at, "text": txt})
    return notes


def _parse_changes_md(text: str, ppl_objects: list[P.Person]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for raw in (text or "").replace("\r\n", "\n").splitlines():
        s = raw.strip()
        bm = re.match(
            r"^[-*]\s+(\d{4}-\d{2}-\d{2}(?:T[0-9:+-]+Z?)?)\s+(?:by\s+([^(:]+?))?(?:\s*\(via\s+([^)]+)\))?\s*[:—–-]\s*(.+)$",
            s,
            re.IGNORECASE,
        )
        if bm:
            at = bm.group(1).strip()
            if len(at) == 10:
                at += "T00:00:00Z"
            row: dict[str, str] = {
                "at": at,
                "who": _resolve_name((bm.group(2) or "Owner").strip(), ppl_objects),
                "summary": redact_lines(bm.group(4).strip()),
            }
            if bm.group(3):
                row["via"] = bm.group(3).strip()
            rows.append(row)
    return rows


def _doctor_block(ctx: C.Ctx) -> dict[str, Any]:
    diag = D.diagnose_ctx(ctx, ws_children=False)
    num = D.overall_stage(diag)
    label = D.STAGES[num]
    steps = diag.next_steps()
    return {
        "stage": label,
        "stage_number": num,
        "summary": D.STAGE_HELP.get(num, ""),
        "has_foundation": not any(
            i.area == "Foundation" and i.status == "fail" for i in diag.items
        ),
        "hooks_installed": any(
            i.area == "Guardrails" and i.status == "ok" for i in diag.items
        ),
        "next_action": steps[0] if steps else "",
    }


def _export_single_repo(
    repo_ctx: C.Ctx,
    repo_name: str,
    source_ref: str,
    id_prefix: str = "",
) -> dict[str, Any]:
    root = repo_ctx.workspace if repo_ctx.level == "workspace" else repo_ctx.repo
    if root is None:
        root = repo_ctx.root
    sha, detected_branch = _git_head_and_branch(root)
    effective_ref = source_ref or detected_branch
    file_dates, commits = scan_git_history(root)
    ppl_objects = P.people(repo_ctx)
    ppl_records = _people_records(repo_ctx)
    approvals = C.load_approvals(root)
    ledger = _load_ledger_lines(root)
    _enrich_aliases(ppl_records, ppl_objects, approvals, ledger, commits)

    doc_block = _doctor_block(repo_ctx)
    report = K.run(root)

    items: list[dict[str, Any]] = []
    approvals_waiting: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []

    for ev in ledger:
        raw_who = ev.get("who") or ev.get("by") or ""
        if isinstance(raw_who, list):
            raw_who = ", ".join(str(x) for x in raw_who)
        ev_copy: dict[str, Any] = {
            "at": str(ev.get("ts") or ev.get("at") or ""),
            "type": str(ev.get("event") or ev.get("type") or "event"),
            "item": str(ev.get("ref") or ev.get("item") or ""),
            "who": _resolve_name(str(raw_who), ppl_objects),
            "source": "ledger",
        }
        if ev.get("via"):
            ev_copy["via"] = str(ev["via"])
        if ev.get("text"):
            ev_copy["detail"] = redact_lines(str(ev["text"]))
        events.append(ev_copy)

    # RFCs in this root's DECISIONS/
    rfc_by_id: dict[str, dict[str, Any]] = {}
    dec_dir = root / "DECISIONS"
    if dec_dir.is_dir():
        for rp in sorted(dec_dir.glob("RFC-*.md")):
            meta, body = C.split_fm(rp.read_text(encoding="utf-8", errors="replace"))
            rid = str(meta.get("id") or C.rfc_id(rp)).strip()
            rel = rp.resolve().relative_to(root.resolve()).as_posix()
            doc_eval = _eval_document(rp, root, repo_ctx, approvals, ppl_objects)
            rfc_by_id[rid] = {
                "id": rid,
                "path": rel,
                "meta": meta,
                "doc": doc_eval,
                "summary": redact_lines(
                    _extract_section(body, r"^(?:1\.?\s*)?summary\b")
                ),
                "done_means": redact_lines(
                    _extract_section(body, r"^(?:3\.?\s*)?done means\b")
                    or _extract_section(body, r"^(?:2\.?\s*)?the need\b")
                ),
                "last_activity": _last_date_for_paths(file_dates, [rel]),
                "commits": _link_commits(commits, [rel], [rid]),
                "claimed": False,
            }

    # Features (specs/*)
    if repo_ctx.level in ("repo", "standalone"):
        for fdir in C.feature_dirs(repo_ctx):
            sp = fdir / "spec.md"
            if not sp.is_file():
                continue
            spec_text = sp.read_text(encoding="utf-8", errors="replace")
            spec_meta, spec_body = C.split_fm(spec_text)
            slug = fdir.name
            item_id = f"{id_prefix}{slug}" if id_prefix else slug
            rfc_ref = str(spec_meta.get("rfc") or "").strip()
            if rfc_ref.lower() in ("(none)", "none"):
                rfc_ref = ""
            rfc_info = rfc_by_id.get(rfc_ref)
            if rfc_info is not None:
                rfc_info["claimed"] = True
            legacy = (
                C.is_baseline(spec_meta)
                or C.is_imported(spec_meta)
                or str(spec_meta.get("rfc") or "").strip().lower()
                in ("", "(none)", "none")
            )

            docs: list[dict[str, Any]] = []
            if rfc_info is not None:
                docs.append(rfc_info["doc"])
            for dn in ("spec.md", "plan.md", "tasks.md", "evals.md", "handover.md"):
                dp = fdir / dn
                if dp.is_file():
                    docs.append(
                        _eval_document(dp, root, repo_ctx, approvals, ppl_objects)
                    )

            owner = _resolve_name(str(spec_meta.get("owner") or ""), ppl_objects)
            requested_by = _resolve_name(
                str(
                    spec_meta.get("requested_by")
                    or (rfc_info["meta"].get("requested_by") if rfc_info else "")
                    or owner
                ),
                ppl_objects,
            )

            tasks_list: list[dict[str, str]] = []
            waiting_on: list[dict[str, Any]] = []
            current_task = ""
            done_cnt = 0
            total_cnt = 0
            if (fdir / "tasks.md").is_file():
                _, tb = C.split_fm(
                    (fdir / "tasks.md").read_text(encoding="utf-8", errors="replace")
                )
                tasks_list = _parse_tasks_list(tb)
                total_cnt = len(tasks_list)
                done_cnt = sum(1 for t in tasks_list if t["state"] == "done")
                # Until building starts, open tasks are a plan, not a person's
                # to-do: only a named "Waiting on:" counts then.
                building_started = any(
                    t["state"] in ("done", "in_progress") for t in tasks_list
                )
                for t in tasks_list:
                    if t["state"] in ("in_progress", "todo") and not current_task:
                        current_task = f"{t['id']} {t['title']}".strip()
                    if t["state"] != "done":
                        if t["waiting_on"] and not C.PLACEHOLDER.search(
                            t["waiting_on"]
                        ):
                            waiting_on.append(
                                {
                                    "person": _resolve_name(
                                        t["waiting_on"], ppl_objects
                                    ),
                                    "task": t["id"],
                                    "what": t["waiting_note"] or t["title"],
                                    "inferred": False,
                                }
                            )
                        elif building_started and MANUAL_TASK_RE.search(
                            f"{t['id']} {t['title']}"
                        ):
                            waiting_on.append(
                                {
                                    "person": owner or "Owner",
                                    "task": t["id"],
                                    "what": t["title"],
                                    "inferred": True,
                                }
                            )

            notes: list[dict[str, str]] = []
            if (fdir / "log.md").is_file():
                notes = _parse_log_notes(
                    (fdir / "log.md").read_text(encoding="utf-8", errors="replace")
                )
            last_note = notes[-1] if notes else None
            for n in notes:
                events.append(
                    {
                        "at": n["at"],
                        "type": "note",
                        "item": item_id,
                        "who": owner,
                        "source": "note",
                        "detail": n["text"],
                    }
                )

            changes: list[dict[str, str]] = []
            if (fdir / "changes.md").is_file():
                changes = _parse_changes_md(
                    (fdir / "changes.md").read_text(encoding="utf-8", errors="replace"),
                    ppl_objects,
                )
            for ch in changes:
                ev_ch: dict[str, Any] = {
                    "at": ch["at"],
                    "type": "change",
                    "item": item_id,
                    "who": ch["who"],
                    "source": "change-log",
                    "detail": ch["summary"],
                }
                if ch.get("via"):
                    ev_ch["via"] = ch["via"]
                events.append(ev_ch)

            blocked_by = C.list_of(spec_meta, "depends_on") + C.list_of(
                spec_meta, "blocked_by"
            )

            has_handover = (fdir / "handover.md").is_file()
            handover_done = False
            if has_handover:
                hm, hb = C.split_fm(
                    (fdir / "handover.md").read_text(encoding="utf-8", errors="replace")
                )
                # A written handover means the work was handed over, with or without
                # front matter (the template keeps its Status line in the body), unless
                # it says it is still being written or is still the blank template.
                handover_done = str(hm.get("status") or "").lower() not in (
                    "draft",
                    "in-progress",
                    "in_progress",
                ) and not C.PLACEHOLDER.search(hb)

            # Evals are run once the build is finished; evals.md records the result.
            evals_status = C.evals_status(fdir)
            # Done means handed over with nothing left to sign: a document still in
            # review, partly signed or changed after approval keeps the work open.
            # (Drafts left on built work are not sign-off requests; see awaits_approval.)
            unsigned = [d for d in docs if d.get("approval") in ("in-review", "stale")]
            finished = (
                str(spec_meta.get("status") or "").lower() == "done" or handover_done
            )
            if finished and unsigned:
                stage, state, state_plain = (
                    "signoff",
                    "handover done, sign-off pending",
                    "Handed over, waiting for sign-off",
                )
            elif finished:
                stage, state, state_plain = "done", "handover done", "Done"
            elif (
                total_cnt > 0
                and done_cnt == total_cnt
                and evals_status in ("pending", "failed")
            ):
                stage, state = "verify", f"tasks all done, evals {evals_status}"
                state_plain = (
                    "Built, evals failing"
                    if evals_status == "failed"
                    else "Built, evals pending"
                )
            elif total_cnt > 0 and done_cnt == total_cnt:
                # The handover is missing, or started but not finished.
                stage, state, state_plain = (
                    "handover",
                    "tasks all done, handover "
                    + ("unfinished" if has_handover else "missing"),
                    "Built, being handed over",
                )
            elif total_cnt > 0 and (
                done_cnt > 0 or any(t["state"] == "in_progress" for t in tasks_list)
            ):
                stage = "build"
                state = f"building — tasks {done_cnt}/{total_cnt}"
                state_plain = f"Being built: {done_cnt} of {total_cnt} steps done"
            elif (fdir / "evals.md").is_file():
                stage, state, state_plain = (
                    "evals",
                    "evals — in progress",
                    "Being planned (evals)",
                )
            elif (fdir / "tasks.md").is_file():
                stage, state, state_plain = (
                    "tasks",
                    "tasks — in progress",
                    "Being planned (tasks)",
                )
            elif (fdir / "plan.md").is_file():
                stage, state, state_plain = (
                    "plan",
                    "plan — in progress",
                    "Being planned (plan)",
                )
            else:
                stage, state, state_plain = (
                    "spec",
                    "spec — draft",
                    "Being planned (spec)",
                )

            if any(d["approval"] == "stale" for d in docs):
                state_plain = "Changed after approval, needs re-approval"
            elif blocked_by:
                state_plain = f"Waiting for {', '.join(blocked_by)} first"
            if legacy and not any(d["approval"] == "approved" for d in docs):
                state_plain = "Being documented"

            # The item's stage decides whether a draft still waits, so recompute here.
            docs = [dict(d, awaiting_approval=awaits_approval(d, stage)) for d in docs]
            for d in docs:
                if d["awaiting_approval"]:
                    needs = (
                        d["still_needed"]
                        if isinstance(d["still_needed"], list)
                        else [f"{d['still_needed']} sign-off(s)"]
                    )
                    if not needs and owner:
                        needs = [owner]
                    approvals_waiting.append(
                        {
                            "document": f"{repo_name}/{d['path']}"
                            if id_prefix
                            else d["path"],
                            "state": d["approval"],
                            "needs": needs,
                        }
                    )
                for sig in d["signed"]:
                    if sig.get("when"):
                        ev_ap: dict[str, Any] = {
                            "at": sig["when"],
                            "type": "approved",
                            "item": d["path"],
                            "who": sig["who"],
                            "source": "approval",
                        }
                        if sig.get("via"):
                            ev_ap["via"] = sig["via"]
                        events.append(ev_ap)

            fprefix = fdir.resolve().relative_to(root.resolve()).as_posix()
            next_action = NEXT.feature(
                folder=fdir.resolve().relative_to(repo_ctx.repo.resolve()).as_posix(),
                lineage=NEXT.lineage(spec_meta),
                stage=stage,
                docs=docs,
                tasks=tasks_list,
                waiting_on=waiting_on,
                unfilled=[
                    n
                    for n in ("spec.md", "plan.md", "tasks.md", "evals.md")
                    if (fdir / n).is_file()
                    and C.PLACEHOLDER.search(
                        C.split_fm(
                            (fdir / n).read_text(encoding="utf-8", errors="replace")
                        )[1]
                    )
                ],
                missing=[
                    n
                    for n in ("plan.md", "tasks.md", "evals.md")
                    if not (fdir / n).is_file()
                ],
                handover="done"
                if handover_done
                else ("unfinished" if has_handover else "none"),
                evals=evals_status,
            )
            tokens = [slug] + ([rfc_ref] if rfc_ref else [])
            linked_commits = _link_commits(commits, [fprefix], tokens)
            for c in linked_commits:
                events.append(
                    {
                        "at": c["at"],
                        "type": "commit",
                        "item": item_id,
                        "who": _resolve_name(c["author"], ppl_objects),
                        "source": "git",
                        "detail": c["subject"],
                        "hash": c["hash"],
                    }
                )
            last_act = _last_date_for_paths(file_dates, [], [fprefix]) or (
                last_note["at"] if last_note else ""
            )

            items.append(
                {
                    "id": item_id,
                    "kind": "feature",
                    "repo": repo_name,
                    "title": str(
                        spec_meta.get("title")
                        or re.sub(r"^\d+-", "", slug).replace("-", " ").title()
                    ),
                    "rfc": rfc_ref,
                    "from_request": str(
                        spec_meta.get("from_request")
                        or (rfc_info["meta"].get("from_request") if rfc_info else "")
                        or ""
                    ),
                    "stage": stage,
                    "state": state,
                    "state_plain": state_plain,
                    "legacy": legacy,
                    "owner": owner,
                    "requested_by": requested_by,
                    "last_activity": last_act,
                    "shipped_at": (
                        _last_date_for_paths(file_dates, [f"{fprefix}/handover.md"])
                        or last_act
                        if stage == "done"
                        else ""
                    ),
                    "progress": {
                        "done": done_cnt,
                        "total": total_cnt,
                        "current": current_task,
                    },
                    "tasks": tasks_list,
                    "waiting_on": waiting_on,
                    "next_action": next_action,
                    "last_note": last_note,
                    "summary": redact_lines(
                        _extract_section(spec_body, r"^(?:1\.?\s*)?summary\b")
                    )
                    or (rfc_info["summary"] if rfc_info else ""),
                    "done_means": redact_lines(
                        _extract_section(spec_body, r"done means")
                    )
                    or (rfc_info["done_means"] if rfc_info else ""),
                    "blocked_by": blocked_by,
                    "relations": {
                        k: spec_meta[k]
                        for k in (
                            "depends_on",
                            "builds_against",
                            "extends",
                            "amends",
                            "supersedes",
                        )
                        if spec_meta.get(k)
                    },
                    "documents": docs,
                    "commits": linked_commits,
                    "changes": changes,
                    "source_ref": effective_ref,
                }
            )

    # Unclaimed RFCs
    for rid, rinfo in rfc_by_id.items():
        if rinfo["claimed"]:
            continue
        meta = rinfo["meta"]
        doc = rinfo["doc"]
        app = doc["approval"]
        owner = _resolve_name(
            str(meta.get("owner") or meta.get("requested_by") or ""), ppl_objects
        )
        req_by = _resolve_name(str(meta.get("requested_by") or owner), ppl_objects)
        if app == "stale":
            state_plain = "Changed after approval, needs re-approval"
        elif app == "approved":
            state_plain = "Approved, not started"
        elif app == "in-review":
            needs = doc["still_needed"] if isinstance(doc["still_needed"], list) else []
            state_plain = f"Ready for approval by {', '.join(needs) or 'reviewers'}"
        else:
            state_plain = "Being discussed"

        if doc["awaiting_approval"]:
            needs = (
                doc["still_needed"]
                if isinstance(doc["still_needed"], list)
                else [f"{doc['still_needed']} sign-off(s)"]
            )
            if not needs and owner:
                needs = [owner]
            approvals_waiting.append(
                {
                    "document": f"{repo_name}/{doc['path']}"
                    if id_prefix
                    else doc["path"],
                    "state": app,
                    "needs": needs,
                }
            )
        for sig in doc["signed"]:
            if sig.get("when"):
                ev_ap = {
                    "at": sig["when"],
                    "type": "approved",
                    "item": doc["path"],
                    "who": sig["who"],
                    "source": "approval",
                }
                if sig.get("via"):
                    ev_ap["via"] = sig["via"]
                events.append(ev_ap)

        items.append(
            {
                "id": f"{id_prefix}{rid}" if id_prefix else rid,
                "kind": "rfc",
                "repo": repo_name,
                "title": str(meta.get("title") or rid),
                "rfc": rid,
                "from_request": str(meta.get("from_request") or ""),
                "stage": "rfc",
                "state": f"rfc — {app}",
                "state_plain": state_plain,
                "legacy": False,
                "owner": owner,
                "requested_by": req_by,
                "last_activity": rinfo["last_activity"],
                "summary": rinfo["summary"],
                "done_means": rinfo["done_means"],
                "blocked_by": [],
                "waiting_on": [],
                "next_action": NEXT.rfc(doc=doc, has_spec=False),
                "documents": [doc],
                "commits": rinfo["commits"],
                "changes": [],
                "source_ref": effective_ref,
            }
        )

    # Bugs
    if repo_ctx.level in ("repo", "standalone"):
        for bp in B.bug_paths(repo_ctx):
            rel = bp.resolve().relative_to(root.resolve()).as_posix()
            meta, body = C.split_fm(bp.read_text(encoding="utf-8", errors="replace"))
            stage = str(meta.get("status") or "open").strip().lower()
            if stage not in ("open", "diagnosed", "fixed", "closed"):
                stage = "open"
            plain_map = {
                "open": "Reported, not looked at yet",
                "diagnosed": "Cause found, being fixed",
                "fixed": "Fixed, waiting to be checked",
                "closed": "Closed",
            }
            rep_by = _resolve_name(str(meta.get("reported_by") or ""), ppl_objects)
            waiting_bug = []
            if stage == "fixed" and rep_by:
                waiting_bug.append(
                    {
                        "person": rep_by,
                        "task": bp.stem,
                        "what": "Verify fix, then set status: closed",
                        "inferred": True,
                    }
                )
            items.append(
                {
                    "id": f"{id_prefix}bugs/{bp.stem}"
                    if id_prefix
                    else f"bugs/{bp.stem}",
                    "kind": "bug",
                    "repo": repo_name,
                    "title": str(
                        meta.get("title")
                        or re.sub(r"^\d+-", "", bp.stem).replace("-", " ").title()
                    ),
                    "rfc": str(meta.get("rfc") or ""),
                    "feature": str(meta.get("feature") or ""),
                    "from_request": str(meta.get("from_request") or ""),
                    "stage": stage,
                    "state": stage,
                    "state_plain": plain_map[stage],
                    "severity": str(meta.get("severity") or "medium").lower(),
                    "legacy": False,
                    "owner": _resolve_name(
                        str(meta.get("owner") or meta.get("fixed_by") or ""),
                        ppl_objects,
                    ),
                    "reported_by": rep_by,
                    "fixed_by": _resolve_name(
                        str(meta.get("fixed_by") or ""), ppl_objects
                    ),
                    "expected": redact_lines(_extract_section(body, r"expected")),
                    "actual": redact_lines(
                        _extract_section(body, r"actual|what happened")
                    ),
                    "where": redact_lines(_extract_section(body, r"where")),
                    "last_activity": _last_date_for_paths(file_dates, [rel]),
                    "waiting_on": waiting_bug,
                    "next_action": NEXT.bug(
                        stage=stage,
                        reported_by=rep_by,
                        owner=_resolve_name(
                            str(meta.get("owner") or meta.get("fixed_by") or ""),
                            ppl_objects,
                        ),
                    ),
                    "documents": [],
                    "commits": _link_commits(commits, [rel], [bp.stem]),
                    "changes": [],
                    "source_ref": effective_ref,
                }
            )

    # Contracts: exported by the root that holds CONTRACTS/ (the workspace, or a
    # standalone repo), not again by each repo of a workspace.
    if CT.home(repo_ctx).parent.resolve() == root.resolve():
        for cp in CT.paths(repo_ctx):
            cmeta = CT.governed(cp)
            if not cmeta:
                continue
            rel = cp.resolve().relative_to(root.resolve()).as_posix()
            cdoc = _eval_document(cp, root, repo_ctx, approvals, ppl_objects)
            cst = C.doc_state(cp, repo_ctx)
            named: list[str] = []
            for who in CT.named_reviewers(cmeta):
                canon = _resolve_name(who, ppl_objects)
                if canon not in named:
                    named.append(canon)
            signers = list(
                dict.fromkeys(_resolve_name(w, ppl_objects) for w in cst.signers)
            )
            needed = max(cst.needed or 2, 2)
            unsigned = [n for n in named if n not in signers]
            remaining = 0 if cst.approved else max(0, needed - len(signers))
            extra = remaining - len(unsigned)
            cdoc["still_needed"] = (
                unsigned[:remaining]
                + ([f"{extra} more sign-off(s)"] if extra > 0 else [])
                if remaining
                else []
            )
            unfilled = bool(cst.placeholders)
            cdoc["awaiting_approval"] = cst.status in ("in-review", "stale") or (
                cst.status == "draft" and not unfilled and cdoc["can_approve"]
            )
            if cst.status == "approved":
                cplain = "Signed off"
            elif cst.status == "stale":
                cplain = "Changed after sign-off, needs re-approval"
            elif unfilled:
                cplain = "Being written"
            else:
                cplain = f"Waiting for sign-off ({len(signers)} of {needed})"
            if cdoc["awaiting_approval"]:
                approvals_waiting.append(
                    {
                        "document": f"{repo_name}/{rel}" if id_prefix else rel,
                        "state": cst.status,
                        "needs": cdoc["still_needed"],
                    }
                )
            for sig in cdoc["signed"]:
                if sig.get("when"):
                    events.append(
                        {
                            "at": sig["when"],
                            "type": "approved",
                            "item": rel,
                            "who": sig["who"],
                            "source": "approval",
                        }
                    )
            _, cbody = C.split_fm(cp.read_text(encoding="utf-8", errors="replace"))
            items.append(
                {
                    "id": f"{id_prefix}contracts/{cp.stem}",
                    "kind": "contract",
                    "repo": repo_name,
                    "title": str(cmeta.get("title") or cp.stem),
                    "rfc": "",
                    "from_request": "",
                    "stage": "contract",
                    "state": f"contract — {cst.status}",
                    "state_plain": cplain,
                    "legacy": False,
                    "owner": named[0] if named else "",
                    "requested_by": "",
                    "provider": str(cmeta.get("provider") or ""),
                    "consumers": C.list_of(cmeta, "consumers"),
                    "version": str(cmeta.get("version") or ""),
                    "reviewers": named,
                    "last_activity": _last_date_for_paths(file_dates, [rel]),
                    "summary": redact_lines(
                        _extract_section(
                            cbody, r"^(?:1\.?\s*)?provider and consumers\b"
                        )
                    ),
                    "done_means": "",
                    "blocked_by": [],
                    "waiting_on": [],
                    "next_action": NEXT.contract(
                        doc=cdoc,
                        unfilled=unfilled,
                        reviewers=named,
                        missing_roles=CT.assignment_gaps(cmeta),
                        unsigned=unsigned,
                        needed=needed,
                        signed=len(signers),
                    ),
                    "documents": [cdoc],
                    "commits": _link_commits(commits, [rel], [cp.stem]),
                    "changes": [],
                    "source_ref": effective_ref,
                }
            )

    # Requests
    for rp in RQ.request_paths(root):
        rel = rp.resolve().relative_to(root.resolve()).as_posix()
        ri = RQ.request_info(rp)
        req_id = ri["id"]
        req_by = _resolve_name(ri["requested_by"] or "Requester", ppl_objects)
        st = ri["status"]
        waiting_req: list[dict[str, Any]] = []
        if st == "questions":
            n_q = len(ri["unanswered"]) or len(ri["questions"])
            state_plain = (
                f"Waiting on {req_by} to answer {n_q} question{'s' if n_q != 1 else ''}"
            )
            waiting_req.append(
                {
                    "person": req_by,
                    "task": req_id,
                    "what": f"Answer {n_q} question{'s' if n_q != 1 else ''} about your request",
                    "inferred": False,
                }
            )
        elif st == "interviewing":
            state_plain = "Being discussed"
        elif st == "converted":
            state_plain = (
                f"Became {ri['converted_to']}" if ri["converted_to"] else "Converted"
            )
        elif st == "declined":
            state_plain = (
                f"Declined: {ri['declined_reason']}"
                if ri["declined_reason"]
                else "Declined"
            )
        else:
            state_plain = f"Asked for by {req_by}, waiting for the interview"

        attach_dir = root / "requests" / rp.stem
        attachments = (
            [
                p.relative_to(root).as_posix()
                for p in sorted(attach_dir.iterdir())
                if p.is_file()
            ]
            if attach_dir.is_dir()
            else []
        )
        body = ri["body"]
        fields = (
            {
                "need": redact_lines(_extract_section(body, r"what is needed")),
                "done_looks_like": redact_lines(
                    _extract_section(body, r'what "done" would look like')
                ),
                "why_now": redact_lines(_extract_section(body, r"why now")),
                "product_area": redact_lines(_extract_section(body, r"product area")),
            }
            if ri["kind"] == "feature"
            else {
                "expected": redact_lines(_extract_section(body, r"what i expected")),
                "actual": redact_lines(
                    _extract_section(body, r"what happened instead")
                ),
                "where_when": redact_lines(_extract_section(body, r"where and when")),
                "severity": redact_lines(_extract_section(body, r"severity")),
                "links": redact_lines(_extract_section(body, r"links")),
                "product_area": redact_lines(_extract_section(body, r"product area")),
            }
        )
        items.append(
            {
                "id": f"{id_prefix}{req_id}" if id_prefix else req_id,
                "req_id": req_id,
                "kind": "request",
                "request_kind": ri["kind"],
                "repo": repo_name,
                "title": ri["title"],
                "stage": st,
                "state": f"request — {st}",
                "state_plain": state_plain,
                "legacy": False,
                "requested_by": req_by,
                "requested_at": ri["requested_at"],
                "owner": "",
                "last_activity": _last_date_for_paths(file_dates, [rel])
                or ri["requested_at"],
                "fields": fields,
                "questions": ri["questions"],
                "converted_to": ri["converted_to"],
                "declined_reason": ri["declined_reason"],
                "attachments": attachments,
                "waiting_on": waiting_req,
                "documents": [
                    {
                        "type": "request",
                        "path": rel,
                        "title": ri["title"],
                        "approval": "draft",
                        "awaiting_approval": False,
                        "approvers": [],
                        "signoffs_required": 1,
                        "signers": [],
                        "signed": [],
                        "still_needed": [],
                        "can_approve": False,
                        "preflight_reason": "Requests are not approved directly",
                        "body_hash": "",
                        "changes_since_approval": [],
                    }
                ],
                "commits": _link_commits(commits, [rel], [req_id]),
                "changes": [],
                "source_ref": effective_ref,
            }
        )

    events.sort(key=lambda e: e.get("at") or "", reverse=True)
    stale_docs = len(ST.stale_docs(repo_ctx))

    return {
        "schema_version": SCHEMA_VERSION,
        "engine_version": engine_version(),
        "kind": "workspace" if repo_ctx.level == "workspace" else "repo",
        "name": repo_name,
        "commit": sha,
        "generated_at": _utc_now_iso(),
        "repos": [repo_name],
        "people": ppl_records,
        "items": items,
        "approvals_waiting": approvals_waiting,
        "events": events,
        "health": {
            "check_errors": len(report.errors),
            "check_warnings": sum(1 for f in report.items if f.severity == "warning"),
            "stale_documents": stale_docs,
        },
        "groundwork": doc_block,
        "sub_repo_groundwork": {},
        "sub_repo_errors": {},
    }


def _merge_people(lists: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for plist in lists:
        for p in plist:
            key = p["name"].lower()
            if key not in merged:
                merged[key] = {**p, "aliases": list(p.get("aliases", []))}
            else:
                for a in p.get("aliases", []):
                    if a not in merged[key]["aliases"]:
                        merged[key]["aliases"].append(a)
    return list(merged.values())


def _settle_rfc_next_actions(snapshot: dict[str, Any]) -> dict[str, Any]:
    """An approved RFC has nothing left to do once a spec anywhere in the export cites it."""
    cited = {
        str(it.get("rfc") or "")
        for it in snapshot["items"]
        if it.get("kind") == "feature"
    }
    for it in snapshot["items"]:
        if it.get("kind") == "rfc":
            it["next_action"] = NEXT.rfc(
                doc=it["documents"][0], has_spec=it["rfc"] in cited
            )
    return snapshot


def export_snapshot(
    path: Path | str | None = None,
    source_ref: str = "",
    sub_repos: list[tuple[str, Path | str]] | None = None,
) -> dict[str, Any]:
    """Export the full repository or workspace GroundWork state as schema v1.0 JSON."""
    target = Path(path or Path.cwd()).resolve()
    ctx = C.detect(target)
    if ctx.level == "unknown":
        raise SystemExit(f"Not a GroundWork repo or workspace: {target}")

    base = ctx.workspace if ctx.level == "workspace" else ctx.repo
    ws_name = str(ctx.config.get("name") or (base.name if base else target.name))
    top_export = _export_single_repo(ctx, ws_name, source_ref=source_ref)

    if ctx.level != "workspace" and not sub_repos:
        return _settle_rfc_next_actions(top_export)

    top_export["kind"] = "workspace"
    top_export["repos"] = []
    kids: list[tuple[str, Path]] = []
    if sub_repos is not None:
        kids = [(n, Path(p).resolve()) for n, p in sub_repos]
    elif ctx.workspace:
        kids = [(p.name, p.resolve()) for p in C.child_repos(ctx.workspace)]

    people_lists = [top_export["people"]]
    items = list(top_export["items"])
    approvals_waiting = list(top_export["approvals_waiting"])
    events = list(top_export["events"])
    sub_gw: dict[str, Any] = {}
    sub_err: dict[str, str] = {}
    errs = top_export["health"]["check_errors"]
    warns = top_export["health"]["check_warnings"]
    stale = top_export["health"]["stale_documents"]
    in_tree = (
        {p.resolve() for p in C.child_repos(ctx.workspace)} if ctx.workspace else set()
    )

    for sname, spath in kids:
        top_export["repos"].append(sname)
        try:
            if not spath.exists():
                raise FileNotFoundError(f"Repository directory missing: {spath}")
            sub_ctx = C.detect(spath, ctx.workspace)
            sub_exp = _export_single_repo(
                sub_ctx, sname, source_ref=source_ref, id_prefix=f"{sname}/"
            )
            people_lists.append(sub_exp["people"])
            items.extend(sub_exp["items"])
            approvals_waiting.extend(sub_exp["approvals_waiting"])
            events.extend(sub_exp["events"])
            sub_gw[sname] = sub_exp["groundwork"]
            if spath.resolve() not in in_tree:
                errs += sub_exp["health"]["check_errors"]
                warns += sub_exp["health"]["check_warnings"]
            stale += sub_exp["health"]["stale_documents"]
        except Exception as exc:  # noqa: BLE001
            sub_err[sname] = str(exc)

    if sub_gw:
        all_blocks = [top_export["groundwork"], *sub_gw.values()]
        weakest = min(all_blocks, key=lambda b: b.get("stage_number", 0))
        top_export["groundwork"]["effective_stage"] = weakest["stage"]
        top_export["groundwork"]["effective_stage_number"] = weakest["stage_number"]

    events.sort(key=lambda e: e.get("at") or "", reverse=True)
    top_export["people"] = _merge_people(people_lists)
    top_export["items"] = items
    top_export["approvals_waiting"] = approvals_waiting
    top_export["events"] = events
    top_export["health"] = {
        "check_errors": errs,
        "check_warnings": warns,
        "stale_documents": stale,
    }
    top_export["sub_repo_groundwork"] = sub_gw
    top_export["sub_repo_errors"] = sub_err
    return _settle_rfc_next_actions(top_export)
