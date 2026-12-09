// freeUnitsPerBuilding [log]: the Data subtype FreeHomeCityUnitPerBuilding on a Player target sends `amount` units of
// `unittype` for every `per` built, living units of `building` (a proto or an abstract type) the player has when the
// effect applies: floor(count / per) x amount, the fraction cut as the stock FreeHomeCityUnit cuts it, at most `max`.
//
// The subtype is a Player target (techsubtypes.h, AddTechPlayerSubtype), as shipmentCounts' FreeHomeCityUnitByShipmentCount.
// Its attributes are read when the techtree is read and kept in a table, whose index goes in the effect's field +10h.
// When it applies, the handler walks the world's unit table once (the player's units, alive, not dying, fully built,
// of the proto or type), then answers the stock FreeHomeCityUnit (subtype 37h) with the proto and the number of units:
// the stock case 0x8D8C62 and FUN_00857E77 deliver them (the home city gather point, the water point for a naval
// proto, no population cap; nothing without a home city or a drop point).
//
// Saved games: nothing is kept. The pass after a load (0x94DF10) does not run Player effects (the dispatcher returns at
// 0x7F7FAA), so a loaded game never sends the units again.
//
// Beside another DLL that rewrites the middle of the stock case (0x8D8C6F..0x8D8CBC, its dynamic count), the key
// verifies only the parts it relies on: the home city test 0x8D8C62 and the call block 0x8D8CBD.
#include <windows.h>

#include <cstdarg>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../techsubtypes.h"

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game; +13Ch world, +140h database
constexpr std::int32_t kFreeHomeCityUnit = 0x37;
constexpr std::size_t kTypeNames = 0x190;       // in the database: the unit type name table
constexpr std::size_t kFirstAbstract = 0x19B0;  // in the database: the first abstract type's ID
constexpr std::int32_t kMaxWhole = 1000000;
constexpr int kMaxLines = 200;

using XmlAttributeFn = bool(__thiscall*)(const void* node, const char* name, const void** out);
const auto kXmlAttribute = reinterpret_cast<XmlAttributeFn>(0x00598F37);
using XmlTextFn = const char*(__thiscall*)(const void* text);
const auto kXmlText = reinterpret_cast<XmlTextFn>(0x00402733);
using NameBucketFn = std::int32_t(__thiscall*)(const void* table, const char* name);
const auto kNameBucket = reinterpret_cast<NameBucketFn>(0x0058E685);
using NameFindFn = bool(__thiscall*)(const void* table, const char* name, std::int32_t bucket, std::int32_t* id);
const auto kNameFind = reinterpret_cast<NameFindFn>(0x0040295B);
using IsBuiltFn = bool(__thiscall*)(const char* unit);
const auto kIsBuilt = reinterpret_cast<IsBuiltFn>(0x0044DDB4);
using ProtoIsTypeFn = bool(__thiscall*)(const char* proto, std::int32_t type);
const auto kProtoIsType = reinterpret_cast<ProtoIsTypeFn>(0x0044D7FA);
using UnitTestFn = bool(__thiscall*)(const char* unit);

template <typename T>
T Field(const char* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(base + offset);
}

struct Rule {
  std::int32_t unit = -1;      // the proto sent
  std::int32_t building = -1;  // the proto or abstract type counted
  std::int32_t per = 1;
  std::int32_t max = 0;        // 0: no cap
  std::string unitName;
  std::string buildingName;
};

std::vector<Rule> g_rules;  // indexed by the effect's field +10h; only grows (one entry per effect read)
bool g_log = false;
int g_lines = 0;

void Line(const wchar_t* format, ...) {
  if (g_lines >= kMaxLines) {
    return;
  }
  wchar_t text[512];
  va_list args;
  va_start(args, format);
  _vsnwprintf_s(text, _TRUNCATE, format, args);
  va_end(args);
  ++g_lines;
  uhc::Log(L"%ls%ls", text, g_lines == kMaxLines ? L" (no more lines are logged)" : L"");
}

