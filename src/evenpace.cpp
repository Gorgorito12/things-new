#include "evenpace.h"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <unordered_map>

#include "generated/sites.h"
#include "log.h"
#include "patch.h"

extern "C" void UhcEvenPaceHook();  // hooks/evenpace_hooks.asm

namespace {

constexpr std::size_t kMaxFilters = 8;
constexpr std::uintptr_t kGame = 0x00C66234;  // game; +13Ch world, whose +108h is the game's time in ms
constexpr float kEven = 0.12f;                // s: the speed's time constant
constexpr float kBand = 0.06f;                // of the way between walk and run: past a limit by this, to change
constexpr std::int32_t kHold = 250;           // ms a pace is kept
constexpr std::int32_t kGap = 300;            // ms without a call: a new walk

struct Pace {
  std::int32_t last = -1;      // game ms of the last call
  std::int32_t since = -1;     // game ms of the last change
  float speed = 0.0f;          // the speed, evened out
  int tier = 0;
  int stock = 0;               // for the log: the game's pick at the last step, its changes and ours in this stretch
  int stockChanges = 0, changes = 0, steps = 0;
  std::int32_t logged = -1;
};

uhc::PaceFilter g_filters[kMaxFilters] = {};
std::size_t g_count = 0;
bool g_installed = false;
std::unordered_map<std::int32_t, Pace> g_paces;  // unit ID -> its pace
std::int32_t g_latest = -1;

template <typename T>
T Field(const void* base, std::size_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

bool Served(const char* unit) {
  for (std::size_t i = 0; i < g_count; ++i) {
    if (g_filters[i](unit)) {
      return true;
    }
  }
  return false;
}

}  // namespace

// The speed of the step is replaced by the proto's own speed for the pace the unit keeps, so the game picks that one.
extern "C" void __stdcall UhcEvenPace(const char* unit, float* speed) {
  if (unit == nullptr || Field<const char*>(unit, 0x5C) == nullptr || !Served(unit)) {
    return;
  }
  const char* proto = Field<const char*>(unit, 0x5C);
  const float walk = Field<float>(proto, 0x80), run = Field<float>(proto, 0x84), way = run - walk;
  if (way < 0.2f) {
    return;
  }
  const char* game = *reinterpret_cast<const char* const*>(kGame);
  const std::int32_t now = Field<std::int32_t>(Field<const char*>(game, 0x13C), 0x108);
  if (now < g_latest) {  // another game
    g_paces.clear();
  }
  g_latest = now;
  Pace& p = g_paces[Field<std::int32_t>(unit, 0x10)];
  const float low = walk + 0.25f * way, high = walk + 0.75f * way, band = kBand * way;
  const int stock = *speed >= high ? 2 : *speed >= low ? 1 : 0;
  if (p.last < 0 || now < p.last || now - p.last > kGap) {
    p = Pace{};
    p.speed = *speed;
    p.tier = p.stock = stock;
    p.since = p.logged = now;
  } else if (now > p.last) {
    p.speed += (*speed - p.speed) * (1.0f - std::exp(-static_cast<float>(now - p.last) / (kEven * 1000.0f)));
    const float up = p.tier == 0 ? low + band : high + band, down = p.tier == 2 ? high - band : low - band;
    const int next = p.tier < 2 && p.speed > up ? (p.speed > high + band ? 2 : 1)
                     : p.tier > 0 && p.speed < down ? (p.speed < low - band ? 0 : 1) : p.tier;
    if (next != p.tier && now - p.since >= kHold) {
      p.tier = next;
      p.since = now;
      ++p.changes;
    }
  }
  p.last = now;
  ++p.steps;
  p.stockChanges += stock != p.stock ? 1 : 0;
  p.stock = stock;
  if (now - p.logged >= 2000) {
    static unsigned lines = 0;
    if (p.stockChanges >= 10 && lines < 60) {
      ++lines;
      uhc::Log(L"even pace: %d ms, unit %d in %d steps of its walk: the game picks another pace %d times, shown %d", now,
               Field<std::int32_t>(unit, 0x10), p.steps, p.stockChanges, p.changes);
    }
    p.logged = now;
    p.steps = p.stockChanges = p.changes = 0;
  }
  *speed = p.tier == 0 ? walk : p.tier == 1 ? walk + 0.5f * way : run;
}

namespace uhc {

bool AddEvenPace(const char* feature, PaceFilter serves) {
  if (g_count == kMaxFilters) {
    return false;
  }
  if (!g_installed) {
    if (!VerifyAll(feature, {&sites::kTurretGait}) ||
        !WriteJmp(sites::kTurretGait.va, reinterpret_cast<const void*>(&UhcEvenPaceHook), 5)) {
      return false;
    }
    g_installed = true;
  }
  g_filters[g_count++] = serves;
  return true;
}

}  // namespace uhc
