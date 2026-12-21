"""2. The sweep carries over only unticked items of the last day's Open at the end; an item ticked anywhere that day is
done."""

from __future__ import annotations

import unittest

from harness import NotebookCase


class Sweep(NotebookCase):
    def brief(self) -> str:
        self.new_day("2026-12-22")
        self.run_script("brief.py", "2026-12-22", "--no-pull")
        return self.read("todo.md")

    def test_items_ticked_in_any_copy_leave_todo(self) -> None:
        todo = self.brief()
        # Ticked in the Todo copy, the Plan copy, the Last session copy (abbreviated), the Last session copy.
        for gone in ("Get familiar with the existing services", "Work through the language book",
                     "Sync with Alex", "Look at the failed sandbox login"):
            self.assertNotIn(gone, todo)

    def test_only_open_at_the_end_is_carried(self) -> None:
        todo = self.brief()
        self.assertIn("- [ ] Review the TICKET-810 draft", todo)
        # Unticked in Notes only: not carried by the sweep (the wrap moves it into Open at the end).
        self.assertNotIn("Schedule the infra onboarding", todo)
        # Ticked in Open at the end and unticked in Notes: done.
        self.assertNotIn("notebook rule per-user", todo)
        # Running in a session is reported, not carried.
        self.assertNotIn("scaffolds the TICKET-810 change", todo)

    def test_waiting_on_others_goes_under_waiting(self) -> None:
        todo = self.brief()
        waiting = todo.split("## Waiting", 1)[1].split("## Parked", 1)[0]
        self.assertIn("- [ ] Alex: tickets for the persistence refactor. ([[2026-12-21|2026-12-21]])", waiting)

    def test_a_tick_in_todo_stays_until_a_day_records_it(self) -> None:
        todo = self.brief()
        self.assertIn("- [x] Run `nix-switch`", todo)
        self.assertEqual(todo.count("nix-switch"), 1)

    def add_pick(self) -> None:
        day = self.nb / "journal" / "2026-12-21.md"
        day.write_text(day.read_text().replace(
            "**Running in a session**", "- [ ] Pick from `inbox/2026-12-21-weekly-sync.md`.\n\n**Running in a session**"))

    def test_an_unpicked_inbox_file_is_carried(self) -> None:
        self.add_pick()
        self.assertIn("- [ ] Pick from `inbox/2026-12-21-weekly-sync.md`.", self.brief())

    def test_a_picked_inbox_file_is_not_carried(self) -> None:
        self.add_pick()
        (self.nb / "inbox" / "2026-12-21-weekly-sync.md").unlink()
        self.assertNotIn("Pick from", self.brief())

    def test_sweep_is_idempotent(self) -> None:
        once = self.brief()
        self.run_script("brief.py", "2026-12-22", "--no-pull", "--force")
        self.assertEqual(self.read("todo.md"), once)

    def test_each_item_once(self) -> None:
        todo = self.brief()
        items = [ln for ln in todo.splitlines() if ln.startswith("- [")]
        self.assertEqual(len(items), len(set(items)))


if __name__ == "__main__":
    unittest.main()


class CarryFormat(NotebookCase):
    def test_a_wrapped_item_keeps_its_lines_and_gets_the_day_on_its_own_line(self) -> None:
        day = self.nb / "journal" / "2026-12-21.md"
        day.write_text(day.read_text().replace(
            "**Running in a session**",
            "- [ ] Edit the description of the draft: one stale line about the compile service; the files are\n"
            "      updated already. On my word.\n\n**Running in a session**"))
        self.new_day("2026-12-22")
        self.run_script("brief.py", "2026-12-22", "--no-pull")
        self.assertIn("- [ ] Edit the description of the draft: one stale line about the compile service; the files are\n"
                      "  updated already. On my word.\n  ([[2026-12-21|2026-12-21]])\n", self.read("todo.md"))
        for line in self.read("journal/2026-12-22.md").splitlines():
            self.assertLessEqual(len(line), 120, line)
