#!/usr/bin/env python3
"""
*****************************************************************************
* A.R.M.O.R. - ota_assets_check.py
* Checks the files of a firmware release the way a node does before it installs
* an update: the image, its SHA-256 and the signature of its manifest, found by
* their names, read by their public address, with the hash matching the image.
* Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
* GPL-3.0-or-later - see LICENSE
*****************************************************************************

A node (or the solar screen) that looks for an update asks GitHub for the latest release, builds the address of ``<prefix>-<board>.bin`` and reads ``<image>.sha256`` and
``<image>.sig2`` next to it. When one of those files is missing, is not named as the firmware expects or does not match the image, the screen says "the update was not
installed" and nothing in a green build tells why. This tool makes the same reads before and after a release is published.

    python tools/ota_assets_check.py simulate --source ../ARMOR-NODE-SOLAR-HMI --images out/        BEFORE publishing: the build output, shaped as a release, against the firmware's names
    python tools/ota_assets_check.py dir DIR --prefix armor_solar_hmi [--boards a,b]               the files of a release in a folder
    python tools/ota_assets_check.py release --repo JuanenRac/ARMOR-NODE-SOLAR-HMI --prefix armor_solar_hmi [--tag v0.0.8|latest] [--wait 600]   AFTER publishing, by the public address, as a node reads them

What each problem is called (the lines start with it):
  OTA-ASSET-MISSING  an image, its ``.sha256`` or its ``.sig2`` is not there (or no image has the name the firmware builds)
  OTA-HASH-FORMAT    the ``.sha256`` does not start with 64 hexadecimal digits followed by a space, a tab, a line end, a ``*`` or the end of the file (a node reads it so)
  OTA-HASH-MISMATCH  the hash in the ``.sha256`` is not the SHA-256 of the image
  OTA-SIG-FORMAT     the ``.sig2`` is not 128 lower-case hexadecimal digits (an Ed25519 signature)
  OTA-SIG-BAD        the ``.sig2`` does not verify against the key the firmware trusts (only with ``--verify-signature``)
  OTA-IMAGE          the image says it is another project or another version than the release (the node refuses it as ``other_program`` or ``not_newer``)
  OTA-NAME           the names do not agree with the firmware: another prefix, or the board name the firmware builds is not among the images
  OTA-FETCH          a file could not be read by its public address (no answer, a redirect to a host a node does not follow, an error of the server)
  OTA-LATEST         the "latest" release is a draft, a pre-release or has a tag a node does not read as a version

Exit status 0 = PASS, 1 = at least one problem, 2 = the call itself is wrong. Standard library only (``--verify-signature`` also needs the ``cryptography`` package).
The signature of a ``simulate`` run is a placeholder: signing is a local step of the owner, so only the shape of the file is checked then.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent

HEX_SIGNATURE = re.compile(r"[0-9a-f]{128}")
BOARD = r"[a-z0-9]+(?:-[a-z0-9]+)*"
# The hosts a node follows a redirect to (core/release_check.hpp, redirect_allowed) and how many redirects it follows.
ALLOWED_HOSTS = ("github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com")
MAX_REDIRECTS = 3
TAG_OF_A_VERSION = re.compile(r"v?[0-9]+(?:\.[0-9]+){1,3}")
# What the solar screen builds (it names its builds with another pattern than the field nodes).
SOLAR_SCREEN_PREFIX = "armor_solar_hmi"
SOLAR_SCREEN_BOARD_PREFIX = "jc1060-"
MANIFEST_MESSAGE = "armor-fw/1|{project}|{board}|{version}|{digest}"


class Problem:
    """One thing that would make a node refuse or not find an update."""

    def __init__(self, code: str, text: str):
        self.code, self.text = code, text

    def __str__(self) -> str:
        return f"{self.code}: {self.text}"

    def __repr__(self) -> str:
        return f"Problem({self.code!r}, {self.text!r})"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return module


def release_firmware():
    """The release tool of the nodes (names of the files, description of an image), loaded from this folder."""
    return _load("release_firmware")


def published_hash(text: str) -> str:
    """The hash a node takes from a ``.sha256`` file, in lower case; "" when a node would not take one.

    Both readers of the family accept this: 64 hexadecimal digits at the very start (the solar screen takes no leading blank) followed by the end of the text, a space, a tab,
    a line end or a ``*`` (the mark of a binary file in ``sha256sum``)."""
    if len(text) < 64 or not all(c in "0123456789abcdefABCDEF" for c in text[:64]):
        return ""
    if len(text) > 64 and text[64] not in " \t\r\n*":
        return ""
    return text[:64].lower()


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest_message(project: str, board: str, version: str, digest: str) -> bytes:
    return MANIFEST_MESSAGE.format(project=project, board=board, version=version, digest=digest).encode("ascii")


def verify_manifest_signature(public_key_hex: str, signature_hex: str, message: bytes) -> bool:
    """True when ``signature_hex`` is a valid Ed25519 signature of ``message`` by the key. Needs the ``cryptography`` package."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex)).verify(bytes.fromhex(signature_hex), message)
    except InvalidSignature:
        return False
    return True


