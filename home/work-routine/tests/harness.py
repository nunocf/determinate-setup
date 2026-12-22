"""Runs the scripts against a copy of the fixture notebook, as launchd would, but on a pinned day."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
SCRIPTS = HERE.parent / "scripts"
FIXTURES = HERE / "fixtures"
CHECKBOX = ("- [ ] ", "- [x] ", "- [X] ")


class NotebookCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.nb = self.tmp / "myzk"
        shutil.copytree(FIXTURES / "notebook", self.nb)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def run_script(self, script: str, today: str, *args: str) -> str:
        env = {**os.environ, "WORK_NOTEBOOK": str(self.nb), "WORK_TODAY": today, "WORK_QUIET": "1",
               "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(self.tmp)}
        res = subprocess.run([sys.executable, str(SCRIPTS / script), *args], env=env, capture_output=True, text=True,
                             check=False)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout

    def read(self, rel: str) -> str:
        return (self.nb / rel).read_text()

    def new_day(self, day: str) -> Path:
        path = self.nb / "journal" / f"{day}.md"
        path.write_text(f"---\ntitle: {day}\ntags: [journal]\n---\n\n# {day}\n\n## Work\n\n## Done today\n\n## Notes\n")
        return path


def checkbox_lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.lstrip().startswith(CHECKBOX)]
