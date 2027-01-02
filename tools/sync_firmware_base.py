#!/usr/bin/env python3
"""
*****************************************************************************
* A.R.M.O.R. - sync_firmware_base.py
* Keeps the part of the field-node firmware that the node projects share (the
* network, the settings store, the panel's server, the Bluetooth channel, the
* log, the certificate, the JSON reader...) identical in every one of them.
* Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
* GPL-3.0-or-later - see LICENSE
*****************************************************************************

The node projects (ARMOR-NODE-RADAR, ARMOR-NODE-SOLAR, ARMOR-NODE-ELECTRICAL, ARMOR-NODE-ALARM, ARMOR-NODE-HMI) grew from one base, and a fix made in one used to have to be made in each. The files
they share are kept here, once, in `firmware_base/`, with the name of the project written as placeholders; this tool writes them into every project that uses
them, and `check` says when a copy has drifted (a fix made in one project only). A project keeps its own copy in its own tree, so each builds on its own, exactly as
before: nothing is shared at build time.

    python tools/sync_firmware_base.py check     # exit 1 when a copy differs from the base (used by ARMOR-DOCS/tools/check_all.sh)
    python tools/sync_firmware_base.py sync      # write the base into every project that uses each file
    python tools/sync_firmware_base.py import    # (re)make the base from the projects' current files: what is identical in two or more of them becomes shared
    python tools/sync_firmware_base.py reviewed  # note that the projects' own copies of shared files have been compared with the base as it is now
    python tools/sync_firmware_base.py status    # which file goes where

`sync` writes `firmware_base.lock` in every node with the version of the base and the hash of each copy it wrote, so `check` tells a node that is only behind (its copies are the ones it was given: PENDING)
from one whose copy was edited or deleted (FAIL). `import` starts from the manifest it has and never takes an entry or a target away; taking one out is an edit of the manifest by a person. A node that keeps
its own version of a file the others share is named by `check` when that file of the base changes (`review:`), until `reviewed` is run.

The project's name appears in a shared file in four forms, each with a placeholder: ARMOR-NODE-SOLAR (@PROJECT@), armor-solar (@project-@), armor_solar (@project_@) and solar
(@kind@). A file that says something else in one project than in the others (a route of the panel, a topic of the broker) is not shared: it stays the project's own.

`import` makes the base on its own: for each file it tries the text as it is (apart from the three unambiguous forms of the name) and the text with the short name turned into @kind@,
and takes whichever makes more projects agree. The short name is a plain word ("solar", "alarm") that a comment may use about ANOTHER node ("the electrical node and the alarm node"),
and turning every one into @kind@ made two identical files differ. When a file needs @kind@ in some places and the plain word in others, write the base by hand: `import` keeps a
base file that has an @kind@ written by hand (it says so) and `sync` and `check` use it as it is. A file that is almost the same in two projects but not shared is listed as a near miss.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BASE_DIR = HERE.parent / "firmware_base"
MANIFEST = BASE_DIR / "manifest.json"
ROOT = HERE.parent.parent                 # the folder that holds the ARMOR repositories

# project -> (ARMOR-X, armor-x, armor_x, x); the forms in this order become the placeholders below
PROJECTS = {
    "ARMOR-NODE-SOLAR": ("ARMOR-NODE-SOLAR", "armor-solar", "armor_solar", "solar"),
    "ARMOR-NODE-ELECTRICAL": ("ARMOR-NODE-ELECTRICAL", "armor-electrical", "armor_electrical", "electrical"),
    "ARMOR-NODE-RADAR": ("ARMOR-NODE-RADAR", "armor-radar", "armor_radar", "radar"),
    "ARMOR-NODE-HMI": ("ARMOR-NODE-HMI", "armor-hmi", "armor_hmi", "hmi"),
    "ARMOR-NODE-ALARM": ("ARMOR-NODE-ALARM", "armor-alarm", "armor_alarm", "alarm"),
}
PLACEHOLDERS = ("@PROJECT@", "@project-@", "@project_@", "@kind@")

# The files worth trying to share, by their place in ARMOR-NODE-SOLAR (a project keeps its `core/` under `main/core/` in ARMOR-NODE-RADAR).
CANDIDATES = [
    "main/board_ethernet.cpp", "main/board_ethernet.hpp", "main/entropy.cpp", "main/entropy.hpp", "main/log_buffer.cpp", "main/log_buffer.hpp",
    "core/node_settings.hpp", "core/config_common.hpp", "core/io_config.hpp", "core/base_board.hpp", "core/relay_bank.hpp", "core/relay_remote.hpp", "core/zigbee_bridge.hpp", "main/relay_outputs.cpp", "main/relay_outputs.hpp", "main/zigbee_bridge.cpp", "main/zigbee_bridge.hpp", "main/github_update.cpp", "main/github_update.hpp", "core/semver.hpp", "core/slot_trust.hpp", "core/release_assets.hpp", "core/mqtt_topic.hpp", "tests/test_release.cpp", "main/mqtt_link.cpp", "main/mqtt_link.hpp", "main/network.cpp", "main/network.hpp", "main/node_store.cpp", "main/node_store.hpp",
    "main/tls_cert.cpp", "main/tls_cert.hpp", "main/web_server.cpp", "main/web_server.hpp", "main/ble_provision.cpp", "main/ble_provision.hpp",
    "main/api_shared.cpp", "main/api_shared.hpp", "main/Kconfig.projbuild",
    "core/auth.hpp", "core/sensitive_lock.hpp", "core/admin_sources.hpp", "core/net_text.hpp", "core/netplan.hpp", "core/node_id.hpp", "core/web_policy.hpp", "core/json.hpp", "core/stored_load.hpp", "core/ble_frame.hpp", "core/ble_dispatch.hpp",
    "core/board_s3.hpp", "core/secret_seal.hpp", "main/secret_vault.cpp", "main/secret_vault.hpp", "core/memory_budget.hpp", "main/psram_mem.cpp", "main/psram_mem.hpp", "core/backoff.hpp", "core/improv.hpp", "core/task_health.hpp", "core/central_link.hpp", "core/armor_wire.hpp", "tests/test_wire.cpp", "tests/test_wire_full.cpp",
    "main/task_health.cpp", "main/task_health.hpp", "main/improv_serial.cpp", "main/improv_serial.hpp", "tests/test_base.cpp", "tests/test_central.cpp", "tests/test_shared.cpp", "tests/test_shared_more.cpp", "tests/test_shared_node.cpp",
    "panel/index.html", "panel/style.css", "tools/pack_panel.py", "tools/build_node.sh", "tests/check_login_panel.mjs",
    "core/slow_req.hpp", "main/req_watch.cpp", "main/req_watch.hpp",
    "core/gateway_rescue.hpp", "main/gateway_rescue.cpp", "main/gateway_rescue.hpp", "core/task_beat.hpp",
    "partitions.csv", "sdkconfig.defaults", "sdkconfig.board.s3-wifi", "sdkconfig.board.s3-eth",
    # the board of the touch screens of the family (ESP32-P4)
    "components/p4_board/CMakeLists.txt", "components/p4_board/Kconfig", "components/p4_board/idf_component.yml", "components/p4_board/include/board_p4_jc1060.h", "components/p4_board/include/p4_board.h", "components/p4_board/p4_board.c", "components/p4_board/panel_init_new.h",
]


def project_path(project: str, candidate: str) -> str:
    """Where a project keeps a candidate file: ARMOR-NODE-RADAR has its `core/` inside `main/`."""
    if project == "ARMOR-NODE-RADAR" and candidate.startswith("core/"):
        return "main/" + candidate
    return candidate


def to_base(text: str, project: str, short_name: bool = True) -> str:
    """A project's file with its name turned into placeholders (line endings as LF). `short_name` False leaves the plain word ("solar") as it is: only the three unambiguous forms."""
    text = text.replace("\r\n", "\n")
    for form, placeholder in list(zip(PROJECTS[project], PLACEHOLDERS, strict=True))[: 4 if short_name else 3]:
        text = text.replace(form, placeholder)
    return text


