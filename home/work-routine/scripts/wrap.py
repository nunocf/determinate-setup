"""Evening wrap: a draft of the day's record in the journal, and one checklist per Granola meeting I recorded today.
No model calls: the record is built from the journal's ticks, GitLab events, local commits and the pulls; the
checklists from Granola's own summaries.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

from common import (CACHE, NOTEBOOK, TODAY, ensure_journal, log, nested_checkboxes, notify, pull,
                    ref_label, run, section_body, set_section)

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
    lines = [f"- [ ] Pick from `inbox/{p.name}`:" for p in written]
    return lines + ["  - `cd ~/dev/myzk && nvim inbox/<file>`; then ask a session to write the meeting notes."]


# --- main -------------------------------------------------------------------------------------------------------

def main() -> None:
    log("evening wrap")
    run("work-pull", check=False)
    meetings = granola_checklists()
    path = ensure_journal()
    text = path.read_text()
    if section_body(text, "## Done today").strip():
        log("today's record is already written; only the meeting checklists were refreshed")
        notify("Work wrap", "Record already written; meeting checklists refreshed.")
        return
    work = section_body(text, "## Work")
    ticked = nested_checkboxes(work, ticked=True)
    open_items = list(dict.fromkeys(nested_checkboxes(section_body(text, "### Plan"), ticked=False)))
    record = [
        f"_Draft by work-wrap at {dt.datetime.now():%H:%M}, from ticks, GitLab, commits and Granola; "
        "rewrite freely, or ask a session to turn it into the record._", "",
        "**Ticked today**", *(f"- {t[6:]}" for t in ticked), *([] if ticked else ["- Nothing ticked."]), "",
        "**GitLab**", *gitlab_today(), "",
        "**Commits**", *commits_today(), "",
        "**Closed or handed over**", *gone_since_morning(), "",
        "**Meetings**", *meetings, "",
        "### Open at the end", "",
        "**Mine**", "", *(open_items or ["- Nothing unticked in today's plan."]),
    ]
    text = set_section(text, "## Done today", "\n".join(record))
    path.write_text(text)
    picks = sum(1 for m in meetings if m.startswith("- [ ] Pick"))
    notify("Work wrap", f"Draft record for {TODAY} written; {picks} meeting checklist(s) in inbox.")
    log(f"wrote {path}")


if __name__ == "__main__":
    main()
