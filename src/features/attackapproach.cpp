// attackOrderApproach [Type ...] [log]: artillery (units of AbstractArtillery, or of the abstract types given) with an
// attack order (a work order on an enemy unit) approaches to its own range as soon as the target is within its line of
// sight, as it does when it picks a target by itself, instead of marching in the order's group formation; and when the
// ordered target dies, an order of artillery alone ends where the units stand, so they pick new targets instead of
// driving on to the spot where it died. Every other unit, and every unit of a mixed order once the target died, keeps
// the stock order.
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
//   enemy its player sees within the member's line of sight (spread over the targets, kSpreadPenalty), through the work
//   order the plan itself uses (0x4EFCB2), with no order; a member that sees none moves on toward the dead target's
//   spot, the stock destination, and attacks the first enemy that comes into its line of sight (an attack-move done by
//   a watch, WatchTick, every kWatchStepMs). A unit whose approach gives up (a cannon hemmed in by its neighbours: its
//   approach drove it sideways, away from the target, then the attack ended) steps straight toward its target and
//   attacks again; if that fails too, it moves on toward the spot and attacks only what is in range.
// Everything read is simulation state (the plan, the units, the diplomacy, the protos' LOS, game time), so every machine
// makes the same choices. The watch list lives in the DLL, filled and read in the simulation's order; a saved game does
// not keep it (a loaded game's units simply finish what they were doing), and a new world clears it.
#include <windows.h>

#include <cmath>
#include <cstdint>
#include <cstring>
#include <deque>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../unittypes.h"
#include "../worldtick.h"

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
struct Vec3 {
  float x, y, z;
};
using DoMoveFn = bool(__thiscall*)(char* mgr, const Vec3* point, float tolerance, char a3, char a4, std::int32_t a5,
                                   char a6, char a7, std::int32_t a8, std::int32_t a9, float a10);
const auto kDoMove = reinterpret_cast<DoMoveFn>(0x0050E36A);


constexpr std::int32_t kWatchStepMs = 500;   // how often a watched unit is looked at
constexpr std::int32_t kWatchLifeMs = 40000;  // how long after the target's death a unit is watched
constexpr int kMaxTries = 8;                  // new attacks or moves for one watched unit
constexpr float kSpreadPenalty = 4.0f;        // metres added to a candidate per unit already sent to it
constexpr float kArrived = 4.0f;              // a unit this near the spot has arrived
constexpr std::int32_t kStepMs = 4000;        // the longest straight step

// A unit of an ended order, looked at every kWatchStepMs of game time until it fights, arrives, gets an order of its
// player, or kWatchLifeMs pass: when idle, it attacks the nearest enemy in its line of sight or moves on toward the
// dead target's spot; while it moves there, it attacks the first enemy that comes into its line of sight.
enum class Mode : std::int32_t {
  kFight,   // attacking `target` (its own approach); done when the target dies
  kStep,    // its approach to `target` gave up: a straight move toward it, then the attack again
  kMoveOn,  // nothing in sight: on toward the dead target's spot, the first enemy in sight on the way
};

struct Watch {
  std::int32_t id;
  std::int32_t action;
  Vec3 spot;
  std::int32_t until;
  std::int32_t next;
  std::int32_t tries;
  Mode mode;
  std::int32_t target;  // the unit it attacks (kFight, kStep)
  bool closeOnly;          // after its approach gave up: on toward the spot, attacking only what is in range
  std::int32_t stepUntil;  // the end of a straight step (kStep)
};
std::vector<Watch> g_watch;
const char* g_watchWorld = nullptr;
// The targets handed out in the current game millisecond, by every ended order and every watched unit: a new pick
// counts each as kSpreadPenalty metres farther, so units of several orders (one order per unit) spread too.
std::vector<std::int32_t> g_chosen;
std::int32_t g_chosenAt = -1;

