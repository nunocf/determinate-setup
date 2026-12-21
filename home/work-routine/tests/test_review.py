"""4. work-review: the work notes' dated log lines, the days' records and the MRs and tickets in a range."""

from __future__ import annotations

import unittest

from harness import NotebookCase, checkbox_lines


def tree(root) -> dict:
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


class Review(NotebookCase):
    def test_range(self) -> None:
        before = tree(self.nb)
        out = self.run_script("review.py", "2026-12-21", "2026-12-18", "2026-12-21")
        self.assertEqual(tree(self.nb), before, "read-only")
        self.assertIn("### [[tools-36|tools !36 notebook setup]] (open)", out)
        self.assertIn("- 2026-12-18: tracked.", out)
        self.assertIn("- 2026-12-21, decided by me: type definitions go in the manifest.", out)
        self.assertNotIn("2026-12-17: opened", out)
        self.assertNotIn("2026-12-22: reviewed", out)
        self.assertIn("### [[2026-12-21|2026-12-21]]", out)
        self.assertIn("- TICKET-810 reading done", out)
        self.assertNotIn("Open at the end", out)
        self.assertNotIn("Draft by work-wrap", out)
        self.assertIn("- [app !921](https://gitlab.example/group/app/-/merge_requests/921), [[ticket-810|TICKET-810 types]]",
                      out)
        self.assertEqual(checkbox_lines(out), [])

    def test_empty_range(self) -> None:
        out = self.run_script("review.py", "2026-12-21", "2025-01-01", "2025-01-31")
        self.assertIn("- No log entries in the range.", out)
        self.assertIn("- None linked.", out)

    def test_out_writes_a_document_once(self) -> None:
        self.run_script("review.py", "2026-12-21", "2026-12-18", "2026-12-21", "--out", "docs/review-2026-12.md")
        doc = self.read("docs/review-2026-12.md")
        self.assertTrue(doc.startswith('---\ntitle: "Work review 2026-12-18 to 2026-12-21"\n'))
        self.assertIn("tags: [doc/reference]", doc)
        self.assertIn("\n# Work review 2026-12-18 to 2026-12-21\n", doc)


if __name__ == "__main__":
    unittest.main()
