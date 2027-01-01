// ageUpBarTechs [UnitType ...] [log]: a research of a tech with <Flag>AgeUpBar</Flag> fills the age-up bar at the
// top of the screen (uimain-AgeAdvFG, the bar of an age-up in progress), as an age-up does, wherever it is
// researched. Display only.
//
// Stock: the main UI's top bar update (the part at 0x465CEF..0x465FFE) runs the player's unit query (slot 2 of
// [player+80h]) for the Town Center proto (db+5E08h; for the wonder civs, a unit type), reads each one's queue with
// the queue builder FUN_0045ECFF (entries of 1Ch bytes: +0 the tech, +4 the player, +8 the action type, 0Ch for a
// research, +18h its progress 0..1) and takes the progress of a research whose tech has the flag AgeUpgrade (bit 4,
// 0x44D863). All paths then join at 0x465D67 with the fraction in [esp+14h], clamped to [0, 1], and the bar's
// foreground is cut to that share of its width.
//
// The key hooks that join. When stock found no age-up in progress (fraction 0), it runs the same query for the
// key's unit types (Building by default) and reads their queues the same way: the furthest research of a flagged tech
// of the player gives the fraction. An age-up in a Town Center keeps the bar. The flag is read through the shared flag
// reader hook (techflags.h); the techs are kept by ID.
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../techflags.h"

extern "C" void UhcAgeUpBarHook();

namespace {

constexpr std::uint32_t kDrawJoin = 0x00465D67;
constexpr std::uint32_t kGameGlobal = 0x00C66234;  // +13Ch world, +140h database
constexpr std::size_t kTypeNames = 0x190;           // database: unit type name table
constexpr std::int32_t kMaxTech = 1 << 20;
constexpr std::int32_t kResearchAction = 0x0C;
constexpr std::int32_t kQuerySlot = 2;   // the slot stock uses for the Town Centers, rebuilt on each refresh
constexpr std::int32_t kQueryState = 2;  // stock's value for the Town Centers (built units)
constexpr std::int32_t kMaxUnits = 2000;
constexpr int kMaxLogLines = 200;

struct QueueItem {
  std::int32_t techOrProto;  // +00h
  std::int32_t playerId;     // +04h
  std::int32_t actionType;   // +08h (0x0C research)
  std::int32_t actionId;     // +0Ch
  std::int32_t subIndex;     // +10h
  std::int32_t count;        // +14h
  float progress;            // +18h
};
static_assert(sizeof(QueueItem) == 0x1C, "QueueItem must be 0x1C bytes");

struct QueueArray {
  QueueItem* data;
  std::int32_t count;
  std::int32_t capacity;
};

using QuerySetPlayerFn = bool(__thiscall*)(char* query, std::int32_t slot, std::int32_t playerId, std::int32_t reset);
using QuerySetTypeFn = bool(__thiscall*)(char* query, std::int32_t slot, std::int32_t typeId);
using QuerySetStateFn = bool(__thiscall*)(char* query, std::int32_t slot, std::int32_t state);
using QueryRunFn = std::int32_t(__thiscall*)(char* query, std::int32_t slot);
using QueryUnitFn = std::int32_t(__thiscall*)(char* query, std::int32_t slot, std::int32_t index);
using QueueBuilderFn = std::int32_t(__thiscall*)(const char* actionMgr, QueueArray* arr);
using NameBucketFn = std::int32_t(__thiscall*)(const void* table, const char* name);
using NameFindFn = bool(__thiscall*)(const void* table, const char* name, std::int32_t bucket, std::int32_t* id);

const auto kQuerySetPlayer = reinterpret_cast<QuerySetPlayerFn>(0x00453618);
const auto kQuerySetType = reinterpret_cast<QuerySetTypeFn>(0x0045356D);
const auto kQuerySetState = reinterpret_cast<QuerySetStateFn>(0x004532B4);
const auto kQueryRun = reinterpret_cast<QueryRunFn>(0x00453484);
const auto kQueryUnit = reinterpret_cast<QueryUnitFn>(0x00453A36);
const auto kQueueBuilder = reinterpret_cast<QueueBuilderFn>(0x0045ECFF);
const auto kNameBucket = reinterpret_cast<NameBucketFn>(0x0058E685);
const auto kNameFind = reinterpret_cast<NameFindFn>(0x0040295B);

template <typename T>
T Field(const char* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(base + offset);
}

std::vector<bool> g_flagged;  // by tech ID; filled while the techtree loads
bool g_anyFlagged = false;
std::vector<std::string> g_typeNames;
std::vector<std::int32_t> g_typeIds;  // resolved for g_typesDb
const char* g_typesDb = nullptr;
QueueArray g_queue = {nullptr, 0, 0};  // reused; grown by the queue builder with the game's allocator
bool g_log = false;
int g_logLines = 0;
bool g_loggedFill = false;

bool ReadFlag(char* record, const char* name) {
  if (_stricmp(name, "AgeUpBar") != 0) {
    return false;
  }
  const char* def = *reinterpret_cast<const char* const*>(record);
  const std::int32_t tech = def == nullptr ? -1 : *reinterpret_cast<const std::int32_t*>(def);
  if (tech < 0 || tech >= kMaxTech) {
    return true;
  }
  if (static_cast<std::size_t>(tech) >= g_flagged.size()) {
    g_flagged.resize(static_cast<std::size_t>(tech) + 1, false);
  }
  g_flagged[static_cast<std::size_t>(tech)] = true;
  g_anyFlagged = true;
  if (g_log && g_logLines < kMaxLogLines) {
    ++g_logLines;
    uhc::Log(L"ageUpBarTechs: tech %d has the AgeUpBar flag", tech);
  }
  return true;
}

bool Flagged(std::int32_t tech) {
  return tech >= 0 && static_cast<std::size_t>(tech) < g_flagged.size() && g_flagged[static_cast<std::size_t>(tech)];
}

std::int32_t TypeId(const char* db, const char* name) {
  const char* table = db + kTypeNames;
  std::int32_t id = -1;
  if (!kNameFind(table, name, kNameBucket(table, name), &id)) {
    return -1;
  }
  return id;
}

void ResolveTypes(const char* db) {
  if (db == g_typesDb) {
    return;
  }
  g_typesDb = db;
  g_typeIds.clear();
  for (const std::string& name : g_typeNames) {
    const std::int32_t id = TypeId(db, name.c_str());
    if (id < 0) {
      uhc::Log(L"ageUpBarTechs: unit type or proto %hs is not in the data; skipped", name.c_str());
      continue;
    }
    g_typeIds.push_back(id);
    if (g_log) {
      uhc::Log(L"ageUpBarTechs: unit type %hs -> %d", name.c_str(), id);
    }
  }
}

char* UnitById(const char* world, std::int32_t id) {
  if (world == nullptr || id < 0 || (id & 0x3FFFF) >= Field<std::int32_t>(world, 0x10)) {
    return nullptr;
  }
  char* unit = Field<char* const*>(world, 0x0C)[id & 0x3FFFF];
  return unit != nullptr && Field<std::int32_t>(unit, 0x10) == id ? unit : nullptr;
}

}  // namespace

