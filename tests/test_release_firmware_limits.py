# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""tools/release_firmware.py at its limits and in its faults: a damaged key header, images too short or of another kind, a signer that fails, folders that are missing,
a build made with the secret of a fleet next to the public one, and the command line. No key, no node and no network: the signer is a stand-in."""
from __future__ import annotations

import contextlib
import io
import json
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_release_firmware import KEY, Project, image, stub_signer, tool

AT = tool.APP_DESCRIPTION_AT


def header(keys: str) -> str:
    return "static const uint8_t kPublicKey[32] = {" + keys + "};"


class KeyHeaderTests(unittest.TestCase):
    def test_a_header_without_the_key_is_refused(self):
        with self.assertRaisesRegex(tool.ReleaseError, "no kPublicKey"):
            tool.public_key_in_firmware("// nothing here")

    def test_a_key_of_31_or_33_bytes_is_refused(self):
        for count in (0, 31, 33):
            with self.subTest(count=count):
                with self.assertRaisesRegex(tool.ReleaseError, "not 32 bytes"):
                    tool.public_key_in_firmware(header(", ".join(["0xAB"] * count)))

    def test_a_key_of_32_bytes_is_given_as_lowercase_hexadecimal_whatever_the_case_written(self):
        text = header(", ".join(["0xAb", "0x0F"] * 16))
        self.assertEqual(tool.public_key_in_firmware(text), "ab0f" * 16)


class DescribeBytesTests(unittest.TestCase):
    def test_an_image_of_exactly_the_shortest_length_is_read_and_one_byte_less_is_refused(self):
        shortest = image("armor_radar", "0.6.7")[: AT + 80]
        self.assertEqual(tool.describe_bytes(shortest), ("armor_radar", "0.6.7"))
        with self.assertRaisesRegex(tool.ReleaseError, "not an ESP32 application image"):
            tool.describe_bytes(shortest[:-1])

    def test_nothing_and_a_wrong_first_byte_are_not_images(self):
        good = image("armor_radar", "0.6.7")
        for why, content in (("nothing", b""), ("first byte", b"\x7f" + good[1:]), ("a text file", b"hello" * 40)):
            with self.subTest(why=why):
                with self.assertRaisesRegex(tool.ReleaseError, "not an ESP32 application image"):
                    tool.describe_bytes(content, "x.bin")

    def test_an_image_without_the_description_magic_is_refused_and_the_name_is_in_the_message(self):
        broken = bytearray(image("armor_radar", "0.6.7"))
        broken[AT: AT + 4] = b"\0\0\0\0"
        with self.assertRaisesRegex(tool.ReleaseError, "x.bin has no application description"):
            tool.describe_bytes(bytes(broken), "x.bin")

    def test_names_that_fill_their_whole_field_are_read_without_a_terminator(self):
        full_version, full_project = "9" * 32, "p" * 32
        self.assertEqual(tool.describe_bytes(image(full_project, full_version)), (full_project, full_version))

    def test_what_is_after_the_terminator_of_a_name_is_ignored(self):
        content = bytearray(image("armor_radar", "0.6.7"))
        content[AT + 16 + 6: AT + 16 + 10] = b"junk"
        self.assertEqual(tool.describe_bytes(bytes(content)), ("armor_radar", "0.6.7"))

    def test_bytes_that_are_not_ascii_do_not_make_it_fail(self):
        content = bytearray(image("armor_radar", "0.6.7"))
        content[AT + 16] = 0xFF
        project, version = tool.describe_bytes(bytes(content))
        self.assertEqual(project, "armor_radar")
        self.assertTrue(version.endswith(".6.7"))

    def test_an_image_on_disk_is_read_like_its_first_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "armor-radar.bin"
            path.write_bytes(image("armor_radar", "0.6.7") + b"\xAA" * 4096)
            self.assertEqual(tool.describe_image(path), ("armor_radar", "0.6.7"))


class SignerTests(unittest.TestCase):
    def failed(self, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(["x"], 1, stdout=stdout, stderr=stderr)

    def test_a_failing_default_signer_gives_what_it_said_cut_to_300_characters(self):
        with mock.patch.object(tool.subprocess, "run", return_value=self.failed(stderr="e" * 500)):
            with self.assertRaises(tool.ReleaseError) as stop:
                tool.default_signer(["--public"])
        self.assertEqual(str(stop.exception), "the signer failed: " + "e" * 300)

    def test_a_signer_that_says_nothing_on_the_error_output_gives_its_standard_output(self):
        with mock.patch.object(tool.subprocess, "run", return_value=self.failed(stdout="out text", stderr="  ")):
            with self.assertRaisesRegex(tool.ReleaseError, "the signer failed: out text"):
                tool.default_signer(["--public"])

    def test_a_signer_that_works_gives_its_output_without_the_line_end(self):
        done = subprocess.CompletedProcess(["x"], 0, stdout="abc\n", stderr="")
        with mock.patch.object(tool.subprocess, "run", return_value=done) as run:
            self.assertEqual(tool.default_signer(["--digest", "d"]), "abc")
        self.assertEqual(run.call_args.args[0][0], "node")
        self.assertEqual(run.call_args.args[0][-2:], ["--digest", "d"])

    def test_no_command_means_the_default_signer_and_a_command_is_split_like_a_shell_would(self):
        self.assertIs(tool.make_signer(None), tool.default_signer)
        self.assertIs(tool.make_signer(""), tool.default_signer)
        done = subprocess.CompletedProcess(["x"], 0, stdout="ok\n", stderr="")
        with mock.patch.object(tool.subprocess, "run", return_value=done) as run:
            self.assertEqual(tool.make_signer('python "my signer.py"')(["--public"]), "ok")
        self.assertEqual(run.call_args.args[0], ["python", "my signer.py", "--public"])

    def test_a_failing_own_signer_is_one_release_error(self):
        with mock.patch.object(tool.subprocess, "run", return_value=self.failed(stderr="no key")):
            with self.assertRaisesRegex(tool.ReleaseError, "the signer failed: no key"):
                tool.make_signer("signer")(["--public"])

    def test_a_signature_is_exactly_128_lowercase_hexadecimal_digits(self):
        good = "ab" * 64
        self.assertEqual(tool.check_signature_text(good, "x"), good)
        for text in ("", good[:-1], good + "0", good.upper(), "g" * 128, good + "\n"):
            with self.subTest(text=text[:12]):
                with self.assertRaises(tool.ReleaseError):
                    tool.check_signature_text(text, "the hash")


class ReleaseLimitsTests(unittest.TestCase):
    def test_a_project_that_is_not_a_node_is_refused_before_the_signer_is_asked(self):
        project = Project(self, name="ARMOR-SERVER")
        signer = mock.Mock(side_effect=stub_signer)
        with self.assertRaisesRegex(tool.ReleaseError, "ARMOR-SERVER is not a node project"):
            tool.build_release(project.root, project.dist, project.dist / "out", signer, KEY)
        signer.assert_not_called()

    def test_a_missing_dist_folder_is_named(self):
        project = Project(self)
        with self.assertRaisesRegex(tool.ReleaseError, "does not exist"):
            tool.build_release(project.root, project.root / "nowhere", project.root / "out", stub_signer, KEY)

    def test_a_build_made_with_the_secret_of_a_fleet_stops_the_release_even_next_to_a_good_one(self):
        project = Project(self)
        project.build()
        (project.dist / f"armor-{project.kind}-{project.version}-s3-eth-local-app.bin").write_bytes(b"x")
        out = project.dist / "out"
        with self.assertRaisesRegex(tool.ReleaseError, "secret of a fleet.*-local-"):
            tool.build_release(project.root, project.dist, out, stub_signer, KEY)
        self.assertFalse(out.exists(), "nothing is written before the folder is checked")

    def test_the_boards_are_released_in_the_order_of_the_table_and_a_complete_image_is_copied_with_its_hash(self):
        project = Project(self)
        for board in ("jc1060-rev1", "s3-eth"):
            project.build(board=board)
        out = project.dist / "out"
        files = tool.build_release(project.root, project.dist, out, stub_signer, KEY)
        firsts = [path.name for path in files if path.name.endswith(".bin") and "complete" not in path.name]
        self.assertEqual(firsts, ["armor_radar-s3-eth.bin", "armor_radar-jc1060-rev1.bin"])
        copied = out / f"armor-radar-{project.version}-s3-eth-complete.bin"
        self.assertEqual(copied.read_bytes(), b"complete" * 50)
        self.assertTrue((out / (copied.name + ".sha256")).read_text(encoding="ascii").startswith(tool.sha256_of(copied)))

    def test_a_board_that_is_not_in_the_table_is_not_released(self):
        project = Project(self)
        project.build(board="s3-eth")
        (project.dist / f"armor-radar-{project.version}-mystery-publica-app.bin").write_bytes(image("armor_radar", project.version))
        files = tool.build_release(project.root, project.dist, project.dist / "out", stub_signer, KEY)
        self.assertFalse([path for path in files if "mystery" in path.name])

    def test_a_signer_that_gives_a_bad_signature_for_the_second_file_leaves_no_second_signature(self):
        project = Project(self)
        project.build()

        def signer(arguments: list[str]) -> str:
            if arguments[0] == "--manifest":
                return "not a signature"
            return stub_signer(arguments)

        out = project.dist / "out"
        with self.assertRaisesRegex(tool.ReleaseError, "did not give a signature for the manifest"):
            tool.build_release(project.root, project.dist, out, signer, KEY)
        self.assertFalse(list(out.glob("*.sig2")))


class CommandLineTests(unittest.TestCase):
    def run_main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tool.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_a_name_that_is_not_a_project_ends_with_2_and_says_so(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(tool, "REPOSITORIES", Path(folder)):
            code, out, err = self.run_main("ARMOR-NODE-NOTHING")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("RELEASE_FIRMWARE=FAIL", err)
        self.assertIn("is not a project", err)

    def test_a_refusal_ends_with_1_and_the_reason_on_the_error_output(self):
        project = Project(self)
        with mock.patch.object(tool, "REPOSITORIES", project.root.parent), mock.patch.object(tool, "make_signer", return_value=stub_signer):
            code, out, err = self.run_main(project.root.name, "--dist", str(project.dist))
        self.assertEqual((code, out), (1, ""))
        self.assertIn("RELEASE_FIRMWARE=FAIL there is no public build", err)

    def test_a_good_release_lists_its_files_and_ends_with_the_pass_line(self):
        project = Project(self)
        project.build()
        out_dir = project.dist / "elsewhere"
        with mock.patch.object(tool, "REPOSITORIES", project.root.parent), mock.patch.object(tool, "make_signer", return_value=stub_signer):
            code, out, err = self.run_main(project.root.name, "--dist", str(project.dist), "--out", str(out_dir))
        lines = out.splitlines()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(len(lines), 7)
        self.assertTrue(lines[-1].startswith(f"RELEASE_FIRMWARE=PASS {project.root.name} {project.version}: 6 files in "))
        self.assertTrue((out_dir / "armor_radar-s3-eth.bin.sig2").is_file())

    def test_without_a_dist_option_the_images_are_looked_for_in_the_dist_of_the_project(self):
        project = Project(self)
        project.build()
        with mock.patch.object(tool, "REPOSITORIES", project.root.parent), mock.patch.object(tool, "make_signer", return_value=stub_signer):
            code, _out, _err = self.run_main(project.root.name)
        self.assertEqual(code, 0)
        self.assertTrue((project.dist / f"release-{project.version}" / "armor_radar-s3-eth.bin").is_file())

    def test_the_unchecked_option_lets_a_build_without_its_configuration_through(self):
        project = Project(self)
        project.build(configuration=None)
        with mock.patch.object(tool, "REPOSITORIES", project.root.parent), mock.patch.object(tool, "make_signer", return_value=stub_signer):
            refused = self.run_main(project.root.name)[0]
            allowed = self.run_main(project.root.name, "--unchecked")[0]
        self.assertEqual((refused, allowed), (1, 0))


if __name__ == "__main__":
    unittest.main()
