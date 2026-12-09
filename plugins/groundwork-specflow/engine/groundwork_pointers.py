"""Code map pointers for one request (STANDARD.md §5g): where to look first, matched from the words of the prompt.

The session start shows the map once; a request made an hour later still needs to know which folder it is about.
Each prompt's words are matched against CODEMAP.md (folder paths, their Holds descriptions, the outside systems
and the files that call them) and against code file names. The best few matches are given to the agent with the
prompt, so it opens them instead of searching. Plain word matching, no model, no network: a rare word (a folder
name, a library) weighs more than a common one, and a match in a name weighs more than one in a description.
"""

from __future__ import annotations

import math
import re
from pathlib import Path, PurePosixPath

import groundwork_codemap as M
import groundwork_core as C
import groundwork_layout as L

MIN_PROMPT_CHARS = (
    12  # "yes", "go ahead", "thanks" are not requests to look anything up
)
MAX_POINTERS = 6
MIN_SCORE = 1.5  # one name match on a rare word clears it; one common word in a description does not

_FILLER = """
the and for with that this from into onto when what where which while about after before also again
all any are can could did does doing done each else even ever every few get gets give got had has have
how its just let like make made many may might more most much must need needs new not now off old one
only other our out over own put really same see seem should show some such than then them there these
they thing things those too try use used uses using very want was way were will would yes you your
please thanks thank okay sure maybe still here able add added adding change changed changes changing
code file files folder folders fix fixed fixes fixing look work works working run runs running write
implement implementing update updated updating remove removed create created check checks something
groundwork claude agent repo project todo
"""
STOP = set(re.split(r"\s+", _FILLER.strip()))


def words(text: str) -> list[str]:
    """Lowercase words of three or more letters: camelCase and snake_case split, a plural 's' dropped."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    out = []
    for w in re.findall(r"[A-Za-z][A-Za-z0-9]+", text):
        w = w.lower()
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if len(w) >= 3 and w not in STOP:
            out.append(w)
    return out


def _rows(text: str) -> tuple[list[tuple[str, str]], list[tuple[str, str, list[str]]]]:
    """(folder, holds) rows and (kind, library, called-from files) rows of CODEMAP.md."""
    folders, systems, section = [], [], ""
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        if not line.startswith("| ") or line.startswith(
            ("| ---", "| Folder", "| Kind")
        ):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if (
            section.startswith("folders")
            and len(cells) >= 4
            and cells[0].startswith("`")
        ):
            holds = "" if M.TODO in cells[3] else cells[3]
            folders.append((cells[0].strip("`"), holds))
        elif section.startswith("outside systems") and len(cells) >= 3:
            systems.append((cells[0], cells[1], re.findall(r"`([^`]+)`", cells[2])))
    return folders, systems


def pointers(repo: Path, prompt: str, limit: int = MAX_POINTERS) -> list[str]:
    """The few places in the code this request is most likely about, best first. Empty when nothing matches well."""
    if len(prompt.strip()) < MIN_PROMPT_CHARS:
        return []
    asked = set(words(prompt))
    if not asked:
        return []
    p = C._find_ci(repo, M.FILE)
    if p is None:
        return []
    try:
        folders, systems = _rows(p.read_text(encoding="utf-8"))
    except OSError:
        return []
    # Each candidate: (kind, label, line shown, words in its name, words in its description)
    items: list[tuple[str, str, str, set[str], set[str]]] = []
    for folder, holds in folders:
        if folder in (".", "—"):
            continue
        line = f"`{folder}/`" + (f" holds {holds}" if holds else "")
        items.append(("folder", folder, line, set(words(folder)), set(words(holds))))
    for kind, lib, called in systems:
        shown = ", ".join(f"`{x}`" for x in called[:3])
        line = f"{kind} via {lib}: {shown}"
        items.append(("system", lib, line, set(words(f"{kind} {lib}")), set()))
    whole = L.whole_repo(repo)
    for rel in L.code_files(repo, whole, skip_generated=False, all_langs=True):
        path = PurePosixPath(rel)
        name, parent = set(words(path.stem)), set(words(path.parent.name))
        items.append(("file", rel, f"`{rel}`", name, parent))
    if not items:
        return []
    df: dict[str, int] = {}
    for _kind, _label, _line, name, desc in items:
        for w in name | desc:
            df[w] = df.get(w, 0) + 1
    n = len(items)

    def idf(w: str) -> float:
        return math.log(1 + n / df.get(w, n))

    scored = []
    for kind, label, line, name, desc in items:
        s = sum(2 * idf(w) for w in asked & name)
        s += sum(idf(w) for w in (asked & desc) - name)
        if s >= MIN_SCORE:
            scored.append((s, kind, label, line))
    scored.sort(key=lambda x: (-x[0], x[2]))
    out: list[str] = []
    shown_dirs: set[str] = set()
    for _s, kind, label, line in scored:
        # a file inside a folder already shown adds nothing the folder line did not say
        if kind == "file" and any(label.startswith(d + "/") for d in shown_dirs):
            continue
        if kind == "file" and L.is_generated(repo, whole, label):
            continue  # build output: never where a change belongs
        out.append(line)
        if kind == "folder":
            shown_dirs.add(label)
        if len(out) >= limit:
            break
    return out


def note(repo: Path, prompt: str) -> str:
    """The pointers as one line for the prompt hook, or '' when there are none."""
    found = pointers(repo, prompt)
    if not found:
        return ""
    return (
        " CODE MAP POINTERS for this request (matched from CODEMAP.md and file names; open these before searching): "
        + "; ".join(found)
        + "."
    )
