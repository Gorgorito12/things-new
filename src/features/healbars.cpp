// healHitpointBars [log]: a unit shows its floating HP bar while a heal action heals it, as it does for a moment
// when it is hit.
//
// The stock "flash": the float [[unit+0B4h]+80h] holds the seconds the bar still shows without a selection. The bar
// code of the unit visual update draws the bar while it is above 0 (0x45160F, 0x452F29) and the unit's update counts
// it down (0x48C412). TakeDamage sets it to 2.0 (0x49B8E1, with the config flashHitpointBarsOnDamage); a build or a
// repair tick sets 1.0 through FUN_0049AEBF right after it adds its HP (0x9E03CC, 0x8EDCD1). A heal sets nothing.
//
// The heal tick FUN_009E0B53 is the one place where a heal action (tactics type Heal: healers and healing buildings
// alike, ordered or automatic) adds HP to its target. The hook sits right after that add and restarts the flash with
// the 2.0 of a hit. When the heals stop, at the healing limit too (the tick ends before the add), the bar goes 2 s
// later. Regeneration, the Regeneration dance, repairs and powers add their HP elsewhere and are not touched.
//
// Display only: the flash is read by nothing but the bar, and the game itself sets it from a local config.
#include <cstdint>
#include <set>
#include <string>
#include <string_view>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"

namespace {

constexpr float kFlashSeconds = 2.0f;  // what TakeDamage sets

using FlashBarFn = void(__thiscall*)(char* unit, float seconds);
const auto kFlashBar = reinterpret_cast<FlashBarFn>(0x0049AEBF);

bool g_log = false;
std::set<std::string, std::less<>> g_loggedProtos;

template <typename T>
T Field(const char* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(base + offset);
}

const char* ProtoName(const char* unit) {
  const char* proto = unit == nullptr ? nullptr : Field<const char*>(unit, 0x5C);
  const char* name = proto == nullptr ? nullptr : Field<const char*>(proto, 0x10);
  return name == nullptr ? "?" : name;
}

}  // namespace

extern "C" {
void UhcHealBarHook();

// From the heal tick, after it added this tick's HP: the target, the heal action (healer at +10h) and the amount.
void __stdcall UhcHealBar(char* target, const char* action, float amount) {
  if (!(amount > 0.0f)) {
    return;
  }
  kFlashBar(target, kFlashSeconds);
  if (g_log && g_loggedProtos.find(std::string_view(ProtoName(target))) == g_loggedProtos.end()) {
    g_loggedProtos.emplace(ProtoName(target));
    const char* healer = Field<const char*>(action, 0x10);
    uhc::Log(L"healHitpointBars: unit %d (%hs, HP %.1f) shows its bar, healed by unit %d (%hs); logged once per proto",
             Field<std::int32_t>(target, 0x10), ProtoName(target), static_cast<double>(Field<float>(target, 0x64)),
             healer == nullptr ? -1 : Field<std::int32_t>(healer, 0x10), ProtoName(healer));
  }
}
}

namespace uhc {

Outcome ApplyHealHitpointBars(const Config& config) {
  const Config::Args* args = config.First("healHitpointBars");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") != 0) {
      Log(L"healHitpointBars: %hs: expected [log]; feature not applied", arg.c_str());
      return Outcome::kFailed;
    }
    g_log = true;
  }
  if (!VerifyAll("healHitpointBars", {&sites::kHealTickTotal, &sites::kFlashHitpointBar})) {
    return Outcome::kFailed;
  }
  // fld [esp+10h] / fadd [esi+68h] at 0x9E0CEE (7 bytes)
  if (!WriteJmp(0x009E0CEE, reinterpret_cast<const void*>(&UhcHealBarHook), 7)) {
    return Outcome::kFailed;
  }
  Log(L"healHitpointBars: a unit shows its floating HP bar while a healer or a healing building heals it%ls (display "
      L"only)",
      g_log ? L", log" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
