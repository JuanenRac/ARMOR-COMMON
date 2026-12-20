#!/usr/bin/env python3
"""
*****************************************************************************
* A.R.M.O.R. - solar_protocols_parity.py
* Keeps the three copies of the solar protocol catalogue the same as the
* original (src/armor_common/solar_protocols.json).
* Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
* GPL-3.0-or-later - see LICENSE
*****************************************************************************

The catalogue is written once, here. Three repositories carry a copy in their own language:

    ARMOR-SERVER      src/solar_protocols.ts      the whole document (every key, every value)
    ARMOR-STUDIO      src/solarProtocols.ts       id, port kind, dialect, baud, message and evidence level of each entry
    ARMOR-NODE-SOLAR  core/solar_protocols.hpp    id, port kind, dialect, baud and message of each entry

    python tools/solar_protocols_parity.py check    # exit 1 when a copy that is next to this repository differs from the original

A copy that has an id the original lacks, lacks an id the original has, or says a different value for one of the fields it carries is reported by name. A repository that is not checked out
next to this one is skipped with a note, unless ARMOR_REQUIRE_SIBLINGS=1 (the CI of this repository), where it is a failure.
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "src" / "armor_common" / "solar_protocols.json"
ROOT = HERE.parent.parent

# the fields every copy carries, in the order they are compared: (id, port kind, dialect, baud, message)
Row = tuple[str, str, int, str]
FIELDS = ("port_kind", "dialect", "baud", "message")

SERVER_COPY = ("ARMOR-SERVER", "src/solar_protocols.ts")
STUDIO_COPY = ("ARMOR-STUDIO", "src/solarProtocols.ts")
NODE_COPY = ("ARMOR-NODE-SOLAR", "core/solar_protocols.hpp")

STUDIO_ROW = re.compile(r'\{\s*id:\s*"([a-z0-9-]+)",\s*port_kind:\s*"([a-z0-9-]*)",\s*dialect:\s*"([a-z0-9-]*)",\s*baud:\s*(\d+),\s*message:\s*"(inverter|battery)"')
STUDIO_EVIDENCE = re.compile(r'evidence:\s*\{\s*level:\s*"([a-z_]+)"')
NODE_ROW = re.compile(r'\{"([a-z0-9-]+)", "([a-z0-9-]*)", "([a-z0-9-]*)", (\d+), "(inverter|battery)"\}')


def original(path: Path = SOURCE) -> dict[str, dict]:
    """The protocols of the shared catalogue by id."""
    return {p["id"]: p for p in json.loads(path.read_text(encoding="utf-8"))["protocols"]}


def _row(entry: dict) -> Row:
    return (entry["port_kind"], entry["dialect"], int(entry["baud"]), entry["message"])


def server_rows(text: str) -> dict[str, dict]:
    """The whole document of ARMOR-SERVER's copy, by protocol id."""
    start = text.index("{", text.index("SOLAR_PROTOCOLS"))
    document, _ = json.JSONDecoder().raw_decode(text[start:])
    return {p["id"]: p for p in document["protocols"]}


def studio_rows(text: str) -> dict[str, tuple[Row, str]]:
    """(row, evidence level) by id from ARMOR-STUDIO's table."""
    body = text[text.index("SOLAR_PROTOCOLS: readonly SolarProtocol[] = ["):]
    body = body[: body.index("\n];")]
    rows: dict[str, tuple[Row, str]] = {}
    for line in body.splitlines():
        match = STUDIO_ROW.search(line)
        if match:
            evidence = STUDIO_EVIDENCE.search(line)
            rows[match.group(1)] = ((match.group(2), match.group(3), int(match.group(4)), match.group(5)), evidence.group(1) if evidence else "")
    return rows


def node_rows(text: str) -> dict[str, Row]:
    return {m.group(1): (m.group(2), m.group(3), int(m.group(4)), m.group(5)) for m in NODE_ROW.finditer(text)}


