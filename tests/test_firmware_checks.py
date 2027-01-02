# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The checks the node projects run, and the tool that writes their shared firmware, on the cases they used to pass without looking."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(relative: str):
    path = ROOT / relative
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


safety = load("firmware_base/tests/check_task_safety.py")
sdkconfig = load("firmware_base/tools/check_sdkconfig.py")
mosquitto = load("firmware_base/tests/check_mosquitto.py")
sync = load("tools/sync_firmware_base.py")


class Folder(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path


class TaskSafetyTests(Folder):
    def test_a_task_name_put_together_at_start_up_is_still_checked(self) -> None:
        self.write("main/a.cpp", 'void port_task(void*) {}\nvoid start() { xTaskCreate(port_task, ("port" + std::to_string(i + 1)).c_str(), 512, &slot, 5, nullptr); }\n')
        tasks, problems = safety.analyse(self.root)
        self.assertEqual([task[0] for task in tasks], ["port*"])
        self.assertTrue(any("512-byte stack" in problem for problem in problems), problems)

    def test_large_arrays_named_by_a_constant_or_written_as_std_array_count(self) -> None:
        self.write("core/sizes.hpp", "constexpr std::size_t kBig = 3000;\n")
        for declaration in ("char buffer[kBig];", "std::array<char, 3000> buffer{};", "std::array<std::uint8_t, kBig> buffer{};"):
            self.write("main/a.cpp", "void work_task(void*) { " + declaration + ' }\nvoid start() { xTaskCreate(work_task, "work", 4096, nullptr, 5, nullptr); }\n')
            _, problems = safety.analyse(self.root)
            self.assertTrue(any("3000-byte array" in problem for problem in problems), (declaration, problems))

    def test_the_release_file_is_looked_for_in_both_places(self) -> None:
        updater = self.write("main/github_update.cpp", '#include "core/release_assets.hpp"\nvoid c(){ config.buffer_size = header_buffer(); }\n')
        self.assertTrue(any("neither" in p for p in safety.http_buffer_problems(self.root, safety.load(self.root))))
        self.write("core/release_assets.hpp", "constexpr int kHeaderBufferExternal = 20480;\nconstexpr int kHeaderBufferInternal = 4096;\n")
        self.assertTrue(updater.is_file())
        self.assertTrue(any("kHeaderBufferInternal" in p for p in safety.http_buffer_problems(self.root, safety.load(self.root))))


class SdkconfigAndBrokerTests(unittest.TestCase):
    def test_the_folder_of_a_local_image_has_its_board(self) -> None:
        self.assertEqual(sdkconfig.profile_of(Path("x/build/generic-s3-eth-local/sdkconfig")), "s3-eth")
        self.assertEqual(sdkconfig.profile_of(Path("x/build/generic-s3-wifi-local/sdkconfig")), "s3-wifi")

    def test_a_broker_check_with_no_message_fails(self) -> None:
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), mock.patch.object(mosquitto, "start_broker", side_effect=AssertionError("the broker must not be started")):
            self.assertEqual(mosquitto.run([]), 1)
        self.assertIn("MOSQUITTO=FAILED", errors.getvalue())

    def test_the_wall_panel_has_no_samples_and_still_meets_the_broker(self) -> None:
        with mock.patch.object(mosquitto, "project_name", return_value="ARMOR-NODE-HMI"), mock.patch.object(mosquitto, "start_broker", side_effect=RuntimeError("reached")):
            with self.assertRaisesRegex(RuntimeError, "reached"):
                mosquitto.run([])


class SyncTests(Folder):
    def test_a_write_that_fails_leaves_every_file_as_it_was(self) -> None:
        first = self.write("one/a.txt", "old\n")
        second = self.write("two/b.txt", "old\n")
        real = Path.write_bytes

        def full_disk(path: Path, data: bytes) -> int:
            if path.name == "b.txt.sync-tmp":
                raise OSError("no space left")
            return real(path, data)

        with mock.patch.object(Path, "write_bytes", full_disk), self.assertRaises(OSError):
            sync.write_all([(first, "new\n", "a"), (second, "new\n", "b")])
        self.assertEqual((first.read_text(), second.read_text()), ("old\n", "old\n"))
        self.assertEqual(sorted(os.listdir(first.parent) + os.listdir(second.parent)), ["a.txt", "b.txt"])

    def test_a_copy_edited_since_the_last_sync_is_written_over_only_when_forced(self) -> None:
        base = self.write("base/x.txt", "shared\n").parent
        self.write("base/manifest.json", '{"files": {"x.txt": {"targets": {"ARMOR-NODE-SOLAR": "x.txt"}}}}')
        nodes = self.root / "nodes"
        copy = nodes / "ARMOR-NODE-SOLAR" / "x.txt"
        copy.parent.mkdir(parents=True)
        with mock.patch.object(sync, "BASE_DIR", base), mock.patch.object(sync, "MANIFEST", base / "manifest.json"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sync.do_sync(nodes), 0)
            copy.write_bytes(b"fixed in the node\n")
            self.assertEqual(sync.do_sync(nodes), 1)
            self.assertEqual(copy.read_bytes(), b"fixed in the node\n")
            self.assertEqual(sync.do_sync(nodes, force=True), 0)
        self.assertEqual(copy.read_bytes().replace(b"\r\n", b"\n"), b"shared\n")

    def test_nothing_is_written_when_a_project_is_not_there(self) -> None:
        base = self.write("base/x.txt", "shared\n").parent
        self.write("base/manifest.json", '{"files": {"x.txt": {"targets": {"ARMOR-NODE-SOLAR": "x.txt", "ARMOR-NODE-ALARM": "x.txt"}}}}')
        nodes = self.root / "nodes"
        (nodes / "ARMOR-NODE-SOLAR").mkdir(parents=True)
        with mock.patch.object(sync, "BASE_DIR", base), mock.patch.object(sync, "MANIFEST", base / "manifest.json"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sync.do_sync(nodes), 1)
        self.assertEqual(os.listdir(nodes), ["ARMOR-NODE-SOLAR"])


if __name__ == "__main__":
    unittest.main()
