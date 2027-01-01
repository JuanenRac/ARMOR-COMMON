# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The shared panel of the nodes keeps sign-out and the language on a narrow screen: they are only in the foot of the side bar."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

STYLE = Path(__file__).resolve().parents[1] / "firmware_base" / "panel" / "style.css"


class NarrowScreenTests(unittest.TestCase):
    def test_the_foot_of_the_side_bar_is_not_hidden(self):
        text = STYLE.read_text(encoding="utf-8")
        narrow = re.search(r"@media \(max-width: 800px\) \{(.*?)\n\}", text, re.S)
        self.assertIsNotNone(narrow)
        for rule in re.findall(r"([^{}]*)\{([^{}]*)\}", narrow.group(1)):
            if ".side-foot" in rule[0]:
                self.assertNotIn("display: none", rule[1], rule[0].strip())


if __name__ == "__main__":
    unittest.main()
