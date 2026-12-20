# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
import json
import unittest
from pathlib import Path

from armor_common import SYNTHETIC_SERIAL_PREFIX, ContractError, is_reserved_serial, is_synthetic_serial, parse_slot_code, service_next_phases, service_transition_allowed, slot_code, validate_message
from armor_common.contracts import service_phases, validate_solar_service_command, validate_solar_service_result, validate_solar_service_state

SRC = Path(__file__).resolve().parents[1] / "src" / "armor_common"
NODE = "solar-1"
STATE = {"kind": "solar_service_state", "node_id": NODE, "timestamp_ms": 1, "session_id": "c3c3c3c312345678", "device": "battery-1", "case": "short", "phase": "removed", "group_data": "none",
         "elapsed_s": 5, "overdue": False, "question": "none"}
COMMAND = {"kind": "solar_service_command", "node_id": NODE, "timestamp_ms": 1, "command_id": "b2b2b2b212345678", "session_id": "c3c3c3c312345678", "device": "battery-1", "op": "cancel"}


class ServicePhasesTest(unittest.TestCase):
    def test_every_phase_is_known_and_reachable(self):
        table = service_phases()
        phases = set(table["phases"])
        self.assertEqual(set(table["transitions"]), phases)
        reached, todo = {"preparing"}, ["preparing"]
        while todo:
            for following in service_next_phases(todo.pop()):
                self.assertIn(following, phases)
                if following not in reached:
                    reached.add(following)
                    todo.append(following)
        self.assertEqual(reached, phases)

    def test_final_phases_have_no_way_out_and_the_others_can_be_cancelled(self):
        table = service_phases()
        for phase in table["final"]:
            self.assertEqual(service_next_phases(phase), ())
        for phase in set(table["phases"]) - set(table["final"]):
            self.assertTrue(service_transition_allowed(phase, "cancelled"), phase)

    def test_the_group_is_always_switched_off_and_on_again_in_every_case(self):
        for name, case in service_phases()["cases"].items():
            path = case["path"]
            self.assertLess(path.index("group_off"), path.index("group_on"), name)
            self.assertEqual(path[-1], "closed", name)
            for old, new in zip(path, path[1:], strict=False):
                self.assertTrue(service_transition_allowed(old, new), f"{name}: {old} -> {new}")

    def test_cases_end_only_as_the_contract_says(self):
        outcomes = {outcome for case in service_phases()["cases"].values() for outcome in case["outcomes"]}
        self.assertEqual(outcomes, {"reinstated", "retired", "replaced", "added", "moved_out", "moved_in"})

    def test_a_closed_session_cannot_be_reopened_and_no_step_is_skipped(self):
        self.assertFalse(service_transition_allowed("closed", "preparing"))
        self.assertFalse(service_transition_allowed("preparing", "removed"))   # the group is switched off first
        self.assertFalse(service_transition_allowed("removed", "closed"))      # it has to be checked first
        with self.assertRaises(ContractError):
            service_next_phases("done")

    def test_every_question_has_answers_the_contract_knows(self):
        schema = json.loads(json.dumps(service_phases()["questions"]))
        with open(SRC / "schemas" / "solar_service_command.schema.json", encoding="utf-8") as handle:
            answers = set(json.load(handle)["properties"]["answer"]["enum"])
        for question, entry in schema.items():
            self.assertTrue(entry["answers"], question)
            self.assertLessEqual(set(entry["answers"]), answers, question)


class SlotCodeTest(unittest.TestCase):
    def test_round_trip(self):
        for node, device, position in (("solar-1", "battery-1", 1), ("n", "b_2", 16)):
            self.assertEqual(parse_slot_code(slot_code(node, device, position)), (node, device, position))
        self.assertEqual(slot_code("solar-1", "battery-1", 4), "ARMOR-SLOT:solar-1:battery-1:4")

    def test_what_is_refused(self):
        for text in ("", "ARMOR-BAT:pylontech:PPT1", "ARMOR-SLOT:", "ARMOR-SLOT:solar-1:battery-1", "ARMOR-SLOT:solar-1:battery-1:0", "ARMOR-SLOT:solar-1:battery-1:17",
                     "ARMOR-SLOT:solar-1:battery-1:04", "ARMOR-SLOT:solar-1:battery-1:4:5", "ARMOR-SLOT:Solar-1:battery-1:4", "ARMOR-SLOT:solar-1:battery-1:-1", "ARMOR-SLOT:solar-1:battery-1:Ã™Â¤",
                     "armor-slot:solar-1:battery-1:4", " ARMOR-SLOT:solar-1:battery-1:4"):
            with self.assertRaises(ContractError, msg=text):
                parse_slot_code(text)
        for node, device, position in (("", "b", 1), ("a:b", "b", 1), ("a", "B", 1), ("a", "b", 0), ("a", "b", True), ("a", "b", "1")):
            with self.assertRaises(ContractError):
                slot_code(node, device, position)   # type: ignore[arg-type]

    def test_the_position_is_the_address_on_the_bus_of_the_port(self):
        # the labels of the solar node: "nodo-solar-1 / battery-1", "Puerto 1 · Dir. 3" -> the slot of the module with address 3 on port 1
        self.assertEqual(slot_code("nodo-solar-1", "battery-1", 3), "ARMOR-SLOT:nodo-solar-1:battery-1:3")
        self.assertEqual(parse_slot_code("ARMOR-SLOT:nodo-solar-1:battery-1:3"), ("nodo-solar-1", "battery-1", 3))
        # two ports with the same address are two different slots
        self.assertNotEqual(slot_code("nodo-solar-1", "battery-1", 3), slot_code("nodo-solar-1", "battery-2", 3))

    def test_a_slot_code_is_not_a_battery_code(self):
        self.assertFalse(slot_code("solar-1", "battery-1", 4).startswith("ARMOR-BAT:"))


