// returningProjectile [log]: an attack action with <ReturnProjectile>Proto</ReturnProjectile> throws a second
// projectile back to the thrower when its own stops flying (a boomerang). The second one is only seen: it flies in
// the launch's mode 2, the one of a miss that lands on nothing, which never reaches the attack applier.
//
//   <ReturnProjectile time="1.0" arc="0.15" height="1.0">Proto</ReturnProjectile>
//
// in a .tactics <action> or a protoy <ProtoAction>, after its <Name>. `time` (seconds, optional) is the time from the
// throw to the catch: the way back takes what is left of it, at least 0.15 s, so a catch animation of fixed length
// fits every range; without it the way back flies at the return proto's own speed. `arc` (optional, 0 to 1, default
// 0.15) is the height of the way back as a part of its length. `height` (optional, 0 to 10, default 1.0) is how far
// above the thrower's position the way back ends: the height of the hand that catches.
//
// How: the launch FUN_004995C7 creates its projectile unit with one call of the unit creation (0x49969B). The hook
// there (hooks/returnprojectile_hooks.asm) makes that call itself and names the new unit when the action carries the
// tag. After each world update (worldtick.h) every flight is looked at, in the order they were thrown:
// - on the way out, until the projectile object [[unit+B4h]+CCh] loses its flying bit ([+30h] bit 1) or the unit is
//   gone: then the return proto is created where the projectile was, for the thrower's player, with the projectile
//   object the launch would give it (the unit's virtual 110h, 0x4999E5 for every stock unit), mode [+20h] = 2, no
//   target, and the flight setter FUN_004A5725 towards the thrower, `height` above his position;
// - on the way back, until it is within one step of where the thrower stood, or stops by itself: then the unit is
//   removed with the world's removal 0x4726B2, before the flight's own end, so no terrain impact effect plays.
// The thrower gone, dead or of another player by then: no way back.
//
// Both units are part of the simulation (creating one draws from the synchronized random stream), so every machine of
// a multiplayer game needs the key and the same data. A saved game does not keep the flights: one in the air at the
// save ends as a stock projectile after the load (the way out without a way back, the way back at the end of its
// flight).
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cwchar>
#include <map>
#include <string>
#include <vector>

#include "../actiontags.h"
#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../unittypes.h"
#include "../worldtick.h"

extern "C" {
void UhcReturnProjectileCreateHook();  // hooks/returnprojectile_hooks.asm
void __stdcall UhcReturnProjectileCreated(const char* unitAction, const char* shooter, const char* projectileUnit);
}

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game; +13Ch world, +140h database
constexpr float kDefaultHeight = 1.0f;             // the way back aims this far above the thrower's position
constexpr float kDefaultArc = 0.15f;
constexpr float kMinReturnSeconds = 0.15f;
constexpr float kMinReturnDistance = 0.5f;  // nearer than this the catch is immediate: no way back
constexpr float kArrivalMargin = 0.3f;
constexpr std::size_t kMaxFlights = 4096;   // a guard, far above any battle
constexpr unsigned kMaxInvalidLines = 50;
constexpr unsigned kMaxFlightLines = 60;    // "log"

using UnitByIdFn = char*(__thiscall*)(const char* world, std::int32_t id);
using CreateFn = char*(__thiscall*)(char* world, std::int32_t proto, std::int32_t player, const float* position,
                                    const float* forward, std::int32_t a, std::int32_t b, std::int32_t c,
                                    std::int32_t d);
using RemoveFn = void(__thiscall*)(char* world, std::int32_t id, std::int32_t a, std::int32_t b);
using ProtoIdByNameFn = std::int32_t(__thiscall*)(const char* database, const char* name);
using ProjectileSetupFn = char*(__thiscall*)(char* unit, std::int32_t shooterId, std::int32_t actionId,
                                             const char* tacticsAction, std::int32_t targetId);
using FlightFn = void(__thiscall*)(char* projectile, const float* aim, float speed, float arcHeight,
                                   std::int32_t noTurn, std::int32_t highArc);
