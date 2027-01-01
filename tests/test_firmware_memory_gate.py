# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The memory gate holds at the HTTPS door too: the HTTPS server ignores the answer of its `open_fn`, so the gate closes the session and each node uses that function there."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODES = ("ARMOR-NODE-ALARM", "ARMOR-NODE-ELECTRICAL", "ARMOR-NODE-HMI", "ARMOR-NODE-RADAR")


class HttpsMemoryGateTests(unittest.TestCase):
    def test_the_gate_closes_the_session_of_the_https_server(self):
        text = (ROOT / "firmware_base" / "main" / "node_guard.cpp").read_text(encoding="utf-8")
        body = re.search(r"esp_err_t https_open_gate\(.*?\n}", text, re.S)
        self.assertIsNotNone(body)
        self.assertIn("httpd_sess_trigger_close(server, socket_fd)", body.group(0))

    def test_each_node_gives_the_https_server_that_function(self):
        present = [node for node in NODES if (ROOT.parent / node / "main" / "web_server.cpp").is_file()]
        if not present:
            self.skipTest("the node projects are not next to this repository")
        for node in present:
            text = (ROOT.parent / node / "main" / "web_server.cpp").read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"ssl\.httpd\.open_fn = (\S+);", text), ["nodeguard::https_open_gate"], node)


if __name__ == "__main__":
    unittest.main()
