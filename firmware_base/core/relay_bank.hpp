// @PROJECT@ - the relay outputs of the base board: which ones exist, what each is told and at what level its pin must be, without any hardware.
// Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>. GPL-3.0-or-later.
//
// The node drives a pin; the driver, the relay and the load behind it are the installer's. Every relay is open (off) when the node starts, whatever it was before: a node that
// restarts never closes anything by itself. These are plain relays that someone with the panel open switches - they are not the source-transfer controller of interlock.hpp,
// and a load that must not lose its supply (a freezer) has no business behind one of them without the installer's own protection.
#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <string>

#include "base_board.hpp"
#include "io_config.hpp"
#include "json.hpp"

namespace armor::relays {

/// A caller that has no clock: the dead time of an interlock is not looked at.
inline constexpr std::uint64_t kNoClock = ~0ULL;

class Bank {
 public:
  explicit Bank(const config::IoSettings& settings) : settings_(settings.relays), dead_ms_(settings.interlock_dead_ms > 0 ? static_cast<std::uint64_t>(settings.interlock_dead_ms) : 0) {}

  bool enabled(std::size_t index) const { return index < settings_.size() && settings_[index].enabled; }
  bool is_on(std::size_t index) const { return enabled(index) && on_[index]; }

  // The relay that stops relay `index` from closing right now (an interlock between the two, in either direction, and that one is closed or was opened less than the dead time ago: a
  // contact takes a while to let go), or -1. Without a clock only a closed partner counts.
  int blocked_by(std::size_t index, std::uint64_t now_ms = kNoClock) const {
    if (!enabled(index)) return -1;
    for (std::size_t other = 0; other < settings_.size(); ++other) {
      if (other == index || !enabled(other)) continue;
      const bool settling = now_ms != kNoClock && opened_[other] && now_ms - opened_at_[other] < dead_ms_;
      if (!is_on(other) && !settling) continue;
      if ((!settings_[index].interlock.empty() && settings_[index].interlock == settings_[other].name) || (!settings_[other].interlock.empty() && settings_[other].interlock == settings_[index].name)) return static_cast<int>(other);
    }
    return -1;
  }

  // Tells relay `index` to close (on) or open (off). False when there is no such relay or it is not enabled, or when closing it would close two relays that are interlocked (`force` is for the
  // alarm's siren, which is never held back; opening is always allowed).
  bool set(std::size_t index, bool on, bool force = false, std::uint64_t now_ms = kNoClock) {
    if (!enabled(index)) return false;
    if (on && !force && !on_[index] && blocked_by(index, now_ms) >= 0) return false;
    if (on_[index] && !on && now_ms != kNoClock) { opened_[index] = true; opened_at_[index] = now_ms; }
    on_[index] = on;
    return true;
  }
  void open_all() { on_.fill(false); }

  // The relay with this name, or -1 (a disabled relay has no name for the broker).
  int find(const std::string& name) const {
    for (std::size_t i = 0; i < settings_.size(); ++i) if (settings_[i].enabled && settings_[i].name == name) return static_cast<int>(i);
    return -1;
  }
  const std::string& name(std::size_t index) const { return settings_[index < settings_.size() ? index : 0].name; }

  // The level the pin must have for the relay's state: a relay that closes on a low pin has it inverted. An open relay of a disabled slot is "off" too.
  bool pin_level(std::size_t index) const {
    if (index >= settings_.size()) return false;
    const bool closed = is_on(index);
    return settings_[index].active_low ? !closed : closed;
  }
  // The level the pin has before the node drives it and for a slot that is not used: the relay open.
  bool open_level(std::size_t index) const { return index < settings_.size() && settings_[index].active_low; }

  int pin(std::size_t index) const { return index < settings_.size() ? settings_[index].pin : -1; }

  std::string json() const {
    json::Writer w;
    w.begin_array();
    for (std::size_t i = 0; i < settings_.size(); ++i) {
      const config::RelaySetting& r = settings_[i];
      w.begin_object().field("relay", static_cast<int>(i + 1)).field("enabled", r.enabled).field("name", r.name).field("label", r.label).field("pin", r.pin).field("on", is_on(i)).end_object();
    }
    w.end_array();
    return w.str();
  }

 private:
  std::array<config::RelaySetting, board::kRelayCount> settings_;
  std::uint64_t dead_ms_;
  std::array<bool, board::kRelayCount> on_{};
  std::array<bool, board::kRelayCount> opened_{};
  std::array<std::uint64_t, board::kRelayCount> opened_at_{};
};

}  // namespace armor::relays
