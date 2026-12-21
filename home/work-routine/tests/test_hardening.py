"""The scripts run on the host over folders a jailed session can write: no link is followed, a failure is never
read as an all-clear."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest

from harness import SCRIPTS, NotebookCase


class Hardening(NotebookCase):
    def test_a_missing_parity_is_not_an_empty_parity(self) -> None:
        self.new_day("2026-12-22")
        self.run_script("brief.py", "2026-12-22", "--no-pull")
        text = self.read("journal/2026-12-22.md")
        self.assertIn("- **work-parity did not run**: parity unknown today.", text)
        self.assertNotIn("Parity is empty", text)

    def test_a_symlinked_journal_is_neither_read_nor_written(self) -> None:
        target = self.tmp / "host-file"
        target.write_text("host\n")
        os.symlink(target, self.nb / "journal" / "2026-12-22.md")
        env = {**os.environ, "WORK_NOTEBOOK": str(self.nb), "WORK_TODAY": "2026-12-22", "WORK_QUIET": "1",
               "HOME": str(self.tmp)}
        res = subprocess.run([sys.executable, str(SCRIPTS / "wrap.py")], env=env, capture_output=True, text=True,
                             check=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("symlink", res.stderr)
        self.assertEqual(target.read_text(), "host\n")

    def test_links_in_notebook_folders_are_skipped(self) -> None:
        secret = self.tmp / "secret.md"
        secret.write_text('---\ntitle: "secret"\nlabel: "host secret"\ntags: [venko]\n---\n')
        (self.nb / "notes").mkdir()
        os.symlink(secret, self.nb / "notes" / "planted.md")
        os.symlink(secret, self.nb / "inbox" / "planted.md")
        self.run_script("index.py", "2026-12-21")
        self.assertNotIn("host secret", self.read("docs/start-here.md"))
        self.run_script("wrap.py", "2026-12-21")
        self.assertNotIn("planted.md", self.read("journal/2026-12-21.md"))

    def test_review_out_never_overwrites(self) -> None:
        (self.nb / "docs").mkdir()
        (self.nb / "docs" / "r.md").write_text("mine\n")
        env = {**os.environ, "WORK_NOTEBOOK": str(self.nb), "HOME": str(self.tmp)}
        res = subprocess.run([sys.executable, str(SCRIPTS / "review.py"), "2026-12-01", "2026-12-31", "--out",
                              "docs/r.md"], env=env, capture_output=True, text=True, check=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(self.read("docs/r.md"), "mine\n")


if __name__ == "__main__":
    unittest.main()
