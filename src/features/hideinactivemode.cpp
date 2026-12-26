// hideInactiveMode: a mode that is not active has no button, not even while a unit is in it.
//
// Stock: the command panel's row of modes (FUN_00996A04, battle.xml) leaves out a mode whose tactic has <active>0</active>,
// but not the one in use: that is shown with its tick whatever its tactic says (0x996C11). So a cannon with one mode and
// nothing to choose has a button that does nothing.
//
// hideInactiveMode Proto [Proto ...]: for the listed units the mode in use is left out too when its tactic is not active, and
// a unit with no active tactic has no row, title included. Display only. Hooks: hooks/hideinactivemode_hooks.asm.
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"

extern "C" {
void UhcHideInactiveModeHook();
void UhcHideModeRowHook();
}

namespace {

std::vector<std::string> g_protos;
using TacticFlagFn = bool(__thiscall*)(const char* tactic, int bit);
const auto kTacticFlag = reinterpret_cast<TacticFlagFn>(uhc::sites::kTacticFlag.va);
constexpr int kActive = 0;

bool Listed(const char* proto) {
  const char* name = proto == nullptr ? nullptr : *reinterpret_cast<const char* const*>(proto + 0x10);
  for (const std::string& p : g_protos) {
    if (name != nullptr && _stricmp(p.c_str(), name) == 0) {
      return true;
    }
  }
  return false;
}

}  // namespace

// 1: no button for the mode in use.
extern "C" int __stdcall UhcHidesModeInUse(const char* unit, const char* tactic) {
  return tactic != nullptr && Listed(*reinterpret_cast<const char* const*>(unit + 0x5C)) && !kTacticFlag(tactic, kActive);
}

// 1: none of the unit's tactics is active.
extern "C" int __stdcall UhcHidesModeRow(const char* unit) {
  const char* proto = *reinterpret_cast<const char* const*>(unit + 0x5C);
  const char* set = Listed(proto) ? *reinterpret_cast<const char* const*>(proto + 0x44) : nullptr;
  if (set == nullptr) {
    return 0;
  }
  const auto* tactics = *reinterpret_cast<const char* const* const*>(set + 0x10);
  const auto count = *reinterpret_cast<const std::int32_t*>(set + 0x14);
  for (std::int32_t i = 0; tactics != nullptr && i < count; ++i) {
    if (tactics[i] != nullptr && kTacticFlag(tactics[i], kActive)) {
      return 0;
    }
  }
  return 1;
}

namespace uhc {

Outcome ApplyHideInactiveMode(const Config& config) {
  const auto* entries = config.All("hideInactiveMode");
  if (entries == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const auto& line : *entries) {
    if (line.empty() || line.front().empty()) {
      Log(L"hideInactiveMode: expected <proto> [<proto> ...]");
      return Outcome::kFailed;
    }
    g_protos.insert(g_protos.end(), line.begin(), line.end());
  }
  if (!VerifyAll("hideInactiveMode", {&sites::kModeButtonActive, &sites::kModeRowUnit, &sites::kTacticFlag}) ||
      !WriteJmp(sites::kModeButtonActive.va, reinterpret_cast<const void*>(&UhcHideInactiveModeHook), 6) ||
      !WriteJmp(sites::kModeRowUnit.va, reinterpret_cast<const void*>(&UhcHideModeRowHook), 10)) {
    return Outcome::kFailed;
  }
  for (const std::string& proto : g_protos) {
    Log(L"hideInactiveMode: %hs", proto.c_str());
  }
  return Outcome::kApplied;
}

}  // namespace uhc
