"""work-index: keep docs/start-here.md, the notebook's "start here" index, current from the tags.

One line per document and zettel, with its label, under the area its tags put it in (the first rule that matches).
A session reads this one file instead of searching. --dry-run prints the diff instead of writing.
"""

from __future__ import annotations

import argparse
import re

from common import NOTEBOOK, frontmatter, write_or_diff

INDEX = NOTEBOOK / "docs" / "start-here.md"
# (area, tags): the first area with a tag in common wins. Order matters: a review lesson about sandboxes is process,
# a Copilot note about the analyser is frontend.
AREAS = [
    ("Process", {"review/lesson", "process"}),
    ("Venko frontend", {"frontend", "venko/frontend", "copilot"}),
    ("Venko backend", {"backend", "venko/backend", "rust", "wasm", "openspec", "simulation", "venko"}),
    ("Dev tooling", {"sbx", "nix", "zk", "gitlab", "macos", "security", "tooling"}),
]
OTHER = "Other (tagged, but no area matches)"
UNSORTED = "Unsorted (give these a tag)"


def tags_of(fm: dict) -> set[str]:
    return {t.strip().strip('"') for t in fm.get("tags", "").strip("[]").split(",") if t.strip()}


def area_of(tags: set[str]) -> str:
    if not tags:
        return UNSORTED
    return next((name for name, match in AREAS if tags & match), OTHER)


def entries() -> dict[str, dict[str, list[str]]]:
    out: dict[str, dict[str, list[str]]] = {}
    for folder, kind in (("docs", "Documents"), ("notes", "Zettels")):
        for path in sorted((NOTEBOOK / folder).glob("*.md")):
            if path == INDEX:
                continue
            fm = frontmatter(path.read_text())
            tags = tags_of(fm)
            label = fm.get("label") or fm.get("title") or path.stem
            doc_kind = next((t.split("/", 1)[1] for t in tags if t.startswith("doc/")), "")
            line = f"- [[{path.stem}|{label}]]" + (f" ({doc_kind})" if doc_kind else "")
            out.setdefault(area_of(tags - {t for t in tags if t.startswith("doc/")}), {}).setdefault(kind, []).append(
                line)
    return out


def render() -> str:
    found = entries()
    lines = ['---', 'title: "Start here"', 'label: "Start here"', "tags: [doc/reference]", "---", "",
             "# Start here", "",
             "_Kept current by `work-index` from the tags: change a note's tags, not this file._", "",
             "- Open work: `work/` (tag `work/open`); my own tasks: `todo.md`; the days: `journal/`.",
             "- Areas by tag, the first that matches:",
             *(f"  - {name}: {', '.join(sorted(match))}" for name, match in AREAS), ""]
    for name in [a for a, _ in AREAS] + [OTHER, UNSORTED]:
        if name not in found:
            continue
        lines += [f"## {name}", ""]
        for kind in ("Documents", "Zettels"):
            items = sorted(found[name].get(kind, []), key=lambda ln: re.sub(r"^- \[\[[^|]*\|", "", ln).lower())
            if items:
                lines += [f"**{kind}**", "", *items, ""]
    return "\n".join(lines).rstrip("\n") + "\n"


def refresh(dry_run: bool = False) -> None:
    if not dry_run:
        INDEX.parent.mkdir(parents=True, exist_ok=True)
    write_or_diff(INDEX, render(), dry_run)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="print the diff; write nothing")
    refresh(ap.parse_args().dry_run)


if __name__ == "__main__":
    main()