std::vector<std::int32_t>& ChosenNow(std::int32_t now) {
  if (now != g_chosenAt) {
    g_chosen.clear();
    g_chosenAt = now;
  }
  return g_chosen;
}  // the world the watched units belong to (a new game or a load clears the list)

IdList g_found = {nullptr, 0, 0};  // FUN_004A1C55's output, reused

// The abstract types of the units the key acts on (default AbstractArtillery: the land cannons, mortars and rocket
// guns, 99 protos in one large mod); their IDs are set on each database load (RequestAbstractUnitType keeps a
// pointer: a deque never moves them).
std::deque<std::string> g_typeNames;
std::deque<std::int32_t> g_typeIds;
using IsAFn = bool(__thiscall*)(const char* proto, std::int32_t typeId);
const auto kIsA = reinterpret_cast<IsAFn>(0x0044D7FA);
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
  Log(L"attackOrderApproach: t=%d ms: player %d's %hs %d attacks on its own at %.1f m (line of sight %.1f, member "
      L"state %d)", now, PlayerId(unit), ProtoName(unit), id, static_cast<double>(distance), static_cast<double>(sight),
      static_cast<int>(state));
}

constexpr bool IsAttack(std::uint8_t type) { return type == 0x04 || type == 0x0A || type == 0x0F || type == 0x28; }

// The unit's current action, its type (0FFh for none), the unit it aims at (or nullptr) and its order ID.
struct Current {
  std::uint8_t type = 0xFF;
  const char* aimed = nullptr;
  std::int32_t order = -1;
};

Current CurrentOf(const char* world, const char* unit) {
  Current out;
  const char* manager = Field<const char*>(unit, 0x58);
  const char* action = manager == nullptr ? nullptr : Field<const char*>(manager, 0x24);
  if (action != nullptr) {
    out.type = Field<std::uint8_t>(action, 0x60);
    out.order = Field<std::int32_t>(action, 0x0C);
    out.aimed = UnitById(world, Field<std::int32_t>(action, 0x14));
  }
  return out;
}

// The nearest enemy the unit's player sees within the unit's line of sight that its current tactic has an attack for
// (0x489ECC, as the attack update and retargetInAction ask: not a revealer or another unit nothing can attack). A
// candidate already chosen by other units of the same order counts kSpreadPenalty metres farther for each (so a line of
// cannons spreads over the targets instead of queueing for one stand point), and `avoid` (the target of an attack the
// unit gave up) comes last.
const char* NearestEnemy(const char* world, const char* unit, std::int32_t avoid,
                         const std::vector<std::int32_t>* chosen) {
  // The unit's tactics: an enemy any of them has an attack for counts, so a limbered cannon (its Limber tactic has no
  // attack) still finds targets; the work order then switches it to the attack's tactic, as the plan's setter does.
  const char* tactics = Field<const char*>(Field<const char*>(unit, 0x5C), 0x44);
  const std::int32_t tacticCount = tactics == nullptr ? 0 : Field<std::int32_t>(tactics, 0x14);
  if (tacticCount <= 0 || CurrentTactic(unit) == nullptr) {
    return nullptr;
  }
  const std::int32_t player = PlayerId(unit);
  const float reach = kLineOfSight(unit);
  const auto attackable = [&](const char* other) {
    if (kAttackFor(CurrentTactic(unit), unit, other, 1, 1, 0, 0, reach) >= 0) {
      return true;
    }
    for (std::int32_t t = 0; t < tacticCount; ++t) {
      const char* tactic = Field<const char* const*>(tactics, 0x10)[t];
      if (tactic != nullptr && kAttackFor(tactic, unit, other, 1, 1, 0, 0, reach) >= 0) {
        return true;
      }
    }
    return false;
  };
  g_found.count = 0;
  kUnitsNear(world, reinterpret_cast<const float*>(unit + 0x14), reach, 1, &g_found);
  const char* best = nullptr;
  float bestScore = 0.0f;
  for (std::int32_t i = 0; g_found.data != nullptr && i < g_found.count; ++i) {
    const char* other = UnitById(world, g_found.data[i]);
    if (other == nullptr || other == unit || Field<const char*>(other, 0x5C) == nullptr || !Alive(other) ||
        !Enemies(unit, other) || !kIsSeeable(other, player) || !attackable(other)) {
      continue;
    }
    const float distance = Virtual<DistanceFn>(unit, 0xBC)(unit, other);
    if (distance > reach) {
      continue;
    }
    float score = distance;
    const std::int32_t otherId = Field<std::int32_t>(other, 0x10);
    if (chosen != nullptr) {
      for (const std::int32_t id : *chosen) {
        score += id == otherId ? kSpreadPenalty : 0.0f;
      }
    }
    if (otherId == avoid) {
      score += 1000.0f;
    }
    if (best == nullptr || score < bestScore || (score == bestScore && otherId < Field<std::int32_t>(best, 0x10))) {
      best = other;
      bestScore = score;
    }
  }
  return best;
}

