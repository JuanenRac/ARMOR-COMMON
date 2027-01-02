# The firmware the node projects share

ARMOR-NODE-RADAR, ARMOR-NODE-SOLAR, ARMOR-NODE-ELECTRICAL, ARMOR-NODE-ALARM and ARMOR-NODE-HMI grew from one base: the network (Ethernet and Wi-Fi), the settings and users kept in flash, the web panel's server and its
login, the certificate of the HTTPS panel, the log, the source of randomness, the Bluetooth channel, the small JSON reader, the panel's page and its build. A fix made in
one project used to have to be made in the other two by hand, and the copies drifted.

`firmware_base/` keeps **each shared file once**, with the name of the project written as placeholders, and `tools/sync_firmware_base.py` writes it into every project that
uses it. Nothing is shared at build time: each project keeps its own copy in its own tree and builds exactly as before (ESP-IDF, in its own container, from its own
folder). The tool only keeps the copies equal.

## The four commands

```bash
python tools/sync_firmware_base.py status    # which file goes to which project, and which files are each project's own
python tools/sync_firmware_base.py check     # exit 1 when a copy differs from the base (ARMOR-DOCS/tools/check_all.sh runs it)
python tools/sync_firmware_base.py sync      # write the base into every project that uses each file
python tools/sync_firmware_base.py import    # add to the base what two or more projects have alike (nothing is ever taken out of it)
python tools/sync_firmware_base.py reviewed  # note that the files a node keeps its own of have been looked at against the base
```

## How to change a shared file

1. Edit it in `firmware_base/` (write the project's name as `@PROJECT@`, `@project-@`, `@project_@` or `@kind@`: see the top of the tool).
2. Run `sync`: the file is written into each of the five node projects (or the ones that use it), each with its own name, keeping the line endings of the
   checkout.
3. Build and test each project as usual.

If a change was made in a project's copy by mistake, `check` says so and `sync` puts the base back. If it was meant (a fix found in one project), copy it into the base and
`sync`, or run `import`, which takes what is identical in two or more projects as the base. `import` keeps every file and every target the manifest already has, and refuses to run
when a project named in it is not on disk.

A node may keep its own version of a shared file. `reviewed` records what the base looked like when that copy was last looked at; when the base changes afterwards, `check` prints a
`review:` line naming the node and the file, so that a fix made in the base is not silently missing there.

## The version of the base, and a base that is pushed before its nodes

`sync` also writes `firmware_base.lock` in the root of every node: the version of the base (a short hash of the manifest and of every file of the base) that its copies were synchronised with, and a short hash of each copy. The base and the five nodes are pushed one after the other, so for a while the repositories disagree; `check` tells that apart from a real failure:

- a copy that differs in a node whose lock holds **another** version than the base is **pending** (`FIRMWARE_BASE=PENDING`, exit 0): the node has not been synchronised yet, or already holds a newer base than the one that is pushed;
- a copy that was edited or deleted after the last `sync` (it no longer matches the hash in the lock) is **broken**, whatever version the lock holds;
- a copy that differs in a node whose lock holds **this** version is **broken** (`FIRMWARE_BASE=FAIL`): somebody edited the copy or ran no `sync`; a node without a lock file is also broken, because it has never been registered;
- the settings that the shared code reads and a node does not declare are always a failure.

So the base may be pushed first: its CI shows `PENDING` until the nodes are pushed, and turns red only when a node that says it is on this version drifts. The order of a change is: edit the base, `sync`, test the five nodes on temporary branches, push the base, push the five nodes (with their lock files), and start the firmware build of the five with nothing else pushed to main meanwhile.

## What is shared and what is not

`status` lists it. A file is shared by exactly the projects whose copies are identical once the name is turned into placeholders: the Ethernet driver, the entropy, the log, the
certificate, the settings store, the network, the Bluetooth channel and its framing, the login and the URL and address rules, the panel's page and the panel's build are shared;
what a project says in its own words is not: its settings, its panel's routes and pages (`web_server.cpp`, `api_shared`), its pins and its build profile, and, in ARMOR-NODE-RADAR, the
parts of the network and the broker link that only a radar node has (`mqtt_link` is shared by ARMOR-NODE-SOLAR, ARMOR-NODE-ELECTRICAL, ARMOR-NODE-HMI and ARMOR-NODE-ALARM).

## The sign-in screens of the panel

`tests/check_login_panel.mjs` is shared with the five projects. It runs the panel's own `text.js` and `app.js` against a made-up browser (Node.js; a project's host tests skip it where there is none) and checks that what was typed on the sign-in and set-up screens stays when another of the eight languages is chosen, that only what the node reads goes with the sign-in, and that the passwords are forgotten once the node has taken them.

