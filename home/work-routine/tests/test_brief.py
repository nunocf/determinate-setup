"""1. One checkbox per item: the brief and the plan refer to items, they never hold a checkbox."""

from __future__ import annotations

import re
import unittest

from harness import NotebookCase, checkbox_lines


def section(text: str, heading: str) -> str:
    level = heading.count("#")
    m = re.search(rf"^{re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


class BriefWritesNoCheckboxes(NotebookCase):
    def test_parity_briefing_and_plan_hold_no_checkbox(self) -> None:
        self.new_day("2026-12-22")
        self.run_script("brief.py", "2026-12-22", "--no-pull")
        text = self.read("journal/2026-12-22.md")
        for heading in ("### Parity", "### Briefing", "### Plan"):
            body = section(text, heading)
            self.assertTrue(body.strip(), f"{heading} is empty")
            self.assertEqual(checkbox_lines(body), [], heading)

    def test_actions_are_plain_next_bullets(self) -> None:
        self.new_day("2026-12-22")
        self.run_script("brief.py", "2026-12-22", "--no-pull")
        text = self.read("journal/2026-12-22.md")
        self.assertIn("  - Next: Request a reviewer or nudge.", text)
        self.assertIn("   - Next: Get a reviewer for app !921.", text)
        self.assertIn("_Tick these in `todo.md`._", text)

    def test_dry_run_writes_nothing(self) -> None:
        path = self.new_day("2026-12-22")
        before = path.read_text()
        out = self.run_script("brief.py", "2026-12-22", "--dry-run")
        self.assertEqual(path.read_text(), before)
        self.assertIn("+### Briefing", out)


if __name__ == "__main__":
    unittest.main()
