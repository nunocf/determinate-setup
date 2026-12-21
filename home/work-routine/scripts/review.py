"""work-review FROM TO: what the notebook says was done in a date range, as one Markdown summary.

Per work note, its dated `## Log` lines in the range; per journal day, its `## Done today` (without Open at the end);
then every MR and ticket linked from those, with the work note it belongs to. Read-only: it prints to stdout, and
writes a document only with --out.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

from common import NOTEBOOK, frontmatter, md_files, write_note, plain, section, section_body, top_blocks

DATED = re.compile(r"^- (\d{4}-\d{2}-\d{2})\b")
URL = re.compile(r"\[([^\]]*)\]\((https://(?:gitlab\.[^/\s)]+/[^\s)]+/-/(?:merge_requests|issues|work_items)/\d+"
                 r"|app\.clickup\.com/t/[^\s)/]+))\)")


def ref_of(url: str) -> str | None:
    m = re.match(r"https://gitlab\.[^/]+/(.+)/-/(merge_requests|issues|work_items)/(\d+)$", url)
    if m:
        return f"gitlab:{m.group(1)}{'!' if m.group(2) == 'merge_requests' else '#'}{m.group(3)}"
    m = re.match(r"https://app\.clickup\.com/t/(.+)$", url)
    return f"clickup:{m.group(1)}" if m else None


def in_range(day: str, start: dt.date, end: dt.date) -> bool:
    return start.isoformat() <= day <= end.isoformat()


def work_logs(start: dt.date, end: dt.date) -> tuple[list[str], dict[str, tuple[str, str]], str]:
    lines, by_ref, text_seen = [], {}, []
    for path in md_files(NOTEBOOK / "work"):
        text = path.read_text()
        fm = frontmatter(text)
        label = fm.get("label") or fm.get("title") or path.stem
        for ref in fm["refs"]:
            by_ref[ref] = (path.stem, label)
        entries = [b for b in top_blocks(section_body(text, "## Log"))
                   if (m := DATED.match(b)) and in_range(m.group(1), start, end)]
        if not entries:
            continue
        status = "done" if "work/done" in fm.get("tags", "") else "open"
        lines += [f"### [[{path.stem}|{label}]] ({status})", "", *entries, ""]
        text_seen += entries
    return lines, by_ref, "\n".join(text_seen)


def days(start: dt.date, end: dt.date) -> tuple[list[str], str]:
    lines, seen = [], []
    for path in md_files(NOTEBOOK / "journal"):
        if not in_range(path.stem, start, end):
            continue
        text = path.read_text()
        span = section(text, "## Done today")
        if not span:
            continue
        body = text[span[0]:span[1]]
        open_span = section(text, "### Open at the end")
        if open_span:
            body = body.replace(text[open_span[0]:open_span[1]], "").replace("### Open at the end", "")
        body = "\n".join(ln for ln in body.strip().splitlines() if not re.match(r"_(Draft|Written) by work-", ln))
        if body.strip():
            lines += [f"### [[{path.stem}|{path.stem}]]", "", plain(body.strip()), ""]
            seen.append(body)
    return lines, "\n".join(seen)


def items(text: str, by_ref: dict[str, tuple[str, str]]) -> list[str]:
    found: dict[str, str] = {}
    for m in URL.finditer(text):
        found.setdefault(m.group(2), m.group(1))
    out = []
    for kind, test in (("MRs", "/merge_requests/"), ("Issues and tickets", "")):
        group = [(u, t) for u, t in found.items() if (test in u if test else "/merge_requests/" not in u)]
        if not group:
            continue
        out += [f"**{kind}**", ""]
        for url, label in sorted(group):
            note = by_ref.get(ref_of(url) or "")
            out.append(f"- [{label}]({url})" + (f", [[{note[0]}|{note[1]}]]" if note else ""))
        out.append("")
    return out or ["- None linked."]


def summary(start: dt.date, end: dt.date) -> str:
    logs, by_ref, log_text = work_logs(start, end)
    day_lines, day_text = days(start, end)
    lines = [f"# Work review {start} to {end}", "",
             "_From the work notes' logs and the journal's Done today; written by work-review._", "",
             "## Work notes", "", *(logs or ["- No log entries in the range.", ""]),
             "## Days", "", *(day_lines or ["- No journal day with a record in the range.", ""]),
             "## MRs and tickets", "", *items(log_text + "\n" + day_text, by_ref)]
    return "\n".join(lines).rstrip("\n") + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("start", type=dt.date.fromisoformat, metavar="FROM")
    ap.add_argument("end", type=dt.date.fromisoformat, metavar="TO")
    ap.add_argument("--out", type=Path, help="also write it as a document at this path (relative to the notebook)")
    args = ap.parse_args()
    if args.end < args.start:
        sys.exit("work-review: TO is before FROM")
    text = summary(args.start, args.end)
    if not args.out:
        sys.stdout.write(text)
        return
    out = args.out if args.out.is_absolute() else NOTEBOOK / args.out
    if out.exists() or out.is_symlink():
        sys.exit(f"work-review: {out} exists; not overwriting it")
    title = f"Work review {args.start} to {args.end}"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_note(out, f'---\ntitle: "{title}"\nlabel: "{title}"\ntags: [doc/reference]\n---\n\n{text}',
               exclusive=True)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
