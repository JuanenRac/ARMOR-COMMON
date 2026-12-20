# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""tools/ota_assets_check.py: the files of a firmware release as a node reads them (the image, its hash, the signature of its manifest, by their names)."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import struct
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("ota_assets_check", TOOLS / "ota_assets_check.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
firmware = tool.release_firmware()

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
except ImportError:  # the signature tests are skipped where the package is not installed
    Ed25519PrivateKey = None

PREFIX = "armor_radar"
VERSION = "0.6.7"


def image(project: str = PREFIX, version: str = VERSION, filler: bytes = b"\0") -> bytes:
    """The start of an application image: the header, the first segment's header and the application description."""
    description = struct.pack("<I", firmware.APP_DESCRIPTION_MAGIC) + b"\0" * 12 + version.encode().ljust(32, b"\0") + project.encode().ljust(32, b"\0")
    return bytes([0xE9]) + b"\0" * 23 + b"\0" * 8 + description + filler * 400


def release_files(boards=("s3-eth",), prefix=PREFIX, project=PREFIX, version=VERSION) -> dict[str, bytes]:
    """The files a good release has: per board the image, `<hash>  <name>` and a signature of the right shape."""
    files: dict[str, bytes] = {}
    for number, board in enumerate(boards):
        name = f"{prefix}-{board}.bin"
        content = image(project, version, bytes([number + 1]))
        files[name] = content
        files[name + ".sha256"] = f"{tool.sha256_hex(content)}  {name}\n".encode()
        files[name + ".sig2"] = (("%02x" % (number + 10)) * 64 + "\n").encode()
    return files


def check(files: dict[str, bytes], **kwargs):
    kwargs.setdefault("version", VERSION)
    return tool.check_assets(sorted(files), files.get, PREFIX, **kwargs)


def codes(problems) -> list[str]:
    return sorted(p.code for p in problems)


class PublishedHashTests(unittest.TestCase):
    digest = "ab" * 32

    def test_what_a_node_takes_as_a_hash(self) -> None:
        self.assertEqual(tool.published_hash(self.digest), self.digest)
        self.assertEqual(tool.published_hash(self.digest + "  armor_radar-s3-eth.bin\n"), self.digest)
        self.assertEqual(tool.published_hash(self.digest + " *armor.bin\r\n"), self.digest)
        self.assertEqual(tool.published_hash(self.digest.upper() + "\n"), self.digest)
        self.assertEqual(tool.published_hash(self.digest + "\t x"), self.digest)

    def test_what_a_node_does_not_take(self) -> None:
        for text in ("", "abc", " " + self.digest, self.digest + "f", self.digest[:-1] + "g", "\n" + self.digest, "sha256:" + self.digest, self.digest[:63]):
            with self.subTest(text=text[:20]):
                self.assertEqual(tool.published_hash(text), "")


class GoodReleaseTests(unittest.TestCase):
    def test_a_complete_release_passes(self) -> None:
        self.assertEqual(check(release_files(("s3-eth", "s3-wifi"))), [])

    def test_the_boards_asked_for_are_all_there(self) -> None:
        files = release_files(("s3-eth",))
        self.assertEqual(codes(check(files, boards=["s3-eth", "s3-wifi"])), ["OTA-NAME"])

    def test_other_files_of_a_release_are_not_images(self) -> None:
        files = release_files()
        files["armor-radar-0.6.7-s3-eth-complete.bin"] = b"complete"
        files["armor_radar-s3-eth.bin.sig"] = b"x"
        self.assertEqual(check(files), [])


class BrokenReleaseTests(unittest.TestCase):
    def test_no_hash_file(self) -> None:
        files = release_files()
        del files["armor_radar-s3-eth.bin.sha256"]
        found = check(files)
        self.assertEqual(codes(found), ["OTA-ASSET-MISSING"])
        self.assertIn("armor_radar-s3-eth.bin.sha256", str(found[0]))

    def test_no_signature_file(self) -> None:
        files = release_files()
        del files["armor_radar-s3-eth.bin.sig2"]
        self.assertEqual(codes(check(files)), ["OTA-ASSET-MISSING"])

    def test_a_hash_that_is_not_the_image(self) -> None:
        files = release_files()
        files["armor_radar-s3-eth.bin.sha256"] = ("00" * 32 + "  armor_radar-s3-eth.bin\n").encode()
        self.assertEqual(codes(check(files)), ["OTA-HASH-MISMATCH"])

    def test_a_hash_file_a_node_cannot_read(self) -> None:
        for text in (b"", b"not a hash\n", b" " + b"ab" * 32, b"sha256: " + b"ab" * 32, b"ab" * 31):
            with self.subTest(text=text[:12]):
                files = release_files()
                files["armor_radar-s3-eth.bin.sha256"] = text
                self.assertEqual(codes(check(files)), ["OTA-HASH-FORMAT"])

    def test_a_signature_of_the_wrong_shape(self) -> None:
        for text in (b"", b"zz" * 64, b"ab" * 63, b"AB" * 64, b"ab" * 65):
            with self.subTest(text=text[:12]):
                files = release_files()
                files["armor_radar-s3-eth.bin.sig2"] = text
                self.assertEqual(codes(check(files)), ["OTA-SIG-FORMAT"])

    def test_images_with_the_name_of_another_project(self) -> None:
        files = release_files(prefix="armor_other")
        found = check(files)
        self.assertEqual(codes(found), ["OTA-ASSET-MISSING", "OTA-NAME"])

    def test_an_image_of_another_project_or_version(self) -> None:
        self.assertEqual(codes(check(release_files(project="armor_hmi"))), ["OTA-IMAGE"])
        self.assertEqual(codes(check(release_files(version="0.6.6"))), ["OTA-IMAGE"])

    def test_a_file_that_is_not_an_image(self) -> None:
        files = release_files()
        content = b"not an image" * 20
        files["armor_radar-s3-eth.bin"] = content
        files["armor_radar-s3-eth.bin.sha256"] = f"{tool.sha256_hex(content)}  armor_radar-s3-eth.bin\n".encode()
        self.assertEqual(codes(check(files)), ["OTA-IMAGE"])

    def test_an_empty_image_and_one_that_cannot_be_read(self) -> None:
        files = release_files()
        files["armor_radar-s3-eth.bin"] = b""
        self.assertEqual(codes(check(files)), ["OTA-ASSET-MISSING"])
        names = sorted(release_files())
        found = tool.check_assets(names, lambda name: None, PREFIX, version=VERSION)
        self.assertEqual(codes(found), ["OTA-FETCH"])

    def test_a_release_with_no_images_at_all(self) -> None:
        self.assertEqual(codes(check({"notes.txt": b"x"})), ["OTA-ASSET-MISSING"])


@unittest.skipIf(Ed25519PrivateKey is None, "the cryptography package is not installed")
class SignatureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()

    def signed(self, board="s3-eth", version=VERSION) -> dict[str, bytes]:
        files = release_files((board,))
        name = f"{PREFIX}-{board}.bin"
        digest = tool.sha256_hex(files[name])
        files[name + ".sig2"] = (self.key.sign(tool.manifest_message(PREFIX, board, version, digest)).hex() + "\n").encode()
        return files

    def test_a_good_signature_passes(self) -> None:
        self.assertEqual(check(self.signed(), public_key=self.public, verify_signature=True), [])

    def test_a_signature_of_another_board_or_another_key_does_not(self) -> None:
        files = self.signed()
        other = Ed25519PrivateKey.generate().public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
        self.assertEqual(codes(check(files, public_key=other, verify_signature=True)), ["OTA-SIG-BAD"])
        wrong_board = self.signed()
        wrong_board["armor_radar-s3-eth.bin.sig2"] = self.signed("s3-wifi")["armor_radar-s3-wifi.bin.sig2"]
        self.assertEqual(codes(check(wrong_board, public_key=self.public, verify_signature=True)), ["OTA-SIG-BAD"])

    def test_the_placeholder_of_a_simulation_is_not_verified(self) -> None:
        self.assertEqual(check(release_files(), public_key=self.public, verify_signature=True, signature_is_placeholder=True), [])

    def test_no_key_means_the_signature_cannot_be_checked(self) -> None:
        self.assertEqual(codes(check(self.signed(), verify_signature=True)), ["OTA-SIG-BAD"])


class ReadingAsANodeDoes(unittest.TestCase):
    def test_a_redirect_to_a_host_a_node_does_not_follow_is_refused(self) -> None:
        for url in ("https://evil.example/github.com/a", "http://github.com/a", "https://github.com.evil.example/a", "https://user@github.com/a", "https://github.com:8443/a",
                    "https://githubusercontent.com/a"):
            with self.subTest(url=url):
                handler = tool._NodeRedirects()
                with self.assertRaises(urllib.error.HTTPError) as refused:
                    handler.redirect_request(urllib.request.Request("https://github.com/x"), None, 302, "Found", {}, url)
                refused.exception.close()

    def test_the_hosts_of_github_and_three_hops_are_followed(self) -> None:
        handler = tool._NodeRedirects()
        for url in ("https://objects.githubusercontent.com/a?X=1", "https://release-assets.githubusercontent.com/b", "https://github.com/c"):
            self.assertIsNotNone(handler.redirect_request(urllib.request.Request("https://github.com/x"), None, 302, "Found", {}, url))
        with self.assertRaises(urllib.error.HTTPError) as refused:   # the fourth
            handler.redirect_request(urllib.request.Request("https://github.com/x"), None, 302, "Found", {}, "https://github.com/d")
        refused.exception.close()

    def fake_release(self, files: dict[str, bytes], **fields):
        listing = {"tag_name": "v" + VERSION, "draft": False, "prerelease": False, "assets": [{"name": n} for n in files]} | fields
        asked: list[str] = []

        def fetch(url: str) -> bytes:
            asked.append(url)
            if url.startswith("https://api.github.com/"):
                return json.dumps(listing).encode()
            name = url.rsplit("/", 1)[1]
            if name not in files:
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            return files[name]

        return fetch, asked

    def test_a_good_release_is_read_by_its_public_addresses(self) -> None:
        fetch, asked = self.fake_release(release_files())
        self.assertEqual(tool.check_release("o/r", "latest", PREFIX, fetch=fetch), [])
        self.assertEqual(asked[0], "https://api.github.com/repos/o/r/releases/latest")
        self.assertIn("https://github.com/o/r/releases/download/v0.6.7/armor_radar-s3-eth.bin.sha256", asked)

    def test_a_file_the_listing_has_and_the_address_does_not_give(self) -> None:
        files = release_files()
        fetch, _ = self.fake_release(files)

        def broken(url: str) -> bytes:
            if url.endswith(".sha256"):
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            return fetch(url)

        with contextlib.redirect_stderr(io.StringIO()):
            found = tool.check_release("o/r", "v0.6.7", PREFIX, fetch=broken)
        self.assertEqual(codes(found), ["OTA-FETCH"])

    def test_a_release_that_lacks_the_files(self) -> None:
        files = release_files()
        del files["armor_radar-s3-eth.bin.sig2"]
        fetch, _ = self.fake_release(files)
        self.assertEqual(codes(tool.check_release("o/r", "latest", PREFIX, fetch=fetch)), ["OTA-ASSET-MISSING"])

    def test_a_draft_a_pre_release_or_a_tag_that_is_not_a_version(self) -> None:
        for fields in ({"draft": True}, {"prerelease": True}, {"tag_name": "nightly"}, {"tag_name": "v0.6.7-rc1"}):
            with self.subTest(fields=fields):
                fetch, _ = self.fake_release(release_files(), **fields)
                found = tool.check_release("o/r", "latest", PREFIX, fetch=fetch)
                self.assertIn("OTA-LATEST", codes(found))

    def test_a_release_whose_files_are_still_uploading_is_read_again(self) -> None:
        complete = release_files()
        partial = {n: c for n, c in complete.items() if not n.endswith(".sig2")}
        state = {"ready": False}
        listing_fetch, _ = self.fake_release(partial)
        full_fetch, _ = self.fake_release(complete)
        waits: list[float] = []

        def fetch(url: str) -> bytes:
            return (full_fetch if state["ready"] else listing_fetch)(url)

        def sleep(seconds: float) -> None:
            waits.append(seconds)
            state["ready"] = len(waits) >= 2

        ticks = iter(range(0, 10000, 10))
        found = tool.check_release("o/r", "latest", PREFIX, fetch=fetch, wait_s=600, interval_s=30, sleep=sleep, clock=lambda: float(next(ticks)))
        self.assertEqual((found, waits), ([], [30, 30]))

    def test_a_release_that_stays_incomplete_is_reported_after_the_wait(self) -> None:
        files = release_files()
        del files["armor_radar-s3-eth.bin.sig2"]
        fetch, _ = self.fake_release(files)
        waits: list[float] = []
        ticks = iter(range(0, 10000, 100))
        found = tool.check_release("o/r", "latest", PREFIX, fetch=fetch, wait_s=250, interval_s=30, sleep=waits.append, clock=lambda: float(next(ticks)))
        self.assertEqual(codes(found), ["OTA-ASSET-MISSING"])
        self.assertEqual(len(waits), 2)

    def test_a_wrong_file_is_reported_at_once_without_waiting(self) -> None:
        files = release_files()
        files["armor_radar-s3-eth.bin.sha256"] = ("11" * 32 + "\n").encode()
        fetch, _ = self.fake_release(files)
        waits: list[float] = []
        found = tool.check_release("o/r", "latest", PREFIX, fetch=fetch, wait_s=600, sleep=waits.append)
        self.assertEqual((codes(found), waits), (["OTA-HASH-MISMATCH"], []))

    def test_a_release_that_cannot_be_listed(self) -> None:
        def down(url: str) -> bytes:
            raise urllib.error.URLError("no network")

        self.assertEqual(codes(tool.check_release("o/r", "latest", PREFIX, fetch=down)), ["OTA-FETCH"])


class SimulateTests(unittest.TestCase):
    """The build output of a repository, shaped as a release and compared with the names its firmware builds."""

    def make(self, name="ARMOR-NODE-RADAR", version=VERSION, firmware_prefix="armor_radar", built_version=None, built_project=None, board="s3-eth"):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        source = Path(scratch.name) / name
        images = Path(scratch.name) / "out"
        (source / "main" / "core").mkdir(parents=True)
        images.mkdir()
        (source / "armor.project.json").write_text(json.dumps({"name": name, "version": version}), encoding="utf-8")
        (source / "main" / "core" / "release_assets.hpp").write_text(f'constexpr const char* kAssetPrefix = "{firmware_prefix}";\n', encoding="utf-8")
        kind = name.removeprefix("ARMOR-NODE-").lower()
        (images / f"armor-{kind}-{version}-{board}-publica-app.bin").write_bytes(image(built_project or f"armor_{kind}", built_version or version))
        return source, images

    def run_simulation(self, source, images):
        return tool.simulate(source, images)

    def test_a_node_build_that_matches_its_firmware_passes(self) -> None:
        source, images = self.make()
        problems, notes = self.run_simulation(source, images)
        self.assertEqual(problems, [])
        self.assertIn("armor_radar-s3-eth.bin", notes[0])

    def test_a_firmware_that_looks_for_other_names(self) -> None:
        source, images = self.make(firmware_prefix="armor_rader")
        found, _ = self.run_simulation(source, images)
        self.assertIn("OTA-NAME", codes(found))

    def test_a_build_made_before_the_version_was_raised(self) -> None:
        source, images = self.make(built_version="0.6.6")
        found, _ = self.run_simulation(source, images)
        self.assertIn("OTA-IMAGE", codes(found))

    def test_a_build_of_another_project(self) -> None:
        source, images = self.make(built_project="armor_solar")
        found, _ = self.run_simulation(source, images)
        self.assertIn("OTA-IMAGE", codes(found))

    def test_a_build_with_no_image(self) -> None:
        source, images = self.make()
        for path in images.iterdir():
            path.unlink()
        found, _ = self.run_simulation(source, images)
        self.assertTrue(found)

    def test_a_firmware_with_no_name_for_its_images(self) -> None:
        source, images = self.make()
        (source / "main" / "core" / "release_assets.hpp").write_text("// nothing\n", encoding="utf-8")
        found, _ = self.run_simulation(source, images)
        self.assertEqual(codes(found), ["OTA-NAME"])

    def screen(self, version="0.0.9", variant="rev1-newpanel", built_version=None, address_prefix="armor_solar_hmi"):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        source = Path(scratch.name) / "ARMOR-NODE-SOLAR-HMI"
        images = Path(scratch.name) / "out"
        (source / "core").mkdir(parents=True)
        images.mkdir()
        (source / "armor.project.json").write_text(json.dumps({"name": "ARMOR-NODE-SOLAR-HMI", "version": version}), encoding="utf-8")
        (source / "core" / "release_check.hpp").write_text(
            f'  return std::string(kDownloadBase) + std::string(tag) + "/{address_prefix}-" + std::string(board) + ".bin";\n', encoding="utf-8")
        (images / f"armor-solar-hmi-{version}-{variant}-app.bin").write_bytes(image("armor_solar_hmi", built_version or version))
        (images / f"armor-solar-hmi-{version}-{variant}-complete.bin").write_bytes(b"complete")
        return source, images

    def test_the_solar_screen_names_its_boards_like_its_firmware(self) -> None:
        source, images = self.screen()
        problems, notes = self.run_simulation(source, images)
        self.assertEqual(problems, [])
        self.assertIn("armor_solar_hmi-jc1060-rev1-newpanel.bin", notes[0])

    def test_the_solar_screen_with_an_old_version_in_its_image(self) -> None:
        source, images = self.screen(built_version="0.0.8")
        found, _ = self.run_simulation(source, images)
        self.assertEqual(codes(found), ["OTA-IMAGE"])

    def test_the_solar_screen_with_another_address_prefix(self) -> None:
        source, images = self.screen(address_prefix="armor_solar_screen")
        found, _ = self.run_simulation(source, images)
        self.assertIn("OTA-NAME", codes(found))

    def test_the_names_the_real_repositories_build_are_found(self) -> None:
        repositories = Path(__file__).resolve().parents[2]
        expected = {"ARMOR-NODE-SOLAR-HMI": "armor_solar_hmi", "ARMOR-NODE-HMI": "armor_hmi", "ARMOR-NODE-SOLAR": "armor_solar", "ARMOR-NODE-RADAR": "armor_radar",
                    "ARMOR-NODE-ELECTRICAL": "armor_electrical", "ARMOR-NODE-ALARM": "armor_alarm"}
        seen = 0
        for repository, prefix in expected.items():
            if (repositories / repository / "armor.project.json").is_file():
                with self.subTest(repository=repository):
                    self.assertEqual(tool.prefix_of_firmware(repositories / repository), prefix)
                    seen += 1
        if not seen:
            self.skipTest("no sibling node repository is checked out")


class CommandLineTests(unittest.TestCase):
    def run_main(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = tool.main(list(argv))
        return code, out.getvalue()

    def write(self, files: dict[str, bytes]) -> Path:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        for name, content in files.items():
            (Path(scratch.name) / name).write_bytes(content)
        return Path(scratch.name)

    def test_a_folder_that_passes_and_one_that_does_not(self) -> None:
        good = self.write(release_files())
        code, text = self.run_main("dir", str(good), "--prefix", PREFIX)
        self.assertEqual((code, text.strip().splitlines()[-1]), (0, f"OTA_ASSETS=PASS {good}"))
        files = release_files()
        del files["armor_radar-s3-eth.bin.sha256"]
        code, text = self.run_main("dir", str(self.write(files)), "--prefix", PREFIX)
        self.assertEqual(code, 1)
        self.assertIn("FAIL OTA-ASSET-MISSING:", text)
        self.assertIn("OTA_ASSETS=FAIL", text)

    def test_a_folder_with_a_hash_that_is_not_the_image(self) -> None:
        files = release_files()
        files["armor_radar-s3-eth.bin.sha256"] = ("11" * 32 + "  x\n").encode()
        code, text = self.run_main("dir", str(self.write(files)), "--prefix", PREFIX)
        self.assertEqual(code, 1)
        self.assertIn("OTA-HASH-MISMATCH", text)

    def test_the_call_itself_is_wrong(self) -> None:
        code, _ = self.run_main("dir", str(self.write(release_files())))
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
