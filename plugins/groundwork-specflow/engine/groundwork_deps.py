"""Who depends on a file (STANDARD.md §5g): the files that import it, shown right after the agent edits it.

An agent that changes a function sees the file it edited, not the five files that call it. After each edit the
`after-edit` hook names the files that import the edited one, so the agent checks them before it calls the work
done. Read from the same import statements the layout checks use (Python, JavaScript/TypeScript, Go, Rust), by plain
text matching: no model, no network, no index to keep up to date. A dynamic import or an import through a path
alias the scan does not know is not seen, so the list can be short; it is never padded with guesses.
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path, PurePosixPath

import groundwork_layout as L

JS_EXT = (
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".mts",
    ".cts",
    ".vue",
    ".svelte",
)
BUDGET_S = 2.0  # the agent waits on this after every edit; a huge repo gets a partial list, said so
MAX_BYTES = 300_000


def _strip_ext(rel: str) -> str:
    p = PurePosixPath(rel)
    return p.with_suffix("").as_posix() if p.suffix else rel


def _py_modules(repo: Path, rel: str) -> set[str]:
    """The dotted names other files can import `rel` by: from the repo root, from src/, and from the folder
    above its top package (the highest folder above it that still has an __init__.py)."""
    dirs = list(PurePosixPath(rel).parts[:-1])
    stem = PurePosixPath(rel).stem
    parts = dirs if stem == "__init__" else [*dirs, stem]
    if not parts:
        return set()
    out = {".".join(parts)}
    if parts[0] == "src":
        out.add(".".join(parts[1:]))
    k = len(dirs)
    while k > 0 and (repo.joinpath(*dirs[:k]) / "__init__.py").is_file():
        k -= 1
    out.add(".".join(parts[k:]))
    return {m for m in out if m}


def _py_hits(text: str, src: str, rel_noext: str, mods: set[str]) -> bool:
    here = PurePosixPath(src).parent
    for m in L.PY_IMPORT.finditer(text):
        for part in m.group(1).split(","):
            spec = part.split(" as ")[0].strip()
            if spec in mods:
                return True
    for m in L.PY_FROM.finditer(text):
        dots, mod = len(m.group(1)), m.group(2)
        names = [n for n in re.split(r"[\s,]+", m.group(3)) if n and n != "*"]
        if dots:
            base = here
            for _ in range(dots - 1):
                base = base.parent
            stem = (base / mod.replace(".", "/")).as_posix() if mod else base.as_posix()
            cands = {stem} | {f"{stem}/{n}" for n in names}
            cands = {os.path.normpath(c).replace("\\", "/") for c in cands}
            if rel_noext in cands or rel_noext.removesuffix("/__init__") in cands:
                return True
        elif mod in mods or any(f"{mod}.{n}" in mods for n in names):
            return True
    return False


def _js_hits(text: str, src: str, targets: set[str]) -> bool:
    here = PurePosixPath(src).parent.as_posix()
    for m in L.JS_IMPORT.finditer(text):
        spec = m.group(1)
        if spec.startswith("."):
            cand = os.path.normpath(f"{here}/{spec}").replace("\\", "/")
        elif spec.startswith(("@/", "~/")):
            cand = f"src/{spec[2:]}"
        else:
            continue
        cand = cand.removeprefix("./")
        if cand in targets or _strip_ext(cand) in targets:
            return True
    return False


def _rs_aliases(repo: Path, mod: str) -> dict[str, str]:
    """{path: name} for each item of `mod` its parent module hands on with `pub use` (parser/mod.rs saying
    `pub use self::matcher::Matcher` makes crate::parser::Matcher reach parser/matcher.rs). One hop: the parent
    is where Rust code re-exports, and following every chain would read the crate twice."""
    parent = PurePosixPath(mod).parent.as_posix()
    out: dict[str, str] = {}
    for f in (
        f"{parent}/mod.rs",
        f"{parent}.rs",
        f"{parent}/lib.rs",
        f"{parent}/main.rs",
    ):
        try:
            text = (repo / f).read_text(encoding="utf-8", errors="replace")[:MAX_BYTES]
        except OSError:
            continue
        for spec, name in L.rs_reexports(L._strip_comments(text, "rs")):
            if spec.endswith("*"):
                continue  # a glob hands on everything: no name to look for
            cand = L.rs_target(repo, f, spec)
            if cand and cand.startswith(mod + "/") and "/" not in cand[len(mod) + 1 :]:
                out[f"{L.rs_module_dir(f)}/{name}"] = name
    return out


def _rs_hits(
    repo: Path, text: str, src: str, mod: str, aliases: dict[str, str]
) -> bool:
    """A Rust file uses module `mod` (a path without extension) when one of its paths lands on the module or on
    an item in it, directly or through a re-export. A path that goes on into one of the module's own child
    modules is about the child, not it."""
    for spec, _line, _lv in L.imports(text, "rs"):
        cand = L.rs_target(repo, src, spec)
        if not cand:
            continue
        if cand == mod or any(cand == a or cand.startswith(a + "/") for a in aliases):
            return True
        if cand.startswith(mod + "/"):
            seg = cand[len(mod) + 1 :].split("/")[0]
            if (
                not (repo / mod / f"{seg}.rs").is_file()
                and not (repo / mod / seg).is_dir()
            ):
                return True
    return False


def _go_module(repo: Path) -> str | None:
    try:
        m = re.search(
            r"^module\s+(\S+)",
            (repo / "go.mod").read_text(encoding="utf-8"),
            re.MULTILINE,
        )
    except OSError:
        return None
    return m.group(1) if m else None


def importers(
    repo: Path, rel: str, budget_s: float = BUDGET_S
) -> tuple[list[str], bool]:
    """(files that import `rel`, whether every code file was read in time). Empty for a file the scan cannot read."""
    lg = L.lang(rel)
    if lg is None:
        return [], True
    rel_noext = _strip_ext(rel)
    path = PurePosixPath(rel)
    if lg == "py":
        mods = _py_modules(repo, rel)
        needle = path.parent.name if path.stem == "__init__" else path.stem
    elif lg == "rs":
        mod = L.rs_module_path(rel)
        if mod is None:
            return [], True  # a crate root: every file of the crate reaches it
        aliases = _rs_aliases(repo, mod)
        needle = PurePosixPath(mod).name
        needles = [needle, *aliases.values()]
    elif lg == "js":
        targets = {rel, rel_noext}
        if path.stem == "index":
            targets.add(path.parent.as_posix())
        needle = path.parent.name if path.stem == "index" else path.stem
    else:
        gomod = _go_module(repo)
        if not gomod:
            return [], True
        pkg = path.parent.as_posix()
        go_spec = gomod if pkg == "." else f"{gomod}/{pkg}"
        needle = go_spec
    started, complete, out = time.monotonic(), True, []
    whole = L.whole_repo(repo)
    # build output is filtered from the hits only: reading every file's header first would double the cost
    for src in L.code_files(repo, whole, skip_generated=False):
        if src == rel or L.lang(src) != lg:
            continue
        if lg == "go" and PurePosixPath(src).parent == path.parent:
            continue  # the same package: its files share names without importing each other
        if time.monotonic() - started > budget_s:
            complete = False
            break
        try:
            with open(repo / src, encoding="utf-8", errors="replace") as fh:
                text = fh.read(MAX_BYTES)
        except OSError:
            continue
        if lg == "rs":
            if not any(n in text for n in needles):
                continue
        elif needle and needle not in text:
            continue  # cheap: most files never mention the edited one
        text = L._strip_comments(text, lg)
        if lg == "py":
            hit = _py_hits(text, src, rel_noext, mods)
        elif lg == "js":
            hit = _js_hits(text, src, targets)
        elif lg == "rs":
            hit = _rs_hits(repo, text, src, mod, aliases)
        else:
            hit = any(spec == go_spec for spec, _l, _lv in L.imports(text, "go"))
        if hit and not L.is_generated(repo, whole, src):
            out.append(src)
    return sorted(out), complete


SHOWN = 8


def note(repo: Path, rel: str) -> str:
    """One line for the agent after it edits `rel`: what imports it. '' when nothing does."""
    found, complete = importers(repo, rel)
    if not found:
        return ""
    code = [f for f in found if not L.is_test(f)]
    tests = [f for f in found if L.is_test(f)]

    def names(fs: list[str]) -> str:
        shown = ", ".join(f"`{f}`" for f in fs[:SHOWN])
        return shown + (f" (+{len(fs) - SHOWN} more)" if len(fs) > SHOWN else "")

    parts = []
    if code:
        parts.append(f"imported by {len(code)} file(s): {names(code)}")
    if tests:
        parts.append(f"tested by {names(tests)}")
    more = "" if complete else " (the scan ran out of time, so there may be more)"
    return (
        f"`{rel}` is "
        + "; ".join(parts)
        + more
        + ". If this edit changed a name, a signature or what it "
        "returns, check those files still work with it, and run the tests that cover them before calling the work done."
    )
