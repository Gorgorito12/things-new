// groupKeepsPace: a group of the listed units walks on after an order instead of forming up again first.
//
// Stock: after every order the group takes its formation again, turned to its new direction, so after a turn of 90
// degrees a line of units walks round itself to be a line again. The game hands the slots out so that every member walks
// about as far as the others (FUN_004FB634: the least spread of the distances, not the least distance), and they cross
// each other. While a member is more than about 2 m behind its slot (bit 7 of [[group+4]]), the group's pace is
// multiplied by 0.8333 (0x4FAAA5 in FUN_004FAA5D); a member whose slot lies behind it walks at 0.6 of that (0x6A9DAF in
// FUN_004FA03B) until the slot reaches it. A unit with a large radius has far slots and a slow one takes long to cover
// them, so a group that turns twice crawls all the way.
//
// groupKeepsPace: when every member of the group is listed, each takes the slot near it, the formation also may lie a
// quarter turn round (UhcGroupNearSlots), the group is not slowed, and a member that is ahead waits at 0.7 of its pace.
// When two members cross on their own ways, stock holds one for 0.5 s (FUN_009DF2FD); here for 0.1 s, and again while
// the way is not free. That matters most when the orders follow each other: with a turn every 3 s a camel stood still 9
// to 10 % of the time, now 2 to 3 %. A group with any other unit moves as stock. Measured in game (12 of each round
// three corners, until all walk in step again after a turn of 90 degrees): 3.2 to 3.3 s before for the gatling camels,
// 0.3 to 2.6 s now; MEZamburak 1.8 to 2.1 s before, 0.4 to 1.5 s now; Jamal, for comparison, 1.7 to 2.8 s or not before
// the next order.
// A group with a team in it that stands ahead of its unit (towTurn) goes in echelon, also beside other units: InEchelon.
// Hooks: hooks/grouppace_hooks.asm.
#include <cstdint>
#include <cstring>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#include "../evenpace.h"
#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../unittypes.h"
#include "towturn.h"

extern "C" {
void UhcGroupWaitPaceHook();
void UhcGroupAheadPaceHook();
void UhcGroupAssignHook();
void UhcGroupPlacedHook();
void UhcGroupHoldHook();
float g_groupAheadFactor = 0.7f;  // stock 0.6; read by the hook
float g_groupHold = 0.1f;         // stock 0.5 s; read by the hook
}

