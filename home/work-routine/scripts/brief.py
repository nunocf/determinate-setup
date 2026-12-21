"""Morning brief: pull, parity, and the day's Parity, Briefing and Plan in the journal. No model calls.

What needs judgment stays for a session: matching an untracked item to an existing note, the order of the day
beyond the fixed one below.

One checkbox per item: the brief writes none. Its items refer to `todo.md`, the work notes and the platforms as plain
bullets ("Next: ..."); the checkboxes live in `todo.md` and in the day's `### Open at the end`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
from collections import Counter, defaultdict

from sweep import sweep
from common import (CACHE, md_files, read_note, run_status, NOTEBOOK, SPRINT_LIST_ID, TODAY, checkbox_blocks, ensure_journal, journal_path, log,
                    note_link, notify, one_line, plain, pull, ref_label, run, section_body, set_section, work_notes,
                    write_or_diff)

PREV = CACHE / "prev"
MORNING = CACHE / "morning"

PARITY_ACTION = {
    "untracked": "track it, or add the ref to the note it belongs to",
    "local-only": "say where it belongs on a platform, or mark it local",
    "gone": "look it up: closed upstream (mark done) or reassigned",
    "done-but-open": "still open and mine upstream: close it there or reopen the note",
}
STATE_ORDER = ["changes_pending", "approved", "unreviewed", "waiting"]
STATE_TITLE = {
    "changes_pending": "Threads to address",
    "approved": "Can merge",
    "unreviewed": "Needs a reviewer or a nudge",
    "waiting": "Waiting",
}


def snapshot(dest) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for f in CACHE.glob("*.jsonl"):
        shutil.copy2(f, dest / f.name)


def headline(item: dict, bold: bool = True) -> str:
    link = f"[{ref_label(item)}]({item['url']})"
    return f"- {'**' + link + '**' if bold else link}, {item['title']}"


def with_note(item: dict, notes: dict) -> list[str]:
    link = note_link(item, notes)
    return [f"  - Note: {link}"] if link else ["  - No work note yet (parity lists it)."]


def parity_block(findings: list[dict] | None, counts: dict) -> list[str]:
    lines = [f"- Pull at {counts['time']}: " + ", ".join(f"{n} {s}" for s, n in counts["sources"].items()) + "."]
    if counts["failed"]:
        lines.append(f"- **Pull failed for: {', '.join(counts['failed'])}** (their last good file is used).")
    if findings is None:
        lines.append("- **work-parity did not run**: parity unknown today.")
    elif not findings:
        lines.append("- Parity is empty.")
    for f in findings or []:
        title = f.get("title") or f.get("ref")
        target = f"[{title}]({f['url']})" if f.get("url") else f"`{f.get('ref') or f.get('note')}`"
        lines.append(f"- **{f['finding']}**: {target}")
        lines.append(f"  - Next: {PARITY_ACTION.get(f['finding'], 'decide')}.")
    lines.append("- Todo sweep: done (Briefing, Last session). Meeting actions and drop folders: in a session.")
    return lines


def last_day():
    """The last journal day before today that has a `## Done today`."""
    days = [p for p in md_files(NOTEBOOK / "journal") if p.stem < TODAY.isoformat()]
    return next((p for p in reversed(days) if section_body(p.read_text(), "## Done today").strip()), None)


def last_session_block(prev, report: dict | None) -> list[str]:
    if prev is None or report is None:
        return ["- No earlier day with a record."]
    lines = [f"From [[{prev.stem}|{prev.stem}]], what its Open at the end left:"]
    for key, title in (("carried", "Carried into `todo.md` ## Now"), ("waiting", "Carried into `todo.md` ## Waiting"),
                       ("running", "Still running in a session"),
                       ("done", "Done that day, taken off `todo.md`"),
                       ("recorded", "Recorded that day, taken off `todo.md`")):
        if report[key]:
            # One short line each: todo.md keeps the full text and the source link.
            lines += ["", f"_{title}:_", *(f"- {one_line(t)}" for t in report[key])]
    if len(lines) == 1:
        lines.append("- Nothing left open.")
    return lines


def todo_block(text: str | None) -> list[str]:
    if text is None:
        return ["- No `todo.md`."]
    now = checkbox_blocks(section_body(text, "## Now"), ticked=False)
    waiting = checkbox_blocks(section_body(text, "## Waiting"), ticked=False)
    parked = checkbox_blocks(section_body(text, "## Parked"), ticked=False)
    now, waiting, parked = ([plain(b) for b in x] for x in (now, waiting, parked))
    lines = ["_Tick these in `todo.md`._", "", "**Now**", *(now or ["- Nothing."]), "",
             "**Waiting**", *(waiting or ["- Nothing."]), ""]
    if TODAY.weekday() == 0 and parked:
        lines += ["**Parked** (Monday: keep, take back or drop each)", *parked]
    else:
        lines.append(f"- Parked: {len(parked)}.")
    return lines


def sprint_block(notes: dict) -> tuple[list[str], list[dict]]:
    tasks = [t for t in pull("clickup-mine") if str(t.get("extra", {}).get("list_id")) == SPRINT_LIST_ID]
    if not tasks:
        return ["- No sprint tasks assigned to me."], []
    groups = defaultdict(list)
    for t in tasks:
        groups[t["state"].lower()].append(t)
    lines = []
    for state in sorted(groups, key=lambda s: ["in progress", "review", "to do"].index(s) if s in
                        ["in progress", "review", "to do"] else 9):
        lines.append(f"**{state.capitalize()}**")
        for t in groups[state]:
            lines += [f"- **[{t['id']}]({t['url']})**, {t['title']}", *with_note(t, notes)]
        lines.append("")
    return lines, tasks


def my_mrs_block(notes: dict) -> tuple[list[str], dict]:
    mrs = sorted(pull("gitlab-my-mrs"), key=lambda m: m["updated"])
    if not mrs:
        return ["- No open MRs of mine."], {}
    groups = defaultdict(list)
    for m in mrs:
        groups[m["extra"].get("review_state", "waiting")].append(m)
    lines = []
    for state in sorted(groups, key=lambda s: STATE_ORDER.index(s) if s in STATE_ORDER else 9):
        lines.append(f"**{STATE_TITLE.get(state, state)}**")
        for m in groups[state]:
            x = m["extra"]
            lines += [headline(m), *with_note(m, notes)]
            if x.get("draft"):
                lines.append("  - Draft.")
            approved = ", ".join(x.get("approved_by") or []) or "none"
            reviewers = ", ".join(x.get("reviewers") or []) or "none"
            lines.append(f"  - Approvals: {approved}. Reviewers: {reviewers}.")
            if x.get("unresolved_threads"):
                lines.append(f"  - **{x['unresolved_threads']} unresolved thread(s)**, last activity by "
                             f"{x.get('last_activity_by', '?')} at {x.get('last_activity_at', '?')[:16]}.")
            action = {"changes_pending": "Address the threads.", "approved": "Merge.",
                      "unreviewed": "Request a reviewer or nudge."}.get(state)
            lines.append(f"  - Next: {action}" if action else f"  - Waiting since {m['updated'][:10]}.")
        lines.append("")
    return lines, groups


def reviews_block(notes: dict) -> tuple[list[str], list[dict]]:
    owed = [i for i in pull("gitlab-mine")
            if i["kind"] == "merge_request" and "reviewer" in i.get("extra", {}).get("role", [])]
    if not owed:
        return ["- None."], []
    lines = []
    for i in sorted(owed, key=lambda i: i["updated"]):
        lines += [headline(i), *with_note(i, notes), "  - Next: review."]
    return lines, owed


def feed_block() -> list[str]:
    now = pull("gitlab-unassigned")
    before = {i["id"] for i in pull("gitlab-unassigned", PREV)}
    counts = Counter((i["project"].rsplit("/", 1)[-1], i["kind"].replace("merge_request", "MR")) for i in now)
    lines = [f"- {len(now)} unassigned: " + ", ".join(f"{n} {k}(s) in {p}" for (p, k), n in sorted(counts.items())) + "."]
    new = [i for i in now if i["id"] not in before] if before else []
    if not before:
        lines.append("- No previous pull to compare with; new items are listed from tomorrow.")
    elif not new:
        lines.append("- Nothing new since the last pull.")
    else:
        lines.append(f"- New since the last pull ({len(new)}):")
        lines += [f"  {headline(i, bold=False)}" for i in sorted(new, key=lambda i: i["id"])]
    lines.append("- No security-scanner source yet: Aikido is not in the pull.")
    return lines


def inbox_block() -> list[str]:
    files = md_files(NOTEBOOK / "inbox")
    # As the zk profile says: find without -L never enters a symlinked folder, -type f drops symlinked files.
    found = subprocess.run(["find", str(NOTEBOOK.parent), "-maxdepth", "5", "-path", "*/.zk-drop/*.md", "-type", "f"],
                           capture_output=True, text=True, check=False).stdout.split()
    drops = sorted(p for p in found if re.fullmatch(r"[A-Za-z0-9._/-]+", p))
    lines = []
    for f in files:
        lines.append(f"- Pick from `inbox/{f.name}` ({f.read_text().count('- [ ]')} items).")
    for d in drops:
        lines.append(f"- Drop-folder proposal: `{d}`.")
    return lines or ["- Nothing waiting."]


def plan_block(mr_groups: dict, owed: list, tasks: list, notes: dict, todo: str | None) -> list[str]:
    steps = []
    for state, verb in [("changes_pending", "Address threads on"), ("approved", "Merge"),
                        ("unreviewed", "Get a reviewer for")]:
        for m in mr_groups.get(state, []):
            link = note_link(m, notes) or ref_label(m)
            steps.append((f"**{ref_label(m)}**", [f"   - {link}", f"   - Next: {verb} {ref_label(m)}."]))
    for i in owed:
        steps.append((f"**{ref_label(i)}**", [f"   - {note_link(i, notes) or i['title']}",
                                               f"   - Next: review {ref_label(i)}."]))
    for t in sorted(tasks, key=lambda t: t["state"].lower() != "in progress"):
        steps.append((f"**{t['id']}** ({t['state'].lower()})", [f"   - {note_link(t, notes) or t['title']}",
                                                                 f"   - Next: the next step on {t['id']}."]))
    now = checkbox_blocks(section_body(todo, "## Now"), ticked=False) if todo is not None else []
    if now:
        steps.append(("**Todo, Now** (tick in `todo.md`)", ["   " + plain(b.splitlines()[0]) for b in now]))
    if not steps:
        return ["- Nothing scheduled from the platforms; pick from the todo list."]
    out = []
    for n, (title, sub) in enumerate(steps, 1):
        out += [f"{n}. {title}", *sub]
    return out


def render(text: str, counts: dict, findings: list[dict], todo: str | None, prev, report) -> tuple[str, dict]:
    """Today's journal text with Parity, Briefing and Plan written, and a few numbers for the notification."""
    notes = work_notes()
    sprint, tasks = sprint_block(notes)
    mrs, mr_groups = my_mrs_block(notes)
    reviews, owed = reviews_block(notes)
    briefing = [
        "_Written by work-brief at " + counts["time"] + "; no model involved._", "",
        "**Last session**", *last_session_block(prev, report), "",
        "**Todo**", *todo_block(todo), "",
        "**Open sprint work**", *sprint, "",
        "**My MRs**", *mrs, "",
        "**Reviews I owe**", *reviews, "",
        "**Waiting to be picked** (meeting checklists, drop folders)", *inbox_block(), "",
        "**Unassigned feed** (triage only)", *feed_block(),
    ]
    # Missing headings go at the end of `## Work`, in this order, not after `## Notes`.
    for heading in ("### Parity", "### Briefing", "### Plan"):
        if not re.search(rf"^{heading}[ \t]*$", text, re.M):
            text = text.replace("\n## Done today", f"\n{heading}\n\n## Done today", 1)
    text = set_section(text, "### Parity", "\n".join(parity_block(findings, counts)))
    text = set_section(text, "### Briefing", "\n".join(briefing))
    text = set_section(text, "### Plan", "\n".join(plan_block(mr_groups, owed, tasks, notes, todo)))
    return text, {"owed": len(owed)}


