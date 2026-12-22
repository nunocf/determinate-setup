"""3. The wrap reconciles: each item done today once under Ticked today, each open item once in Open at the end, no
item in two places."""

from __future__ import annotations

import re
import unittest

from harness import FIXTURES, NotebookCase, checkbox_lines

GROUPS = ("**Mine**", "**Running in a session**", "**Waiting on others**")


def open_at_end(text: str) -> str:
    return text.split("### Open at the end", 1)[1].split("\n## ", 1)[0]


class Wrap(NotebookCase):
    def wrap(self) -> str:
        self.run_script("wrap.py", "2026-12-21")
        return self.read("journal/2026-12-21.md")

    def test_before_and_after(self) -> None:
        self.assertEqual(self.read("journal/2026-12-21.md"), (FIXTURES / "2026-12-21.before.md").read_text())
        self.assertEqual(self.wrap(), (FIXTURES / "2026-12-21.after.md").read_text())

    def test_checkboxes_only_in_open_at_the_end(self) -> None:
        text = self.wrap()
        rest = text.replace(open_at_end(text), "")
        self.assertEqual(checkbox_lines(rest), [])

    def test_each_open_item_once_and_not_done(self) -> None:
        text = self.wrap()
        body = open_at_end(text)
        for g in GROUPS:
            self.assertIn(g, body)
        items = [ln for ln in body.splitlines() if ln.startswith("- ")]
        self.assertEqual(len(items), len(set(items)))
        self.assertEqual([ln for ln in items if ln.startswith("- [x]")], [])
        for done in ("Get familiar", "Sync with Alex", "language book", "sandbox login", "nix-switch` now",
                     "notebook rule"):
            self.assertNotIn(done, body)
        # Open only in Notes before the wrap: now in Open at the end, once.
        self.assertIn("- [ ] Schedule the infra onboarding session with Robin.", body)

    def test_each_done_item_once_under_ticked_today(self) -> None:
        text = self.wrap()
        ticked = text.split("**Ticked today**", 1)[1].split("\n**", 1)[0]
        for done, n in (("Sync with Alex", 1), ("language book", 1), ("nix-switch", 1), ("notebook rule", 1),
                        ("Pull the app's main branch", 1)):
            self.assertEqual(ticked.count(done), n, done)

    def test_idempotent(self) -> None:
        once = self.wrap()
        self.assertEqual(self.wrap(), once)

    def test_a_fresh_day_gets_the_whole_draft(self) -> None:
        path = self.new_day("2026-12-22")
        path.write_text(path.read_text().replace("## Notes\n", "## Notes\n\n- [ ] Call Robin back.\n"))
        self.run_script("wrap.py", "2026-12-22")
        text = path.read_text()
        self.assertTrue(re.search(r"_Draft by work-wrap at \d\d:\d\d", text))
        self.assertIn("**Ticked today**\n\n- Run `nix-switch` now that the config PR is merged.", text)
        self.assertIn("- [ ] Call Robin back.", open_at_end(text))
        self.assertIn("- Call Robin back.", text.split("## Notes", 1)[1])


if __name__ == "__main__":
    unittest.main()
