"""Strict validators for the A.R.M.O.R. message families.

Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>. GPL-3.0-or-later.

Every payload is checked against the published JSON Schema in ``schemas/`` (the
single source of truth) and then against the rules a schema cannot express:
the topic shape and that the topic's node id equals the payload's.
"""

from __future__ import annotations

import copy
import ipaddress
import json
import re
from collections.abc import Mapping
from functools import lru_cache
from importlib import resources
from typing import Any

from .schema import SchemaError, check_schema, iter_errors, validate


class ContractError(ValueError):
    """Raised when an A.R.M.O.R. message fails its published contract."""


TOPIC_PREFIX = "armor/node/"
KINDS = ("telemetry", "health", "command", "info")
# The solar messages (gateway nodes reading inverters and batteries) live on their own topics: armor/solar/{node_id}/{device}/state.
# The kind of the message ("inverter" or "battery") is inside the payload and picks the schema.
SOLAR_TOPIC_PREFIX = "armor/solar/"
SOLAR_KINDS = ("inverter", "battery")
_SOLAR_SCHEMAS = {"inverter": "solar_inverter", "battery": "solar_battery", "system": "solar_system"}   # "system" is the summary on armor/solar/{node_id}/system, not a state topic
# The electrical message (ARMOR-NODE-ELECTRICAL nodes measuring the house's network) has one topic per node: armor/electrical/{node_id}/state. The switches of a node are
# commanded on armor/electrical/{node_id}/command (server -> node) and answered on armor/electrical/{node_id}/result (node -> server).
ELECTRICAL_TOPIC_PREFIX = "armor/electrical/"
ELECTRICAL_LEAVES = ("state", "command", "result")
ELECTRICAL_KINDS = ("electrical", "electrical_command", "electrical_result")
_TOKEN_ACTIONS = ("close_a", "close_b")
# The alarm message (an ARMOR-NODE-ALARM node) has one topic per node: armor/alarm/{node_id}/state; the panel is commanded on armor/alarm/{node_id}/command (server -> node)
# and answered on armor/alarm/{node_id}/result (node -> server).
ALARM_TOPIC_PREFIX = "armor/alarm/"
ALARM_LEAVES = ("state", "command", "result", "zigbee", "policy")   # "zigbee": what the server tells the panel about the Zigbee sensor of a zone (alarm_zone_feed); "policy": the security options it keeps (alarm_policy)
ALARM_KINDS = ("alarm", "alarm_command", "alarm_result")
# The network message (an ARMOR-NETWORK node watching the local network) has one topic per node: armor/network/{node_id}/state.
NETWORK_TOPIC_PREFIX = "armor/network/"
# A relay of a node is a device of the device layer: armor/device/{node_id}/{relay}/state | availability | set. The server's alert goes out on armor/server/alert.
DEVICE_TOPIC_PREFIX = "armor/device/"
DEVICE_LEAVES = ("state", "availability", "set")
SERVER_ALERT_TOPIC = "armor/server/alert"
_RELAY_COMMANDS = ("on", "off", "true", "false", "1", "0", "toggle")
# The health report of a node of any family has one topic per node: armor/health/{node_id} (node -> server). It is not the presence message of a radar (armor/node/{node_id}/health).
NODE_HEALTH_TOPIC_PREFIX = "armor/health/"
_EXTRA_SCHEMAS = ("alarm_zone_feed", "alarm_policy", "device_state", "server_alert", "network_orders", "node_health", "arm_profile", "arming_modes", "connection_event", "system_event", "connection_client", "daily_summary", "heatmap",
                  "solar_battery_command", "solar_battery_result", "node_control_command", "node_control_result", "node_maintenance", "radar_event",
                  "diagnostic_token_request", "diagnostic_token_created", "diagnostic_token_info", "voice_turn_meta", "voice_turn_result", "ai_observation", "vision_event", "solar_system",
                  "solar_history_command", "solar_history_result", "solar_port_settings_command", "solar_port_settings_result",
                  "solar_service_command", "solar_service_result", "solar_service_state")
