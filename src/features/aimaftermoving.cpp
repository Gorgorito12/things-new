// aimAfterMoving: the first shot after a walk waits until the weapon is set up.
//
// Stock: a unit may fire in the same update in which it stops. Its action manager holds the time of the last launch ([+0B8h])
// and a wait ([+0BCh], 0x48FA69); an attack starts once their sum has passed (0x4A85CB), and a unit that walked for longer
// than its rate of fire has nothing left to wait for.
//
// aimAfterMoving Proto Seconds: a listed unit that has walked is not ready before that many seconds after its last step. The
// time runs inside the rate of fire, not on top of it: a unit still reloading waits for the later of the two, and the shots
// that follow keep their rate. Every order makes a unit step for one update, also one that repeats what it does already, so a
// walk counts from a quarter of a second on. What decides is where the unit stands from one update to the next and the world's clock, the
// same on every machine.
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../worldtick.h"

namespace {

constexpr std::int32_t kSearchMs = 500;  // game time between two looks for new units
constexpr std::int32_t kBriefMs = 250;   // a shorter walk does not count, nor a shorter stop within one
constexpr float kStill = 0.3f;           // m/s; under it a unit is only pushed aside by another

struct Rule {
  std::string proto;
  std::int32_t wait;  // ms
};
std::vector<Rule> g_rules;

struct Unit {
  std::int32_t wait;
  float x, z;
  std::int32_t began, stepped, until;
};
std::map<std::int32_t, Unit> g_units;  // by ID
const char* g_world = nullptr;
std::int32_t g_last = 0, g_searched = 0;

template <typename T>
T Field(const void* base, std::size_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

char* UnitById(const char* world, std::int32_t id) {
  auto* const* units = Field<char* const*>(world, 0x0C);
  if (units == nullptr || (id & 0x3FFFF) >= Field<std::int32_t>(world, 0x10)) {
    return nullptr;
  }
  char* unit = units[id & 0x3FFFF];
  return unit != nullptr && Field<std::int32_t>(unit, 0x10) == id ? unit : nullptr;
}

void Search(const char* world) {
  const auto* units = Field<const char* const*>(world, 0x0C);
  const auto count = units == nullptr ? 0 : Field<std::int32_t>(world, 0x10);
  for (std::int32_t i = 0; i < count; ++i) {
    const char* proto = units[i] == nullptr ? nullptr : Field<const char*>(units[i], 0x5C);
    const char* name = proto == nullptr ? nullptr : Field<const char*>(proto, 0x10);
    for (const Rule& rule : g_rules) {
      if (name != nullptr && _stricmp(name, rule.proto.c_str()) == 0) {
        g_units.insert({Field<std::int32_t>(units[i], 0x10),
                        {rule.wait, Field<float>(units[i], 0x14), Field<float>(units[i], 0x1C), -kBriefMs, -kBriefMs, 0}});
        break;
      }
    }
  }
}

void Tick(char* world, std::int32_t) {
  const auto now = Field<std::int32_t>(world, 0x108);
  if (world != g_world || now < g_last) {
    g_world = world;
    g_units.clear();
    g_last = now;
    g_searched = now - kSearchMs;
  }
  const float still = kStill * 0.001f * static_cast<float>(now - g_last);
  if (now - g_searched >= kSearchMs) {
    g_searched = now;
    Search(world);
  }
  if (now == g_last) {
    return;
  }
  g_last = now;
  for (auto it = g_units.begin(); it != g_units.end();) {
    const char* unit = UnitById(world, it->first);
    if (unit == nullptr) {
      it = g_units.erase(it);
      continue;
    }
    Unit& u = it->second;
    ++it;
    const float x = Field<float>(unit, 0x14), z = Field<float>(unit, 0x1C), dx = x - u.x, dz = z - u.z;
    u.x = x;
    u.z = z;
    if (dx * dx + dz * dz > still * still) {
      if (now - u.stepped > kBriefMs) {
        u.began = now;
      }
      u.stepped = now;
      if (now - u.began >= kBriefMs) {
        u.until = now + u.wait;
      }
    }
    char* manager = Field<char*>(unit, 0x58);
    if (manager == nullptr || now >= u.until) {
      continue;
    }
    // Looked at in every update: a new order clears the time of the last launch, which makes the unit ready at once.
    auto& launched = *reinterpret_cast<std::int32_t*>(manager + 0xB8);
    auto& wait = *reinterpret_cast<std::int32_t*>(manager + 0xBC);
    if (launched == 0 || wait == 0 || launched + wait < u.until) {
      static bool told = false;
      if (!told) {
        told = true;
        uhc::Log(L"hook reached: aimAfterMoving (world tick)");
      }
      launched = now;
      wait = u.until - now;
    }
  }
}

}  // namespace

namespace uhc {

Outcome ApplyAimAfterMoving(const Config& config) {
  const auto* entries = config.All("aimAfterMoving");
  if (entries == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const auto& args : *entries) {
    const float seconds = args.size() == 2 ? std::strtof(args[1].c_str(), nullptr) : 0.0f;
    if (seconds <= 0.0f || seconds > 60.0f) {
      Log(L"aimAfterMoving: expected <proto> <seconds>, up to 60");
      return Outcome::kFailed;
    }
    g_rules.push_back({args[0], static_cast<std::int32_t>(seconds * 1000.0f + 0.5f)});
  }
  if (!VerifyAll("aimAfterMoving", {&sites::kAimAttackReady}) || !AddWorldTick(&Tick)) {
    return Outcome::kFailed;
  }
  for (const Rule& rule : g_rules) {
    Log(L"aimAfterMoving: %hs, %d ms", rule.proto.c_str(), rule.wait);
  }
  return Outcome::kApplied;
}

}  // namespace uhc
