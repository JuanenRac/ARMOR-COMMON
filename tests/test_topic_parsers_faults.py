# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The parsers of topics and the check of the values of a battery operation with input that is wrong in every way: a topic is cut into the id of a node, and that id is what the rest of the
system trusts, so whatever comes in must either be refused with ContractError or give back an id that has no separator and no wildcard. Nothing else may be raised."""
import unittest

from armor_common import ContractError
from armor_common import contracts as c

NODE_PARSERS = {
    "parse_topic": lambda topic: c.parse_topic(topic),
    "parse_solar_topic": lambda topic: c.parse_solar_topic(topic),
    "parse_solar_system_topic": lambda topic: c.parse_solar_system_topic(topic),
    "parse_electrical_topic/state": lambda topic: c.parse_electrical_topic(topic, "state"),
    "parse_electrical_topic/command": lambda topic: c.parse_electrical_topic(topic, "command"),
    "parse_electrical_topic/result": lambda topic: c.parse_electrical_topic(topic, "result"),
    "parse_battery_topic/command": lambda topic: c.parse_battery_topic(topic, "command"),
    "parse_battery_topic/result": lambda topic: c.parse_battery_topic(topic, "result"),
    "parse_control_topic/command": lambda topic: c.parse_control_topic(topic, "command"),
    "parse_alarm_topic/state": lambda topic: c.parse_alarm_topic(topic, "state"),
    "parse_alarm_topic/command": lambda topic: c.parse_alarm_topic(topic, "command"),
    "parse_health_topic": lambda topic: c.parse_health_topic(topic),
    "parse_radar_event_topic": lambda topic: c.parse_radar_event_topic(topic),
    "parse_network_topic": lambda topic: c.parse_network_topic(topic),
    "parse_device_topic": lambda topic: c.parse_device_topic(topic),
    "parse_port_settings_topic": lambda topic: c.parse_port_settings_topic(topic, "command"),
    "parse_service_topic": lambda topic: c.parse_service_topic(topic, "command"),
}

NOT_TEXT = [None, 5, 1.5, True, b"armor/node/a/state", ["armor", "node"], {"a": 1}, ("armor",)]
JUNK = [
    "", "/", "//", "armor", "armor/", "armor/node", "armor/node/", "armor/node//state", "armor/solar", "armor/solar//x", "armor/#", "#", "+", "armor/+/+/+", "armor/node/+/state",
    "armor/node/#/state", "armor/node/a b/state", "armor/node/A/state", "armor/node/-a/state", "armor/node/_a/state", "armor/node/a\n/state", "armor/node/a\x00/state", "armor/node/a/state/",
    "armor/node/a/state/extra", "armor/node/../state", "armor/node/a/../state", "armor/node/" + "a" * 65 + "/state", "armor/node/á/state", "armor/node/ａ/state",
    "/armor/node/a/state", " armor/node/a/state", "armor/node/a/state ", "ARMOR/node/a/state", "armor/Node/a/state", "armor/solar/a/b/c/d/e/f", "armor/" + "x/" * 200,
    "armor/solar/+/maintenance/command", "armor/solar/a/maintenance/#", "armor/control/a/command/", "armor/alarm/a/state/‮",
]


def separators_and_wildcards_in(result: object) -> bool:
    texts = result if isinstance(result, tuple) else (result,)
    return any(isinstance(text, str) and any(mark in text for mark in "/+# \n\x00") for text in texts)


class TopicParsers(unittest.TestCase):
    def test_a_topic_that_is_not_text_is_a_contract_error_in_every_parser(self) -> None:
        for name, parse in NODE_PARSERS.items():
            for topic in NOT_TEXT:
                with self.subTest(parser=name, topic=repr(topic)), self.assertRaises(ContractError):
                    parse(topic)  # type: ignore[arg-type]

    def test_junk_is_refused_or_gives_an_id_without_separator_wildcard_or_control_character(self) -> None:
        for name, parse in NODE_PARSERS.items():
            for topic in JUNK:
                with self.subTest(parser=name, topic=topic):
                    try:
                        result = parse(topic)
                    except ContractError:
                        continue
                    self.assertFalse(separators_and_wildcards_in(result), f"{name} let {topic!r} through as {result!r}")

    def test_a_good_topic_gives_the_id_back(self) -> None:
        self.assertEqual(c.parse_topic("armor/node/north-1/telemetry")[0], "north-1")
        self.assertEqual(c.parse_solar_system_topic("armor/solar/solar_2/system"), "solar_2")
        self.assertEqual(c.parse_battery_topic("armor/solar/solar-1/maintenance/command", "command"), "solar-1")
        self.assertEqual(c.parse_electrical_topic("armor/electrical/e1/state"), "e1")

    def test_a_leaf_that_does_not_exist_is_refused_before_the_topic_is_looked_at(self) -> None:
        for leaf in ("", "state2", "COMMAND", "../result", None, 3):
            with self.subTest(leaf=leaf):
                with self.assertRaises(ContractError):
                    c.parse_battery_topic("armor/solar/a/maintenance/command", leaf)  # type: ignore[arg-type]
                with self.assertRaises(ContractError):
                    c.parse_electrical_topic("armor/electrical/a/state", leaf)  # type: ignore[arg-type]

    def test_the_id_of_a_node_is_at_most_sixty_four_lowercase_characters(self) -> None:
        self.assertEqual(c.parse_solar_system_topic("armor/solar/" + "a" * 64 + "/system"), "a" * 64)
        with self.assertRaises(ContractError):
            c.parse_solar_system_topic("armor/solar/" + "a" * 65 + "/system")
        for bad in ("", "-a", "_a", "A", "a.b", "a b", "a/b", "a+", "a#", "á"):
            with self.subTest(node_id=bad), self.assertRaises(ContractError):
                c._check_node_id(bad)


class BatteryValues(unittest.TestCase):
    BAD_BY_KIND = {
        "enum": ["__not_a_value__", None, 7, [], {}],
        "boolean": ["true", 1, 0, None, "yes"],
        "integer": [True, False, "5", 1.5, None, 10**12, -(10**12)],
        "string": ["", None, 5, "x" * 500, [], {}],
        "serial": ["", "short", "has space 12345", "x" * 40, None, 5, "ok\n12345678901", "../../etc/passwd"],
    }

    @staticmethod
    def _good(rule: dict) -> object:
        kind = rule["type"]
        if kind == "enum":
            return rule["values"][0]
        return {"boolean": False, "integer": rule.get("minimum", 0), "string": "abc", "serial": "ABC1234567890", "protections": {"bov": "en"}}.get(kind, {})

    def test_every_value_of_every_operation_is_refused_when_it_is_of_the_wrong_kind_or_out_of_range(self) -> None:
        catalog = c.battery_catalog()
        checked = 0
        for spec in catalog["ops"]:
            good = {name: rule for name, rule in spec["params"].items()}
            for name, rule in good.items():
                for bad in self.BAD_BY_KIND.get(rule["type"], []):
                    # every other value is a good one, so that it is this one that is refused
                    params = {other: self._good(kind) for other, kind in good.items() if other != name}
                    params[name] = bad
                    with self.subTest(op=spec["id"], param=name, value=repr(bad)):
                        with self.assertRaisesRegex(ContractError, name):
                            c.validate_battery_params(spec["id"], params)
                        checked += 1
        self.assertGreater(checked, 20)

    def test_params_that_are_not_an_object_or_an_operation_that_is_unknown_are_refused(self) -> None:
        op = c.battery_catalog()["ops"][0]["id"]
        for params in (None, [], "x", 5, [("a", 1)]):
            with self.subTest(params=params), self.assertRaisesRegex(ContractError, "params must be an object"):
                c.validate_battery_params(op, params)
        for unknown in ("", "format_disk", None, 5, "../x"):
            with self.subTest(op=unknown), self.assertRaisesRegex(ContractError, "unknown operation"):
                c.validate_battery_params(unknown, {})  # type: ignore[arg-type]

    def test_a_value_the_operation_does_not_have_is_refused_by_name(self) -> None:
        op = c.battery_catalog()["ops"][0]["id"]
        with self.assertRaisesRegex(ContractError, "has no value called surprise"):
            c.validate_battery_params(op, {"surprise": 1})

    def test_the_expert_line_refuses_blocked_words_in_any_case_and_what_is_not_text(self) -> None:
        blocked = c.battery_catalog()["expert_blocked"]
        for word in blocked:
            with self.subTest(word=word):
                self.assertEqual(c.battery_expert_line(f"info {word.upper()}"), "")
                self.assertEqual(c.battery_expert_line(f"  {word}  "), "")
        for text in (None, 5, [], b"x"):
            self.assertEqual(c.battery_expert_line(text), "")


if __name__ == "__main__":
    unittest.main()
