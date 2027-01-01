// overlappingGroups [log]: a unit can be in several control groups at once (live switch of the options menu).
//
// The control groups are ten int lists of unit IDs of the local selection object, [selection+48h]: each player's own,
// on this PC only. Every reader (select, count, look at, the group buttons on screen, save and load) goes through one
// list, so nothing but the add keeps a unit to one group: 0x93197B takes the unit out of all ten lists (0x4716FC) and
// then appends it to its new one. Three calls are redirected:
// - 0x931A50, that take-out: with the switch on, it runs with the other nine lists set aside for its duration
//   ([selection+48h] points at an array of empty lists, but for the group's own). The stock code still sends the same
//   army commands to the simulation (the unit leaves the army of its last group and joins the new one's), so what
//   goes over the network is what the stock game sends, whether a player has the switch on or off;
// - 0x8EB846 and 0x8EB8E7, in the replacement of a unit by a new one of another type (FUN_008EB6F8): the stock code
//   asks the old unit's one group (that of its army) and adds the new unit to it. The first notes every list that has
//   the old unit, the second puts the new one in those too.
// The other take-outs stay stock: a dead or converted unit and "remove from any group" leave every group. A group
// made with the key's command starts empty (0x92FB76), as always. Nothing runs per frame: only when a unit is grouped
// or replaced. Switched off, the groups already made stay; a unit goes back to one group when it is next grouped.
#include <windows.h>

#include <cstdint>
#include <string>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../menuoptions.h"
#include "../patch.h"

extern "C" {
void UhcGroupAddTakeOutHook();
void UhcGroupReplaceFindHook();
void UhcGroupReplaceAddHook();
}

namespace {

constexpr int kGroups = 10;  // the stock loops count to 10; the hotkeys use 1..9
constexpr std::uint32_t kGroupLists = 0x48;  // [selection+48h]: kGroups pointers to IdList
constexpr int kMaxLogLines = 400;

struct IdList {
  std::int32_t* ids;
  std::int32_t count;
  std::int32_t room;
};

struct UnitHandle {  // what the selection's functions take
  std::uint32_t vtable;
  std::int32_t kind;  // 0: a unit
  std::int32_t id;
};

using TakeOutFn = void(__thiscall*)(char* selection, const UnitHandle* unit);
using GroupOfUnitFn = bool(__thiscall*)(char* selection, const UnitHandle* unit, std::int32_t* group, bool byArmy);
using AddToGroupFn = void(__thiscall*)(char* selection, const UnitHandle* unit, std::int32_t group);
using IdListAppendFn = std::int32_t(__thiscall*)(IdList* list, const std::int32_t* id);
const auto kTakeOut = reinterpret_cast<TakeOutFn>(0x004716FC);
const auto kGroupOfUnit = reinterpret_cast<GroupOfUnitFn>(0x0092FC1A);
const auto kAddToGroup = reinterpret_cast<AddToGroupFn>(0x0093197B);
const auto kIdListAppend = reinterpret_cast<IdListAppendFn>(0x00401F74);

// The player's switch in the options menu (menuOptions overlappingGroups). Always on when the key does not follow it.
bool g_enabled = true;
bool g_used = false;           // a unit was kept in another group since the game started
std::uint32_t g_replaced = 0;  // the groups (bits) of the unit being replaced
bool g_log = false;
int g_logLines = 0;

IdList**& Lists(char* selection) { return *reinterpret_cast<IdList***>(selection + kGroupLists); }

bool Has(const IdList* list, std::int32_t id) {
  for (std::int32_t i = 0; i < list->count; ++i) {
    if (list->ids[i] == id) {
      return true;
    }
  }
  return false;
}

// The groups (bits) that have the unit.
std::uint32_t GroupsOf(char* selection, std::int32_t id) {
  std::uint32_t groups = 0;
  for (int i = 0; i < kGroups; ++i) {
    if (Has(Lists(selection)[i], id)) {
      groups |= 1u << i;
    }
  }
  return groups;
}

std::string Names(std::uint32_t groups) {
  std::string names;
  for (int i = 0; i < kGroups; ++i) {
    if ((groups >> i & 1) != 0) {
      names += (names.empty() ? "" : ", ") + std::to_string(i);
    }
  }
  return names.empty() ? "none" : names;
}

bool Logs() { return g_log && g_logLines < kMaxLogLines && ++g_logLines != 0; }

// From the options menu's Apply, on the game's thread.
void OnMenuSwitch(bool on) {
  g_enabled = on;
  uhc::Log(L"overlappingGroups: %ls from the options menu", on ? L"on" : L"off");
}

}  // namespace