using UnitTestFn = bool(__thiscall*)(const char* unit);
using XmlAttributeFn = bool(__thiscall*)(const void* node, const char* name, const void** out);
using XmlTextFn = const char*(__thiscall*)(const void* text);
const auto kUnitById = reinterpret_cast<UnitByIdFn>(0x0044CC6D);
const auto kCreate = reinterpret_cast<CreateFn>(0x00498ACC);
const auto kRemove = reinterpret_cast<RemoveFn>(0x004726B2);
const auto kProtoIdByName = reinterpret_cast<ProtoIdByNameFn>(0x005A2346);
const auto kFlight = reinterpret_cast<FlightFn>(0x004A5725);
const auto kXmlAttribute = reinterpret_cast<XmlAttributeFn>(0x00598F37);
const auto kXmlText = reinterpret_cast<XmlTextFn>(0x00402733);

template <typename T>
T Field(const char* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(base + offset);
}

const char* Game() { return *reinterpret_cast<const char* const*>(kGameGlobal); }
const char* Database() {
  const char* game = Game();
  return game == nullptr ? nullptr : Field<const char*>(game, 0x140);
}
const char* World() {
  const char* game = Game();
  return game == nullptr ? nullptr : Field<const char*>(game, 0x13C);
}

bool IsAlive(const char* unit) { return (*reinterpret_cast<UnitTestFn const* const*>(unit))[0xA4 / 4](unit); }

const char* ProtoName(const char* proto) {
  const char* name = proto == nullptr ? nullptr : Field<const char*>(proto, 0x10);
  return name != nullptr ? name : "?";
}

std::int32_t PlayerOf(const char* unit) {
  const char* player = Field<const char*>(unit, 0x44);
  return player == nullptr ? -1 : Field<std::int32_t>(player, 0);
}

// The projectile object of a projectile unit, nullptr without one.
char* ProjectileOf(const char* unit) {
  const char* holder = Field<const char*>(unit, 0xB4);
  return holder == nullptr ? nullptr : Field<char*>(holder, 0xCC);
}

bool Flying(const char* projectile) { return (Field<std::uint32_t>(projectile, 0x30) & 2u) != 0; }

// Every player's copy of a proto and of its actions keeps the proto ID [proto+4] and the action's name index
// [action+4] (as spreadAnyAccuracy's key).
struct ActionKey {
  std::int32_t proto;
  std::int32_t name;
  bool operator<(const ActionKey& other) const {
    return proto != other.proto ? proto < other.proto : name < other.name;
  }
};

struct Return {
  std::string protoName;
  std::int32_t protoId = -2;  // -2: not looked up yet; -1: no such proto (reported once)
  float seconds = -1.0f;      // from the throw to the catch; below 0: the return proto's own speed
  float arc = kDefaultArc;
  float height = kDefaultHeight;
};
std::map<ActionKey, Return> g_returns;  // cleared at each database load

struct Flight {
  std::int32_t unit;     // the projectile unit flying now
  std::int32_t thrower;
  std::int32_t player;   // the thrower's at the throw
  const char* tacticsAction;
  Return* data;
  std::uint32_t thrownAt;  // game time [world+108h], ms
  float last[3];           // where the unit was after the last update
  float aim[3];            // way back only: where it flies to
  float stepLength;        // way back only: its speed times the last update's length
  float speed;
  bool back;
};
std::vector<Flight> g_flights;
const char* g_tickWorld = nullptr;
std::uint32_t g_tickStep = 0;
std::uint32_t g_tickTime = 0;
bool g_log = false;
unsigned g_invalidLines = 0;
unsigned g_flightLines = 0;
unsigned g_thrown = 0;
unsigned g_returned = 0;

void LogFlight(const wchar_t* format, ...) {
  if (!g_log || g_flightLines >= kMaxFlightLines) {
    return;
  }
  ++g_flightLines;
  wchar_t line[400];
  va_list args;
  va_start(args, format);
  vswprintf_s(line, format, args);
  va_end(args);
  uhc::Log(L"returningProjectile: %ls%ls", line,
           g_flightLines == kMaxFlightLines ? L" (last flight line of this data load)" : L"");
}

