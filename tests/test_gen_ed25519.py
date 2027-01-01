# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The Ed25519 header the five nodes carry is what its generator writes: generating it again cannot take a check of the signature away."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "firmware_base"


class Ed25519GeneratorTests(unittest.TestCase):
    def test_the_header_is_what_the_generator_writes_from_any_folder(self):
        run = subprocess.run([sys.executable, str(BASE / "tools" / "gen_ed25519.py"), "--check"], cwd=BASE.parent, capture_output=True, text=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_the_generator_writes_the_bound_on_s(self):
        self.assertIn("RFC 8032, section 5.1.7", (BASE / "tools" / "gen_ed25519.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
