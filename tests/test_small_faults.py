# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Small faults that must stay fixed: a node id that is not one, a table left out of the package, a vector file with nothing in it, a git that never answers, a launcher with no arguments,
and the screen program a panel asks the firmware of."""
import fnmatch
import importlib.util
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from armor_common import ContractError
from armor_common import contracts as c
from armor_common.contract_check import check_vector_file

ROOT = Path(__file__).resolve().parents[1]


class NodeIdTests(unittest.TestCase):
    def test_the_service_and_settings_topics_and_the_slot_sticker_use_the_rule_of_every_node_id(self):
        for bad in ("-a", "_a", "a" * 65, "A", ""):
            with self.assertRaises(ContractError, msg=bad):
                c.parse_service_topic(f"armor/solar/{bad}/service/command", "command")
            with self.assertRaises(ContractError, msg=bad):
                c.parse_port_settings_topic(f"armor/solar/{bad}/settings/command", "command")
            with self.assertRaises(ContractError, msg=bad):
                c.slot_code(bad, "battery-1", 1)
        self.assertEqual(c.parse_service_topic("armor/solar/solar-1/service/command", "command"), "solar-1")


class PackageTests(unittest.TestCase):
    def test_every_table_of_the_package_is_declared_in_it(self):
        text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        patterns = re.findall(r'"([^"]+)"', re.search(r"^armor_common = \[(.*)\]$", text, re.M).group(1))
        package = ROOT / "src" / "armor_common"
        missing = [path.name for path in package.glob("*.json") if not any(fnmatch.fnmatch(path.name, pattern) for pattern in patterns)]
        self.assertEqual(missing, [])


class VectorFileTests(unittest.TestCase):
    def test_a_file_with_no_vectors_is_a_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "alarm.json"
            path.write_text(json.dumps({"kind": "alarm", "vectors": []}), encoding="utf-8")
            checked, problems = check_vector_file(path)
        self.assertEqual(checked, 0)
        self.assertEqual(len(problems), 1)


class ReadmeCheckTests(unittest.TestCase):
    def test_a_git_that_never_answers_is_given_up_on(self):
        spec = importlib.util.spec_from_file_location("_armor_readme_parity", ROOT / "tools" / "_armor_readme_parity.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def never(command, **options):
            self.assertIn("timeout", options, "git is called with no time limit")
            raise subprocess.TimeoutExpired(command, options["timeout"])

        with mock.patch.object(module.subprocess, "run", never):
            self.assertIsNone(module.tracked_first_level(ROOT))


class LauncherTests(unittest.TestCase):
    def test_the_default_project_is_set_before_the_path_is_normalised(self):
        text = (ROOT / "scripts" / "armor-project.bat").read_text(encoding="utf-8")
        self.assertLess(text.index('set "PROJECT=%~dp0.."'), text.index('do set "PROJECT=%%~fI"'))


class PanelFirmwareContractTests(unittest.TestCase):
    def test_the_screen_program_is_a_parameter_of_both_routes(self):
        text = (ROOT / "openapi" / "armor-server.yaml").read_text(encoding="utf-8")
        start = text.index("\n  /api/v1/panel/firmware:")
        section = text[start:text.index("\n  /api/v1/panel/solar:")]
        self.assertEqual(len(re.findall(r"name: type, in: query.*enum: \[solar-hmi, hmi\]", section)), 2)


if __name__ == "__main__":
    unittest.main()