const char* World() {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  return game == nullptr ? nullptr : Field<const char*>(game, 0x13C);
}

bool IsAlive(const char* unit) { return (*reinterpret_cast<UnitTestFn const* const*>(unit))[0xA4 / 4](unit); }

bool IsDead(const char* unit) {  // state bit 11: the kill handler returns at once
  const auto* bits = Field<const std::uint8_t*>(unit, 4);
  return bits != nullptr && Field<std::uint32_t>(unit, 8) > 11 && (bits[1] & 0x08) != 0;
}

std::int32_t OwnerOf(const char* unit) {
  const char* owner = Field<const char*>(unit, 0x44);
  return owner == nullptr ? -1 : Field<std::int32_t>(owner, 0);
}

std::string Attribute(const char* node, const char* name, bool* present) {
  const void* value = nullptr;
  *present = node != nullptr && kXmlAttribute(node, name, &value) && value != nullptr;
  if (!*present) {
    return {};
  }
  const char* text = kXmlText(value);
  return text == nullptr ? std::string() : std::string(text);
}

std::int32_t TypeId(const void* db, const std::string& name) {
  const char* table = static_cast<const char*>(db) + kTypeNames;
  std::int32_t id = -1;
  if (name.empty() || !kNameFind(table, name.c_str(), kNameBucket(table, name.c_str()), &id)) {
    return -1;
  }
  return id;
}

// A whole number low..kMaxWhole, nothing else on the text.
bool ParseWhole(const std::string& text, std::int32_t low, std::int32_t* out) {
  if (text.empty()) {
    return false;
  }
  char* end = nullptr;
  const long value = std::strtol(text.c_str(), &end, 10);
  if (end == nullptr || *end != '\0' || value < low || value > kMaxWhole) {
    return false;
  }
  *out = static_cast<std::int32_t>(value);
  return true;
}

void Drop(const char* why, const std::string& value) {
  Line(L"freeUnitsPerBuilding: a FreeHomeCityUnitPerBuilding effect has %hs \"%hs\"; effect dropped", why,
       value.c_str());
}

// While the techtree is read: unittype (a proto), building (a proto or abstract type), per (default 1), max, and a
// check that amount is above 0 (below -1e-6 the stock case would read it as its dynamic count).
bool ParseEffect(void* db, char* effect, const char* node) {
  const char* database = static_cast<const char*>(db);
  const std::int32_t firstAbstract = Field<std::int32_t>(database, kFirstAbstract);
  Rule rule;
  bool present = false;
  rule.unitName = Attribute(node, "unittype", &present);
  rule.unit = TypeId(db, rule.unitName);
  if (rule.unit < 0 || rule.unit >= firstAbstract) {
    Drop("unittype (it must be a proto)", rule.unitName.empty() ? "nothing" : rule.unitName);
    return false;
  }
  rule.buildingName = Attribute(node, "building", &present);
  rule.building = TypeId(db, rule.buildingName);
  if (rule.building < 0) {
    Drop("building (it must be a proto or an abstract type)", rule.buildingName.empty() ? "nothing" : rule.buildingName);
    return false;
  }
  const std::string per = Attribute(node, "per", &present);
  if (present && !ParseWhole(per, 1, &rule.per)) {
    Drop("per (a whole number from 1)", per);
    return false;
  }
  const std::string max = Attribute(node, "max", &present);
  if (present && !ParseWhole(max, 1, &rule.max)) {
    Drop("max (a whole number from 1)", max);
    return false;
  }
  const std::string amount = Attribute(node, "amount", &present);
  if (!present || !(std::strtod(amount.c_str(), nullptr) > 0.0)) {
    Drop("amount (above 0)", present ? amount : "nothing");
    return false;
  }
  *reinterpret_cast<std::int32_t*>(effect + 0x10) = static_cast<std::int32_t>(g_rules.size());
  if (g_log) {
    Line(L"freeUnitsPerBuilding: FreeHomeCityUnitPerBuilding read: %hs %hs per %d %hs%ls", amount.c_str(),
         rule.unitName.c_str(), rule.per, rule.buildingName.c_str(),
         rule.max > 0 ? (L", max " + std::to_wstring(rule.max)).c_str() : L"");
  }
  g_rules.push_back(std::move(rule));
  return true;
}

