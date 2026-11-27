"""Non-technical feature and bug intake requests (requests/REQ-NNNN-slug.md)."""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path
from typing import Any

import groundwork_core as C

VALID_STATUSES = ("new", "questions", "interviewing", "converted", "declined")
SEVERITIES = ("low", "medium", "high", "critical")


def request_roots(ctx: C.Ctx) -> list[Path]:
    """Return unique candidate roots that may contain a requests/ directory."""
    roots: list[Path] = []
    for base in (ctx.repo, ctx.workspace, ctx.root):
        if base and base not in roots:
            roots.append(base)
    return roots


def requests_home(ctx: C.Ctx) -> Path:
    """Default root where new requests are written (workspace root if present, else repo)."""
    return ctx.workspace or ctx.repo or ctx.root


def request_paths(root: Path) -> list[Path]:
    """Sorted REQ-*.md files under ``root/requests``."""
    d = root / "requests"
    if not d.is_dir():
        return []
    return sorted(d.glob("REQ-*.md"))


def find_request_in_root(root: Path, req_id: str) -> Path | None:
    """Find REQ-NNNN in a single root, case-insensitively."""
    d = root / "requests"
    if not d.is_dir():
        return None
    m = re.match(r"^(?:REQ-)?0*(\d+)", str(req_id or "").strip(), re.IGNORECASE)
    if not m:
        return None
    want = int(m.group(1))
    for p in sorted(d.glob("REQ-*.md")):
        pm = re.match(r"^REQ-0*(\d+)", p.name, re.IGNORECASE)
        if pm and int(pm.group(1)) == want:
            return p
    return None


def find_request(ctx: C.Ctx, req_id: str) -> Path | None:
    """Locate REQ-NNNN across repo/workspace roots."""
    for root in request_roots(ctx):
        hit = find_request_in_root(root, req_id)
        if hit is not None:
            return hit
    return None


def next_request_number(root: Path) -> int:
    """Return next unused REQ-NNNN integer (scans both files and ledger so numbers are never reused)."""
    max_num = 0
    for p in request_paths(root):
        m = re.match(r"^REQ-0*(\d+)", p.name, re.IGNORECASE)
        if m:
            max_num = max(max_num, int(m.group(1)))
    ledger = root / ".groundwork" / "ledger.jsonl"
    if ledger.is_file():
        for ln in ledger.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                ev = json.loads(ln)
            except ValueError:
                continue
            for key in ("ref", "item"):
                val = str(ev.get(key) or "")
                m = re.match(r"^REQ-0*(\d+)$", val, re.IGNORECASE)
                if m:
                    max_num = max(max_num, int(m.group(1)))
    return max_num + 1


def _append_request_ledger(
    root: Path,
    event: str,
    req_id: str,
    who: str,
    via: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    ledger = root / ".groundwork" / "ledger.jsonl"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    rec: dict[str, Any] = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "event": event,
        "ref": req_id,
        "by": who,
    }
    if via:
        rec["via"] = via
    if extra:
        rec.update({k: v for k, v in extra.items() if v})
    with ledger.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def _dump_fm(meta: dict[str, Any], body: str) -> str:
    lines = ["---"]
    for k, v in meta.items():
        if isinstance(v, list):
            lines.append(f"{k}: [" + ", ".join(str(x) for x in v) + "]")
        else:
            lines.append(f"{k}: {v}")
    lines.append("---")
    clean_body = body.lstrip("\n").rstrip("\n") + "\n"
    return "\n".join(lines) + "\n\n" + clean_body


