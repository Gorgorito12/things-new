// broadsideMuzzleEffect [log]: an attack of the broadside class (a tactics <type>BroadsideAttack</type>) places the
// particle set its action names in <BroadsideMuzzleEffect> at the muzzle of each shot, in place of the ship cannon's
// "NavelCannon"; "none" places nothing.
//
// Stock: the broadside fire step calls FUN_004CEB37 (its only caller, 0x4CEA02) for the effect of each shot, just before
// the launch 0x4CEA43. It builds a BString of L"NavelCannon" (0xBA1D6C, pushed at 0x4CEBA1, its only push; 0x401A12,
// thiscall(this, const wchar_t*)), places that particle set (art\effects\particlesets.xml: the small cannon's smoke
// ring, flash, sparks and two smoke puffs) at the muzzle through 0x4828E6 on the effect manager [[0C66240h]+0C1A0h],
// frees the BString (0x4010CA) and goes on with the shot's sound (broadsideSoundSet). Every broadside shot of every
// unit shows the same cannon smoke, which is far too much for a wagon's muskets.
//
// The hook (hooks/broadsidemuzzle_hooks.asm) replaces that push: UhcBroadsideMuzzleEffectName(unit action) finds the
// tag of {[[ua+10h]+5Ch]+4 proto ID, [[ua+4]+4] action name index} and gives its name, or the stock one; for "none" it
// returns 0 and the hook skips the effect (0x4CEBA1..0x4CEBD4). The effect is only drawn: nothing in the simulation
// reads it.
#include <windows.h>

#include <compare>
#include <cstdint>
#include <cwchar>
#include <map>
#include <string>

#include "../actiontags.h"
#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../unittypes.h"

extern "C" {
void UhcBroadsideMuzzleEffectHook();  // hooks/broadsidemuzzle_hooks.asm
}

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game; +140h database
const wchar_t* const kStockEffect = reinterpret_cast<const wchar_t*>(0x00BA1D6C);  // L"NavelCannon"
constexpr std::size_t kMaxName = 63;
constexpr unsigned kMaxTagLines = 100;
constexpr unsigned kMaxInvalidLines = 50;
constexpr unsigned kMaxShotLines = 12;

template <typename T>
T Field(const char* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(base + offset);
}

const wchar_t* ActionName(std::int32_t index) {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  const char* database = game == nullptr ? nullptr : Field<const char*>(game, 0x140);
  if (database == nullptr || index < 0 || index >= Field<std::int32_t>(database, 0x1FDC)) {
    return L"?";
  }
  const wchar_t* name = Field<const wchar_t* const*>(database, 0x1FD8)[index];
  return name != nullptr ? name : L"?";
}

const char* ProtoName(const char* proto) {
  const char* name = proto == nullptr ? nullptr : Field<const char*>(proto, 0x10);
  return name != nullptr ? name : "?";
}

struct ActionKey {
  std::int32_t proto;
  std::int32_t name;
  auto operator<=>(const ActionKey&) const = default;
};

struct Entry {
  std::wstring effect;  // empty: none
  unsigned shotLines = 0;
};

// Filled while the data loads (a later tag of the same action wins), read on the game thread at each broadside shot.
// The strings do not move while the game runs: the map only changes during a data load.
std::map<ActionKey, Entry> g_entries;
bool g_log = false;
unsigned g_tagLines = 0;
unsigned g_invalidLines = 0;
unsigned g_shotLines = 0;

void ResetForDataLoad(char*) {
  g_entries.clear();
  g_tagLines = 0;
  g_invalidLines = 0;
  g_shotLines = 0;
}

// A particle set name: printable ASCII, no spaces, as particlesets.xml writes them.
bool ParseName(const wchar_t* text, std::wstring* out) {
  if (text == nullptr) {
    return false;
  }
  while (*text == L' ' || *text == L'\t' || *text == L'\r' || *text == L'\n') {
    ++text;
  }
  std::wstring word(text);
  while (!word.empty() && (word.back() == L' ' || word.back() == L'\t' || word.back() == L'\r' || word.back() == L'\n')) {
    word.pop_back();
  }
  if (word.empty() || word.size() > kMaxName) {
    return false;
  }
  for (wchar_t c : word) {
    if (c <= L' ' || c > L'~') {
      return false;
    }
  }
  *out = word;
  return true;
}