// The player's units of the proto or type, alive, not dying and fully built (a foundation or a building under
// construction is not).
std::int32_t CountBuilt(const char* world, std::int32_t player, std::int32_t type) {
  const std::int32_t count = Field<std::int32_t>(world, 0x10);
  char* const* table = Field<char* const*>(world, 0x0C);
  std::int32_t built = 0;
  for (std::int32_t i = 0; table != nullptr && i < count; ++i) {
    const char* unit = table[i];
    if (unit == nullptr || OwnerOf(unit) != player || !IsAlive(unit) || IsDead(unit) || !kIsBuilt(unit)) {
      continue;
    }
    const char* proto = Field<const char*>(unit, 0x5C);
    if (proto != nullptr && kProtoIsType(proto, type)) {
      ++built;
    }
  }
  return built;
}

// When the effect applies: the stock FreeHomeCityUnit with the number of units.
std::int32_t RunEffect(char* player, std::int32_t* field, float* amount) {
  if (*field < 0 || static_cast<std::size_t>(*field) >= g_rules.size()) {
    return uhc::kPlayerSubtypeFail;
  }
  const Rule& rule = g_rules[static_cast<std::size_t>(*field)];
  const char* world = World();
  if (world == nullptr) {
    return uhc::kPlayerSubtypeFail;
  }
  const std::int32_t playerId = Field<std::int32_t>(player, 0x00);
  const std::int32_t built = CountBuilt(world, playerId, rule.building);
  const std::int32_t groups = built / rule.per;
  const double exact = static_cast<double>(groups) * static_cast<double>(*amount);
  std::int32_t units = exact >= static_cast<double>(kMaxWhole) ? kMaxWhole : static_cast<std::int32_t>(exact);
  const bool capped = rule.max > 0 && units > rule.max;
  if (capped) {
    units = rule.max;
  }
  if (g_log) {
    Line(L"freeUnitsPerBuilding: player %d, %d built %hs, per %d: %d group(s) x %.2f = %d %hs%ls", playerId, built,
         rule.buildingName.c_str(), rule.per, groups, static_cast<double>(*amount), units, rule.unitName.c_str(),
         capped ? (L" (max " + std::to_wstring(rule.max) + L")").c_str() : L"");
  }
  if (units < 1) {
    return uhc::kPlayerSubtypeDone;  // nothing to send
  }
  *field = rule.unit;
  *amount = static_cast<float>(units);
  return kFreeHomeCityUnit;
}

}  // namespace

namespace uhc {

Outcome ApplyFreeUnitsPerBuilding(const Config& config) {
  const Config::Args* args = config.First("freeUnitsPerBuilding");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  bool log = false;
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      log = true;
    } else {
      Log(L"freeUnitsPerBuilding: unexpected argument %hs (expected: [log]); feature not applied", arg.c_str());
      return Outcome::kFailed;
    }
  }
  if (!VerifyAll("freeUnitsPerBuilding", {&sites::kFreeHomeCityUnitHcTest, &sites::kFreeHomeCityUnitCall,
                                          &sites::kIsBuilt, &sites::kIsA, &sites::kUnitAliveSlot})) {
    return Outcome::kFailed;
  }
  g_log = log;
  if (!AddTechPlayerSubtype("FreeHomeCityUnitPerBuilding", &ParseEffect, &RunEffect)) {
    return Outcome::kFailed;
  }
  Log(L"freeUnitsPerBuilding: the Data subtype FreeHomeCityUnitPerBuilding sends amount units of unittype per `per` "
      L"built units of building, counted when the effect applies%ls",
      log ? L"; each effect is logged" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
