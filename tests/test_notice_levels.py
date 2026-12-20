# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The table of notice levels: every alarm code has a level from 1 to 10 and the defaults keep a normal open port quiet and an intruder or smoke loud."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "src" / "armor_common"


class NoticeLevels(unittest.TestCase):
    def setUp(self):
        self.table = json.loads((ROOT / "notice_levels.json").read_text(encoding="utf-8"))
        self.codes = json.loads((ROOT / "alarm_codes.json").read_text(encoding="utf-8"))["codes"]

    def test_every_alarm_code_has_a_level_and_nothing_else_does(self):
        self.assertEqual(sorted(self.table["codes"]), sorted(self.codes))

    def test_every_level_is_from_one_to_ten(self):
        for group in ("codes", "messages", "high_severity_levels"):
            for name, level in self.table[group].items():
                with self.subTest(name):
                    self.assertIsInstance(level, int)
                    self.assertTrue(1 <= level <= 10)

    def test_the_references_of_the_default_minimum(self):
        minimum = self.table["default_min_level"]
        codes = self.table["codes"]
        self.assertEqual(minimum, 5)
        self.assertLess(codes["network_port_opened"], minimum)
        self.assertGreaterEqual(self.table["high_severity_levels"]["network_port_opened"], minimum)
        for code in ("intrusion", "smoke", "co", "gas", "alarm_sounding"):
            self.assertGreaterEqual(codes[code], 9)

    def test_the_named_codes_exist(self):
        named = set(self.table["always_codes"]) | {code for group in self.table["groups"].values() for code in group}
        self.assertLessEqual(named, set(self.codes))


if __name__ == "__main__":
    unittest.main()