## The test against a real broker

`tests/check_mosquitto.py` is shared with the five projects. It starts Mosquitto on a free port of the loopback address with the account rules of a node, plays the MQTT client of the node
(esp-mqtt: client id, retained birth and last will, QoS 1, its own order topic) with a small codec, and checks that what the node's serialiser prints (`emit_samples`) reaches the server
on the right topic, that an order reaches the node, that the node cannot write on another node's topics and that the retained last will arrives when the connection dies. Where Mosquitto is
not installed it says so and passes; the shared workflow installs it in the node repositories and sets `ARMOR_REQUIRE_MOSQUITTO`, so there a missing broker is a failure. If the broker does not start (a lost race for the port, a service that is late) the start is tried again, up to three times, 1 s and 2 s apart and on a new port; the checks themselves are never repeated. `tests/test_check_mosquitto.py`
of this repository tries the script against a stand-in broker.

## Limits

* The base is only as good as the projects' tests: a change to a shared file is tested by each project's host tests and built in each project's container, as any change.
* The tool never builds anything and never touches a file that is not in the base.
* The five projects have to be checked out next to ARMOR-COMMON (they are, for every other check of the family).

## Files that are not shared with every node

`main/Kconfig.projbuild` and `tools/build_node.sh` are listed without ARMOR-NODE-ELECTRICAL: its copies hold the switching image (`CONFIG_ARMOR_SWITCHING`, its pins and times, and `ARMOR_SWITCHING=1` in the build script), which no other node has. They are ARMOR-NODE-ELECTRICAL's own files; a change to the shared Kconfig or build script has to be made there by hand as well (`check` no longer looks at them).

