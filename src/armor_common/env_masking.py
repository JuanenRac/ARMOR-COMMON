"""Hiding the secrets of an environment file, and giving them back when the file is saved (the rules and the vectors are in ``env_masking.json``).

The reference of the program that holds the file (the maintenance agent), of the server that shows it and of the editor that saves it.
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>. GPL-3.0-or-later.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from importlib import resources
from typing import Any

# a line that names a value: `KEY=value`, also behind `export`, commented out or with spaces around the `=`
_LINE = re.compile(r"^(\s*(?:#+[ \t]*)?(?:export[ \t]+)?)([A-Za-z_][A-Za-z0-9_]*)([ \t]*=[ \t]*)(.*?)(\r?)$")
# everything between `://` and the last `@` before the next address of the value: the login, whatever characters it has
_AUTHORITY = re.compile(r"://((?:(?!://)\S)*)@")
_QUERY = re.compile(r"([?&](?:token|key|secret|password|pass)=)[^&\s]+", re.IGNORECASE)
_QUERY_EDITED = re.compile(r"([?&])(token|key|secret|password|pass)=\*\*\*", re.IGNORECASE)


@lru_cache(maxsize=None)
def rules() -> dict[str, Any]:
    """The rules and vectors (``env_masking.json``)."""
    return json.loads(resources.files("armor_common").joinpath("env_masking.json").read_text(encoding="utf-8"))


def _secret_key() -> re.Pattern[str]:
    return re.compile(rules()["secret_key_pattern"], re.IGNORECASE)


def _hidden_authority(login: str) -> str | None:
    """How a login is shown, or None when what stands before the `@` is not a login (the path of an address)."""
    if ":" in login:
        return login.split(":", 1)[0] + ":***"
    return None if not login or "/" in login or "?" in login or "#" in login else "***"


def hide_login(value: str) -> str:
    """An address that carries a login without the secret; any other value as it is."""
    def authority(match: re.Match[str]) -> str:
        hidden = _hidden_authority(match.group(1))
        return match.group(0) if hidden is None else f"://{hidden}@"

    return _QUERY.sub(lambda m: m.group(1) + "***", _AUTHORITY.sub(authority, value))


def _restore_login(edited: str, before: str) -> str:
    logins = [login for login in _AUTHORITY.findall(before) if _hidden_authority(login) is not None]
    used: set[int] = set()

    def authority(match: re.Match[str]) -> str:
        shown = match.group(1)
        if shown != "***" and not shown.endswith(":***"):
            return match.group(0)
        # the one of the same user name first, each original only once
        for index, login in enumerate(logins):
            if index not in used and _hidden_authority(login) == shown:
                used.add(index)
                return f"://{login}@"
        return match.group(0)

    out = _AUTHORITY.sub(authority, edited)

    def query(match: re.Match[str]) -> str:
        original = re.search(r"[?&]" + re.escape(match.group(2)) + r"=([^&\s]+)", before, re.IGNORECASE)
        return match.group(0) if original is None else match.group(1) + match.group(2) + "=" + original.group(1)

    return _QUERY_EDITED.sub(query, out)


def mask_env(content: str) -> str:
    """The text of an environment file with the value of every secret replaced by the mask."""
    mask, secret = rules()["mask"], _secret_key()
    out = []
    for line in content.split("\n"):
        match = _LINE.match(line)
        if match is None or match.group(4) == "":
            out.append(line)
            continue
        lead, key, equals, value, ending = match.groups()
        shown = mask if secret.search(key) else hide_login(value)
        out.append(line if shown == value else f"{lead}{key}{equals}{shown}{ending}")
    return "\n".join(out)


def unmask_env(edited: str, current: str) -> dict[str, str]:
    """What was edited with every hidden value given back the value it had: ``{"content": ...}``, or ``{"missing": KEY}`` for a mask whose key is not in the file any more."""
    mask = rules()["mask"]
    live: dict[str, str] = {}
    commented: dict[str, list[str]] = {}   # the commented-out lines of a name, in the order of the file
    for line in current.split("\n"):
        match = _LINE.match(line)
        if match is None:
            continue
        if "#" in match.group(1):
            commented.setdefault(match.group(2), []).append(match.group(4))
        else:
            live[match.group(2)] = match.group(4)
    missing = ""
    seen: dict[str, int] = {}
    out = []
    for line in edited.split("\n"):
        match = _LINE.match(line)
        if match is None:
            out.append(line)
            continue
        lead, key, equals, value, ending = match.groups()
        if "#" in lead:
            earlier = commented.get(key, [])
            index = seen.get(key, 0)
            seen[key] = index + 1
            before = earlier[min(index, len(earlier) - 1)] if earlier else live.get(key)
        else:
            before = live.get(key)
            if before is None and commented.get(key):
                before = commented[key][0]   # a line that was commented out and is put back
        if value != mask and before is not None and hide_login(before) != before and "***" in value:
            out.append(f"{lead}{key}{equals}{_restore_login(value, before)}{ending}")
        elif value != mask:
            out.append(line)
        elif before is None:
            missing = key
            out.append(line)
        else:
            out.append(f"{lead}{key}{equals}{before}{ending}")
    return {"missing": missing} if missing else {"content": "\n".join(out)}