bool ParseNumber(const char* text, float low, float high, float* out) {
  if (text == nullptr || *text == '\0') {
    return false;
  }
  char* end = nullptr;
  const double value = std::strtod(text, &end);
  while (*end == ' ' || *end == '\t') {
    ++end;
  }
  if (*end != '\0' || !(value >= low) || value > high) {
    return false;
  }
  *out = static_cast<float>(value);
  return true;
}

void Invalid(const uhc::ActionTag& tag, const wchar_t* what) {
  if (g_invalidLines < kMaxInvalidLines) {
    ++g_invalidLines;
    uhc::Log(L"returningProjectile: %hs (%ls): <ReturnProjectile> %ls; ignored", ProtoName(tag.proto),
             tag.source == uhc::ActionSource::kTactics ? L"tactics" : L"protoy", what);
  }
}

void OnActionTag(const uhc::ActionTag& tag) {
  if (_wcsicmp(tag.name, L"ReturnProjectile") != 0) {
    return;
  }
  const ActionKey key{Field<std::int32_t>(tag.proto, 0x04), Field<std::int32_t>(tag.action, 0x04)};
  if (key.name < 0) {
    Invalid(tag, L"before the action's <name> (put <name> first)");
    return;
  }
  std::string name;
  for (const wchar_t* c = tag.text == nullptr ? L"" : tag.text; *c != L'\0'; ++c) {
    if (*c > 0x7E) {
      name.clear();
      break;
    }
    if (*c > L' ') {
      name.push_back(static_cast<char>(*c));
    }
  }
  if (name.empty()) {
    Invalid(tag, L"needs the name of a proto");
    return;
  }
  Return data;
  data.protoName = name;
  const void* attribute = nullptr;
  if (kXmlAttribute(tag.node, "time", &attribute) && attribute != nullptr &&
      !ParseNumber(kXmlText(attribute), 0.1f, 30.0f, &data.seconds)) {
    Invalid(tag, L"time needs seconds from 0.1 to 30");
    return;
  }
  attribute = nullptr;
  if (kXmlAttribute(tag.node, "arc", &attribute) && attribute != nullptr &&
      !ParseNumber(kXmlText(attribute), 0.0f, 1.0f, &data.arc)) {
    Invalid(tag, L"arc needs a number from 0 to 1");
    return;
  }
  attribute = nullptr;
  if (kXmlAttribute(tag.node, "height", &attribute) && attribute != nullptr &&
      !ParseNumber(kXmlText(attribute), 0.0f, 10.0f, &data.height)) {
    Invalid(tag, L"height needs a number from 0 to 10");
    return;
  }
  g_returns[key] = data;
  if (g_log) {
    uhc::Log(L"returningProjectile: %hs, action name %d: %hs comes back (time %.2f, arc %.2f, height %.2f)",
             ProtoName(tag.proto), key.name, name.c_str(), static_cast<double>(data.seconds),
             static_cast<double>(data.arc), static_cast<double>(data.height));
  }
}

// From the database load hook (unittypes.h), before the protos' contents are read.
void ResetForDataLoad(char*) {
  g_returns.clear();
  g_flights.clear();
  g_invalidLines = 0;
  g_flightLines = 0;
}

// The return proto's ID, looked up at the first throw (every proto is loaded by then). -1 without one.
std::int32_t ProtoIdOf(Return* data) {
  if (data->protoId == -2) {
    const char* database = Database();
    data->protoId = database == nullptr ? -1 : kProtoIdByName(database, data->protoName.c_str());
    if (data->protoId < 0) {
      data->protoId = -1;
      uhc::Log(L"returningProjectile: <ReturnProjectile>%hs</ReturnProjectile>: no such proto; nothing comes back",
               data->protoName.c_str());
    }
  }
  return data->protoId;
}

