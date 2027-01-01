#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Write the shared conformance vectors.

Every implementation of the contracts (Python here, TypeScript in ARMOR-SERVER,
Kotlin in ARMOR-ANDROID-CONTROL) must accept every ``valid`` vector and reject
every other one. Adding a case here is how a contract gets tightened.
"""
import hashlib
import hmac
import json
import sys
from typing import Any
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voice_cases   # noqa: E402  (the bytes of the binary voice turn)

ROOT = Path(__file__).resolve().parents[1] / "conformance"
track = {"sensor_id": 1, "track_id": 1, "x_mm": 1200.5, "y_mm": -300, "speed_mm_s": 0}


def telemetry(**changes):
    base = {"node_id": "north-1", "timestamp_ms": 1000, "lux": 250.5, "targets": [dict(track)]}
    base.update(changes)
    return base


def info(**changes):
    base = {"node_id": "north-1", "timestamp_ms": 1000, "name": "North gate", "firmware": "0.2.3", "ip": "192.168.0.181", "port": 80}
    base.update(changes)
    return base


def electrical(**changes):
    base = {"kind": "electrical", "node_id": "electrical-1", "timestamp_ms": 5000, "channels": [
        {"id": "grid", "domain": "ac", "label": "Grid input", "voltage_v": 231.4, "current_a": 12.6, "power_w": 2810.5, "energy_kwh": 5230.4, "frequency_hz": 49.98, "power_factor": 0.97, "state": "closed", "alarm": False}]}
    base.update(changes)
    return base


def channel(**changes):
    return electrical(channels=[dict({"id": "ch1", "domain": "ac"}, **changes)])


PORT_LIMITS = {"low_alarm_mv": 2800, "low_warn_mv": 3000, "high_warn_mv": 3550, "high_alarm_mv": 3650}


def port_settings(**changes):
    base = {"kind": "solar_port_settings_command", "node_id": "solar-1", "timestamp_ms": 9000, "command_id": "a1a1a1a112345678", "device": "battery-1", "chemistry": "lfp", "nominal_v": 48}
    base.update(changes)
    return base


def port_settings_result(**changes):
    base = {"kind": "solar_port_settings_result", "node_id": "solar-1", "timestamp_ms": 9100, "command_id": "a1a1a1a112345678", "device": "battery-1", "accepted": True, "refusal": "none", "restart_needed": True}
    base.update(changes)
    return base


def service_command(**changes):
    base = {"kind": "solar_service_command", "node_id": "solar-1", "timestamp_ms": 9000, "command_id": "b2b2b2b212345678", "session_id": "c3c3c3c312345678", "device": "battery-1", "op": "start",
            "case": "short", "expected_minutes": 90, "battery": {"serial": "PPTBH01234567", "brand": "pylontech"}, "position": 4}
    base.update(changes)
    return base


def service_without(payload, *names):
    return {k: v for k, v in payload.items() if k not in names}


def service_result(**changes):
    base = {"kind": "solar_service_result", "node_id": "solar-1", "timestamp_ms": 9100, "command_id": "b2b2b2b212345678", "session_id": "c3c3c3c312345678", "device": "battery-1", "op": "start",
            "accepted": True, "refusal": "none"}
    base.update(changes)
    return base


def service_state(**changes):
    base = {"kind": "solar_service_state", "node_id": "solar-1", "timestamp_ms": 9200, "session_id": "c3c3c3c312345678", "device": "battery-1", "case": "short", "phase": "removed",
            "group_data": "partial", "blind_from": 4, "elapsed_s": 600, "expected_s": 5400, "overdue": False, "question": "none", "position": 4}
    base.update(changes)
    return base


def switch(**changes):
    base = {"id": "transfer", "kind": "transfer", "label": "Grid or inverter", "source_a": "grid", "source_b": "inverter", "a_closed": True, "b_closed": False,
            "selected": "a", "wanted": "a", "closing": False, "armed": False, "fault": "none"}
    base.update(changes)
    return base


def with_switch(**changes):
    return electrical(switching_enabled=True, switches=[switch(**changes)])


def command(**changes):
    base = {"kind": "electrical_command", "node_id": "electrical-1", "timestamp_ms": 7000, "command_id": "c0ffee0123456789", "switch": "transfer", "action": "arm"}
    base.update(changes)
    return base


def result(**changes):
    base = {"kind": "electrical_result", "node_id": "electrical-1", "timestamp_ms": 7100, "command_id": "c0ffee0123456789", "switch": "transfer", "action": "open",
            "accepted": True, "refusal": "none"}
    base.update(changes)
    return base


def bat_command(**changes):
    base = {"kind": "solar_battery_command", "node_id": "solar-1", "timestamp_ms": 9000, "command_id": "b0b0b0b012345678", "port": 2, "action": "arm", "op": "output_set",
            "params": {"output": "cfet", "state": "off"}, "serial": "PPTBH00000000001"}
    base.update(changes)
    return base


def bat_execute(**changes):
    return bat_command(action="execute", token="0123456789abcdef0123456789abcdef", **changes)


def bat_stage(**changes):
    base = {"id": "ab12cd34ef56ab12", "index": 0, "total": 782, "size": 200000, "crc32": 305419896, "data": "QUJDRA=="}
    base.update(changes)
    return {"kind": "solar_battery_command", "node_id": "solar-1", "timestamp_ms": 9000, "command_id": "b0b0b0b012345679", "port": 2, "action": "stage", "stage": base}


def bat_without(payload, *names):
    return {k: v for k, v in payload.items() if k not in names}


MODULE_VOLTAGE = {"pov": 58000, "povr": 55000, "phv": 57600, "phvr": 55500, "plv": 47000, "plvr": 48000, "puv": 44000, "puvr": 45000, "pslp": 42000}
TEMPERATURE = {"cot": 60000, "cotr": 55000, "cht": 50000, "chtr": 45000, "clt": 5000, "cltr": 8000, "cut": -5000, "cutr": -2000}
BATTERY = {"model": "US3000C", "serial": "PPTBH00000000001", "soft_version": "V3.0", "board": ""}
ARMED_ONLY = ("token", "battery", "canonical", "summary", "risk", "atomic")


def bat_result(**changes):
    base = {"kind": "solar_battery_result", "node_id": "solar-1", "timestamp_ms": 9100, "command_id": "b0b0b0b012345678", "port": 2, "action": "arm", "op": "output_set", "stage": "armed",
            "accepted": True, "refusal": "none", "token": "0123456789abcdef0123456789abcdef", "canonical": "output_set cfet off", "summary": "switch cfet off", "risk": "medium", "atomic": False,
            "battery": dict(BATTERY)}
    base.update(changes)
    return base


def bat_plain(**changes):
    """An answer that is not an armed one: no token, no battery, no description of the operation."""
    return bat_without(bat_result(**changes), *ARMED_ONLY)


def bat_final(**changes):
    base = {"kind": "solar_battery_result", "node_id": "solar-1", "timestamp_ms": 9200, "command_id": "b0b0b0b012345680", "port": 2, "action": "execute", "op": "output_set", "stage": "final",
            "accepted": True, "refusal": "none", "outcome": "ok", "steps_done": 9, "steps_total": 9, "writes_done": 1, "before": "## info\nDevice name : US3000C\n", "after": "## output\ncfet : OFF\n",
            "transcript": "> ctrl cfet off\n"}
    base.update(changes)
    return base


HISTORY_POINT = {"item": 5, "date": "25-05-28", "time": "20:48:22", "voltage_v": 51.695, "current_a": 0.928, "temperature_c": 37.0, "temperature_low_c": 27.7, "temperature_high_c": 28.3,
                 "cell_low_v": 3.419, "cell_high_v": 3.514, "soc_percent": 97, "base_state": "Charge", "error_code": "0x0", "mosfet_state": "Normal"}


def history_command(**changes):
    base = {"kind": "solar_history_command", "node_id": "solar-1", "timestamp_ms": 9000, "command_id": "a1a1a1a112345678", "port": 2}
    base.update(changes)
    return base


def history_result(**changes):
    base = {"kind": "solar_history_result", "node_id": "solar-1", "timestamp_ms": 9100, "command_id": "a1a1a1a112345678", "port": 2, "state": "running", "part": 0, "save_every_s": 1800,
            "points": [dict(HISTORY_POINT)]}
    base.update(changes)
    return base


def history_point(**changes):
    point = dict(HISTORY_POINT)
    point.update(changes)
    return history_result(points=[point])


TOKEN = "0123456789abcdef0123456789abcdef"


def control_arm(**changes):
    base = {"kind": "node_control_command", "node_id": "radar-1", "timestamp_ms": 9000, "command_id": "d0d0d0d012345678", "action": "arm", "operation": "restart", "mode": "now", "requested_by": "ana"}
    base.update(changes)
    return base


def control_execute(**changes):
    return control_arm(**{"action": "execute", "token": TOKEN, **changes})


def control_armed(**changes):
    base = {"kind": "node_control_result", "node_id": "radar-1", "timestamp_ms": 9100, "command_id": "d0d0d0d012345678", "action": "arm", "operation": "restart", "stage": "armed", "accepted": True,
            "refusal": "none", "token": TOKEN, "token_ttl_s": 30}
    base.update(changes)
    return base


def control_going(**changes):
    base = {"kind": "node_control_result", "node_id": "radar-1", "timestamp_ms": 9200, "command_id": "d0d0d0d012345679", "action": "execute", "operation": "restart", "stage": "restarting",
            "accepted": True, "refusal": "none", "reason": "requested_by_server", "mode": "now", "restart_in_s": 3, "uptime_s": 86400, "firmware": "0.7.7", "requested_by": "ana"}
    base.update(changes)
    return base


def control_applied(**changes):
    base = {"kind": "node_control_result", "node_id": "radar-1", "timestamp_ms": 9300, "command_id": "d0d0d0d01234567a", "action": "execute", "operation": "pause", "stage": "applied",
            "accepted": True, "refusal": "none", "state": "paused", "maintenance": False, "until_s": 3600, "since_ms": 1760000000000, "requested_by": "ana"}
    base.update(changes)
    return base


DIAGNOSTICS = {"firmware": "0.7.7", "uptime_s": 86400, "reset_reason": "software", "heap_free": 142000, "heap_min": 98000, "psram_free": 7000000, "stack_min_free": 1800, "rssi": -61,
               "mqtt_connected": True, "state": "running", "maintenance": False}


def control_diagnostics(**changes):
    base = {"kind": "node_control_result", "node_id": "radar-1", "timestamp_ms": 9400, "command_id": "d0d0d0d01234567b", "action": "execute", "operation": "diagnostics", "stage": "diagnostics",
            "accepted": True, "refusal": "none", "diagnostics": dict(DIAGNOSTICS)}
    base.update(changes)
    return base


def control_refused(**changes):
    base = {"kind": "node_control_result", "node_id": "radar-1", "timestamp_ms": 9100, "command_id": "d0d0d0d012345678", "action": "arm", "operation": "restart", "stage": "rejected",
            "accepted": False, "refusal": "busy_update"}
    base.update(changes)
    return base


def maintenance(**changes):
    base = {"kind": "node_maintenance", "node_id": "radar-1", "timestamp_ms": 9500, "active": True, "reason": "restart", "expected_s": 90, "firmware": "0.7.7", "requested_by": "ana"}
    base.update(changes)
    return base


def alarm(**changes):
    base = {"kind": "alarm", "node_id": "alarm-1", "timestamp_ms": 1000, "phase": "armed", "mode": "away", "siren": False, "locked_out": False, "commands_enabled": True,
            "zones": [{"id": "front-door", "name": "Front door", "kind": "entry", "state": "normal", "bypassed": False},
                      {"id": "window", "kind": "instant", "state": "normal", "bypassed": False}],
            "open_zones": [], "events": [{"ago_s": 12, "kind": "armed"}]}
    base.update(changes)
    return base


def zone(**changes):
    return alarm(zones=[dict({"id": "front-door", "kind": "entry", "state": "normal", "bypassed": False}, **changes)], open_zones=[], events=[])


def alarm_command(**changes):
    base = {"kind": "alarm_command", "node_id": "alarm-1", "timestamp_ms": 7000, "command_id": "c0ffee0123456789", "action": "arm", "mode": "away"}
    base.update(changes)
    return base


def alarm_result(**changes):
    base = {"kind": "alarm_result", "node_id": "alarm-1", "timestamp_ms": 7100, "command_id": "c0ffee0123456789", "action": "arm", "accepted": True, "refusal": "none", "phase": "exit_delay"}
    base.update(changes)
    return base


def node_health(**changes):
    base = {"kind": "node_health", "node_id": "alarm-1", "timestamp_ms": 9000, "family": "alarm", "firmware": "0.3.6", "board": "s3-eth", "uptime_s": 86400, "reset_reason": "power_on",
            "heap_free": 142000, "heap_min": 98000, "link": "ethernet", "link_up": True, "broker_reconnects": 1, "low_stack_tasks": 0}
    base.update(changes)
    return base


def wifi_health(**changes):
    return node_health(**dict({"link": "wifi", "rssi_dbm": -61}, **changes))


BOOT = {"cause": "panic", "reset_reason": "panic", "uptime_before_s": 4200, "heap_internal_free": 52000, "heap_internal_largest": 30000, "coredump": True, "deliberate": False, "guard": False}
GATE = {"closed": False, "transitions": 2, "close_free": 28672, "close_block": 12288, "open_free": 40960, "open_block": 16384}
SENSOR = {"sensor_id": 1, "model": "ld2450", "state": "reporting", "firmware_known": True, "firmware": "1.02.22062416", "bluetooth": "closed"}
RADAR_FACTS = {"perimeter_enabled": True, "masked": False, "wifi_jam": False, "bridge_open": False, "events_buffered": 0, "sensor_bluetooth_off": True}


def radar_health(**changes):
    return node_health(**dict({"family": "radar", "node_id": "radar-1", "board": "s3-eth", "sensors": [dict(SENSOR)], "radar": dict(RADAR_FACTS)}, **changes))


TASKS = [{"name": "radar", "stack_free": 900, "priority": 5, "state": "R"}, {"name": "node-health", "stack_free": 3000, "priority": 3, "state": "B"}]
PACKAGE: dict[str, Any] = {"detail": "package", "heap": {"internal_free": 90000, "internal_min": 70000, "internal_largest": 60000, "total_free": 5000000, "total_min": 4000000, "psram_free": 4900000},
           "tasks": TASKS, "resets": {"reason": "panic", "uptime_s": 4242, "guard_restarts_in_hour": 1}, "boot": dict(BOOT), "memory_gate": dict(GATE),
           "versions": {"firmware": "0.7.9", "idf": "v5.5.1", "board": "s3-eth", "sensors": [{"name": "ld2450-1", "version": "V1.02.22062416"}]},
           "config": {"wifi.mode": "station", "wifi.dhcp": "true", "wifi.channel": "6", "mqtt.heartbeat_s": "30", "mqtt.uri_host": "mqtts://broker.local:8883", "language": "es"},
           "coredump": {"present": True, "size": 41000, "summary": {"task": "radar", "reason": "Guru Meditation Error: LoadProhibited", "pc": "0x4200abcd", "backtrace": ["0x4200abcd", "0x40081234"], "app_sha256": "0123456789abcdef"}},
           "log": "I (100) mqtt: connecting\nW (200) wifi: password=***\n", "truncated": False}
LOG_PACKAGE = {"detail": "log", "log": "I (100) mqtt: connecting\n", "truncated": False}


def with_package(package, **changes):
    result = control_diagnostics()
    result["diagnostics"]["package"] = package
    result.update(changes)
    return result


def radar_event(**changes):
    base = {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 1760000000000, "boot": 123456789, "seq": 7, "event": "zone_occupied", "name": "garden", "sensor_id": 1, "track_id": 2,
            "movement": "walking", "value": 0}
    base.update(changes)
    return base


NODES = ["radar-1", "solar-1"]


def token_request(**changes):
    base = {"nodes": list(NODES), "ttl_s": 7200, "label": "support"}
    base.update(changes)
    return base


def token_created(**changes):
    base = {"id": "a1b2c3d4e5f6", "token": "armor-diag-" + "A" * 43, "scope": "read_only", "nodes": list(NODES), "label": "support", "created_at": "2026-01-01T10:00:00.000Z",
            "expires_at": "2026-01-01T12:00:00.000Z", "created_by": "ana"}
    base.update(changes)
    return base


def token_info(**changes):
    base = {"id": "a1b2c3d4e5f6", "scope": "read_only", "nodes": list(NODES), "label": "support", "created_at": "2026-01-01T10:00:00.000Z", "expires_at": "2026-01-01T12:00:00.000Z",
            "created_by": "ana", "status": "active", "uses": 0}
    base.update(changes)
    return base


def modes_doc(**changes):
    base = {"modes": {"away": {"exit_delay_s": 30}, "home": {"defends": ["zone:Hall", "zone:Kitchen", "node:garden"], "entry": ["device:front-door"], "entry_delay_s": 20},
                      "night": {"defends": ["zone:Hall", "zone:Kitchen", "zone:Living", "node:garden", "camera:porch"], "exit_delay_s": 10, "entry_delay_s": 45}},
            "schedule": [{"mode": "night", "days": [1, 2, 3, 4, 5, 6, 7], "at": "23:00"}, {"mode": "home", "days": [6, 7], "at": "08:30"}]}
    base.update(changes)
    return base


def modes_with(mode, **changes):
    document = modes_doc()
    document["modes"][mode] = changes
    return document


def profile(**changes):
    base = {"id": "night", "name": "Night", "base": "stay", "entry_delay_s": 45, "siren": True, "notify": "urgent",
            "zones": [{"id": "hall-motion", "armed": True}, {"id": "front-door", "delay": "entry"}, {"id": "garage", "armed": False}]}
    base.update(changes)
    return base


def alarm_profile_command(**changes):
    return alarm_command(**dict({"mode": "stay", "profile": profile()}, **changes))


def net_device(**changes):
    base = {"id": "14:2e:5e:00:00:01", "ip": "192.168.0.1", "mac": "14:2e:5e:00:00:01", "vendor": "Sagemcom Broadband SAS", "hostname": "router", "kind": "router", "os": "network gear",
            "online": True, "first_seen_ms": 1790000000000, "last_seen_ms": 1790000060000, "latency_ms": 1.4,
            "ports": [{"port": 80, "proto": "tcp", "service": "http", "banner": "Router login"}, {"port": 443, "proto": "tcp", "service": "https"}], "services": ["_http._tcp"]}
    base.update(changes)
    return base


def net_event(**changes):
    base = {"id": "e1", "kind": "new_device", "at_ms": 1790000030000, "device_id": "96:00:00:00:00:12", "detail": "A device that was never seen has joined the network"}
    base.update(changes)
    return base


def network(**changes):
    base = {"kind": "network", "node_id": "network-1", "timestamp_ms": 1790000060000,
            "interface": {"name": "Ethernet", "ip": "192.168.0.10", "cidr": "192.168.0.0/24", "gateway": "192.168.0.1", "rx_bps": 1200000, "tx_bps": 340000},
            "internet": {"state": "up", "since_ms": 1789990000000, "gateway_ok": True, "latency_ms": 12.5, "loss_percent": 0.0,
                         "probes": [{"target": "1.1.1.1", "kind": "tcp", "ok": True, "latency_ms": 11.2}, {"target": "8.8.8.8", "kind": "dns", "ok": True, "latency_ms": 13.8}],
                         "last_outage": {"started_ms": 1789900000000, "ended_ms": 1789900300000, "duration_s": 300}, "outages_24h": 1, "downtime_24h_s": 300},
            "devices": [net_device()], "events": [net_event()], "scan": {"last_ms": 1790000050000, "hosts": 254, "duration_ms": 9000}}
    base.update(changes)
    return base


def zone_feed(**changes):
    base = {"zone": "front-door", "state": "triggered", "battery_low": False}
    base.update(changes)
    return base


def voice_meta(**changes):
    base = {"language": "es", "encoding": "pcm_s16le", "sample_rate": 16000, "channels": 1}
    base.update(changes)
    return base


def voice_result(**changes):
    base = {"heard": "arm the system", "reply": "Arm the system? Say yes to confirm."}
    base.update(changes)
    return base


def alarm_policy(**changes):
    base = {"config_hash": True, "zone_feed": True, "zone_feed_signature": False}
    base.update(changes)
    return base


def server_alert(**changes):
    base = {"service": "armor-server", "event": "alarm.raised", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "alarm_id": "a1", "severity": "critical", "code": "smoke", "device_id": "smoke-1"}
    base.update(changes)
    return base


def orders(**changes):
    base = {"accepted": True, "commands": [{"id": "c0123456789", "type": "ping", "device_id": "14:2e:5e:00:00:01", "ip": "192.168.0.1"}]}
    base.update(changes)
    return base


def order(**changes):
    return orders(commands=[dict({"id": "c0123456789", "type": "ping", "device_id": "14:2e:5e:00:00:01", "ip": "192.168.0.1"}, **changes)])


def internet(**changes):
    return network(internet=dict(network()["internet"], **changes))


def dev(**changes):
    return network(devices=[net_device(**changes)])


def ai_observation(**changes):
    base = {"camera_id": "front-door", "severity": "review", "reasons": ["movement near the door"], "profile": "daylight", "motion": 0.62, "radar_tracks": 1}
    base.update(changes)
    return base


def vision_event(**changes):
    base = {"schema": "armor.vision.event/v1", "type": "alert", "camera_id": "front-door", "zone_id": "driveway", "zone_name": "Driveway", "track_id": 3, "label": "person",
            "confidence": 0.87, "box": [0.1, 0.2, 0.3, 0.6], "timestamp": 1000.5, "timestamp_ms": 1000500, "authorizes_action": False}
    base.update(changes)
    return base


def without(payload, key):
    return {name: value for name, value in payload.items() if name != key}


def inverter(**changes):
    base = {"kind": "inverter", "node_id": "solar-1", "device": "axpert-1", "timestamp_ms": 1000, "mode": "line", "grid_v": 232.0, "grid_hz": 50.0, "out_v": 230.0,
            "out_hz": 50.0, "out_va": 161, "out_w": 119, "load_percent": 3, "battery_v": 57.5, "battery_a": 12.0, "battery_percent": 100, "pv_v": 103.8, "pv_a": 14.0,
            "pv_w": 856, "heatsink_c": 69, "ac_charging": False, "pv_charging": True, "load_on": True, "warnings": []}
    base.update(changes)
    return base


def battery(**changes):
    base = {"kind": "battery", "node_id": "solar-1", "device": "us3000-1", "timestamp_ms": 3000, "modules": 2, "state": "discharging", "voltage_v": 49.87, "current_a": -2.59,
            "temperature_min_c": 19.5, "temperature_max_c": 25.0, "cell_min_v": 3.328, "cell_max_v": 3.349, "soc_percent": 88, "alarm": False,
            "stack": [{"n": 1, "present": True, "voltage_v": 49.872, "current_a": -1.28, "temperature_c": 22.0, "soc_percent": 88, "state": "Dischg"}, {"n": 2, "present": False}]}
    base.update(changes)
    return base


def solar_system(**changes):
    base = {"kind": "system", "node_id": "solar-1", "timestamp_ms": 5000, "inverters": 1, "batteries": 2, "pv_w": 856, "load_w": 119, "soc_percent": 88.5, "balance_w": 737, "alerts": []}
    base.update(changes)
    return base


def connection_event(**changes):
    base = {"id": 7, "at": "2026-01-01T10:00:00.000Z", "type": "connection", "action": "login", "client_kind": "studio", "client_id": "0123456789abcdef", "user": "ana", "origin": "local", "two_factor": False}
    base.update(changes)
    return base


def system_event(**changes):
    base = {"id": 8, "at": "2026-01-01T10:00:00.000Z", "type": "system", "category": "node", "action": "appeared", "subject": "alarm-1", "version": "0.3.7"}
    base.update(changes)
    return base


def connection_client(**changes):
    base = {"id": "0123456789abcdef", "kind": "android", "user": "ana", "app_version": "0.6.6", "first_seen": "2026-01-01T10:00:00.000Z", "last_seen": "2026-01-02T10:00:00.000Z", "active_sessions": 1, "logins_ok": 3, "logins_failed": 0}
    base.update(changes)
    return base


def daily_summary(**changes):
    base = {"date": "2026-01-01", "language": "en", "summary": {"schema": "armor-daily-summary/1", "totals": {"events": 3, "alarms": 2, "serious_alarms": 1, "false_alarms": 0},
            "by_type": {"alarm": 2, "power": 1}, "by_zone": {"-": 1, "garden": 1, "hall": 1}, "by_hour": [0, 3] + [0] * 22, "serious_alarms": [{"code": "intrusion", "node": "radar-1", "severity": "high", "t_s": 3600.0, "zone": "garden"}]},
            "findings": [], "text": "Daily summary\nEvents: 3; alarms: 2 (serious: 1, false: 0)."}
    base.update(changes)
    return base


def heatmap(**changes):
    base = {"schema": "armor.vision.heatmap/v1", "camera_id": "cam-front", "cols": 2, "rows": 2, "window_seconds": 300.0, "half_life_seconds": None, "at": 4.0, "accepted_positions": 3, "rejected_positions": 0,
            "total": 3.0, "max": 2.0, "normalization": "weight / max_weight; all zero when the maximum is zero", "weights": [[2.0, 0.0], [1.0, 0.0]], "normalized": [[1.0, 0.0], [0.5, 0.0]], "contains_images": False}
    base.update(changes)
    return base


cases: dict[str, list[Any]] = {
    "telemetry": [
        ("minimal, no targets", True, telemetry(targets=[])),
        ("a message that also says its kind", True, telemetry(kind="telemetry")),
        ("a message that says another kind", False, telemetry(kind="info")),
        ("one target", True, telemetry()),
        ("fifteen targets, the limit", True, telemetry(targets=[dict(track, track_id=i + 1, sensor_id=(i % 3) + 1) for i in range(15)])),
        ("zero lux", True, telemetry(lux=0)),
        ("lux at the sensor limit", True, telemetry(lux=200000)),
        ("negative coordinates and speed", True, telemetry(targets=[dict(track, x_mm=-5000, y_mm=-1, speed_mm_s=-785.4)])),
        ("node id with digits, dash and underscore", True, telemetry(node_id="node_2-b")),
        ("sixteen targets", False, telemetry(targets=[dict(track) for _ in range(16)])),
        ("node id with a line feed at the end", False, telemetry(node_id="north-1\n")),
        ("uppercase node id", False, telemetry(node_id="North-1")),
        ("node id starting with a dash", False, telemetry(node_id="-north")),
        ("node id too long", False, telemetry(node_id="a" * 65)),
        ("empty node id", False, telemetry(node_id="")),
        ("negative timestamp", False, telemetry(timestamp_ms=-1)),
        ("fractional timestamp", False, telemetry(timestamp_ms=1.5)),
        ("string timestamp", False, telemetry(timestamp_ms="1000")),
        ("boolean timestamp", False, telemetry(timestamp_ms=True)),
        ("negative lux", False, telemetry(lux=-0.1)),
        ("lux above the limit", False, telemetry(lux=200001)),
        ("boolean lux", False, telemetry(lux=True)),
        ("string lux", False, telemetry(lux="12")),
        ("missing lux", False, without(telemetry(), "lux")),
        ("missing targets", False, without(telemetry(), "targets")),
        ("targets is not a list", False, telemetry(targets={})),
        ("unknown top-level field", False, telemetry(extra=1)),
        ("target sensor 0", False, telemetry(targets=[dict(track, sensor_id=0)])),
        ("target sensor 4", False, telemetry(targets=[dict(track, sensor_id=4)])),
        ("target track 0", False, telemetry(targets=[dict(track, track_id=0)])),
        ("fractional track id", False, telemetry(targets=[dict(track, track_id=1.5)])),
        ("target with a missing field", False, telemetry(targets=[without(track, "speed_mm_s")])),
        ("target with an unknown field", False, telemetry(targets=[dict(track, z_mm=1)])),
        ("boolean coordinate", False, telemetry(targets=[dict(track, x_mm=True)])),
        ("target is not an object", False, telemetry(targets=[7])),
        ("not an object", False, [1, 2]),
    ],
    "health": [
        ("online node", True, {"node_id": "north-1", "timestamp_ms": 5, "online": True}),
        ("offline node", True, {"node_id": "north-1", "timestamp_ms": 0, "online": False}),
        ("a wall panel", True, {"node_id": "hall-panel", "timestamp_ms": 5, "online": True, "kind": "panel"}),
        ("a radar that says it is one", True, {"node_id": "north-1", "timestamp_ms": 5, "online": True, "kind": "radar"}),
        ("a kind that does not exist", False, {"node_id": "north-1", "timestamp_ms": 5, "online": True, "kind": "toaster"}),
        ("string online flag", False, {"node_id": "north-1", "timestamp_ms": 5, "online": "yes"}),
        ("numeric online flag", False, {"node_id": "north-1", "timestamp_ms": 5, "online": 1}),
        ("missing online", False, {"node_id": "north-1", "timestamp_ms": 5}),
        ("negative timestamp", False, {"node_id": "north-1", "timestamp_ms": -5, "online": True}),
        ("unknown field", False, {"node_id": "north-1", "timestamp_ms": 5, "online": True, "temp_c": 20}),
        ("uppercase node id", False, {"node_id": "NORTH", "timestamp_ms": 5, "online": True}),
    ],
    "info": [
        ("a node on the LAN", True, info()),
        ("a message that also says its kind", True, info(kind="info")),
        ("a message that says another kind", False, info(kind="command")),
        ("port at the top of the range", True, info(port=65535)),
        ("name of 48 characters", True, info(name="n" * 48)),
        ("name with accents", True, info(name="Perímetro norte")),
        ("uppercase node id", False, info(node_id="North-1")),
        ("empty name", False, info(name="")),
        ("name of 49 characters", False, info(name="n" * 49)),
        ("firmware with four parts, from 0.8.0 on", True, info(firmware="0.8.0.1")),
        ("firmware with a v", False, info(firmware="v0.2.3")),
        ("firmware with two parts", False, info(firmware="0.2")),
        ("firmware with five parts", False, info(firmware="0.8.0.1.2")),
        ("firmware with a line feed at the end", False, info(firmware="0.2.3\n")),
        ("address with a line feed at the end", False, info(ip="192.168.0.181\n")),
        ("node id with a line feed at the end", False, info(node_id="north-1\n")),
        ("address with three parts", False, info(ip="192.168.0")),
        ("address above 255", False, info(ip="192.168.0.256")),
        ("address with a leading zero", False, info(ip="192.168.0.01")),
        ("host name instead of an address", False, info(ip="node.local")),
        ("port 0", False, info(port=0)),
        ("port above 65535", False, info(port=65536)),
        ("string port", False, info(port="80")),
        ("missing address", False, without(info(), "ip")),
        ("unknown field", False, info(mac="34:85:18:00:00:01")),
        ("the contracts it was checked against, three parts", True, info(contract="0.8.0")),
        ("the contracts it was checked against, four parts", True, info(contract="0.8.0.7")),
        ("contracts with a v", False, info(contract="v0.8.0.7")),
        ("contracts with two parts", False, info(contract="0.8")),
        ("contracts with a line feed at the end", False, info(contract="0.8.0.7\n")),
        ("contracts as a number", False, info(contract=8)),
        ("contracts empty", False, info(contract="")),
    ],
    "solar_inverter": [
        ("a typical reading", True, inverter()),
        ("running on the battery with two warnings", True, inverter(mode="battery", warnings=["line_fail", "battery_low"], battery_a=-8.5)),
        ("unknown mode", True, inverter(mode="unknown")),
        ("everything at zero", True, inverter(grid_v=0, grid_hz=0, out_v=0, out_hz=0, out_va=0, out_w=0, load_percent=0, battery_v=0, battery_a=0, battery_percent=0, pv_v=0, pv_a=0, pv_w=0, heatsink_c=0)),
        ("a device name of 32 characters", True, inverter(device="d" * 32)),
        ("thirty-two warnings, the limit", True, inverter(warnings=["w%d" % i for i in range(32)])),
        ("an inverter whose dialect cannot ask for its warnings", True, inverter(warnings_known=False)),
        ("the energy the unit counts, its options, defaults and battery", True, inverter(energy={"day": "20210726", "pv_today_wh": 1200, "load_total_wh": 1000000}, options_on=["buzzer"], options_off=["power_saving"], defaults={"battery_bulk_v": 56.4, "battery_type": "agm"}, charge_current_options_a=[10, 20, 30], ac_charge_current_options_a=[2, 10], bms={"connected": True, "soc_percent": 100, "stop_charge": True, "bulk_v": 53.2})),
        ("an option the contract does not know", False, inverter(options_on=["turbo"])),
        ("an energy day that is not a date", False, inverter(energy={"day": "today"})),
        ("a battery of the inverter with a charge over a hundred percent", False, inverter(bms={"connected": True, "soc_percent": 101})),
        ("a mode the contract does not know", False, inverter(mode="sleeping")),
        ("uppercase device", False, inverter(device="Axpert-1")),
        ("device of 33 characters", False, inverter(device="d" * 33)),
        ("empty device", False, inverter(device="")),
        ("device starting with a dash", False, inverter(device="-axpert")),
        ("uppercase node id", False, inverter(node_id="Solar-1")),
        ("negative timestamp", False, inverter(timestamp_ms=-1)),
        ("the kind of a battery", False, inverter(kind="battery")),
        ("missing kind", False, without(inverter(), "kind")),
        ("missing mode", False, without(inverter(), "mode")),
        ("missing battery current", False, without(inverter(), "battery_a")),
        ("grid voltage above the limit", False, inverter(grid_v=601)),
        ("negative output power", False, inverter(out_w=-1)),
        ("battery percentage above 100", False, inverter(battery_percent=101)),
        ("battery current beyond the limit", False, inverter(battery_a=-1001)),
        ("heat-sink temperature below the limit", False, inverter(heatsink_c=-51)),
        ("string voltage", False, inverter(grid_v="230")),
        ("boolean voltage", False, inverter(grid_v=True)),
        ("numeric charging flag", False, inverter(ac_charging=1)),
        ("warnings is not a list", False, inverter(warnings="line_fail")),
        ("warnings_known that is not a boolean", False, inverter(warnings_known="no")),
        ("values that were held at a limit", True, inverter(clamped=["load_percent", "pv_v"])),
        ("clamped that is not a list", False, inverter(clamped="load_percent")),
        ("clamped with a number in it", False, inverter(clamped=[200])),
        ("warning that is not a name", False, inverter(warnings=["Line fail"])),
        ("thirty-three warnings", False, inverter(warnings=["w%d" % i for i in range(33)])),
        ("unknown field", False, inverter(model="Axpert King")),
        ("the serial number the unit says", True, inverter(serial="92931903102538")),
        ("a serial number with a space", False, inverter(serial="9293 1903")),
        ("a serial number that is too short", False, inverter(serial="1234567")),
        ("a serial number that is a number", False, inverter(serial=92931903102538)),
        ("the firmware the unit says", True, inverter(firmware="00041.54")),
        ("a firmware with a space", False, inverter(firmware="00041 54")),
        ("an empty firmware", False, inverter(firmware="")),
        ("the maker the inverter protocol tells", True, inverter(manufacturer="Victron Energy", manufacturer_source="deduced")),
        ("an empty maker", False, inverter(manufacturer="")),
        ("a maker that is too long", False, inverter(manufacturer="x" * 33)),
        ("a maker source that is not one of the two", False, inverter(manufacturer="Pylon", manufacturer_source="guessed")),
        ("the energy the panels have made in all", True, inverter(pv_energy_total_wh=1234567)),
        ("the three phases of an inverter", True, inverter(phases=[{"n": 1, "voltage_v": 230.1, "current_a": 4.2, "va": 966}, {"n": 2, "voltage_v": 229.4}, {"n": 3}])),
        ("a fourth phase", False, inverter(phases=[{"n": 4}])),
        ("an empty list of phases", False, inverter(phases=[])),
        ("a phase without its number", False, inverter(phases=[{"voltage_v": 230.0}])),
        ("a negative total energy", False, inverter(pv_energy_total_wh=-1)),
        ("a total energy as text", False, inverter(pv_energy_total_wh="12345")),
        ("the ratings of a 5 kVA unit", True, inverter(ratings={"grid_rating_v": 230.0, "out_rating_v": 230.0, "out_rating_hz": 50.0, "out_rating_va": 5000, "out_rating_w": 5000, "battery_rating_v": 48.0, "battery_recharge_v": 46.0, "battery_under_v": 42.0, "battery_bulk_v": 56.4, "battery_float_v": 54.0, "max_charge_a": 60, "max_ac_charge_a": 60, "battery_type": "agm", "input_range": "appliance", "output_priority": "solar_first", "charger_priority": "solar_and_utility"})),
        ("ratings with only what the unit said", True, inverter(ratings={"out_rating_va": 3000})),
        ("empty ratings", True, inverter(ratings={})),
        ("a battery type the contract does not know", False, inverter(ratings={"battery_type": "gel"})),
        ("an output priority the contract does not know", False, inverter(ratings={"output_priority": "grid"})),
        ("a charger priority the contract does not know", False, inverter(ratings={"charger_priority": "none"})),
        ("an input range the contract does not know", False, inverter(ratings={"input_range": "wide"})),
        ("a rated voltage above the limit", False, inverter(ratings={"battery_rating_v": 601})),
        ("a negative rated power", False, inverter(ratings={"out_rating_w": -1})),
        ("an unknown field in the ratings", False, inverter(ratings={"fuel": 1})),
        ("ratings that are not an object", False, inverter(ratings=[5000])),
        ("a second PV input", True, inverter(pv2_v=327.3, pv2_a=3.1, pv2_w=1026, pv_w=1882)),
        ("the second PV input at zero", True, inverter(pv2_v=0, pv2_a=0, pv2_w=0)),
        ("a second PV voltage above the limit", False, inverter(pv2_v=1501)),
        ("a negative second PV power", False, inverter(pv2_w=-1)),
        ("a second PV current as a string", False, inverter(pv2_a="3.1")),
        ("two units of a parallel system", True, inverter(units=[{"unit": 0, "serial": "92931701100510", "mode": "line", "fault_code": "00", "grid_v": 230.6, "out_v": 230.6, "out_va": 275, "out_w": 141, "load_percent": 5, "battery_v": 51.4, "battery_percent": 100, "pv_v": 83.3, "charging_a": 1}, {"unit": 1, "mode": "battery"}], total_out_w=312, total_out_va=574, total_load_percent=3, total_charging_a=2)),
        ("ten units, the limit", True, inverter(units=[{"unit": i, "mode": "line"} for i in range(10)])),
        ("eleven units", False, inverter(units=[{"unit": i % 10, "mode": "line"} for i in range(11)])),
        ("units that are not a list", False, inverter(units={"unit": 0, "mode": "line"})),
        ("a unit without its number", False, inverter(units=[{"mode": "line"}])),
        ("a unit without its mode", False, inverter(units=[{"unit": 0}])),
        ("a unit number of 10", False, inverter(units=[{"unit": 10, "mode": "line"}])),
        ("a unit with a mode the contract does not know", False, inverter(units=[{"unit": 0, "mode": "sleeping"}])),
        ("a unit with a one-digit fault code", False, inverter(units=[{"unit": 0, "mode": "fault", "fault_code": "7"}])),
        ("a unit with an unknown field", False, inverter(units=[{"unit": 0, "mode": "line", "colour": "red"}])),
        ("a negative total output power", False, inverter(total_out_w=-1)),
        ("the bus voltage", True, inverter(bus_v=381.5)),
        ("a bus voltage above 1500", False, inverter(bus_v=1501)),
        ("a negative bus voltage", False, inverter(bus_v=-1)),
        ("grid current and power told by the inverter, feeding the grid", True, inverter(grid_a=4.2, grid_w=-950, battery_w=-1200.5)),
        ("grid power taken from the grid", True, inverter(grid_w=2300)),
        ("a negative grid current", False, inverter(grid_a=-1)),
        ("a grid power beyond the limit", False, inverter(grid_w=1000001)),
        ("grid power as text", False, inverter(grid_w="12")),
        ("power taken from the grid, told as an import", True, inverter(grid_w=2300, grid_direction="import")),
        ("power fed to the grid, told as an export", True, inverter(grid_w=-950, grid_direction="export")),
        ("a grid power within the idle threshold", True, inverter(grid_w=12, grid_direction="idle")),
        ("a grid direction that is not one of the three", False, inverter(grid_w=2300, grid_direction="in")),
        ("panel current worked out by the node", True, inverter(pv_a_source="calculated")),
        ("a panel current source that is not one of the two", False, inverter(pv_a_source="guessed")),
        ("a third PV input", True, inverter(pv3_v=310.0, pv3_a=2.0, pv3_w=620)),
        ("a third PV voltage above the limit", False, inverter(pv3_v=1501)),
        ("a grid-tie inverter with no battery and no AC output of its own", True, inverter(battery_v=0, battery_a=0, battery_percent=0, out_v=0, out_hz=0, not_reported=["battery_v", "battery_a", "battery_percent", "out_v", "out_hz"])),
        ("not reported names a field that is not a required number", False, inverter(not_reported=["serial"])),
        ("not reported that is not a list", False, inverter(not_reported="battery_v")),
        ("seventeen names not reported", False, inverter(not_reported=["grid_v"] * 17)),
        ("not an object", False, [1, 2]),
    ],
    "solar_battery": [
        ("a stack of two modules, one not there", True, battery()),
        ("what a battery management system adds", True, battery(power_w=-129.2, balancing=3, protecting=False, charge_mos=1, discharge_mos=1)),
        ("a protection active", True, battery(protecting=True, charge_mos=5, discharge_mos=1, balancing=0)),
        ("what the first battery says of the whole stack", True, battery(bms_system={"modules_total": 8, "modules_present": 8, "modules_sleep": 0, "soc_percent": 99, "health_percent": 95, "remaining_ah": 396.23, "full_capacity_ah": 400.1, "charge_voltage_v": 53.25, "discharge_voltage_v": 45.0, "charge_current_a": 84.8, "discharge_current_a": 212.0})),
        ("a stack summary with a negative current limit", False, battery(bms_system={"discharge_current_a": -212})),
        ("a stack summary with an unknown member", False, battery(bms_system={"voltage_v": 50})),
        ("power as a string", False, battery(power_w="12")),
        ("balancing a fractional number of cells", False, battery(balancing=2.5)),
        ("balancing a negative number of cells", False, battery(balancing=-1)),
        ("ten modules with a hundred cells balancing", True, battery(modules=10, balancing=100, stack=[{"n": i + 1, "present": True, "cells_v": [3.45] * 15} for i in range(10)])),
        ("every cell of sixteen modules of thirty-two balancing", True, battery(modules=16, balancing=512, stack=[{"n": i + 1, "present": True} for i in range(16)])),
        ("more cells balancing than a stack has", False, battery(balancing=513)),
        ("a stack current that sixteen modules can add up to", True, battery(current_a=-1600.0)),
        ("a stack current above what sixteen modules add up to", False, battery(current_a=16000.5)),
        ("a mosfet code above 255", False, battery(charge_mos=256)),
        ("protecting as a number", False, battery(protecting=1)),
        ("charging", True, battery(state="charging", current_a=12.4)),
        ("idle", True, battery(state="idle", current_a=0.1)),
        ("state of charge left out", True, without(battery(), "soc_percent")),
        ("no module present", True, {"kind": "battery", "node_id": "solar-1", "device": "us3000-2", "timestamp_ms": 4000, "modules": 0, "stack": []}),
        ("sixteen modules, the limit", True, battery(modules=16, stack=[{"n": i + 1, "present": True} for i in range(16)])),
        ("an alarm", True, battery(alarm=True)),
        ("a module with its fifteen cells and temperatures", True, battery(stack=[{"n": 1, "present": True, "voltage_v": 49.872, "soc_percent": 88, "cells_v": [3.324 + 0.001 * i for i in range(15)], "temperatures_c": [22.0, 21.5, 22.5, 23.0, 21.0]}])),
        ("a module with the counters of its history", True, battery(stack=[{"n": 1, "present": True, "counters": {"bat_ov_times": 755, "bat_hv_times": 0, "coc_times": 1, "data_items": 2411, "dsg_cap": 149287073}}])),
        ("a module with no counters", True, battery(stack=[{"n": 1, "present": True, "counters": {}}])),
        ("a counter name in capitals", False, battery(stack=[{"n": 1, "present": True, "counters": {"Bat_OV": 1}}])),
        ("a counter name with a space", False, battery(stack=[{"n": 1, "present": True, "counters": {"bat ov": 1}}])),
        ("a negative counter", False, battery(stack=[{"n": 1, "present": True, "counters": {"bat_ov_times": -1}}])),
        ("a counter with a fraction", False, battery(stack=[{"n": 1, "present": True, "counters": {"bat_ov_times": 1.5}}])),
        ("a counter as a string", False, battery(stack=[{"n": 1, "present": True, "counters": {"bat_ov_times": "5"}}])),
        ("a counter above the limit", False, battery(stack=[{"n": 1, "present": True, "counters": {"bat_ov_times": 10000000000}}])),
        ("counters that are a list", False, battery(stack=[{"n": 1, "present": True, "counters": [1, 2]}])),
        ("a module with its model and limits", True, battery(stack=[{"n": 1, "present": True, "model": "US2000", "cell_count": 15, "max_charge_a": 53.0, "max_discharge_a": 55.0, "console_baud": 19200, "board_version": "V10R04", "main_soft_version": "B68.2.0.0", "soft_version": "V2.6"}])),
        ("a module with its serial number and chip", True, battery(stack=[{"n": 1, "present": True, "model": "US3000C", "serial": "TEST00AE20000001", "board": "NF4.E2", "chip": "newer", "specification": "48V/74AH", "boot_version": "V2.1", "comm_version": "V2.0", "release_date": "00-01-01"}])),
        ("a chip that cannot be told, with no serial number", True, battery(stack=[{"n": 1, "present": True, "chip": "unknown"}])),
        ("a US2000 Plus told by its model alone: the TM4C123 chip", True, battery(stack=[{"n": 1, "present": True, "model": "US2KBPL", "chip": "tm4c123"}])),
        ("a chip that is not one of the four", False, battery(stack=[{"n": 1, "present": True, "chip": "guess"}])),
        ("a module read through the console of port 3", True, battery(stack=[{"n": 1, "present": True, "console_port": 3}])),
        ("a console port past the last port of a node", False, battery(stack=[{"n": 1, "present": True, "console_port": 11}])),
        ("a console port of zero", False, battery(stack=[{"n": 1, "present": True, "console_port": 0}])),
        ("a serial number with a space", False, battery(stack=[{"n": 1, "present": True, "serial": "TEST 0001"}])),
        ("an empty serial number", False, battery(stack=[{"n": 1, "present": True, "serial": ""}])),
        ("a serial number that is too long", False, battery(stack=[{"n": 1, "present": True, "serial": "T" * 25}])),
        ("a board with a space", False, battery(stack=[{"n": 1, "present": True, "board": "NF4 E2"}])),
        ("an empty specification", False, battery(stack=[{"n": 1, "present": True, "specification": ""}])),
        ("a software version that is too long", False, battery(stack=[{"n": 1, "present": True, "soft_version": "x" * 25}])),
        ("an empty model", False, battery(stack=[{"n": 1, "present": True, "model": ""}])),
        ("a model that is too long", False, battery(stack=[{"n": 1, "present": True, "model": "x" * 25}])),
        ("a negative current limit", False, battery(stack=[{"n": 1, "present": True, "max_charge_a": -1}])),
        ("the health of the cells", True, battery(stack=[{"n": 1, "present": True, "soh_counts": [0] * 6 + [13] + [0] * 8, "soh_abnormal": [6]}])),
        ("a health count that is negative", False, battery(stack=[{"n": 1, "present": True, "soh_counts": [-1], "soh_abnormal": []}])),
        ("a module with three cells not read and its states", True, battery(stack=[{"n": 1, "present": True, "cells_v": [3.3, 0, 0, 0], "cells_unread": [1, 2, 3], "flags": [{"column": "base", "word": "SysError"}, {"column": "voltage", "word": "UV", "cell": 1}]}])),
        ("a state of a column that is not one", False, battery(stack=[{"n": 1, "present": True, "flags": [{"column": "colour", "word": "OV"}]}])),
        ("a state with no word", False, battery(stack=[{"n": 1, "present": True, "flags": [{"column": "voltage"}]}])),
        ("a state with a word that is too long", False, battery(stack=[{"n": 1, "present": True, "flags": [{"column": "voltage", "word": "x" * 17}]}])),
        ("a state with an unknown field", False, battery(stack=[{"n": 1, "present": True, "flags": [{"column": "voltage", "word": "OV", "level": 2}]}])),
        ("a cell not read beyond the last one", False, battery(stack=[{"n": 1, "present": True, "cells_unread": [32]}])),
        ("a module counted out as absent", True, battery(modules=1, modules_absent=1, stack=[{"n": 1, "present": True}, {"n": 2, "present": False, "absent": True}])),
        ("a module that is not absent says so", True, battery(stack=[{"n": 1, "present": True, "absent": False}])),
        ("an absent flag that is not a boolean", False, battery(stack=[{"n": 1, "present": False, "absent": "yes"}])),
        ("no module absent is not counted", False, battery(modules_absent=0)),
        ("more absent modules than a stack has", False, battery(modules_absent=17)),
        ("the cells the battery balances", True, battery(stack=[{"n": 1, "present": True, "cells_v": [3.3, 3.31, 3.32], "cells_balancing": [0, 2]}])),
        ("no cell balancing is an empty list", True, battery(stack=[{"n": 1, "present": True, "cells_balancing": []}])),
        ("a balancing cell beyond the last one", False, battery(stack=[{"n": 1, "present": True, "cells_balancing": [32]}])),
        ("a balancing cell that is not a number", False, battery(stack=[{"n": 1, "present": True, "cells_balancing": ["a"]}])),
        ("two figures that came impossible and were left out", True, battery(stack=[{"n": 1, "present": True, "left_out": ["current", "cells"]}])),
        ("a figure left out that is not one", False, battery(stack=[{"n": 1, "present": True, "left_out": ["colour"]}])),
        ("the maker a module reports", True, battery(manufacturer="Pylon", manufacturer_source="reported", stack=[{"n": 1, "present": True, "manufacturer": "Pylon", "manufacturer_source": "reported"}])),
        ("a deduced maker of a module", True, battery(stack=[{"n": 1, "present": True, "manufacturer": "Daly", "manufacturer_source": "deduced"}])),
        ("an empty maker of a module", False, battery(stack=[{"n": 1, "present": True, "manufacturer": ""}])),
        ("a maker of a module that is too long", False, battery(stack=[{"n": 1, "present": True, "manufacturer": "x" * 33}])),
        ("a maker of a module from nowhere", False, battery(stack=[{"n": 1, "present": True, "manufacturer_source": "guessed"}])),
        ("a lithium titanate pack with the limits of its port", True, battery(chemistry="lto", nominal_v=48, cell_limits={"low_alarm_v": 1.8, "low_warn_v": 2.0, "high_warn_v": 2.7, "high_alarm_v": 2.8})),
        ("a chemistry that is not one of the three", False, battery(chemistry="lead")),
        ("a nominal voltage that is not 12, 24 or 48", False, battery(nominal_v=36)),
        ("cell limits with one missing", False, battery(chemistry="li-ion", cell_limits={"low_alarm_v": 3.0, "low_warn_v": 3.2, "high_warn_v": 4.15})),
        ("a maker the owner wrote in the port settings", True, battery(manufacturer="Turbo Energy", manufacturer_source="configured", stack=[{"n": 1, "present": True, "manufacturer": "Turbo Energy", "manufacturer_source": "configured"}])),
        ("the date a battery management system says it was made", True, battery(stack=[{"n": 1, "present": True, "manufacture_date": "2022-03-28"}])),
        ("a manufacture date with month thirteen", False, battery(stack=[{"n": 1, "present": True, "manufacture_date": "2022-13-01"}])),
        ("the clock of the battery", True, battery(stack=[{"n": 1, "present": True, "battery_time": "2025-03-09 19:01:42"}])),
        ("a battery clock without the seconds", False, battery(stack=[{"n": 1, "present": True, "battery_time": "2025-03-09 19:01"}])),
        ("the charge every cell counts in mAh", True, battery(stack=[{"n": 1, "present": True, "cells_capacity_mah": [33424, 33400]}])),
        ("a negative cell charge", False, battery(stack=[{"n": 1, "present": True, "cells_capacity_mah": [-1]}])),
        ("thirty-three cell charges", False, battery(stack=[{"n": 1, "present": True, "cells_capacity_mah": [1] * 33}])),
        ("a cell index above the limit", False, battery(stack=[{"n": 1, "present": True, "soh_counts": [0], "soh_abnormal": [32]}])),
        ("the newest entry of the event log", True, battery(stack=[{"n": 1, "present": True, "last_event": {"index": 754, "time": "25-03-09 19:01:42", "voltage_v": 51.753, "current_a": 0, "temperature_c": 36, "percent": 52, "base_state": "Charge", "voltage_state": "OV", "power_events": "0x2 PHV", "battery_events": "0x4 BVNOR", "system_fault": "0x0"}}])),
        ("an event with only its index and time", True, battery(stack=[{"n": 1, "present": True, "last_event": {"index": 1, "time": "17-05-13 20:52:58"}}])),
        ("an event with no time", False, battery(stack=[{"n": 1, "present": True, "last_event": {"index": 1}}])),
        ("an event with a field of its own", False, battery(stack=[{"n": 1, "present": True, "last_event": {"index": 1, "time": "17-05-13 20:52:58", "decoded": "overvoltage"}}])),
        ("a module with thirty-two cells, the limit", True, battery(stack=[{"n": 1, "present": True, "cells_v": [3.3] * 32}])),
        ("a module with no cells listed", True, battery(stack=[{"n": 1, "present": True, "cells_v": []}])),
        ("thirty-three cells", False, battery(stack=[{"n": 1, "present": True, "cells_v": [3.3] * 33}])),
        ("a cell above ten volts", False, battery(stack=[{"n": 1, "present": True, "cells_v": [10.5]}])),
        ("a negative cell voltage", False, battery(stack=[{"n": 1, "present": True, "cells_v": [-0.1]}])),
        ("a cell voltage as a string", False, battery(stack=[{"n": 1, "present": True, "cells_v": ["3.3"]}])),
        ("cells that are not a list", False, battery(stack=[{"n": 1, "present": True, "cells_v": 3.3}])),
        ("nine temperature sensors", False, battery(stack=[{"n": 1, "present": True, "temperatures_c": [20.0] * 9}])),
        ("a temperature beyond the limit", False, battery(stack=[{"n": 1, "present": True, "temperatures_c": [201.0]}])),
        ("every temperature sensor of a module with what it measures", True, battery(stack=[{"n": 1, "present": True, "temperatures_c": [24.0, 22.0, 22.5, 23.0, 26.0], "temperature_low_c": 22.0, "temperature_high_c": 23.0, "temperature_sensors": [{"kind": "bms", "c": 24.0, "state": "Normal"}, {"kind": "cells", "label": "1-5", "c": 22.0}, {"kind": "cells", "label": "6-10", "c": 22.5}, {"kind": "cells", "label": "11-15", "c": 23.0}, {"kind": "mos", "c": 26.0, "state": "High"}]}])),
        ("a temperature sensor of a kind that is not one", False, battery(stack=[{"n": 1, "present": True, "temperature_sensors": [{"kind": "air", "c": 20.0}]}])),
        ("a temperature sensor with no reading", False, battery(stack=[{"n": 1, "present": True, "temperature_sensors": [{"kind": "bms"}]}])),
        ("a temperature sensor label with a slash", False, battery(stack=[{"n": 1, "present": True, "temperature_sensors": [{"kind": "cells", "label": "1/5", "c": 20.0}]}])),
        ("nine labelled temperature sensors", False, battery(stack=[{"n": 1, "present": True, "temperature_sensors": [{"kind": "probe", "c": 20.0}] * 9}])),
        ("a lowest cell temperature below the limit", False, battery(stack=[{"n": 1, "present": True, "temperature_low_c": -51}])),
        ("the charge every cell counts", True, battery(stack=[{"n": 1, "present": True, "cells_coulomb_percent": [88] * 15}])),
        ("a cell charge above a hundred", False, battery(stack=[{"n": 1, "present": True, "cells_coulomb_percent": [101]}])),
        ("the hardware deduced from the serial number", True, battery(stack=[{"n": 1, "present": True, "model": "US3000C", "serial": "K21000EC3000001", "hardware": {"source": "deduced_serial", "year": 2021, "plant": "K", "revision": "C3", "board": "MMCB_US04_V21R02", "cells_series": 15, "family": "us_c", "part": "N32G455VEL7"}}])),
        ("the hardware of a UP2500 by its model alone", True, battery(stack=[{"n": 1, "present": True, "model": "UP2500", "hardware": {"source": "deduced_serial", "cells_series": 8, "family": "up2500", "board": "8S"}}])),
        ("a hardware part in lower case", False, battery(stack=[{"n": 1, "present": True, "hardware": {"source": "deduced_serial", "part": "stm32"}}])),
        ("hardware with no source", False, battery(stack=[{"n": 1, "present": True, "hardware": {"year": 2021}}])),
        ("hardware with a year before 2010", False, battery(stack=[{"n": 1, "present": True, "hardware": {"source": "reported", "year": 2009}}])),
        ("hardware with a plant of two letters", False, battery(stack=[{"n": 1, "present": True, "hardware": {"source": "reported", "plant": "PK"}}])),
        ("hardware with an unknown member", False, battery(stack=[{"n": 1, "present": True, "hardware": {"source": "reported", "chip": "x"}}])),
        ("a stack whose mix of modules is wrong", True, battery(mix_notes=["cells_mismatch", "master_older"])),
        ("a mix note that is not one", False, battery(mix_notes=["colour"])),
        ("what a battery on CAN allows and asks", True, battery(bms_system={"charge_voltage_v": 53.2, "discharge_voltage_v": 47.0, "charge_allowed": True, "discharge_allowed": True, "force_charge": False})),
        ("a charge permission as a number", False, battery(bms_system={"charge_allowed": 1})),
        ("capacities, model and cycles", True, battery(model="US3000C", capacity_ah=140.5, full_capacity_ah=148.0, energy_kwh=7.0, cycles=312,
                                                       stack=[{"n": 1, "present": True, "capacity_ah": 70.2, "full_capacity_ah": 74.0, "cycles": 312}])),
        ("health of the stack and of a module", True, battery(health_percent=78, stack=[{"n": 1, "present": True, "health_percent": 100}, {"n": 2, "present": True, "health_percent": 56}])),
        ("health of zero", True, battery(health_percent=0)),
        ("health above 100", False, battery(health_percent=101)),
        ("fractional health", False, battery(health_percent=55.5)),
        ("a module with negative health", False, battery(stack=[{"n": 1, "present": True, "health_percent": -1}])),
        ("a model of 24 characters", True, battery(model="m" * 24)),
        ("an empty model", False, battery(model="")),
        ("a model of 25 characters", False, battery(model="m" * 25)),
        ("a negative capacity", False, battery(capacity_ah=-1)),
        ("a capacity above the limit", False, battery(full_capacity_ah=100001)),
        ("negative energy", False, battery(energy_kwh=-0.1)),
        ("fractional cycles", False, battery(cycles=1.5)),
        ("a module with a negative capacity", False, battery(stack=[{"n": 1, "present": True, "capacity_ah": -5}])),
        ("a module with fractional cycles", False, battery(stack=[{"n": 1, "present": True, "cycles": 2.5}])),
        ("seventeen modules", False, battery(modules=17)),
        ("seventeen entries in the stack", False, battery(stack=[{"n": (i % 16) + 1, "present": True} for i in range(17)])),
        ("a state that is not one of the three", False, battery(state="full")),
        ("state of charge above 100", False, battery(soc_percent=101)),
        ("state of charge as a null", False, battery(soc_percent=None)),
        ("fractional state of charge", False, battery(soc_percent=88.5)),
        ("cell voltage above the limit", False, battery(cell_max_v=10.1)),
        ("missing stack", False, without(battery(), "stack")),
        ("missing modules", False, without(battery(), "modules")),
        ("modules as a string", False, battery(modules="2")),
        ("module number 0", False, battery(stack=[{"n": 0, "present": True}])),
        ("module without its presence", False, battery(stack=[{"n": 1}])),
        ("module with an unknown field", False, battery(stack=[{"n": 1, "present": True, "cells": 15}])),
        ("module state of 17 characters", False, battery(stack=[{"n": 1, "present": True, "state": "s" * 17}])),
        ("the kind of an inverter", False, battery(kind="inverter")),
        ("uppercase device", False, battery(device="US3000")),
        ("unknown field", False, battery(serial="PPTBH01")),
    ],
    "electrical": [
        ("a whole channel", True, electrical()),
        ("no channels yet", True, electrical(channels=[])),
        ("sixteen channels, the limit", True, electrical(channels=[{"id": f"c{i}", "domain": "ac"} for i in range(16)])),
        ("a DC channel", True, channel(domain="dc", voltage_v=52.1, current_a=-14.2, power_w=-740.0)),
        ("a node that says it may switch", True, electrical(switching_enabled=True)),
        ("an open switch and an alarm", True, channel(state="open", alarm=True, alarm_code="over_current")),
        ("power fed to the network", True, channel(power_w=-1500.0)),
        ("seventeen channels", False, electrical(channels=[{"id": f"c{i}", "domain": "ac"} for i in range(17)])),
        ("a channel with no domain", False, electrical(channels=[{"id": "ch1"}])),
        ("a channel with no id", False, electrical(channels=[{"domain": "ac"}])),
        ("a domain that is neither AC nor DC", False, channel(domain="hv")),
        ("uppercase channel id", False, channel(id="Grid")),
        ("a channel id of 33 characters", False, electrical(channels=[{"id": "c" * 33, "domain": "ac"}])),
        ("voltage above the limit", False, channel(voltage_v=1000.5)),
        ("negative voltage", False, channel(voltage_v=-1)),
        ("current beyond the limit", False, channel(current_a=1000.5)),
        ("negative energy", False, channel(energy_kwh=-0.1)),
        ("a power that the node only estimated", True, channel(power_estimated=True)),
        ("power_estimated that is not a boolean", False, channel(power_estimated="yes")),
        ("a channel that says how old its reading is and how many requests failed", True, channel(reading_age_ms=1200, errors=3)),
        ("a negative reading age", False, channel(reading_age_ms=-1)),
        ("an error count that is not a whole number", False, channel(errors=1.5)),
        ("power factor above 1", False, channel(power_factor=1.01)),
        ("frequency above 100", False, channel(frequency_hz=100.1)),
        ("a state that is a command", False, channel(state="close")),
        ("an alarm code with capitals", False, channel(alarm_code="OverCurrent")),
        ("an empty label", False, channel(label="")),
        ("a string where a number should be", False, channel(voltage_v="231")),
        ("an unknown field in a channel", False, channel(relay_pin=4)),
        ("an unknown field in the message", False, electrical(command="close")),
        ("a message of another kind", False, electrical(kind="inverter")),
        ("missing channels", False, {"kind": "electrical", "node_id": "electrical-1", "timestamp_ms": 5000}),
        ("a node id with a space", False, electrical(node_id="my node")),
        ("negative timestamp", False, electrical(timestamp_ms=-1)),
        ("channels that are not a list", False, electrical(channels={"id": "grid"})),
        ("a transfer switch in a state message", True, with_switch()),
        ("a switch that is closing", True, with_switch(a_closed=False, selected="none", wanted="b", closing=True, armed=False)),
        ("an armed switch with nothing closed", True, with_switch(a_closed=False, selected="none", wanted="none", armed=True)),
        ("a latched fault, everything open", True, with_switch(a_closed=False, selected="none", wanted="none", fault="did_not_close")),
        ("both contacts closed, a fault", True, with_switch(b_closed=True, selected="none", wanted="none", fault="both_closed")),
        ("a switch with no label or sources", True, electrical(switches=[{k: v for k, v in switch().items() if k not in ("label", "source_a", "source_b")}])),
        ("no switches at all", True, electrical(switches=[])),
        ("four switches, the limit", True, electrical(switches=[switch(id=f"t{i}") for i in range(4)])),
        ("five switches", False, electrical(switches=[switch(id=f"t{i}") for i in range(5)])),
        ("a switch id twice", False, electrical(switches=[switch(), switch()]), True),
        ("a switch without its contacts", False, electrical(switches=[{k: v for k, v in switch().items() if k != "a_closed"}])),
        ("a switch without its fault", False, electrical(switches=[{k: v for k, v in switch().items() if k != "fault"}])),
        ("a switch of a kind that does not exist", False, with_switch(kind="breaker")),
        ("a source that is not a source", False, with_switch(selected="c")),
        ("a wanted state that is a command", False, with_switch(wanted="close_a")),
        ("a fault outside the list", False, with_switch(fault="welded")),
        ("a contact that is a string", False, with_switch(a_closed="true")),
        ("a switch with an unknown field", False, with_switch(coil_pin=4)),
        ("a switch id with capitals", False, with_switch(id="Transfer")),
        ("an empty switch label", False, with_switch(label="")),
        ("switches that are not a list", False, electrical(switches={"id": "transfer"})),
    ],
    "electrical_command": [
        ("arm a switch", True, command()),
        ("open a switch", True, command(action="open")),
        ("acknowledge a fault", True, command(action="acknowledge")),
        ("close onto source A with its token", True, command(action="close_a", token="ab12cd34ef56ab12")),
        ("close onto source B with its token", True, command(action="close_b", token="ab12cd34ef56ab12")),
        ("a token of eight characters, the shortest", True, command(action="close_a", token="ab12cd34")),
        ("close with no token", False, command(action="close_a"), True),
        ("an arm that carries a token", False, command(token="ab12cd34ef56ab12"), True),
        ("an open that carries a token", False, command(action="open", token="ab12cd34ef56ab12"), True),
        ("an action outside the list", False, command(action="toggle")),
        ("an action that is a source", False, command(action="a")),
        ("uppercase action", False, command(action="ARM")),
        ("a token of seven characters", False, command(action="close_a", token="ab12cd3")),
        ("a token of 33 characters", False, command(action="close_a", token="a" * 33)),
        ("a token with capitals", False, command(action="close_a", token="AB12CD34EF56AB12")),
        ("a command id of seven characters", False, command(command_id="c0ffee0")),
        ("a command id of seventeen hexadecimal digits", False, command(command_id="c0ffee01234567890")),
        ("a command id of sixteen letters and digits that are not hexadecimal", False, command(command_id="c0ffeezz12345678")),
        ("a command id of eight characters, as the first draft allowed", False, command(command_id="c0ffee01")),
        ("a command id with a dash", False, command(command_id="c0ffee01-2345")),
        ("no command id", False, {k: v for k, v in command().items() if k != "command_id"}),
        ("no switch", False, {k: v for k, v in command().items() if k != "switch"}),
        ("no action", False, {k: v for k, v in command().items() if k != "action"}),
        ("a switch id with a space", False, command(switch="my switch")),
        ("a node id with a space", False, command(node_id="my node")),
        ("negative timestamp", False, command(timestamp_ms=-1)),
        ("the kind of a state message", False, command(kind="electrical")),
        ("an unknown field", False, command(force=True)),
        ("a coil to drive directly", False, command(coil="a")),
    ],
    "electrical_result": [
        ("an open, accepted", True, result()),
        ("an arm, accepted, with its token", True, result(action="arm", token="ab12cd34ef56ab12")),
        ("a close, accepted", True, result(action="close_a")),
        ("a close refused: not armed", True, result(action="close_a", accepted=False, refusal="not_armed")),
        ("a close refused: switching is off", True, result(action="close_b", accepted=False, refusal="disabled")),
        ("an arm refused: a fault is latched", True, result(action="arm", accepted=False, refusal="fault")),
        ("an acknowledge refused: contacts not open", True, result(action="acknowledge", accepted=False, refusal="not_confirmed_open")),
        ("a command to a switch it does not have", True, result(switch="nothing", accepted=False, refusal="unknown_switch")),
        ("a wrong token", True, result(action="close_a", accepted=False, refusal="bad_token")),
        ("a node that cannot do it", True, result(action="close_a", accepted=False, refusal="not_supported")),
        ("accepted with a refusal", False, result(refusal="disabled"), True),
        ("refused with refusal none", False, result(accepted=False), True),
        ("a token in the result of an open", False, result(token="ab12cd34ef56ab12"), True),
        ("a token in the result of a refused arm", False, result(action="arm", accepted=False, refusal="disabled", token="ab12cd34ef56ab12"), True),
        ("an accepted arm without a token", False, result(action="arm"), True),
        ("a refusal outside the list", False, result(accepted=False, refusal="welded")),
        ("an action outside the list", False, result(action="toggle")),
        ("accepted as a string", False, result(accepted="true")),
        ("no command id", False, {k: v for k, v in result().items() if k != "command_id"}),
        ("no refusal", False, {k: v for k, v in result().items() if k != "refusal"}),
        ("no accepted", False, {k: v for k, v in result().items() if k != "accepted"}),
        ("a command id of seven characters", False, result(command_id="c0ffee0")),
        ("a command id of eight characters, as the first draft allowed", False, result(command_id="c0ffee01")),
        ("a token with capitals", False, result(action="arm", token="AB12CD34EF56AB12")),
        ("the kind of a command", False, result(kind="electrical_command")),
        ("a node id with a space", False, result(node_id="my node")),
        ("an unknown field", False, result(detail="welded")),
    ],
    "solar_battery_command": [
        ("arm an output", True, bat_command()),
        ("execute with its token", True, bat_execute()),
        ("cancel", True, bat_without(bat_command(action="cancel"), "op", "params", "serial")),
        ("a piece of an image", True, bat_stage()),
        ("a piece of 344 characters", True, bat_stage(data="A" * 344)),
        ("arm the clock", True, bat_command(op="set_clock", params={})),
        ("arm the clock without params", True, bat_without(bat_command(op="set_clock"), "params")),
        ("a battery with no serial yet", True, bat_command(op="set_clock", params={}, serial="NOSERIAL")),
        ("write the barcode", True, bat_command(op="write_barcode", params={"serial": "H000000C30000001"})),
        ("set the module voltages", True, bat_command(op="limits_set", params={"group": "module_voltage", "values": dict(MODULE_VOLTAGE)})),
        ("set the temperatures", True, bat_command(op="limits_set", params={"group": "temperature", "values": dict(TEMPERATURE)})),
        ("enable two protections", True, bat_command(op="protections_set", params={"items": {"bov": "en", "coc": "en"}})),
        ("disable a protection, risk accepted", True, bat_command(op="protections_set", params={"items": {"bov": "dis"}, "accept_risk": True})),
        ("clear the event records", True, bat_command(op="clear_data", params={"which": "event"})),
        ("send a firmware image", True, bat_command(op="firmware_update", params={"image_size": 200000, "image_crc32": 305419896, "image_version": "2.4"})),
        ("send a firmware image and erase the memory", True, bat_command(op="firmware_update", params={"image_size": 200000, "image_crc32": 305419896, "image_version": "2.4", "clear_eeprom": True})),
        ("an expert line that only reads", True, bat_command(op="expert_command", params={"line": "pwr"})),
        ("an action outside the list", False, bat_command(action="run")),
        ("an operation outside the list", False, bat_command(op="format")),
        ("a free command as an operation", False, bat_command(op="ctrl cfet on")),
        ("port 0", False, bat_command(port=0)),
        ("port 11", False, bat_command(port=11)),
        ("port as a string", False, bat_command(port="2")),
        ("a command id of seven characters", False, bat_command(command_id="b0b0b0b")),
        ("a command id of eight characters, as the first draft allowed", False, bat_command(command_id="b0b0b0b0")),
        ("a command id with capitals", False, bat_command(command_id="B0B0B0B012345678")),
        ("a token with capitals", False, dict(bat_execute(), token="0123456789ABCDEF0123456789ABCDEF")),
        ("a token of 31 characters", False, dict(bat_execute(), token="0123456789abcdef0123456789abcde")),
        ("a serial with a space", False, bat_command(serial="PPTBH0220 409223")),
        ("a serial of seven characters", False, bat_command(serial="PPTBH02")),
        ("a node id with a space", False, bat_command(node_id="my node")),
        ("negative timestamp", False, bat_command(timestamp_ms=-1)),
        ("the kind of a result", False, bat_command(kind="solar_battery_result")),
        ("an unknown field", False, bat_command(password="x")),
        ("the service password as a field", False, bat_command(service_password="x")),
        ("params that are a list", False, bat_command(params=[1])),
        ("a piece with a data of 345 characters", False, bat_stage(data="A" * 345)),
        ("a piece with data that is not base64", False, bat_stage(data="@@@@")),
        ("a piece below the smallest image", False, bat_stage(size=100)),
        ("a piece above the largest image", False, bat_stage(size=524289)),
        ("a piece with an index past the end", False, bat_stage(index=2048)),
        ("a piece with an unknown field", False, bat_stage(path="x")),
        ("an arm with no operation", False, bat_without(bat_command(), "op"), True),
        ("an arm with no serial", False, bat_without(bat_command(), "serial"), True),
        ("an arm that carries a token", False, bat_command(token="0123456789abcdef0123456789abcdef"), True),
        ("an execute with no token", False, bat_without(bat_execute(), "token"), True),
        ("an execute with no serial", False, bat_without(bat_execute(), "serial"), True),
        ("a cancel that carries an operation", False, bat_without(bat_command(action="cancel"), "params", "serial"), True),
        ("a stage with no piece", False, bat_without(bat_stage(), "stage"), True),
        ("a stage that also names an operation", False, dict(bat_stage(), op="set_clock"), True),
        ("a value the operation does not have", False, bat_command(op="set_clock", params={"hour": 3})),
        ("an output that does not exist", False, bat_command(params={"output": "mostest", "state": "on"})),
        ("a state that is not on or off", False, bat_command(params={"output": "cfet", "state": "toggle"})),
        ("an output without its state", False, bat_command(params={"output": "cfet"}), True),
        ("clear data of something else", False, bat_command(op="clear_data", params={"which": "all"})),
        ("a serial to write that is too short", False, bat_command(op="write_barcode", params={"serial": "SHORT"})),
        ("the module voltages with one missing", False, bat_command(op="limits_set", params={"group": "module_voltage", "values": {k: v for k, v in MODULE_VOLTAGE.items() if k != "pslp"}}), True),
        ("the module voltages with one too many", False, bat_command(op="limits_set", params={"group": "module_voltage", "values": dict(MODULE_VOLTAGE, extra=1)})),
        ("a module voltage above the range the maker's tool states", False, bat_command(op="limits_set", params={"group": "module_voltage", "values": dict(MODULE_VOLTAGE, pov=65001)}), True),
        ("a module voltage below that range", False, bat_command(op="limits_set", params={"group": "module_voltage", "values": dict(MODULE_VOLTAGE, pslp=19999)}), True),
        ("an over-voltage below the high alarm", False, bat_command(op="limits_set", params={"group": "module_voltage", "values": dict(MODULE_VOLTAGE, pov=50000)}), True),
        ("an under-voltage above the low alarm", False, bat_command(op="limits_set", params={"group": "module_voltage", "values": dict(MODULE_VOLTAGE, puv=50000)}), True),
        ("a limit that is a fraction", False, bat_command(op="limits_set", params={"group": "module_voltage", "values": dict(MODULE_VOLTAGE, pov=58000.5)})),
        ("a limit group that does not exist", False, bat_command(op="limits_set", params={"group": "current", "values": {}})),
        ("a temperature above the range", False, bat_command(op="limits_set", params={"group": "temperature", "values": dict(TEMPERATURE, cot=100001)})),
        ("a temperature below the range", False, bat_command(op="limits_set", params={"group": "temperature", "values": dict(TEMPERATURE, cut=-40001)})),
        ("a protection that does not exist", False, bat_command(op="protections_set", params={"items": {"nope": "en"}})),
        ("a protection set to something else", False, bat_command(op="protections_set", params={"items": {"bov": "off"}})),
        ("a protection switched off without the risk accepted", False, bat_command(op="protections_set", params={"items": {"bov": "dis"}}), True),
        ("no protection at all", False, bat_command(op="protections_set", params={"items": {}}), True),
        ("a firmware image below the smallest", False, bat_command(op="firmware_update", params={"image_size": 1000, "image_crc32": 1, "image_version": "2.4"})),
        ("a firmware image without its CRC", False, bat_command(op="firmware_update", params={"image_size": 200000, "image_version": "2.4"}), True),
        ("a firmware image with a CRC above 32 bits", False, bat_command(op="firmware_update", params={"image_size": 200000, "image_crc32": 4294967296, "image_version": "2.4"})),
        ("an expert line with a blocked word", False, bat_command(op="expert_command", params={"line": "tbar H000000C30000001"}), True),
        ("an expert line that starts the update", False, bat_command(op="expert_command", params={"line": "updata"}), True),
        ("an expert line that erases the memory", False, bat_command(op="expert_command", params={"line": "eepe 0"}), True),
        ("an expert line of two commands", False, bat_command(op="expert_command", params={"line": "pwr;shut"}), True),
        ("an expert line of 49 characters", False, bat_command(op="expert_command", params={"line": "a" * 49})),
        ("an expert line with the blocked word later", False, bat_command(op="expert_command", params={"line": "help eepw"}), True),
    ],
    "solar_battery_result": [
        ("an arm, accepted, with its token", True, bat_result()),
        ("an execute, started", True, bat_plain(action="execute", stage="started")),
        ("progress", True, bat_plain(action="execute", stage="progress", outcome="running", steps_done=3, steps_total=9)),
        ("a firmware transfer in progress", True, bat_plain(action="execute", stage="progress", outcome="running", steps_done=1, steps_total=8, packets_sent=40, packets_total=196)),
        ("a cancel, accepted", True, bat_without(bat_plain(action="cancel", stage="cancel_requested"), "op")),
        ("a cancel, refused", True, bat_without(bat_plain(action="cancel", stage="rejected", accepted=False, refusal="not_cancellable"), "op")),
        ("an operation that worked", True, bat_final()),
        ("an operation that failed on its read-back", True, bat_final(outcome="failed", code="verify:clock_differs:25-03-09")),
        ("a sequence that stopped midway", True, bat_final(outcome="partial", code="step_failed:barcode", steps_done=4, steps_total=9, writes_done=3)),
        ("a battery that did not answer", True, bat_final(outcome="retry", code="timeout", writes_done=0)),
        ("a transfer that was cut", True, bat_final(outcome="partial", code="firmware:receiver_cancelled", packets_sent=12, packets_total=196)),
        ("a final answer that was shortened", True, bat_final(truncated=True)),
        ("a piece kept", True, bat_without(bat_plain(action="stage", stage="staged", received=256), "op")),
        ("an arm refused: serial does not match", True, bat_plain(accepted=False, stage="rejected", refusal="serial_mismatch")),
        ("an arm refused: not idle", True, bat_plain(accepted=False, stage="rejected", refusal="not_idle")),
        ("an arm refused: the chip cannot be told", True, bat_plain(accepted=False, stage="rejected", refusal="chip_unknown")),
        ("an execute refused: wrong token", True, bat_plain(action="execute", accepted=False, stage="rejected", refusal="bad_token")),
        ("everything refused: the node's setting is off", True, bat_plain(accepted=False, stage="rejected", refusal="disabled")),
        ("a refusal outside the list", False, bat_plain(accepted=False, stage="rejected", refusal="welded")),
        ("a stage outside the list", False, bat_result(stage="done")),
        ("an outcome outside the list", False, bat_final(outcome="mostly")),
        ("a risk outside the list", False, bat_result(risk="none")),
        ("no stage", False, bat_without(bat_result(), "stage")),
        ("no refusal", False, bat_without(bat_result(), "refusal")),
        ("no accepted", False, bat_without(bat_result(), "accepted")),
        ("accepted as a string", False, bat_result(accepted="true")),
        ("a token with capitals", False, bat_result(token="0123456789ABCDEF0123456789ABCDEF")),
        ("a node id with a space", False, bat_result(node_id="my node")),
        ("the kind of a command", False, bat_result(kind="solar_battery_command")),
        ("an unknown field", False, bat_result(password="x")),
        ("the service password as a field", False, bat_final(service_password="x")),
        ("an unknown field in the battery", False, bat_result(battery=dict(BATTERY, password="x"))),
        ("a battery without its serial", False, bat_result(battery={k: v for k, v in BATTERY.items() if k != "serial"})),
        ("a transcript above the limit", False, bat_final(transcript="t" * 8001)),
        ("more steps than the limit", False, bat_final(steps_total=201, steps_done=201)),
        ("accepted with a refusal", False, bat_result(refusal="busy"), True),
        ("refused with refusal none", False, bat_plain(accepted=False, stage="rejected"), True),
        ("rejected but accepted", False, bat_plain(stage="rejected"), True),
        ("a token in a final answer", False, bat_final(token="0123456789abcdef0123456789abcdef"), True),
        ("an armed answer without a token", False, bat_without(bat_result(), "token"), True),
        ("an armed answer without the operation", False, bat_without(bat_result(), "canonical"), True),
        ("an armed answer without the battery", False, bat_without(bat_result(), "battery"), True),
        ("a final answer without how it ended", False, bat_without(bat_final(), "outcome"), True),
        ("a final answer that is still running", False, bat_final(outcome="running"), True),
        ("progress that says ok", False, bat_plain(action="execute", stage="progress", outcome="ok"), True),
        ("an outcome in an armed answer", False, bat_result(outcome="ok"), True),
        ("a staged answer without the bytes", False, bat_without(bat_plain(action="stage", stage="staged"), "op"), True),
        ("more steps done than steps", False, bat_final(steps_done=10, steps_total=9), True),
    ],
    "solar_port_settings_command": [
        ("a chemistry and a nominal voltage", True, port_settings()),
        ("with its cell limits", True, port_settings(cell_limits=dict(PORT_LIMITS))),
        ("not said nominal voltage", True, port_settings(chemistry="li-ion", nominal_v=0)),
        ("an unknown chemistry", False, port_settings(chemistry="nimh")),
        ("a nominal voltage of 36", False, port_settings(nominal_v=36)),
        ("no chemistry", False, {k: v for k, v in port_settings().items() if k != "chemistry"}),
        ("limits out of order", False, port_settings(cell_limits=dict(PORT_LIMITS, low_warn_mv=3600)), True),
        ("a limit too low", False, port_settings(cell_limits=dict(PORT_LIMITS, low_alarm_mv=100))),
        ("a limit missing", False, port_settings(cell_limits={"low_alarm_mv": 2800})),
        ("a member of a battery write", False, port_settings(op="set_time")),
        ("the kind of a result", False, port_settings(kind="solar_port_settings_result")),
    ],
    "solar_port_settings_result": [
        ("accepted", True, port_settings_result()),
        ("refused because it is off", True, port_settings_result(accepted=False, refusal="disabled")),
        ("accepted with a refusal", False, port_settings_result(refusal="invalid"), True),
        ("refused with none", False, port_settings_result(accepted=False), True),
        ("an unknown refusal", False, port_settings_result(accepted=False, refusal="because")),
        ("the kind of a command", False, port_settings_result(kind="solar_port_settings_command")),
    ],
    "solar_service_command": [
        ("a short stop of a module", True, service_command()),
        ("a long retirement with a bridge", True, service_command(case="long", expected_minutes=43200, bridge=True, origin="studio", by="owner")),
        ("adding one, taking none", True, service_without(service_command(case="add"), "battery")),
        ("a step to switching the group off", True, service_without(service_command(op="step", to="group_off"), "case", "expected_minutes", "battery", "position")),
        ("the answer new battery with its serial", True, service_without(service_command(op="answer", answer="new_battery", serial="PPTBH09999999", serial_source="qr"), "case", "expected_minutes", "battery", "position")),
        ("the answer keep waiting", True, service_without(service_command(op="answer", answer="keep_waiting"), "case", "expected_minutes", "battery", "position")),
        ("more time", True, service_without(service_command(op="extend", add_minutes=60), "case", "expected_minutes", "battery", "position")),
        ("a close with its reason", True, service_without(service_command(op="close", reason="the cells were worn"), "case", "expected_minutes", "battery", "position")),
        ("a cancel", True, service_without(service_command(op="cancel"), "case", "expected_minutes", "battery", "position")),
        ("a start without a case", False, service_without(service_command(), "case"), True),
        ("a start without the time", False, service_without(service_command(), "expected_minutes"), True),
        ("a swap without the battery taken", False, service_without(service_command(case="swap"), "battery"), True),
        ("adding with a battery taken", False, service_command(case="add"), True),
        ("a step without where to", False, service_without(service_command(op="step"), "case", "expected_minutes", "battery", "position"), True),
        ("a step that carries a case", False, service_command(op="step", to="removed"), True),
        ("an unknown phase to step to", False, service_without(service_command(op="step", to="closed"), "case", "expected_minutes", "battery", "position")),
        ("the answer new battery without reading its code", False, service_without(service_command(op="answer", answer="new_battery", serial="PPTBH09999999"), "case", "expected_minutes", "battery", "position"), True),
        ("a serial typed by hand", False, service_without(service_command(op="answer", answer="new_battery", serial="PPTBH09999999", serial_source="typed"), "case", "expected_minutes", "battery", "position")),
        ("a source with another answer", False, service_without(service_command(op="answer", answer="keep_waiting", serial_source="qr"), "case", "expected_minutes", "battery", "position"), True),
        ("the answer new battery without a serial", False, service_without(service_command(op="answer", answer="new_battery"), "case", "expected_minutes", "battery", "position"), True),
        ("a serial with another answer", False, service_without(service_command(op="answer", answer="keep_waiting", serial="PPTBH09999999"), "case", "expected_minutes", "battery", "position"), True),
        ("an unknown answer", False, service_without(service_command(op="answer", answer="yes"), "case", "expected_minutes", "battery", "position")),
        ("an unknown case", False, service_command(case="forever")),
        ("a time of zero", False, service_command(expected_minutes=0)),
        ("a position of 17", False, service_command(position=17)),
        ("a battery leaving for another group", True, service_command(case="move_out", expected_minutes=60)),
        ("a battery leaving, with the session it will arrive in", True, service_command(case="move_out", link_session_id="b2b2b2b2b2b2b2b2")),
        ("a battery arriving, naming the session it left in", True, service_command(case="move_in", session_id="b2b2b2b2b2b2b2b2", link_session_id="a1a1a1a1a1a1a1a1")),
        ("a battery arriving without the session it left in", False, service_command(case="move_in"), True),
        ("a link in a short stop", False, service_command(link_session_id="b2b2b2b2b2b2b2b2"), True),
        ("a session linked to itself", False, service_command(case="move_in", link_session_id="c3c3c3c312345678"), True),
        ("a link that is not a session id", False, service_command(case="move_in", link_session_id="nope")),
        ("a serial with a colon", False, service_command(battery={"serial": "PPT:1"})),
        ("a key of the owner for a battery with no serial", True, service_command(battery={"serial": "SYN-ANT-01", "synthetic": True, "brand": "ant"})),
        ("the answer new battery with a key of the owner", True, service_without(service_command(op="answer", answer="new_battery", serial="SYN-CAN-2", serial_source="qr"), "case", "expected_minutes", "battery", "position")),
        ("a key of the owner without saying so", False, service_command(battery={"serial": "SYN-ANT-01"}), True),
        ("a real serial that says it is a key", False, service_command(battery={"serial": "PPTBH01234567", "synthetic": True}), True),
        ("a real serial with synthetic false", False, service_command(battery={"serial": "PPTBH01234567", "synthetic": False}), True),
        ("a serial that takes the reserved prefix in lowercase", False, service_command(battery={"serial": "syn-ant-01", "synthetic": True}), True),
        ("the answer new battery with a serial that takes the reserved prefix in lowercase", False, service_without(service_command(op="answer", answer="new_battery", serial="Syn-7", serial_source="qr"), "case", "expected_minutes", "battery", "position"), True),
        ("the reserved prefix alone", False, service_command(battery={"serial": "SYN-", "synthetic": True}), True),
        ("a write to the battery", False, service_command(op="set_time")),
        ("the kind of a result", False, service_command(kind="solar_service_result")),
    ],
    "solar_service_result": [
        ("accepted", True, service_result()),
        ("refused because it is off", True, service_result(accepted=False, refusal="disabled")),
        ("refused because the group is busy, with who", True, service_result(accepted=False, refusal="busy", busy_by="owner")),
        ("accepted with a refusal", False, service_result(refusal="busy"), True),
        ("refused with none", False, service_result(accepted=False), True),
        ("who is in the way without busy", False, service_result(accepted=False, refusal="no_session", busy_by="owner"), True),
        ("refused because the serial is twice in the group", True, service_result(accepted=False, refusal="serial_conflict")),
        ("an unknown refusal", False, service_result(accepted=False, refusal="because")),
        ("no op", False, service_without(service_result(), "op")),
        ("the kind of a command", False, service_result(kind="solar_service_command")),
    ],
    "solar_service_state": [
        ("a module out, the chain cut at 4", True, service_state()),
        ("the master out, nothing is read", True, service_without(service_state(group_data="none", master_involved=True, warnings=["master_removal", "power_cycle_required"]), "blind_from")),
        ("the group is off", True, service_without(service_state(phase="group_off", group_data="none"), "blind_from", "position")),
        ("checking the serials", True, service_without(service_state(phase="verifying", group_data="reading", modules_expected=["PPTBH01234567", "PPTBH01234568"], modules_seen=[{"n": 1, "serial": "PPTBH01234567"}, {"n": 2, "serial": "PPTBH01234568"}], voltage_delta_mv=120), "blind_from")),
        ("it asks about a serial it does not know", True, service_without(service_state(case="swap", phase="awaiting_answer", group_data="reading", question="serial_new", modules_seen=[{"n": 4, "serial": "PPTBH09999999"}]), "blind_from")),
        ("overdue and asking", True, service_state(overdue=True, question="overdue")),
        ("closed as reinstated", True, service_without(service_state(phase="closed", group_data="reading", outcome="reinstated", reason="back in place"), "blind_from")),
        ("cancelled", True, service_without(service_state(phase="cancelled", group_data="reading"), "blind_from")),
        ("waiting for an answer and asking nothing", False, service_without(service_state(phase="awaiting_answer", group_data="reading"), "blind_from"), True),
        ("a question after the end", False, service_without(service_state(phase="cancelled", group_data="reading", question="cable_check"), "blind_from"), True),
        ("overdue asked without overdue", False, service_state(question="overdue"), True),
        ("closed without an outcome", False, service_without(service_state(phase="closed", group_data="reading"), "blind_from"), True),
        ("an outcome without being closed", False, service_without(service_state(group_data="reading", outcome="retired"), "blind_from"), True),
        ("partly read without where", False, service_without(service_state(), "blind_from"), True),
        ("where it is cut with the whole group read", False, service_state(group_data="reading"), True),
        ("added in a short case", False, service_without(service_state(phase="closed", group_data="reading", outcome="added"), "blind_from"), True),
        ("a group that is off and reporting", False, service_without(service_state(phase="group_off", group_data="reading"), "blind_from"), True),
        ("a warning twice", False, service_state(warnings=["chain_cut", "chain_cut"]), True),
        ("a position twice", False, service_state(modules_seen=[{"n": 1, "serial": "A1"}, {"n": 1, "serial": "A2"}]), True),
        ("a battery arrived from another group", True, service_without(service_state(case="move_in", phase="closed", group_data="reading", outcome="moved_in", link_session_id="a1a1a1a1a1a1a1a1", reason="moved from battery-2"), "blind_from")),
        ("a battery left for another group", True, service_without(service_state(case="move_out", phase="closed", group_data="reading", outcome="moved_out", link_session_id="b2b2b2b2b2b2b2b2"), "blind_from")),
        ("a move that ends as the battery coming back", True, service_without(service_state(case="move_out", phase="closed", group_data="reading", outcome="reinstated"), "blind_from")),
        ("an arrival without the session it left in", False, service_without(service_state(case="move_in"), "blind_from"), True),
        ("a link in a swap", False, service_state(case="swap", link_session_id="a1a1a1a1a1a1a1a1"), True),
        ("moved out ending an arrival", False, service_without(service_state(case="move_in", phase="closed", group_data="reading", outcome="moved_out", link_session_id="a1a1a1a1a1a1a1a1"), "blind_from"), True),
        ("moved in ending a stop", False, service_without(service_state(phase="closed", group_data="reading", outcome="moved_in"), "blind_from"), True),
        ("two modules with the same serial, asking", True, service_without(service_state(phase="awaiting_answer", group_data="reading", question="serial_conflict", modules_seen=[{"n": 2, "serial": "PPTBH01234567"}, {"n": 5, "serial": "PPTBH01234567"}]), "blind_from")),
        ("two modules with the same serial, cancelled", True, service_without(service_state(phase="cancelled", group_data="reading", modules_seen=[{"n": 2, "serial": "PPTBH01234567"}, {"n": 5, "serial": "PPTBH01234567"}]), "blind_from")),
        ("two modules with the same serial and no question", False, service_without(service_state(phase="verifying", group_data="reading", modules_seen=[{"n": 2, "serial": "PPTBH01234567"}, {"n": 5, "serial": "PPTBH01234567"}]), "blind_from"), True),
        ("two modules with the same serial and the session closed", False, service_without(service_state(phase="closed", group_data="reading", outcome="reinstated", modules_seen=[{"n": 2, "serial": "PPTBH01234567"}, {"n": 5, "serial": "PPTBH01234567"}]), "blind_from"), True),
        ("a group with a key of the owner among the serials", True, service_without(service_state(phase="verifying", group_data="reading", modules_expected=["PPTBH01234567", "SYN-ANT-01"], modules_seen=[{"n": 1, "serial": "PPTBH01234567"}, {"n": 2, "serial": "SYN-ANT-01", "synthetic": True}]), "blind_from")),
        ("a key of the owner in the module taken", True, service_state(battery={"serial": "SYN-ANT-01", "synthetic": True})),
        ("a key of the owner seen without saying so", False, service_state(modules_seen=[{"n": 2, "serial": "SYN-ANT-01"}]), True),
        ("a real serial seen that says it is a key", False, service_state(modules_seen=[{"n": 2, "serial": "PPTBH01234567", "synthetic": True}]), True),
        ("a serial expected that takes the reserved prefix in lowercase", False, service_state(modules_expected=["syn-1"]), True),
        ("an unknown phase", False, service_state(phase="done")),
        ("a warning that does not exist", False, service_state(warnings=["be_careful"])),
        ("the kind of a command", False, service_state(kind="solar_service_command")),
    ],
    "solar_history_command": [
        ("the newest points", True, history_command()),
        ("from the oldest point, at most 48", True, history_command(from_item=0, max_points=48)),
        ("the last item the console takes", True, history_command(from_item=9999, max_points=512)),
        ("port 0", False, history_command(port=0)),
        ("port 11", False, history_command(port=11)),
        ("an item past the console's", False, history_command(from_item=10000)),
        ("a negative item", False, history_command(from_item=-1)),
        ("no points", False, history_command(max_points=0)),
        ("more points than any answer", False, history_command(max_points=513)),
        ("a command id with capitals", False, history_command(command_id="A1A1A1A112345678")),
        ("a free console line", False, history_command(line="datalist history 0")),
        ("the kind of a result", False, history_command(kind="solar_history_result")),
        ("a node id with a space", False, history_command(node_id="my node")),
    ],
    "solar_history_result": [
        ("a piece on the way", True, history_result()),
        ("the last piece", True, history_result(state="done", part=3, total=46)),
        ("an event row has no error code nor MOSFET state", True, history_result(points=[{k: v for k, v in HISTORY_POINT.items() if k not in ("error_code", "mosfet_state")}])),
        ("a battery that stopped answering, with what came", True, history_result(state="timeout", part=1, total=15)),
        ("nothing came", True, history_result(state="timeout", part=0, total=0, points=[])),
        ("a port that is not a console", True, history_result(state="error", error="not_pylontech", total=0, points=[])),
        ("a node that does not read histories", True, history_result(state="error", error="disabled", total=0, points=[])),
        ("a discharge", True, history_point(current_a=-1.806, base_state="Dischg")),
        ("a piece of 32 points", True, history_result(points=[dict(HISTORY_POINT, item=n) for n in range(32)])),
        ("a piece of 33 points", False, history_result(points=[dict(HISTORY_POINT, item=n) for n in range(33)])),
        ("a state outside the list", False, history_result(state="partial")),
        ("an error outside the list", False, history_result(state="error", error="broken", total=0, points=[])),
        ("a date the battery never prints", False, history_point(date="2025-05-28")),
        ("a time without seconds", False, history_point(time="20:48")),
        ("a cell of 99 V", False, history_point(cell_high_v=99.999)),
        ("a charge of 101 %", False, history_point(soc_percent=101)),
        ("an error code that is not hexadecimal", False, history_point(error_code="E1")),
        ("a state word with a space", False, history_point(base_state="Charge now")),
        ("a point with an unknown field", False, history_point(cells=[3.4])),
        ("a point with no voltage", False, history_result(points=[{k: v for k, v in HISTORY_POINT.items() if k != "voltage_v"}])),
        ("a part past the last", False, history_result(part=128)),
        ("a total past the limit", False, history_result(state="done", total=513)),
        ("the kind of a command", False, history_result(kind="solar_history_command")),
        ("an error while running", False, history_result(error="busy"), True),
        ("an error state that names none", False, history_result(state="error", total=0, points=[]), True),
        ("an error that carries points", False, history_result(state="error", error="busy", total=1), True),
        ("a last piece without its total", False, history_result(state="done"), True),
        ("a running piece with a total", False, history_result(total=1), True),
        ("more points than the total", False, history_result(state="done", total=0), True),
    ],
    "alarm": [
        ("an armed alarm", True, alarm()),
        ("a disarmed panel", True, alarm(phase="disarmed", mode="disarmed", events=[])),
        ("an exit delay in stay mode", True, alarm(phase="exit_delay", mode="stay")),
        ("an alarm with the siren sounding", True, alarm(phase="alarm", siren=True, zones=[{"id": "window", "kind": "instant", "state": "triggered", "bypassed": False}],
                                                       open_zones=["window"], events=[{"ago_s": 3, "kind": "alarm", "zone": "window"}])),
        ("an alarm whose siren was silenced with the PIN", True, alarm(phase="alarm", mode="away", siren=False, events=[{"ago_s": 9, "kind": "alarm", "zone": "window"}, {"ago_s": 2, "kind": "siren_silenced"}])),
        ("a locked-out panel", True, alarm(locked_out=True, events=[{"ago_s": 1, "kind": "locked_out"}])),
        ("a node that takes no commands", True, alarm(commands_enabled=False)),
        ("a signed state", True, alarm(seq=1790000000000, sig="a" * 64)),
        ("a signature without its sequence", False, alarm(sig="a" * 64), True),
        ("a sequence without its signature", False, alarm(seq=5), True),
        ("a signature in capitals", False, alarm(seq=1, sig="A" * 64)),
        ("a signature of 63 characters", False, alarm(seq=1, sig="a" * 63)),
        ("a negative sequence", False, alarm(seq=-1, sig="a" * 64)),
        ("a sequence that is a text", False, alarm(seq="1", sig="a" * 64)),
        ("a zone that is bypassed", True, alarm(zones=[{"id": "window", "kind": "instant", "state": "triggered", "bypassed": True}], open_zones=[])),
        ("a tamper", True, zone(state="tamper")),
        ("a zone that cannot be read", True, zone(state="trouble")),
        ("a siren whose wiring is fine", True, alarm(siren_loop="ok", siren_fault=False)),
        ("a siren whose wiring was not read yet", True, alarm(siren_loop="unknown", siren_fault=False)),
        ("a siren whose wire is cut", True, alarm(siren_loop="open", siren_fault=True)),
        ("a siren whose wire is shorted", True, alarm(siren_loop="short", siren_fault=True)),
        ("a siren whose return line cannot be read", True, alarm(siren_loop="unreadable", siren_fault=True)),
        ("a siren fault while the alarm sounds", True, alarm(phase="alarm", siren=True, siren_loop="open", siren_fault=True)),
        ("a siren state without its fault flag", False, alarm(siren_loop="ok"), True),
        ("a siren fault flag without its state", False, alarm(siren_fault=False), True),
        ("a cut wire that is not a fault", False, alarm(siren_loop="open", siren_fault=False), True),
        ("a good wire that is a fault", False, alarm(siren_loop="ok", siren_fault=True), True),
        ("a siren wiring state outside the list", False, alarm(siren_loop="broken", siren_fault=True)),
        ("a siren fault that is not a boolean", False, alarm(siren_loop="open", siren_fault="yes")),
        ("a zone state that is not one of the four", False, zone(state="broken")),
        ("an always zone", True, zone(kind="always")),
        ("an interior zone", True, zone(kind="interior")),
        ("no zones at all", True, alarm(zones=[], open_zones=[], events=[])),
        ("ten events, the limit", True, alarm(events=[{"ago_s": i, "kind": "armed"} for i in range(10)])),
        ("sixteen zones, the limit", True, alarm(zones=[{"id": f"z{i}", "kind": "instant", "state": "normal", "bypassed": False} for i in range(16)], open_zones=[])),
        ("eleven events", False, alarm(events=[{"ago_s": i, "kind": "armed"} for i in range(11)])),
        ("seventeen zones", False, alarm(zones=[{"id": f"z{i}", "kind": "instant", "state": "normal", "bypassed": False} for i in range(17)], open_zones=[])),
        ("a phase outside the list", False, alarm(phase="sleeping")),
        ("a mode outside the list", False, alarm(mode="night")),
        ("a zone kind outside the list", False, zone(kind="glass")),
        ("a zone state outside the list", False, zone(state="open")),
        ("an event kind outside the list", False, alarm(events=[{"ago_s": 1, "kind": "reboot"}])),
        ("an event told in the future", False, alarm(events=[{"ago_s": -1, "kind": "armed"}])),
        ("a zone id with a space", False, zone(id="front door")),
        ("an empty zone name", False, zone(name="")),
        ("a zone without its bypass", False, alarm(zones=[{"id": "window", "kind": "instant", "state": "normal"}])),
        ("no events", False, {k: v for k, v in alarm().items() if k != "events"}),
        ("no open zones", False, {k: v for k, v in alarm().items() if k != "open_zones"}),
        ("a siren as a string", False, alarm(siren="true")),
        ("a node id with a space", False, alarm(node_id="my node")),
        ("negative timestamp", False, alarm(timestamp_ms=-1)),
        ("the kind of a command", False, alarm(kind="alarm_command")),
        ("an unknown field", False, alarm(pin="1234")),
        ("a zone id twice", False, alarm(zones=[{"id": "window", "kind": "instant", "state": "normal", "bypassed": False}, {"id": "window", "kind": "entry", "state": "normal", "bypassed": False}]), True),
        ("an open zone that is not a zone", False, alarm(open_zones=["garage"]), True),
        ("an open zone named twice", False, alarm(zones=[{"id": "window", "kind": "instant", "state": "triggered", "bypassed": False}], open_zones=["window", "window"]), True),
        ("disarmed with a mode", False, alarm(phase="disarmed", mode="away"), True),
        ("armed with no mode", False, alarm(phase="armed", mode="disarmed"), True),
        ("an exit delay with no mode", False, alarm(phase="exit_delay", mode="disarmed"), True),
        ("an alarm while disarmed (smoke, panic or tamper)", True, alarm(phase="alarm", mode="disarmed", siren=True)),
        ("an alarm while armed", True, alarm(phase="alarm", mode="away", siren=True)),
        ("a node that understands arming profiles", True, alarm(arm_profiles=True)),
        ("armed with a profile", True, alarm(mode="stay", arm_profiles=True, profile="night")),
        ("a profile id with capitals", False, alarm(profile="Night")),
        ("a profile id of seventeen characters", False, alarm(profile="a" * 17)),
        ("arm_profiles as a string", False, alarm(arm_profiles="yes")),
        ("a profile on a panel that is not armed", False, alarm(phase="disarmed", mode="disarmed", profile="night"), True),
        ("a siren outside the alarm phase", False, alarm(siren=True), True),
        ("an event about a zone that is not there", False, alarm(events=[{"ago_s": 1, "kind": "alarm", "zone": "garage"}]), True),
    ],
    "alarm_command": [
        ("arm in away", True, alarm_command()),
        ("arm in stay", True, alarm_command(mode="stay")),
        ("arm and force", True, alarm_command(force=True)),
        ("arm without forcing, said so", True, alarm_command(force=False)),
        ("disarm", True, alarm_command(action="disarm", mode=None) if False else {k: v for k, v in alarm_command(action="disarm").items() if k != "mode"}),
        ("an arm with no mode", False, {k: v for k, v in alarm_command().items() if k != "mode"}, True),
        ("a disarm that carries a mode", False, alarm_command(action="disarm"), True),
        ("a disarm that forces", False, {k: v for k, v in alarm_command(action="disarm", force=True).items() if k != "mode"}, True),
        ("a mode outside the list", False, alarm_command(mode="night")),
        ("silence the siren", True, {k: v for k, v in alarm_command(action="silence").items() if k != "mode"}),
        ("a silence that carries a mode", False, alarm_command(action="silence"), True),
        ("a silence that forces", False, {k: v for k, v in alarm_command(action="silence", force=True).items() if k != "mode"}, True),
        ("an action outside the list", False, alarm_command(action="mute")),
        ("uppercase action", False, alarm_command(action="ARM")),
        ("a PIN in the command", False, alarm_command(pin="1234")),
        ("a command id of fifteen digits", False, alarm_command(command_id="c0ffee012345678")),
        ("a command id with capitals", False, alarm_command(command_id="C0FFEE0123456789")),
        ("a command id that is not hexadecimal", False, alarm_command(command_id="c0ffeezzzzzzzzzz")),
        ("no command id", False, {k: v for k, v in alarm_command().items() if k != "command_id"}),
        ("no action", False, {k: v for k, v in alarm_command().items() if k != "action"}),
        ("force as a string", False, alarm_command(force="yes")),
        ("a node id with a space", False, alarm_command(node_id="my node")),
        ("negative timestamp", False, alarm_command(timestamp_ms=-1)),
        ("the kind of a state message", False, alarm_command(kind="alarm")),
        ("a zone to bypass", False, alarm_command(zone="window")),
        ("arm in stay with a profile", True, alarm_profile_command()),
        ("a profile with the base only", True, alarm_command(mode="away", profile={"id": "away", "name": "Away", "base": "away"})),
        ("a profile with every field", True, alarm_profile_command(profile=profile(exit_delay_s=0, entry_delay_s=300, siren=False, notify="normal"))),
        ("a profile with sixteen zones", True, alarm_profile_command(profile=profile(zones=[{"id": f"z{i}", "armed": True} for i in range(16)]))),
        ("a profile with no zones", True, alarm_profile_command(profile=profile(zones=[]))),
        ("a forced arm with a profile", True, alarm_profile_command(force=True)),
        ("a profile with seventeen zones", False, alarm_profile_command(profile=profile(zones=[{"id": f"z{i}", "armed": True} for i in range(17)]))),
        ("a profile without a name", False, alarm_profile_command(profile={k: v for k, v in profile().items() if k != "name"})),
        ("a profile without a base", False, alarm_profile_command(profile={k: v for k, v in profile().items() if k != "base"})),
        ("a profile with an empty name", False, alarm_profile_command(profile=profile(name=""))),
        ("a profile name of thirty-three characters", False, alarm_profile_command(profile=profile(name="n" * 33))),
        ("a base outside the list", False, alarm_profile_command(profile=profile(base="night"))),
        ("an entry delay of 301 seconds", False, alarm_profile_command(profile=profile(entry_delay_s=301))),
        ("a negative exit delay", False, alarm_profile_command(profile=profile(exit_delay_s=-1))),
        ("a siren as a string", False, alarm_profile_command(profile=profile(siren="off"))),
        ("a notify level outside the list", False, alarm_profile_command(profile=profile(notify="silent"))),
        ("a zone delay outside the list", False, alarm_profile_command(profile=profile(zones=[{"id": "garage", "delay": "later"}]))),
        ("a zone override with no zone", False, alarm_profile_command(profile=profile(zones=[{"armed": True}]))),
        ("an unknown field in a profile", False, alarm_profile_command(profile=profile(pin="1234"))),
        ("an unknown field in a zone override", False, alarm_profile_command(profile=profile(zones=[{"id": "garage", "armed": True, "name": "x"}]))),
        ("a profile whose base is not the mode", False, alarm_command(mode="away", profile=profile()), True),
        ("a profile on a disarm", False, {k: v for k, v in alarm_profile_command(action="disarm").items() if k != "mode"}, True),
        ("a zone named twice in a profile", False, alarm_profile_command(profile=profile(zones=[{"id": "garage", "armed": False}, {"id": "garage", "armed": True}])), True),
        ("a zone left out that has a delay", False, alarm_profile_command(profile=profile(zones=[{"id": "garage", "armed": False, "delay": "entry"}])), True),
    ],
    "alarm_result": [
        ("an arm, accepted", True, alarm_result()),
        ("a disarm, accepted", True, alarm_result(action="disarm", phase="disarmed")),
        ("an arm refused: a zone is open", True, alarm_result(accepted=False, refusal="zones_open", phase="disarmed")),
        ("an arm refused: already armed", True, alarm_result(accepted=False, refusal="not_disarmed", phase="armed")),
        ("a disarm refused: not armed", True, alarm_result(action="disarm", accepted=False, refusal="not_armed", phase="disarmed")),
        ("a disarm refused: wrong PIN", True, alarm_result(action="disarm", accepted=False, refusal="bad_pin", phase="armed")),
        ("a silence, accepted", True, alarm_result(action="silence", phase="alarm")),
        ("a silence refused: wrong PIN", True, alarm_result(action="silence", accepted=False, refusal="bad_pin", phase="alarm")),
        ("a disarm refused: locked out", True, alarm_result(action="disarm", accepted=False, refusal="locked_out", phase="alarm")),
        ("accepted with a refusal", False, alarm_result(refusal="zones_open"), True),
        ("refused with refusal none", False, alarm_result(accepted=False), True),
        ("a refusal outside the list", False, alarm_result(accepted=False, refusal="welded")),
        ("an action outside the list", False, alarm_result(action="mute")),
        ("a phase outside the list", False, alarm_result(phase="sleeping")),
        ("accepted as a string", False, alarm_result(accepted="true")),
        ("no phase", False, {k: v for k, v in alarm_result().items() if k != "phase"}),
        ("no refusal", False, {k: v for k, v in alarm_result().items() if k != "refusal"}),
        ("no accepted", False, {k: v for k, v in alarm_result().items() if k != "accepted"}),
        ("no command id", False, {k: v for k, v in alarm_result().items() if k != "command_id"}),
        ("a command id of fifteen digits", False, alarm_result(command_id="c0ffee012345678")),
        ("the kind of a command", False, alarm_result(kind="alarm_command")),
        ("a node id with a space", False, alarm_result(node_id="my node")),
        ("an unknown field", False, alarm_result(detail="x")),
    ],
    "network": [
        ("a whole network state", True, network()),
        ("a node that says which version of the contract it speaks", True, network(contract=1)),
        ("a contract version of zero", False, network(contract=0)),
        ("the second DHCP server could not be looked for", True, network(dhcp_check="not_checked")),
        ("a look at DHCP that is neither", False, network(dhcp_check="maybe")),
        ("a contract version that is not a whole number", False, network(contract="1")),
        ("the public address of the connection", True, network(public={"ip": "203.0.113.9", "hostname": "host-203-0-113-9.example.net", "city": "Madrid", "region": "Madrid", "country": "ES", "org": "AS64496 EXAMPLE TELECOM", "timezone": "Europe/Madrid", "checked_ms": 1790000050000, "changed_ms": 1789990000000})),
        ("the name the house is reached by, resolving to the public address", True, network(public={"ip": "203.0.113.9", "checked_ms": 1790000050000, "dns": {"name": "home.example.net", "addresses": ["203.0.113.9"], "matches": True}})),
        ("the name resolving to an old address", True, network(public={"ip": "203.0.113.9", "checked_ms": 1790000050000, "dns": {"name": "home.example.net", "addresses": ["198.51.100.4"], "matches": False}})),
        ("the name that does not resolve", True, network(public={"ip": "203.0.113.9", "checked_ms": 1790000050000, "dns": {"name": "home.example.net", "addresses": [], "matches": False}})),
        ("a name without its verdict", False, network(public={"ip": "203.0.113.9", "checked_ms": 1790000050000, "dns": {"name": "home.example.net", "addresses": []}})),
        ("a verdict that is not a flag", False, network(public={"ip": "203.0.113.9", "checked_ms": 1790000050000, "dns": {"name": "home.example.net", "addresses": [], "matches": "yes"}})),
        ("nine addresses for a name", False, network(public={"ip": "203.0.113.9", "checked_ms": 1790000050000, "dns": {"name": "home.example.net", "addresses": ["203.0.113.%d" % n for n in range(9)], "matches": True}})),
        ("a field of the name that does not exist", False, network(public={"ip": "203.0.113.9", "checked_ms": 1790000050000, "dns": {"name": "home.example.net", "addresses": [], "matches": True, "ttl": 60}})),
        ("only the public address", True, network(public={"ip": "203.0.113.9", "checked_ms": 5})),
        ("a public address that is not an address of text", False, network(public={"ip": 12, "checked_ms": 5})),
        ("a public address with no time", False, network(public={"ip": "203.0.113.9"})),
        ("an unknown field in the public block", False, network(public={"ip": "203.0.113.9", "checked_ms": 5, "isp_login": "x"})),
        ("the result of a ping", True, network(results=[{"id": "c1a2b3", "type": "ping", "ok": True, "finished_ms": 5, "device_id": "14:2e:5e:00:00:01", "latency_ms": 1.3, "output": "1 packet, 1 received"}])),
        ("the result of a traceroute", True, network(results=[{"id": "c1a2b4", "type": "traceroute", "ok": True, "finished_ms": 5, "output": " 1  192.168.0.1  1.2 ms\n 2  10.10.0.1  5.1 ms"}])),
        ("the result of a look at a web administration", True, network(results=[{"id": "c1a2b5", "type": "inspect", "ok": True, "finished_ms": 5, "device_id": "14:2e:5e:00:00:01", "output": "http://192.168.0.1:80/ -> HTTP 200\nlogin: accepted (Digest)\ntitle: Home Router\nmodel: HR-5000"}])),
        ("the result of a look at the ports", True, network(results=[{"id": "c1a2b5", "type": "ports", "ok": True, "finished_ms": 5, "device_id": "14:2e:5e:00:00:01", "ports": [{"port": 80, "proto": "tcp", "service": "http", "banner": "Router login"}]}])),
        ("a result that failed", True, network(results=[{"id": "c1a2b6", "type": "wake", "ok": False, "finished_ms": 5, "output": "the device has no MAC address"}])),
        ("a result of a kind that is not one", False, network(results=[{"id": "c1a2b7", "type": "reboot", "ok": True, "finished_ms": 5}])),
        ("a result with no id", False, network(results=[{"type": "ping", "ok": True, "finished_ms": 5}])),
        ("17 results", False, network(results=[{"id": f"c{i:05d}", "type": "ping", "ok": True, "finished_ms": 5} for i in range(17)])),
        ("an output of 2001 characters", False, network(results=[{"id": "c1a2b8", "type": "traceroute", "ok": True, "finished_ms": 5, "output": "x" * 2001}])),
        ("nothing found yet", True, network(devices=[], events=[])),
        ("the smallest state", True, {"kind": "network", "node_id": "network-1", "timestamp_ms": 1, "interface": {"name": "eth0", "ip": "10.0.0.2", "cidr": "10.0.0.0/24"},
                                      "internet": {"state": "unknown"}, "devices": []}),
        ("the internet is down and the router answers", True, internet(state="down", gateway_ok=True, loss_percent=100.0)),
        ("the local network is down", True, internet(state="lan_down", gateway_ok=False)),
        ("degraded internet", True, internet(state="degraded", latency_ms=480.0, loss_percent=35.5)),
        ("a device known only by its address", True, network(devices=[{"id": "ip-192-168-0-77", "ip": "192.168.0.77", "online": True, "first_seen_ms": 5, "last_seen_ms": 5}])),
        ("a phone with a randomised MAC", True, dev(id="96:00:00:00:00:12", mac="96:00:00:00:00:12", ip="192.168.0.12", randomized_mac=True, kind="phone")),
        ("a device that went offline", True, dev(online=False)),
        ("an internet outage that ended", True, network(events=[{"id": "e2", "kind": "internet_up", "at_ms": 5, "outage_s": 420}])),
        ("an internet outage that began", True, network(events=[{"id": "e3", "kind": "internet_down", "at_ms": 5}])),
        ("a port that opened", True, network(events=[net_event(id="e4", kind="port_opened", port=23)])),
        ("an ARP conflict", True, network(events=[net_event(id="e5", kind="arp_conflict", detail="192.168.0.1 answers from two addresses")])),
        ("512 devices, the limit", True, network(devices=[{"id": f"ip-10-0-{i // 250}-{i % 250 + 1}", "ip": f"10.0.{i // 250}.{i % 250 + 1}", "online": True, "first_seen_ms": 1, "last_seen_ms": 2} for i in range(512)])),
        ("513 devices", False, network(devices=[{"id": f"ip-10-0-{i // 250}-{i % 250 + 1}", "ip": f"10.0.{i // 250}.{i % 250 + 1}", "online": True, "first_seen_ms": 1, "last_seen_ms": 2} for i in range(513)])),
        ("65 ports on a device", False, dev(ports=[{"port": i + 1, "proto": "tcp"} for i in range(65)])),
        ("17 services on a device", False, dev(services=[f"_s{i}._tcp" for i in range(17)])),
        ("65 events", False, network(events=[{"id": f"e{i}", "kind": "internet_down", "at_ms": 1} for i in range(65)])),
        ("nine probes", False, internet(probes=[{"target": f"h{i}", "kind": "tcp", "ok": True} for i in range(9)])),
        ("no interface", False, without(network(), "interface")),
        ("no internet", False, without(network(), "internet")),
        ("no devices", False, without(network(), "devices")),
        ("an internet state that is not one", False, internet(state="offline")),
        ("an address with an octet of 256", False, network(interface={"name": "eth0", "ip": "192.168.0.256", "cidr": "192.168.0.0/24"})),
        ("a prefix of 33", False, network(interface={"name": "eth0", "ip": "192.168.0.10", "cidr": "192.168.0.0/33"})),
        ("an address with a leading zero", False, dev(ip="192.168.000.1")),
        ("a MAC in capitals", False, dev(mac="14:2E:5E:00:00:01")),
        ("a MAC with dashes", False, dev(mac="14-2e-5e-00-00-01")),
        ("a device id with a space", False, dev(id="my device")),
        ("a device with no address", False, network(devices=[{k: v for k, v in net_device().items() if k != "ip"}])),
        ("a device with no online flag", False, network(devices=[{k: v for k, v in net_device().items() if k != "online"}])),
        ("a device kind that is not one", False, dev(kind="toaster")),
        ("a port of 0", False, dev(ports=[{"port": 0, "proto": "tcp"}])),
        ("a port of 65536", False, dev(ports=[{"port": 65536, "proto": "tcp"}])),
        ("a protocol that is not one", False, dev(ports=[{"port": 80, "proto": "icmp"}])),
        ("a banner of 81 characters", False, dev(ports=[{"port": 80, "proto": "tcp", "banner": "b" * 81}])),
        ("an empty hostname", False, dev(hostname="")),
        ("a negative latency", False, dev(latency_ms=-1)),
        ("loss above 100", False, internet(loss_percent=100.5)),
        ("a probe of a kind that is not one", False, internet(probes=[{"target": "1.1.1.1", "kind": "ping", "ok": True}])),
        ("a probe with no result", False, internet(probes=[{"target": "1.1.1.1", "kind": "tcp"}])),
        ("an outage without its duration", False, internet(last_outage={"started_ms": 1, "ended_ms": 2})),
        ("more than a day of downtime in a day", False, internet(downtime_24h_s=86401)),
        ("an event of a kind that is not one", False, network(events=[net_event(kind="attack")])),
        ("an event with no time", False, network(events=[{k: v for k, v in net_event().items() if k != "at_ms"}])),
        ("an event id with capitals", False, network(events=[net_event(id="E1")])),
        ("a string where a number should be", False, network(timestamp_ms="1790000060000")),
        ("a negative timestamp", False, network(timestamp_ms=-1)),
        ("a node id with a space", False, network(node_id="my node")),
        ("the kind of another message", False, network(kind="electrical")),
        ("an unknown field in the message", False, network(command="scan")),
        ("an unknown field in a device", False, dev(password="admin")),
        ("an unknown field in a port", False, dev(ports=[{"port": 80, "proto": "tcp", "exploit": "x"}])),
        ("an unknown field in the internet block", False, internet(dns_server="1.1.1.1")),
        ("an unknown field in the interface", False, network(interface={"name": "eth0", "ip": "10.0.0.2", "cidr": "10.0.0.0/24", "password": "x"})),
        ("a device named twice", False, network(devices=[net_device(), net_device()]), True),
        ("a MAC that is not the id", False, dev(id="aa:bb:cc:dd:ee:ff"), True),
        ("first seen after last seen", False, dev(first_seen_ms=10, last_seen_ms=5), True),
        ("an event named twice", False, network(events=[net_event(), net_event()]), True),
        ("an internet event about a device", False, network(events=[{"id": "e6", "kind": "internet_down", "at_ms": 1, "device_id": "14:2e:5e:00:00:01"}]), True),
        ("an internet event about a port", False, network(events=[{"id": "e7", "kind": "gateway_down", "at_ms": 1, "port": 80}]), True),
        ("a device event that names no device", False, network(events=[{"id": "e8", "kind": "new_device", "at_ms": 1}]), True),
        ("a duration on an event that is not an end", False, network(events=[net_event(id="e9", outage_s=5)]), True),
        ("a port event that names no port", False, network(events=[net_event(id="e10", kind="port_opened")]), True),
        ("a risky port event with its recommendation", True, network(events=[net_event(id="e11", kind="risky_port", port=23, recommendation="close_telnet", detail="Telnet is open")])),
        ("a risky port event that names no port", False, network(events=[net_event(id="e12", kind="risky_port")]), True),
        ("a rogue DHCP server event", True, network(events=[{"id": "e13", "kind": "rogue_dhcp", "at_ms": 1, "server": "192.168.0.77", "recommendation": "find_the_dhcp_server"}])),
        ("a rogue DHCP server event that names no server", False, network(events=[{"id": "e14", "kind": "rogue_dhcp", "at_ms": 1}]), True),
        ("a rogue DHCP server event about a device", False, network(events=[{"id": "e15", "kind": "rogue_dhcp", "at_ms": 1, "server": "192.168.0.77", "device_id": "14:2e:5e:00:00:01"}]), True),
        ("a server on an event that is not a rogue DHCP server", False, network(events=[net_event(id="e16", server="192.168.0.77")]), True),
        ("a recommendation on a plain device event", False, network(events=[net_event(id="e17", recommendation="close_telnet")]), True),
        ("a network that is not a private range", False, network(interface=dict(network()["interface"], cidr="8.8.8.0/24")), True),
        ("a network wider than a private range", False, network(interface=dict(network()["interface"], cidr="0.0.0.0/0")), True),
        ("a private range of 172.16", True, network(interface=dict(network()["interface"], cidr="172.16.4.0/24"))),
    ],
    "alarm_zone_feed": [
        ("a closed door", True, zone_feed(state="normal")),
        ("a triggered sensor with a low battery", True, zone_feed(battery_low=True)),
        ("a tampered sensor", True, zone_feed(state="tamper")),
        ("a zone name of 32 characters", True, zone_feed(zone="z" * 32)),
        ("a zone name of 33 characters", False, zone_feed(zone="z" * 33)),
        ("an uppercase zone", False, zone_feed(zone="Front")),
        ("a line feed at the end of the zone", False, zone_feed(zone="front\n")),
        ("a state that is not one", False, zone_feed(state="open")),
        ("a battery that is not a flag", False, zone_feed(battery_low="no")),
        ("the node repeated inside", False, zone_feed(node_id="alarm-1")),
        ("a missing battery flag", False, without(zone_feed(), "battery_low")),
        ("not an object", False, [1]),
        ("a signed message", True, zone_feed(seq=1700000000000, sig="a" * 64)),
        ("a sequence of zero", True, zone_feed(seq=0, sig="0" * 64)),
        ("a signature without its sequence", False, zone_feed(sig="a" * 64), True),
        ("a sequence without its signature", False, zone_feed(seq=5), True),
        ("a signature in capitals", False, zone_feed(seq=1, sig="A" * 64)),
        ("a signature of 63 characters", False, zone_feed(seq=1, sig="a" * 63)),
        ("a negative sequence", False, zone_feed(seq=-1, sig="a" * 64)),
        ("a sequence that is a text", False, zone_feed(seq="1", sig="a" * 64)),
        ("the sequence one above the last one of the same panel, in the same millisecond", True, zone_feed(zone="back-door", seq=1700000000001, sig="b" * 64)),
        ("the largest sequence a number can hold exactly", True, zone_feed(seq=9007199254740991, sig="a" * 64)),
        ("a sequence one above the largest exact number", False, zone_feed(seq=9007199254740992, sig="a" * 64)),
    ],
    "alarm_policy": [
        ("the defaults of a panel", True, alarm_policy()),
        ("everything on", True, alarm_policy(zone_feed_signature=True)),
        ("everything off", True, alarm_policy(config_hash=False, zone_feed=False)),
        ("a missing option", False, without(alarm_policy(), "zone_feed")),
        ("an option that is not a flag", False, alarm_policy(config_hash="yes")),
        ("an option that does not exist", False, alarm_policy(colour="red")),
        ("the PIN never asked", True, alarm_policy(disarm_pin="never")),
        ("the PIN asked of everybody", True, alarm_policy(disarm_pin="always")),
        ("the PIN asked if there is one", True, alarm_policy(disarm_pin="if_set")),
        ("the secrets kept encrypted", True, alarm_policy(nvs_encryption="secrets")),
        ("encryption of everything", False, alarm_policy(nvs_encryption="all")),
        ("encryption off said out loud", False, alarm_policy(nvs_encryption="off")),
        ("encryption as a flag", False, alarm_policy(nvs_encryption=True)),
        ("a PIN rule that is not one", False, alarm_policy(disarm_pin="sometimes")),
        ("a PIN rule in capitals", False, alarm_policy(disarm_pin="NEVER")),
        ("a PIN rule that is a flag", False, alarm_policy(disarm_pin=True)),
        ("not an object", False, [True]),
    ],
    "arming_modes": [
        ("the three modes with a timetable", True, modes_doc()),
        ("home and night with nothing assigned, as they start", True, {"modes": {"away": {}, "home": {}, "night": {}}}),
        ("the same with an empty timetable", True, {"modes": {"away": {}, "home": {}, "night": {}}, "schedule": []}),
        ("every kind of reference", True, modes_with("home", defends=["zone:Hall", "device:front-door", "node:garden", "camera:porch"])),
        ("a zone with a space and capitals", True, modes_with("home", defends=["zone:Living room"])),
        ("sixty-four references", True, modes_with("night", defends=[f"device:d{i}" for i in range(64)])),
        ("a reference of sixty-four characters after the kind", True, modes_with("home", defends=["device:" + "a" * 64])),
        ("the longest delays", True, modes_with("home", exit_delay_s=300, entry_delay_s=300)),
        ("no delays", True, modes_with("home", exit_delay_s=0, entry_delay_s=0)),
        ("sixteen entries in the timetable", True, modes_doc(schedule=[{"mode": "home", "days": [1], "at": f"{h:02d}:00"} for h in range(16)])),
        ("midnight and one minute to", True, modes_doc(schedule=[{"mode": "away", "days": [1], "at": "00:00"}, {"mode": "home", "days": [1], "at": "23:59"}])),
        ("the same minute on different days", True, modes_doc(schedule=[{"mode": "away", "days": [1], "at": "08:00"}, {"mode": "home", "days": [2], "at": "08:00"}])),
        ("the mapping and the list of panels", True, modes_doc(panel_map={"profiles": {"home": "away", "night": "stay"}, "only": ["alarm-1", "alarm-2"]})),
        ("a list that asks no panel", True, modes_doc(panel_map={"only": []})),
        ("an empty panel_sync", True, modes_doc(panel_map={})),
        ("a mapping with a profile of the owner", True, modes_doc(panel_map={"profiles": {"night": "sleep"}})),
        ("a mode outside the list in the mapping", False, modes_doc(panel_map={"profiles": {"holiday": "away"}})),
        ("a profile id in capitals", False, modes_doc(panel_map={"profiles": {"home": "Away"}})),
        ("a profile id of seventeen characters", False, modes_doc(panel_map={"profiles": {"home": "a" * 17}})),
        ("a panel with a space", False, modes_doc(panel_map={"only": ["alarm 1"]})),
        ("a panel named twice", False, modes_doc(panel_map={"only": ["alarm-1", "alarm-1"]}), True),
        ("thirty-three panels", False, modes_doc(panel_map={"only": [f"alarm-{i}" for i in range(33)]})),
        ("an unknown field in panel_sync", False, modes_doc(panel_map={"pin": "1"})),
        ("no modes", False, {}),
        ("a mode missing", False, {"modes": {"away": {}, "home": {}}}),
        ("a mode outside the list", False, {"modes": {"away": {}, "home": {}, "night": {}, "holiday": {}}}),
        ("an unknown field in the document", False, modes_doc(pin="1234")),
        ("an unknown field in a mode", False, modes_with("home", siren=False)),
        ("away with a list of what it defends", False, modes_with("away", defends=["zone:Hall"])),
        ("defends as a text", False, modes_with("home", defends="zone:Hall")),
        ("a reference of a kind outside the list", False, modes_with("home", defends=["room:Hall"])),
        ("a reference with no name", False, modes_with("home", defends=["zone:"])),
        ("a reference with a blank name", False, modes_with("home", defends=["zone: "])),
        ("a reference of sixty-five characters after the kind", False, modes_with("home", defends=["device:" + "a" * 65])),
        ("a reference named twice", False, modes_with("home", defends=["zone:Hall", "zone:Hall"]), True),
        ("sixty-five references", False, modes_with("night", defends=[f"device:d{i}" for i in range(65)])),
        ("an entry list with a bad reference", False, modes_with("home", entry=["door"])),
        ("an exit delay of 301 seconds", False, modes_with("home", exit_delay_s=301)),
        ("a negative entry delay", False, modes_with("home", entry_delay_s=-1)),
        ("a fractional delay", False, modes_with("home", exit_delay_s=1.5)),
        ("a delay as a text", False, modes_with("home", exit_delay_s="30")),
        ("a timetable that disarms", False, modes_doc(schedule=[{"mode": "disarmed", "days": [1], "at": "08:00"}])),
        ("a timetable entry without a time", False, modes_doc(schedule=[{"mode": "home", "days": [1]}])),
        ("a time of 24:00", False, modes_doc(schedule=[{"mode": "home", "days": [1], "at": "24:00"}])),
        ("a time without the leading zero", False, modes_doc(schedule=[{"mode": "home", "days": [1], "at": "8:00"}])),
        ("a time with seconds", False, modes_doc(schedule=[{"mode": "home", "days": [1], "at": "08:00:00"}])),
        ("day zero", False, modes_doc(schedule=[{"mode": "home", "days": [0], "at": "08:00"}])),
        ("day eight", False, modes_doc(schedule=[{"mode": "home", "days": [8], "at": "08:00"}])),
        ("no days", False, modes_doc(schedule=[{"mode": "home", "days": [], "at": "08:00"}])),
        ("a day named twice", False, modes_doc(schedule=[{"mode": "home", "days": [1, 1], "at": "08:00"}]), True),
        ("seventeen entries in the timetable", False, modes_doc(schedule=[{"mode": "home", "days": [1], "at": f"{h:02d}:{m:02d}"} for h, m in [(h, 0) for h in range(17)]])),
        ("an unknown field in an entry", False, modes_doc(schedule=[{"mode": "home", "days": [1], "at": "08:00", "pin": "1"}])),
        ("two entries at the same minute of the same day", False, modes_doc(schedule=[{"mode": "away", "days": [1, 2], "at": "08:00"}, {"mode": "home", "days": [2, 3], "at": "08:00"}]), True),
    ],
    "voice_turn_meta": [
        ("the defaults of a panel", True, voice_meta()),
        ("the answer in binary", True, voice_meta(reply_audio="binary")),
        ("the answer as text only", True, voice_meta(language="pt", reply_audio="none")),
        ("the answer in base64", True, voice_meta(reply_audio="base64")),
        ("a language that is not one", False, voice_meta(language="xx")),
        ("a missing language", False, without(voice_meta(), "language")),
        ("another sample rate", False, voice_meta(sample_rate=8000)),
        ("a sample rate that is a text", False, voice_meta(sample_rate="16000")),
        ("two channels", False, voice_meta(channels=2)),
        ("another encoding", False, voice_meta(encoding="mp3")),
        ("a way of answering that does not exist", False, voice_meta(reply_audio="stream")),
        ("an unknown field", False, voice_meta(token="x")),
        ("not an object", False, ["es"]),
    ],
    "ai_observation": [
        ("a movement to review", True, ai_observation()),
        ("an intrusion in low light with the share of the picture", True, ai_observation(severity="high", profile="low-light", motion_ratio=0.18, radar_tracks=3)),
        ("no reasons", True, ai_observation(reasons=[])),
        ("the lowest and highest values", True, ai_observation(motion=0, motion_ratio=1, radar_tracks=1000)),
        ("a camera id of two characters", False, ai_observation(camera_id="ab")),
        ("a camera id with a space", False, ai_observation(camera_id="front door")),
        ("a severity that does not exist", False, ai_observation(severity="low")),
        ("six reasons", False, ai_observation(reasons=["x"] * 6)),
        ("a reason of 201 characters", False, ai_observation(reasons=["x" * 201])),
        ("a reason that is not a text", False, ai_observation(reasons=[3])),
        ("a profile that does not exist", False, ai_observation(profile="night")),
        ("motion above one", False, ai_observation(motion=1.01)),
        ("motion below zero", False, ai_observation(motion=-0.1)),
        ("a motion that is a text", False, ai_observation(motion="0.6")),
        ("a share of the picture above one", False, ai_observation(motion_ratio=1.5)),
        ("a fraction of a radar track", False, ai_observation(radar_tracks=1.5)),
        ("more than a thousand radar tracks", False, ai_observation(radar_tracks=1001)),
        ("a missing camera", False, without(ai_observation(), "camera_id")),
        ("an unknown field", False, ai_observation(picture="AAAA")),
        ("the regions where it moved", True, ai_observation(regions=[{"x": 0.25, "y": 0.1111, "w": 0.1875, "h": 0.2222}])),
        ("no regions", True, ai_observation(regions=[])),
        ("sixteen regions", True, ai_observation(regions=[{"x": 0, "y": 0, "w": 1, "h": 1}] * 16)),
        ("seventeen regions", False, ai_observation(regions=[{"x": 0, "y": 0, "w": 1, "h": 1}] * 17)),
        ("a region without a height", False, ai_observation(regions=[{"x": 0, "y": 0, "w": 0.5}])),
        ("a region with a corner outside the picture", False, ai_observation(regions=[{"x": 1.2, "y": 0, "w": 0.5, "h": 0.5}])),
        ("a region with no width", False, ai_observation(regions=[{"x": 0.5, "y": 0, "w": 0, "h": 0.5}])),
        ("a region with a number as a text", False, ai_observation(regions=[{"x": "0.5", "y": 0, "w": 0.2, "h": 0.5}])),
        ("a region with an unknown field", False, ai_observation(regions=[{"x": 0, "y": 0, "w": 0.2, "h": 0.5, "label": "person"}])),
        ("regions that are not a list", False, ai_observation(regions={"x": 0, "y": 0, "w": 0.2, "h": 0.5})),
        ("not an object", False, ["front-door"]),
    ],
    "vision_event": [
        ("a person in a zone that raises an alert", True, vision_event()),
        ("a detection that is only recorded", True, vision_event(type="detection")),
        ("the second version with the radar tracks", True, vision_event(schema="armor.vision.event/v2", radar_tracks=2)),
        ("with the vectors of the followed objects", True, vision_event(vectors=[{"track_id": 3, "dx": 0.6, "dy": -0.8, "speed": 0.25}])),
        ("no vectors", True, vision_event(vectors=[])),
        ("sixteen vectors", True, vision_event(vectors=[{"track_id": 1, "dx": 1, "dy": 0, "speed": 0}] * 16)),
        ("seventeen vectors", False, vision_event(vectors=[{"track_id": 1, "dx": 1, "dy": 0, "speed": 0}] * 17)),
        ("a vector with a direction above one", False, vision_event(vectors=[{"track_id": 1, "dx": 1.2, "dy": 0, "speed": 0}])),
        ("a vector with a negative speed", False, vision_event(vectors=[{"track_id": 1, "dx": 0, "dy": 0, "speed": -1}])),
        ("a vector without a speed", False, vision_event(vectors=[{"track_id": 1, "dx": 0, "dy": 0}])),
        ("a vector with an unknown field", False, vision_event(vectors=[{"track_id": 1, "dx": 0, "dy": 0, "speed": 0, "label": "person"}])),
        ("a schema version that does not exist", False, vision_event(schema="armor.vision.event/v3")),
        ("a type that does not exist", False, vision_event(type="alarm")),
        ("an event that authorizes an action", False, vision_event(authorizes_action=True)),
        ("a missing authorization flag", False, without(vision_event(), "authorizes_action")),
        ("a camera id of two characters", False, vision_event(camera_id="ab")),
        ("a confidence above one", False, vision_event(confidence=1.01)),
        ("a box of three numbers", False, vision_event(box=[0.1, 0.2, 0.3])),
        ("a box with a corner outside the picture", False, vision_event(box=[0.1, 0.2, 1.3, 0.6])),
        ("a track id of zero", False, vision_event(track_id=0)),
        ("the largest exact track id", True, vision_event(track_id=9007199254740991)),
        ("a track id one above the largest exact integer", False, vision_event(track_id=9007199254740992)),
        ("a vector with a track id above the largest exact integer", False, vision_event(vectors=[{"track_id": 9007199254740992, "dx": 0, "dy": 0, "speed": 0}])),
        ("a fraction of a radar track", False, vision_event(schema="armor.vision.event/v2", radar_tracks=1.5)),
        ("an unknown field", False, vision_event(picture="AAAA")),
        ("not an object", False, ["front-door"]),
    ],
    "solar_system": [
        ("a typical summary", True, solar_system()),
        ("an alert raised by the node", True, solar_system(alerts=[{"code": "soc_low", "device": "us3000-1"}])),
        ("the four alert codes", True, solar_system(alerts=[{"code": c, "device": "us3000-1"} for c in ("soc_low", "cell_over_voltage", "temperature_high", "temperature_low")])),
        ("a negative balance", True, solar_system(pv_w=0, load_w=300, balance_w=-300)),
        ("no battery answered, so no state of charge", True, without(solar_system(batteries=0), "soc_percent")),
        ("nothing answered", True, {"kind": "system", "node_id": "solar-1", "timestamp_ms": 0, "inverters": 0, "batteries": 0, "alerts": []}),
        ("sixteen alerts, the limit", True, solar_system(alerts=[{"code": "soc_low", "device": "us3000-1"}] * 16)),
        ("seventeen alerts", False, solar_system(alerts=[{"code": "soc_low", "device": "us3000-1"}] * 17)),
        ("an alert code the contract does not know", False, solar_system(alerts=[{"code": "fire", "device": "us3000-1"}])),
        ("an alert without its device", False, solar_system(alerts=[{"code": "soc_low"}])),
        ("an alert with free text", False, solar_system(alerts=[{"code": "soc_low", "device": "us3000-1", "text": "low"}])),
        ("a device name in capitals", False, solar_system(alerts=[{"code": "soc_low", "device": "US3000"}])),
        ("a state of charge above 100", False, solar_system(soc_percent=100.5)),
        ("a negative state of charge", False, solar_system(soc_percent=-1)),
        ("a negative panel power", False, solar_system(pv_w=-1)),
        ("a negative load", False, solar_system(load_w=-1)),
        ("seventeen inverters", False, solar_system(inverters=17)),
        ("a battery count as text", False, solar_system(batteries="2")),
        ("a missing alert list", False, without(solar_system(), "alerts")),
        ("a kind that is not system", False, solar_system(kind="battery")),
        ("a node id with a slash", False, solar_system(node_id="solar/1")),
        ("an unknown field", False, solar_system(fuel=1)),
        ("not an object", False, [1, 2]),
    ],
    "voice_turn_result": [
        ("what was heard and the reply", True, voice_result()),
        ("with the audio in base64", True, voice_result(audio="AAAA")),
        ("with the audio left out", True, voice_result(audio_omitted="too_large")),
        ("empty texts", True, voice_result(heard="", reply="")),
        ("a missing reply", False, without(voice_result(), "reply")),
        ("a reason that does not exist", False, voice_result(audio_omitted="other")),
        ("with the number of the spoken challenge", True, voice_result(challenge="47")),
        ("a challenge of six digits", True, voice_result(challenge="123456")),
        ("a challenge of one digit", False, voice_result(challenge="4")),
        ("a challenge of seven digits", False, voice_result(challenge="1234567")),
        ("a challenge with a letter", False, voice_result(challenge="4a")),
        ("a challenge as a number", False, voice_result(challenge=47)),
        ("a text that is too long", False, voice_result(reply="x" * 2001)),
        ("an unknown field", False, voice_result(intent="arm")),
        ("not an object", False, "text"),
    ],
    "device_state": [
        ("a relay that is on", True, {"on": True}),
        ("a relay that is off", True, {"on": False}),
        ("the word instead of the flag", False, {"on": "ON"}),
        ("a number instead of the flag", False, {"on": 1}),
        ("an unknown field", False, {"on": True, "level": 3}),
        ("no field", False, {}),
        ("not an object", False, [True]),
    ],
    "server_alert": [
        ("a device alarm", True, server_alert()),
        ("a node that went high", True, {"service": "armor-server", "event": "alert.raised", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "node_id": "north-1", "targets": 2}),
        ("a camera that went offline", True, {"service": "armor-server", "event": "camera.offline", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "camera_id": "cam-01"}),
        ("an alarm with its level", True, server_alert(level=10)),
        ("a summary of repeated alarms", True, {"service": "armor-server", "event": "alarm.summary", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "alarm_id": "a5", "severity": "high", "code": "network_port_opened", "network_id": "net-1/aa:bb:cc:dd:ee:ff", "level": 6, "count": 8, "devices": 5}),
        ("a level over ten", False, server_alert(level=11)),
        ("a level of zero", False, server_alert(level=0)),
        ("a summary of nothing", False, server_alert(event="alarm.summary", count=0)),
        ("a test", True, {"service": "armor-server", "event": "alert.test", "at": "1970-01-01T00:00:00.000Z", "mode": "disarmed"}),
        ("a silent alarm", True, {"service": "armor-server", "event": "alarm.raised", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "alarm_id": "a2", "severity": "critical", "code": "duress_disarm", "alarm_node_id": "alarm-1", "silent": True}),
        ("a panel that did not confirm the arming mode", True, {"service": "armor-server", "event": "alarm.raised", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "alarm_id": "a3", "severity": "high", "code": "mode_panel_sync_failed", "alarm_node_id": "mode_panel"}),
        ("a siren whose wiring is open", True, {"service": "armor-server", "event": "alarm.raised", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "alarm_id": "a4", "severity": "warning", "code": "alarm_siren_fault", "alarm_node_id": "alarm-1"}),
        ("a sign-in from outside the house", True, {"service": "armor-server", "event": "login.remote", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "login_user": "admin", "login_from": "203.0.113.9"}),
        ("a sign-in from outside from a country never seen", True, {"service": "armor-server", "event": "login.remote", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "login_user": "admin", "login_from": "203.0.113.9", "login_country": "ES", "login_country_new": True}),
        ("a new country on an event that is not a sign-in", False, {"service": "armor-server", "event": "alert.test", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "login_country": "ES"}, True),
        ("a country that is not two capital letters", False, {"service": "armor-server", "event": "login.remote", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "login_user": "admin", "login_from": "203.0.113.9", "login_country": "es"}),
        ("a sign-in from outside that names no one", False, {"service": "armor-server", "event": "login.remote", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "login_from": "203.0.113.9"}, True),
        ("another service", False, server_alert(service="someone-else")),
        ("an event that does not exist", False, server_alert(event="alarm.imagined")),
        ("a mode that does not exist", False, server_alert(mode="armed-away")),
        ("a severity that does not exist", False, server_alert(severity="urgent")),
        ("silent set to false", False, server_alert(silent=False)),
        ("an unknown field", False, server_alert(extra=1)),
        ("a missing time", False, without(server_alert(), "at")),
        ("a node event that names no node", False, {"service": "armor-server", "event": "node.offline", "at": "1970-01-01T00:00:00.000Z", "mode": "armed"}, True),
        ("a camera event that names no camera", False, {"service": "armor-server", "event": "camera.offline", "at": "1970-01-01T00:00:00.000Z", "mode": "armed"}, True),
        ("an alarm that does not say which", False, {"service": "armor-server", "event": "alarm.raised", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "device_id": "smoke-1"}, True),
        ("a silent test", False, {"service": "armor-server", "event": "alert.test", "at": "1970-01-01T00:00:00.000Z", "mode": "armed", "silent": True}, True),
    ],
    "network_orders": [
        ("one order about a device", True, orders()),
        ("no order waiting", True, orders(commands=[])),
        ("a sweep", True, orders(commands=[{"id": "c1", "type": "scan_now"}])),
        ("an inspection with a sealed login", True, order(type="inspect", port=80, auth_sealed="A" * 64)),
        ("a wake-up with the MAC", True, order(type="wake", mac="14:2e:5e:00:00:01")),
        ("four orders, the most at once", True, orders(commands=[{"id": f"c{i}", "type": "scan_now"} for i in range(4)])),
        ("five orders", False, orders(commands=[{"id": f"c{i}", "type": "scan_now"} for i in range(5)])),
        ("not accepted", False, orders(accepted=False)),
        ("an unknown order", False, order(type="format")),
        ("an address with a leading zero", False, order(ip="192.168.0.01")),
        ("a port of 0", False, order(type="http", port=0)),
        ("a sealed login in clear text", False, order(type="inspect", auth="admin:1234")),
        ("a sealed login that is too short", False, order(type="inspect", auth_sealed="AAAA")),
        ("an unknown field", False, orders(extra=True)),
        ("an order about a device that names none", False, orders(commands=[{"id": "c1", "type": "ping"}]), True),
        ("a sweep about a device", False, order(type="scan_now"), True),
        ("a wake-up without a MAC", False, order(type="wake"), True),
        ("a port on a ping", False, order(port=80), True),
        ("a sealed login on a ping", False, order(auth_sealed="A" * 64), True),
        ("an order twice", False, orders(commands=[{"id": "c1", "type": "scan_now"}, {"id": "c1", "type": "scan_now"}]), True),
    ],
    "node_health": [
        ("an alarm node on a cable", True, node_health()),
        ("a radar on Wi-Fi", True, wifi_health(family="radar", node_id="north-1", board="s3-wifi")),
        ("a solar node", True, node_health(family="solar", node_id="solar-1")),
        ("an electrical node", True, node_health(family="electrical", node_id="electrical-1")),
        ("a wall panel", True, wifi_health(family="hmi", node_id="hall-panel", board="lcd7box")),
        ("a four part firmware version", True, node_health(firmware="0.8.0.1")),
        ("the contracts it was checked against, four parts", True, node_health(contract="0.8.0.7")),
        ("the contracts it was checked against, three parts", True, node_health(family="solar", node_id="solar-1", contract="0.8.0")),
        ("contracts with a v", False, node_health(contract="v0.8.0.7")),
        ("contracts with two parts", False, node_health(contract="0.8")),
        ("contracts with a line feed at the end", False, node_health(contract="0.8.0.7\n")),
        ("contracts as a number", False, node_health(contract=8)),
        ("contracts empty", False, node_health(contract="")),
        ("the minimum a node must say", True, {k: v for k, v in node_health().items() if k not in ("board", "low_stack_tasks")}),
        ("a node that has logged an error", True, node_health(last_error="mqtt: the broker refused the identity")),
        ("a node that restarted after a crash", True, node_health(reset_reason="panic", uptime_s=12)),
        ("a node with no link", True, node_health(link="none", link_up=False)),
        ("a Wi-Fi link that is down", True, node_health(link="wifi", link_up=False)),
        ("a node that reconnected nine times", True, node_health(broker_reconnects=9)),
        ("the least heap equals the heap free", True, node_health(heap_min=142000)),
        ("a radar that tells its internal memory and its external RAM", True, wifi_health(family="radar", node_id="north-1", board="s3-wifi", heap_free=7900000, heap_min=7800000, heap_internal_free=72704, heap_internal_min=60112, heap_internal_largest=36864, psram_free=7700000)),
        ("a board with no external RAM that tells its internal memory", True, node_health(heap_internal_free=90112, heap_internal_min=71000, heap_internal_largest=65536)),
        ("the internal figures equal to what is free", True, node_health(heap_internal_free=50000, heap_internal_min=50000, heap_internal_largest=50000)),
        ("a reset reason outside the list", False, node_health(reset_reason="cosmic_ray")),
        ("a family outside the list", False, node_health(family="toaster")),
        ("the kind of another message", False, node_health(kind="health")),
        ("a firmware that is not a version", False, node_health(firmware="latest")),
        ("a firmware of five parts", False, node_health(firmware="0.8.0.1.2")),
        ("a negative uptime", False, node_health(uptime_s=-1)),
        ("an uptime as a string", False, node_health(uptime_s="1d")),
        ("a negative heap", False, node_health(heap_free=-1)),
        ("a link outside the list", False, node_health(link="lte")),
        ("a link flag as a number", False, node_health(link_up=1)),
        ("a signal stronger than zero", False, wifi_health(rssi_dbm=5)),
        ("a signal weaker than -120", False, wifi_health(rssi_dbm=-121)),
        ("an empty board", False, node_health(board="")),
        ("a board of thirty-three characters", False, node_health(board="b" * 33)),
        ("an empty error", False, node_health(last_error="")),
        ("an error of 97 characters", False, node_health(last_error="e" * 97)),
        ("sixty-five tasks short of stack", False, node_health(low_stack_tasks=65)),
        ("a node that names the task with the least stack left", True, node_health(stack_min_free=2400, stack_min_task="mqtt_link")),
        ("a task short of stack that is named", True, node_health(low_stack_tasks=1, stack_min_free=0, stack_min_task="meters")),
        ("a negative stack", False, node_health(stack_min_free=-1, stack_min_task="main")),
        ("a stack as a string", False, node_health(stack_min_free="2 KB", stack_min_task="main")),
        ("an empty task name", False, node_health(stack_min_free=100, stack_min_task="")),
        ("a task name of thirty-three characters", False, node_health(stack_min_free=100, stack_min_task="t" * 33)),
        ("the stack without the task", False, node_health(stack_min_free=100), True),
        ("the task without the stack", False, node_health(stack_min_task="main"), True),
        ("a node whose work is paused", True, node_health(control_state="paused", control_since_ms=1760000000000, control_by="ana", control_until_s=1800)),
        ("a node in standby", True, node_health(control_state="standby", control_since_ms=1760000000000, control_by="ana")),
        ("a node in standby while the clock is not set", True, node_health(control_state="standby", control_since_ms=0, control_by="ana")),
        ("a node that works", True, node_health(control_state="running")),
        ("a node in maintenance", True, node_health(control_state="running", maintenance=True, maintenance_until_s=3000)),
        ("a node with the maintenance flag off", True, node_health(maintenance=False)),
        ("a control state that does not exist", False, node_health(control_state="asleep")),
        ("deep sleep as a control state", False, node_health(control_state="deep_sleep")),
        ("since on a node that works", False, node_health(control_state="running", control_since_ms=5), True),
        ("by on a node with no state", False, node_health(control_by="ana"), True),
        ("time left on a node in standby", False, node_health(control_state="standby", control_until_s=60), True),
        ("time left on a node that works", False, node_health(control_state="running", control_until_s=60), True),
        ("maintenance time left with the flag off", False, node_health(maintenance=False, maintenance_until_s=60), True),
        ("maintenance time left without the flag", False, node_health(maintenance_until_s=60), True),
        ("a person with a line feed", False, node_health(control_state="standby", control_by="ana\n")),
        ("a negative time left", False, node_health(control_state="paused", control_until_s=-1)),
        ("no firmware", False, {k: v for k, v in node_health().items() if k != "firmware"}),
        ("no reset reason", False, {k: v for k, v in node_health().items() if k != "reset_reason"}),
        ("no reconnect count", False, {k: v for k, v in node_health().items() if k != "broker_reconnects"}),
        ("a node id with a space", False, node_health(node_id="my node")),
        ("a negative timestamp", False, node_health(timestamp_ms=-1)),
        ("an unknown field", False, node_health(temp_c=41)),
        ("a command in a report", False, node_health(command="restart")),
        ("a negative internal memory", False, node_health(heap_internal_free=-1, heap_internal_min=0, heap_internal_largest=0)),
        ("a negative external RAM", False, node_health(psram_free=-1)),
        ("an internal memory as a string", False, node_health(heap_internal_free="72 KB", heap_internal_min=1, heap_internal_largest=1)),
        ("the least internal memory above what is free", False, node_health(heap_internal_free=50000, heap_internal_min=60000, heap_internal_largest=40000), True),
        ("a biggest block above what is free", False, node_health(heap_internal_free=50000, heap_internal_min=40000, heap_internal_largest=60000), True),
        ("the internal memory told in part", False, node_health(heap_internal_free=50000), True),
        ("the least heap above the heap free", False, node_health(heap_min=150000), True),
        ("a signal on a cable", False, node_health(rssi_dbm=-50), True),
        ("a signal on a Wi-Fi link that is down", False, node_health(link="wifi", link_up=False, rssi_dbm=-50), True),
        ("no link but the link is up", False, node_health(link="none", link_up=True), True),
        ("a node after a crash with the report of it", True, node_health(reset_reason="panic", uptime_s=12, boot=dict(BOOT), coredump={"present": True, "size": 41000})),
        ("a restart of the node's own guard", True, node_health(reset_reason="software", uptime_s=20, boot={"cause": "guard_low_memory", "reset_reason": "software", "coredump": False, "deliberate": False, "guard": True})),
        ("a brown-out that kept no figures", True, node_health(reset_reason="brownout", boot={"cause": "brownout", "reset_reason": "brownout", "coredump": False, "deliberate": False, "guard": False})),
        ("the memory gate", True, node_health(memory_gate=dict(GATE))),
        ("a gate that is closed", True, node_health(memory_gate=dict(GATE, closed=True, transitions=5))),
        ("no core dump", True, node_health(coredump={"present": False})),
        ("the checks of the settings", True, node_health(config_check={"snapshot": "restored", "reverted": "reapplied"})),
        ("one check of the settings", True, node_health(config_check={"reverted": "failed"})),
        ("a radar node with its sensor", True, radar_health()),
        ("a radar node with three sensors", True, radar_health(sensors=[dict(SENSOR),
            {"sensor_id": 2, "model": "ld2410", "state": "reporting", "firmware_known": True, "firmware": "2.44.25062313", "bluetooth": "none"},
            {"sensor_id": 3, "model": "ld2412", "state": "silent", "firmware_known": False, "bluetooth": "unknown", "quirk": "ld2412_unknown_firmware"}])),
        ("a sensor whose Bluetooth is open", True, radar_health(sensors=[dict(SENSOR, bluetooth="open", mac="8F:27:2E:B8:0F:65", bluetooth_alert=True)], radar=dict(RADAR_FACTS, sensor_bluetooth_off=True))),
        ("a sensor in the serial bridge", True, radar_health(sensors=[dict(SENSOR, state="bridge")], radar=dict(RADAR_FACTS, bridge_open=True))),
        ("a covered radar", True, radar_health(radar=dict(RADAR_FACTS, masked=True, events_buffered=12))),
        ("a radar node with no sensor on a port", True, radar_health(sensors=[])),
        ("a boot cause outside the list", False, node_health(boot=dict(BOOT, cause="cosmic_ray"))),
        ("a boot report without the core dump flag", False, node_health(boot={k: v for k, v in BOOT.items() if k != "coredump"})),
        ("a boot report with an unknown member", False, node_health(boot=dict(BOOT, stack="x"))),
        ("the biggest block over the free memory in the boot report", False, node_health(boot=dict(BOOT, heap_internal_largest=60000, heap_internal_free=52000)), True),
        ("only one of the boot figures", False, node_health(boot={k: v for k, v in BOOT.items() if k != "heap_internal_largest"}), True),
        ("a gate without its levels", False, node_health(memory_gate={"closed": False, "transitions": 0})),
        ("a core dump of size zero", False, node_health(coredump={"present": True, "size": 0})),
        ("a size for a core dump that is not there", False, node_health(coredump={"present": False, "size": 100}), True),
        ("a check outcome outside the list", False, node_health(config_check={"snapshot": "ok"})),
        ("sensors on an alarm node", False, node_health(sensors=[dict(SENSOR)], radar=dict(RADAR_FACTS)), True),
        ("sensors without the facts of the engine", False, {k: v for k, v in radar_health().items() if k != "radar"}, True),
        ("a sensor told twice", False, radar_health(sensors=[dict(SENSOR), dict(SENSOR)]), True),
        ("a firmware without firmware_known", False, radar_health(sensors=[dict(SENSOR, firmware_known=False)]), True),
        ("a Bluetooth address while the Bluetooth is closed", False, radar_health(sensors=[dict(SENSOR, mac="8F:27:2E:B8:0F:65")]), True),
        ("a sensor model outside the list", False, radar_health(sensors=[dict(SENSOR, model="ld9999")])),
        ("a fourth sensor", False, radar_health(sensors=[dict(SENSOR, sensor_id=4)])),
        ("a sensor with an unknown member", False, radar_health(sensors=[dict(SENSOR, secret="x")])),
        ("a firmware text with a space and a slash", False, radar_health(sensors=[dict(SENSOR, firmware="1.0 /x")])),
        ("more than a thousand buffered events", False, radar_health(radar=dict(RADAR_FACTS, events_buffered=1001))),
    ],
    "arm_profile": [
        ("a night profile", True, profile()),
        ("the base only", True, {"id": "away", "name": "Away", "base": "away"}),
        ("a silent profile", True, profile(siren=False, notify="normal")),
        ("a zone switched on in stay", True, {"id": "home", "name": "Home", "base": "stay", "zones": [{"id": "hall", "armed": True}]}),
        ("a zone with a delay", True, profile(zones=[{"id": "back-door", "delay": "instant"}])),
        ("a zone with nothing to say", True, profile(zones=[{"id": "hall"}])),
        ("a custom id with an underscore and a dash", True, profile(id="custom_1-b")),
        ("an id of sixteen characters", True, profile(id="a" * 16)),
        ("an id of seventeen characters", False, profile(id="a" * 17)),
        ("an id starting with a dash", False, profile(id="-night")),
        ("an id with capitals", False, profile(id="Night")),
        ("a name of thirty-two characters", True, profile(name="n" * 32)),
        ("a name of thirty-three characters", False, profile(name="n" * 33)),
        ("no id", False, {k: v for k, v in profile().items() if k != "id"}),
        ("a base of disarmed", False, profile(base="disarmed")),
        ("a delay of 300 seconds", True, profile(entry_delay_s=300, exit_delay_s=300)),
        ("a delay of 301 seconds", False, profile(exit_delay_s=301)),
        ("a fractional delay", False, profile(entry_delay_s=1.5)),
        ("notify as a boolean", False, profile(notify=True)),
        ("an unknown field", False, profile(armed=True)),
        ("zones that are not a list", False, profile(zones={"id": "x"})),
        ("a zone named twice", False, profile(zones=[{"id": "x", "armed": True}, {"id": "x", "armed": False}]), True),
        ("a zone left out that has a delay", False, profile(zones=[{"id": "x", "armed": False, "delay": "instant"}]), True),
    ],
    "connection_event": [
        ("a sign-in to Studio", True, connection_event()),
        ("a sign-in with the second factor", True, connection_event(two_factor=True, origin="remote")),
        ("a sign-in the administrator sees with its address", True, connection_event(ip="192.168.0.20", agent="Mozilla/5.0")),
        ("a refused sign-in", True, connection_event(action="login_failed")),
        ("a wrong code of the second factor", True, connection_event(action="second_factor_failed")),
        ("an app seen for the first time", True, connection_event(action="first_seen", client_kind="android", app_version="0.6.6")),
        ("the panel of a node opened", True, connection_event(action="panel_opened", client_kind="node", subject="radar-1")),
        ("a client with no user", True, {k: v for k, v in connection_event(client_kind="voice").items() if k != "user"}),
        ("a session that expired", True, connection_event(action="session_expired")),
        ("an action outside the list", False, connection_event(action="hijacked")),
        ("a client kind outside the list", False, connection_event(client_kind="toaster")),
        ("a client id that is not a hash", False, connection_event(client_id="ana")),
        ("another type", False, connection_event(type="system")),
        ("a password in the event", False, connection_event(password="secret")),
        ("a token in the event", False, connection_event(token="abc")),
        ("a user of 61 characters", False, connection_event(user="u" * 61)),
        ("an application version with a space", False, connection_event(app_version="0.6 6")),
        ("an id of zero", False, connection_event(id=0)),
        ("no action", False, {k: v for k, v in connection_event().items() if k != "action"}),
        ("the second factor as a number", False, connection_event(two_factor=1)),
    ],
    "system_event": [
        ("a node that appeared", True, system_event()),
        ("a node that went away", True, system_event(action="disappeared")),
        ("a node whose firmware changed", True, system_event(action="firmware_changed", version="0.3.8", previous_version="0.3.7")),
        ("the broker lost", True, system_event(category="broker", action="disconnected", subject="mqtt")),
        ("a setting changed by somebody", True, system_event(category="settings", action="changed", subject="rules", by="ana")),
        ("a service restarted", True, system_event(category="service", action="restarted", subject="armor-server", by="ana")),
        ("an update installed", True, system_event(category="update", action="installed", subject="armor-server", version="0.7.2")),
        ("the alarm armed with a profile", True, system_event(category="alarm", action="arm_requested", subject="alarm-1", profile="night", by="ana")),
        ("a battery operation ordered", True, system_event(category="batteries", action="battery_requested", subject="solar-1:2", by="ana", outcome="allowed")),
        ("a battery operation that ended badly", True, system_event(category="batteries", action="battery_operation", subject="solar-1:2", by="ana", outcome="failed")),
        ("a control order asked for", True, system_event(category="node", action="control_requested", subject="radar-1", by="ana", outcome="allowed")),
        ("a node that acknowledged an order", True, system_event(category="node", action="control_acknowledged", subject="radar-1", by="ana", outcome="allowed")),
        ("a node that applied an order", True, system_event(category="node", action="control_applied", subject="radar-1", by="ana", outcome="allowed")),
        ("a node that refused an order", True, system_event(category="node", action="control_refused", subject="radar-1", by="ana", outcome="denied")),
        ("a restarted node that came back", True, system_event(category="node", action="control_back", subject="radar-1", by="ana", outcome="allowed")),
        ("a restarted node that did not come back", True, system_event(category="node", action="control_lost", subject="radar-1", by="ana", outcome="failed")),
        ("a node that started after a crash", True, system_event(category="node", action="dirty_boot", subject="radar-1", profile="panic", version="0.7.9")),
        ("a node that restarted by its own guard", True, system_event(category="node", action="dirty_boot", subject="radar-1", profile="guard_low_memory", version="0.7.9")),
        ("a sensor whose Bluetooth is open", True, system_event(category="node", action="sensor_bluetooth_open", subject="radar-1:1", profile="ld2450")),
        ("a sensor whose Bluetooth was closed", True, system_event(category="node", action="sensor_bluetooth_closed", subject="radar-1:1", profile="ld2450")),
        ("an event of the perimeter engine", True, system_event(category="node", action="radar_event", subject="radar-1", profile="masking")),
        ("a diagnostic token issued", True, system_event(category="settings", action="diagnostic_token_issued", subject="a1b2c3d4e5f6", by="ana", outcome="allowed")),
        ("a diagnostic token revoked", True, system_event(category="settings", action="diagnostic_token_revoked", subject="a1b2c3d4e5f6", by="ana", outcome="allowed")),
        ("a diagnostic token used", True, system_event(category="settings", action="diagnostic_token_used", subject="a1b2c3d4e5f6", outcome="allowed")),
        ("a diagnostic token refused", True, system_event(category="settings", action="diagnostic_token_denied", subject="a1b2c3d4e5f6", outcome="denied")),
        ("the siren silenced", True, system_event(category="alarm", action="silence_requested", subject="alarm-1")),
        ("a backup made", True, system_event(category="backup", action="backup_made")),
        ("a refused change", True, system_event(category="settings", action="changed", outcome="denied")),
        ("a category outside the list", False, system_event(category="weather")),
        ("an action outside the list", False, system_event(action="exploded")),
        ("a free text", False, system_event(detail="password=hunter2")),
        ("a value of the setting", False, system_event(value="1234")),
        ("a version that is not a version", False, system_event(version="latest")),
        ("a profile with capitals", False, system_event(profile="Night")),
        ("a subject of 81 characters", False, system_event(subject="s" * 81)),
        ("another type", False, system_event(type="connection")),
        ("no category", False, {k: v for k, v in system_event().items() if k != "category"}),
    ],
    "connection_client": [
        ("the Android app of a person", True, connection_client()),
        ("a Studio with its address, for an administrator", True, connection_client(kind="studio", ip="10.0.0.5", agent="Mozilla/5.0", origin="local")),
        ("a client that was refused once", True, connection_client(logins_failed=1, last_failure="2026-01-02T09:00:00.000Z")),
        ("the voice service with no user", True, {k: v for k, v in connection_client(kind="voice").items() if k not in ("user", "app_version")}),
        ("the panel of a node", True, connection_client(kind="node", label="radar-1")),
        ("a negative count of sessions", False, connection_client(active_sessions=-1)),
        ("a count as text", False, connection_client(logins_ok="3")),
        ("a kind outside the list", False, connection_client(kind="fridge")),
        ("an id that is not a hash", False, connection_client(id="123")),
        ("a cookie in the client", False, connection_client(cookie="abc")),
        ("no last seen", False, {k: v for k, v in connection_client().items() if k != "last_seen"}),
    ],
    "node_control_command": [
        ("an arm of restart", True, control_arm(operation="restart")),
        ("an arm of pause", True, control_arm(operation="pause")),
        ("an arm of resume", True, control_arm(operation="resume")),
        ("an arm of standby", True, control_arm(operation="standby")),
        ("an arm of identify", True, control_arm(operation="identify")),
        ("an arm of diagnostics", True, control_arm(operation="diagnostics")),
        ("an arm of maintenance_on", True, control_arm(operation="maintenance_on")),
        ("an arm of maintenance_off", True, control_arm(operation="maintenance_off")),
        ("an arm for every node, a rolling restart", True, control_arm(node_id="all", mode="rolling")),
        ("an arm for every node, to pause", True, control_arm(node_id="all", operation="pause")),
        ("an arm for every node, to go to standby", True, control_arm(node_id="all", operation="standby")),
        ("an arm for every node, to resume", True, control_arm(node_id="all", operation="resume")),
        ("an execute of a restart", True, control_execute()),
        ("an execute of a restart, rolling, in the third place", True, control_execute(mode="rolling", slot=2)),
        ("an execute of a restart with an extra delay", True, control_execute(delay_s=600)),
        ("an execute of a restart in the last place", True, control_execute(mode="rolling", slot=63)),
        ("an execute of a restart without delay", True, control_execute(delay_s=0)),
        ("an execute of a pause with the default length", True, control_execute(operation="pause")),
        ("an execute of a pause for a minute", True, control_execute(operation="pause", duration_s=60)),
        ("an execute of a pause for an hour", True, control_execute(operation="pause", duration_s=3600)),
        ("an execute of resume", True, control_execute(operation="resume")),
        ("an execute of standby", True, control_execute(operation="standby")),
        ("an execute of identify with the default length", True, control_execute(operation="identify")),
        ("an execute of identify for five seconds", True, control_execute(operation="identify", duration_s=5)),
        ("an execute of identify for five minutes", True, control_execute(operation="identify", duration_s=300)),
        ("an execute of diagnostics", True, control_execute(operation="diagnostics")),
        ("an execute of maintenance on with the default length", True, control_execute(operation="maintenance_on")),
        ("an execute of maintenance on for eight hours", True, control_execute(operation="maintenance_on", duration_s=28800)),
        ("an execute of maintenance off", True, control_execute(operation="maintenance_off")),
        ("a person called with an address and a dot", True, control_arm(requested_by="ana.lopez@home")),
        ("an execute for every node: a token is one node's", False, control_execute(node_id="all"), True),
        ("an arm that carries a token", False, control_arm(token=TOKEN), True),
        ("an execute without its token", False, without(control_execute(), "token"), True),
        ("an arm with a delay", False, control_arm(delay_s=5), True),
        ("an arm with a slot", False, control_arm(mode="rolling", slot=1), True),
        ("a slot in the mode now", False, control_execute(slot=1), True),
        ("a delay on a pause", False, control_execute(operation="pause", delay_s=5), True),
        ("a slot on a pause", False, control_execute(operation="pause", mode="rolling", slot=1), True),
        ("rolling on a pause", False, control_arm(operation="pause", mode="rolling"), True),
        ("rolling on standby", False, control_arm(operation="standby", mode="rolling"), True),
        ("rolling on resume for every node", False, control_arm(node_id="all", operation="resume", mode="rolling"), True),
        ("a duration on an arm", False, control_arm(operation="pause", duration_s=600), True),
        ("a duration on a restart", False, control_execute(duration_s=60), True),
        ("a duration on resume", False, control_execute(operation="resume", duration_s=60), True),
        ("a duration on standby: it has no end", False, control_execute(operation="standby", duration_s=60), True),
        ("a duration on diagnostics", False, control_execute(operation="diagnostics", duration_s=60), True),
        ("a duration on maintenance off", False, control_execute(operation="maintenance_off", duration_s=60), True),
        ("a pause of 59 seconds", False, control_execute(operation="pause", duration_s=59), True),
        ("a pause of an hour and a second", False, control_execute(operation="pause", duration_s=3601), True),
        ("identify for four seconds", False, control_execute(operation="identify", duration_s=4), True),
        ("identify for 301 seconds", False, control_execute(operation="identify", duration_s=301), True),
        ("maintenance for 59 seconds", False, control_execute(operation="maintenance_on", duration_s=59), True),
        ("maintenance for eight hours and a second", False, control_execute(operation="maintenance_on", duration_s=28801), True),
        ("a duration of a day and a second", False, control_execute(operation="maintenance_on", duration_s=86401)),
        ("a duration of zero", False, control_execute(operation="pause", duration_s=0)),
        ("a slot of 64", False, control_execute(mode="rolling", slot=64)),
        ("a delay of 601 seconds", False, control_execute(delay_s=601)),
        ("a negative delay", False, control_execute(delay_s=-1)),
        ("a token that is too short", False, control_execute(token="abc")),
        ("a token with capitals", False, control_execute(token="0123456789ABCDEF0123456789ABCDEF")),
        ("an operation that erases the settings", False, control_arm(operation="factory_reset")),
        ("an operation that wipes the Wi-Fi", False, control_arm(operation="wipe_wifi")),
        ("an operation that erases the flash", False, control_arm(operation="erase")),
        ("an operation that puts the node into deep sleep", False, control_arm(operation="deep_sleep")),
        ("an operation that sleeps the radio", False, control_arm(operation="radio_sleep")),
        ("a wake timer", False, control_arm(operation="pause", wake_after_s=600)),
        ("a wake timer in an execute", False, control_execute(operation="standby", wake_timer_s=600)),
        ("an operation in capitals", False, control_arm(operation="RESTART")),
        ("no operation", False, without(control_arm(), "operation")),
        ("an action that erases the settings", False, control_arm(action="factory_reset")),
        ("a mode that does not exist", False, control_arm(mode="later")),
        ("no mode", False, without(control_arm(), "mode")),
        ("nobody to blame", False, without(control_arm(), "requested_by")),
        ("a requester with a line feed", False, control_arm(requested_by="ana\n")),
        ("a requester of 65 characters", False, control_arm(requested_by="a" * 65)),
        ("an empty requester", False, control_arm(requested_by="")),
        ("uppercase node id", False, control_arm(node_id="Radar-1")),
        ("a command id that is too short", False, control_arm(command_id="abc")),
        ("a command id of eight characters, as the first draft allowed", False, control_arm(command_id="d0d0d0d0")),
        ("a command id that is not hexadecimal", False, control_arm(command_id="d0d0d0d0zzzzzzzz")),
        ("another kind", False, control_arm(kind="electrical_command")),
        ("the kind of the first draft", False, control_arm(kind="node_restart_command")),
        ("unknown field", False, control_arm(force=True)),
        ("not an object", False, [1, 2]),
        ("the execute of diagnostics asking for the package", True, control_execute(operation="diagnostics", detail="package")),
        ("the execute of diagnostics asking for the log", True, control_execute(operation="diagnostics", detail="log")),
        ("a detail on an arm", False, control_arm(operation="diagnostics", detail="package"), True),
        ("a detail on the execute of a restart", False, control_execute(operation="restart", detail="package"), True),
        ("a detail that is not on the list", False, control_execute(operation="diagnostics", detail="everything")),
        ("a detail as a number", False, control_execute(operation="diagnostics", detail=1)),
    ],
    "node_control_result": [
        ("a restart arm accepted, with its token", True, control_armed()),
        ("a pause arm accepted", True, control_armed(operation="pause")),
        ("a standby arm accepted", True, control_armed(operation="standby")),
        ("a diagnostics arm accepted", True, control_armed(operation="diagnostics")),
        ("the node is restarting now", True, control_going()),
        ("the node is restarting in a rolling slot", True, control_going(mode="rolling", restart_in_s=90)),
        ("a pause applied", True, control_applied()),
        ("a pause for ten minutes", True, control_applied(until_s=600)),
        ("a pause applied while the clock is not set", True, control_applied(since_ms=0)),
        ("a resume applied", True, {k: v for k, v in control_applied(operation="resume", state="running").items() if k not in ("until_s", "since_ms")}),
        ("a standby applied", True, {k: v for k, v in control_applied(operation="standby", state="standby").items() if k != "until_s"}),
        ("identify applied while paused", True, control_applied(operation="identify", until_s=30)),
        ("maintenance on applied", True, {k: v for k, v in control_applied(operation="maintenance_on", state="running", maintenance=True, until_s=3600).items() if k != "since_ms"}),
        ("maintenance off applied", True, {k: v for k, v in control_applied(operation="maintenance_off", state="running").items() if k not in ("until_s", "since_ms")}),
        ("the diagnostics snapshot", True, control_diagnostics()),
        ("a diagnostics snapshot of the minimum", True, control_diagnostics(diagnostics={k: v for k, v in DIAGNOSTICS.items() if k not in ("psram_free", "stack_min_free", "rssi")})),
        ("refused: busy installing an update", True, control_refused()),
        ("refused: restarted a moment ago", True, control_refused(refusal="rate_limited")),
        ("refused: a battery operation is under way", True, control_refused(refusal="busy_battery")),
        ("refused: the panel is guarding", True, control_refused(refusal="busy_guarding")),
        ("a pause refused: a firmware upload is under way", True, control_refused(operation="pause", refusal="busy_upload")),
        ("a standby refused: the firmware is being copied to the other slot", True, control_refused(operation="standby", refusal="busy_slot_copy")),
        ("a pause refused: the node is paused already", True, control_refused(operation="pause", action="execute", refusal="already_in_state")),
        ("a resume refused: the node is running", True, control_refused(operation="resume", action="execute", refusal="already_in_state")),
        ("an execute refused: the token is not the one given", True, control_refused(action="execute", refusal="invalid_token")),
        ("an execute refused: the token is old", True, control_refused(action="execute", refusal="token_expired")),
        ("an execute refused: no arm came first", True, control_refused(action="execute", refusal="not_armed")),
        ("an execute refused: it is already going", True, control_refused(action="execute", refusal="already_restarting")),
        ("an execute refused: the node cannot do it", True, control_refused(action="execute", operation="identify", refusal="unavailable")),
        ("an armed answer without a token", False, without(control_armed(), "token"), True),
        ("a token in a refusal", False, control_refused(token=TOKEN, token_ttl_s=30), True),
        ("a token with no life", False, without(control_armed(), "token_ttl_s"), True),
        ("accepted with a refusal", False, control_armed(refusal="busy_update"), True),
        ("refused with refusal none", False, control_refused(refusal="none"), True),
        ("refused but accepted", False, control_refused(accepted=True, refusal="none"), True),
        ("a restarting answer that was not accepted", False, control_going(accepted=False, refusal="busy_update"), True),
        ("an accepted restart execute answered armed", False, control_armed(action="execute"), True),
        ("an accepted pause execute answered restarting", False, control_going(operation="pause"), True),
        ("an accepted restart execute answered applied", False, control_applied(operation="restart"), True),
        ("an accepted diagnostics execute answered applied", False, control_applied(operation="diagnostics"), True),
        ("an accepted pause arm answered applied", False, control_applied(action="arm"), True),
        ("an accepted pause execute answered armed", False, control_armed(action="execute", operation="pause"), True),
        ("a restarting answer without the uptime", False, without(control_going(), "uptime_s"), True),
        ("a restarting answer without the firmware", False, without(control_going(), "firmware"), True),
        ("an armed answer that says when the node goes", False, control_armed(restart_in_s=3), True),
        ("an applied answer without the state", False, without(control_applied(), "state"), True),
        ("an applied answer without the maintenance flag", False, without(control_applied(), "maintenance"), True),
        ("an applied answer that says when the node restarts", False, control_applied(restart_in_s=3), True),
        ("a restarting answer that names a state", False, control_going(state="running"), True),
        ("a diagnostics answer without the snapshot", False, without(control_diagnostics(), "diagnostics"), True),
        ("a snapshot in an applied answer", False, control_applied(diagnostics=dict(DIAGNOSTICS)), True),
        ("a snapshot in a refusal", False, control_refused(diagnostics=dict(DIAGNOSTICS)), True),
        ("already restarting found by a pause", False, control_refused(operation="pause", refusal="already_restarting"), True),
        ("a snapshot without the uptime", False, control_diagnostics(diagnostics=without(DIAGNOSTICS, "uptime_s"))),
        ("a snapshot with a state that does not exist", False, control_diagnostics(diagnostics={**DIAGNOSTICS, "state": "asleep"})),
        ("a snapshot with a secret", False, control_diagnostics(diagnostics={**DIAGNOSTICS, "wifi_password": "x"})),
        ("a snapshot with a signal stronger than zero", False, control_diagnostics(diagnostics={**DIAGNOSTICS, "rssi": 3})),
        ("a state that does not exist", False, control_applied(state="asleep")),
        ("deep sleep as a state", False, control_applied(state="deep_sleep")),
        ("an operation that is not on the list", False, control_refused(operation="factory_reset")),
        ("no operation", False, without(control_refused(), "operation")),
        ("a refusal that is not on the list", False, control_refused(refusal="because")),
        ("a reason that is not on the list", False, control_going(reason="factory_reset")),
        ("a token life of 121 seconds", False, control_armed(token_ttl_s=121)),
        ("a wait of an hour and a second", False, control_going(restart_in_s=3601)),
        ("a firmware with a v", False, control_going(firmware="v0.7.7")),
        ("a stage that does not exist", False, control_refused(stage="maybe")),
        ("another kind", False, control_armed(kind="electrical_result")),
        ("unknown field", False, control_armed(shell="reboot")),
        ("the diagnostics with the package", True, with_package(PACKAGE)),
        ("the diagnostics with the log alone", True, with_package(LOG_PACKAGE)),
        ("a package with no core dump", True, with_package({k: v for k, v in dict(PACKAGE, coredump={"present": False}).items() if k != "boot"})),
        ("a package that was cut", True, with_package(dict(PACKAGE, truncated=True))),
        ("a log that carries a heap", False, with_package(dict(LOG_PACKAGE, heap=PACKAGE["heap"])), True),
        ("a package without its tasks", False, with_package({k: v for k, v in PACKAGE.items() if k != "tasks"}), True),
        ("a package whose least internal memory is over what is free", False, with_package(dict(PACKAGE, heap=dict(PACKAGE["heap"], internal_min=90001))), True),
        ("a core dump summary for a dump that is not there", False, with_package(dict(PACKAGE, coredump={"present": False, "size": 10})), True),
        ("a package with a member for a password", False, with_package(dict(PACKAGE, password="x"))),
        ("a task state outside the list", False, with_package(dict(PACKAGE, tasks=[dict(TASKS[0], state="X")]))),
        ("a backtrace entry that is not an address", False, with_package(dict(PACKAGE, coredump={"present": True, "summary": {"task": "radar", "backtrace": ["not-an-address"]}}))),
        ("a log of text not allowed", False, with_package(dict(LOG_PACKAGE, log=5))),
        ("a package that is not an object", False, with_package("everything")),
    ],
    "node_maintenance": [
        ("a restart is about to happen", True, maintenance()),
        ("a pause", True, maintenance(reason="pause", expected_s=3600)),
        ("a standby with no expected time", True, without(maintenance(reason="standby"), "expected_s")),
        ("a firmware update", True, maintenance(reason="update", expected_s=600)),
        ("a firmware upload from the panel", True, maintenance(reason="upload", expected_s=300)),
        ("a window the operator asked for", True, maintenance(reason="operator", expected_s=3600)),
        ("a node announcing it alone", True, without(maintenance(), "requested_by")),
        ("the window is over", True, without(maintenance(active=False), "expected_s")),
        ("the window is over, the node says why", True, without(maintenance(active=False, reason="update"), "expected_s")),
        ("a window that ends with an expected time", False, maintenance(active=False), True),
        ("no firmware", False, without(maintenance(), "firmware")),
        ("no active flag", False, without(maintenance(), "active")),
        ("active as text", False, maintenance(active="yes")),
        ("a reason that is not on the list", False, maintenance(reason="factory_reset")),
        ("deep sleep as a reason", False, maintenance(reason="deep_sleep")),
        ("an expected time of zero", False, maintenance(expected_s=0)),
        ("an expected time over eight hours", False, maintenance(expected_s=28801)),
        ("a window of eight hours", True, maintenance(reason="operator", expected_s=28800)),
        ("a firmware with a v", False, maintenance(firmware="v0.7.7")),
        ("uppercase node id", False, maintenance(node_id="Radar-1")),
        ("another kind", False, maintenance(kind="node_control_result")),
        ("unknown field", False, maintenance(token="x")),
        ("not an object", False, [1, 2]),
    ],
    "radar_event": [
        ("a zone taken", True, radar_event()),
        ("a zone left after a time", True, radar_event(event="zone_clear", value=42)),
        ("a target that stays", True, radar_event(event="loiter", value=30, movement="still")),
        ("a line crossed in", True, radar_event(event="tripwire", name="gate", direction="in", count=3, movement="walking")),
        ("a line crossed out", True, radar_event(event="tripwire", name="gate", direction="out", count=1)),
        ("a path that was not followed", True, radar_event(event="path_violation", name="house", **{"from": "street"})),
        ("a path with no zone it came from", True, radar_event(event="path_violation", name="house")),
        ("sensors covered", True, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 0, "boot": 5, "seq": 1, "event": "masking", "value": 10}),
        ("the cover is off", True, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 0, "boot": 5, "seq": 2, "event": "masking_end"}),
        ("a sensor with its Bluetooth open", True, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 1760000000000, "boot": 5, "seq": 3, "event": "sensor_bluetooth_open", "name": "ld2450", "sensor_id": 1}),
        ("a sensor with its Bluetooth closed again", True, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 1760000000000, "boot": 5, "seq": 4, "event": "sensor_bluetooth_closed", "name": "ld2450", "sensor_id": 1}),
        ("the Wi-Fi jammed", True, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 1760000000000, "boot": 5, "seq": 5, "event": "wifi_jam"}),
        ("the Wi-Fi back", True, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 1760000000000, "boot": 5, "seq": 6, "event": "wifi_jam_end"}),
        ("the serial bridge opened by an administrator", True, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 1760000000000, "boot": 5, "seq": 7, "event": "bridge_opened", "name": "ld2410", "sensor_id": 2, "by": "ana"}),
        ("the serial bridge closed", True, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 1760000000000, "boot": 5, "seq": 8, "event": "bridge_closed", "name": "ld2410", "sensor_id": 2}),
        ("an event that is not on the list", False, radar_event(event="alarm_all")),
        ("a free text member", False, radar_event(text="hello")),
        ("a name that is too long", False, radar_event(name="x" * 25)),
        ("a sequence of zero", False, radar_event(seq=0)),
        ("a fourth sensor", False, radar_event(sensor_id=4)),
        ("a track of zero", False, radar_event(track_id=0)),
        ("a movement outside the list", False, radar_event(movement="flying")),
        ("a direction that is not in or out", False, radar_event(event="tripwire", direction="up")),
        ("a direction on a zone", False, radar_event(direction="in"), True),
        ("a zone it came from on a tripwire", False, radar_event(event="tripwire", **{"from": "street"}), True),
        ("an administrator on a zone", False, radar_event(by="ana"), True),
        ("an administrator with spaces", False, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 0, "boot": 5, "seq": 9, "event": "bridge_opened", "sensor_id": 1, "by": "ana maria"}),
        ("a Bluetooth event without the sensor", False, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 0, "boot": 5, "seq": 10, "event": "sensor_bluetooth_open"}, True),
        ("a jam that is about a target", False, {"kind": "radar_event", "node_id": "radar-1", "timestamp_ms": 0, "boot": 5, "seq": 11, "event": "wifi_jam", "track_id": 1}, True),
        ("uppercase node id", False, radar_event(node_id="Radar-1")),
        ("another kind", False, radar_event(kind="telemetry")),
        ("not an object", False, [1, 2]),
    ],
    "diagnostic_token_request": [
        ("two nodes for two hours", True, token_request()),
        ("one node, the default time", True, {"nodes": ["radar-1"]}),
        ("the longest time", True, token_request(ttl_s=86400)),
        ("the shortest time", True, token_request(ttl_s=300)),
        ("no nodes", False, token_request(nodes=[])),
        ("more than sixteen nodes", False, token_request(nodes=["node-%d" % i for i in range(17)])),
        ("a node named twice", False, token_request(nodes=["radar-1", "radar-1"]), True),
        ("every node as a word", False, token_request(nodes=["*"])),
        ("more than a day", False, token_request(ttl_s=86401)),
        ("less than five minutes", False, token_request(ttl_s=299)),
        ("a scope that asks for more", False, token_request(scope="admin")),
        ("a label that is too long", False, token_request(label="x" * 49)),
        ("uppercase node", False, token_request(nodes=["Radar-1"])),
        ("not an object", False, [1, 2]),
    ],
    "diagnostic_token_created": [
        ("a token that was just made", True, token_created()),
        ("a token with no label", True, {k: v for k, v in token_created().items() if k != "label"}),
        ("a token that expires before it was made", False, token_created(expires_at="2026-01-01T09:00:00.000Z"), True),
        ("a scope that is not read only", False, token_created(scope="admin")),
        ("a token that does not look like one", False, token_created(token="hunter2")),
        ("a token with the hash instead", False, {k: v for k, v in token_created().items() if k != "token"} | {"hash": "a" * 64}),
        ("no expiry", False, {k: v for k, v in token_created().items() if k != "expires_at"}),
        ("an id that is too short", False, token_created(id="abc")),
        ("a node named twice", False, token_created(nodes=["radar-1", "radar-1"]), True),
    ],
    "diagnostic_token_info": [
        ("a token not used yet", True, token_info()),
        ("a token that was used", True, token_info(uses=3, last_used_at="2026-01-01T10:30:00.000Z")),
        ("a token that expired", True, token_info(status="expired", uses=1, last_used_at="2026-01-01T11:00:00.000Z")),
        ("a token that was revoked", True, token_info(status="revoked", revoked_at="2026-01-01T10:45:00.000Z", revoked_by="ana", uses=2, last_used_at="2026-01-01T10:30:00.000Z")),
        ("a revoked token without who revoked it", False, token_info(status="revoked", revoked_at="2026-01-01T10:45:00.000Z"), True),
        ("a revocation on a token that is active", False, token_info(revoked_at="2026-01-01T10:45:00.000Z", revoked_by="ana"), True),
        ("a last use for a token never used", False, token_info(last_used_at="2026-01-01T10:30:00.000Z"), True),
        ("the secret in the list", False, token_info(token="armor-diag-" + "A" * 43)),
        ("the hash in the list", False, token_info(hash="a" * 64)),
        ("a status outside the list", False, token_info(status="paused")),
    ],
    "daily_summary": [
        ("a day with an intrusion", True, daily_summary()),
        ("a quiet day in Portuguese", True, daily_summary(language="pt", summary={"schema": "armor-daily-summary/1", "totals": {"events": 0, "alarms": 0, "serious_alarms": 0, "false_alarms": 0}, "by_type": {}, "by_zone": {}, "by_hour": [0] * 24}, text="Resumo diário")),
        ("a day with a pattern and its evidence", True, daily_summary(findings=[{"kind": "hourly_repeat", "subject": {"code": "intrusion", "zone": "garden"}, "count": 3, "detail": {"hours": [1, 2, 3], "tolerance_min": 5}, "evidence": [{"t_s": 3600.0, "code": "intrusion", "zone": "garden"}]}])),
        ("with the note of the AI provider", True, daily_summary(ai_note="Nothing unusual.")),
        ("a language outside the eight", False, daily_summary(language="xx")),
        ("a date that is not a date", False, daily_summary(date="yesterday")),
        ("hours of the day short of 24", False, daily_summary(summary={"schema": "armor-daily-summary/1", "totals": {"events": 0, "alarms": 0, "serious_alarms": 0, "false_alarms": 0}, "by_type": {}, "by_zone": {}, "by_hour": [0] * 23})),
        ("a count as text", False, daily_summary(summary={"schema": "armor-daily-summary/1", "totals": {"events": "3", "alarms": 2, "serious_alarms": 1, "false_alarms": 0}, "by_type": {}, "by_zone": {}, "by_hour": [0] * 24})),
        ("a pattern outside the list", False, daily_summary(findings=[{"kind": "ghost", "subject": {}, "count": 1, "detail": {}, "evidence": []}])),
        ("more than twenty events of evidence", False, daily_summary(findings=[{"kind": "hourly_repeat", "subject": {}, "count": 21, "detail": {}, "evidence": [{"t_s": float(i)} for i in range(21)]}])),
        ("a setting of the server in the report", False, daily_summary(config="/etc/armor/summary.json")),
        ("a note over 2000 characters", False, daily_summary(ai_note="n" * 2001)),
        ("no text", False, {k: v for k, v in daily_summary().items() if k != "text"}),
    ],
    "heatmap": [
        ("a map of two by two", True, heatmap()),
        ("an empty map", True, heatmap(accepted_positions=0, total=0.0, max=0.0, weights=[[0.0, 0.0], [0.0, 0.0]], normalized=[[0.0, 0.0], [0.0, 0.0]])),
        ("a map that remembers everything", True, heatmap(window_seconds=None)),
        ("a picture inside", False, heatmap(contains_images=True)),
        ("another schema", False, heatmap(schema="armor.vision.heatmap/v2")),
        ("a camera id with a slash", False, heatmap(camera_id="cam/front")),
        ("no camera", False, {k: v for k, v in heatmap().items() if k != "camera_id"}),
        ("zero columns", False, heatmap(cols=0)),
        ("a weight below zero", False, heatmap(weights=[[-1.0, 0.0], [1.0, 0.0]])),
        ("a normalized value above one", False, heatmap(normalized=[[1.5, 0.0], [0.5, 0.0]])),
        ("weights as a flat list", False, heatmap(weights=[2.0, 0.0, 1.0, 0.0])),
    ],
    "command": [
        ("calibrate", True, {"node_id": "north-1", "timestamp_ms": 9, "command": "calibrate"}),
        ("a command that also says its kind", True, {"node_id": "north-1", "timestamp_ms": 9, "command": "calibrate", "kind": "command"}),
        ("a command that says another kind", False, {"node_id": "north-1", "timestamp_ms": 9, "command": "calibrate", "kind": "telemetry"}),
        ("restart", True, {"node_id": "north-1", "timestamp_ms": 9, "command": "restart"}),
        ("thresholds with a sensitivity", True, {"node_id": "north-1", "timestamp_ms": 9, "command": "set_thresholds", "sensitivity": 7}),
        ("command outside the allow-list", False, {"node_id": "north-1", "timestamp_ms": 9, "command": "format_flash"}),
        ("uppercase command", False, {"node_id": "north-1", "timestamp_ms": 9, "command": "RESTART"}),
        ("sensitivity above 10", False, {"node_id": "north-1", "timestamp_ms": 9, "command": "set_thresholds", "sensitivity": 11}),
        ("sensitivity 0", False, {"node_id": "north-1", "timestamp_ms": 9, "command": "set_thresholds", "sensitivity": 0}),
        ("sensitivity on a restart", False, {"node_id": "north-1", "timestamp_ms": 9, "command": "restart", "sensitivity": 5}, True),
        ("sensitivity on a calibration", False, {"node_id": "north-1", "timestamp_ms": 9, "command": "calibrate", "sensitivity": 1}, True),
        ("thresholds without a sensitivity", True, {"node_id": "north-1", "timestamp_ms": 9, "command": "set_thresholds"}),
        ("missing command", False, {"node_id": "north-1", "timestamp_ms": 9}),
        ("unknown field", False, {"node_id": "north-1", "timestamp_ms": 9, "command": "restart", "shell": "rm -rf /"}),
    ],
}

# The bytes a signed alarm state is signed over, for the readers that verify it in another language (docs/CONTRACTS.md, "The signed state of an alarm").
SIGNING_KEY = "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f"


def _canonical(message: dict) -> str:
    def flag(name: str) -> str:
        return "1" if message[name] else "0"
    zones = ",".join(f"{z['id']}:{z['state']}:{'1' if z['bypassed'] else '0'}" for z in message["zones"])
    return "|".join(("armor-alarm-state", message["node_id"], str(message["timestamp_ms"]), message["phase"], message["mode"], flag("siren"), flag("locked_out"), flag("commands_enabled"),
                     ",".join(message["open_zones"]), zones, str(message["seq"])))


def signing_cases() -> str:
    cases = []
    samples = [
        ("an armed panel", alarm(seq=1790000000000)),
        ("a disarmed panel with no zones", alarm(phase="disarmed", mode="disarmed", zones=[], open_zones=[], events=[], seq=1790000000001)),
        ("a sounding alarm with an open zone", alarm(phase="alarm", siren=True, zones=[{"id": "window", "kind": "instant", "state": "triggered", "bypassed": False}], open_zones=["window"],
                                                        events=[{"ago_s": 3, "kind": "alarm", "zone": "window"}], seq=1790000000002)),
        ("a zone that is left out", alarm(zones=[{"id": "front-door", "kind": "entry", "state": "tamper", "bypassed": True}], open_zones=[], seq=1790000000003)),
        ("a locked-out panel that takes no commands", alarm(locked_out=True, commands_enabled=False, seq=0)),
    ]
    for name, message in samples:
        canonical = _canonical(message)
        sig = hmac.new(bytes.fromhex(SIGNING_KEY), canonical.encode("utf-8"), hashlib.sha256).hexdigest()
        cases.append({"name": name, "node_id": message["node_id"], "message": message, "canonical": canonical, "sig": sig})
    base = cases[0]
    tampered = [("the phase changed after signing", dict(base["message"], phase="disarmed", mode="disarmed")),
                ("the siren flag changed after signing", dict(base["message"], siren=True, phase="alarm")),
                ("a zone state changed after signing", dict(base["message"], zones=[dict(base["message"]["zones"][0], state="triggered"), base["message"]["zones"][1]])),
                ("the sequence changed after signing", dict(base["message"], seq=base["message"]["seq"] + 1))]
    doc = {"description": "Signed alarm states (docs/CONTRACTS.md, the signed state of an alarm): the key, the bytes that are signed (canonical, UTF-8), and the HMAC-SHA256 in hex of them. 'tampered' messages carry the sig of the first case and must not verify. Written by tools/make_conformance.py.",
           "key": SIGNING_KEY, "cases": cases,
           "tampered": [{"name": name, "message": message, "sig": base["sig"]} for name, message in tampered]}
    return json.dumps(doc, indent=1) + "\n"


def command_signing_cases() -> str:
    """Signed critical commands (docs/CONTRACTS.md, signed commands): the key of a node is HMAC-SHA256(master, "node|" + id), the signature is HMAC-SHA256(node key, "armor-command-v2|" + body) in hex, and the payload is the body with ,"sig":"<hex>"} in place of its closing brace."""
    def node_key(node_id: str) -> str:
        return hmac.new(bytes.fromhex(SIGNING_KEY), f"node|{node_id}".encode("utf-8"), hashlib.sha256).hexdigest()

    def sign(key: str, body: str) -> str:
        return hmac.new(bytes.fromhex(key), ("armor-command-v2|" + body).encode("utf-8"), hashlib.sha256).hexdigest()

    def payload_of(key: str, body: str) -> str:
        return body[:-1] + ',"sig":"' + sign(key, body) + '"}'

    bodies = [
        ("an arm of an alarm panel, away, forced", "alarm-1", '{"kind":"alarm_command","node_id":"alarm-1","timestamp_ms":1000000,"command_id":"c000000000000001","action":"arm","mode":"away","force":true,"nonce":"0123456789abcdef"}'),
        ("a disarm of an alarm panel", "alarm-1", '{"kind":"alarm_command","node_id":"alarm-1","timestamp_ms":1000001,"command_id":"c000000000000002","action":"disarm","nonce":"fedcba9876543210"}'),
        ("a close of a transfer switch with its token", "electrical-1", '{"kind":"electrical_command","node_id":"electrical-1","timestamp_ms":1000002,"command_id":"c000000000000003","switch":"transfer","action":"close_a","token":"00112233445566778899aabbccddeeff","nonce":"0f1e2d3c4b5a6978"}'),
    ]
    cases = [{"name": name, "node_id": node_id, "node_key": node_key(node_id), "body": body, "sig": sign(node_key(node_id), body), "payload": payload_of(node_key(node_id), body)} for name, node_id, body in bodies]
    first = cases[0]
    other_key = node_key("alarm-2")
    refused = [
        ("the action changed after signing", first["payload"].replace('"arm"', '"disarm"'), first["node_key"]),
        ("the node changed after signing", first["payload"].replace("alarm-1", "alarm-2"), first["node_key"]),
        ("the nonce changed after signing", first["payload"].replace("0123456789abcdef", "0123456789abcdee"), first["node_key"]),
        ("signed with the key of another node", payload_of(other_key, first["body"]), first["node_key"]),
        ("the signature is not the last field", first["body"][:-1] + ',"sig":"' + first["sig"] + '","extra":1}', first["node_key"]),
        ("a byte after the closing brace", first["payload"] + " ", first["node_key"]),
        ("the signature in capital letters", first["payload"].replace(first["sig"], first["sig"].upper()), first["node_key"]),
        ("a signature that is too short", first["payload"].replace(first["sig"], first["sig"][:-2]), first["node_key"]),
        ("no signature at all", first["body"], first["node_key"]),
    ]
    doc = {"description": "Signed critical commands (docs/CONTRACTS.md, signed commands): the master key, and for each node the key it holds, the body (the payload without its sig field), the HMAC-SHA256 in hex of 'armor-command-v2|' + body, and the payload as published. 'refused' payloads must not verify with the key given.",
           "master_key": SIGNING_KEY, "cases": cases,
           "refused": [{"name": name, "payload": payload, "node_key": key} for name, payload, key in refused]}
    return json.dumps(doc, indent=1) + "\n"


CHECK = "--check" in sys.argv[1:]
stale: list[str] = []
if not CHECK:
    ROOT.mkdir(exist_ok=True)
for kind, entries in cases.items():
    # A fourth item, True, marks a payload the schema accepts and the message-level rule refuses (a token where none belongs, a switch named twice).
    vectors = [{"name": name, "valid": valid, "payload": payload, **({"schema_valid": True} if extra else {})} for name, valid, payload, *extra in entries]
    schema_kind = {"solar_inverter": "inverter", "solar_battery": "battery", "solar_system": "system"}.get(kind, kind)   # the solar files are named after their schema, and carry the payload's kind
    text = json.dumps({"kind": schema_kind, "vectors": vectors}, indent=1) + "\n"
    if CHECK:
        path = ROOT / f"{kind}.json"
        if not path.is_file() or path.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            stale.append(f"{kind}.json")
    else:
        (ROOT / f"{kind}.json").write_text(text, encoding="utf-8", newline="\n")
        print(kind, len(vectors), "vectors")
voice_path = ROOT / "voice" / "turn_multipart.json"
voice_text = voice_cases.render()
if CHECK:
    if not voice_path.is_file() or voice_path.read_text(encoding="utf-8").replace("\r\n", "\n") != voice_text:
        stale.append("voice/turn_multipart.json")
else:
    voice_path.parent.mkdir(exist_ok=True)
    voice_path.write_text(voice_text, encoding="utf-8", newline="\n")
    print("voice/turn_multipart", len(voice_cases.cases()), "cases")
sign_path = ROOT / "signatures" / "alarm_state.json"
sign_text = signing_cases()
if CHECK:
    if not sign_path.is_file() or sign_path.read_text(encoding="utf-8").replace("\r\n", "\n") != sign_text:
        stale.append("signatures/alarm_state.json")
else:
    sign_path.parent.mkdir(exist_ok=True)
    sign_path.write_text(sign_text, encoding="utf-8", newline="\n")
    print("signatures/alarm_state", len(json.loads(sign_text)["cases"]), "cases")
cmd_path = ROOT / "signatures" / "command.json"
cmd_text = command_signing_cases()
if CHECK:
    if not cmd_path.is_file() or cmd_path.read_text(encoding="utf-8").replace("\r\n", "\n") != cmd_text:
        stale.append("signatures/command.json")
else:
    cmd_path.parent.mkdir(exist_ok=True)
    cmd_path.write_text(cmd_text, encoding="utf-8", newline="\n")
    print("signatures/command", len(json.loads(cmd_text)["cases"]), "cases")
if CHECK:
    if stale:
        print("CONFORMANCE=FAIL these files are not what tools/make_conformance.py writes (run it): " + ", ".join(stale))
        sys.exit(1)
    print(f"CONFORMANCE=PASS {len(cases)} files are current")