# The events of the perimeter engine of a radar node: armor/radar/{node_id}/events (node -> server, QoS 1, never retained).
RADAR_EVENT_LEAF = "events"
# Controlling a node (restart, pause, resume, standby, identify, diagnostics, maintenance): armor/control/{node_id}/command (server -> node), armor/control/all/command (server -> every node, an arm only)
# and armor/control/{node_id}/result (node -> server).
CONTROL_TOPIC_PREFIX = "armor/control/"
CONTROL_BROADCAST = "all"
CONTROL_LEAVES = ("command", "result", "maintenance")
CONTROL_OPERATIONS = ("restart", "pause", "resume", "standby", "identify", "diagnostics", "maintenance_on", "maintenance_off")
# The seconds an operation may last, as the node enforces them: a pause 60 to 3600 (3600 when absent), identify 5 to 300 (30), maintenance 60 to 28800 (3600).
CONTROL_DURATIONS = {"pause": (60, 3600), "identify": (5, 300), "maintenance_on": (60, 28800)}
# Writing to a Pylontech battery has its own pair of topics under the node: armor/solar/{node_id}/maintenance/command (server -> node) and .../result (node -> server).
BATTERY_LEAVES = ("command", "result")
# The internal history a Pylontech battery keeps (its console's `datalist history`), read only on demand: armor/solar/{node_id}/history/command (server -> node) and .../result
# (node -> server, in pieces). It only reads.
HISTORY_LEAVES = ("command", "result")
# A change of the node's own settings of a battery port (chemistry, nominal voltage, cell limits): armor/solar/{node_id}/settings/command (server -> node) and .../result. Nothing reaches the battery.
PORT_SETTINGS_LEAVES = ("command", "result")
# The battery SERVICE mode (a group of batteries in maintenance while a module is taken, replaced or added): armor/solar/{node_id}/service/command (server -> node), .../result and .../session (node -> server).
# The state is `session` and not `state` so that it never looks like the state of a device named "service". Nothing reaches the battery.
SERVICE_LEAVES = ("command", "result", "session")
_PRIVATE_RANGES = tuple(ipaddress.ip_network(text) for text in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
_DEVICE_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789-_")
_NODE_ID_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789-_")


def load_schema(kind: str) -> dict[str, Any]:
    """The published schema of a message kind (``telemetry``, ``health``, ``command`` or ``info``). A copy: the one the validators use is shared and must not be changed by a caller."""
    return copy.deepcopy(_published_schema(kind))


@lru_cache(maxsize=None)
def _published_schema(kind: str) -> dict[str, Any]:
    if kind not in KINDS and kind not in _SOLAR_SCHEMAS and kind not in ELECTRICAL_KINDS and kind not in ALARM_KINDS and kind not in _EXTRA_SCHEMAS and kind != "network":
        raise ContractError(f"unsupported topic kind {kind!r}")
    text = resources.files("armor_common").joinpath("schemas", f"{_SOLAR_SCHEMAS.get(kind, kind)}.schema.json").read_text(encoding="utf-8")
    schema = json.loads(text)
    check_schema(schema)
    return schema


def validate_payload(kind: str, payload: Mapping[str, object]) -> None:
    """Validate a payload against its schema only (no topic)."""
    try:
        validate(payload, _published_schema(kind))
    except SchemaError as error:
        raise ContractError(str(error)) from error


def collect_payload_errors(kind: str, payload: object) -> list[str]:
    """Every way a payload fails its schema, as ``path: message`` texts, in the order they are found; an empty list means it satisfies the schema (the topic rules and the rules between fields
    of the ``validate_*`` functions are not part of it). The first text is the one ``validate_payload`` would raise. For tools that report all the faults of a message at once."""
    return [str(error) for error in iter_errors(payload, _published_schema(kind))]


def _check_node_id(node_id: str) -> None:
    """The node id of a topic: lowercase letters, digits, '-' or '_', not starting with '-' or '_', at most 64 characters."""
    if not node_id or not set(node_id) <= _NODE_ID_CHARS or node_id[0] in "-_" or len(node_id) > 64:
        raise ContractError("node_id must use lowercase letters, digits, '-' or '_'")


def parse_topic(topic: str) -> tuple[str, str]:
    """Split ``armor/node/{node_id}/{kind}`` into ``(node_id, kind)``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    parts = topic.split("/")
    if len(parts) != 4 or parts[:2] != ["armor", "node"]:
        raise ContractError("topic must be armor/node/{node_id}/{kind}")
    node_id, kind = parts[2], parts[3]
    _check_node_id(node_id)
    if kind not in KINDS:
        raise ContractError("unsupported topic kind")
    return node_id, kind


def validate_topic_and_payload(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a message: the topic, the payload's schema, and that their node ids agree."""
    node_id, kind = parse_topic(topic)
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload(kind, payload)
    if kind == "command" and "sensitivity" in payload and payload["command"] != "set_thresholds":
        raise ContractError("sensitivity belongs only to the command set_thresholds")


def parse_solar_topic(topic: str) -> tuple[str, str]:
    """Split ``armor/solar/{node_id}/{device}/state`` into ``(node_id, device)``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    parts = topic.split("/")
    if len(parts) != 5 or parts[:2] != ["armor", "solar"] or parts[4] != "state":
        raise ContractError("topic must be armor/solar/{node_id}/{device}/state")
    node_id, device = parts[2], parts[3]
    _check_node_id(node_id)
    if not device or not set(device) <= _DEVICE_CHARS or device[0] in "-_" or len(device) > 32:
        raise ContractError("device must use lowercase letters, digits, '-' or '_' (at most 32)")
    return node_id, device


def validate_solar_message(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a solar message: the topic, the payload's schema (chosen by its ``kind``), and that the topic's node and device match the payload."""
    node_id, device = parse_solar_topic(topic)
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    kind = payload.get("kind")
    if kind not in SOLAR_KINDS:
        raise ContractError("kind must be inverter or battery")
    if payload.get("node_id") != node_id or payload.get("device") != device:
        raise ContractError("payload node_id and device must match the topic")
    validate_payload(str(kind), payload)


def parse_solar_system_topic(topic: str) -> str:
    """Split ``armor/solar/{node_id}/system`` into ``node_id``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    parts = topic.split("/")
    if len(parts) != 4 or parts[:2] != ["armor", "solar"] or parts[3] != "system":
        raise ContractError("topic must be armor/solar/{node_id}/system")
    _check_node_id(parts[2])
    return parts[2]


def validate_solar_system(topic: str, payload: Mapping[str, object]) -> None:
    """Validate the summary of a solar gateway: the topic, the schema, and that the topic's node matches the payload."""
    node_id = parse_solar_system_topic(topic)
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_system", payload)


def parse_electrical_topic(topic: str, leaf: str = "state") -> str:
    """Split ``armor/electrical/{node_id}/{leaf}`` into ``node_id``; the leaf is ``state``, ``command`` or ``result``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    if leaf not in ELECTRICAL_LEAVES:
        raise ContractError("unsupported topic leaf")
    parts = topic.split("/")
    if len(parts) != 4 or parts[:2] != ["armor", "electrical"] or parts[3] != leaf:
        raise ContractError(f"topic must be armor/electrical/{{node_id}}/{leaf}")
    node_id = parts[2]
    _check_node_id(node_id)
    return node_id


def validate_electrical_message(topic: str, payload: Mapping[str, object]) -> None:
    """Validate an electrical message: the topic, the payload's schema, and that the topic's node matches the payload; a channel id appears once."""
    node_id = parse_electrical_topic(topic)
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("electrical", payload)
    channels = payload.get("channels")
    if isinstance(channels, list):
        ids = [channel.get("id") for channel in channels if isinstance(channel, Mapping)]
        if len(ids) != len(set(ids)):
            raise ContractError("a channel id must appear once")
    switches = payload.get("switches")
    if isinstance(switches, list):
        ids = [item.get("id") for item in switches if isinstance(item, Mapping)]
        if len(ids) != len(set(ids)):
            raise ContractError("a switch id must appear once")


def validate_electrical_command(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a command to a switch: the topic, the schema, that the node matches, and that a token is present exactly on the two actions that close."""
    node_id = parse_electrical_topic(topic, "command")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("electrical_command", payload)
    if (payload.get("action") in _TOKEN_ACTIONS) != ("token" in payload):
        raise ContractError("a token goes on close_a and close_b and on nothing else")


def validate_electrical_result(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a node's answer: the topic, the schema, that the node matches, refusal none exactly when accepted, and a token only in an accepted arm."""
    node_id = parse_electrical_topic(topic, "result")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("electrical_result", payload)
    accepted = payload.get("accepted")
    if accepted != (payload.get("refusal") == "none"):
        raise ContractError("the refusal is none exactly when the request was accepted")
    if ("token" in payload) != (accepted is True and payload.get("action") == "arm"):
        raise ContractError("a token is given only in the result of an accepted arm")


@lru_cache(maxsize=None)
def battery_catalog() -> dict[str, Any]:
    """The table of the typed operations that write to a Pylontech battery (``battery_ops.json``): the one the node, the server and the clients follow."""
    return json.loads(resources.files("armor_common").joinpath("battery_ops.json").read_text(encoding="utf-8"))


def parse_battery_topic(topic: str, leaf: str) -> str:
    """Split ``armor/solar/{node_id}/maintenance/{leaf}`` into ``node_id``; the leaf is ``command`` or ``result``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    if leaf not in BATTERY_LEAVES:
        raise ContractError("unsupported topic leaf")
    parts = topic.split("/")
    if len(parts) != 5 or parts[:2] != ["armor", "solar"] or parts[3] != "maintenance" or parts[4] != leaf:
        raise ContractError(f"topic must be armor/solar/{{node_id}}/maintenance/{leaf}")
    _check_node_id(parts[2])
    return parts[2]


def battery_expert_line(text: object) -> str:
    """The expert console's line, cleaned, or "" when it may not be sent: one command, ASCII, at most 48 characters, no word of the block list."""
    if not isinstance(text, str):
        return ""
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.:/")
    words: list[str] = []
    current = ""
    for char in text:
        if ord(char) < 0x20 or ord(char) > 0x7E:
            return ""
        if char == " ":
            if current:
                words.append(current)
                current = ""
            continue
        if char not in allowed:
            return ""
        current += char
    if current:
        words.append(current)
    line = " ".join(words)
    if not line or len(line) > 48:
        return ""
    blocked = set(battery_catalog()["expert_blocked"])
    return "" if any(word.lower() in blocked for word in words) else line


def validate_battery_params(op: str, params: object) -> None:
    """The values of an operation against the table: only its own names, every required one, each inside its range, and a group of limits whole and in order."""
    catalog = battery_catalog()
    spec = next((item for item in catalog["ops"] if item["id"] == op), None)
    if spec is None:
        raise ContractError("unknown operation")
    if not isinstance(params, Mapping):
        raise ContractError("params must be an object")
    wanted = spec["params"]
    for name in params:
        if name not in wanted:
            raise ContractError(f"{op} has no value called {name}")
    for name, rule in wanted.items():
        if name not in params:
            if rule.get("required"):
                raise ContractError(f"{op} needs {name}")
            continue
        value = params[name]
        kind = rule["type"]
        if kind == "enum":
            if value not in rule["values"]:
                raise ContractError(f"{name} is not one of the allowed values")
        elif kind == "boolean":
            if not isinstance(value, bool):
                raise ContractError(f"{name} must be true or false")
        elif kind == "integer":
            if isinstance(value, bool) or not isinstance(value, int) or value < rule["minimum"] or value > rule["maximum"]:
                raise ContractError(f"{name} is out of range")
        elif kind == "string":
            if not isinstance(value, str) or not value or len(value) > rule["maxLength"]:
                raise ContractError(f"{name} must be a short text")
        elif kind == "serial":
            if not isinstance(value, str) or not re.fullmatch(catalog["limits"]["serial_pattern"], value):
                raise ContractError("a serial number is 10 to 24 letters, digits, - or _")
        elif kind == "limits":
            group = next((item for item in catalog["limit_groups"] if item["name"] == params.get("group")), None)
            if group is None or not isinstance(value, Mapping):
                raise ContractError("limits need a group and its values")
            keys = [key for key, _wire in group["keys"]]
            if sorted(value) != sorted(keys):
                raise ContractError("a group of limits is sent whole, with its own names")
            for key in keys:
                number = value[key]
                if isinstance(number, bool) or not isinstance(number, int) or number < group["lowest"] or number > group["highest"]:
                    raise ContractError(f"{key} is outside the range the maker's tool states")
            for low, high in group["orders"]:
                if value[low] > value[high]:
                    raise ContractError(f"{low} may not be above {high}")
        elif kind == "protections":
            if not isinstance(value, Mapping) or not value or len(value) > len(catalog["protections"]):
                raise ContractError("protections need at least one item")
            for key, state in value.items():
                if key not in catalog["protections"] or state not in ("en", "dis"):
                    raise ContractError("a protection is named from the list and set en or dis")
            if "dis" in value.values() and params.get("accept_risk") is not True:
                raise ContractError("switching a protection off needs the risk accepted")
    if op == "expert_command" and not battery_expert_line(params.get("line")):
        raise ContractError("that line may not be sent through the expert console")


def validate_solar_battery_command(topic: str, payload: Mapping[str, object]) -> None:
    """Validate an order: the topic, the schema, that the node matches, what each action carries, and the values of the operation against the table."""
    node_id = parse_battery_topic(topic, "command")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_battery_command", payload)
    action = payload.get("action")
    present = {name for name in ("op", "params", "serial", "token", "stage") if name in payload}
    needs = {"arm": {"op", "serial"}, "execute": {"op", "serial", "token"}, "cancel": set(), "stage": {"stage"}}[str(action)]
    allowed = needs | ({"params"} if action in ("arm", "execute") else set())
    if not needs <= present or not present <= allowed:
        raise ContractError(f"a {action} carries {sorted(allowed) or 'nothing more'} and needs {sorted(needs) or 'nothing more'}")
    if action in ("arm", "execute"):
        validate_battery_params(str(payload["op"]), payload.get("params", {}))


def parse_port_settings_topic(topic: str, leaf: str) -> str:
    """The node of armor/solar/{node_id}/settings/{leaf}."""
    parts = topic.split("/") if isinstance(topic, str) else []
    if len(parts) != 5 or parts[:2] != ["armor", "solar"] or parts[3] != "settings" or parts[4] != leaf or not parts[2] or not set(parts[2]) <= _DEVICE_CHARS:
        raise ContractError(f"unsupported port settings topic: expected armor/solar/{{node_id}}/settings/{leaf}")
    return parts[2]


def validate_solar_port_settings_command(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a change of the settings of a battery port: the topic, the schema, that the node matches and that the cell limits keep their order."""
    node_id = parse_port_settings_topic(topic, "command")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_port_settings_command", payload)
    limits = payload.get("cell_limits")
    if isinstance(limits, Mapping):
        if not (int(limits["low_alarm_mv"]) <= int(limits["low_warn_mv"]) < int(limits["high_warn_mv"]) <= int(limits["high_alarm_mv"])):
            raise ContractError("the cell limits are out of order")


def validate_solar_port_settings_result(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a node's answer to a change of port settings: the topic, the schema, that the node matches and that the refusal is none exactly when accepted."""
    node_id = parse_port_settings_topic(topic, "result")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_port_settings_result", payload)
    if payload.get("accepted") != (payload.get("refusal") == "none"):
        raise ContractError("the refusal is none exactly when the change was accepted")


def parse_service_topic(topic: str, leaf: str) -> str:
    """The node of armor/solar/{node_id}/service/{leaf}."""
    parts = topic.split("/") if isinstance(topic, str) else []
    if len(parts) != 5 or parts[:2] != ["armor", "solar"] or parts[3] != "service" or parts[4] != leaf or not parts[2] or not set(parts[2]) <= _DEVICE_CHARS:
        raise ContractError(f"unsupported service topic: expected armor/solar/{{node_id}}/service/{leaf}")
    return parts[2]


def service_phases() -> dict[str, Any]:
    """The table of the phases of a service session (service_phases.json): the order is the same for the node, the server and every client."""
    return json.loads(resources.files("armor_common").joinpath("service_phases.json").read_text(encoding="utf-8"))


def service_next_phases(phase: str) -> tuple[str, ...]:
    """The phases that may follow `phase`; a final phase has none."""
    table = service_phases()["transitions"]
    if phase not in table:
        raise ContractError(f"unknown service phase: {phase}")
    return tuple(table[phase])


def service_transition_allowed(old: str, new: str) -> bool:
    """Whether a session may go from `old` to `new` (staying where it is is not a move)."""
    return new in service_next_phases(old)


# What each op of an order carries: the fields that must be there, and the only other fields it may carry (besides the common ones).
_SERVICE_COMMON = {"kind", "node_id", "timestamp_ms", "command_id", "session_id", "device", "op", "by"}
_SERVICE_OPS: dict[str, tuple[set[str], set[str]]] = {
    "start": ({"case", "expected_minutes"}, {"origin", "battery", "position", "bridge", "link_session_id"}),
    "step": ({"to"}, set()),
    "answer": ({"answer"}, {"serial", "serial_source"}),
    "extend": ({"add_minutes"}, set()),
    "close": (set(), {"reason"}),
    "cancel": (set(), {"reason"}),
}


# A battery that prints no readable serial number (a BMS of the ANT family, a battery on CAN, Turbo Energy) is given a key by the owner, written on its sticker. The prefix is reserved:
# no real serial may start with it (in any case), and a key made up by the owner always has it, in capitals, followed by at least one more character.
SYNTHETIC_SERIAL_PREFIX = "SYN-"


def is_reserved_serial(serial: str) -> bool:
    """Whether the text starts with the reserved prefix of the keys made up by the owner (in any case)."""
    return isinstance(serial, str) and serial[: len(SYNTHETIC_SERIAL_PREFIX)].upper() == SYNTHETIC_SERIAL_PREFIX


def is_synthetic_serial(serial: str) -> bool:
    """Whether the text is a key made up by the owner: the prefix in capitals and at least one character after it (the rest is the usual 1 to 24 of letters, digits, - and _)."""
    return isinstance(serial, str) and serial.startswith(SYNTHETIC_SERIAL_PREFIX) and len(serial) > len(SYNTHETIC_SERIAL_PREFIX)


def check_serial_key(serial: str, item: Mapping[str, object] | None = None) -> None:
    """The reserved prefix is for the keys the owner makes up and for nothing else. A serial that starts with it has to be a well formed key (and, where the place has the flag `synthetic`
    (`item` is the object that carries both), say `synthetic` true); one that does not start with it cannot say `synthetic`."""
    reserved = is_reserved_serial(serial)
    if reserved and not is_synthetic_serial(serial):
        raise ContractError(f"a serial that starts with {SYNTHETIC_SERIAL_PREFIX} is a key made up by the owner: the prefix in capitals and something after it")
    if item is None:
        return
    if "synthetic" in item and (item["synthetic"] is not True or not reserved):
        raise ContractError(f"synthetic is true and goes only with a key that starts with {SYNTHETIC_SERIAL_PREFIX}; leave it out for a real serial")
    if reserved and "synthetic" not in item:
        raise ContractError("a key that starts with the reserved prefix says synthetic true")


def _check_move_link(payload: Mapping[str, object]) -> None:
    """A move of one battery to another group or node is two linked sessions: the case move_out takes it out, the case move_in puts it in, the field link_session_id names the other one.
    The link goes only with those two cases, move_in always has it, and a session is not linked to itself."""
    moving = payload.get("case") in ("move_out", "move_in")
    if "link_session_id" in payload and not moving:
        raise ContractError("link_session_id goes only with the cases move_out and move_in")
    if payload.get("case") == "move_in" and "link_session_id" not in payload:
        raise ContractError("the case move_in names the move_out it belongs to")
    if payload.get("link_session_id") is not None and payload.get("link_session_id") == payload.get("session_id"):
        raise ContractError("a session is not linked to itself")


def _check_service_serials(payload: Mapping[str, object]) -> None:
    """The serials of a service message: the reserved prefix only for the keys of the owner, and where the flag is there it agrees with the serial."""
    battery = payload.get("battery")
    if isinstance(battery, Mapping):
        check_serial_key(str(battery["serial"]), battery)
    seen = payload.get("modules_seen")
    for item in seen if isinstance(seen, list) else []:
        check_serial_key(str(item["serial"]), item)
    expected = payload.get("modules_expected")
    for serial in expected if isinstance(expected, list) else []:
        check_serial_key(str(serial))
    if "serial" in payload:
        check_serial_key(str(payload["serial"]))


def validate_solar_service_command(topic: str, payload: Mapping[str, object]) -> None:
    """Validate an order of the service mode: the topic, the schema, that the node matches, and that the op carries what it needs and nothing else."""
    node_id = parse_service_topic(topic, "command")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_service_command", payload)
    required, allowed = _SERVICE_OPS[str(payload["op"])]
    for field in sorted(required):
        if field not in payload:
            raise ContractError(f"the op {payload['op']} needs {field}")
    for field in payload:
        if field not in _SERVICE_COMMON and field not in required and field not in allowed:
            raise ContractError(f"the op {payload['op']} does not carry {field}")
    if payload["op"] == "start":
        case = payload["case"]
        if case == "add" and "battery" in payload:
            raise ContractError("adding a battery takes none: the start carries no battery")
        if case != "add" and "battery" not in payload:
            raise ContractError(f"the case {case} needs the battery that is taken")
    if payload["op"] == "start":
        _check_move_link(payload)
    if payload["op"] == "answer" and (payload["answer"] == "new_battery") != ("serial" in payload):
        raise ContractError("the serial goes with the answer new_battery and with no other")
    if payload["op"] == "answer" and (payload["answer"] == "new_battery") != ("serial_source" in payload):
        raise ContractError("the new module is registered only from its code read with a camera: serial_source qr goes with the answer new_battery and with no other")
    _check_service_serials(payload)


def validate_solar_service_result(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a node's answer to an order of the service mode: the topic, the schema, that the node matches, refusal none exactly when accepted, and busy_by only with busy."""
    node_id = parse_service_topic(topic, "result")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_service_result", payload)
    if payload.get("accepted") != (payload.get("refusal") == "none"):
        raise ContractError("the refusal is none exactly when the order was accepted")
    if "busy_by" in payload and payload.get("refusal") != "busy":
        raise ContractError("busy_by goes only with the refusal busy")


def validate_solar_service_state(topic: str, payload: Mapping[str, object]) -> None:
    """Validate the state of a service session: the topic, the schema, that the node matches, and the rules that join fields (the question, the cut of the chain, the outcome)."""
    node_id = parse_service_topic(topic, "session")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_service_state", payload)
    phase, question = payload["phase"], payload["question"]
    final = phase in ("closed", "cancelled")
    if phase == "awaiting_answer" and question == "none":
        raise ContractError("a session that waits for an answer says what it asks")
    if final and question != "none":
        raise ContractError("a session that has ended asks nothing")
    if question == "overdue" and payload["overdue"] is not True:
        raise ContractError("the question overdue goes with overdue true")
    if final and payload["overdue"] is True:
        raise ContractError("a session that has ended is not overdue")
    if (phase == "closed") != ("outcome" in payload):
        raise ContractError("the outcome is there exactly when the session is closed")
    if (payload["group_data"] == "partial") != ("blind_from" in payload):
        raise ContractError("blind_from is there exactly when the group is partly read")
    if payload["phase"] == "group_off" and payload["group_data"] == "reading":
        raise ContractError("a group that is switched off does not report")
    _check_move_link(payload)
    outcome = payload.get("outcome")
    if outcome == "moved_out" and payload["case"] != "move_out":
        raise ContractError("only the case move_out ends moved_out")
    if outcome == "moved_in" and payload["case"] != "move_in":
        raise ContractError("only the case move_in ends moved_in")
    if outcome == "added" and payload["case"] != "add":
        raise ContractError("only the case add ends added")
    if outcome == "replaced" and payload["case"] != "swap":
        raise ContractError("only the case swap ends replaced")
    seen = [item["n"] for item in payload.get("modules_seen", [])]
    if len(seen) != len(set(seen)):
        raise ContractError("a position appears twice in modules_seen")
    serials = [item["serial"] for item in payload.get("modules_seen", [])]
    if len(serials) != len(set(serials)) and phase != "cancelled" and question != "serial_conflict":
        # Two modules with the same serial are never registered: the node says so and asks, and a session cannot be closed over them.
        raise ContractError("two modules answer with the same serial: the question is serial_conflict (and the session is not closed)")
    warnings = payload.get("warnings", [])
    if len(warnings) != len(set(warnings)):
        raise ContractError("a warning appears twice")
    _check_service_serials(payload)


# The slot sticker: ARMOR-SLOT:<node>:<device>:<position>, the second code of the service mode (the first is the label of the battery, ARMOR-BAT:<brand>:<serial>).
# `device` is the battery port of the node (battery-1 is port 1) and `position` is the ADDRESS OF THE MODULE ON THE BUS of that port (the "Dir." printed on the label of the slot), not its place in a count:
# the owner decided it so, as on the labels of the solar node. A module that changes address needs the sticker of its slot printed again.
SLOT_CODE_PREFIX = "ARMOR-SLOT:"


def slot_code(node_id: str, device: str, position: int) -> str:
    """The text of the QR on the slot of a battery module: the node, the battery port (`device`) and the address of the module on the bus of that port (`position`, 1 to 16)."""
    if not node_id or not set(node_id) <= _NODE_ID_CHARS or not device or not set(device) <= _DEVICE_CHARS:
        raise ContractError("the node and the device are lowercase letters, digits, - and _")
    if isinstance(position, bool) or not isinstance(position, int) or not 1 <= position <= 16:
        raise ContractError("the position is a number from 1 to 16")
    return f"{SLOT_CODE_PREFIX}{node_id}:{device}:{position}"


def parse_slot_code(text: str) -> tuple[str, str, int]:
    """(node, device, position) of the text of a slot sticker, the position being the bus address; anything else is refused."""
    if not isinstance(text, str) or not text.startswith(SLOT_CODE_PREFIX):
        raise ContractError("not a slot code")
    parts = text[len(SLOT_CODE_PREFIX):].split(":")
    if len(parts) != 3 or not parts[2].isascii() or not parts[2].isdigit() or parts[2] != str(int(parts[2])):
        raise ContractError("not a slot code")
    code = slot_code(parts[0], parts[1], int(parts[2]))
    if code != text:
        raise ContractError("not a slot code")
    return parts[0], parts[1], int(parts[2])


def validate_solar_battery_result(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a node's answer: the topic, the schema, that the node matches, refusal none exactly when accepted, a token only in an armed answer, and what each stage carries."""
    node_id = parse_battery_topic(topic, "result")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_battery_result", payload)
    stage = payload.get("stage")
    accepted = payload.get("accepted")
    if accepted != (payload.get("refusal") == "none"):
        raise ContractError("the refusal is none exactly when the order was accepted")
    if (stage == "rejected") == bool(accepted):
        raise ContractError("a rejected answer is one that was not accepted")
    if ("token" in payload) != (stage == "armed"):
        raise ContractError("a token is given only in the answer to an accepted arm")
    if stage == "armed" and not {"canonical", "summary", "risk", "battery"} <= set(payload):
        raise ContractError("an armed answer names the operation, its risk and the battery")
    outcome = payload.get("outcome")
    if stage == "progress" and outcome != "running":
        raise ContractError("a progress answer says running")
    if stage == "final" and outcome not in ("ok", "failed", "partial", "retry", "rejected"):
        raise ContractError("a final answer says how it ended")
    if stage not in ("progress", "final") and "outcome" in payload:
        raise ContractError("only progress and final answers carry an outcome")
    if stage == "staged" and "received" not in payload:
        raise ContractError("a staged answer says how much was received")
    done, total = payload.get("steps_done"), payload.get("steps_total")
    if isinstance(done, int) and isinstance(total, int) and done > total:
        raise ContractError("steps_done may not exceed steps_total")


def parse_history_topic(topic: str, leaf: str) -> str:
    """Split ``armor/solar/{node_id}/history/{leaf}`` into ``node_id``; the leaf is ``command`` or ``result``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    if leaf not in HISTORY_LEAVES:
        raise ContractError("unsupported topic leaf")
    parts = topic.split("/")
    if len(parts) != 5 or parts[:2] != ["armor", "solar"] or parts[3] != "history" or parts[4] != leaf:
        raise ContractError(f"topic must be armor/solar/{{node_id}}/history/{leaf}")
    _check_node_id(parts[2])
    return parts[2]


def validate_solar_history_command(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a request for the internal history of a battery: the topic, the schema and that the node matches."""
    node_id = parse_history_topic(topic, "command")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_history_command", payload)


def validate_solar_history_result(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a piece of the answer: the topic, the schema, that the node matches, an error exactly when the state is error (and then no points), and a total only in the last piece."""
    node_id = parse_history_topic(topic, "result")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("solar_history_result", payload)
    state = payload.get("state")
    if ("error" in payload) != (state == "error"):
        raise ContractError("an error is named exactly when the state is error")
    points = payload.get("points")
    if state == "error" and isinstance(points, list) and points:
        raise ContractError("an error carries no points")
    if ("total" in payload) == (state == "running"):
        raise ContractError("only the last piece says the total")
    if isinstance(points, list) and isinstance(payload.get("total"), int) and len(points) > payload["total"]:
        raise ContractError("a piece may not carry more points than the total")


def parse_control_topic(topic: str, leaf: str) -> str:
    """Split ``armor/control/{node_id}/{leaf}`` into the node id; on a command it may be ``all`` (every node). A result is always one node's."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    if leaf not in CONTROL_LEAVES:
        raise ContractError("unsupported topic leaf")
    parts = topic.split("/")
    if len(parts) != 4 or parts[:2] != ["armor", "control"] or parts[3] != leaf:
        raise ContractError(f"topic must be armor/control/{{node_id}}/{leaf}")
    _check_node_id(parts[2])
    if leaf != "command" and parts[2] == CONTROL_BROADCAST:
        raise ContractError("an answer or a maintenance signal comes from one node")
    return parts[2]


def validate_node_control_command(topic: str, payload: Mapping[str, object]) -> None:
    """Validate an order to a node: the topic, the schema, that the node matches the topic, and what each action and operation carries (a token only on an execute, which is never for `all`;
    a delay and a slot only on a restart; the rolling mode only for a restart; a duration only where the operation takes one, inside its range)."""
    node_id = parse_control_topic(topic, "command")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("node_control_command", payload)
    execute = payload.get("action") == "execute"
    operation = payload.get("operation")
    if execute != ("token" in payload):
        raise ContractError("a token goes on an execute and on nothing else")
    if execute and node_id == CONTROL_BROADCAST:
        raise ContractError("an execute is for one node: its token is its own")
    if payload.get("mode") == "rolling" and operation != "restart":
        raise ContractError("the rolling mode is only for a restart")
    if ("delay_s" in payload or "slot" in payload) and not (execute and operation == "restart"):
        raise ContractError("a delay and a slot go on the execute of a restart")
    if "slot" in payload and payload.get("mode") != "rolling":
        raise ContractError("a slot goes with the rolling mode")
    if "detail" in payload and not (execute and operation == "diagnostics"):
        raise ContractError("a detail goes on the execute of diagnostics")
    if "duration_s" in payload:
        span = CONTROL_DURATIONS.get(str(operation))
        if not execute or span is None:
            raise ContractError("a duration goes on the execute of pause, identify or maintenance_on")
        if not span[0] <= int(payload["duration_s"]) <= span[1]:  # type: ignore[call-overload]
            raise ContractError(f"the duration of {operation} is {span[0]} to {span[1]} seconds")


def validate_node_control_result(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a node's answer: the topic, the schema, that the node matches, refusal none exactly when accepted, the stage that fits the action, the operation and the verdict, and that every
    field is given in its own stage only (a token when armed; why and when when restarting; the new state when applied; the snapshot when it is diagnostics)."""
    node_id = parse_control_topic(topic, "result")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("node_control_result", payload)
    stage, accepted, action, operation = payload.get("stage"), payload.get("accepted"), payload.get("action"), payload.get("operation")
    if accepted != (payload.get("refusal") == "none"):
        raise ContractError("the refusal is none exactly when the order was accepted")
    if (stage == "rejected") == bool(accepted):
        raise ContractError("a rejected answer is one that was not accepted")
    if payload.get("refusal") == "already_restarting" and operation != "restart":
        raise ContractError("only a restart can find the node already restarting")
    if accepted:
        if action == "arm":
            expected = "armed"
        elif operation == "restart":
            expected = "restarting"
        elif operation == "diagnostics":
            expected = "diagnostics"
        else:
            expected = "applied"
        if stage != expected:
            raise ContractError(f"an accepted {action} of {operation} is answered {expected}")
    groups = {
        "armed": {"token", "token_ttl_s"},
        "restarting": {"reason", "mode", "restart_in_s", "uptime_s", "firmware", "requested_by"},
        "applied": {"state", "maintenance", "requested_by", "until_s", "since_ms"},
        "diagnostics": {"diagnostics"},
    }
    required = {
        "armed": {"token", "token_ttl_s"},
        "restarting": {"reason", "mode", "restart_in_s", "uptime_s", "firmware", "requested_by"},
        "applied": {"state", "maintenance", "requested_by"},
        "diagnostics": {"diagnostics"},
    }
    diagnostics = payload.get("diagnostics")
    if isinstance(diagnostics, Mapping) and "package" in diagnostics:
        _check_package(diagnostics["package"])  # type: ignore[arg-type]
    given = set(payload)
    for name, fields in groups.items():
        present = fields & given
        if stage == name and not required[name] <= present:
            raise ContractError(f"a {name} answer carries {', '.join(sorted(required[name]))}")
        if stage != name and (present - groups_shared(name, stage, groups)):
            raise ContractError(f"{', '.join(sorted(present))} belong to a {name} answer only")


def _check_package(package: Mapping[str, object]) -> None:
    """The diagnostic package of a diagnostics answer: a `log` carries the log and nothing else; a `package` carries everything, and the figures never contradict each other."""
    if package.get("detail") == "log":
        extra = set(package) - {"detail", "log", "truncated"}
        if extra:
            raise ContractError(f"a log carries no {', '.join(sorted(extra))}")
        return
    for name in ("heap", "tasks", "resets", "versions", "config", "coredump"):
        if name not in package:
            raise ContractError(f"a package carries {name}")
    heap = package["heap"]
    if heap["internal_min"] > heap["internal_free"] or heap["internal_largest"] > heap["internal_free"] or heap["total_min"] > heap["total_free"]:  # type: ignore[index,operator]
        raise ContractError("the least memory and the biggest block are never more than what is free now")
    core = package["coredump"]
    if ("size" in core or "summary" in core) and core.get("present") is not True:  # type: ignore[operator,union-attr,attr-defined]
        raise ContractError("a core dump size and summary go with a core dump that is present")
    _check_boot(package.get("boot"))


def _check_boot(boot: object) -> None:
    if boot is None:
        return
    has = [name for name in ("heap_internal_free", "heap_internal_largest") if name in boot]  # type: ignore[operator]
    if len(has) == 1:
        raise ContractError("heap_internal_free and heap_internal_largest come together")
    if has and boot["heap_internal_largest"] > boot["heap_internal_free"]:  # type: ignore[index,operator]
        raise ContractError("the biggest internal block is never more than the internal memory free")
    if boot.get("cause") == "panic" and boot.get("guard") is True:  # type: ignore[union-attr,attr-defined]
        raise ContractError("a panic is not a restart of the guard")


def groups_shared(name: str, stage: object, groups: Mapping[str, set]) -> set:
    """The fields two stages both carry: only ``requested_by`` (when restarting and when applied)."""
    if {name, stage} == {"restarting", "applied"}:
        return {"requested_by"}
    return set()


def validate_node_maintenance(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a node's planned-maintenance signal: the topic, the schema, that the node matches the topic, and that a window that ends carries no expected time."""
    node_id = parse_control_topic(topic, "maintenance")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("node_maintenance", payload)
    if not payload.get("active") and "expected_s" in payload:
        raise ContractError("a window that ends has no expected time")


def parse_alarm_topic(topic: str, leaf: str = "state") -> str:
    """Split ``armor/alarm/{node_id}/{leaf}`` into ``node_id``; the leaf is ``state``, ``command`` or ``result``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    if leaf not in ALARM_LEAVES:
        raise ContractError("unsupported topic leaf")
    parts = topic.split("/")
    if len(parts) != 4 or parts[:2] != ["armor", "alarm"] or parts[3] != leaf:
        raise ContractError(f"topic must be armor/alarm/{{node_id}}/{leaf}")
    node_id = parts[2]
    _check_node_id(node_id)
    return node_id


def _alarm_checked(topic: str, leaf: str, kind: str, payload: Mapping[str, object]) -> None:
    node_id = parse_alarm_topic(topic, leaf)
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload(kind, payload)


def validate_alarm_message(topic: str, payload: Mapping[str, object]) -> None:
    """Validate an alarm state: the topic, the schema, that the node matches, and the rules that join fields: a zone is named once, an open zone is a zone of the message,
    the phase and the mode agree (a disarmed panel has the mode disarmed, an armed one does not; only the alarm phase may carry both), a siren means an alarm, the wiring of the siren is told as a state and a fault that agree, and an event about a zone names a zone of the message."""
    _alarm_checked(topic, "state", "alarm", payload)
    zones = payload.get("zones")
    ids = [item.get("id") for item in zones if isinstance(item, Mapping)] if isinstance(zones, list) else []
    if len(ids) != len(set(ids)):
        raise ContractError("a zone id must appear once")
    open_zones = payload.get("open_zones")
    if isinstance(open_zones, list):
        if len(open_zones) != len(set(open_zones)):
            raise ContractError("an open zone is named once")
        if any(item not in ids for item in open_zones):
            raise ContractError("an open zone must be a zone of the message")
    # A panel that is disarmed has the mode disarmed. The alarm phase may carry the mode disarmed too:
    # a 24-hour zone (smoke, gas, panic) or a tamper sounds with nobody having armed the panel.
    if payload.get("phase") == "disarmed" and payload.get("mode") != "disarmed":
        raise ContractError("a disarmed panel has the mode disarmed")
    if payload.get("phase") in ("exit_delay", "armed", "entry_delay") and payload.get("mode") == "disarmed":
        raise ContractError("an arming or armed panel has a mode other than disarmed")
    if payload.get("siren") is True and payload.get("phase") != "alarm":
        raise ContractError("the siren sounds only in the alarm phase")
    if "profile" in payload and payload.get("mode") == "disarmed":
        raise ContractError("a panel that is not armed has no arming profile")
    # the siren's wiring: the state and the fault are sent together, and the fault is exactly the states that leave the siren unsupervised or cut
    if ("siren_loop" in payload) != ("siren_fault" in payload):
        raise ContractError("siren_loop and siren_fault are sent together")
    if "siren_loop" in payload and payload.get("siren_fault") != (payload.get("siren_loop") in ("open", "short", "unreadable")):
        raise ContractError("siren_fault is true exactly when siren_loop is open, short or unreadable")
    events = payload.get("events")
    if isinstance(events, list):
        for item in events:
            if isinstance(item, Mapping) and "zone" in item and item["zone"] not in ids:
                raise ContractError("an event about a zone names a zone of the message")
    if ("seq" in payload) != ("sig" in payload):
        raise ContractError("seq and sig come together")


def alarm_state_canonical(payload: Mapping[str, object]) -> bytes:
    """The bytes an alarm state is signed over: ``armor-alarm-state|node_id|timestamp_ms|phase|mode|siren|locked_out|commands_enabled|open_zones|zones|seq``.

    The flags are ``1`` or ``0``, ``open_zones`` is the list joined by commas, ``zones`` is every zone as ``id:state:bypassed`` (bypassed as ``1`` or ``0``) joined by commas,
    both in the order of the message, and an empty list is an empty field. ``sig`` is not part of it.
    """
    validate_alarm_message(f"armor/alarm/{payload.get('node_id')}/state", payload)
    if "seq" not in payload:
        raise ContractError("the message is not signed")
    zones = payload["zones"]
    open_zones = payload["open_zones"]
    assert isinstance(zones, list) and isinstance(open_zones, list)

    def flag(name: str) -> str:
        return "1" if payload[name] else "0"
    zone_text = ",".join(f"{z['id']}:{z['state']}:{'1' if z['bypassed'] else '0'}" for z in zones)
    text = "|".join(("armor-alarm-state", str(payload["node_id"]), str(payload["timestamp_ms"]), str(payload["phase"]), str(payload["mode"]), flag("siren"), flag("locked_out"),
                     flag("commands_enabled"), ",".join(str(z) for z in open_zones), zone_text, str(payload["seq"])))
    return text.encode("utf-8")


def alarm_state_signature(key_hex: str, payload: Mapping[str, object]) -> str:
    """The ``sig`` of a signed alarm state: HMAC-SHA256 in hex, with the key of the installation (64 hex characters), over ``alarm_state_canonical``.

    ``payload`` carries ``seq`` (and may carry a ``sig`` of any value, which is ignored). A reader also requires ``seq`` to be above the last one it accepted.
    """
    import hashlib
    import hmac
    if not isinstance(key_hex, str) or len(key_hex) != 64 or any(c not in "0123456789abcdef" for c in key_hex):
        raise ContractError("the key is 64 hex characters")
    return hmac.new(bytes.fromhex(key_hex), alarm_state_canonical(payload), hashlib.sha256).hexdigest()


def validate_arm_profile(profile: Mapping[str, object]) -> None:
    """Validate an arming profile: the schema, and that a zone is named once and that a zone that is not guarding says nothing about its delay."""
    if not isinstance(profile, Mapping):
        raise ContractError("a profile must be an object")
    validate_payload("arm_profile", profile)
    zones = profile.get("zones")
    if isinstance(zones, list):
        ids = [item.get("id") for item in zones if isinstance(item, Mapping)]
        if len(ids) != len(set(ids)):
            raise ContractError("a zone is named once in a profile")
        for item in zones:
            if isinstance(item, Mapping) and item.get("armed") is False and "delay" in item:
                raise ContractError("a zone that is left out has no delay")


def validate_arming_modes(document: Mapping[str, object]) -> None:
    """Validate the arming modes of the server: the schema, that a reference and a day are named once, and that no two entries of the timetable change the mode at the same minute of the same day."""
    if not isinstance(document, Mapping):
        raise ContractError("the arming modes must be an object")
    validate_payload("arming_modes", document)
    modes = document.get("modes")
    if isinstance(modes, Mapping):
        for definition in modes.values():
            if not isinstance(definition, Mapping):
                continue
            for field in ("defends", "entry"):
                items = definition.get(field)
                if isinstance(items, list) and len(items) != len(set(items)):
                    raise ContractError(f"a reference is named once in {field}")
    panel_map = document.get("panel_map")
    if isinstance(panel_map, Mapping) and isinstance(panel_map.get("only"), list) and len(panel_map["only"]) != len(set(panel_map["only"])):
        raise ContractError("a panel is named once in panel_map.only")
    schedule = document.get("schedule")
    if isinstance(schedule, list):
        taken: set[tuple[object, object]] = set()
        for entry in schedule:
            if not isinstance(entry, Mapping) or not isinstance(entry.get("days"), list):
                continue
            if len(entry["days"]) != len(set(entry["days"])):
                raise ContractError("a day is named once in an entry of the timetable")
            for day in entry["days"]:
                if (day, entry.get("at")) in taken:
                    raise ContractError("two entries of the timetable change the mode at the same time")
                taken.add((day, entry.get("at")))


def validate_alarm_command(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a command to the panel: the topic, the schema, that the node matches, a mode exactly on an arm, force and a profile only on an arm, and a profile whose base is the mode."""
    _alarm_checked(topic, "command", "alarm_command", payload)
    if (payload.get("action") == "arm") != ("mode" in payload):
        raise ContractError("a mode goes on an arm and on nothing else")
    if payload.get("action") != "arm" and payload.get("force") is True:
        raise ContractError("force goes on an arm and on nothing else")
    profile = payload.get("profile")
    if profile is not None:
        if payload.get("action") != "arm":
            raise ContractError("a profile goes on an arm and on nothing else")
        validate_arm_profile(profile)   # type: ignore[arg-type]
        if profile.get("base") != payload.get("mode"):   # type: ignore[union-attr,attr-defined]
            raise ContractError("the base of the profile is the mode of the arm")


def validate_alarm_result(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a node's answer: the topic, the schema, that the node matches, and refusal none exactly when accepted."""
    _alarm_checked(topic, "result", "alarm_result", payload)
    if payload.get("accepted") != (payload.get("refusal") == "none"):
        raise ContractError("the refusal is none exactly when the request was accepted")


def parse_health_topic(topic: str) -> str:
    """Split ``armor/health/{node_id}`` into ``node_id``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    parts = topic.split("/")
    if len(parts) != 3 or parts[:2] != ["armor", "health"]:
        raise ContractError("topic must be armor/health/{node_id}")
    _check_node_id(parts[2])
    return parts[2]


def validate_node_health(topic: str, payload: Mapping[str, object]) -> None:
    """Validate the health report of a node: the topic, the schema, that the node matches, and the rules that join fields: the least heap is never more than the free heap,
    a signal strength only on a Wi-Fi link that is up, no link means a link that is down, and the internal memory is told whole with its least and its biggest block never above what is free."""
    node_id = parse_health_topic(topic)
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("node_health", payload)
    if payload["heap_min"] > payload["heap_free"]:   # type: ignore[operator]
        raise ContractError("the least heap is never more than the heap free now")
    internal = [name for name in ("heap_internal_free", "heap_internal_min", "heap_internal_largest") if name in payload]
    if internal and len(internal) != 3:
        raise ContractError("the internal memory is told whole: heap_internal_free, heap_internal_min and heap_internal_largest together")
    if internal and (payload["heap_internal_min"] > payload["heap_internal_free"] or payload["heap_internal_largest"] > payload["heap_internal_free"]):   # type: ignore[operator]
        raise ContractError("the least internal memory and its biggest block are never more than the internal memory free now")
    if ("stack_min_free" in payload) != ("stack_min_task" in payload):
        raise ContractError("the least stack and the task it belongs to come together: stack_min_free and stack_min_task")
    if payload["link"] == "none" and payload["link_up"] is not False:
        raise ContractError("no link means a link that is down")
    if "rssi_dbm" in payload and not (payload["link"] == "wifi" and payload["link_up"] is True):
        raise ContractError("a signal strength goes only with a Wi-Fi link that is up")
    state = payload.get("control_state")
    if ("control_since_ms" in payload or "control_by" in payload) and state not in ("paused", "standby"):
        raise ContractError("since and by go with a paused or standby node")
    if "control_until_s" in payload and state != "paused":
        raise ContractError("the time left goes with a paused node: standby has no end")
    if "maintenance_until_s" in payload and payload.get("maintenance") is not True:
        raise ContractError("the maintenance time left goes with the maintenance flag on")
    _check_boot(payload.get("boot"))
    core = payload.get("coredump")
    if isinstance(core, Mapping) and "size" in core and core.get("present") is not True:
        raise ContractError("a core dump size goes with a core dump that is present")
    if ("sensors" in payload) != ("radar" in payload):
        raise ContractError("the sensors and the facts of the perimeter engine come together")
    if "sensors" in payload and payload["family"] != "radar":
        raise ContractError("only a radar node has sensors")
    seen: set[int] = set()
    for sensor in payload.get("sensors", []):  # type: ignore[attr-defined]
        if sensor["sensor_id"] in seen:
            raise ContractError("a sensor is told once")
        seen.add(sensor["sensor_id"])
        if sensor["firmware_known"] != ("firmware" in sensor):
            raise ContractError("a firmware version goes with firmware_known and nothing else")
        if "mac" in sensor and sensor["bluetooth"] != "open":
            raise ContractError("a Bluetooth address is told only while the sensor's Bluetooth is open")
        if sensor.get("bluetooth_alert") is True and sensor["bluetooth"] not in ("open", "unknown"):
            raise ContractError("a Bluetooth alert needs a Bluetooth that is open or cannot be told closed")


def parse_radar_event_topic(topic: str) -> str:
    """Split ``armor/radar/{node_id}/events`` into ``node_id``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    parts = topic.split("/")
    if len(parts) != 4 or parts[:2] != ["armor", "radar"] or parts[3] != RADAR_EVENT_LEAF:
        raise ContractError("topic must be armor/radar/{node_id}/events")
    _check_node_id(parts[2])
    return parts[2]


def validate_radar_event(topic: str, payload: Mapping[str, object]) -> None:
    """Validate an event of the perimeter engine: the topic, the schema, that the node matches, and that each member belongs to the events that can carry it (a direction only on a tripwire,
    the zone it came from only on a path violation, the administrator only on the bridge, a sensor on the events that are about one)."""
    node_id = parse_radar_event_topic(topic)
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("radar_event", payload)
    event = payload["event"]
    if "direction" in payload and event != "tripwire":
        raise ContractError("a direction goes with a tripwire")
    if "from" in payload and event != "path_violation":
        raise ContractError("the zone it came from goes with a path violation")
    if "by" in payload and event not in ("bridge_opened", "bridge_closed"):
        raise ContractError("an administrator goes with the serial bridge")
    if event in ("sensor_bluetooth_open", "sensor_bluetooth_closed", "bridge_opened", "bridge_closed") and "sensor_id" not in payload:
        raise ContractError("this event is about one sensor")
    if event in ("wifi_jam", "wifi_jam_end", "masking_end") and ({"track_id", "movement", "direction"} & set(payload)):
        raise ContractError("this event is not about a target")


def validate_diagnostic_token_request(payload: Mapping[str, object]) -> None:
    """Validate the request for a read-only diagnostic token: the schema and that no node is named twice."""
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    validate_payload("diagnostic_token_request", payload)
    nodes = payload["nodes"]
    if len(set(nodes)) != len(nodes):  # type: ignore[arg-type,call-overload]
        raise ContractError("a node is named once")


def validate_diagnostic_token_created(payload: Mapping[str, object]) -> None:
    """Validate the answer that shows a new token: the schema and that it expires after it was created and within a day."""
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    validate_payload("diagnostic_token_created", payload)
    if len(set(payload["nodes"])) != len(payload["nodes"]):  # type: ignore[arg-type,call-overload]
        raise ContractError("a node is named once")
    if not str(payload["created_at"]) < str(payload["expires_at"]):
        raise ContractError("the token expires after it was created")


def validate_diagnostic_token_info(payload: Mapping[str, object]) -> None:
    """Validate a line of the list of tokens: the schema, and that a revoked token says when and by whom, and no other does."""
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    validate_payload("diagnostic_token_info", payload)
    revoked = payload["status"] == "revoked"
    if revoked != ("revoked_at" in payload and "revoked_by" in payload) or (not revoked and ("revoked_at" in payload or "revoked_by" in payload)):
        raise ContractError("a revoked token says when and by whom; no other does")
    if payload["uses"] == 0 and "last_used_at" in payload:  # type: ignore[operator]
        raise ContractError("a token never used has no last use")


def parse_network_topic(topic: str) -> str:
    """Split ``armor/network/{node_id}/state`` into ``node_id``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    parts = topic.split("/")
    if len(parts) != 4 or parts[:2] != ["armor", "network"] or parts[3] != "state":
        raise ContractError("topic must be armor/network/{node_id}/state")
    node_id = parts[2]
    _check_node_id(node_id)
    return node_id


def validate_network_message(topic: str, payload: Mapping[str, object]) -> None:
    """Validate a network message: the topic, the schema, that the node matches, and the rules that join fields: a device and an event are named once, a device with a
    MAC has it as its id, and an event is about a device (and names it) or about the internet or the gateway (and does not)."""
    node_id = parse_network_topic(topic)
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    if payload.get("node_id") != node_id:
        raise ContractError("payload node_id must match the topic")
    validate_payload("network", payload)
    interface = payload.get("interface")
    if isinstance(interface, Mapping) and isinstance(interface.get("cidr"), str):
        try:
            watched = ipaddress.ip_network(interface["cidr"], strict=False)
        except ValueError:
            raise ContractError("interface.cidr is not a network") from None
        if not any(watched.subnet_of(private) for private in _PRIVATE_RANGES):  # type: ignore[arg-type]
            raise ContractError("the network a node watches is a private range (10/8, 172.16/12 or 192.168/16)")
    devices = payload.get("devices")
    if isinstance(devices, list):
        ids = [item.get("id") for item in devices if isinstance(item, Mapping)]
        if len(ids) != len(set(ids)):
            raise ContractError("a device id must appear once")
        for item in devices:
            if isinstance(item, Mapping) and isinstance(item.get("mac"), str) and item.get("id") != item["mac"] and not str(item.get("id", "")).startswith("ip-"):
                raise ContractError("a device with a MAC has the MAC as its id")
            if isinstance(item, Mapping) and item.get("first_seen_ms", 0) > item.get("last_seen_ms", 0):
                raise ContractError("a device cannot have been seen for the first time after the last time")
    events = payload.get("events")
    if isinstance(events, list):
        ids = [item.get("id") for item in events if isinstance(item, Mapping)]
        if len(ids) != len(set(ids)):
            raise ContractError("an event id must appear once")
        for item in events:
            if not isinstance(item, Mapping):
                continue
            kind = item.get("kind")
            internet = str(kind).split("_")[0] in ("internet", "gateway")
            if internet and ("device_id" in item or "port" in item):
                raise ContractError("an event of the internet or the gateway is not about a device or a port")
            if kind == "rogue_dhcp":
                if "device_id" in item or "port" in item:
                    raise ContractError("a rogue DHCP server event is about a server, not about a device or a port")
                if "server" not in item:
                    raise ContractError("a rogue DHCP server event names the server")
            elif "server" in item:
                raise ContractError("only a rogue DHCP server event names a server")
            elif not internet and "device_id" not in item:
                raise ContractError("an event about a device names the device")
            if "recommendation" in item and kind not in ("risky_port", "rogue_dhcp"):
                raise ContractError("only risky_port and rogue_dhcp carry a recommendation")
            if "outage_s" in item and item.get("kind") not in ("internet_up", "gateway_up"):
                raise ContractError("only internet_up and gateway_up say how long it was down")
            if kind in ("port_opened", "port_closed", "risky_port") and "port" not in item:
                raise ContractError("a port event names the port")


def validate_alarm_zone_feed(topic: str, payload: Mapping[str, object]) -> None:
    """Validate what the server tells a panel about the Zigbee sensor of one of its zones: the topic ``armor/alarm/{node_id}/zigbee`` and the schema (the node is the topic's)."""
    parse_alarm_topic(topic, "zigbee")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    validate_payload("alarm_zone_feed", payload)
    if ("seq" in payload) != ("sig" in payload):
        raise ContractError("seq and sig come together")


def zone_feed_signature(key_hex: str, node_id: str, payload: Mapping[str, object]) -> str:
    """The ``sig`` of a signed zone message: HMAC-SHA256 in hex, with the key of the panel (64 hex characters), over ``node_id|zone|state|battery_low (1 or 0)|seq``.

    A panel (and a test) uses this to check a message of the server; ``seq`` must also be above the last one the panel accepted.
    """
    import hashlib
    import hmac
    if not isinstance(key_hex, str) or len(key_hex) != 64 or any(c not in "0123456789abcdef" for c in key_hex):
        raise ContractError("the key is 64 hex characters")
    _check_node_id(node_id)
    validate_alarm_zone_feed(f"armor/alarm/{node_id}/zigbee", payload)
    if "seq" not in payload:
        raise ContractError("the message is not signed")
    text = f"{node_id}|{payload['zone']}|{payload['state']}|{1 if payload['battery_low'] else 0}|{payload['seq']}"
    return hmac.new(bytes.fromhex(key_hex), text.encode("utf-8"), hashlib.sha256).hexdigest()


def validate_alarm_policy(topic: str, payload: Mapping[str, object]) -> None:
    """Validate the policy the server tells a panel: the topic ``armor/alarm/{node_id}/policy`` and the schema."""
    parse_alarm_topic(topic, "policy")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    validate_payload("alarm_policy", payload)


def parse_device_topic(topic: str) -> tuple[str, str, str]:
    """Split ``armor/device/{node_id}/{relay}/{leaf}`` into ``(node_id, relay, leaf)``; the leaf is ``state``, ``availability`` or ``set``."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    parts = topic.split("/")
    if len(parts) != 5 or parts[:2] != ["armor", "device"] or parts[4] not in DEVICE_LEAVES:
        raise ContractError("topic must be armor/device/{node_id}/{relay}/state, availability or set")
    node_id, relay, leaf = parts[2], parts[3], parts[4]
    _check_node_id(node_id)
    if not relay or not set(relay) <= _DEVICE_CHARS or relay[0] in "-_" or len(relay) > 32:
        raise ContractError("relay must use lowercase letters, digits, '-' or '_' (at most 32)")
    return node_id, relay, leaf


def validate_device_message(topic: str, payload: object) -> None:
    """Validate a message about a relay of a node: its state ``{"on": true}`` (a JSON object), its availability (the text ``online`` or ``offline``) or the command it is given
    (``ON``, ``OFF`` or ``TOGGLE``, in any case, with ``true``, ``false``, ``1`` and ``0`` as other ways to say the first two)."""
    _node_id, _relay, leaf = parse_device_topic(topic)
    if leaf == "state":
        if not isinstance(payload, Mapping):
            raise ContractError("the state of a relay is an object")
        validate_payload("device_state", payload)
    elif leaf == "availability":
        if payload not in ("online", "offline"):
            raise ContractError("availability is online or offline")
    elif not isinstance(payload, str) or payload.strip().lower() not in _RELAY_COMMANDS:
        raise ContractError("a relay is told ON, OFF or TOGGLE")


def validate_server_alert(topic: str, payload: Mapping[str, object]) -> None:
    """Validate an alert of the server: its topic and its schema, and that what an event names is there (a node event names its node, a camera event its camera, an alarm its id and code)."""
    if topic != SERVER_ALERT_TOPIC:
        raise ContractError(f"the alert is published on {SERVER_ALERT_TOPIC}")
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    validate_payload("server_alert", payload)
    event = payload.get("event")
    if event in ("node.offline", "node.stale", "alert.raised", "alert.cleared") and "node_id" not in payload:
        raise ContractError("a node event names the node")
    if event == "camera.offline" and "camera_id" not in payload:
        raise ContractError("a camera event names the camera")
    if event in ("alarm.raised", "alarm.escalated") and not {"alarm_id", "code", "severity"} <= set(payload):
        raise ContractError("an alarm event names the alarm, its code and its severity")
    if event == "login.remote" and not {"login_user", "login_from"} <= set(payload):
        raise ContractError("a sign-in from outside names the person and the address")
    if event != "login.remote" and ({"login_country", "login_country_new"} & set(payload)):
        raise ContractError("only a sign-in from outside names a country")
    if "login_country_new" in payload and "login_country" not in payload:
        raise ContractError("a new country is a country")
    if payload.get("silent") is True and event != "alarm.raised":
        raise ContractError("only a raised alarm is silent")


def validate_network_orders(payload: Mapping[str, object]) -> None:
    """Validate the answer of the server to a message of the network node: the schema, an order about a device names it, and a sealed login goes only with an ``inspect``."""
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    validate_payload("network_orders", payload)
    for order in payload.get("commands", []):  # type: ignore[attr-defined]
        if order.get("type") in ("ping", "wake", "ports", "http", "inspect") and not {"device_id", "ip"} <= set(order):
            raise ContractError("an order about a device names the device and its address")
        if order.get("type") == "scan_now" and ({"device_id", "ip", "mac", "port"} & set(order)):
            raise ContractError("a sweep is about the whole network, not a device")
        if order.get("type") == "wake" and "mac" not in order:
            raise ContractError("a wake-up needs the MAC address")
        if "port" in order and order.get("type") not in ("http", "inspect"):
            raise ContractError("only a look at a web page or an inspection names a port")
        if "auth_sealed" in order and order.get("type") != "inspect":
            raise ContractError("a sealed login goes only with an inspection")
    ids = [order.get("id") for order in payload.get("commands", [])]  # type: ignore[attr-defined]
    if len(ids) != len(set(ids)):
        raise ContractError("an order id must appear once")


def validate_message(topic: str, payload: Mapping[str, object]) -> None:
    """Validate any message of the family: the topic chooses which of the validators above reads it (the one place that knows the families, so no consumer repeats the routing)."""
    if not isinstance(topic, str):
        raise ContractError("topic must be a string")
    parts = topic.split("/")
    if len(parts) < 3 or parts[0] != "armor":
        raise ContractError("topic must start with armor/")
    family = parts[1]
    leaf = parts[-1]
    if family == "node":
        validate_topic_and_payload(topic, payload)
    elif family == "solar":
        if len(parts) == 5 and parts[3] == "maintenance":
            (validate_solar_battery_command if leaf == "command" else validate_solar_battery_result)(topic, payload)
        elif len(parts) == 5 and parts[3] == "history" and leaf in HISTORY_LEAVES:   # a device named "history" keeps its state topic
            (validate_solar_history_command if leaf == "command" else validate_solar_history_result)(topic, payload)
        elif len(parts) == 5 and parts[3] == "service" and leaf in SERVICE_LEAVES:
            {"command": validate_solar_service_command, "result": validate_solar_service_result, "session": validate_solar_service_state}[leaf](topic, payload)
        elif len(parts) == 5 and parts[3] == "settings" and leaf in PORT_SETTINGS_LEAVES:
            (validate_solar_port_settings_command if leaf == "command" else validate_solar_port_settings_result)(topic, payload)
        else:
            validate_solar_message(topic, payload)
    elif family == "electrical":
        {"command": validate_electrical_command, "result": validate_electrical_result}.get(leaf, validate_electrical_message)(topic, payload)
    elif family == "alarm":
        validators = {"state": validate_alarm_message, "command": validate_alarm_command, "result": validate_alarm_result, "zigbee": validate_alarm_zone_feed, "policy": validate_alarm_policy}
        if leaf not in validators or len(parts) != 4:
            raise ContractError("unsupported alarm topic")
        validators[leaf](topic, payload)
    elif family == "network":
        validate_network_message(topic, payload)
    elif family == "health":
        validate_node_health(topic, payload)
    elif family == "radar":
        validate_radar_event(topic, payload)
    elif family == "control":
        validators = {"command": validate_node_control_command, "result": validate_node_control_result, "maintenance": validate_node_maintenance}
        if leaf not in validators:
            raise ContractError("unsupported control topic")
        validators[leaf](topic, payload)
    elif family == "device":
        validate_device_message(topic, payload)
    elif family == "server":
        validate_server_alert(topic, payload)
    else:
        raise ContractError(f"unknown topic family {family!r}")