void CopyPosition(const char* unit, float* out) {
  out[0] = Field<float>(unit, 0x14);
  out[1] = Field<float>(unit, 0x18);
  out[2] = Field<float>(unit, 0x1C);
}

// Throws the way back of `flight` from its last position. False when nothing was created: the flight ends.
bool ThrowBack(char* world, Flight* flight, std::uint32_t now) {
  const char* thrower = kUnitById(world, flight->thrower);
  if (thrower == nullptr || !IsAlive(thrower) || PlayerOf(thrower) != flight->player) {
    LogFlight(L"the projectile of unit %d landed, the thrower is gone: no way back", flight->thrower);
    return false;
  }
  const std::int32_t proto = ProtoIdOf(flight->data);
  if (proto < 0) {
    return false;
  }
  float aim[3];
  CopyPosition(thrower, aim);
  aim[1] += flight->data->height;
  const float dx = aim[0] - flight->last[0];
  const float dz = aim[2] - flight->last[2];
  const float distance = std::sqrt(dx * dx + dz * dz);
  if (!(distance >= kMinReturnDistance)) {
    return false;
  }
  const float forward[3] = {dx / distance, 0.0f, dz / distance};
  char* unit = kCreate(world, proto, flight->player, flight->last, forward, 0, -1, 0, -1);
  if (unit == nullptr) {
    return false;
  }
  const std::int32_t id = Field<std::int32_t>(unit, 0x10);
  const auto setup = (*reinterpret_cast<ProjectileSetupFn const* const*>(unit))[0x110 / 4];
  char* projectile = setup(unit, flight->thrower, -1, flight->tacticsAction, -1);
  if (projectile == nullptr || Field<const char*>(projectile, 0) != unit) {
    kRemove(world, id, 0, 1);
    uhc::Log(L"returningProjectile: proto %hs got no projectile object; nothing comes back",
             flight->data->protoName.c_str());
    flight->data->protoId = -1;
    return false;
  }
  *reinterpret_cast<std::int32_t*>(projectile + 0x20) = 2;  // lands on nothing: no attack is applied
  float speed = -1.0f;  // the proto's own
  if (flight->data->seconds > 0.0f) {
    const float left = flight->data->seconds - static_cast<float>(now - flight->thrownAt) / 1000.0f;
    speed = distance / (left > kMinReturnSeconds ? left : kMinReturnSeconds);
  }
  kFlight(projectile, aim, speed, distance * flight->data->arc, 0, 0);
  if (!Flying(projectile)) {
    kRemove(world, id, 0, 1);
    return false;
  }
  flight->unit = id;
  flight->back = true;
  flight->speed = Field<float>(projectile, 0x9C);
  std::memcpy(flight->aim, aim, sizeof(aim));
  ++g_returned;
  LogFlight(L"way back to unit %d: unit %d (%hs) from (%.1f, %.1f), %.1f m at %.1f m/s, %u ms after the throw",
            flight->thrower, id, flight->data->protoName.c_str(), static_cast<double>(flight->last[0]),
            static_cast<double>(flight->last[2]), static_cast<double>(distance), static_cast<double>(flight->speed),
            now - flight->thrownAt);
  return true;
}

// One flight after a world update. False when it is over.
bool Step(char* world, Flight* flight, std::uint32_t now, std::int32_t deltaMs) {
  char* unit = kUnitById(world, flight->unit);
  char* projectile = unit == nullptr ? nullptr : ProjectileOf(unit);
  const bool flying = projectile != nullptr && Field<const char*>(projectile, 0) == unit && Flying(projectile);
  if (unit != nullptr) {
    CopyPosition(unit, flight->last);
  }
  if (!flight->back) {
    return flying || ThrowBack(world, flight, now);
  }
  if (!flying) {
    return false;
  }
  const float dx = flight->aim[0] - flight->last[0];
  const float dz = flight->aim[2] - flight->last[2];
  const float step = flight->speed * static_cast<float>(deltaMs > 0 ? deltaMs : 0) / 1000.0f;
  if (std::sqrt(dx * dx + dz * dz) <= step + kArrivalMargin) {
    kRemove(world, flight->unit, 0, 1);
    LogFlight(L"unit %d caught its projectile %u ms after the throw", flight->thrower, now - flight->thrownAt);
    return false;
  }
  return true;
}

