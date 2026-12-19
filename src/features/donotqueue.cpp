// doNotQueue: <DoNotQueue/> in a proto trains it outside the building's queue, as the other edition does: it
// advances from the moment it is queued, beside whatever the building is training or researching, and holds
// nothing up.
//
// A building's Train (0Dh) and Research (0Ch) actions sit in its action list [manager+14h] (+0 the count, +8 the
// pointers), in the order they were queued. Their updates (Train 0x9EA28B, Research 0x9E648B) ask 0x9CA1F0
// (thiscall(manager, action), ret 4) whether the action may advance. Stock: yes when the world byte
// [world+6910h] is clear; yes when the action's slot 58h says it is not queued (a Research of a tech with the flag
// DoNotQueue; Train's slot 58h is always true); otherwise only the first queued action of the list advances
// (with Research and Train kept apart for a trainer of the type at [0xD6F4A8] whose player passes 0x466BEC).
// The hook replaces that function with the same rules, plus two: a Train action of a tagged proto is not queued,
// and the search for the first queued action skips it, so the units behind it go on. The proto IDs are read once
// and are the same for every player. Nothing is stored: a saved game needs nothing more.
//
// Shipments: the home city holds a queue of the cards sent, {data, count, capacity} at [hc+288h]. Only the
// first entry advances, and the send 0x85A724 adds at the end with 0x857204 (the call at 0x85AD38). A card
// whose tech has the stock flag DoNotQueue moves before the first card without the flag. What was on its way
// keeps its progress, as the entry holds it.
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unordered_set>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../prototags.h"

