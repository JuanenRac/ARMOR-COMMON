# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules that hide the secrets of an environment file: every vector holds, and what is hidden is never given away."""
from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from armor_common import env_masking  # noqa: E402


class EnvMaskingTests(unittest.TestCase):
    def test_mask_vectors(self):
        for case in env_masking.rules()["mask_vectors"]:
            with self.subTest(case["name"]):
                self.assertEqual(env_masking.mask_env(case["input"]), case["output"])

    def test_unmask_vectors(self):
        for case in env_masking.rules()["unmask_vectors"]:
            with self.subTest(case["name"]):
                got = env_masking.unmask_env(case["edited"], case["current"])
                if "missing" in case:
                    self.assertEqual(got, {"missing": case["missing"]})
                else:
                    self.assertEqual(got, {"content": case["content"]})

    def test_masking_twice_changes_nothing(self):
        for case in env_masking.rules()["mask_vectors"]:
            once = env_masking.mask_env(case["input"])
            self.assertEqual(env_masking.mask_env(once), once, case["name"])

    def test_the_masked_text_never_holds_a_secret(self):
        text = "A_TOKEN=s1\nB_PASSWORD=s2\nU=mqtt://u:s3@h:1\nH=https://h/x?key=s4&z=1\nPORT=5\n"
        masked = env_masking.mask_env(text)
        for secret in ("s1", "s2", "s3", "s4"):
            self.assertNotIn(secret, masked)
        self.assertEqual(env_masking.unmask_env(masked, text), {"content": text})

    def test_the_patterns_of_an_env_file_take_no_longer_for_a_long_run(self):
        # a run of spaces that ends where the pattern cannot: read once, not once for each of its characters (which took minutes)
        start = time.monotonic()
        self.assertIsNone(env_masking._LINE.match("A=" + "\t" * 60000 + "\n\n"))
        for value in ("://!" * 20000, "://" + "a" * 100000, "x://" + "@" * 100000, "A=" + " " * 100000 + "x"):
            env_masking.mask_env(value)
            env_masking.unmask_env(value, value)
        self.assertLess(time.monotonic() - start, 10)

    def test_the_value_and_the_login_of_a_line_are_cut_where_they_were(self):
        for line, groups in (("A=", ("A", "=", "", "")), ("A=\r", ("A", "=", "", "\r")), ("A = \t x y \r", ("A", " = \t ", "x y ", "\r")),
                             ("A=\r\r", ("A", "=", "\r", "\r")), ("# export A=1", ("A", "=", "1", ""))):
            self.assertEqual(env_masking._LINE.match(line).groups()[1:], groups, repr(line))
        for bad in ("1A=2", "A B=2", "=2", "plain"):
            self.assertIsNone(env_masking._LINE.match(bad), bad)
        for value, shown in (("mqtt://u:p@h", "mqtt://u:***@h"), ("a://u:p@q@h b@c", "a://u:***@h b@c"), ("a://t@h,b://u:p@i", "a://***@h,b://u:***@i"),
                             ("a://b://u:p@h", "a://b://u:***@h"), ("a:///u:p@h", "a:///u:***@h"), ("https://h/@me", "https://h/@me"), ("://@h", "://@h"),
                             ("mqtt://h me@x", "mqtt://h me@x"), ("u:p@h", "u:p@h")):
            self.assertEqual(env_masking.hide_login(value), shown, value)

    def test_the_rules_are_the_ones_the_code_uses(self):
        self.assertEqual(env_masking.rules()["login_hidden"], "***")
        self.assertEqual(env_masking.rules()["query_names"], ["token", "key", "secret", "password", "pass"])


if __name__ == "__main__":
    unittest.main()