void ActionTagRead(const uhc::ActionTag& tag) {
  if (_wcsicmp(tag.name, L"BroadsideMuzzleEffect") != 0) {
    return;
  }
  const wchar_t* source = tag.source == uhc::ActionSource::kTactics ? L"tactics" : L"protoy";
  const wchar_t* text = tag.text == nullptr ? L"" : tag.text;
  const ActionKey key{Field<std::int32_t>(tag.proto, 0x04), Field<std::int32_t>(tag.action, 0x04)};
  if (key.name < 0) {
    if (g_invalidLines < kMaxInvalidLines) {
      ++g_invalidLines;
      uhc::Log(L"broadsideMuzzleEffect: %hs (%ls): <BroadsideMuzzleEffect> before the action's <name>; ignored (put "
               L"<name> first)", ProtoName(tag.proto), source);
    }
    return;
  }
  std::wstring name;
  if (!ParseName(text, &name)) {
    if (g_invalidLines < kMaxInvalidLines) {
      ++g_invalidLines;
      uhc::Log(L"broadsideMuzzleEffect: %hs/%ls (%ls): <BroadsideMuzzleEffect>%ls</BroadsideMuzzleEffect> is not a "
               L"particle set name (1 to %u characters, no spaces) or none; ignored", ProtoName(tag.proto),
               ActionName(key.name), source, text, static_cast<unsigned>(kMaxName));
    }
    return;
  }
  if (_wcsicmp(name.c_str(), L"none") == 0) {
    name.clear();
  }
  g_entries[key].effect = name;
  if (g_log && g_tagLines < kMaxTagLines) {
    ++g_tagLines;
    uhc::Log(L"broadsideMuzzleEffect: %hs/%ls (%ls): %ls", ProtoName(tag.proto), ActionName(key.name), source,
             name.empty() ? L"none" : name.c_str());
  }
}

}  // namespace

extern "C" {

// From the hook at 0x4CEBA1: the particle set at the muzzle of this broadside shot, or nullptr for none.
const wchar_t* __stdcall UhcBroadsideMuzzleEffectName(const char* unitAction) {
  if (unitAction == nullptr || g_entries.empty()) {
    return kStockEffect;
  }
  const char* action = Field<const char*>(unitAction, 0x04);
  const char* unit = Field<const char*>(unitAction, 0x10);
  const char* proto = unit == nullptr ? nullptr : Field<const char*>(unit, 0x5C);
  if (action == nullptr || proto == nullptr) {
    return kStockEffect;
  }
  const auto found = g_entries.find(ActionKey{Field<std::int32_t>(proto, 0x04), Field<std::int32_t>(action, 0x04)});
  if (found == g_entries.end()) {
    return kStockEffect;
  }
  Entry& entry = found->second;
  if (g_log && g_shotLines < kMaxShotLines && entry.shotLines < 3) {
    ++g_shotLines;
    ++entry.shotLines;
    uhc::Log(L"broadsideMuzzleEffect: unit %d (%hs/%ls) fires: %ls", Field<std::int32_t>(unit, 0x10), ProtoName(proto),
             ActionName(Field<std::int32_t>(action, 0x04)), entry.effect.empty() ? L"no effect" : entry.effect.c_str());
  }
  return entry.effect.empty() ? nullptr : entry.effect.c_str();
}

}  // extern "C"

namespace uhc {

Outcome ApplyBroadsideMuzzleEffect(const Config& config) {
  const Config::Args* args = config.First("broadsideMuzzleEffect");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      g_log = true;
    } else {
      Log(L"broadsideMuzzleEffect: unexpected argument %hs (expected: [log]); feature not applied", arg.c_str());
      return Outcome::kFailed;
    }
  }
  if (!VerifyAll("broadsideMuzzleEffect", {&sites::kBroadsideMuzzleEffect, &sites::kBroadsideMuzzleEffectName}) ||
      !OnDatabaseLoad(&ResetForDataLoad) || !AddActionTagHandler(&ActionTagRead)) {
    return Outcome::kFailed;
  }
  // push 0BA1D6Ch (5 B) at 0x4CEBA1, the name of the particle set at a broadside shot's muzzle.
  if (!WriteJmp(sites::kBroadsideMuzzleEffect.va, reinterpret_cast<const void*>(&UhcBroadsideMuzzleEffectHook), 5)) {
    return Outcome::kFailed;
  }
  Log(L"broadsideMuzzleEffect: broadside shots place their action's <BroadsideMuzzleEffect> at the muzzle (default "
      L"NavelCannon; none for no effect)%ls", g_log ? L"; tags and the first shots logged" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