def load_fields(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("Fields JSON must be an object")
    return data


def new_request(
    ctx: C.Ctx,
    kind: str,
    fields: dict[str, Any],
    attachments: list[str | Path] | None = None,
    via: str | None = None,
) -> dict[str, Any]:
    """Create ``requests/REQ-NNNN-slug.md``, copy optional attachments, and append a ledger line."""
    if kind not in ("feature", "bug"):
        raise ValueError(f"Unsupported request kind: {kind!r}")
    title = str(fields.get("title") or "").strip()
    if not title:
        raise ValueError("Request title is required")

    root = requests_home(ctx)
    req_by = str(fields.get("requested_by") or C.signer() or "Unknown").strip()
    req_at = str(
        fields.get("requested_at") or time.strftime("%Y-%m-%dT%H:%M:%S%z")
    ).strip()
    product_area = str(fields.get("product_area") or "Not sure").strip()

    num = next_request_number(root)
    req_id = f"REQ-{num:04d}"
    slug = C.slugify(title)
    req_dir = root / "requests"
    req_dir.mkdir(parents=True, exist_ok=True)
    rel_path = f"requests/{req_id}-{slug}.md"
    full_path = root / rel_path

    attachment_links: list[str] = []
    saved_attachments: list[str] = []
    if attachments:
        attach_dir = req_dir / f"{req_id}-{slug}"
        attach_dir.mkdir(parents=True, exist_ok=True)
        for idx, src in enumerate(attachments, start=1):
            src_path = Path(src)
            if not src_path.is_file():
                raise FileNotFoundError(f"Attachment not found: {src}")
            ext = src_path.suffix.lower() or ".png"
            dest_name = f"{idx}{ext}"
            shutil.copyfile(src_path, attach_dir / dest_name)
            saved_attachments.append(f"requests/{req_id}-{slug}/{dest_name}")
            attachment_links.append(f"![Attachment {idx}]({req_id}-{slug}/{dest_name})")

    meta: dict[str, Any] = {
        "id": req_id,
        "kind": kind,
        "title": title,
        "requested_by": req_by,
        "requested_at": req_at,
        "status": "new",
        "converted_to": "",
        "declined_reason": "",
    }

    sections = [f"# {req_id}: {title}"]
    if kind == "feature":
        need = str(fields.get("need") or "").strip()
        done_looks_like = str(fields.get("done_looks_like") or "").strip()
        why_now = str(fields.get("why_now") or "").strip()
        if not need or not done_looks_like:
            raise ValueError("Feature requests require 'need' and 'done_looks_like'")
        sections.extend(
            [
                "## What is needed, and for whom",
                need,
                '## What "done" would look like',
                done_looks_like,
                "## Why now, and where it came from",
                why_now or "(none provided)",
                "## Product area",
                product_area,
            ]
        )
    else:
        expected = str(fields.get("expected") or "").strip()
        actual = str(fields.get("actual") or "").strip()
        where_when = str(fields.get("where_when") or "").strip()
        severity = str(fields.get("severity") or "medium").strip().lower()
        links = str(fields.get("links") or "").strip()
        if not expected or not actual or not where_when:
            raise ValueError(
                "Bug requests require 'expected', 'actual', and 'where_when'"
            )
        if severity not in SEVERITIES:
            raise ValueError(f"Invalid bug severity: {severity!r}")
        sections.extend(
            [
                "## What I expected",
                expected,
                "## What happened instead",
                actual,
                "## Where and when I saw it",
                where_when,
                "## Severity",
                severity,
                "## Links",
                links or "(none provided)",
                "## Product area",
                product_area,
            ]
        )
    if attachment_links:
        sections.extend(["## Attachments", "\n".join(attachment_links)])

    body = "\n\n".join(sections) + "\n"
    full_path.write_text(_dump_fm(meta, body), encoding="utf-8")
    _append_request_ledger(root, "requested", req_id, req_by, via=via)
    return {
        "id": req_id,
        "path": rel_path,
        "full_path": str(full_path),
        "kind": kind,
        "title": title,
        "requested_by": req_by,
        "requested_at": req_at,
        "status": "new",
        "attachments": saved_attachments,
    }


def parse_questions(body: str) -> list[dict[str, Any]]:
    """Parse questions under ``## Questions for <name>``."""
    lines = (body or "").replace("\r\n", "\n").splitlines()
    in_q = False
    questions: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for line in lines:
        s = line.strip()
        hm = re.match(r"^(#{1,6})\s+(.*)$", s)
        if hm:
            if in_q and len(hm.group(1)) <= 2:
                break
            if re.match(r"^questions for\b", hm.group(2).strip(), re.IGNORECASE):
                in_q = True
            continue
        if not in_q:
            continue
        qm = re.match(r"^(?:\d+\.|[-*])\s+\*\*(Q\d+)\*\*\s*[—:-]?\s*(.+)$", s)
        if not qm:
            qm = re.match(r"^(\d+)\.\s+(.+)$", s)
        if qm:
            if cur is not None:
                questions.append(cur)
            qid = qm.group(1) if qm.group(1).startswith("Q") else f"Q{qm.group(1)}"
            cur = {"id": qid, "text": qm.group(2).strip(), "options": [], "answer": ""}
            continue
        if cur is not None:
            am = re.match(r"^[-*]?\s*\*\*Answer:\*\*\s*(.*)$", s, re.IGNORECASE)
            if am:
                ans = am.group(1).strip()
                if ans and not C.PLACEHOLDER.search(ans):
                    cur["answer"] = ans
                continue
            om = re.match(r"^(?:[-*]|\(?[a-zA-Z0-9]+\)?[.)])\s+(.+)$", s)
            if om:
                opt = om.group(1).strip()
                if not opt.lower().startswith("**answer:**"):
                    cur["options"].append(opt)
    if cur is not None:
        questions.append(cur)
    return questions


def open_questions(body: str) -> list[dict[str, Any]]:
    """Questions in ``body`` that still have no answer."""
    return [q for q in parse_questions(body) if not q.get("answer")]


def answer_request(
    ctx: C.Ctx,
    req_id: str,
    answers: dict[str, Any],
    answered_by: str | None = None,
    via: str | None = None,
) -> dict[str, Any]:
    """Write answers into ``## Questions for <name>`` and advance status once all are answered."""
    req_path = find_request(ctx, req_id)
    if req_path is None or not req_path.is_file():
        raise FileNotFoundError(f"Request {req_id} not found")
    root = C.owner_root(req_path, ctx)
    raw = req_path.read_text(encoding="utf-8")
    meta, body = C.split_fm(raw)

    lines = body.replace("\r\n", "\n").splitlines()
    out_lines: list[str] = []
    in_q = False
    cur_qid: str | None = None
    answered_count = 0

    def _inject(qid: str | None, buf: list[str]) -> None:
        nonlocal answered_count
        if qid and qid in answers and str(answers[qid]).strip():
            ans_val = str(answers[qid]).strip()
            replaced = False
            for idx in range(len(buf) - 1, -1, -1):
                if re.match(r"^\s*[-*]?\s*\*\*Answer:\*\*", buf[idx], re.IGNORECASE):
                    buf[idx] = f"  - **Answer:** {ans_val}"
                    replaced = True
                    break
                if re.match(r"^(?:\d+\.|[-*])\s+", buf[idx].strip()):
                    break
            if not replaced:
                buf.append(f"  - **Answer:** {ans_val}")
            answered_count += 1

    for line in lines:
        s = line.strip()
        hm = re.match(r"^(#{1,6})\s+(.*)$", s)
        if hm:
            if in_q and len(hm.group(1)) <= 2:
                _inject(cur_qid, out_lines)
                cur_qid = None
                in_q = False
            elif re.match(r"^questions for\b", hm.group(2).strip(), re.IGNORECASE):
                in_q = True
            out_lines.append(line)
            continue
        if in_q:
            qm = re.match(r"^(?:\d+\.|[-*])\s+\*\*(Q\d+)\*\*\s*[—:-]?\s*(.+)$", s)
            if not qm:
                qm = re.match(r"^(\d+)\.\s+(.+)$", s)
            if qm:
                _inject(cur_qid, out_lines)
                cur_qid = (
                    qm.group(1) if qm.group(1).startswith("Q") else f"Q{qm.group(1)}"
                )
        out_lines.append(line)
    if in_q:
        _inject(cur_qid, out_lines)

    new_body = "\n".join(out_lines).rstrip("\n") + "\n"
    remaining = parse_questions(new_body)
    unanswered = [q for q in remaining if not q["answer"]]
    cur_status = str(meta.get("status") or "new").strip().lower()
    if (
        cur_status in ("new", "questions")
        and remaining
        and not unanswered
        or cur_status == "questions"
        and answered_count > 0
        and not unanswered
    ):
        meta["status"] = "interviewing"

    who = (answered_by or str(meta.get("requested_by") or C.signer())).strip()
    req_path.write_text(_dump_fm(meta, new_body), encoding="utf-8")
    canonical_id = str(meta.get("id") or req_id).strip()
    _append_request_ledger(root, "answered", canonical_id, who, via=via)
    return {
        "id": canonical_id,
        "path": req_path.resolve().relative_to(root.resolve()).as_posix(),
        "status": meta.get("status"),
        "answered": answered_count,
        "questions": remaining,
    }


def request_info(path: Path) -> dict[str, Any]:
    """Read request front matter, parsed questions, and effective status."""
    text = path.read_text(encoding="utf-8")
    meta, body = C.split_fm(text)
    req_id = str(meta.get("id") or "").strip()
    if not req_id:
        m = re.match(r"^(REQ-\d+)", path.name, re.IGNORECASE)
        req_id = m.group(1).upper() if m else path.stem
    kind = str(meta.get("kind") or "feature").strip().lower()
    status = str(meta.get("status") or "new").strip().lower()
    if status not in VALID_STATUSES:
        status = "new"
    qs = parse_questions(body)
    unanswered = [q for q in qs if not q["answer"]]
    if unanswered and status in ("new", "questions", "interviewing"):
        status = "questions"
    return {
        "id": req_id,
        "kind": kind,
        "status": status,
        "raw_status": str(meta.get("status") or "new").strip().lower(),
        "title": str(meta.get("title") or req_id),
        "requested_by": str(meta.get("requested_by") or "").strip(),
        "requested_at": str(meta.get("requested_at") or "").strip(),
        "converted_to": str(meta.get("converted_to") or "").strip(),
        "declined_reason": str(meta.get("declined_reason") or "").strip(),
        "questions": qs,
        "unanswered": unanswered,
        "meta": meta,
        "body": body,
    }


def mark_converted(ctx: C.Ctx, req_id: str, target_ref: str) -> Path | None:
    """Update a request's ``status: converted`` and ``converted_to: <target_ref>``."""
    rp = find_request(ctx, req_id)
    if rp is None or not rp.is_file():
        return None
    text = rp.read_text(encoding="utf-8")
    rp.write_text(
        C.set_fm(text, {"status": "converted", "converted_to": target_ref}),
        encoding="utf-8",
    )
    return rp


def target_exists(ctx: C.Ctx, converted_to: str) -> tuple[bool, Path | None]:
    """Check whether a request's ``converted_to`` reference resolves to a file."""
    ref = (converted_to or "").strip()
    if not ref:
        return False, None
    if re.match(r"^(?:workspace/)?RFC-?\d+", ref, re.IGNORECASE):
        p = C.find_rfc(ctx, ref)
        return (p is not None and p.is_file()), p
    if re.match(r"^(?:[\w.-]+/)?bugs/", ref, re.IGNORECASE) or ref.startswith("bugs/"):
        repo_part, _, _rest = ref.partition("/")
        slug = ref.split("bugs/", 1)[-1].removesuffix(".md")
        bases = []
        if ctx.workspace and "/" in ref and not ref.startswith("bugs/"):
            bases.append(ctx.workspace / repo_part)
        bases.extend([r for r in (ctx.repo, ctx.workspace) if r])
        for b in bases:
            cand = b / "bugs" / f"{slug}.md"
            if cand.is_file():
                return True, cand
        return False, None
    # Relative path or feature ref (e.g. specs/001-slug/spec.md or repo/001-slug)
    for base in request_roots(ctx):
        p = base / ref
        if p.is_file():
            return True, p
        if (p / "spec.md").is_file():
            return True, p / "spec.md"
        if (base / "specs" / ref / "spec.md").is_file():
            return True, base / "specs" / ref / "spec.md"
    if ctx.workspace:
        _rc, fdir = C.resolve_feature(ctx, ref)
        if fdir and (fdir / "spec.md").is_file():
            return True, fdir / "spec.md"
    return False, None
