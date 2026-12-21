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


def run(*args: str, check: bool = True, with_stderr: bool = False) -> str:
    try:
        res = subprocess.run(args, cwd=NOTEBOOK, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        if check:
            raise SystemExit(f"{args[0]}: not on the PATH")
        log(f"{args[0]}: not on the PATH; skipped")
        return ""
    if res.stderr.strip():
        log(f"{args[0]}: {res.stderr.strip()}")
    if check and res.returncode != 0:
        raise SystemExit(f"{' '.join(args)} exited {res.returncode}")
    return res.stdout + (res.stderr if with_stderr else "")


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
    for path in sorted((NOTEBOOK / "work").glob("*.md")):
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


def nested_checkboxes(body: str, ticked: bool) -> list[str]:
    """Every checkbox line at any depth, ticked or not, without its children."""
    mark = "[xX]" if ticked else " "
    return [line.strip() for line in body.splitlines() if re.match(rf"\s*- \[{mark}\] ", line)]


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
    old = path.read_text() if path.exists() else ""
    if dry_run:
        rel = path.relative_to(NOTEBOOK) if path.is_relative_to(NOTEBOOK) else path
        sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), f"a/{rel}", f"b/{rel}"))
        return
    if new != old:
        path.write_text(new)
