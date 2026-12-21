"""Evening wrap: a draft of the day's record in the journal, and one checklist per Granola meeting I recorded today.
No model calls: the record is built from the journal's ticks, GitLab events, local commits and the pulls; the
checklists from Granola's own summaries.

It reconciles every time it runs, also on a record a session already wrote: every item done today appears once under
"Ticked today"; `### Open at the end` holds every still-open item once, grouped Mine / Running in a session / Waiting
on others; checkboxes anywhere else in the day become plain bullets (`- Done: ...` when ticked).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

from common import (CACHE, CHECKBOX, GROUPS, NOTEBOOK, TODAY, WIKILINK, done_marks, ensure_journal, is_unticked,
                    item_text, journal_path, log, notify, open_groups, pull, ref_label, run, same, section,
                    one_line, section_body, set_section, top_blocks, words, write_or_diff)

MY_EMAIL = os.environ.get("WORK_EMAIL", "")
GRANOLA = "https://public-api.granola.ai/v1"
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")


# --- GitLab -------------------------------------------------------------------------------------------------------

def glab_json(path: str):
    out = run("glab", "api", path, check=False)
    if not out.strip():
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return None


def gitlab_today() -> list[str]:
    """MRs I authored or review that changed today. The events API would show comments on other MRs too, but the
    token's scope does not reach it (403)."""
    since = dt.datetime.combine(TODAY, dt.time()).astimezone().isoformat()
    seen: dict[str, dict] = {}
    for who in ("author_username", "reviewer_username", "assignee_username"):
        mrs = glab_json(f"merge_requests?scope=all&{who}=nunocf&updated_after={since}&per_page=100")
        if not isinstance(mrs, list):
            return ["- GitLab could not be read."]
        for m in mrs:
            seen.setdefault(m["web_url"], m)
    if not seen:
        return ["- No MR of mine changed today."]
    lines = []
    for url, m in sorted(seen.items(), key=lambda kv: kv[1]["updated_at"]):
        name = m["references"]["full"].rsplit("/", 1)[-1]
        lines.append(f"- **[{name}]({url})**, {m['title']}")
        lines.append(f"  - {m['state']}" + (f", merged {m['merged_at'][11:16]}" if m.get("merged_at") else "") + ".")
    return lines


# --- local commits ----------------------------------------------------------------------------------------------

def repos() -> list[Path]:
    roots = [Path.home() / "dev", Path.home() / "src"]
    found = [Path.home() / ".config" / "nix"]
    for root in roots:
        if root.exists():
            found += [g.parent for g in root.glob("*/.git")] + [g.parent for g in root.glob("*/*/.git")]
    return sorted({p for p in found if (p / ".git").exists()})


def commits_today() -> list[str]:
    lines = []
    for repo in repos():
        def git(*a: str) -> str:
            return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=False).stdout

        email = git("config", "user.email").strip()
        if not email:
            continue
        log_out = git("log", "--all", "--no-merges", f"--since={TODAY.isoformat()} 00:00",
                      f"--author={email}", "--format=%h %s")
        subjects = list(dict.fromkeys(log_out.splitlines()))
        if not subjects:
            continue
        lines.append(f"- **{repo.name}**: {len(subjects)} commit(s)")
        lines += [f"  - `{s.split(' ', 1)[0]}` {s.split(' ', 1)[1] if ' ' in s else ''}" for s in subjects[:6]]
        if len(subjects) > 6:
            lines.append(f"  - and {len(subjects) - 6} more.")
    return lines or ["- No commits of mine today."]


# --- what left the pulls since the morning ----------------------------------------------------------------------

def gone_since_morning() -> list[str]:
    lines = []
    for src in ["gitlab-my-mrs", "gitlab-mine", "clickup-mine"]:
        now = {i["id"] for i in pull(src)}
        for i in pull(src, CACHE / "morning"):
            if i["id"] not in now:
                lines.append(f"- [{ref_label(i)}]({i['url']}), {i['title']}: no longer open and mine.")
    return list(dict.fromkeys(lines)) or ["- Nothing closed or handed over since the morning."]


# --- Granola ----------------------------------------------------------------------------------------------------

def granola_key() -> str | None:
    res = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", "granola-api", "-w"],
                         capture_output=True, text=True, check=False)
    return res.stdout.strip() or None