// From the hook at the join before the bar is drawn: `player` is the player the bar shows ([esp+1Ch]), `fraction`
// the stock share of the bar ([esp+14h]): 0 when no age-up is in progress.
extern "C" void __stdcall UhcAgeUpBarFraction(char* player, float* fraction) {
  if (!g_anyFlagged || player == nullptr || fraction == nullptr || *fraction > 0.0f) {
    return;
  }
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  if (game == nullptr) {
    return;
  }
  const char* world = Field<const char*>(game, 0x13C);
  const char* db = Field<const char*>(game, 0x140);
  char* query = Field<char*>(player, 0x80);
  if (world == nullptr || db == nullptr || query == nullptr) {
    return;
  }
  ResolveTypes(db);
  const std::int32_t playerId = Field<std::int32_t>(player, 0);
  float best = 0.0f;
  std::int32_t bestTech = -1;
  for (const std::int32_t typeId : g_typeIds) {
    kQuerySetPlayer(query, kQuerySlot, playerId, 1);
    kQuerySetType(query, kQuerySlot, typeId);
    kQuerySetState(query, kQuerySlot, kQueryState);
    std::int32_t count = kQueryRun(query, kQuerySlot);
    if (count > kMaxUnits) {
      count = kMaxUnits;
    }
    for (std::int32_t i = 0; i < count; ++i) {
      const char* unit = UnitById(world, kQueryUnit(query, kQuerySlot, i));
      const char* actions = unit == nullptr ? nullptr : Field<const char*>(unit, 0x58);
      if (actions == nullptr) {
        continue;
      }
      if (g_queue.capacity >= 0) {
        g_queue.count = 0;
      }
      const std::int32_t items = kQueueBuilder(actions, &g_queue);
      (void)items;
      for (std::int32_t k = 0; k < g_queue.count && g_queue.data != nullptr; ++k) {
        const QueueItem& item = g_queue.data[k];
        if (item.actionType == kResearchAction && item.playerId == playerId && Flagged(item.techOrProto) &&
            item.progress > best) {
          best = item.progress;
          bestTech = item.techOrProto;
        }
      }
    }
  }
  if (best <= 0.0f) {
    return;
  }
  *fraction = best > 1.0f ? 1.0f : best;
  if (g_log && !g_loggedFill) {
    g_loggedFill = true;
    uhc::Log(L"ageUpBarTechs: the bar shows tech %d of player %d at %.2f (logged once)", bestTech, playerId,
             static_cast<double>(best));
  }
}

namespace uhc {

Outcome ApplyAgeUpBarTechs(const Config& config) {
  const Config::Args* args = config.First("ageUpBarTechs");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  bool log = false;
  std::vector<std::string> types;
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      log = true;
    } else {
      types.push_back(arg);
    }
  }
  if (types.empty()) {
    types.emplace_back("Building");
  }
  if (!VerifyAll("ageUpBarTechs", {&sites::kAgeBarDraw, &sites::kAgeBarTcQuery, &sites::kAgeBarQueueCall})) {
    return Outcome::kFailed;
  }
  g_log = log;
  g_typeNames = types;
  if (!AddTechFlagHandler("ageUpBarTechs", &ReadFlag) ||
      !WriteJmp(kDrawJoin, reinterpret_cast<const void*>(&UhcAgeUpBarHook), 12)) {
    return Outcome::kFailed;
  }
  std::string list;
  for (const std::string& name : types) {
    list += (list.empty() ? "" : " ") + name;
  }
  Log(L"ageUpBarTechs: a research of a tech with the flag AgeUpBar in a unit of %hs fills the age-up bar%ls",
      list.c_str(), log ? L" (log)" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