namespace {

constexpr std::size_t kActionList = 0x14;
constexpr std::uint8_t kResearchAction = 0x0C;
constexpr std::uint8_t kTrainAction = 0x0D;
constexpr int kMaxLogLines = 200;
constexpr std::size_t kShipQueue = 0x288;
constexpr std::int32_t kTechDoNotQueue = 0x1A;  // the flag's bit
constexpr std::uintptr_t kGameGlobal = 0x00C66234;

// Each entry owns its cost list and nothing points into an entry, so entries move as plain bytes.
struct ShipEntry {
  std::int32_t card;
  std::int32_t tech;
  float points;
  float progress;
  char cost[8];
};
static_assert(sizeof(ShipEntry) == 0x18);

using IsQueuedFn = bool(__thiscall*)(char* action);
using IsAFn = bool(__thiscall*)(const char* proto, std::int32_t type);
using PlayerTestFn = bool(__thiscall*)(const char* object, std::int32_t unitId);
const auto kIsA = reinterpret_cast<IsAFn>(0x0044D7FA);
const auto kPlayerTest = reinterpret_cast<PlayerTestFn>(0x00466BEC);
constexpr std::uintptr_t kSplitType = 0x00D6F4A8;  // pointer to the type ID that keeps Research and Train apart
using ShipAddFn = std::int32_t(__thiscall*)(char* queue, const void* entry);
using PlayerTechFn = const char*(__thiscall*)(const char* player, std::int32_t tech);
using TechFlagFn = bool(__thiscall*)(const char* tech, std::int32_t bit);
const auto kShipAdd = reinterpret_cast<ShipAddFn>(0x00857204);
const auto kPlayerTech = reinterpret_cast<PlayerTechFn>(0x00511924);
const auto kTechFlag = reinterpret_cast<TechFlagFn>(0x0044D863);

std::unordered_set<std::int32_t> g_protos;  // filled while protos load, read-only after
bool g_log = false;
int g_logLines = 0;

bool __cdecl ReadDoNotQueue(void*, const char*, char* proto) {
  const std::int32_t id = *reinterpret_cast<const std::int32_t*>(proto + 8);
  g_protos.insert(id);
  if (g_log) {
    uhc::Log(L"doNotQueue: proto %d has the tag", id);
  }
  return true;
}

// The proto of a Train action, or -1: the first entry of [action+70h], 14h bytes each, +0 the proto ID.
std::int32_t TrainProto(const char* action) {
  if (static_cast<std::uint8_t>(action[0x60]) != kTrainAction ||
      *reinterpret_cast<const std::int32_t*>(action + 0x74) <= 0) {
    return -1;
  }
  return **reinterpret_cast<const std::int32_t* const*>(action + 0x70);
}

bool Tagged(const char* action) { return g_protos.count(TrainProto(action)) != 0; }

const char* World() {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  return game == nullptr ? nullptr : *reinterpret_cast<const char* const*>(game + 0x13C);
}

// Replaces 0x9CA1F0: may this Train or Research action of the manager's list advance now?
bool __fastcall MayAdvance(char* manager, void*, char* action) {
  static bool reached = false;
  if (!reached) {
    reached = true;
    uhc::Log(L"hook reached: doNotQueue queue test (0x9CA1F0)");
  }
  if (action == nullptr) {
    return false;
  }
  const char* world = World();
  if (world == nullptr || world[0x6910] == 0) {
    return true;
  }
  if (Tagged(action)) {
    static const char* logged = nullptr;  // one line per action, not per tick
    if (g_log && action != logged && g_logLines < kMaxLogLines) {
      logged = action;
      ++g_logLines;
      uhc::Log(L"doNotQueue: proto %d advances outside the queue (%d actions in the list)", TrainProto(action),
               *reinterpret_cast<const std::int32_t*>(manager + kActionList));
    }
    return true;
  }
  const auto isQueued = reinterpret_cast<IsQueuedFn>((*reinterpret_cast<void* const* const*>(action))[0x58 / 4]);
  if (!isQueued(action)) {
    return true;
  }
  // Which actions of the list this one waits behind: both kinds, or, for a trainer of the split type, its own kind.
  bool research = true;
  bool train = true;
  const auto type = static_cast<std::uint8_t>(action[0x60]);
  const char* trainer = *reinterpret_cast<const char* const*>(action + 0x10);
  if ((type == kResearchAction || type == kTrainAction) && trainer != nullptr &&
      kIsA(*reinterpret_cast<const char* const*>(trainer + 0x5C), **reinterpret_cast<const std::int32_t* const*>(kSplitType)) &&
      kPlayerTest(*reinterpret_cast<const char* const*>(world + 0xB0), *reinterpret_cast<const std::int32_t*>(trainer + 0x10))) {
    if (type == kResearchAction) {
      train = false;
    } else {
      research = false;
    }
  }
  const std::int32_t count = *reinterpret_cast<const std::int32_t*>(manager + kActionList);
  char* const* list = *reinterpret_cast<char* const* const*>(manager + kActionList + 8);
  for (std::int32_t i = 0; i < count; ++i) {
    char* other = list[i];
    if (other == nullptr || Tagged(other)) {
      continue;
    }
    const auto otherType = static_cast<std::uint8_t>(other[0x60]);
    const bool counts = (research && otherType == kResearchAction) || (train && otherType == kTrainAction);
    if (counts) {
      return other == action;
    }
  }
  return true;
}

template <typename T>
T Field(const char* base, std::size_t offset) {
  return *reinterpret_cast<const T*>(base + offset);
}

bool CardFirst(const char* hc, const ShipEntry& entry) {
  const char* tech = kPlayerTech(Field<const char*>(hc, 0x08), entry.tech);
  return tech != nullptr && kTechFlag(tech, kTechDoNotQueue);
}

// The home city screen's shipment models name their card by its place in the queue, on the local player's only.
void MoveVisuals(const char* hc, std::int32_t to, std::int32_t from) {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  const char* player = Field<const char*>(hc, 0x08);
  if (game == nullptr || player == nullptr || Field<std::int32_t>(game, 0x3C0) != Field<std::int32_t>(player, 0x00)) {
    return;
  }
  const char* scene = Field<const char*>(hc, 0xA4);
  if (scene == nullptr) {
    scene = hc;
  }
  char* const* models = Field<char* const*>(scene, 0x134);
  const std::int32_t count = Field<std::int32_t>(scene, 0x138);
  for (std::int32_t i = 0; i < count; ++i) {
    if (models[i] != nullptr) {
      auto* place = reinterpret_cast<std::int32_t*>(models[i] + 0x2C);
      if (*place >= to && *place < from) {
        ++*place;
      }
    }
  }
}

// Replaces the call of the add in the send. Its result is the place of the new entry, which the send gives to
// the shipment's models.
std::int32_t __fastcall AddCard(char* queue, void*, const void* entry) {
  const std::int32_t from = kShipAdd(queue, entry);
  if (from <= 0) {
    return from;
  }
  const char* hc = queue - kShipQueue;
  auto* list = *reinterpret_cast<ShipEntry**>(queue);
  if (!CardFirst(hc, list[from])) {
    return from;
  }
  std::int32_t to = 0;
  while (to < from && CardFirst(hc, list[to])) {
    ++to;
  }
  if (to >= from) {
    return from;
  }
  const ShipEntry moved = list[from];
  std::memmove(list + to + 1, list + to, static_cast<std::size_t>(from - to) * sizeof(ShipEntry));
  list[to] = moved;
  MoveVisuals(hc, to, from);
  if (g_log && g_logLines < kMaxLogLines) {
    ++g_logLines;
    uhc::Log(L"doNotQueue: card with tech %d goes from place %d to place %d of the shipments", moved.tech, from, to);
  }
  return to;
}

}  // namespace

namespace uhc {

Outcome ApplyDoNotQueue(const Config& config) {
  const Config::Args* args = config.First("doNotQueue");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") != 0) {
      Log(L"doNotQueue: unknown option %hs; feature not applied", arg.c_str());
      return Outcome::kFailed;
    }
    g_log = true;
  }
  if (!VerifyAll("doNotQueue", {&sites::kQueueMayAdvanceHead, &sites::kShipQueueAddCall}) ||
      !AddProtoTagHandler("DoNotQueue", &ReadDoNotQueue) ||
      !WriteJmp(sites::kQueueMayAdvanceHead.va, reinterpret_cast<const void*>(&MayAdvance), 5) ||
      !WriteCall(sites::kShipQueueAddCall.va, reinterpret_cast<const void*>(&AddCard))) {
    return Outcome::kFailed;
  }
  Log(L"doNotQueue: units with the proto tag DoNotQueue train outside the queue; cards with the tech flag DoNotQueue go first");
  return Outcome::kApplied;
}

}  // namespace uhc
