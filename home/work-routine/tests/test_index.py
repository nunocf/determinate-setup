"""5. work-index: docs/start-here.md lists the documents and zettels per area, from their tags."""

from __future__ import annotations

import unittest

from harness import NotebookCase


def note(title: str, label: str, tags: str) -> str:
    return f'---\ntitle: "{title}"\nlabel: "{label}"\ntags: [{tags}]\n---\n\n# {title}\n'


class Index(NotebookCase):
    def setUp(self) -> None:
        super().setUp()
        (self.nb / "notes").mkdir()
        (self.nb / "docs").mkdir()
        for stem, label, tags in (("rust-own", "Rust ownership", "rust"),
                                  ("vcl-model", "VCL model", "venko, copilot"),
                                  ("guard-errors", "Guards and errors", "review/lesson, security"),
                                  ("sbx-cache", "sbx cache", "sbx, nix"),
                                  ("compile-dropped", "Compile service dropped", "venko, decision"),
                                  ("untagged", "", "")):
            (self.nb / "notes" / f"{stem}.md").write_text(note(stem.replace("-", " "), label, tags))
        (self.nb / "docs" / "overview.md").write_text(note("Overview", "Overview", "doc/reference, venko"))

    def index(self) -> str:
        self.run_script("index.py", "2026-12-21")
        return self.read("docs/start-here.md")

    def area(self, text: str, name: str) -> str:
        return text.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]

    def test_areas_from_tags(self) -> None:
        text = self.index()
        self.assertTrue(text.startswith('---\ntitle: "Start here"\nlabel: "Start here"\ntags: [doc/reference]\n'))
        self.assertIn("- [[rust-own|Rust ownership]]", self.area(text, "Venko backend"))
        self.assertIn("- [[compile-dropped|Compile service dropped]]", self.area(text, "Venko backend"))
        self.assertIn("- [[overview|Overview]] (reference)", self.area(text, "Venko backend"))
        self.assertIn("- [[vcl-model|VCL model]]", self.area(text, "Venko frontend"))
        self.assertIn("- [[guard-errors|Guards and errors]]", self.area(text, "Process"))
        self.assertIn("- [[sbx-cache|sbx cache]]", self.area(text, "Dev tooling"))
        self.assertIn("- [[untagged|untagged]]", self.area(text, "Unsorted (give these a tag)"))

    def test_one_line_each_and_not_itself(self) -> None:
        text = self.index()
        links = [ln for ln in text.splitlines() if ln.startswith("- [[")]
        self.assertEqual(len(links), 7)
        self.assertNotIn("start-here", text.split("---", 2)[2])

    def test_stable_and_dry_run(self) -> None:
        once = self.index()
        self.assertEqual(self.run_script("index.py", "2026-12-21", "--dry-run"), "")
        self.assertEqual(self.index(), once)


if __name__ == "__main__":
    unittest.main()