def from_base(text: str, project: str) -> str:
    for form, placeholder in zip(PROJECTS[project], PLACEHOLDERS, strict=True):
        text = text.replace(placeholder, form)
    return text


def read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def write_like(path: Path, text: str) -> None:
    """Write `text` (LF) to `path`, keeping the file's own line endings (a Windows checkout has CRLF)."""
    crlf = path.exists() and b"\r\n" in path.read_bytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))


def write_all(changes: list[tuple[Path, str, str]]) -> None:
    """Every file is first written whole beside its place, and only then moved there: a full disk or a file that cannot be written leaves every node as it was."""
    staged: list[tuple[Path, Path]] = []
    try:
        for path, text, _ in changes:
            temporary = path.with_name(path.name + ".sync-tmp")
            crlf = path.exists() and b"\r\n" in path.read_bytes()
            path.parent.mkdir(parents=True, exist_ok=True)
            staged.append((temporary, path))
            temporary.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
        for temporary, path in staged:
            temporary.replace(path)
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {"files": {}}


def do_import(root: Path) -> int:
    """Makes the base: a candidate that is identical (once the name is turned into placeholders) in two or more projects is shared by exactly those. What the manifest already shares stays shared: an import
    can add a file or a target and take the projects' text, never drop one."""
    known: dict[str, dict[str, Any]] = load_manifest()["files"]
    gone = sorted({project for entry in known.values() for project in entry["targets"] if not (root / project).is_dir()})
    if gone:
        print(f"FIRMWARE_BASE=FAIL not imported: {', '.join(gone)} not found under {root}; every project the manifest writes to must be there")
        return 1
    files: dict[str, dict[str, Any]] = dict(known)
    for candidate in CANDIDATES:
        entry = known.get(candidate)
        if entry is not None and entry.get("by_hand") and (BASE_DIR / candidate).is_file():
            continue   # shared on purpose, even while one project uses it: only a person changes it
        existing = BASE_DIR / candidate
        if entry is not None and existing.is_file() and "@kind@" in read_text(existing):
            # written by hand with the plain word where it is another node's and @kind@ where it is the project's own: import cannot make it again, so it keeps it
            print(f"kept, its @kind@ was written by hand: {candidate}")
            continue
        sources: dict[str, str] = {}
        for project in PROJECTS:
            path = root / project / project_path(project, candidate)
            if path.is_file():
                sources[project] = read_text(path)
        wanted = [project for project in PROJECTS if entry is not None and project in entry["targets"]]
        best = None
        for short_name in (False, True):   # the text as it is first: on a tie it wins, because nothing in it is guessed
            groups: dict[str, list[str]] = {}
            for project, text in sources.items():
                groups.setdefault(to_base(text, project, short_name), []).append(project)
            if entry is not None:
                groups = {content: projects for content, projects in groups.items() if set(wanted) <= set(projects)}   # the text of all the projects that share it, or none
            grouped = max(groups.items(), key=lambda item: (len(item[1]), "ARMOR-NODE-SOLAR" in item[1]), default=None)
            if grouped is not None and (best is None or len(grouped[1]) > len(best[1])):
                best = grouped
        if best is None or (entry is None and len(best[1]) < 2):
            if entry is not None:
                print(f"kept, its copies differ from each other: {candidate}")
            continue
        content, projects = best
        target = BASE_DIR / candidate
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or read_text(target).replace("\r\n", "\n") != content:
            target.write_bytes(content.encode("utf-8"))
        targets = dict(entry["targets"]) if entry is not None else {}
        targets.update({project: project_path(project, candidate) for project in PROJECTS if project in projects and project not in targets})
        files[candidate] = {**(entry or {}), "targets": targets}
    MANIFEST.write_text(json.dumps({"files": files}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for stale in sorted(p for p in BASE_DIR.rglob("*") if p.is_file() and p != MANIFEST and "_unshared" not in p.relative_to(BASE_DIR).parts and str(p.relative_to(BASE_DIR)).replace("\\", "/") not in files):
        print(f"not shared any more, left in place: {stale.relative_to(BASE_DIR)}")
    print(f"{len(files)} files shared ({sum(len(v['targets']) for v in files.values())} copies)")
    for candidate, projects in near_misses(root, files):
        print(f"near miss, not shared: {candidate} ({', '.join(projects)} differ in a few lines)")
    return 0


def near_misses(root: Path, shared: dict) -> list[tuple[str, list[str]]]:
    """Candidates that are not shared although two projects have them with almost the same text (at most 12 lines apart): the kind of file that used to leave the base without a word."""
    import difflib
    out: list[tuple[str, list[str]]] = []
    for candidate in CANDIDATES:
        if candidate in shared:
            continue
        texts = {project: to_base(read_text(root / project / project_path(project, candidate)), project, False).split("\n")
                 for project in PROJECTS if (root / project / project_path(project, candidate)).is_file()}
        names = sorted(texts)
        for index, first in enumerate(names):
            for second in names[index + 1:]:
                changed = sum(1 for line in difflib.unified_diff(texts[first], texts[second], lineterm="", n=0) if line[:1] in "+-" and line[:3] not in ("+++", "---"))
                if 0 < changed <= 24:
                    out.append((candidate, [first.removeprefix("ARMOR-NODE-").removeprefix("ARMOR-"), second.removeprefix("ARMOR-NODE-").removeprefix("ARMOR-")]))
    return out


LOCK_NAME = "firmware_base.lock"   # in the root of each node: the version of the base that its copies were last synchronised with


def base_version() -> str:
    """The version of the base: a hash of the manifest and of every file of the base (line endings as LF). It changes whenever the base changes."""
    digest = hashlib.sha256()
    manifest = load_manifest()["files"]
    for candidate in sorted(manifest):
        digest.update(candidate.encode("utf-8") + b"\0")
        digest.update(read_text(BASE_DIR / candidate).replace("\r\n", "\n").encode("utf-8") + b"\0")
        digest.update(json.dumps(manifest[candidate]["targets"], sort_keys=True).encode("utf-8") + b"\0")
    return digest.hexdigest()[:16]


def text_hash(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()[:16]


def read_lock(root: Path, project: str) -> dict[str, Any] | None:
    """What a node says it was synchronised with, or None when it has no lock file."""
    path = root / project / LOCK_NAME
    if not path.is_file():
        return None
    try:
        lock = json.loads(read_text(path))
    except ValueError:
        return None
    return lock if isinstance(lock, dict) and isinstance(lock.get("base"), str) else None


def recorded_version(root: Path, project: str) -> str | None:
    """The version of the base that a node says it was synchronised with, or None when it has no lock file."""
    lock = read_lock(root, project)
    return None if lock is None else lock["base"]


def drift_items(root: Path) -> list[tuple[str, str, str]]:
    """The copies that differ from the base, as (project, path in the project, 'project: path ...')."""
    out: list[tuple[str, str, str]] = []
    for candidate, entry in load_manifest()["files"].items():
        base = read_text(BASE_DIR / candidate).replace("\r\n", "\n")   # the base is LF whatever the editor did
        for project, relative in entry["targets"].items():
            path = root / project / relative
            if not path.is_file():
                out.append((project, relative, f"{project}: {relative} is missing"))
            elif read_text(path).replace("\r\n", "\n") != from_base(base, project):
                out.append((project, relative, f"{project}: {relative} differs from the base"))
    return out


def drift(root: Path) -> list[str]:
    """The copies that differ from the base, as 'project: path'."""
    return [text for _, _, text in drift_items(root)]


def classify_drift(root: Path) -> tuple[list[str], list[str]]:
    """(broken, pending). The base and the nodes are pushed one after the other, so for a while a node holds the copies of another version. That is pending only while each copy is the very one the lock of
    the node says it was given: a copy that was edited or deleted since is broken, whatever version the lock names. So is any difference in a node that says it is on THIS version, or that has no lock file.
    (A lock written before it held the hashes cannot tell an edit apart: a difference there is pending, a missing file is broken.)"""
    version = base_version()
    broken: list[str] = []
    pending: list[str] = []
    for project, relative, text in drift_items(root):
        lock = read_lock(root, project)
        if lock is None:
            broken.append(text + f" and has no {LOCK_NAME}")
            continue
        if lock["base"] == version:
            broken.append(text)
            continue
        path = root / project / relative
        given = lock.get("files")
        if isinstance(given, dict):
            fine = relative not in given or (path.is_file() and text_hash(read_text(path)) == given[relative])
        else:
            fine = path.is_file()
        if fine:
            pending.append(f"{text} (the node was synchronised with base {lock['base']}, this is {version})")
        else:
            broken.append(text + f" and is not what the node was given (base {lock['base']})")
    return broken, pending


def own_copies(root: Path) -> list[tuple[str, str, str]]:
    """The files a project keeps its own version of although the base shares them with others, as (candidate, project, path in the project)."""
    out: list[tuple[str, str, str]] = []
    for candidate, entry in load_manifest()["files"].items():
        for project in PROJECTS:
            relative = project_path(project, candidate)
            if project not in entry["targets"] and (root / project / relative).is_file():
                out.append((candidate, project, relative))
    return out


def unreviewed(root: Path) -> list[str]:
    """The own copies whose file of the base changed since somebody last compared them: a fix made in the base does not reach them by itself."""
    manifest = load_manifest()["files"]
    out: list[str] = []
    for candidate, project, relative in own_copies(root):
        if manifest[candidate].get("own", {}).get(project) != text_hash(read_text(BASE_DIR / candidate)):
            out.append(f"{project} keeps its own {relative} and the base file changed since it was last compared")
    return out


def do_reviewed(root: Path) -> int:
    manifest = load_manifest()
    for entry in manifest["files"].values():
        entry.pop("own", None)
    for candidate, project, _ in own_copies(root):
        manifest["files"][candidate].setdefault("own", {})[project] = text_hash(read_text(BASE_DIR / candidate))
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(own_copies(root))} own copies noted as compared with the base")
    return 0


def settings_fields(root: Path) -> list[str]:
    """The settings that the shared code reads (`settings.improv`, `s.retry_wifi_first_ms`...) but that a node's own configuration does not declare: a node whose host tests pass can still fail to
    compile its firmware when the base reads a member that its configuration lacks (the host tests do not build main/)."""
    pattern = re.compile(r"\b(?:settings|s)(?:\.|->)(improv|retry_[a-z_]+)\b")
    wanted: set[str] = set()
    for path in (BASE_DIR / "main").glob("*.cpp"):
        wanted.update(pattern.findall(read_text(path)))
    out: list[str] = []
    for project in PROJECTS:
        folder = root / project
        if not folder.is_dir():
            continue
        declared = ""
        for header in list(folder.glob("core/*.hpp")) + list(folder.glob("main/core/*.hpp")):
            text = read_text(header)
            if re.search(r"\bstruct (Node)?Settings\b", text):
                declared += text
        for name in sorted(wanted):
            if declared and not re.search(rf"\b{name}\b", declared):
                out.append(f"{project}: the shared code reads the setting {name} and the configuration of the node does not declare it")
    return out


def do_check(root: Path) -> int:
    broken, pending = classify_drift(root)
    problems = broken + settings_fields(root)
    for line in problems:
        print(line)
    for line in pending:
        print("pending: " + line)
    for line in unreviewed(root):
        print("review: " + line)
    manifest = load_manifest()["files"]
    if pending and not problems:
        projects = sorted({line.split(":", 1)[0] for line in pending})
        print(f"FIRMWARE_BASE=PENDING {len(pending)} copies of {len(projects)} node(s) are still on another version of the base ({', '.join(projects)}): run `sync` and push them; not a failure while the nodes say so")
        return 0
    if problems:
        print(f"FIRMWARE_BASE=FAIL {len(problems)} copies drifted (make the change in ARMOR-COMMON/firmware_base and run `sync`, or `import` to take the projects' files as they are)")
        return 1
    print(f"FIRMWARE_BASE=PASS {len(manifest)} shared files, {sum(len(v['targets']) for v in manifest.values())} copies identical to the base")
    return 0


def sync_refusals(root: Path, force: bool) -> list[str]:
    """Why nothing may be written: a project that is not there, or (without `force`) a copy that somebody edited since the node was given it."""
    manifest = load_manifest()["files"]
    projects = sorted({project for entry in manifest.values() for project in entry["targets"]})
    missing = [f"{project}: the project is not under {root}" for project in projects if not (root / project).is_dir()]
    if missing or force:
        return missing
    edited = []
    for candidate, entry in manifest.items():
        base = read_text(BASE_DIR / candidate).replace("\r\n", "\n")
        for project, relative in entry["targets"].items():
            lock = read_lock(root, project)
            given = (lock or {}).get("files")
            path = root / project / relative
            if not isinstance(given, dict) or relative not in given or not path.is_file():
                continue
            current = read_text(path).replace("\r\n", "\n")
            if current != from_base(base, project) and text_hash(current) != given[relative]:
                edited.append(f"{project}: {relative} was edited since the last sync (take the change into the base, or run `sync --force` to write over it)")
    return edited


def do_sync(root: Path, force: bool = False) -> int:
    refusals = sync_refusals(root, force)
    if refusals:
        for line in refusals:
            print(line)
        print("FIRMWARE_BASE=FAIL nothing was written")
        return 1
    changes: list[tuple[Path, str, str]] = []
    for candidate, entry in load_manifest()["files"].items():
        base = read_text(BASE_DIR / candidate).replace("\r\n", "\n")   # the base is LF whatever the editor did
        for project, relative in entry["targets"].items():
            path = root / project / relative
            wanted = from_base(base, project)
            if not path.is_file() or read_text(path).replace("\r\n", "\n") != wanted:
                changes.append((path, wanted, f"{project}/{relative}"))
    write_all(changes)
    for _, _, label in changes:
        print(f"written: {label}")
    written = len(changes)
    version = base_version()
    manifest = load_manifest()["files"]
    for project in sorted({project for entry in manifest.values() for project in entry["targets"]}):   # every node says which version of the base it holds now, and which copies it was given
        lock = root / project / LOCK_NAME
        given = {entry["targets"][project]: text_hash(from_base(read_text(BASE_DIR / candidate).replace("\r\n", "\n"), project))
                 for candidate, entry in manifest.items() if project in entry["targets"]}
        text = json.dumps({"base": version, "files": dict(sorted(given.items()))}, indent=2) + "\n"
        if not lock.is_file() or read_text(lock).replace("\r\n", "\n") != text:
            write_like(lock, text)
            print(f"written: {project}/{LOCK_NAME} (base {version})")
    print(f"{written} copies written")
    return 0


def do_status() -> int:
    for candidate, entry in load_manifest()["files"].items():
        print(f"{candidate:32} {', '.join(p.removeprefix('ARMOR-NODE-').removeprefix('ARMOR-') for p in entry['targets'])}")
    own = [c for c in CANDIDATES if c not in load_manifest()["files"]]
    print("\nnot shared (each project's own): " + ", ".join(own))
    for candidate, projects in near_misses(ROOT, load_manifest()["files"]):
        print(f"near miss: {candidate} ({', '.join(projects)} differ in a few lines)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["check", "sync", "import", "reviewed", "status"])
    parser.add_argument("--root", type=Path, default=ROOT, help="the folder that holds the ARMOR repositories (default: the parent of ARMOR-COMMON)")
    parser.add_argument("--force", action="store_true", help="sync: write over a copy that was edited in a node since the last sync")
    args = parser.parse_args(argv)
    return {"check": lambda: do_check(args.root), "sync": lambda: do_sync(args.root, args.force), "import": lambda: do_import(args.root), "reviewed": lambda: do_reviewed(args.root), "status": do_status}[args.command]()


if __name__ == "__main__":
    sys.exit(main())
