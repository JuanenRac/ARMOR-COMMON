// A.R.M.O.R. - the settings every field node has, whatever it measures or guards: its identity, the way in (Ethernet or Wi-Fi), the access point, the broker, the clock, the panel's mode, Bluetooth,
// the language and the periodic restart. Read, checked and written here, once, for the electrical node and the alarm node (and for any other that adopts it).
// Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>. GPL-3.0-or-later.
//
// One document (JSON) holds everything that differs from node to node, so the same firmware image serves every node and nothing secret has to be compiled in. This file only reads, checks and
// writes that document; it touches no hardware, so all of it is tested on a computer. Passwords are never written back to the panel: a section sent without a password (or with an empty one)
// keeps the stored one, and "password_set" tells the panel that there is one.
#pragma once
#include <algorithm>
#include <string>
#include <string_view>
#include <vector>

#include "board_s3.hpp"
#include "config_common.hpp"
#include "admin_sources.hpp"
#include "gateway_rescue.hpp"
#include "json.hpp"
#include "mqtt_tls.hpp"
#include "net_text.hpp"
#include "node_id.hpp"
#include "store_check.hpp"

namespace armor::config {

constexpr int kVersion = 1;

enum class WifiSecurity { kOpen, kWpa2, kWpa3, kWpa2Wpa3 };
// The panel over plain HTTP only, over HTTP and HTTPS (a certificate the node made for itself), or over HTTPS only (port 80 sends the browser to HTTPS).
enum class WebMode { kHttp, kBoth, kHttps };
enum class BleMode { kOff, kSetup, kAlways };   // when the node listens to a phone over Bluetooth
// Where the Bluetooth pairing PIN comes from: derived from the setup code on the label (the default, the same every time) or a random one made for each pairing and shown only on the node's own
// console and display (a PIN nobody can read off the label, at the price of needing to be at the node).
enum class BlePasskeyMode { kDerived, kRandomDisplay, kFixed };
// When the node listens on its USB serial line for an Improv Wi-Fi packet (ESP Web Tools): never, only while no Wi-Fi network is stored (the default), or always.
enum class ImprovMode { kOff, kSetup, kAlways };
// How the node reaches the network: over the Ethernet cable (only the s3-eth board has one) or as a Wi-Fi station.
enum class Uplink { kWifi, kEthernet };

// The address of the Ethernet port: DHCP, or a fixed address, mask, gateway and DNS.
struct IpSettings {
  bool dhcp = true;
  std::string address, netmask = "255.255.255.0", gateway, dns1, dns2;
};

struct AccessPoint {
  bool enabled = false;
  std::string ssid = "@PROJECT@";
  WifiSecurity security = WifiSecurity::kWpa2;
  std::string password;
  int channel = 0;  // 0: one of 1, 6 or 11 chosen from the node's MAC
  bool hidden = false;
  int max_clients = 8;
  int tx_power_dbm = 15;
  int bandwidth_mhz = 20;
  std::string country = "ES";  // two capital letters: sets which channels and how much power the radio may use
  // The Wi-Fi password of the set-up access point (the one a node without users opens). Empty, as it always was: the setup code of the label is the password. With six or more characters of its own
  // (8 to 63) the label's code no longer opens that Wi-Fi, and a node already installed keeps working: nothing changes until this is set.
  std::string setup_password;
};

struct Network { std::string ssid, password; bool enabled = true; };
constexpr std::size_t kMaxBackupNetworks = 3;

struct Station {
  bool enabled = false;
  std::string ssid, password;
  // Tried in order, after the network above, whenever the current one cannot be joined for a while (main/network.cpp); never while the
  // network above still works. The same Wi-Fi password rules apply to each.
  std::vector<Network> backup;
};

struct Broker { std::string uri, username, password; bool enabled = true; };
constexpr std::size_t kMaxBackupBrokers = 2;

// A saved backup network or broker that is switched off keeps its name and its secret but is never tried. How many are on, and the one at `position` among them (null past the last).
template <typename Entry>
std::size_t enabled_count(const std::vector<Entry>& list) {
  std::size_t count = 0;
  for (const Entry& entry : list) if (entry.enabled) ++count;
  return count;
}
template <typename Entry>
const Entry* enabled_at(const std::vector<Entry>& list, std::size_t position) {
  for (const Entry& entry : list) if (entry.enabled && position-- == 0) return &entry;
  return nullptr;
}

struct Mqtt {
  bool enabled = false;  // a node that was never configured has no broker yet
  std::string uri, username, password;
  // Off by default: plain MQTT, as always. On: mqtts:// with the broker's certificate checked against ca_pem ONLY (the installation's own authority, PEM, see mqtt_tls.hpp).
  bool tls = false;
  std::string ca_pem;
  int heartbeat_s = 10;  // the keep-alive of the connection is twice this
  // Tried in order, after the broker above, whenever it cannot be reached for a while (main/mqtt_link.cpp); never while it still works.
  std::vector<Broker> backup;
};

// What time the node believes it is: a time server on the Internet (or the browser's clock when that is off) and the zone the local time is
// shown in. The zone is a POSIX TZ rule, so summer time changes by itself ("CET-1CEST,M3.5.0,M10.5.0/3" is Spain); "UTC0" is no offset.
struct Clock {
  bool ntp_enabled = true;
  std::string ntp = "pool.ntp.org";
  std::string zone = "UTC0";
};

struct NodeSettings {
  std::string node_id;
  std::string node_name;
  Uplink uplink = board::kHasEthernet ? Uplink::kEthernet : Uplink::kWifi;   // the board's own way in until the panel says otherwise
  IpSettings ip;
  std::string hostname;  // empty: "armor-" + the node id
  AccessPoint ap;
  Station sta;
  Mqtt mqtt;
  Clock time;
  WebMode web = WebMode::kBoth;
  std::string admin_sources;   // the networks that may use the panel; empty = the private ranges of a house (see admin_sources.hpp)
  BlePasskeyMode ble_passkey = BlePasskeyMode::kDerived;   // "derived" (default), "random_display" or "fixed"
  std::string ble_passkey_pin;   // the six digits of the mode "fixed" (a secret like the passwords); empty or not six digits: the PIN derived from the setup code
  BleMode ble = BleMode::kSetup;   // "setup": only while the node has no user; "always"; "off": the Bluetooth stack is not even started
  std::string language = "en";
  // A periodic, unconditional restart (disconnect_before_restart() then esp_restart()), independent of any fault: 0 means never. One of
  // {0, 1, 2, 3, 4, 6, 12, 24, 48} hours (auto_restart_hours_is_valid()).
  int auto_restart_hours = 0;
  // Wrong passwords the whole node lets through in a minute, from all addresses and names together (auth::LoginThrottle). 30 is how the node has always behaved; 0 turns this limit off (the limit of
  // each address and each person stays); at most 120.
  int login_limit_per_minute = 30;
  // With a fixed address and no answer from the gateway for `gateway_rescue_after_s` seconds, open the rescue Wi-Fi network (the set-up one, with its password) so that the address can be corrected,
  // and close it when the gateway answers again (core/gateway_rescue.hpp). On: the other way back was the BOOT button, which erases everything.
  bool gateway_rescue = true;
  int gateway_rescue_after_s = gatewayrescue::kDefaultAfterS;
  // Keep the secrets this node stores (the passwords of its networks and users, tokens, keys, PINs) sealed in its flash (core/secret_seal.hpp). On for a node set up from now on; a node whose stored settings say off stays
  // off. It needs no eFuse and does not encrypt the flash, so it does not protect against someone who reads the whole chip; the panel says so.
  bool seal_secrets = true;
  // What an upload of a firmware image does about the board the image was built for (core/image_board.hpp). Both boards run the same project, so an image for the other one is
  // accepted by the project name alone; on the Ethernet board it would leave the node off the cable for good. On by default: an image that names another board is refused. The second one
  // also refuses an image that carries no mark at all (an old image); turn it off to go back to a version that predates the marks.
  bool ota_check_board = true;
  bool ota_require_board_mark = true;
  // A firmware uploaded by hand in the panel must come with the signature of its manifest (project, board, version and hash, made with the key of the releases) in the header X-Armor-Signature, and the
  // node checks it with fw_trust::manifest_signature_ok before it boots the image, as it does with an update from GitHub. On by default; a node whose stored settings say off stays off.
  bool ota_require_sig = true;
  // A firmware upload, a change or copy of the firmware slot, the download of the settings and a change that loosens a protection need HTTPS and the password again (sensitive_lock.hpp).
  bool sensitive_lock = true;
  // The orders of the server to the node itself (armor/control/...: restart, pause, standby...) are read only when the server signed them with the key of the node (core/command_sig.hpp,
  // control_authorized). On by default; it applies once the node has a key: without one there is nothing to check a signature with, and the orders are taken as the broker delivers them.
  bool control_require_sig = true;
  // No longer used, and kept so that stored settings and what reads them stay as they are: an image that is refused, or whose writing was cut, is now always made unable to start
  // (core/slot_trust.hpp).
  bool ota_invalidate_rejected = false;
  // Improv Wi-Fi over the USB cable: "setup" (only while the node has no Wi-Fi network stored), "always" or "off". See core/improv.hpp (should_listen).
  ImprovMode improv = ImprovMode::kSetup;
  // How long the node waits before it tries a lost Wi-Fi network or a lost broker again (core/backoff.hpp): the wait doubles from the first value to the ceiling, scattered by up to the percent given.
  // The defaults are the waits the firmware has always used (1 s growing to 30 s for the Wi-Fi, to 60 s for the broker, 20 % scatter).
  int retry_wifi_first_ms = 1000, retry_wifi_max_ms = 30000, retry_mqtt_first_ms = 1000, retry_mqtt_max_ms = 60000, retry_scatter_percent = 20;
  // The question to the server's store of firmware packages ("firmware_store": the switch, off by default, the address of the server and the node's token; see core/store_check.hpp).
  store_check::Setup firmware_store;
};

inline const char* to_text(WifiSecurity v) {
  switch (v) { case WifiSecurity::kOpen: return "open"; case WifiSecurity::kWpa2: return "wpa2"; case WifiSecurity::kWpa3: return "wpa3"; case WifiSecurity::kWpa2Wpa3: return "wpa2wpa3"; }
  return "wpa2";
}
inline const char* to_text(Uplink v) { return v == Uplink::kEthernet ? "ethernet" : "wifi"; }
inline const char* to_text(BlePasskeyMode v) { return v == BlePasskeyMode::kRandomDisplay ? "random_display" : v == BlePasskeyMode::kFixed ? "fixed" : "derived"; }
inline const char* to_text(BleMode v) { return v == BleMode::kAlways ? "always" : v == BleMode::kOff ? "off" : "setup"; }
inline const char* to_text(ImprovMode v) { return v == ImprovMode::kAlways ? "always" : v == ImprovMode::kOff ? "off" : "setup"; }
inline const char* to_text(WebMode v) { return v == WebMode::kHttps ? "https" : v == WebMode::kHttp ? "http" : "both"; }


inline int effective_channel(const AccessPoint& ap, unsigned mac_sum) {
  if (ap.channel >= 1 && ap.channel <= 13) return ap.channel;
  constexpr int kNonOverlapping[3] = {1, 6, 11};
  return kNonOverlapping[mac_sum % 3];
}


// A POSIX TZ rule: letters, digits, signs, commas, dots, colons, slashes and angle brackets, nothing else (it goes to setenv()).
inline bool time_zone_is_valid(std::string_view zone) {
  if (zone.empty() || zone.size() > 48) return false;
  for (const char c : zone) {
    const bool ok = (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '+' || c == '-' || c == ',' || c == '.' || c == ':' || c == '/' || c == '<' || c == '>';
    if (!ok) return false;
  }
  return true;
}

inline bool language_is_known(std::string_view code) {
  for (const char* known : {"en", "es", "de", "fr", "it", "ja", "zh", "pt"}) if (code == known) return true;
  return false;
}

inline bool auto_restart_hours_is_valid(int hours) {
  for (const int known : {0, 1, 2, 3, 4, 6, 12, 24, 48}) if (hours == known) return true;
  return false;
}

// The host of a broker address ("mqtt://host:1883/path" -> "host"), lower case: what a stored broker password is tied to.
inline std::string broker_host(const std::string& uri) {
  const std::size_t scheme = uri.find("://");
  std::string rest = scheme == std::string::npos ? uri : uri.substr(scheme + 3);
  const std::size_t end = rest.find_first_of(":/");
  if (end != std::string::npos) rest.resize(end);
  for (char& c : rest) if (c >= 'A' && c <= 'Z') c = static_cast<char>(c - 'A' + 'a');
  return rest;
}

inline bool broker_uri_is_valid(std::string_view uri) {
  std::string_view rest;
  if (uri.substr(0, 7) == "mqtt://") rest = uri.substr(7);
  else if (uri.substr(0, 8) == "mqtts://") rest = uri.substr(8);
  else return false;
  const std::size_t colon = rest.find(':');
  const std::string_view host = rest.substr(0, colon);
  if (!net::valid_host(host)) return false;
  if (colon == std::string_view::npos) return true;
  const std::string_view port = rest.substr(colon + 1);
  if (port.empty() || port.size() > 5) return false;
  unsigned value = 0;
  for (const char c : port) { if (c < '0' || c > '9') return false; value = value * 10 + static_cast<unsigned>(c - '0'); }
  return value >= 1 && value <= 65535;
}


// `mac_tail` is the last three bytes of the node's MAC as six lowercase hexadecimal digits: it makes the first identity unique.
inline void node_defaults(NodeSettings& n, std::string_view mac_tail) {
  n.node_id = "@kind@-" + std::string(mac_tail);
  n.node_name = n.node_id;
}

// ---- reading --------------------------------------------------------------------------------------------------------------------

// Applies the members of a document that every node has (node, uplink, ip, ap, sta, mqtt, web, ble, time, ui, system) on top of `s`; what the document omits stays as it was.
inline void node_read(const json::Value& document, NodeSettings& s, Problems& problems) {
  using namespace detail;
  if (const json::Value* node = document.get("node"); node != nullptr && node->is_object()) {
    read_text(*node, "id", s.node_id, kMaxNodeIdLength, "node.id", problems);
    read_text(*node, "name", s.node_name, 48, "node.name", problems);
    read_text(*node, "hostname", s.hostname, 32, "node.hostname", problems);
  }
  if (document.get("uplink") != nullptr && !read_choice<Uplink>(document, "uplink", {{"wifi", Uplink::kWifi}, {"ethernet", Uplink::kEthernet}}, s.uplink)) bad(problems, "uplink", "invalid");
  if (const json::Value* ip = document.get("ip"); ip != nullptr && ip->is_object()) {
    read_bool(*ip, "dhcp", s.ip.dhcp, "ip.dhcp", problems);
    read_text(*ip, "address", s.ip.address, 15, "ip.address", problems);
    read_text(*ip, "netmask", s.ip.netmask, 15, "ip.netmask", problems);
    read_text(*ip, "gateway", s.ip.gateway, 15, "ip.gateway", problems);
    read_text(*ip, "dns1", s.ip.dns1, 15, "ip.dns1", problems);
    read_text(*ip, "dns2", s.ip.dns2, 15, "ip.dns2", problems);
  }
  if (const json::Value* ap = document.get("ap"); ap != nullptr && ap->is_object()) {
    read_bool(*ap, "enabled", s.ap.enabled, "ap.enabled", problems);
    read_text(*ap, "ssid", s.ap.ssid, 32, "ap.ssid", problems);
    if (!read_choice<WifiSecurity>(*ap, "security", {{"open", WifiSecurity::kOpen}, {"wpa2", WifiSecurity::kWpa2}, {"wpa3", WifiSecurity::kWpa3}, {"wpa2wpa3", WifiSecurity::kWpa2Wpa3}}, s.ap.security)) bad(problems, "ap.security", "invalid");
    read_secret(*ap, "password", s.ap.password, "ap.password", problems);
    read_secret(*ap, "setup_password", s.ap.setup_password, "ap.setup_password", problems);
    read_int(*ap, "channel", s.ap.channel, 0, 13, "ap.channel", problems);
    read_bool(*ap, "hidden", s.ap.hidden, "ap.hidden", problems);
    read_int(*ap, "max_clients", s.ap.max_clients, 1, 10, "ap.max_clients", problems);
    read_int(*ap, "tx_power_dbm", s.ap.tx_power_dbm, 2, 20, "ap.tx_power_dbm", problems);
    {   // 20 or 40 MHz only: anything between would be run as 20 by the radio, so it is refused rather than accepted and ignored
      int bandwidth = s.ap.bandwidth_mhz;
      read_int(*ap, "bandwidth_mhz", bandwidth, 20, 40, "ap.bandwidth_mhz", problems);
      if (bandwidth == 20 || bandwidth == 40) s.ap.bandwidth_mhz = bandwidth;
      else if (bandwidth != s.ap.bandwidth_mhz) bad(problems, "ap.bandwidth_mhz", "range");
    }
    read_text(*ap, "country", s.ap.country, 2, "ap.country", problems);
  }
  if (const json::Value* sta = document.get("sta"); sta != nullptr && sta->is_object()) {
    read_bool(*sta, "enabled", s.sta.enabled, "sta.enabled", problems);
    read_text(*sta, "ssid", s.sta.ssid, 32, "sta.ssid", problems);
    read_secret(*sta, "password", s.sta.password, "sta.password", problems);
    if (const json::Value* backup = sta->get("backup"); backup != nullptr) {
      if (!backup->is_array()) bad(problems, "sta.backup", "invalid");
      // A "backup" the document sends replaces the stored list, never adds to it - a save after removing one in the panel must not
      // leave the one just removed behind (found for real: deleting backup brokers and saving brought them straight back).
      else {
        // The panel never holds a stored password (it only learns that there is one), so an entry that arrives without one is the same
        // network as before and keeps its password; one with a new name is a different network and starts without.
        const std::vector<Network> before = std::move(s.sta.backup);
        s.sta.backup.clear();
        // More than fit is never fatal: an older or hand-edited document with extra entries loses only the ones past the limit, not
        // the whole node (a broker and the rest of the settings have nothing to do with how many backup networks were once saved).
        for (std::size_t i = 0; i < backup->items.size() && i < kMaxBackupNetworks; ++i) {
          const json::Value& item = backup->items[i];
          const std::string base = "sta.backup." + std::to_string(i) + ".";
          Network network;
          if (!item.is_object()) { bad(problems, base + "ssid", "invalid"); continue; }
          read_text(item, "ssid", network.ssid, 32, base + "ssid", problems);
          for (const Network& old : before) if (old.ssid == network.ssid) { network.password = old.password; network.enabled = old.enabled; break; }
          read_secret(item, "password", network.password, base + "password", problems);
          read_bool(item, "enabled", network.enabled, base + "enabled", problems);
          s.sta.backup.push_back(network);
        }
      }
    }
  }
  if (const json::Value* mqtt = document.get("mqtt"); mqtt != nullptr && mqtt->is_object()) {
    read_bool(*mqtt, "enabled", s.mqtt.enabled, "mqtt.enabled", problems);
    const std::string stored_broker_host = broker_host(s.mqtt.uri);
    read_text(*mqtt, "uri", s.mqtt.uri, 160, "mqtt.uri", problems);
    read_text(*mqtt, "username", s.mqtt.username, 64, "mqtt.username", problems);
    // The stored password follows the broker it was made for: pointing the node at another host without typing a password does not send the old one there.
    if (broker_host(s.mqtt.uri) != stored_broker_host) s.mqtt.password.clear();
    read_secret(*mqtt, "password", s.mqtt.password, "mqtt.password", problems);
    read_int(*mqtt, "heartbeat_s", s.mqtt.heartbeat_s, 2, 300, "mqtt.heartbeat_s", problems);
    read_bool(*mqtt, "tls", s.mqtt.tls, "mqtt.tls", problems);
    if (mqtt->get("ca_pem") != nullptr) {
      read_text(*mqtt, "ca_pem", s.mqtt.ca_pem, mqtt_tls::kMaxCaPem, "mqtt.ca_pem", problems);
      s.mqtt.ca_pem = mqtt_tls::normalize(s.mqtt.ca_pem);
    }
    read_text(*mqtt, "ntp", s.time.ntp, 64, "mqtt.ntp", problems);   // where older documents kept it
    if (const json::Value* backup = mqtt->get("backup"); backup != nullptr) {
      if (!backup->is_array()) bad(problems, "mqtt.backup", "invalid");
      // A "backup" the document sends replaces the stored list, never adds to it (see sta.backup above - the same bug, found on the
      // broker page: removing backup brokers and saving brought them straight back).
      else {
        // Same as the backup networks: an entry that arrives without a password is the same account as before (same user, same host,
        // on the same slot or at the same address) and keeps it; one pointed at another host starts without.
        const std::vector<Broker> before = std::move(s.mqtt.backup);
        s.mqtt.backup.clear();
        // Same as sta.backup above: more entries than fit just lose the extras, not the rest of the node's settings.
        for (std::size_t i = 0; i < backup->items.size() && i < kMaxBackupBrokers; ++i) {
          const json::Value& item = backup->items[i];
          const std::string base = "mqtt.backup." + std::to_string(i) + ".";
          Broker broker;
          if (!item.is_object()) { bad(problems, base + "uri", "invalid"); continue; }
          read_text(item, "uri", broker.uri, 160, base + "uri", problems);
          read_text(item, "username", broker.username, 64, base + "username", problems);
          for (std::size_t k = 0; k < before.size(); ++k) {
            if (before[k].username == broker.username && broker_host(before[k].uri) == broker_host(broker.uri) && (k == i || before[k].uri == broker.uri)) { broker.password = before[k].password; broker.enabled = before[k].enabled; break; }
          }
          read_secret(item, "password", broker.password, base + "password", problems);
          read_bool(item, "enabled", broker.enabled, base + "enabled", problems);
          s.mqtt.backup.push_back(broker);
        }
      }
    }
  }
  if (const json::Value* web = document.get("web"); web != nullptr && web->is_object()) {
    if (!read_choice<WebMode>(*web, "mode", {{"http", WebMode::kHttp}, {"both", WebMode::kBoth}, {"https", WebMode::kHttps}}, s.web)) bad(problems, "web.mode", "invalid");
    if (web->get("admin_sources") != nullptr) {
      std::string sources = s.admin_sources;
      read_text(*web, "admin_sources", sources, adminsrc::kMaxText, "web.admin_sources", problems);
      if (!adminsrc::valid_list(sources)) bad(problems, "web.admin_sources", "invalid"); else s.admin_sources = sources;
    }
  }
  if (const json::Value* ble = document.get("ble"); ble != nullptr && ble->is_object()) {
    if (!read_choice<BleMode>(*ble, "mode", {{"off", BleMode::kOff}, {"setup", BleMode::kSetup}, {"always", BleMode::kAlways}}, s.ble)) bad(problems, "ble.mode", "invalid");
    if (!read_choice<BlePasskeyMode>(*ble, "passkey_mode", {{"derived", BlePasskeyMode::kDerived}, {"random_display", BlePasskeyMode::kRandomDisplay}, {"fixed", BlePasskeyMode::kFixed}}, s.ble_passkey)) bad(problems, "ble.passkey_mode", "invalid");
    read_secret(*ble, "passkey_pin", s.ble_passkey_pin, "ble.passkey_pin", problems);
  }
  if (const json::Value* time = document.get("time"); time != nullptr && time->is_object()) {
    read_bool(*time, "ntp_enabled", s.time.ntp_enabled, "time.ntp_enabled", problems);
    read_text(*time, "ntp", s.time.ntp, 64, "time.ntp", problems);
    read_text(*time, "zone", s.time.zone, 48, "time.zone", problems);
  }
  if (const json::Value* ui = document.get("ui"); ui != nullptr && ui->is_object()) read_text(*ui, "language", s.language, 4, "ui.language", problems);
  if (const json::Value* system = document.get("system"); system != nullptr && system->is_object()) {
    read_int(*system, "auto_restart_hours", s.auto_restart_hours, 0, 48, "system.auto_restart_hours", problems);
    read_int(*system, "login_limit_per_minute", s.login_limit_per_minute, 0, 120, "system.login_limit_per_minute", problems);
    read_bool(*system, "gateway_rescue", s.gateway_rescue, "system.gateway_rescue", problems);
    read_int(*system, "gateway_rescue_after_s", s.gateway_rescue_after_s, gatewayrescue::kMinAfterS, gatewayrescue::kMaxAfterS, "system.gateway_rescue_after_s", problems);
  }
  if (const json::Value* security = document.get("security"); security != nullptr && security->is_object()) {
    read_bool(*security, "seal_secrets", s.seal_secrets, "security.seal_secrets", problems);
    read_bool(*security, "ota_check_board", s.ota_check_board, "security.ota_check_board", problems);
    read_bool(*security, "ota_require_board_mark", s.ota_require_board_mark, "security.ota_require_board_mark", problems);
    read_bool(*security, "ota_require_sig", s.ota_require_sig, "security.ota_require_sig", problems);
    read_bool(*security, "sensitive_lock", s.sensitive_lock, "security.sensitive_lock", problems);
    read_bool(*security, "control_require_sig", s.control_require_sig, "security.control_require_sig", problems);
    read_bool(*security, "ota_invalidate_rejected", s.ota_invalidate_rejected, "security.ota_invalidate_rejected", problems);
  }
  if (const json::Value* improv = document.get("improv"); improv != nullptr && improv->is_object()) {
    if (!read_choice<ImprovMode>(*improv, "mode", {{"off", ImprovMode::kOff}, {"setup", ImprovMode::kSetup}, {"always", ImprovMode::kAlways}}, s.improv)) bad(problems, "improv.mode", "invalid");
  }
  if (const json::Value* retry = document.get("retry"); retry != nullptr && retry->is_object()) {
    read_int(*retry, "wifi_first_ms", s.retry_wifi_first_ms, 200, 60000, "retry.wifi_first_ms", problems);
    read_int(*retry, "wifi_max_ms", s.retry_wifi_max_ms, 200, 600000, "retry.wifi_max_ms", problems);
    read_int(*retry, "mqtt_first_ms", s.retry_mqtt_first_ms, 200, 60000, "retry.mqtt_first_ms", problems);
    read_int(*retry, "mqtt_max_ms", s.retry_mqtt_max_ms, 200, 600000, "retry.mqtt_max_ms", problems);
    read_int(*retry, "scatter_percent", s.retry_scatter_percent, 0, 90, "retry.scatter_percent", problems);
  }
  store_check::read_setup(document, s.firmware_store, [&](const std::string& path, const char* code) { bad(problems, path, code); });
}

// ---- checking -------------------------------------------------------------------------------------------------------------------

inline void node_validate(const NodeSettings& s, Problems& problems) {
  using detail::bad;
  if (!node_id_is_valid(s.node_id)) bad(problems, "node.id", "invalid");
  std::size_t name_characters = 0;
  if (s.node_name.empty()) bad(problems, "node.name", "required");
  else if (!net::valid_utf8(s.node_name, &name_characters) || name_characters > 48) bad(problems, "node.name", "invalid");
  if (!language_is_known(s.language)) bad(problems, "ui.language", "invalid");
  if (!auto_restart_hours_is_valid(s.auto_restart_hours)) bad(problems, "system.auto_restart_hours", "invalid");
  if (s.retry_wifi_max_ms < s.retry_wifi_first_ms) bad(problems, "retry.wifi_max_ms", "invalid");     // the ceiling is never below the first wait
  if (s.retry_mqtt_max_ms < s.retry_mqtt_first_ms) bad(problems, "retry.mqtt_max_ms", "invalid");
  if (!s.hostname.empty() && !net::valid_hostname(s.hostname)) bad(problems, "node.hostname", "invalid");

  // the way in: the Ethernet cable (only the s3-eth board has one), with DHCP or a fixed address, or Wi-Fi
  if (s.uplink == Uplink::kEthernet && !board::kHasEthernet) bad(problems, "uplink", "not_available");
  if (!s.ip.dhcp) {   // a fixed address is for whichever connection the node uses, the cable or the Wi-Fi station
    std::uint32_t address = 0, mask = 0, gateway = 0, dns = 0;
    const bool address_ok = net::parse_ipv4(s.ip.address, address), mask_ok = net::parse_ipv4(s.ip.netmask, mask) && net::valid_netmask(mask);
    if (!address_ok || !net::usable_host_address(address)) bad(problems, "ip.address", s.ip.address.empty() ? "required" : "invalid");
    if (!mask_ok) bad(problems, "ip.netmask", s.ip.netmask.empty() ? "required" : "invalid");
    if (address_ok && mask_ok && net::is_network_or_broadcast(address, mask)) bad(problems, "ip.address", "invalid");
    if (!net::parse_ipv4(s.ip.gateway, gateway) || !net::usable_host_address(gateway)) bad(problems, "ip.gateway", s.ip.gateway.empty() ? "required" : "invalid");
    else if (address_ok && mask_ok && !net::same_subnet(address, gateway, mask)) bad(problems, "ip.gateway", "outside_subnet");
    else if (address_ok && gateway == address) bad(problems, "ip.gateway", "conflict");
    if (!s.ip.dns1.empty() && !net::parse_ipv4(s.ip.dns1, dns)) bad(problems, "ip.dns1", "invalid");
    if (!s.ip.dns2.empty() && !net::parse_ipv4(s.ip.dns2, dns)) bad(problems, "ip.dns2", "invalid");
  }

  // Wi-Fi: a node on Wi-Fi has no other way in, so at least one of its two ways in must be on
  if (s.ap.enabled) {
    if (!net::valid_ssid(s.ap.ssid)) bad(problems, "ap.ssid", s.ap.ssid.empty() ? "required" : "invalid");
    if (s.ap.security != WifiSecurity::kOpen && !net::valid_wpa_passphrase(s.ap.password)) bad(problems, "ap.password", s.ap.password.empty() ? "required" : "invalid_key");
  }
  if (!s.ap.setup_password.empty() && !net::valid_wpa_passphrase(s.ap.setup_password)) bad(problems, "ap.setup_password", "invalid_key");
  {   // the fixed PIN of the Bluetooth pairing: six digits when it is given, and given when the mode asks for it
    const auto six_digits = [](const std::string& text) { return text.size() == 6 && std::all_of(text.begin(), text.end(), [](char c) { return c >= '0' && c <= '9'; }); };
    if (!s.ble_passkey_pin.empty() && !six_digits(s.ble_passkey_pin)) bad(problems, "ble.passkey_pin", "invalid");
    else if (s.ble_passkey == BlePasskeyMode::kFixed && s.ble_passkey_pin.empty()) bad(problems, "ble.passkey_pin", "required");
  }
  if (s.ap.country.size() != 2 || !(s.ap.country[0] >= 'A' && s.ap.country[0] <= 'Z' && s.ap.country[1] >= 'A' && s.ap.country[1] <= 'Z')) bad(problems, "ap.country", "invalid");
  if (s.sta.enabled) {
    if (!net::valid_ssid(s.sta.ssid)) bad(problems, "sta.ssid", s.sta.ssid.empty() ? "required" : "invalid");
    if (!s.sta.password.empty() && !net::valid_wpa_passphrase(s.sta.password)) bad(problems, "sta.password", "invalid_key");
    for (std::size_t i = 0; i < s.sta.backup.size(); ++i) {
      const std::string base = "sta.backup." + std::to_string(i) + ".";
      const Network& network = s.sta.backup[i];
      if (!network.enabled) continue;   // switched off: nothing is asked of it
      if (!net::valid_ssid(network.ssid)) bad(problems, base + "ssid", network.ssid.empty() ? "required" : "invalid");
      if (!network.password.empty() && !net::valid_wpa_passphrase(network.password)) bad(problems, base + "password", "invalid_key");
    }
  }
  if (s.uplink == Uplink::kWifi && !s.ap.enabled && !s.sta.enabled) bad(problems, "sta.enabled", "required");

  // clock
  if (s.time.ntp_enabled && !net::valid_host(s.time.ntp)) bad(problems, "time.ntp", "invalid");
  if (!time_zone_is_valid(s.time.zone)) bad(problems, "time.zone", "invalid");

  // broker
  mqtt_tls::validate(s.mqtt, problems);
  if (s.mqtt.enabled) {
    if (s.mqtt.uri.empty()) bad(problems, "mqtt.uri", "required");
    else if (!broker_uri_is_valid(s.mqtt.uri)) bad(problems, "mqtt.uri", "invalid");
    for (std::size_t i = 0; i < s.mqtt.backup.size(); ++i) {
      const std::string base = "mqtt.backup." + std::to_string(i) + ".";
      if (s.mqtt.backup[i].enabled && !broker_uri_is_valid(s.mqtt.backup[i].uri)) bad(problems, base + "uri", s.mqtt.backup[i].uri.empty() ? "required" : "invalid");
    }
  }
  store_check::check_setup(s.firmware_store, [&](const std::string& path, const char* code) { bad(problems, path, code); });
}

// ---- writing --------------------------------------------------------------------------------------------------------------------

// The first members of a document (the version, the identity, the way in, the access point, the Wi-Fi and the broker); `secrets`: true writes the passwords (for flash storage), false replaces
// them with "password_set" flags (for the panel). A node writes its own sections between this and node_write_tail().
inline void node_write_head(json::Writer& w, const NodeSettings& s, bool secrets) {
  w.field("v", kVersion);
  w.key("node").begin_object().field("id", s.node_id).field("name", s.node_name).field("hostname", s.hostname).end_object();
  w.field("uplink", to_text(s.uplink));
  w.key("ip").begin_object().field("dhcp", s.ip.dhcp).field("address", s.ip.address).field("netmask", s.ip.netmask).field("gateway", s.ip.gateway)
      .field("dns1", s.ip.dns1).field("dns2", s.ip.dns2).end_object();
  w.key("ap").begin_object().field("enabled", s.ap.enabled).field("ssid", s.ap.ssid).field("security", to_text(s.ap.security));
  if (secrets) w.field("password", s.ap.password); else w.field("password_set", !s.ap.password.empty());
  if (secrets) w.field("setup_password", s.ap.setup_password); else w.field("setup_password_set", !s.ap.setup_password.empty());
  w.field("channel", s.ap.channel).field("hidden", s.ap.hidden).field("max_clients", s.ap.max_clients).field("tx_power_dbm", s.ap.tx_power_dbm)
      .field("bandwidth_mhz", s.ap.bandwidth_mhz).field("country", s.ap.country).end_object();
  w.key("sta").begin_object().field("enabled", s.sta.enabled).field("ssid", s.sta.ssid);
  if (secrets) w.field("password", s.sta.password); else w.field("password_set", !s.sta.password.empty());
  w.key("backup").begin_array();
  for (const Network& network : s.sta.backup) {
    w.begin_object().field("ssid", network.ssid).field("enabled", network.enabled);
    if (secrets) w.field("password", network.password); else w.field("password_set", !network.password.empty());
    w.end_object();
  }
  w.end_array();
  w.end_object();
  w.key("mqtt").begin_object().field("enabled", s.mqtt.enabled).field("uri", s.mqtt.uri).field("username", s.mqtt.username);
  if (secrets) w.field("password", s.mqtt.password); else w.field("password_set", !s.mqtt.password.empty());
  w.field("heartbeat_s", s.mqtt.heartbeat_s).field("tls", s.mqtt.tls).field("ca_pem", s.mqtt.ca_pem);
  w.key("backup").begin_array();
  for (const Broker& broker : s.mqtt.backup) {
    w.begin_object().field("uri", broker.uri).field("username", broker.username).field("enabled", broker.enabled);
    if (secrets) w.field("password", broker.password); else w.field("password_set", !broker.password.empty());
    w.end_object();
  }
  w.end_array();
  w.end_object();
}

// The last members: the panel's mode, Bluetooth, the language, the clock and the periodic restart.
inline void node_write_tail(json::Writer& w, const NodeSettings& s, bool secrets = false) {
  w.key("web").begin_object().field("mode", to_text(s.web)).field("admin_sources", s.admin_sources).end_object();
  w.key("ble").begin_object().field("mode", to_text(s.ble)).field("passkey_mode", to_text(s.ble_passkey));
  if (secrets) w.field("passkey_pin", s.ble_passkey_pin); else w.field("passkey_pin_set", !s.ble_passkey_pin.empty());
  w.end_object();
  w.key("ui").begin_object().field("language", s.language).end_object();
  w.key("time").begin_object().field("ntp_enabled", s.time.ntp_enabled).field("ntp", s.time.ntp).field("zone", s.time.zone).end_object();
  w.key("system").begin_object().field("auto_restart_hours", s.auto_restart_hours).field("login_limit_per_minute", s.login_limit_per_minute).field("gateway_rescue", s.gateway_rescue).field("gateway_rescue_after_s", s.gateway_rescue_after_s).end_object();
  w.key("security").begin_object().field("seal_secrets", s.seal_secrets).field("ota_check_board", s.ota_check_board).field("ota_require_board_mark", s.ota_require_board_mark).field("ota_require_sig", s.ota_require_sig).field("sensitive_lock", s.sensitive_lock).field("control_require_sig", s.control_require_sig).field("ota_invalidate_rejected", s.ota_invalidate_rejected).end_object();
  w.key("improv").begin_object().field("mode", to_text(s.improv)).end_object();
  w.key("retry").begin_object().field("wifi_first_ms", s.retry_wifi_first_ms).field("wifi_max_ms", s.retry_wifi_max_ms).field("mqtt_first_ms", s.retry_mqtt_first_ms).field("mqtt_max_ms", s.retry_mqtt_max_ms).field("scatter_percent", s.retry_scatter_percent).end_object();
  store_check::write_setup(w, s.firmware_store, secrets);
}

}  // namespace armor::config