def trusted_key_of(source: Path) -> str | None:
    """The public key the firmware of ``source`` trusts (its fw_trust.hpp), as 64 hexadecimal digits; None when the firmware has none."""
    for candidate in ("core/fw_trust.hpp", "main/core/fw_trust.hpp", "firmware_base/core/fw_trust.hpp"):
        path = source / candidate
        if path.is_file():
            try:
                return release_firmware().public_key_in_firmware(path.read_text(encoding="utf-8"))
            except Exception:  # a firmware with another layout of the key: the signature is then not verified
                return None
    return None


def prefix_of_firmware(source: Path) -> str | None:
    """The start of the names of the images the firmware looks for: ``armor_<kind>`` (``kAssetPrefix``, or the address the solar screen builds)."""
    for candidate in ("core/release_assets.hpp", "main/core/release_assets.hpp", "firmware_base/core/release_assets.hpp"):
        path = source / candidate
        if path.is_file():
            match = re.search(r'kAssetPrefix\s*=\s*"([a-z0-9_]+)"', path.read_text(encoding="utf-8"))
            if match:
                return match.group(1)
    path = source / "core" / "release_check.hpp"
    if path.is_file():
        match = re.search(r'"/([a-z0-9_]+)-"\s*\+\s*std::string\(board\)\s*\+\s*"\.bin"', path.read_text(encoding="utf-8"))
        if match:
            return match.group(1)
    return None


