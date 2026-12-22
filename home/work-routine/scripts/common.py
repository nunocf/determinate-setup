"""Shared helpers for the morning brief and the evening wrap: the notebook's files, the pulls, the journal."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

NOTEBOOK = Path(os.environ.get("WORK_NOTEBOOK", str(Path.home() / "dev" / "myzk")))
CACHE = NOTEBOOK / ".cache" / "work"
SPRINT_LIST_ID = "901222537340"
# WORK_TODAY pins the day for tests and dry runs.
TODAY = dt.date.fromisoformat(os.environ["WORK_TODAY"]) if os.environ.get("WORK_TODAY") else dt.date.today()


def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


def run_status(*args: str, with_stderr: bool = False) -> tuple[int, str]:
    """Exit code and output; 127 when the command is not on the PATH."""
    try:
        res = subprocess.run(args, cwd=NOTEBOOK, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        log(f"{args[0]}: not on the PATH")
        return 127, ""
    if res.stderr.strip():
        log(f"{args[0]}: {res.stderr.strip()}")
    return res.returncode, res.stdout + (res.stderr if with_stderr else "")


def run(*args: str, check: bool = True, with_stderr: bool = False) -> str:
    rc, out = run_status(*args, with_stderr=with_stderr)
    if check and rc != 0:
        raise SystemExit(f"{' '.join(args)} exited {rc}")
    return out


# --- files a jailed session can write ------------------------------------------------------------------------------
# The coordinator jail writes journal/, docs/, notes/, work/ and inbox/. These scripts run on the host, so they never
# follow a symlink there, read only plainly named regular files, and write without following a link.

SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\.md")


def no_links(path: Path) -> bool:
    """No symlink on the way from the notebook down to `path` (the notebook itself may be one)."""
    p = path
    while p != NOTEBOOK and NOTEBOOK in p.parents:
        if p.is_symlink():
            return False
        p = p.parent
    return True


def md_files(folder: Path) -> list[Path]:
    """The notebook folder's plainly named regular .md files; links and odd names are skipped."""
    if not folder.is_dir() or not no_links(folder):
        return []
    return sorted(p for p in folder.iterdir()
                  if SAFE_NAME.fullmatch(p.name) and not p.is_symlink() and p.is_file())


def read_note(path: Path) -> str:
    if not no_links(path):
        raise SystemExit(f"{path}: a symlink on the way; not reading it")
    return path.read_text() if path.exists() else ""


def write_note(path: Path, text: str, exclusive: bool = False) -> None:
    """Write without following a symlink; with exclusive, only a new file."""
    if not no_links(path.parent) or path.is_symlink():
        raise SystemExit(f"{path}: a symlink on the way; not writing it")
    flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | (os.O_EXCL if exclusive else os.O_TRUNC)
    with os.fdopen(os.open(path, flags, 0o644), "w") as f:
        f.write(text)


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def pull(source: str, base: Path = CACHE) -> list[dict]:
    return read_jsonl(base / f"{source}.jsonl")


def notify(title: str, text: str) -> None:
    if os.environ.get("WORK_QUIET") or not Path("/usr/bin/osascript").exists():
        return
    text = text.replace('"', "'")
    subprocess.run(["/usr/bin/osascript", "-e", f'display notification "{text}" with title "{title}"'], check=False)


# --- work notes -------------------------------------------------------------------------------------------------