namespace {

constexpr std::int32_t kMaxSlots = 96;             // the engine's own limit in FUN_004FB634
constexpr std::uint32_t kSlotSize = 0x3C;          // +0 member, +4 kind of unit, +18h place
constexpr int kMaxPasses = 16;
constexpr float kInPlace = 0.25f;                  // square metres a member: nearer than this, nobody changes slots
constexpr float kSwapGain = 0.25f;                 // square metres two members must gain by changing slots
constexpr float kTurnedShare = 0.7f;               // the quarter turn must be this much better
constexpr float kLongTeam = 1.0f;                  // metres ahead of its unit: a team that reaches the row before it
constexpr float kEchelonAhead = 1.19f;             // 1.33 cos and 1.33 sin of atan(1/2): from 3.2 m between two to 4.26 m,
constexpr float kEchelonAside = 0.595f;            // of which 3.8 m are to the front and 1.9 m to the side
constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game; +13Ch world

std::vector<std::string> g_protos;
std::unordered_map<std::int32_t, bool> g_listed;  // proto ID -> in the list

template <typename T>
T Field(const void* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

void ResetForDataLoad(char*) { g_listed.clear(); }

bool Listed(const char* unit) {
  const char* proto = Field<const char*>(unit, 0x5C);
  if (proto == nullptr) {
    return false;
  }
  const auto [entry, added] = g_listed.try_emplace(Field<std::int32_t>(proto, 0x04), false);
  if (added) {
    const char* name = Field<const char*>(proto, 0x10);
    for (const std::string& listed : g_protos) {
      entry->second = entry->second || (name != nullptr && _stricmp(listed.c_str(), name) == 0);
    }
  }
  return entry->second;
}

bool AllListed(const std::int32_t* ids, std::int32_t count) {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  const char* world = game == nullptr ? nullptr : Field<const char*>(game, 0x13C);
  if (world == nullptr || ids == nullptr) {
    return false;
  }
  bool any = false;
  for (std::int32_t i = 0; i < count; ++i) {
    const std::int32_t id = ids[i];
    if (id < 0 || (id & 0x3FFFF) >= Field<std::int32_t>(world, 0x10)) {
      continue;
    }
    const char* unit = Field<const char* const*>(world, 0x0C)[id & 0x3FFFF];
    if (unit == nullptr || Field<std::int32_t>(unit, 0x10) != id) {
      continue;  // a dead member, not yet out of the list
    }
    if (!Listed(unit)) {
      return false;
    }
    any = true;
  }
  return any;
}

struct Place {
  float x, z;
};

// A group with teams in it goes in echelon: a piece with its team is 6.5 m long and the rows are 3.2 m apart, so the horse
// would walk through the piece in the row before it. The same square of places, turned by atan(1/2) and a third wider,
// has every piece 1.9 m to the side of the one before it, which leaves the horse its way between two of them. A quarter
// turn round it is the same places again, so a group that turns at a right angle has nothing to rearrange.
Place InEchelon(Place slot, Place centre) {
  const float x = slot.x - centre.x, z = slot.z - centre.z;
  return {centre.x + kEchelonAhead * x + kEchelonAside * z, centre.z + kEchelonAhead * z - kEchelonAside * x};
}

}  // namespace

// 1: every member of the group is listed.
extern "C" int __stdcall UhcGroupKeepsPace(const char* group) {
  return AllListed(Field<const std::int32_t*>(group, 0x98), Field<std::int32_t>(group, 0x9C)) ? 1 : 0;
}

// The slots of a listed group, once they were handed out or put in place (every update of a group that walks). Stock
// turns the formation with the group, so after a turn of 90 degrees a line of camels walks round itself to be a line
// again. Here the formation also may lie a quarter turn round, and the members change slots two by two, while that
// shortens their ways (the sum of the squares, so nobody is left with a long one): after such a turn they all just walk
// on. Nothing is kept from one update to the next: the members' own places decide, and they come nearer to the choice.
extern "C" void __stdcall UhcGroupNearSlots(char* group) {
  const bool listed = UhcGroupKeepsPace(group) != 0;
  char* plan = Field<char*>(group, 0xB4);
  char* placed = Field<char*>(group, 0xC0);
  const std::int32_t count = Field<std::int32_t>(group, 0xB8);
  if (plan == nullptr || placed == nullptr || count < 2 || count > kMaxSlots || count != Field<std::int32_t>(group, 0xC4)) {
    return;
  }
  const char* world = Field<const char*>(*reinterpret_cast<const char* const*>(kGameGlobal), 0x13C);
  Place at[kMaxSlots];         // the member that holds the slot at entry
  Place slots[2][kMaxSlots];   // as placed, and a quarter turn round the group's spot
  std::int32_t holds[2][kMaxSlots];
  const Place centre = {Field<float>(group, 0x14), Field<float>(group, 0x1C)};
  bool teams = false;
  for (std::int32_t i = 0; i < count; ++i) {
    const std::int32_t id = Field<std::int32_t>(placed, i * kSlotSize);
    const char* unit = id < 0 || (id & 0x3FFFF) >= Field<std::int32_t>(world, 0x10)
                           ? nullptr
                           : Field<const char* const*>(world, 0x0C)[id & 0x3FFFF];
    if (unit == nullptr || Field<std::int32_t>(unit, 0x10) != id || Field<std::int32_t>(plan, i * kSlotSize) != id) {
      return;  // not handed out yet: this runs again when they are
    }
    at[i] = {Field<float>(unit, 0x14), Field<float>(unit, 0x1C)};
    slots[0][i] = {Field<float>(placed, i * kSlotSize + 0x18), Field<float>(placed, i * kSlotSize + 0x20)};
    slots[1][i] = {centre.x + (slots[0][i].z - centre.z), centre.z - (slots[0][i].x - centre.x)};
    holds[0][i] = holds[1][i] = i;
    teams = teams || uhc::towturn::Reach(unit) > kLongTeam;
  }
  if (!listed && !teams) {
    return;
  }
  for (std::int32_t i = 0; teams && i < count; ++i) {
    slots[0][i] = InEchelon(slots[0][i], centre);
    slots[1][i] = InEchelon(slots[1][i], centre);
  }
  const auto way = [&](int turned, std::int32_t slot, std::int32_t member) {
    const float dx = slots[turned][slot].x - at[member].x;
    const float dz = slots[turned][slot].z - at[member].z;
    return dx * dx + dz * dz;
  };
  float sum[2] = {0.0f, 0.0f};
  const auto total = [&](int turned) {
    sum[turned] = 0.0f;
    for (std::int32_t i = 0; i < count; ++i) {
      sum[turned] += way(turned, i, holds[turned][i]);
    }
  };
  total(0);
  total(1);
  if (listed && (sum[0] < sum[1] ? sum[0] : sum[1]) > kInPlace * static_cast<float>(count)) {
    for (int turned = 0; turned < 2; ++turned) {
      std::int32_t* held = holds[turned];
      bool changed = true;
      for (int pass = 0; changed && pass < kMaxPasses; ++pass) {
        changed = false;
        for (std::int32_t i = 0; i < count; ++i) {
          for (std::int32_t j = i + 1; j < count; ++j) {
            if (way(turned, i, held[i]) + way(turned, j, held[j]) >
                    way(turned, i, held[j]) + way(turned, j, held[i]) + kSwapGain &&
                Field<std::int32_t>(plan, i * kSlotSize + 0x04) == Field<std::int32_t>(plan, j * kSlotSize + 0x04) &&
                Field<std::int32_t>(plan, i * kSlotSize + 0x30) == Field<std::int32_t>(plan, j * kSlotSize + 0x30)) {
              std::swap(held[i], held[j]);  // both slots are for the same kind of unit
              changed = true;
            }
          }
        }
      }
      total(turned);
    }
  }
  const int turned = listed && sum[1] < kTurnedShare * sum[0] ? 1 : 0;
  std::int32_t ids[kMaxSlots];
  for (std::int32_t i = 0; i < count; ++i) {
    ids[i] = Field<std::int32_t>(placed, holds[turned][i] * kSlotSize);
  }
  for (std::int32_t i = 0; i < count; ++i) {
    *reinterpret_cast<std::int32_t*>(plan + i * kSlotSize) = ids[i];
    *reinterpret_cast<std::int32_t*>(placed + i * kSlotSize) = ids[i];
    *reinterpret_cast<float*>(placed + i * kSlotSize + 0x18) = slots[turned][i].x;
    *reinterpret_cast<float*>(placed + i * kSlotSize + 0x20) = slots[turned][i].z;
  }
}

namespace uhc {

Outcome ApplyGroupKeepsPace(const Config& config) {
  const auto* entries = config.All("groupKeepsPace");
  if (entries == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const auto& line : *entries) {
    g_protos.insert(g_protos.end(), line.begin(), line.end());
  }
  if (g_protos.empty()) {
    Log(L"groupKeepsPace: expected <proto> [<proto> ...]");
    return Outcome::kFailed;
  }
  if (!VerifyAll("groupKeepsPace", {&sites::kGroupWaitPace, &sites::kGroupAheadPace, &sites::kGroupAssignSlots,
                                   &sites::kGroupPlaceSlots, &sites::kGroupHoldMember}) ||
      !OnDatabaseLoad(&ResetForDataLoad) || !AddEvenPace("groupKeepsPace", &Listed) ||
      !WriteJmp(0x004FAAA5, reinterpret_cast<const void*>(&UhcGroupWaitPaceHook), 0x10) ||
      !WriteJmp(0x006A9DAF, reinterpret_cast<const void*>(&UhcGroupAheadPaceHook), 6) ||
      !WriteCall(0x004FB50F, reinterpret_cast<const void*>(&UhcGroupAssignHook)) ||
      !WriteJmp(0x004FBBED, reinterpret_cast<const void*>(&UhcGroupPlacedHook), 5) ||
      !WriteJmp(0x009DF2FD, reinterpret_cast<const void*>(&UhcGroupHoldHook), 8)) {
    return Outcome::kFailed;
  }
  for (const std::string& proto : g_protos) {
    Log(L"groupKeepsPace: %hs", proto.c_str());
  }
  return Outcome::kApplied;
}

}  // namespace uhc