`main/zigbee_bridge.cpp` and `main/zigbee_bridge.hpp` are listed for ARMOR-NODE-ELECTRICAL only: ARMOR-NODE-ALARM keeps its own copy, which takes a hook for the node itself to speak Zigbee while the radio is its own (see ARMOR-NODE-ALARM's `docs/FAILOVER.md`). `core/zigbee_bridge.hpp` (who may connect, the arbiter, the reset sequence) is still shared by both.

## The waits and Improv

The waits before a lost Wi-Fi network or broker is tried again are the node's `retry` settings (`core/node_settings.hpp`, read by `main/network.cpp` and `main/mqtt_link.cpp` into `core/backoff.hpp`): a first wait, a ceiling and a scatter, with the waits the firmware always used as defaults. Improv Wi-Fi over the USB cable (`main/improv_serial.cpp`) listens according to `improv.mode`: `setup` (the default, only while no Wi-Fi network is stored), `always` or `off`; `improv::should_listen` in `core/improv.hpp` decides and is tested on a computer. Flashing from the browser with Improv has been tried on a board; the retry waits have not been recorded on one.

## The health report

`core/node_health.hpp`, `main/node_health.hpp` and `main/node_health.cpp` are shared by the five nodes: the report every node publishes to `armor/health/<node>` (the `node_health` contract). `core/node_health.hpp` holds what is decided without hardware - the words of the ESP-IDF reset reasons, which link the node is on, the last error of the log, the JSON of the report - and is tested in `tests/test_base.cpp`; `main/node_health.cpp` reads the real values (heap, uptime, reset reason, the network status, the log) and sends the message about once a minute. `mqtt_link.cpp` counts the connections to the broker for it (ARMOR-NODE-RADAR's own `mqtt_link.cpp` too). Each node calls `node_health::start` from its `app_main.cpp` and lists `node_health.cpp` in its `main/CMakeLists.txt`. It has not run on a board.

`core/memory_budget.hpp`, `main/psram_mem.hpp` and `main/psram_mem.cpp` are shared by the five nodes: where the memory goes. A node has two kinds, the internal one (about 300 KB, shared by the radio, the drivers and every task stack) and 8 MB of external RAM (PSRAM) that nothing may touch while the flash is being written. `core/memory_budget.hpp` decides without hardware - when the internal memory is low (under 40 KB, back to normal over 48 KB, or no free block of 8 KB), where a big buffer or a task stack goes and whether that was a fallback, when the log says it (every minute, and at once when the state changes) - and is tested in `tests/test_base.cpp`. `main/psram_mem.cpp` reads the real heap and acts: `install_tls_allocator` (first thing in `app_main`: mbedTLS takes the external RAM and falls back to the internal memory where a board has none, which the stock "external" mode of ESP-IDF does not), `snapshot`, `allocate`/`release` for a long-lived buffer that only the CPU touches, `start_task` for a task whose stack may live in the external RAM, and `start_monitor`, the task that writes the line `memory: internal ... KB free (least ..., biggest block ...), PSRAM ...` in the log every minute. A task may use `start_task` only if it runs for ever and touches no flash at all (no NVS - not even a read -, no partition, no update, no restart of its own) and owns no DMA buffer on its stack; the update check, the broker link's sender and watchdog, the health report and the radar map qualify, the radio, the network, the settings, the update itself and the equipment's own tasks do not. The sdkconfig sends a request of up to 4096 bytes to the internal memory first and a bigger one to the external RAM first (`CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL`), and keeps 32 KB of the internal memory for what must be there. The health report carries the internal memory on its own (`heap_internal_*`, `psram_free`), because `heap_free` adds the external RAM and so never looks short. None of it has run on a board.

## Self-protection (memory, Bluetooth window, guard, gate)

`core/node_guard.hpp` and `core/ble_window.hpp` hold, as pure functions tested in `tests/test_base.cpp`, the rules by which a node protects itself: the watchdog over the tasks it needs and its internal memory (one clean restart after a minute of trouble, never more than three an hour of running time, the count kept in memory that survives a software reset), the gate that refuses new panel connections while the internal memory is short (it opens again over its opening levels, or after about a minute over its closing levels), the handler of a failed allocation (restart with a record, abort during a firmware write or when repeated within a minute), the dead-man switch (ten minutes without a message to a connected broker), and the window that closes Bluetooth set-up. `main/node_guard.cpp` reads the real values; `main/psram_mem.cpp` starts it first thing. `tools/check_sdkconfig.py` compares a build's generated `sdkconfig` with `sdkconfig.defaults` (a cached build directory keeps the old value of a line added later: delete it and build again). Every node registers the tasks it cannot do without with `nodeguard::expect_task` right before it makes them, and the web servers of the five nodes use `nodeguard::http_open_gate` as their `open_fn`. See `docs/NODE_FIRMWARE.md` of any node for what each rule does and its starting values. It has not run on a board.

## Diagnostics

`core/boot_report.hpp`, `core/config_snapshot.hpp`, `core/diag_package.hpp`, `main/node_diag.hpp`, `main/node_diag.cpp` and `tests/test_diag.cpp` are shared by the five nodes: the report of a dirty start (`boot` of the health report, from the reset reason of the chip, what the guard writes in memory that survives a software reset every two seconds and the record of an out-of-memory), the copy of the settings made right before an update and the check fifteen seconds after a start, the core dump in flash (the check, the summary, the download for an administrator of the panel and the erase) and the diagnostic package (the allow-list of settings, the washing of secrets, the bound on its size) that a `diagnostics` order with `detail` asks for. A node adds `node_diag.cpp` to its `main/CMakeLists.txt` and `espcoredump` to its `REQUIRES`, and its `sdkconfig.defaults` carries `CONFIG_ESP_COREDUMP_ENABLE_TO_FLASH=y`, `CONFIG_ESP_COREDUMP_DATA_FORMAT_ELF=y`, `CONFIG_ESP_COREDUMP_CHECKSUM_CRC32=y` and `CONFIG_ESP_COREDUMP_MAX_TASKS_NUM=32` (`tools/check_sdkconfig.py` checks the generated file). The `coredump` partition is 256 KB in the shared `partitions.csv` (and in the radar's and the touch panel's own tables; the touch panel's storage partition moved up by 64 KB); a board flashed by cable with the older 64 KB table keeps it, because an update over the air does not rewrite the partition table. A node with its own copy of `main/node_store.cpp` (the radar) carries the same changes by hand. The test builds a package from settings full of passwords, keys and names of the house and looks for each one in the answer. None of it has run on a board.

## Control from the server

`core/control_gate.hpp`, `main/node_control.hpp`, `main/node_control.cpp` and `tests/test_control.cpp` are shared by the five nodes: the typed orders the server can give a node (the `node_control_command` and `node_control_result` contracts). `core/control_gate.hpp` holds what is decided without hardware - the strict reading of an order, the one-time token bound to its operation (thirty seconds, one use, replay and a wrong operation refused), the refusals (busy installing, uploading, copying a slot or running a battery operation; too soon; already in that state), the state machine (running, paused with its timer, standby kept across restarts, the maintenance flag, the identify window), the rolling schedule of restarts and the JSON of every answer - and is tested in `tests/test_control.cpp` against the shared vectors. `main/node_control.cpp` subscribes to the node's own topic and to the topic of every node, keeps the standby in flash (loaded before the node's work starts), runs a one-second task for the timers and calls the node's hooks (`busy`, `on_state`, `identify`, `diagnostics_extra`); `node_control::working()` is what a node asks before it does its work. `main/node_health.cpp` adds the state to the health report. `main/relay_outputs.cpp` has `hold_open`, which opens every relay and keeps them still while the work is off (the electrical and the alarm node). There is no order that erases the settings, none for deep sleep and none that sets a wake timer. It has not run on a board. The planned-maintenance signal (`MaintenanceSignal`, `maintenance_json`, `follow_order`, `follow_tick`) is there too: the node publishes `armor/control/<node>/maintenance` retained (through `mqtt_link::publish_retained`) before it goes quiet and clears it when it is back, and the firmware update, the slot copy and the panel upload call `node_control::announce_maintenance` / `announce_maintenance_done` (a no-op when the server does not control the node). The guard of the previous section and this module work together: the guard does not count a missing task while the node is paused, in standby or on its way to a restart that was ordered (`node_control::working()`, `node_control::restart_pending()`; the memory rules stay in force), an ordered restart marks the memory that survives a software reset (`nodeguard::note_deliberate_restart`) so that the next start says it was not the guard's and it is not in the guard's ledger, and the standby kept in flash is loaded before the node's work starts, so it survives a restart of the guard.

The signature of the server's commands is shared too (`core/command_sig.hpp`, `core/hmac_sha256.hpp`). `command_sig::control_authorized` is what a node hands to `node_control::Options::authorize`: with the node's setting `security.control_require_sig` on (off by default) an order is read only when it carries a good signature made with the key of the node, is not a repeat and is fresh, and every order is refused when the node holds no valid key; with it off an unsigned order passes as before, but a signed one is still checked. The order gate then reads the order without its nonce and signature.

## The watch on the Wi-Fi link

`core/link_watch.hpp` and `tests/test_link_watch.cpp` are shared by the five nodes. The radio can stay "connected" while the gateway no longer answers the node, until the node is reset by hand. When the build option `ARMOR_NET_LINK_WATCH` is on (off by default), `main/network.cpp` pings the gateway every 20 seconds and `core/link_watch.hpp` decides: a round of pings counts as answered with a single reply (a lost packet is not an outage), and three silent rounds in a row force a fresh association. The rule touches no hardware and is tested on a computer; ARMOR-NODE-RADAR keeps its own `network.cpp` and uses the same rule. It has not run on a board.

## The page of the panel

The page of the panel is shared by the five nodes. In the Overview cards (Hardware, Flash memory and the rest) every value sits in a green frame that is as wide as its content, stays on the right and grows to the left, so long texts in any of the eight languages are not squeezed; on a narrow screen the label goes above its frame. The failed-login limit per minute (`system.login_limit_per_minute`, 30 by default, 0 for no global limit, at most 120) is a setting of the shared `node_settings` that the panel of every node accepts; the server and Studio read and change it through the panel with the login given once (`POST /api/v1/admin/nodes/settings`).

## The rescue network of a wrong fixed address

`core/gateway_rescue.hpp` (the rule, no hardware: when to open, when to close, who the panel lets in), `main/gateway_rescue.hpp` and `main/gateway_rescue.cpp` are shared by the five nodes. A node with a fixed address that gets no answer from its gateway (a ping, the gateway's answer to an address request, or its connection to the broker) for `system.gateway_rescue_after_s` seconds (120 to 3600, 300 by default) opens its set-up Wi-Fi network (with its password, never an open one) beside what it has, so the address can be corrected; nothing is erased. It closes after a few answered rounds in a row, and never under a firmware upload. The switch `system.gateway_rescue` is on by default and is a setting of each node (its own configuration file and panel); the node hands the shared code a `gatewayrescue::Config` (its set-up network and four plain functions: has an address, another access point is up, the broker is connected, an upload is running). The rules are tested in `tests/test_base.cpp`. It has not run on a board.

## The partition table

`partitions.csv` is shared by the four ESP32-S3 nodes (alarm, electrical, radar and solar; the touch screens have their own). It fills the 16 MB flash and nothing overlaps:

| Name | Type | Offset | Size | Use |
| --- | --- | --- | --- | --- |
| boot loader, table | | 0x0, 0x8000 | | written by the build |
| `nvs` | data | 0x9000 | 0x20000 (128 KB) | the settings of the node |
| `otadata` | data | 0x29000 | 0x2000 | which slot starts, and whether it is confirmed |
| `phy_init` | data | 0x2b000 | 0x1000 | radio calibration |
| `nvs_keys` | data | 0x2c000 | 0x1000 | the key that seals the secrets (empty on a new flash: the node makes one when it first needs it) |
| `coredump` | data | 0x30000 | 0x40000 (256 KB) | the last crash |
| `ota_0` | app | 0x70000 | 0x500000 (5 MB) | slot A |
| `ota_1` | app | 0x570000 | 0x500000 (5 MB) | slot B |
| `storage` | data (spiffs) | 0xa70000 | 0x590000 (5.5 MB) | reserve, not mounted by any code |

The applications sit on a 0x10000 boundary. The code never assumes the size of a slot: `github_update` and the upload of the panel read it from `esp_ota_get_next_update_partition()->size` (with a safety cap of 8 MB for what a server announces) and answer `image_too_big_for_slot` before the slot is erased. `tests/check_save_paths.py` checks the table (overlap, boundary, flash end, two slots of at least 5 MB) and that no fixed limit comes back.

The offsets of the first table (3 MB slots) are not the same, so a node changes to this table only by cable: save the settings (`config/export` of the panel), erase the flash, write the complete image (boot loader, table and application: `armor-<kind>-<version>-<board>-complete.bin` at address 0) and import the settings again. An update over the air cannot move the table; a node that still has the old one keeps working and refuses, with `image_too_big_for_slot`, an image that does not fit its 3 MB slots.