class SyntheticSerialTest(unittest.TestCase):
    def test_the_prefix_is_reserved_in_any_case_and_a_key_is_well_formed(self):
        self.assertEqual(SYNTHETIC_SERIAL_PREFIX, "SYN-")
        for text in ("SYN-1", "syn-1", "Syn-ANT"):
            self.assertTrue(is_reserved_serial(text), text)
        self.assertTrue(is_synthetic_serial("SYN-ANT-01"))
        for text in ("SYN-", "syn-1", "PPTBH01234567", "SYNX-1", "SYN1"):
            self.assertFalse(is_synthetic_serial(text), text)
        self.assertFalse(is_reserved_serial("PPTBH01234567"))

    def test_a_normal_serial_cannot_take_the_prefix_and_a_key_has_to_say_what_it_is(self):
        def state(**changes):
            return {**STATE, "phase": "verifying", "group_data": "reading", **changes}

        topic = f"armor/solar/{NODE}/service/session"
        validate_solar_service_state(topic, state(modules_seen=[{"n": 1, "serial": "SYN-ANT-01", "synthetic": True}, {"n": 2, "serial": "PPTBH01234567"}]))
        for seen in ([{"n": 1, "serial": "SYN-ANT-01"}], [{"n": 1, "serial": "syn-ant-01", "synthetic": True}], [{"n": 1, "serial": "PPTBH01234567", "synthetic": True}], [{"n": 1, "serial": "PPTBH01234567", "synthetic": False}]):
            with self.assertRaises(ContractError, msg=str(seen)):
                validate_solar_service_state(topic, state(modules_seen=seen))
        with self.assertRaises(ContractError):
            validate_solar_service_state(topic, state(modules_expected=["syn-1"]))

    def test_the_orders_follow_the_same_rule(self):
        topic = f"armor/solar/{NODE}/service/command"
        start = {**COMMAND, "op": "start", "case": "short", "expected_minutes": 30}
        validate_solar_service_command(topic, {**start, "battery": {"serial": "SYN-CAN-1", "synthetic": True}})
        with self.assertRaises(ContractError):
            validate_solar_service_command(topic, {**start, "battery": {"serial": "SYN-CAN-1"}})
        answer = {k: v for k, v in COMMAND.items() if k != "op"} | {"op": "answer", "answer": "new_battery", "serial_source": "qr"}
        validate_solar_service_command(topic, {**answer, "serial": "SYN-CAN-2"})
        with self.assertRaises(ContractError):
            validate_solar_service_command(topic, {**answer, "serial": "Syn-CAN-2"})


class SerialConflictTest(unittest.TestCase):
    def test_two_modules_with_the_same_serial_are_asked_about_and_never_closed(self):
        twice = [{"n": 2, "serial": "PPTBH01234567"}, {"n": 5, "serial": "PPTBH01234567"}]
        topic = f"armor/solar/{NODE}/service/session"
        asking = {**STATE, "phase": "awaiting_answer", "group_data": "reading", "question": "serial_conflict", "modules_seen": twice}
        validate_solar_service_state(topic, asking)
        validate_solar_service_state(topic, {**STATE, "phase": "cancelled", "group_data": "reading", "modules_seen": twice})
        for change in ({"question": "none"}, {"phase": "closed", "question": "none", "outcome": "reinstated"}, {"phase": "verifying", "question": "serial_new"}):
            with self.assertRaises(ContractError, msg=str(change)):
                validate_solar_service_state(topic, {**asking, **change})

    def test_the_question_has_its_answer_and_the_node_may_refuse_with_it(self):
        self.assertEqual(service_phases()["questions"]["serial_conflict"]["answers"], ["check_cable"])
        validate_solar_service_result(f"armor/solar/{NODE}/service/result", {"kind": "solar_service_result", "node_id": NODE, "timestamp_ms": 2, "command_id": COMMAND["command_id"],
                                      "session_id": COMMAND["session_id"], "device": "battery-1", "op": "answer", "accepted": False, "refusal": "serial_conflict"})


