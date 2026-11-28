// attackOrderApproach [log]: a unit given an attack order (a work order on an enemy unit) approaches to its own range as
// soon as the target is within its line of sight, as it does when it picks a target by itself, instead of marching in
// the order's group formation; and when the ordered target dies, the order ends where the units stand, so they pick new
// targets instead of driving on to the spot where it died.
//
// Stock (docs/engine-symbols.md, "Moving to attack"): a work order on a unit is run by an order plan (vtable 0xB86688)
// whose update FUN_00943ACD (slot 50h, the only pointer to it is 0xB866D8) walks its members (entries of 1Ch bytes at
// [plan+0Ch], count [plan+10h]: +0 unit ID, +4 the work's action, +18h the member's state). A new member (state 0FFh)
// whose distance to the target (unit vtable +BCh) is under its work range + 2.0 starts the work at once (state 0Bh, the
// plan's vtable +3Ch); the others join the group move (state 0, unit action type 9), and each update moves a member in
// state 0 to 0Bh only when it is under range + 2.0. The group move keeps them in formation (a line of cannons closes up
// sideways, turns back, and aims at the target's position, not at its range: measured in game, 4 to 15 of 10 to 20
// Falconets drove 21-34 m and first fired after 13-15 s, against 2-4 s for a unit that attacks by itself). When the
// target dies the plan does not end: the members walk on to where it stood (11-14 m inside their range) and only then
// look for targets; a limbered cannon that arrives there cannot fire and its leash walks it home.
//
// The key wraps the plan's update (the vtable slot): before the stock update runs,
// - with the target alive: each member in state 0 or 0FFh that is alive, has a work action ([entry+4] >= 0), is an enemy
//   of the target (the diplomacy [player+1D4h+4*ID] = 2; Gaia targets are left alone) and is at most its line of sight
//   (0x4A1B04, the reach the automatic target search uses, 0x4A1A0E) from the target is moved to state 0Bh through the
//   plan's own setter, as the stock update does at range + 2.0. The attack then approaches with its child move to the
//   exact range, as auto-attack does;
// - with the target dead (its unit still answers to the ID, not alive) and an enemy's: the plan is ended through the
//   stock completion path (0x9421EB, then the plan's setState(0Dh), as 0x943C25 does when the plan is done), and the
//   stock update is skipped for that call. Each member not already fighting another live unit then attacks the nearest
//   enemy its player sees within the member's line of sight, through the work order the plan itself uses (0x4EFCB2), with
//   no order; a member with none stays where it is.
// Everything read is simulation state (the plan, the units, the diplomacy, the protos' LOS), so every machine makes the
// same choices; nothing is kept between updates.
#include <windows.h>

#include <cstdint>
#include <cstring>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"