def frontmatter(text: str) -> dict:
    """The keys this routine needs (label, title, refs, tags) from a note's YAML frontmatter, without a YAML parser."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    out: dict = {"refs": []}
    if not m:
        return out
    key = None
    for line in m.group(1).splitlines():
        item = re.match(r"\s+-\s+\"?(.*?)\"?\s*$", line)
        if item and key == "refs":
            out["refs"].append(item.group(1))
            continue
        kv = re.match(r"(\w+):\s*(.*)$", line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            if key != "refs":
                out[key] = val.strip('"')
    return out


def work_notes() -> dict[str, tuple[str, str]]:
    """ref -> (stem, short title) for every open work note."""
    notes = {}
    for path in md_files(NOTEBOOK / "work"):
        fm = frontmatter(path.read_text())
        if "work/open" not in fm.get("tags", ""):
            continue
        short = fm.get("label") or fm.get("title") or path.stem
        for ref in fm["refs"]:
            notes[ref] = (path.stem, short)
    return notes


def note_link(item: dict, notes: dict) -> str | None:
    hit = notes.get(f"{item['system']}:{item['id']}")
    return f"[[{hit[0]}|{hit[1]}]]" if hit else None


def ref_label(item: dict) -> str:
    """`riveropkgs !136`, `main #12`, or the ClickUp id."""
    if item["system"] == "gitlab":
        project, sep, num = re.split(r"([!#])", item["id"], maxsplit=1)
        return f"{project.rsplit('/', 1)[-1]} {sep}{num}"
    return item["id"]


# --- the journal ------------------------------------------------------------------------------------------------

def journal_path(day: dt.date = TODAY) -> Path:
    return NOTEBOOK / "journal" / f"{day.isoformat()}.md"


def ensure_journal() -> Path:
    path = journal_path()
    if not path.exists():
        run("zk", "new", "journal", "--no-input", "-p")
    if not path.exists():
        raise SystemExit(f"zk did not create {path}")
    return path


def section(text: str, heading: str) -> tuple[int, int] | None:
    """Span of the body under `heading` (a full line such as `### Briefing`), up to the next heading of the same or a
    higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    m = re.search(rf"^{re.escape(heading)}[ \t]*\n", text, re.M)
    if not m:
        return None
    end_re = re.compile(rf"^#{{1,{level}}} ", re.M)
    nxt = end_re.search(text, m.end())
    return m.end(), nxt.start() if nxt else len(text)


def section_body(text: str, heading: str) -> str:
    span = section(text, heading)
    return text[span[0]:span[1]] if span else ""


def set_section(text: str, heading: str, body: str) -> str:
    span = section(text, heading)
    body = "\n" + re.sub(r"\n{3,}", "\n\n", body.strip("\n")) + "\n\n"
    if span:
        return text[: span[0]] + body + text[span[1]:]
    return text.rstrip("\n") + f"\n\n{heading}\n" + body


def checkbox_blocks(body: str, ticked: bool) -> list[str]:
    """Top-level checkbox items (with their indented children) that are ticked or not."""
    blocks, cur, keep = [], [], False
    for line in body.splitlines():
        top = re.match(r"- \[( |x|X)\] ", line)
        if top or (line and not line.startswith((" ", "\t"))):
            if cur and keep:
                blocks.append("\n".join(cur))
            cur, keep = [line], bool(top) and (top.group(1) != " ") == ticked
        elif cur:
            cur.append(line)
    if cur and keep:
        blocks.append("\n".join(cur))
    return blocks


# --- one checkbox per item --------------------------------------------------------------------------------------
# Only todo.md and the day's `### Open at the end` hold checkboxes. Everywhere else an item is a plain bullet that
# refers to it, so ticking one copy can never leave a stale one behind.

CHECKBOX = re.compile(r"^(\s*)- \[([ xX])\] ", re.M)


def plain(block: str) -> str:
    """A block with every checkbox turned into a plain bullet."""
    return CHECKBOX.sub(r"\1- ", block)


def write_or_diff(path: Path, new: str, dry_run: bool) -> None:
    """Write `new` to `path`, or with dry_run print the unified diff and leave the file alone."""
    import difflib
    old = read_note(path)
    if dry_run:
        rel = path.relative_to(NOTEBOOK) if path.is_relative_to(NOTEBOOK) else path
        sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), f"a/{rel}", f"b/{rel}"))
        return
    if new != old:
        write_note(path, new)


# --- matching one item across its copies --------------------------------------------------------------------------
# An item is the same item when its text is the same (ignoring links, marks and an outcome appended after it), or when
# it carries the same link and most of the same words.

WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
MDLINK = re.compile(r"\[([^\]]*)\]\((https?://[^)\s]+)\)")
DONE_PREFIX = re.compile(r"^(?:\s*)- (?:\[[xX]\] |Done: )")