class MoveLinkTest(unittest.TestCase):
    OUT = "a1a1a1a1a1a1a1a1"
    IN = "b2b2b2b2b2b2b2b2"

    def start(self, **changes):
        return {**COMMAND, "op": "start", "case": "move_in", "expected_minutes": 60, "battery": {"serial": "PPTBH01234567"}, "session_id": self.IN, "link_session_id": self.OUT, **changes}

    def test_the_two_halves_of_a_move_are_linked_by_the_session_of_the_other(self):
        topic = f"armor/solar/{NODE}/service/command"
        validate_solar_service_command(topic, self.start())
        validate_solar_service_command(topic, self.start(case="move_out", session_id=self.OUT, link_session_id=self.IN))
        no_link = {k: v for k, v in self.start(case="move_out", session_id=self.OUT).items() if k != "link_session_id"}
        validate_solar_service_command(topic, no_link)   # the first half may start before the second exists
        for bad in ({k: v for k, v in self.start().items() if k != "link_session_id"}, self.start(case="short"), self.start(link_session_id=self.IN)):
            with self.assertRaises(ContractError, msg=str(bad)):
                validate_solar_service_command(topic, bad)

    def test_the_state_says_the_link_and_ends_only_with_the_outcome_of_its_half(self):
        topic = f"armor/solar/{NODE}/service/session"
        closed = {**STATE, "case": "move_in", "phase": "closed", "group_data": "reading", "outcome": "moved_in", "link_session_id": self.OUT}
        validate_solar_service_state(topic, closed)
        validate_solar_service_state(topic, {**closed, "case": "move_out", "outcome": "moved_out", "link_session_id": self.IN})
        validate_solar_service_state(topic, {**closed, "case": "move_out", "outcome": "reinstated", "link_session_id": self.IN})
        for bad in ({**closed, "outcome": "moved_out"}, {**closed, "case": "move_out", "link_session_id": self.IN}, {k: v for k, v in closed.items() if k != "link_session_id"},
                    {**closed, "case": "short", "outcome": "reinstated"}):
            with self.assertRaises(ContractError, msg=str(bad)):
                validate_solar_service_state(topic, bad)

    def test_the_move_has_its_two_paths_through_the_phases(self):
        table = service_phases()
        self.assertEqual((table["moves"]["out"], table["moves"]["in"]), ("move_out", "move_in"))
        for case in ("move_out", "move_in"):
            self.assertIn(case, table["cases"])


class ServiceTopicsTest(unittest.TestCase):
    def test_the_three_topics_reach_their_validators(self):
        validate_message(f"armor/solar/{NODE}/service/command", COMMAND)
        validate_message(f"armor/solar/{NODE}/service/session", STATE)
        result = {"kind": "solar_service_result", "node_id": NODE, "timestamp_ms": 2, "command_id": COMMAND["command_id"], "session_id": COMMAND["session_id"], "device": "battery-1", "op": "cancel",
                  "accepted": True, "refusal": "none"}
        validate_message(f"armor/solar/{NODE}/service/result", result)

    def test_the_topic_decides(self):
        with self.assertRaises(ContractError):
            validate_solar_service_command(f"armor/solar/{NODE}/service/session", COMMAND)
        with self.assertRaises(ContractError):
            validate_solar_service_state(f"armor/solar/{NODE}/service/state", STATE)
        with self.assertRaises(ContractError):
            validate_solar_service_state("armor/solar/solar-2/service/session", STATE)   # another node

    def test_the_server_alone_gives_orders_and_the_node_alone_answers(self):
        with open(SRC / "mqtt_topics.json", encoding="utf-8") as handle:
            topics = {entry["id"]: entry for entry in json.load(handle)["channels"]}
        self.assertEqual(topics["solar_service_command"]["publishers"], ["server"])
        self.assertEqual(topics["solar_service_command"]["opt_in"], "battery-service")
        for name in ("solar_service_result", "solar_service_state"):
            self.assertEqual(topics[name]["publishers"], ["solar-node"])
            self.assertFalse(topics[name]["retain"], name)   # they carry serial numbers
            self.assertNotIn("opt_in", topics[name])


if __name__ == "__main__":
    unittest.main()