def pull_counts(do_pull: bool) -> dict:
    out = run("work-pull", check=False, with_stderr=True) if do_pull else ""
    counts = {"time": f"{dt.datetime.now():%H:%M}", "sources": {}, "failed": []}
    for m in re.finditer(r"work-pull: (\S+): (\d+) item", out):
        counts["sources"][m.group(1)] = int(m.group(2))
    for src in ["clickup-mine", "gitlab-mine", "gitlab-my-mrs", "gitlab-unassigned"]:
        if src not in counts["sources"]:
            if do_pull:
                counts["failed"].append(src)
            counts["sources"][src] = len(pull(src))
    return counts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="print the diff of the notebook's files; write nothing")
    ap.add_argument("--no-pull", action="store_true", help="use the last pull (implied by --dry-run)")
    ap.add_argument("--force", action="store_true", help="rewrite today's briefing even if it is already written")
    args = ap.parse_args()
    do_pull = not (args.no_pull or args.dry_run)

    log("morning brief")
    if do_pull:
        snapshot(PREV)
    counts = pull_counts(do_pull)
    if do_pull:
        snapshot(MORNING)
    # Only a clean exit counts: a parity that failed or is missing is not an empty parity.
    rc, out = run_status("work-parity")
    findings = [json.loads(ln) for ln in out.splitlines() if ln.startswith("{")] if rc == 0 else None

    path = journal_path() if args.dry_run else ensure_journal()
    text = read_note(path) or f"# {TODAY.isoformat()}\n\n## Work\n\n## Done today\n\n## Notes\n"
    if section_body(text, "### Briefing").strip() and not args.force:
        log("today's briefing is already written; leaving the journal alone (--force rewrites it)")
        if not args.dry_run:
            notify("Work brief", "Pull done; today's briefing was already written.")
        return

    todo_path = NOTEBOOK / "todo.md"
    todo = read_note(todo_path) or None
    prev, report = last_day(), None
    if prev is not None and todo is not None:
        todo, report = sweep(prev, todo)
        write_or_diff(todo_path, todo, args.dry_run)
    text, n = render(text, counts, findings, todo, prev, report)
    write_or_diff(path, text, args.dry_run)
    if args.dry_run:
        return
    notify("Work brief", f"Journal {TODAY} ready: {len(pull('gitlab-my-mrs'))} MR(s), {n['owed']} review(s) owed, "
                         f"{len(findings or [])} parity finding(s).")
    log(f"wrote {path}")


if __name__ == "__main__":
    main()