extern "C" {

// In place of the call 0x931A50: before the unit is added to `group`.
void __stdcall UhcGroupAddTakeOut(char* selection, const UnitHandle* unit, std::int32_t group) {
  if (!g_enabled || group < 0 || group >= kGroups) {
    kTakeOut(selection, unit);
    return;
  }
  IdList** const lists = Lists(selection);
  const std::uint32_t others = GroupsOf(selection, unit->id) & ~(1u << group);
  IdList empty{};
  IdList* aside[kGroups];
  for (int i = 0; i < kGroups; ++i) {
    aside[i] = i == group ? lists[i] : &empty;
  }
  Lists(selection) = aside;
  kTakeOut(selection, unit);
  Lists(selection) = lists;
  if (others != 0) {
    g_used = true;
    if (Logs()) {
      uhc::Log(L"overlappingGroups: unit %d added to group %d, still in %hs", unit->id, group, Names(others).c_str());
    }
  }
}

// In place of the call 0x8EB846: the group the new unit will get, before the old one leaves its groups.
bool __stdcall UhcGroupReplaceFind(char* selection, const UnitHandle* unit, std::int32_t* group, bool byArmy) {
  bool found = kGroupOfUnit(selection, unit, group, byArmy);
  g_replaced = GroupsOf(selection, unit->id);
  if (!found && g_used && g_replaced != 0) {
    // Its army's group was made again without it, and it stayed in this one.
    unsigned long first = 0;
    _BitScanForward(&first, g_replaced);
    *group = static_cast<std::int32_t>(first);
    found = true;
  }
  return found;
}

// In place of the call 0x8EB8E7: the new unit joins the old one's group, and the others that had it.
void __stdcall UhcGroupReplaceAdd(char* selection, const UnitHandle* unit, std::int32_t group) {
  kAddToGroup(selection, unit, group);
  const std::uint32_t others = g_replaced & ~(1u << (group & 31));
  g_replaced = 0;
  if (others == 0 || group < 0 || group >= kGroups || !Has(Lists(selection)[group], unit->id)) {
    return;  // in one group, or the stock add refused the new unit
  }
  for (int i = 0; i < kGroups; ++i) {
    if ((others >> i & 1) != 0 && !Has(Lists(selection)[i], unit->id)) {
      kIdListAppend(Lists(selection)[i], &unit->id);
    }
  }
  if (Logs()) {
    uhc::Log(L"overlappingGroups: replacement unit %d in group %d and in %hs", unit->id, group, Names(others).c_str());
  }
}
}

namespace uhc {

Outcome ApplyOverlappingGroups(const Config& config) {
  const Config::Args* args = config.First("overlappingGroups");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      g_log = true;
    } else {
      Log(L"overlappingGroups: unknown option %hs (expected [log]); not applied", arg.c_str());
      return Outcome::kFailed;
    }
  }
  if (!VerifyAll("overlappingGroups",
                 {&sites::kGroupAddHead, &sites::kGroupAddGroupArg, &sites::kGroupAddTakeOut, &sites::kGroupTakeOut,
                  &sites::kGroupTakeOutLists, &sites::kGroupOfUnit, &sites::kGroupReplaceFind,
                  &sites::kGroupReplaceAdd, &sites::kIdListAppend}) ||
      !WriteCall(sites::kGroupAddTakeOut.va + 3, reinterpret_cast<const void*>(&UhcGroupAddTakeOutHook)) ||
      !WriteCall(sites::kGroupReplaceFind.va + 0x19, reinterpret_cast<const void*>(&UhcGroupReplaceFindHook)) ||
      !WriteCall(sites::kGroupReplaceAdd.va + 0x17, reinterpret_cast<const void*>(&UhcGroupReplaceAddHook))) {
    return Outcome::kFailed;
  }
  const bool follows = FollowMenuSwitch("overlappingGroups", &OnMenuSwitch, &g_enabled);
  Log(L"overlappingGroups: a unit added to a control group stays in its other groups%ls%ls",
      !follows    ? L""
      : g_enabled ? L"; on in the options menu"
                  : L"; off in the options menu (one group per unit until it is on)",
      g_log ? L"; units kept in several groups logged" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