// After each world update. Another game (a new or loaded one can reuse the world's address: the step count
// [world+F8h] goes up by more than 1, or the game time goes back, as spreadAnyAccuracy's test) forgets the flights.
void Tick(char* world, std::int32_t deltaMs) {
  if (world != World()) {
    return;
  }
  const std::uint32_t step = Field<std::uint32_t>(world, 0xF8);
  const std::uint32_t now = Field<std::uint32_t>(world, 0x108);
  if (world != g_tickWorld || step - g_tickStep > 1 || now < g_tickTime) {
    g_flights.clear();
  }
  g_tickWorld = world;
  g_tickStep = step;
  g_tickTime = now;
  std::size_t kept = 0;
  for (std::size_t i = 0; i < g_flights.size(); ++i) {
    Flight flight = g_flights[i];
    if (Step(world, &flight, now, deltaMs)) {
      g_flights[kept++] = flight;
    }
  }
  g_flights.resize(kept);
}

}  // namespace

// From the hook at the launch's unit creation: the projectile unit of a shot by `shooter` with `unitAction`.
extern "C" void __stdcall UhcReturnProjectileCreated(const char* unitAction, const char* shooter,
                                                     const char* projectileUnit) {
  if (unitAction == nullptr || shooter == nullptr || projectileUnit == nullptr || g_returns.empty()) {
    return;
  }
  const char* action = Field<const char*>(unitAction, 0x04);
  const char* proto = Field<const char*>(shooter, 0x5C);
  if (action == nullptr || proto == nullptr) {
    return;
  }
  const auto found = g_returns.find(ActionKey{Field<std::int32_t>(proto, 0x04), Field<std::int32_t>(action, 0x04)});
  const char* world = World();
  if (found == g_returns.end() || world == nullptr || g_flights.size() >= kMaxFlights) {
    return;
  }
  Flight flight = {};
  flight.unit = Field<std::int32_t>(projectileUnit, 0x10);
  flight.thrower = Field<std::int32_t>(shooter, 0x10);
  flight.player = PlayerOf(shooter);
  flight.tacticsAction = action;
  flight.data = &found->second;
  flight.thrownAt = Field<std::uint32_t>(world, 0x108);
  CopyPosition(projectileUnit, flight.last);
  g_flights.push_back(flight);
  ++g_thrown;
  LogFlight(L"unit %d (%hs) threw unit %d; %hs comes back", flight.thrower, ProtoName(proto), flight.unit,
            found->second.protoName.c_str());
}

namespace uhc {

Outcome ApplyReturningProjectile(const Config& config) {
  const Config::Args* args = config.First("returningProjectile");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      g_log = true;
    } else {
      Log(L"returningProjectile: unexpected argument %hs (expected: [log]); feature not applied", arg.c_str());
      return Outcome::kFailed;
    }
  }
  if (!VerifyAll("returningProjectile",
                 {&sites::kReturnProjectileCreate, &sites::kUnitCreate, &sites::kUnitRemoveHead, &sites::kUnitById,
                  &sites::kProtoByName, &sites::kProjectileSetup, &sites::kProjectileFlight, &sites::kXmlAttribute,
                  &sites::kXmlText}) ||
      !OnDatabaseLoad(&ResetForDataLoad) || !AddActionTagHandler(&OnActionTag) || !AddWorldTick(&Tick)) {
    return Outcome::kFailed;
  }
  if (!WriteJmp(sites::kReturnProjectileCreate.va, reinterpret_cast<const void*>(&UhcReturnProjectileCreateHook),
                5)) {
    return Outcome::kFailed;
  }
  Log(L"returningProjectile: an action with <ReturnProjectile>Proto</ReturnProjectile> gets that proto thrown back "
      L"to the thrower when its projectile lands, with no damage%ls (multiplayer unverified)",
      g_log ? L"; flights logged" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
