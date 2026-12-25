// hitchToMove: a cannon that cannot move in its deployed mode is hitched up by any order that sends it away.
//
// Stock: a unit of AbstractArtillery ordered to go more than 50 m takes its tactic named Limber first (FUN_004F9E05, the
// group's member loop, 0x6AA3AA); under that it goes in the tactic it is in, slowly. A cannon whose Bombard has a
// <speedmodifier> of 0 then stands still for ever, with the order still open: told to attack a House 30 to 48 m away
// (range 26) it neither went nor fired.
//
// hitchToMove: for the listed units, while their tactic has no speed, 2 m of way are enough. The order goes on when it is
// hitched, and the attack deploys it again, as in stock beyond 50 m. An order on a target in range does not come here.
// Orders are numbered as they are given. When the cannon was deployed by a later one than the group's, the player told it
// to deploy on its way: it stays, as in stock.
// Hook: hooks/hitchtomove_hooks.asm.
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <map>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../worldtick.h"

extern "C" {
void UhcHitchToMoveHook();
float g_hitchDistance = 2.0f;  // metres of way left; read by the hook
}

namespace {

constexpr std::uint8_t kChangesMode = 42;

std::vector<std::string> g_protos;
std::map<std::int32_t, std::int32_t> g_ordered;  // by unit: the order of its last change of mode

template <typename T>
T Field(const void* base, std::size_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

bool Listed(const char* unit) {
  const char* proto = unit == nullptr ? nullptr : Field<const char*>(unit, 0x5C);
  const char* name = proto == nullptr ? nullptr : Field<const char*>(proto, 0x10);
  for (const std::string& p : g_protos) {
    if (name != nullptr && _stricmp(p.c_str(), name) == 0) {
      return true;
    }
  }
  return false;
}

// A change of mode takes a second or more, so looking five times a second sees each one.
void Tick(char* world, std::int32_t) {
  static const char* previous = nullptr;
  static std::int32_t last = 0;
  const auto now = Field<std::int32_t>(world, 0x108);
  if (world != previous || now < last) {
    g_ordered.clear();
    previous = world;
  } else if (now - last < 200) {
    return;
  }
  last = now;
  const auto* units = Field<const char* const*>(world, 0x0C);
  const auto count = units == nullptr ? 0 : Field<std::int32_t>(world, 0x10);
  for (std::int32_t i = 0; i < count; ++i) {
    if (!Listed(units[i])) {
      continue;
    }
    const char* manager = Field<const char*>(units[i], 0x58);
    const char* action = manager == nullptr ? nullptr : Field<const char*>(manager, 0x24);
    if (action != nullptr && Field<std::uint8_t>(action, 0x60) == kChangesMode) {
      g_ordered[Field<std::int32_t>(units[i], 0x10)] = Field<std::int32_t>(action, 0x0C);
    }
  }
}

}  // namespace

// 1: a listed unit in a tactic with no speed, unless it was told to deploy after its group was told to go.
extern "C" int __stdcall UhcHitchesToMove(const char* unit, const char* group) {
  const char* proto = Field<const char*>(unit, 0x5C);
  const char* manager = Field<const char*>(unit, 0x58);
  const char* set = proto == nullptr ? nullptr : Field<const char*>(proto, 0x44);
  if (set == nullptr || manager == nullptr || !Listed(unit)) {
    return 0;
  }
  const std::int32_t now = Field<std::int32_t>(manager, 0xA8);
  if (now < 0 || now >= Field<std::int32_t>(set, 0x14)) {
    return 0;
  }
  const char* tactic = Field<const char* const*>(set, 0x10)[now];
  if (tactic == nullptr || Field<float>(tactic, 0x2C) > 0.0f) {
    return 0;
  }
  const auto change = g_ordered.find(Field<std::int32_t>(unit, 0x10));
  if (change != g_ordered.end() && change->second > Field<std::int32_t>(group, 0x60)) {
    return 0;
  }
  static int told = 0;
  if (told < 20) {
    ++told;
    uhc::Log(L"hitchToMove: unit %d is hitched up to go where it is sent", Field<std::int32_t>(unit, 0x10));
  }
  return 1;
}

namespace uhc {

Outcome ApplyHitchToMove(const Config& config) {
  const auto* entries = config.All("hitchToMove");
  if (entries == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const auto& line : *entries) {
    if (line.empty() || line.front().empty()) {
      Log(L"hitchToMove: expected <proto> [<proto> ...]");
      return Outcome::kFailed;
    }
    g_protos.insert(g_protos.end(), line.begin(), line.end());
  }
  if (!VerifyAll("hitchToMove", {&sites::kHitchToMoveLimit}) || !AddWorldTick(&Tick) ||
      !WriteJmp(sites::kHitchToMoveLimit.va, reinterpret_cast<const void*>(&UhcHitchToMoveHook), 6)) {
    return Outcome::kFailed;
  }
  for (const std::string& proto : g_protos) {
    Log(L"hitchToMove: %hs", proto.c_str());
  }
  return Outcome::kApplied;
}

}  // namespace uhc