def check_assets(names: list[str], read: Callable[[str], bytes | None], prefix: str, *, boards: list[str] | None = None, version: str | None = None,
                 public_key: str | None = None, verify_signature: bool = False, signature_is_placeholder: bool = False) -> list[Problem]:
    """What a node finds wrong in the files of a release. ``names`` are the files that are there, ``read(name)`` gives the bytes of one (None: it could not be read)."""
    problems: list[Problem] = []
    image_name = re.compile(re.escape(prefix) + "-(" + BOARD + r")\.bin")
    found = {m.group(1): m.group(0) for m in (image_name.fullmatch(n) for n in names) if m}
    others = sorted(n for n in names if n.startswith("armor_") and n.endswith(".bin") and not image_name.fullmatch(n))
    if not found:
        problems.append(Problem("OTA-ASSET-MISSING", f"no file is named {prefix}-<board>.bin, the name the firmware builds"
                                + (f" (there are {', '.join(others)})" if others else "")))
        if others:
            problems.append(Problem("OTA-NAME", f"the images of the release start with another name than the firmware's {prefix}: {', '.join(others)}"))
    for board in boards or []:
        if board not in found:
            problems.append(Problem("OTA-NAME", f"the firmware builds the board {board} and the release has no {prefix}-{board}.bin"))
    release_tool = release_firmware()
    for board, name in sorted(found.items()):
        if boards is not None and board not in boards:
            continue
        image = read(name)
        if image is None:
            problems.append(Problem("OTA-FETCH", f"{name} could not be read"))
            continue
        if not image:
            problems.append(Problem("OTA-ASSET-MISSING", f"{name} is empty"))
            continue
        digest = sha256_hex(image)
        # the hash file
        hash_name = name + ".sha256"
        if hash_name not in names:
            problems.append(Problem("OTA-ASSET-MISSING", f"{hash_name} is not in the release"))
        else:
            raw = read(hash_name)
            if raw is None:
                problems.append(Problem("OTA-FETCH", f"{hash_name} could not be read"))
            else:
                taken = published_hash(raw.decode("utf-8", errors="replace"))
                if not taken:
                    problems.append(Problem("OTA-HASH-FORMAT", f"{hash_name} does not start with 64 hexadecimal digits followed by a blank (a node takes no hash from it)"))
                elif taken != digest:
                    problems.append(Problem("OTA-HASH-MISMATCH", f"{hash_name} says {taken[:12]}... and {name} is {digest[:12]}..."))
        # the signature of the manifest
        sig_name = name + ".sig2"
        signature = ""
        if sig_name not in names:
            problems.append(Problem("OTA-ASSET-MISSING", f"{sig_name} is not in the release"))
        else:
            raw = read(sig_name)
            if raw is None:
                problems.append(Problem("OTA-FETCH", f"{sig_name} could not be read"))
            else:
                signature = raw.decode("ascii", errors="replace").strip()
                if not HEX_SIGNATURE.fullmatch(signature):
                    problems.append(Problem("OTA-SIG-FORMAT", f"{sig_name} is not 128 lower-case hexadecimal digits"))
                    signature = ""
        # what the image says it is
        described_version = version
        try:
            project_of_image, version_of_image = release_tool.describe_bytes(image)
        except release_tool.ReleaseError as error:  # not an application image
            problems.append(Problem("OTA-IMAGE", f"{name}: {error}"))
            continue
        if project_of_image != prefix:
            problems.append(Problem("OTA-IMAGE", f"{name} says it is the project {project_of_image}, not {prefix}: a node refuses it (other_program)"))
        if version is not None and version_of_image != version:
            problems.append(Problem("OTA-IMAGE", f"{name} says it is version {version_of_image} and the release is {version}"))
        described_version = version_of_image
        # the signature against the key the firmware trusts
        if verify_signature and signature and not signature_is_placeholder:
            if public_key is None:
                problems.append(Problem("OTA-SIG-BAD", "the key the firmware trusts could not be read, so the signature cannot be verified"))
            elif described_version is None:
                problems.append(Problem("OTA-SIG-BAD", "the version is not known, so the signature cannot be verified"))
            elif not verify_manifest_signature(public_key, signature, manifest_message(prefix, board, described_version, digest)):
                problems.append(Problem("OTA-SIG-BAD", f"{sig_name} is not a valid signature of {prefix}|{board}|{described_version}|{digest[:12]}... by the key the firmware trusts: a node refuses it (bad_signature)"))
    return problems


# ---- reading as a node does ---------------------------------------------------------------------------------------------------------


