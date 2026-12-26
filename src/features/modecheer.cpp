// modeCheer: a unit that celebrates in a mode uses that mode's own animation, <Tactic>_cheer, when its model has one.
//
// Stock: the end of a battle tells the units left of the side that won it to stand idle with a celebration
// (FUN_00502B97: ten or more of them, and 75 or more points of <bounty> killed, 0x4E2D02 and 0x64AB57). The idle action
// (unit action 7, update 0x4893AF) then looks up the animation L"Cheer" by that fixed name (0x6AAD13) at every update
// while the celebration lasts. Idle, bored, walk and death come from the tactic; this one does not. So a cannon that
// celebrates while it is deployed shows the clip of the crew on the march, though its anim file has a Bombard_cheer.
//
// modeCheer: the lookup at 0x6AAD29 asks for "<the current tactic's name>_cheer" first. A model without it, and every
// unit with no such clip, gets the stock lookup. The clip is asked for again at each update and the unit cannot change
// its mode while it stands idle, so the answer stays the same while it plays.
#include <cstddef>
#include <cstdint>
#include <string>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;

using StringFromFn = void(__thiscall*)(void** string, const wchar_t* text);
using StringFreeFn = void(__thiscall*)(void** string);
using ResolveFn = std::int32_t(__thiscall*)(const char* unit, void* const* name);

const auto kStringFrom = reinterpret_cast<StringFromFn>(uhc::sites::kBStringFromWide.va);
const auto kStringFree = reinterpret_cast<StringFreeFn>(uhc::sites::kBStringFree.va);
const auto kResolve = reinterpret_cast<ResolveFn>(uhc::sites::kMoveStartResolveAnim.va);

template <typename T>
T Field(const void* base, std::size_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

// The name of the tactic the unit is in, or null.
const wchar_t* TacticName(const char* unit) {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  const char* database = game == nullptr ? nullptr : Field<const char*>(game, 0x140);
  const char* proto = unit == nullptr ? nullptr : Field<const char*>(unit, 0x5C);
  const char* actions = unit == nullptr ? nullptr : Field<const char*>(unit, 0x58);
  const char* tactics = proto == nullptr ? nullptr : Field<const char*>(proto, 0x44);
  if (database == nullptr || actions == nullptr || tactics == nullptr) {
    return nullptr;
  }
  const std::int32_t index = Field<std::int32_t>(actions, 0xA8);
  if (index < 0 || index >= Field<std::int32_t>(tactics, 0x14)) {
    return nullptr;
  }
  const char* tactic = Field<const char* const*>(tactics, 0x10)[index];
  const std::int32_t id = tactic == nullptr ? -1 : Field<std::int32_t>(tactic, 8);
  return id < 0 || id >= Field<std::int32_t>(database, 0x1FF4) ? nullptr
                                                               : Field<const wchar_t* const*>(database, 0x1FF0)[id];
}

// In place of the call at 0x6AAD29: int thiscall(unit, const BString* L"Cheer"), ret 4. -1: the model has no such clip.
std::int32_t __fastcall CheerOfMode(const char* unit, void*, void* const* stockName) {
  if (const wchar_t* tactic = TacticName(unit)) {
    void* name = nullptr;
    kStringFrom(&name, (std::wstring(tactic) + L"_cheer").c_str());
    const std::int32_t animation = kResolve(unit, &name);
    kStringFree(&name);
    if (animation >= 0) {
      static bool told = false;
      if (!told) {
        told = true;
        uhc::Log(L"hook reached: modeCheer (0x6AAD29), %ls_cheer", tactic);
      }
      return animation;
    }
  }
  return kResolve(unit, stockName);
}

}  // namespace

namespace uhc {

Outcome ApplyModeCheer(const Config& config) {
  if (config.All("modeCheer") == nullptr) {
    return Outcome::kNotConfigured;
  }
  if (!VerifyAll("modeCheer", {&sites::kCheerLookup, &sites::kBStringFromWide, &sites::kBStringFree,
                               &sites::kMoveStartResolveAnim}) ||
      !WriteCall(sites::kCheerLookup.va + 0x16, reinterpret_cast<const void*>(&CheerOfMode))) {
    return Outcome::kFailed;
  }
  return Outcome::kApplied;
}

}  // namespace uhc