namespace uhc {

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game; +13Ch world
constexpr std::uint32_t kEntrySize = 0x1C;         // a plan member
constexpr std::uint8_t kStateMoving = 0x00;        // in the order's group move
constexpr std::uint8_t kStateWorking = 0x0B;       // doing the work (the attack)
constexpr std::uint8_t kStateNew = 0xFF;           // not placed yet
constexpr std::int32_t kStanceEnemy = 2;
constexpr std::int32_t kPlanDoneState = 0x0D;
constexpr unsigned kMaxLogLines = 400;
constexpr int kMaxMembers = 256;

using PlanUpdateFn = void(__thiscall*)(char* plan);
using TargetAtFn = std::int32_t(__thiscall*)(const char* plan, std::int32_t index);
using PlanDoneFn = void(__thiscall*)(char* plan);
using MemberStateFn = void(__thiscall*)(char* plan, char* entry, std::uint32_t state, std::uint32_t flag);
using PlanStateFn = void(__thiscall*)(char* plan, std::uint32_t state);
using AliveFn = bool(__thiscall*)(const char* unit);
using DistanceFn = float(__thiscall*)(const char* unit, const char* target);
using LosFn = float(__thiscall*)(const char* unit);

struct IdList {
  std::int32_t* data;
  std::int32_t count;
  std::int32_t capacity;
};
using UnitsNearFn = std::int32_t(__thiscall*)(const char* world, const float* point, float radius, char precise,
                                             IdList* out);
using SeeableFn = bool(__thiscall*)(const char* unit, std::int32_t player);
using WorkRangeFn = float(__thiscall*)(const char* actionSet, std::int32_t action, const char* target);
using DoWorkFn = bool(__thiscall*)(char* manager, std::int32_t target, float range, std::int32_t order,
                                   std::int32_t flag);

const auto kPlanUpdate = reinterpret_cast<PlanUpdateFn>(0x00943ACD);
const auto kUnitsNear = reinterpret_cast<UnitsNearFn>(0x004A1C55);
const auto kIsSeeable = reinterpret_cast<SeeableFn>(0x0048A9EF);
const auto kWorkRange = reinterpret_cast<WorkRangeFn>(0x004A8E30);
const auto kDoWork = reinterpret_cast<DoWorkFn>(0x004EFCB2);
using AttackForFn = std::int32_t(__thiscall*)(const char* tactic, const char* attacker, const char* target,
                                              std::int32_t a3, std::int32_t a4, std::int32_t a5, std::int32_t a6,
                                              float range);
const auto kAttackFor = reinterpret_cast<AttackForFn>(0x00489ECC);
const auto kTargetAt = reinterpret_cast<TargetAtFn>(0x004F8607);
const auto kPlanDone = reinterpret_cast<PlanDoneFn>(0x009421EB);
const auto kLineOfSight = reinterpret_cast<LosFn>(0x004A1B04);

IdList g_found = {nullptr, 0, 0};  // FUN_004A1C55's output, reused
bool g_log = false;
bool g_reached = false;
unsigned g_logLines = 0;

template <typename T>
T Field(const void* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

template <typename Fn>
Fn Virtual(const void* object, std::uint32_t slot) {
  return reinterpret_cast<Fn>(Field<const void* const*>(object, 0)[slot / 4]);
}

const char* World() {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  return game == nullptr ? nullptr : Field<const char*>(game, 0x13C);
}

const char* UnitById(const char* world, std::int32_t id) {
  if (world == nullptr || id < 0 || (id & 0x3FFFF) >= Field<std::int32_t>(world, 0x10)) {
    return nullptr;
  }
  const char* unit = Field<const char* const*>(world, 0x0C)[id & 0x3FFFF];
  return unit != nullptr && Field<std::int32_t>(unit, 0x10) == id ? unit : nullptr;
}

bool Alive(const char* unit) { return Virtual<AliveFn>(unit, 0xA4)(unit); }

std::int32_t PlayerId(const char* unit) {
  const char* player = Field<const char*>(unit, 0x44);
  return player == nullptr ? -1 : Field<std::int32_t>(player, 0);
}

// The unit's player is at war with the target's (not Gaia, not an ally).
bool Enemies(const char* unit, const char* target) {
  const char* player = Field<const char*>(unit, 0x44);
  const std::int32_t other = PlayerId(target);
  if (player == nullptr || other <= 0 || other >= 16 || other == Field<std::int32_t>(player, 0)) {
    return false;
  }
  return Field<std::int32_t>(player, 0x1D4 + 4 * other) == kStanceEnemy;
}

// The unit's current tactic ([[proto+44h]+10h] indexed by [[unit+58h]+0A8h], as the attack update reads it).
const char* CurrentTactic(const char* unit) {
  const char* manager = Field<const char*>(unit, 0x58);
  const char* proto = Field<const char*>(unit, 0x5C);
  const char* tactics = proto == nullptr ? nullptr : Field<const char*>(proto, 0x44);
  if (manager == nullptr || tactics == nullptr) {
    return nullptr;
  }
  const std::int32_t index = Field<std::int32_t>(manager, 0xA8);
  if (index < 0 || index >= Field<std::int32_t>(tactics, 0x14)) {
    return nullptr;
  }
  return Field<const char* const*>(tactics, 0x10)[index];
}

const char* ProtoName(const char* unit) {
  const char* proto = Field<const char*>(unit, 0x5C);
  const char* name = proto == nullptr ? nullptr : Field<const char*>(proto, 0x10);
  return name == nullptr ? "?" : name;
}

void LogSwitch(std::int32_t now, const char* unit, std::int32_t id, float distance, float sight, std::uint8_t state) {
  if (!g_log || g_logLines > kMaxLogLines) {
    return;
  }
  if (++g_logLines > kMaxLogLines) {
    Log(L"attackOrderApproach: %u lines logged; the next ones are not", kMaxLogLines);
    return;
  }
  Log(L"attackOrderApproach: t=%d ms: %hs %d attacks on its own at %.1f m (line of sight %.1f, member state %d)", now,
      ProtoName(unit), id, static_cast<double>(distance), static_cast<double>(sight), static_cast<int>(state));
}

// After the ordered target died: a member that is not attacking another live unit attacks the nearest enemy its
// player sees within the member's line of sight, the way the plan makes a member attack (0x4EFCB2, the call of the
// plan's member setter at 0x944D3F), with no order (-1), as a unit that picks a target by itself. Without one, it stays
// where it is. (An attack started on a unit beyond the line of sight ends at once: measured in game.)
void PickNewTarget(const char* world, std::int32_t id, std::int32_t action, std::int32_t deadId, std::int32_t now) {
  const char* unit = UnitById(world, id);
  char* manager = unit == nullptr ? nullptr : Field<char*>(unit, 0x58);
  const char* proto = unit == nullptr ? nullptr : Field<const char*>(unit, 0x5C);
  if (manager == nullptr || proto == nullptr || Field<const char*>(proto, 0x44) == nullptr || action < 0 ||
      !Alive(unit)) {
    return;
  }
  const char* current = Field<const char*>(manager, 0x24);
  if (current != nullptr) {
    const std::uint8_t type = Field<std::uint8_t>(current, 0x60);
    const std::int32_t aim = Field<std::int32_t>(current, 0x14);
    const char* aimed = UnitById(world, aim);
    if ((type == 0x04 || type == 0x0A || type == 0x0F || type == 0x28) && aim != deadId && aimed != nullptr &&
        Alive(aimed)) {
      return;  // already fighting something else
    }
  }
  const char* tactic = CurrentTactic(unit);
  if (tactic == nullptr) {
    return;
  }
  const std::int32_t player = PlayerId(unit);
  const float reach = kLineOfSight(unit);
  g_found.count = 0;
  kUnitsNear(world, reinterpret_cast<const float*>(unit + 0x14), reach, 1, &g_found);
  const char* best = nullptr;
  float bestDistance = 0.0f;
  for (std::int32_t i = 0; g_found.data != nullptr && i < g_found.count; ++i) {
    const char* other = UnitById(world, g_found.data[i]);
    if (other == nullptr || other == unit || Field<const char*>(other, 0x5C) == nullptr || !Alive(other) ||
        !Enemies(unit, other) || !kIsSeeable(other, player)) {
      continue;
    }
    // One the unit's tactic has an attack for (0x489ECC, as the attack update and retargetInAction ask): not a
    // revealer or another unit nothing can attack.
    if (kAttackFor(tactic, unit, other, 1, 1, 0, 0, reach) < 0) {
      continue;
    }
    const float distance = Virtual<DistanceFn>(unit, 0xBC)(unit, other);
    if (distance > reach) {
      continue;
    }
    if (best == nullptr || distance < bestDistance ||
        (distance == bestDistance && Field<std::int32_t>(other, 0x10) < Field<std::int32_t>(best, 0x10))) {
      best = other;
      bestDistance = distance;
    }
  }
  if (best == nullptr) {
    return;
  }
  const float range = kWorkRange(Field<const char*>(proto, 0x44), action, best);
  // The leash anchor [mgr+7Ch..84h] goes to where the unit stands, as autoScout keeps it: with no order the leash
  // (0x489B15) would otherwise walk the unit back to where its last order left it once its approach goes round a
  // neighbour (measured: two cannons walked back without firing).
  std::memcpy(manager + 0x7C, unit + 0x14, 12);
  const bool started = kDoWork(manager, Field<std::int32_t>(best, 0x10), range, -1, 0);
  if (g_log && g_logLines < kMaxLogLines) {
    ++g_logLines;
    Log(L"attackOrderApproach: t=%d ms: %hs %d takes %hs %d at %.1f m (range %.1f)%ls", now, ProtoName(unit), id,
        ProtoName(best), Field<std::int32_t>(best, 0x10), static_cast<double>(bestDistance),
        static_cast<double>(range), started ? L"" : L": refused");
  }
}

// True when the stock update must not run (the plan was ended here).
bool BeforeUpdate(char* plan) {
  const std::int32_t count = Field<std::int32_t>(plan, 0x10);
  char* entries = Field<char*>(plan, 0x0C);
  if (count <= 0 || entries == nullptr || Field<std::uint32_t>(plan, 0x2C) == 0 ||
      (Field<const std::uint8_t*>(plan, 0x28)[0] & 1) == 0) {
    return false;
  }
  const std::int32_t targetId = kTargetAt(plan, 0);
  const char* world = World();
  const char* target = UnitById(world, targetId);
  if (target == nullptr) {
    return false;  // a point order, or a target already gone: stock
  }
  const std::int32_t now = Field<std::int32_t>(world, 0x108);
  if (!Alive(target)) {
    // Ended only for an attack: some member is the dead unit's enemy and is still in the order.
    bool attack = false;
    for (std::int32_t i = 0; i < count && !attack; ++i) {
      const char* entry = entries + i * kEntrySize;
      const std::uint8_t state = Field<std::uint8_t>(entry, 0x18);
      const char* unit = UnitById(world, Field<std::int32_t>(entry, 0));
      attack = (state == kStateMoving || state == kStateNew || state == kStateWorking) && unit != nullptr &&
               Enemies(unit, target);
    }
    if (!attack) {
      return false;
    }
    // The members, read before the plan ends (its entries may go with it).
    std::int32_t ids[kMaxMembers];
    std::int32_t actions[kMaxMembers];
    std::int32_t members = 0;
    for (std::int32_t i = 0; i < count && members < kMaxMembers; ++i) {
      const char* entry = entries + i * kEntrySize;
      ids[members] = Field<std::int32_t>(entry, 0);
      actions[members++] = Field<std::int32_t>(entry, 0x04);
    }
    if (g_log && g_logLines < kMaxLogLines) {
      ++g_logLines;
      Log(L"attackOrderApproach: t=%d ms: target %hs %d is dead; its order of %d member(s) ends", now,
          ProtoName(target), targetId, count);
    }
    kPlanDone(plan);
    Virtual<PlanStateFn>(plan, 0x38)(plan, kPlanDoneState);
    for (std::int32_t i = 0; i < members; ++i) {
      PickNewTarget(world, ids[i], actions[i], targetId, now);
    }
    return true;
  }
  for (std::int32_t i = 0; i < Field<std::int32_t>(plan, 0x10); ++i) {
    // Read again each time: the setter below is the plan's own and may change its members.
    char* entry = Field<char*>(plan, 0x0C) + i * kEntrySize;
    const std::uint8_t state = Field<std::uint8_t>(entry, 0x18);
    if (state != kStateMoving && state != kStateNew) {
      continue;
    }
    const std::int32_t id = Field<std::int32_t>(entry, 0);
    const char* unit = UnitById(world, id);
    if (unit == nullptr || Field<const char*>(unit, 0x58) == nullptr || Field<const char*>(unit, 0x5C) == nullptr ||
        Field<std::int32_t>(entry, 0x04) < 0 || !Alive(unit) || !Enemies(unit, target)) {
      continue;
    }
    const float distance = Virtual<DistanceFn>(unit, 0xBC)(unit, target);
    const float sight = kLineOfSight(unit);
    if (!(distance <= sight)) {
      continue;
    }
    LogSwitch(now, unit, id, distance, sight, state);
    Virtual<MemberStateFn>(plan, 0x3C)(plan, entry, kStateWorking, 1);
  }
  return false;
}

// The order plan's update, through its vtable slot: thiscall(plan), no arguments.
void __fastcall PlanUpdateWrapper(char* plan, void*) {
  if (!g_reached) {
    g_reached = true;
    Log(L"hook reached: attackOrderApproach (order plan update 0x943ACD)");
  }
  if (BeforeUpdate(plan)) {
    return;
  }
  kPlanUpdate(plan);
}

}  // namespace

Outcome ApplyAttackOrderApproach(const Config& config) {
  const Config::Args* args = config.First("attackOrderApproach");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      g_log = true;
    } else {
      Log(L"attackOrderApproach: unknown argument '%hs' (expected [log]); feature not applied", arg.c_str());
      return Outcome::kFailed;
    }
  }
  if (!VerifyAll("attackOrderApproach",
                 {&sites::kAttackPlanUpdateSlot, &sites::kAttackPlanUpdate, &sites::kAttackPlanTargetAt,
                  &sites::kAttackPlanDone, &sites::kUnitLineOfSight, &sites::kUnitAliveSlot,
                  &sites::kAttackPlanDoWork, &sites::kAttackPlanWorkRange, &sites::kAttackUnitsNear,
                  &sites::kAttackUnitSeeable, &sites::kAttackForTarget}) ||
      !WriteDword(sites::kAttackPlanUpdateSlot.va,
                  static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&PlanUpdateWrapper)))) {
    return Outcome::kFailed;
  }
  Log(L"attackOrderApproach: a unit with an attack order attacks on its own once the target is within its line of "
      L"sight; when the target dies the order ends and its units take the nearest enemy in their line of sight%ls "
      L"(multiplayer unverified)",
      g_log ? L"; switches and ended orders logged" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