class _NodeRedirects(urllib.request.HTTPRedirectHandler):
    """Follows at most three redirects, https only and only to the hosts a node follows (core/release_check.hpp)."""

    def __init__(self) -> None:
        self.hops = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        self.hops += 1
        host = urllib.parse.urlparse(newurl)
        if self.hops > MAX_REDIRECTS or host.scheme != "https" or host.hostname not in ALLOWED_HOSTS or host.port not in (None, 443) or host.username:
            raise urllib.error.HTTPError(newurl, code, f"a node does not follow this redirect ({newurl.split('?')[0]})", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_public(url: str, *, token: str | None = None, timeout: float = 60.0) -> bytes:
    """The bytes at an address, read as a node reads them: no sign-in (the token, if any, goes only to the API of GitHub), a plain name, few redirects, GitHub's hosts only."""
    request = urllib.request.Request(url, headers={"User-Agent": "armor-ota-check"})
    if token and url.startswith("https://api.github.com/"):
        request.add_header("Authorization", "Bearer " + token)
        request.add_header("Accept", "application/vnd.github+json")
    opener = urllib.request.build_opener(_NodeRedirects())
    with opener.open(request, timeout=timeout) as answer:
        return answer.read()


def check_release(repo: str, tag: str, prefix: str, *, boards: list[str] | None = None, source: Path | None = None, verify_signature: bool = False,
                  fetch: Callable[[str], bytes] | None = None, wait_s: float = 0.0, interval_s: float = 30.0, sleep: Callable[[float], None] = time.sleep,
                  clock: Callable[[], float] = time.monotonic) -> list[Problem]:
    """The release ``tag`` ("latest" for the one a node finds) of ``repo`` ("owner/name"), read by its public addresses.

    A release is published a moment before its files finish uploading: while the only problems are files that are not there yet (or cannot be read yet), the release is read
    again every ``interval_s`` seconds for up to ``wait_s`` seconds. Any other problem is reported at once."""
    deadline = clock() + wait_s
    while True:
        problems = _check_release_once(repo, tag, prefix, boards=boards, source=source, verify_signature=verify_signature, fetch=fetch)
        if not problems or any(p.code not in ("OTA-ASSET-MISSING", "OTA-FETCH") for p in problems) or clock() >= deadline:
            return problems
        print(f"  not complete yet ({len(problems)} file(s) missing); reading again in {interval_s:.0f} s", file=sys.stderr)
        sleep(interval_s)


def _check_release_once(repo: str, tag: str, prefix: str, *, boards: list[str] | None, source: Path | None, verify_signature: bool, fetch: Callable[[str], bytes] | None) -> list[Problem]:
    token = os.environ.get("GITHUB_TOKEN") or None
    get = fetch or (lambda url: fetch_public(url, token=token))
    problems: list[Problem] = []
    api = f"https://api.github.com/repos/{repo}/releases/" + ("latest" if tag == "latest" else f"tags/{tag}")
    try:
        release = json.loads(get(api))
    except (urllib.error.URLError, OSError, ValueError) as error:
        return [Problem("OTA-FETCH", f"the release {tag} of {repo} could not be read ({error})")]
    real_tag = str(release.get("tag_name", ""))
    if release.get("draft") or release.get("prerelease") or not TAG_OF_A_VERSION.fullmatch(real_tag):
        problems.append(Problem("OTA-LATEST", f"the release {real_tag!r} is a draft or a pre-release, or its tag is not a plain version: a node does not offer it"))
    names = [str(a.get("name", "")) for a in release.get("assets", [])]

    def read(name: str) -> bytes | None:
        try:
            return get(f"https://github.com/{repo}/releases/download/{real_tag}/{name}")
        except (urllib.error.URLError, OSError) as error:
            print(f"  could not read {name}: {error}", file=sys.stderr)
            return None

    version = real_tag[1:] if real_tag.startswith("v") else real_tag
    key = trusted_key_of(source) if source is not None else None
    problems += check_assets(names, read, prefix, boards=boards, version=version, public_key=key, verify_signature=verify_signature)
    return problems


# ---- the build output, shaped as a release, before it is published ---------------------------------------------------------------------


def _simulated_signer(arguments: list[str], trusted: str) -> str:
    return trusted if arguments == ["--public"] else "0" * 128


def simulate(source: Path, images: Path) -> tuple[list[Problem], list[str]]:
    """The images a build made, turned into the files of a release, and read as a node reads them against the names the firmware builds.

    The signature is a placeholder (the owner signs locally), so only its shape is checked here. Returns the problems and the lines that say what was done."""
    manifest = json.loads((source / "armor.project.json").read_text(encoding="utf-8"))
    name, version = str(manifest["name"]), str(manifest["version"])
    prefix = prefix_of_firmware(source)
    notes: list[str] = []
    if prefix is None:
        return [Problem("OTA-NAME", "the firmware has no name for its images (no kAssetPrefix and no address it builds): nothing to compare the build with")], notes
    kind = name.removeprefix("ARMOR-NODE-").removeprefix("ARMOR-").lower()
    expected_prefix = SOLAR_SCREEN_PREFIX if prefix == SOLAR_SCREEN_PREFIX else f"armor_{kind.replace('-', '_')}"
    problems: list[Problem] = []
    if prefix != expected_prefix:
        problems.append(Problem("OTA-NAME", f"the firmware looks for {prefix}-<board>.bin and the release of {name} is named {expected_prefix}-<board>.bin"))
    with tempfile.TemporaryDirectory(prefix="ota_sim_") as scratch:
        out = Path(scratch) / "release"
        out.mkdir()
        tool = release_firmware()
        if prefix == SOLAR_SCREEN_PREFIX:
            # the screen's build names its images armor-solar-hmi-<version>-<variant>-app.bin and the firmware calls the board jc1060-<variant>
            built = sorted(images.glob(f"armor-solar-hmi-{version}-*-app.bin"))
            for image in built:
                variant = image.name[len(f"armor-solar-hmi-{version}-"):-len("-app.bin")]
                asset = out / f"{prefix}-{SOLAR_SCREEN_BOARD_PREFIX}{variant}.bin"
                shutil.copyfile(image, asset)
                (out / (asset.name + ".sha256")).write_text(f"{sha256_hex(asset.read_bytes())}  {asset.name}\n", encoding="ascii", newline="\n")
                (out / (asset.name + ".sig2")).write_text("0" * 128 + "\n", encoding="ascii", newline="\n")
        else:
            trusted = trusted_key_of(source) or tool.public_key_in_firmware()
            try:
                tool.build_release(source, images, out, lambda a: _simulated_signer(a, trusted), trusted_key=trusted, unchecked=True)
            except tool.ReleaseError as error:
                problems.append(Problem("OTA-IMAGE", f"the release tool refuses the build: {error}"))
        files = sorted(p.name for p in out.iterdir())
        notes.append(f"the build makes {len([f for f in files if f.endswith('.bin')])} release image(s): " + ", ".join(f for f in files if f.endswith(".bin")))
        boards = sorted(m.group(1) for m in (re.fullmatch(re.escape(prefix) + "-(" + BOARD + r")\.bin", f) for f in files) if m)
        problems += check_assets(files, lambda n: (out / n).read_bytes() if (out / n).is_file() else None, prefix, boards=boards or None, version=version,
                                 signature_is_placeholder=True)
        if not boards and not any(p.code == "OTA-ASSET-MISSING" for p in problems):
            problems.append(Problem("OTA-ASSET-MISSING", f"the build made no image named {prefix}-<board>.bin"))
    return problems, notes


def report(problems: list[Problem], label: str) -> int:
    for problem in problems:
        print(f"FAIL {problem}")
    print(f"OTA_ASSETS={'FAIL' if problems else 'PASS'} {label}")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)
    one = sub.add_parser("simulate", help="the output of a build, shaped as a release, before it is published")
    one.add_argument("--source", type=Path, required=True, help="the repository of the firmware (its sources say what names the firmware builds)")
    one.add_argument("--images", type=Path, required=True, help="the folder with what the build made")
    two = sub.add_parser("dir", help="the files of a release in a folder")
    two.add_argument("folder", type=Path)
    three = sub.add_parser("release", help="a published release, read by its public addresses")
    three.add_argument("--repo", required=True, help="owner/name")
    three.add_argument("--tag", default="latest", help='a tag, or "latest" for the release a node finds (default)')
    three.add_argument("--wait", type=float, default=0.0, metavar="SECONDS", help="keep reading again for up to this long while the files of a release that was just published are not all there")
    for both in (two, three):
        both.add_argument("--prefix", help="the start of the image names (default: read from --source)")
        both.add_argument("--boards", help="the boards that must be there, separated by commas")
        both.add_argument("--source", type=Path, help="the repository of the firmware: the prefix and the trusted key are read from it")
        both.add_argument("--verify-signature", action="store_true", help="verify the signature of the manifest against the key of the firmware (needs the cryptography package)")
    args = parser.parse_args(argv)
    if args.mode == "simulate":
        problems, notes = simulate(args.source, args.images)
        for note in notes:
            print(note)
        return report(problems, f"simulated release of {args.source.name}")
    prefix = args.prefix or (prefix_of_firmware(args.source) if args.source else None)
    if not prefix:
        print("OTA_ASSETS=FAIL give --prefix or a --source whose firmware names its images", file=sys.stderr)
        return 2
    boards = [b for b in (args.boards or "").split(",") if b] or None
    key = trusted_key_of(args.source) if args.source else None
    if args.verify_signature and key is None:
        print("OTA_ASSETS=FAIL --verify-signature needs --source with the fw_trust.hpp of the firmware", file=sys.stderr)
        return 2
    if args.mode == "dir":
        names = sorted(p.name for p in args.folder.iterdir())
        found = check_assets(names, lambda n: (args.folder / n).read_bytes() if (args.folder / n).is_file() else None, prefix, boards=boards, public_key=key,
                             verify_signature=args.verify_signature)
        return report(found, str(args.folder))
    found = check_release(args.repo, args.tag, prefix, boards=boards, source=args.source, verify_signature=args.verify_signature, wait_s=args.wait)
    return report(found, f"{args.repo} {args.tag}")


if __name__ == "__main__":
    raise SystemExit(main())