// Starts the unit's attack on the target the way the plan makes a member attack (0x4EFCB2, the call of the plan's
// member setter at 0x944D3F), with no order (-1), as a unit that picks a target by itself. The leash anchor
// [mgr+7Ch..84h] goes to where the unit stands, as autoScout keeps it: with no order the leash (0x489B15) would
// otherwise walk the unit back to where its last order left it once its approach goes round a neighbour.
bool AttackNow(const char* world, const char* unit, std::int32_t action, const char* target, std::int32_t now,
               const wchar_t* why) {
  char* manager = Field<char*>(unit, 0x58);
  const float range = kWorkRange(Field<const char*>(Field<const char*>(unit, 0x5C), 0x44), action, target);
  std::memcpy(manager + 0x7C, unit + 0x14, 12);
  const bool started = kDoWork(manager, Field<std::int32_t>(target, 0x10), range, -1, 0);
  if (g_log && g_logLines < kMaxLogLines) {
    ++g_logLines;
    Log(L"attackOrderApproach: t=%d ms: %hs %d %ls: takes %hs %d at %.1f m (range %.1f)%ls", now, ProtoName(unit),
        Field<std::int32_t>(unit, 0x10), why, ProtoName(target), Field<std::int32_t>(target, 0x10),
        static_cast<double>(Virtual<DistanceFn>(unit, 0xBC)(unit, target)), static_cast<double>(range),
        started ? L"" : L": refused");
  }
  (void)world;
  return started;
}

// A move (doMove 0x50E36A with flag 17h, which the leash honours, as autoScout moves its scouts).
bool MoveTo(const char* unit, const Vec3& point, float tolerance, std::int32_t now, const wchar_t* why) {
  char* manager = Field<char*>(unit, 0x58);
  const bool ok = kDoMove(manager, &point, tolerance, 0, 1, -1, 0, 0, -1, -1, -1.0f);
  if (g_log && g_logLines < kMaxLogLines) {
    ++g_logLines;
    Log(L"attackOrderApproach: t=%d ms: %hs %d %ls: moves toward (%.1f, %.1f)%ls", now, ProtoName(unit),
        Field<std::int32_t>(unit, 0x10), why, static_cast<double>(point.x), static_cast<double>(point.z),
        ok ? L"" : L": refused");
  }
  return ok;
}

// The point a straight move toward the target must reach to be in range, with a metre to spare: along the line
// between the centres, by the distance (unit vtable +BCh) less the range.
Vec3 StepToward(const char* unit, const char* target, std::int32_t action) {
  const float* from = reinterpret_cast<const float*>(unit + 0x14);
  const float* to = reinterpret_cast<const float*>(target + 0x14);
  const float range = kWorkRange(Field<const char*>(Field<const char*>(unit, 0x5C), 0x44), action, target);
  const float gap = Virtual<DistanceFn>(unit, 0xBC)(unit, target) - range + 1.0f;
  const float dx = to[0] - from[0];
  const float dz = to[2] - from[2];
  const float length = std::sqrt(dx * dx + dz * dz);
  const float part = length > 0.01f && gap > 0.0f ? (gap < length ? gap / length : 1.0f) : 0.0f;
  return {from[0] + dx * part, from[1], from[2] + dz * part};
}