def compare(name: str, wanted: dict[str, dict], found: dict[str, tuple[Row, str | None]]) -> list[str]:
    """Problems of a copy: ids it lacks, ids it adds and values that differ. `found` maps id to (row, evidence level or None when the copy has no evidence)."""
    problems = [f"{name}: lacks the protocol {pid!r} of the shared catalogue" for pid in wanted if pid not in found]
    problems += [f"{name}: has the protocol {pid!r}, which the shared catalogue does not" for pid in found if pid not in wanted]
    for pid, (row, level) in found.items():
        if pid not in wanted:
            continue
        entry = wanted[pid]
        if row != _row(entry):
            problems.append(f"{name}: {pid!r} is {row} but the shared catalogue says {_row(entry)} ({', '.join(FIELDS)})")
        if level is not None and level != entry["evidence"]["level"]:
            problems.append(f"{name}: {pid!r} has evidence {level!r} but the shared catalogue says {entry['evidence']['level']!r}")
    return problems


def check_server(wanted: dict[str, dict], text: str) -> list[str]:
    try:
        found = server_rows(text)
    except (ValueError, KeyError) as exc:
        return [f"{SERVER_COPY[0]}: {SERVER_COPY[1]} could not be read ({exc})"]
    problems = compare(SERVER_COPY[0], wanted, {pid: (_row(p), p["evidence"]["level"]) for pid, p in found.items()})
    problems += [f"{SERVER_COPY[0]}: {pid!r} differs from the shared catalogue in a field other than the line settings" for pid, p in found.items() if pid in wanted and p != wanted[pid]]
    return problems


def check_studio(wanted: dict[str, dict], text: str) -> list[str]:
    try:
        found = studio_rows(text)
    except ValueError:
        return [f"{STUDIO_COPY[0]}: the table of {STUDIO_COPY[1]} could not be found"]
    if len(found) < 10:
        return [f"{STUDIO_COPY[0]}: the table of {STUDIO_COPY[1]} could not be read ({len(found)} rows)"]
    return compare(STUDIO_COPY[0], wanted, {pid: (row, level) for pid, (row, level) in found.items()})


def check_node(wanted: dict[str, dict], text: str) -> list[str]:
    found = node_rows(text)
    if len(found) < 10:
        return [f"{NODE_COPY[0]}: the table of {NODE_COPY[1]} could not be read ({len(found)} rows)"]
    return compare(NODE_COPY[0], wanted, {pid: (row, None) for pid, row in found.items()})


CHECKS: tuple[tuple[tuple[str, str], Callable[[dict[str, dict], str], list[str]]], ...] = ((SERVER_COPY, check_server), (STUDIO_COPY, check_studio), (NODE_COPY, check_node))


def drift(root: Path = ROOT, source: Path = SOURCE, required: bool | frozenset[str] = False) -> tuple[list[str], list[str]]:
    """(the problems of the copies that are next to this repository, the notes about the ones that are not). With `required` True, or a set holding its repository, a copy that is not there is a problem."""
    wanted = original(source)
    problems: list[str] = []
    notes: list[str] = []
    for (repository, relative), check in CHECKS:
        file = root / repository / relative
        if not file.is_file():
            must = required is True or (required is not False and repository in required)
            (problems if must else notes).append(f"{repository}: {relative} is not next to this repository" + (" (ARMOR_REQUIRE_SIBLINGS is set)" if must else ""))
            continue
        problems += check(wanted, file.read_bytes().decode("utf-8").replace("\r\n", "\n"))
    return problems, notes


def main(argv: list[str]) -> int:
    if argv[1:] != ["check"]:
        print(__doc__)
        return 2
    problems, notes = drift(required=os.environ.get("ARMOR_REQUIRE_SIBLINGS") == "1")
    for note in notes:
        print(f"SOLAR_PROTOCOLS=SKIP {note}")
    for problem in problems:
        print(f"SOLAR_PROTOCOLS=FAIL {problem}")
    if problems:
        return 1
    print(f"SOLAR_PROTOCOLS=PASS {len(original())} protocols, {len(CHECKS) - len(notes)} of {len(CHECKS)} copies compared")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