def granola_get(key: str, path: str) -> dict:
    req = urllib.request.Request(f"{GRANOLA}{path}", headers={"Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50] or "meeting"


def checklist(note: dict) -> str:
    """The summary's bullets as numbered checkboxes under its own headings. Emails are removed; attendees are not
    copied. Grouping into decisions, actions, facts and questions is left to the picking."""
    out, n = [], 0
    for raw in (note.get("summary_markdown") or note.get("summary_text") or "").splitlines():
        line = EMAIL_RE.sub("[email removed]", raw.rstrip())
        if not line.strip():
            continue
        head = re.match(r"#+\s*(.+)", line)
        bullet = re.match(r"(\s*)[-*]\s+(.+)", line)
        if head:
            out += ["", f"**{head.group(1).strip()}**", ""]
        elif bullet:
            n += 1
            out.append(f"{bullet.group(1)}- [ ] {n}. {bullet.group(2)}")
        else:
            n += 1
            out.append(f"- [ ] {n}. {line.strip()}")
    return "\n".join(out).strip("\n")


def granola_checklists() -> list[str]:
    key = granola_key()
    if not key:
        return ["- Granola: no API key in the keychain (service `granola-api`); skipped."]
    inbox = NOTEBOOK / "inbox"
    inbox.mkdir(exist_ok=True)
    seen = "\n".join(p.read_text() for d in (inbox, NOTEBOOK / "meetings") if d.exists() for p in d.glob("*.md"))
    written, cursor = [], None
    try:
        while True:
            q = f"/notes?created_after={TODAY.isoformat()}&page_size=30" + (f"&cursor={cursor}" if cursor else "")
            page = granola_get(key, q)
            for item in page.get("notes", []):
                # Only meetings I recorded: notes shared with me are not mine to capture.
                if MY_EMAIL and (item.get("owner") or {}).get("email", "").lower() != MY_EMAIL.lower():
                    continue
                if item["id"] in seen:
                    continue
                note = granola_get(key, f"/notes/{item['id']}")
                title = note.get("title") or "Meeting"
                path = inbox / f"{TODAY.isoformat()}-{slugify(title)}.md"
                path.write_text(
                    f"# {title}\n\nSource: Granola `{note['id']}`, {note.get('created_at', '')[:16]}, "
                    f"<{note.get('web_url', '')}>\n\nTick what to keep. Names of customer staff go in as role and "
                    f"organisation.\n\n{checklist(note)}\n")
                written.append(path)
            if not page.get("hasMore"):
                break
            cursor = page.get("cursor")
    except OSError as err:  # urllib's errors
        return [f"- Granola: could not read the API ({err}); skipped."]
    if not written:
        return ["- No new Granola meetings of mine today."]
    lines = [f"- Pick from `inbox/{p.name}`:" for p in written]
    return lines + ["  - `cd ~/dev/myzk && nvim inbox/<file>`; then ask a session to write the meeting notes."]


# --- reconciling -------------------------------------------------------------------------------------------------

OPEN_INTRO = "_Each open item once. Tick it here or in `todo.md`; the next brief carries what is left._"


def short(text: str) -> str:
    """An item's text for a line of its own: without its source link when that would make the line long."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 110:
        text = re.sub(r"\s+", " ", re.sub(r"\(\s*\)", "", WIKILINK.sub("", text))).strip()
    return text


def recorded(item: str, lines: list[str]) -> bool:
    """Whether a record line already says this item is done: same item, or a rewording that keeps most words."""
    for line in lines:
        if same(item, line):
            return True
        a, b = words(item), words(line)
        if len(a & b) >= 3 and len(a & b) / min(len(a), len(b)) >= 0.5:
            return True
    return False


def todo_blocks(todo: str, *headings: str) -> list[str]:
    return [b for h in headings for b in top_blocks(section_body(todo, h))]


def unique(items: list[tuple[str, str]], done: list[str]) -> dict[str, list[str]]:
    """(group, block) pairs, the first copy of each item kept, items done today dropped."""
    out: dict[str, list[str]] = {g: [] for g in GROUPS}
    kept: list[str] = []
    for group, block in items:
        t = item_text(block)
        if not t or any(same(t, d) for d in done) or any(same(t, k) for k in kept):
            continue
        kept.append(t)
        out[group].append(block)
    return out


def as_open(block: str, group: str) -> str:
    """Mine as a checkbox, the others as a plain bullet. A block already in that form stays as it is (its wrapped
    lines too); another becomes one line, keeping the sub-bullets that are not checkboxes."""
    if (group == "Mine") == block.startswith("- [ ] ") and not CHECKBOX.search("\n".join(block.splitlines()[1:])):
        return block
    first = f"- [ ] {short(item_text(block))}" if group == "Mine" else f"- {short(item_text(block))}"
    rest = [ln for ln in block.splitlines()[1:] if ln.lstrip().startswith("- ") and not CHECKBOX.match(ln)]
    return "\n".join([first, *rest])


def ticked_block(text: str) -> tuple[int, int] | None:
    """Span of the bullets under **Ticked today** in `## Done today`."""
    span = section(text, "## Done today")
    if not span:
        return None
    m = re.compile(r"^\*\*Ticked today\*\*[^\n]*\n\n?((?:(?:- |  ).*\n)*)", re.M).search(text, span[0], span[1])
    return (m.start(1), m.end(1)) if m else None


def reconcile(text: str, todo: str | None) -> str:
    todo = todo or ""
    open_span = section(text, "### Open at the end")
    outside = text[: open_span[0]] + text[open_span[1]:] if open_span else text

    # Done: ticked or `- Done: ` anywhere in the day, and ticked in todo.md. New for the record: the ticks only; a
    # `- Done: ` bullet is a tick an earlier run recorded, or a mark the record already covers.
    todo_ticks = [item_text(b) for b in todo_blocks(todo, "## Now", "## Next", "## Waiting")
                  if re.match(r"- \[[xX]\] ", b)]
    ticks = list(dict.fromkeys(done_marks(text, ticks_only=True) + todo_ticks))
    done = list(dict.fromkeys(done_marks(text) + todo_ticks))
    groups = open_groups(text)
    candidates = (
        [("Running in a session", b) for b in groups["Running in a session"]]
        + [("Waiting on others", b) for b in groups["Waiting on others"]]
        + [("Mine", b) for b in groups["Mine"] if not re.match(r"- \[[xX]\] ", b)]
        + [("Waiting on others", b) for b in todo_blocks(todo, "## Waiting") if is_unticked(b)]
        + [("Mine", b) for b in todo_blocks(todo, "## Now", "## Next") if is_unticked(b)]
        # A checkbox left open anywhere else in the day is an open item too.
        + [("Mine", ln.strip()) for ln in outside.splitlines() if re.match(r"\s*- \[ \] ", ln)]
        + [("Mine", f"- [ ] Pick from `inbox/{p.name}`, then ask a session to write the meeting note.")
           for p in sorted((NOTEBOOK / "inbox").glob("*.md")) if (NOTEBOOK / "inbox").exists()]
    )
    still_open = unique(candidates, done)

    # Ticked today: what a record line does not say yet.
    span = ticked_block(text)
    existing = text[span[0]:span[1]].splitlines() if span else []
    new = []
    for d in ticks:
        if not recorded(d, existing + new):
            new.append(f"- {one_line(d)}")
    if span:
        body = "".join(ln + "\n" for ln in [*existing, *new] if ln != "- Nothing ticked.") or "- Nothing ticked.\n"
        text = text[: span[0]] + body + text[span[1]:]
    else:
        block = "**Ticked today**\n\n" + ("\n".join(new) or "- Nothing ticked.") + "\n\n"
        d_span = section(text, "## Done today")
        body = text[d_span[0]:d_span[1]] if d_span else ""
        intro = re.match(r"\s*(_[^\n]*_\n\n?)?", body)
        at = d_span[0] + intro.end() if d_span else len(text)
        text = text[:at] + ("\n" if not intro.group(0).strip() else "") + block + text[at:]

    # One checkbox per item: outside Open at the end, checkboxes become plain bullets.
    open_span = section(text, "### Open at the end")
    head, tail = (text[: open_span[0]], text[open_span[1]:]) if open_span else (text, "")
    plain = lambda part: re.sub(r"^(\s*)- \[[xX]\] ", r"\1- Done: ", CHECKBOX.sub(  # noqa: E731
        lambda m: m.group(0) if m.group(2) in "xX" else f"{m.group(1)}- ", part), flags=re.M)
    text = plain(head) + (text[open_span[0]:open_span[1]] if open_span else "") + plain(tail)

    lines = [OPEN_INTRO, ""]
    for g in GROUPS:
        lines += [f"**{g}**", "", *([as_open(b, g) for b in still_open[g]] or ["- Nothing."]), ""]
    if "### Open at the end" not in text:
        span = section(text, "## Done today")
        at = span[1] if span else len(text)
        text = text[:at].rstrip("\n") + "\n\n### Open at the end\n\n" + text[at:]
    return set_section(text, "### Open at the end", "\n".join(lines))


# --- main -------------------------------------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="print the journal's diff; no pull, no Granola, write nothing")
    args = ap.parse_args()

    log("evening wrap")
    if not args.dry_run:
        run("work-pull", check=False)
    meetings = granola_checklists() if not args.dry_run else ["- (dry run: Granola not read)"]
    path = journal_path() if args.dry_run else ensure_journal()
    text = path.read_text()
    if not section_body(text, "## Done today").strip():
        record = [
            f"_Draft by work-wrap at {dt.datetime.now():%H:%M} from ticks, GitLab, commits and Granola; "
            "rewrite freely._", "",
            "**GitLab**", *gitlab_today(), "",
            "**Commits**", *commits_today(), "",
            "**Closed or handed over**", *gone_since_morning(), "",
            "**Meetings**", *meetings, "",
            "### Open at the end", "",
        ]
        text = set_section(text, "## Done today", "\n".join(record))
    else:
        log("today's record is already written; reconciling Ticked today and Open at the end only")
    todo_path = NOTEBOOK / "todo.md"
    text = reconcile(text, todo_path.read_text() if todo_path.exists() else None)
    write_or_diff(path, text, args.dry_run)
    if args.dry_run:
        return
    import index  # docs/start-here.md follows the day's new notes
    index.refresh()
    picks = sum(1 for m in meetings if m.startswith("- Pick"))
    notify("Work wrap", f"Record for {TODAY} reconciled; {picks} new meeting checklist(s) in inbox.")
    log(f"wrote {path}")


if __name__ == "__main__":
    main()