// On toward the dead target's spot, in the unit's current tactic. (Switching a cannon to Limber for the trip, as the
// stock order move does, was tried: limbered, it found no target on the way, and more cannons never fired.)
bool MoveOn(const char* unit, const Vec3& spot, std::int32_t now, const wchar_t* why) {
  return MoveTo(unit, spot, kArrived * 0.5f, now, why);
}

// A unit the key acts on: its proto is of one of the configured abstract types. Every other unit keeps the stock order.
bool Handled(const char* unit) {
  const char* proto = unit == nullptr ? nullptr : Field<const char*>(unit, 0x5C);
  if (proto == nullptr) {
    return false;
  }
  for (const std::int32_t id : g_typeIds) {
    if (id >= 0 && kIsA(proto, id)) {
      return true;
    }
  }
  return false;
}

bool Usable(const char* unit) {
  return unit != nullptr && Field<const char*>(unit, 0x58) != nullptr && Field<const char*>(unit, 0x5C) != nullptr &&
         Field<const char*>(Field<const char*>(unit, 0x5C), 0x44) != nullptr && Alive(unit);
}

// After the ordered target died, for one member: a unit already fighting another live unit is left alone; one that sees
// an enemy attacks the nearest (spread over the targets); one that sees none moves on toward the dead target's spot, the
// stock destination, attacking the first enemy that comes into its line of sight. Both are watched (WatchTick).
void AfterDeath(const char* world, std::int32_t id, std::int32_t action, const char* dead, std::int32_t now,
                std::vector<std::int32_t>& chosen) {
  const char* unit = UnitById(world, id);
  if (!Usable(unit) || action < 0) {
    return;
  }
  const Current current = CurrentOf(world, unit);
  if (IsAttack(current.type) && current.aimed != nullptr && current.aimed != dead && Alive(current.aimed)) {
    return;  // already fighting something else
  }
  const float* at = reinterpret_cast<const float*>(dead + 0x14);
  Watch watch = {id, action, {at[0], at[1], at[2]}, now + kWatchLifeMs, now + kWatchStepMs, 1, Mode::kFight, -1,
                 false, 0};
  if (const char* target = NearestEnemy(world, unit, -1, &chosen); target != nullptr) {
    chosen.push_back(Field<std::int32_t>(target, 0x10));
    AttackNow(world, unit, action, target, now, L"after the order's target died");
    watch.target = Field<std::int32_t>(target, 0x10);
  } else {
    // Moved on by the watch's first look, one update later: a move started here is cancelled when the ended plan's
    // group lets its members go later in the same update (measured: the move lasted 40 ms).
    watch.mode = Mode::kMoveOn;
    watch.next = now + 1;
  }
  if (world != g_watchWorld) {
    g_watch.clear();
    g_watchWorld = world;
  }
  g_watch.push_back(watch);
}

