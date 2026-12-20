# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The copies of the solar protocol catalogue in ARMOR-SERVER, ARMOR-STUDIO and ARMOR-NODE-SOLAR are the shared one (src/armor_common/solar_protocols.json)."""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


parity = load("solar_protocols_parity", ROOT / "tools" / "solar_protocols_parity.py")


def sibling_files(root: Path) -> dict[str, Path]:
    return {repository: root / repository / relative for (repository, relative), _ in parity.CHECKS}


def lay_out(base: Path) -> dict[str, Path]:
    """Copy the three real copies that sit next to this repository into `base`, or fail the test when they are not there and the CI says they must be."""
    files = {}
    for repository, path in sibling_files(parity.ROOT).items():
        target = base / repository / path.relative_to(parity.ROOT / repository)
        target.parent.mkdir(parents=True)
        target.write_bytes(path.read_bytes())
        files[repository] = target
    return files


def without_entry(text: str, needle: str) -> str:
    """The text without the line (or, for a multi-line block, the block) that holds the id of one protocol."""
    lines = text.replace("\r\n", "\n").split("\n")
    index = next(i for i, line in enumerate(lines) if needle in line)
    if lines[index].lstrip().startswith(("{", '"id"')) and lines[index].rstrip().endswith(("}", "},", "}}", "}},")):
        del lines[index]
    else:  # the JSON of the server: a block that starts one line above the id and ends at its closing brace
        start = index - 1
        end = next(i for i in range(index, len(lines)) if lines[i] in ("  },", "  }"))
        del lines[start : end + 1]
    return "\n".join(lines)


class SolarProtocolsParity(unittest.TestCase):
    def test_the_copies_next_to_this_repository_are_the_shared_catalogue(self):
        # The build of this repository fetches the field nodes only (as test_contract_declared does); the workflow "Solar protocol copies" fetches the server and the studio too and
        # sets ARMOR_REQUIRE_CONSUMERS, which makes all three required.
        required: bool | frozenset[str] = frozenset()
        if os.environ.get("ARMOR_REQUIRE_CONSUMERS") == "1":
            required = True
        elif os.environ.get("ARMOR_REQUIRE_SIBLINGS") == "1":
            required = frozenset({"ARMOR-NODE-SOLAR"})
        problems, notes = parity.drift(required=required)
        self.assertEqual(problems, [])
        for note in notes:
            print(f"skipped: {note}", file=sys.stderr)

    def test_the_catalogue_has_the_entries_the_tests_below_rely_on(self):
        self.assertIn("growatt-bms", parity.original())
        self.assertGreaterEqual(len(parity.original()), 30)

    def test_a_copy_that_lacks_an_entry_is_reported_by_name(self):
        base_real = parity.ROOT
        if not all(path.is_file() for path in sibling_files(base_real).values()):
            self.skipTest("the three consumer repositories are not next to this repository")
        with tempfile.TemporaryDirectory() as tmp:
            files = lay_out(Path(tmp))
            self.assertEqual(parity.drift(Path(tmp), required=True), ([], []))
            for repository, needle in (("ARMOR-SERVER", '"id": "growatt-bms"'), ("ARMOR-STUDIO", 'id: "growatt-bms"'), ("ARMOR-NODE-SOLAR", '{"growatt-bms"')):
                with self.subTest(repository=repository):
                    path = files[repository]
                    original = path.read_bytes()
                    path.write_text(without_entry(original.decode("utf-8"), needle), encoding="utf-8", newline="")
                    problems, _ = parity.drift(Path(tmp), required=True)
                    path.write_bytes(original)
                    self.assertTrue(any(repository in p and "lacks the protocol 'growatt-bms'" in p for p in problems), problems)

    def test_a_copy_with_a_different_value_or_an_extra_entry_is_reported(self):
        if not all(path.is_file() for path in sibling_files(parity.ROOT).values()):
            self.skipTest("the three consumer repositories are not next to this repository")
        with tempfile.TemporaryDirectory() as tmp:
            files = lay_out(Path(tmp))
            node = files["ARMOR-NODE-SOLAR"]
            text = node.read_text(encoding="utf-8")
            node.write_text(text.replace('{"growatt-bms", "pylontech", "growatt-bms", 9600,', '{"growatt-bms", "pylontech", "growatt-bms", 19200,'), encoding="utf-8")
            problems, _ = parity.drift(Path(tmp), required=True)
            self.assertTrue(any("ARMOR-NODE-SOLAR" in p and "growatt-bms" in p and "19200" in p for p in problems), problems)
            node.write_text(text.replace('{"jbd", "jbd", "", 9600, "battery"},', '{"jbd", "jbd", "", 9600, "battery"},\n    {"invented", "jbd", "", 9600, "battery"},'), encoding="utf-8")
            problems, _ = parity.drift(Path(tmp), required=True)
            self.assertTrue(any("has the protocol 'invented'" in p for p in problems), problems)
            node.write_text(text, encoding="utf-8")
            studio = files["ARMOR-STUDIO"]
            studio.write_text(studio.read_text(encoding="utf-8").replace('id: "pi30", port_kind: "voltronic", dialect: "pi30", baud: 2400', 'id: "pi30", port_kind: "voltronic", dialect: "pi30", baud: 9600', 1), encoding="utf-8")
            problems, _ = parity.drift(Path(tmp), required=True)
            self.assertTrue(any("ARMOR-STUDIO" in p and "pi30" in p for p in problems), problems)

    def test_a_missing_repository_is_a_note_unless_siblings_are_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            problems, notes = parity.drift(Path(tmp), required=False)
            self.assertEqual((problems, len(notes)), ([], 3))
            problems, notes = parity.drift(Path(tmp), required=True)
            self.assertEqual((len(problems), notes), (3, []))
            self.assertTrue(all("ARMOR_REQUIRE_SIBLINGS" in p for p in problems))
            problems, notes = parity.drift(Path(tmp), required=frozenset({"ARMOR-NODE-SOLAR"}))
            self.assertEqual((len(problems), len(notes)), (1, 2))

    def test_an_unreadable_copy_fails_instead_of_passing_with_nothing_compared(self):
        wanted = parity.original()
        self.assertTrue(parity.check_node(wanted, "nothing here"))
        self.assertTrue(parity.check_studio(wanted, "export const SOLAR_PROTOCOLS: readonly SolarProtocol[] = [\n];"))
        self.assertTrue(parity.check_server(wanted, "export const SOLAR_PROTOCOLS = {nope"))


if __name__ == "__main__":
    unittest.main()
