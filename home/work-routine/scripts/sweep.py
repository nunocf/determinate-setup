"""The morning sweep of todo.md against the last journal day.

- Carry-over comes only from that day's `### Open at the end`: unticked items of Mine go under `## Now`, the items of
  Waiting on others under `## Waiting`. Running in a session is reported, not carried.
- An item marked done anywhere in that day (a ticked checkbox or a `- Done: ` bullet) is done: it is not carried, and
  its copy in todo.md is removed (the day records it).
- A ticked item in todo.md is removed once that day's `## Done today` records it; until then it stays ticked.
- An item already in todo.md (same text or same source link) is not added again. A `Pick from inbox/...` item whose
  file is gone is dropped (the meeting was picked).
"""

from __future__ import annotations

import re
from pathlib import Path

from common import (NOTEBOOK, md_files, read_note, done_marks, is_done, is_unticked, item_text, open_groups, same, section, section_body,
                    top_blocks)

TODO_SECTIONS = ("## Now", "## Next", "## Waiting", "## Parked")


def todo_items(todo: str) -> list[str]:
    return [b for h in TODO_SECTIONS for b in top_blocks(section_body(todo, h))]


def add_to(todo: str, heading: str, block: str) -> str:
    span = section(todo, heading)
    if not span:
        return todo.rstrip("\n") + f"\n\n{heading}\n\n{block}\n"
    body = todo[span[0]:span[1]].rstrip("\n")
    body = (body + "\n" if body.strip() else "\n") + block + "\n\n"
    return todo[: span[0]] + body + todo[span[1]:]


def remove(todo: str, block: str) -> str:
    return re.sub(rf"^{re.escape(block)}\n", "", todo, count=1, flags=re.M)


def picked(block: str) -> bool:
    m = re.search(r"Pick from `inbox/([^`]+)`", block)
    return bool(m) and (NOTEBOOK / "inbox" / m.group(1)) not in md_files(NOTEBOOK / "inbox")


def as_todo(block: str, day: str) -> str:
    """The item as a todo checkbox, wrapped lines at todo.md's two-space indent, the day as its source link."""
    first, *rest = block.splitlines()
    first = re.sub(r"^- (?:\[[ xX]\] )?", "- [ ] ", first)
    rest = [ln if ln.lstrip().startswith("- ") else "  " + ln.strip() for ln in rest]
    if "[[" not in block:
        link = f"([[{day}|{day}]])"
        if rest or len(first) + len(link) > 118:
            rest.append(f"  {link}")
        else:
            first += f" {link}"
    return "\n".join([first, *rest])


def sweep(prev: Path, todo: str) -> tuple[str, dict[str, list[str]]]:
    text = read_note(prev)
    day = prev.stem
    # A tick in todo.md is as good as a tick in the journal.
    marks = done_marks(text) + [item_text(b) for b in todo_items(todo) if re.match(r"- \[[xX]\] ", b)]
    done_today = section_body(text, "## Done today")
    record = top_blocks(done_today.replace(section_body(text, "### Open at the end"), ""))
    report: dict[str, list[str]] = {"carried": [], "done": [], "recorded": [], "running": [], "waiting": []}

    for block in todo_items(todo):
        if block.startswith("- [ ] ") and is_done(item_text(block), marks):
            todo = remove(todo, block)
            report["done"].append(item_text(block))
        elif re.match(r"- \[[xX]\] ", block) and any(same(item_text(block), item_text(r)) for r in record):
            todo = remove(todo, block)
            report["recorded"].append(item_text(block))

    groups = open_groups(text)
    report["running"] = [item_text(b) for b in groups["Running in a session"]]
    for heading, blocks in (("## Now", [b for b in groups["Mine"] if is_unticked(b)]),
                            ("## Waiting", [b for b in groups["Waiting on others"] if not re.match(r"- \[[xX]\]", b)])):
        for block in blocks:
            t = item_text(block)
            if is_done(t, marks) or picked(block) or any(same(t, item_text(b)) for b in todo_items(todo)):
                continue
            todo = add_to(todo, heading, as_todo(block, day))
            report["carried" if heading == "## Now" else "waiting"].append(t)
    return todo, report