// One look at a watched unit; false when it needs no more watching.
bool Look(const char* world, Watch& watch, std::int32_t now) {
  const char* unit = UnitById(world, watch.id);
  if (!Usable(unit) || now > watch.until || now < watch.until - kWatchLifeMs || watch.tries > kMaxTries) {
    return false;
  }
  const Current current = CurrentOf(world, unit);
  if (current.order >= 0 && current.type != 0xFF) {
    return false;  // its player gave it an order
  }
  const bool attacking = IsAttack(current.type);
  const bool moving = current.type == 0x08;
  const bool idle = current.type == 0x07 || current.type == 0xFF;
  if (current.type == 0x2A) {
    return true;  // a tactic transition (a cannon limbering or unlimbering): looked at again once it is over
  }
  if (!attacking && !moving && !idle) {
    return false;  // doing something else
  }
  if (attacking) {
    return true;  // its own approach and attack: watched in case the approach gives up
  }
  const char* target = UnitById(world, watch.target);
  const bool targetAlive = target != nullptr && Alive(target);
  const auto rangeTo = [&](const char* other) {
    return kWorkRange(Field<const char*>(Field<const char*>(unit, 0x5C), 0x44), watch.action, other);
  };
  // The fallback after an approach that gave up: on toward the dead target's spot (the stock destination), attacking
  // only an enemy already in range, so that the unit does not take the same sideways stand point again.
  const auto fallBack = [&](const wchar_t* why) {
    ++watch.tries;
    watch.mode = Mode::kMoveOn;
    watch.closeOnly = true;
    MoveOn(unit, watch.spot, now, why);
    return true;
  };
  switch (watch.mode) {
    case Mode::kFight:
      if (!targetAlive) {
        return false;  // it fought, and its target is dead: it stays, as any unit after its kill
      }
      // The attack ended with the target alive (or the leash walks the unit back): its approach gave up, as a cannon
      // hemmed in by its neighbours does when the stand point its approach picks lies sideways (measured: it drove
      // 5 m sideways, away from the target, for 3.4 s, then the attack ended). First a straight step toward the
      // target, then the attack again; after a second give-up, the fallback.
      if (watch.closeOnly) {
        return fallBack(L"gave up again");
      }
      ++watch.tries;
      watch.mode = Mode::kStep;
      watch.stepUntil = now + kStepMs;
      MoveTo(unit, StepToward(unit, target, watch.action), 0.3f, now, L"gave up its approach");
      return true;
    case Mode::kStep:
      if (moving && now <= watch.stepUntil) {
        return true;
      }
      if (!targetAlive) {
        watch.mode = Mode::kMoveOn;
        return true;  // looked at again in kWatchStepMs, as a unit moving on
      }
      if (moving || Virtual<DistanceFn>(unit, 0xBC)(unit, target) > rangeTo(target) + 0.3f) {
        return fallBack(L"could not step into range");
      }
      ++watch.tries;
      watch.mode = Mode::kFight;
      watch.closeOnly = true;  // a second give-up goes to the fallback
      AttackNow(world, unit, watch.action, target, now, L"tries again");
      return true;
    case Mode::kMoveOn: {
      std::vector<std::int32_t>& chosen = ChosenNow(now);
      const char* enemy = NearestEnemy(world, unit, -1, &chosen);
      if (enemy != nullptr && watch.closeOnly &&
          Virtual<DistanceFn>(unit, 0xBC)(unit, enemy) > rangeTo(enemy) + 0.5f) {
        enemy = nullptr;  // not in range yet
      }
      if (enemy != nullptr) {
        ++watch.tries;
        watch.mode = Mode::kFight;
        watch.target = Field<std::int32_t>(enemy, 0x10);
        chosen.push_back(watch.target);
        AttackNow(world, unit, watch.action, enemy, now, moving ? L"meets an enemy on the way" : L"sees an enemy");
        return true;
      }
      if (moving) {
        return true;
      }
      const float* at = reinterpret_cast<const float*>(unit + 0x14);
      const float dx = at[0] - watch.spot.x;
      const float dz = at[2] - watch.spot.z;
      if (dx * dx + dz * dz <= kArrived * kArrived) {
        return false;  // arrived, nothing in sight: it stays, as a unit at the end of an attack-move
      }
      ++watch.tries;
      MoveOn(unit, watch.spot, now, L"sees no enemy");
      return true;
    }
  }
  return false;
}

