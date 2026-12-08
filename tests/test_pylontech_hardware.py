"""
*****************************************************************************
* A.R.M.O.R. - test_pylontech_hardware.py
* The shared table of Pylontech hardware rules and its generated C++ header.
* Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
* GPL-3.0-or-later - see LICENSE
*****************************************************************************
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import generate_pylontech_hardware as gph  # noqa: E402


class PylontechHardwareTable(unittest.TestCase):
    def setUp(self) -> None:
        self.data = gph.load()

    def test_the_header_is_current(self) -> None:
        self.assertEqual(gph.main(["--check"]), 0)

    def test_every_copy_is_the_same_text(self) -> None:
        texts = {path.read_text(encoding="utf-8") for path in gph.OUTPUTS}
        self.assertEqual(len(texts), 1)

    def test_the_models_of_the_owner_are_known(self) -> None:
        names = {name for model in self.data["models"] for name in model["names"]}
        for name in ("UP2500", "US2000B", "US2000C", "US3000C", "US5000", "US5000D", "UP5000", "US3000A"):
            self.assertIn(name, names)

    def test_a_up2500_is_a_24_volt_unit_of_eight_cells(self) -> None:
        family = next(m["family"] for m in self.data["models"] if "UP2500" in m["names"])
        info = next(f for f in self.data["families"] if f["id"] == family)
        self.assertEqual((info["voltage_v"], info["cells_series"]), (24.0, 8))

    def test_the_first_generation_carries_the_tm4c123(self) -> None:
        chips = {name: model.get("chip", "") for model in self.data["models"] for name in model["names"]}
        for name in ("US2000", "US3000", "US2000B", "US2000PLUS", "US2KBPL", "US3000A"):
            self.assertEqual(chips[name], "tm4c123", name)
        for name in ("US2000C", "US3000C", "US5000", "UP2500"):
            self.assertEqual(chips[name], "", name)

    def test_a_us5000_with_c2_is_the_stm32f107vct6_seen_on_a_real_board(self) -> None:
        model = next(m for m in self.data["models"] if "US5000" in m["names"])
        self.assertEqual(model["parts"]["C2"], "STM32F107VCT6")
        self.assertEqual(model["boards"]["C2"], "MMCB_U150_V10R03")
        self.assertNotIn("C5", model.get("parts", {}))   # not confirmed: no part is told

    def test_a_part_for_a_revision_the_model_does_not_accept_is_refused(self) -> None:
        bad = copy.deepcopy(self.data)
        bad["models"][0]["parts"] = {"Z9": "STM32F107"}
        with self.assertRaises(ValueError):
            gph.check(bad)

    def test_a_chip_the_message_does_not_know_is_refused(self) -> None:
        bad = copy.deepcopy(self.data)
        bad["models"][0]["chip"] = "z80"
        with self.assertRaises(ValueError):
            gph.check(bad)

    def test_the_header_names_every_model(self) -> None:
        text = gph.render(self.data)
        for model in self.data["models"]:
            for name in model["names"]:
                self.assertIn(f'"{name}"', text)

    def test_a_model_of_an_unknown_family_is_refused(self) -> None:
        bad = copy.deepcopy(self.data)
        bad["models"][0]["family"] = "nothing"
        with self.assertRaises(ValueError):
            gph.check(bad)

    def test_a_repeated_model_name_is_refused(self) -> None:
        bad = copy.deepcopy(self.data)
        bad["models"][1]["names"].append(bad["models"][0]["names"][0])
        with self.assertRaises(ValueError):
            gph.check(bad)

    def test_a_board_for_a_revision_the_model_does_not_accept_is_refused(self) -> None:
        bad = copy.deepcopy(self.data)
        bad["models"][0]["boards"]["Z9"] = "X"
        with self.assertRaises(ValueError):
            gph.check(bad)

    def test_a_model_without_a_default_board_is_refused(self) -> None:
        bad = copy.deepcopy(self.data)
        bad["models"][0]["boards"] = {}
        with self.assertRaises(ValueError):
            gph.check(bad)

    def test_a_bad_revision_marker_is_refused(self) -> None:
        bad = copy.deepcopy(self.data)
        bad["models"][2]["revisions"].append("e2")
        with self.assertRaises(ValueError):
            gph.check(bad)


if __name__ == "__main__":
    unittest.main()