def item_text(block: str) -> str:
    """The item's text: its first line without the bullet or mark, plus continuation lines that are not sub-bullets."""
    lines = block.splitlines()
    head = re.sub(r"^\s*(?:- (?:\[[ xX]\] )?)?(?:Done: )?", "", lines[0])
    rest = [ln.strip() for ln in lines[1:] if ln.strip() and not ln.lstrip().startswith("- ")]
    return " ".join([head, *rest]).strip()


def norm(text: str) -> str:
    text = WIKILINK.sub("", text)
    text = MDLINK.sub(r"\1", text)
    text = re.sub(r"\(\s*\)", "", text)
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def links(text: str) -> set[str]:
    return {m.group(2) for m in MDLINK.finditer(text)} | {m.group(1) for m in WIKILINK.finditer(text)}


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{4,}", norm(text)))


def same(a: str, b: str) -> bool:
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    short, long_ = sorted((na, nb), key=len)
    if len(short) >= 20 and long_.startswith(short):
        return True
    # A copy shortened or extended after its first words: "Sync with Alex on near-term backend tasks (in todo.md)".
    lead = 0
    for x, y in zip(na.split(), nb.split()):
        if x != y:
            break
        lead += 1
    wa, wb = words(a), words(b)
    small = min(len(wa), len(wb))
    overlap = len(wa & wb) / small if small else 0
    if lead >= 6 or (lead >= 4 and overlap >= 0.6):
        return True
    return bool(links(a) & links(b)) and small >= 2 and overlap >= 0.5


def done_marks(text: str, ticks_only: bool = False) -> list[str]:
    """Every item marked done anywhere in a note, at any depth, with its continuation lines: a ticked checkbox, and
    unless ticks_only a `- Done: ` bullet (a tick an earlier wrap already recorded, or a mark written by hand)."""
    lines, out = text.splitlines(), []
    for i, line in enumerate(lines):
        m = DONE_PREFIX.match(line)
        if not m or (ticks_only and not re.match(r"\s*- \[[xX]\] ", line)):
            continue
        indent = len(line) - len(line.lstrip())
        block = [line]
        for nxt in lines[i + 1:]:
            if not nxt.strip() or nxt.lstrip().startswith("- ") or len(nxt) - len(nxt.lstrip()) <= indent:
                break
            block.append(nxt)
        out.append(item_text("\n".join(block)))
    return out


def is_done(item: str, marks: list[str]) -> bool:
    return any(same(item, m) for m in marks)


def top_blocks(body: str) -> list[str]:
    """Top-level bullets with their indented children."""
    blocks: list[list[str]] = []
    for line in body.splitlines():
        if line.startswith("- "):
            blocks.append([line])
        elif blocks and (line.startswith((" ", "\t")) and line.strip()):
            blocks[-1].append(line)
        elif line.strip():
            blocks.append([])  # a line that is not a bullet ends the block before it
    return ["\n".join(b) for b in blocks if b]


GROUPS = ("Mine", "Running in a session", "Waiting on others")


def open_groups(text: str) -> dict[str, list[str]]:
    """`### Open at the end` by its bold group lines. A group with another name counts as Mine."""
    out: dict[str, list[str]] = {g: [] for g in GROUPS}
    body = section_body(text, "### Open at the end")
    pieces = re.split(r"^\*\*(.+?)\*\*[^\n]*$", body, flags=re.M)
    for name, chunk in zip(pieces[1::2], pieces[2::2]):
        group = next((g for g in GROUPS if name.lower().startswith(g.lower()[:7])), "Mine")
        out[group] += top_blocks(chunk)
    return out


def one_line(text: str) -> str:
    """An item as one line under ~120 characters: without links to notes, cut at a sentence when long."""
    text = re.sub(r"\s+", " ", re.sub(r"\(\s*\)", "", WIKILINK.sub("", text))).strip()
    if len(text) <= 110:
        return text
    stop = text.rfind(". ", 40, 110)
    if stop > 0:
        return text[: stop + 1]
    cut = max(text.rfind(sep, 40, 110) for sep in ("; ", ": ", ", "))
    return (text[:cut] if cut > 0 else text[:110].rsplit(" ", 1)[0]) + " …"


def is_unticked(block: str) -> bool:
    return block.startswith("- [ ] ")