// Every world update: the watched units whose time has come, every kWatchStepMs of game time each.
void WatchTick(char* world, std::int32_t) {
  if (g_watch.empty() || world == nullptr) {
    return;
  }
  if (world != g_watchWorld) {
    g_watch.clear();
    return;
  }
  const std::int32_t now = Field<std::int32_t>(world, 0x108);
  for (std::size_t i = 0; i < g_watch.size();) {
    Watch& watch = g_watch[i];
    if (now < watch.next) {
      ++i;
      continue;
    }
    watch.next = now + kWatchStepMs;
    if (Look(world, watch, now)) {
      ++i;
    } else {
      g_watch.erase(g_watch.begin() + static_cast<std::ptrdiff_t>(i));
    }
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
    // Only an order of artillery alone (every live member one the key acts on) is ended here. In a mixed order the
    // stock order goes on for everyone, the artillery too: taking a cannon out of the order's group was tried (the
    // plan's setter, then the member marked done), and the group took it back from its new attack within 0.1 s.
    for (std::int32_t i = 0; i < count; ++i) {
      const char* unit = UnitById(world, Field<std::int32_t>(entries + i * kEntrySize, 0));
      if (unit != nullptr && Alive(unit) && !Handled(unit)) {
        return false;
      }
    }
    std::vector<std::int32_t>& chosen = ChosenNow(now);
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
      AfterDeath(world, ids[i], actions[i], target, now, chosen);
    }
    return true;
  }
  // The setter starts at most four members an update with flag 1 (its counter [plan+6Ch], which the stock update zeroes
  // at its start, 0x943B90). This pass runs before that, so it zeroes the counter itself: without it, the members the
  // stock update had set in its previous call (a mixed order's infantry) used the four, and the cannons were refused on
  // every update.
  *reinterpret_cast<std::int32_t*>(plan + 0x6C) = 0;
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
        Field<std::int32_t>(entry, 0x04) < 0 || !Alive(unit) || !Handled(unit) || !Enemies(unit, target)) {
      continue;
    }
    const float distance = Virtual<DistanceFn>(unit, 0xBC)(unit, target);
    const float sight = kLineOfSight(unit);
    if (!(distance <= sight)) {
      continue;
    }
    Virtual<MemberStateFn>(plan, 0x3C)(plan, entry, kStateWorking, 1);
    entry = Field<char*>(plan, 0x0C) + i * kEntrySize;
    if (Field<std::uint8_t>(entry, 0x18) == kStateWorking) {
      LogSwitch(now, unit, id, distance, sight, state);
    }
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
      g_typeNames.push_back(arg);
    }
  }
  if (g_typeNames.empty()) {
    g_typeNames.push_back("AbstractArtillery");
  }
  std::wstring list;
  for (const std::string& name : g_typeNames) {
    g_typeIds.push_back(-1);
    if (!RequestAbstractUnitType(name.c_str(), &g_typeIds.back())) {
      return Outcome::kFailed;
    }
    wchar_t wide[128] = {};
    MultiByteToWideChar(CP_ACP, 0, name.c_str(), -1, wide, 127);
    list += (list.empty() ? L"" : L", ") + std::wstring(wide);
  }
  if (!VerifyAll("attackOrderApproach",
                 {&sites::kAttackPlanUpdateSlot, &sites::kAttackPlanUpdate, &sites::kAttackPlanTargetAt,
                  &sites::kAttackPlanDone, &sites::kUnitLineOfSight, &sites::kUnitAliveSlot,
                  &sites::kAttackPlanDoWork, &sites::kAttackPlanWorkRange, &sites::kAttackUnitsNear,
                  &sites::kAttackUnitSeeable, &sites::kAttackForTarget, &sites::kAutoScoutDoMove, &sites::kIsA}) ||
      !AddWorldTick(&WatchTick) ||
      !WriteDword(sites::kAttackPlanUpdateSlot.va,
                  static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&PlanUpdateWrapper)))) {
    return Outcome::kFailed;
  }
  Log(L"attackOrderApproach: units of %ls with an attack order attack on their own once the target is within their "
      L"line of sight; when the target of an order of theirs alone dies, they take the nearest enemy in their line of "
      L"sight, or move on toward its spot; other units keep the stock order%ls (multiplayer unverified)",
      list.c_str(), g_log ? L"; switches, ended orders and moves logged" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
