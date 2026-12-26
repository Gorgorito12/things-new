// betweenAnimation: a clip of its own between two others.
//
// Stock: a unit goes from the clip it shows to the next one in a quarter of a second, a crossfade (0x4264C3). For a man who
// walks with a rocket launcher on his shoulder and stands it on the ground when he stops, that is a launcher that falls to
// its place in a blink.
//
// betweenAnimation Proto From To Clip: when the unit shows `From` and the game asks for `To` (0x486E40), it is shown `Clip`
// once, and `To` when that ends. Any other clip the game asks for meanwhile, as a walk or a shot, comes at once. What a unit
// does never waits for it: display only. `From` is a name or several joined by a comma.
// Every order makes a unit walk for one update, also one that repeats what it does already. A `From` shorter than the
// crossfade changes nothing on the screen, so it does not count: a clip under way goes on from where it was, or in the clip
// of another rule from the same part of it, and a unit that had ended it goes straight to `To`.
// Hook: hooks/betweenanimation_hooks.asm.
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <map>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../worldtick.h"

extern "C" void UhcBetweenAnimationHook();

namespace {

using UnitByIdFn = char*(__thiscall*)(char* world, std::int32_t id);
using ResolveFn = std::int32_t(__thiscall*)(const char* unit, void* const* name);
using StringFromFn = void(__thiscall*)(void** string, const wchar_t* text);
using StringFreeFn = void(__thiscall*)(void** string);
using ShowAnimFn = bool(__thiscall*)(char* unit, std::int32_t anim, std::int32_t variant, void* unitAction);
using ClipLengthFn = float(__thiscall*)(const char* unit, std::int32_t anim, std::int32_t variant);
const auto kUnitById = reinterpret_cast<UnitByIdFn>(uhc::sites::kUnitById.va);
const auto kResolve = reinterpret_cast<ResolveFn>(uhc::sites::kMoveStartResolveAnim.va);
const auto kStringFrom = reinterpret_cast<StringFromFn>(uhc::sites::kBStringFromWide.va);
const auto kStringFree = reinterpret_cast<StringFreeFn>(uhc::sites::kBStringFree.va);
const auto kShowAnim = reinterpret_cast<ShowAnimFn>(uhc::sites::kMoveStartShowAnim.va);
const auto kClipLength = reinterpret_cast<ClipLengthFn>(uhc::sites::kBetweenClipLength.va);
constexpr std::uint32_t kGameGlobal = 0x00C66234;

struct Name {
  std::wstring text;
  std::int32_t id = -1;  // asked once a unit of the rule is seen
};

struct Rule {
  std::string proto;
  std::vector<Name> from;
  Name to, clip;
  bool known = false;
};
std::vector<Rule> g_rules;

struct State {
  std::int32_t since = 0;       // the world's clock when it began to show a From
  const Rule* rule = nullptr;   // the last one whose clip it was shown, over or not
  std::int32_t variant = 0;     // of the clip the game asked for
  std::int32_t length = 0;      // of the clip, ms
  std::int32_t start = 0;       // when it would have begun, without the parts left out
  std::int32_t shownAt = 0;     // when it was shown
  bool seek = false;            // its clock is still to be set
};
std::map<std::int32_t, State> g_states;  // by unit
constexpr std::int32_t kBriefMs = 250;   // the crossfade
const char* g_world = nullptr;

template <typename T>
T Field(const void* base, std::size_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

std::int32_t Shown(const char* unit) {
  const char* visual = Field<const char*>(unit, 0x60);
  const char* model = visual == nullptr ? nullptr : Field<const char*>(visual, 0);
  return model == nullptr ? -1 : Field<std::int32_t>(model, 0x14);
}

void Resolve(const char* unit, Name& name) {
  void* text = nullptr;
  kStringFrom(&text, name.text.c_str());
  name.id = kResolve(unit, &text);
  kStringFree(&text);
}

void Learn(const char* unit, Rule& rule) {
  if (!rule.known) {
    rule.known = true;
    for (Name& name : rule.from) {
      Resolve(unit, name);
    }
    Resolve(unit, rule.to);
    Resolve(unit, rule.clip);
  }
}

const char* World() {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  return game == nullptr ? nullptr : Field<const char*>(game, 0x13C);
}

// The clip that was between is over: the one the game asked for. Asked again by the game for some states, and not for all.
void Tick(char* world, std::int32_t) {
  if (world != g_world) {
    g_world = world;
    g_states.clear();
  }
  const auto now = Field<std::int32_t>(world, 0x108);
  for (auto it = g_states.begin(); it != g_states.end();) {
    char* unit = kUnitById(world, it->first);
    if (unit == nullptr) {
      it = g_states.erase(it);
      continue;
    }
    State& state = it->second;
    ++it;
    if (state.rule == nullptr || Shown(unit) != state.rule->clip.id) {
      continue;
    }
    if (state.seek) {
      state.seek = false;
      *reinterpret_cast<float*>(Field<char*>(unit, 0x60) + 0x08) = 0.001f * static_cast<float>(now - state.start);
    }
    if (now < state.start + state.length) {
      *reinterpret_cast<float*>(unit + 0xB0) = 1.0f;  // its own speed, whatever the action would play it at
      continue;
    }
    const Rule* rule = state.rule;
    state.rule = nullptr;
    kShowAnim(unit, rule->to.id, state.variant, nullptr);
  }
}

bool IsFrom(const Rule& rule, std::int32_t anim) {
  for (const Name& from : rule.from) {
    if (from.id >= 0 && from.id == anim) {
      return true;
    }
  }
  return false;
}

}  // namespace

// asked: the clip and its variant, as the game asks for them; changed for the one between. 1: leave what is shown alone. A
// unit at rest asks for its clip in every update, and each time the function shows one, it starts from the beginning.
extern "C" int __stdcall UhcBetweenAnimation(char* unit, std::int32_t* asked) {
  const char* proto = Field<const char*>(unit, 0x5C);
  const char* name = proto == nullptr ? nullptr : Field<const char*>(proto, 0x10);
  const char* world = World();
  if (name == nullptr || world == nullptr) {
    return 0;
  }
  const std::int32_t shown = Shown(unit), now = Field<std::int32_t>(world, 0x108);
  for (Rule& rule : g_rules) {
    if (_stricmp(name, rule.proto.c_str()) != 0) {
      continue;
    }
    Learn(unit, rule);
    const bool walks = IsFrom(rule, asked[0]);
    if (rule.clip.id < 0 || (!walks && asked[0] != rule.to.id)) {
      continue;
    }
    State& state = g_states[Field<std::int32_t>(unit, 0x10)];
    const Rule* under = state.rule != nullptr && now < state.start + state.length ? state.rule : nullptr;
    const bool between = under != nullptr && shown == under->clip.id;
    if (walks) {
      // A clip left before the crossfade into it had ended never showed: the unit has been walking all the time.
      if (!IsFrom(rule, shown) && !(between && now - state.shownAt < kBriefMs)) {
        state.since = now;
      }
      return 0;
    }
    if (between && under == &rule) {
      return 1;
    }
    const bool walked = IsFrom(rule, shown), brief = walked && now - state.since < kBriefMs;
    if (!walked && !between) {
      return 0;
    }
    if ((brief || between) && under == nullptr) {
      return 0;
    }
    const auto length = static_cast<std::int32_t>(1000.0f * kClipLength(unit, rule.clip.id, 0));
    if (length <= 0) {
      return 0;
    }
    std::int32_t gone = 0;
    if (brief || between) {
      gone = static_cast<std::int32_t>(static_cast<std::int64_t>(now - state.start) * length / state.length);
    }
    state.rule = &rule;
    state.variant = asked[1];
    state.length = length;
    state.start = now - gone;
    state.shownAt = now;
    state.seek = gone > 0;
    asked[0] = rule.clip.id;
    asked[1] = 0;
    return 0;
  }
  return 0;
}

namespace uhc {

Outcome ApplyBetweenAnimation(const Config& config) {
  const auto* entries = config.All("betweenAnimation");
  if (entries == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const auto& args : *entries) {
    if (args.size() != 4) {
      Log(L"betweenAnimation: expected <proto> <from>[,<from>...] <to> <clip>");
      return Outcome::kFailed;
    }
    const auto wide = [](const std::string& s) { return std::wstring(s.begin(), s.end()); };
    Rule rule{args[0], {}, {wide(args[2])}, {wide(args[3])}};
    for (std::size_t at = 0; at <= args[1].size();) {
      const std::size_t end = args[1].find(',', at) == std::string::npos ? args[1].size() : args[1].find(',', at);
      if (end > at) {
        rule.from.push_back({wide(args[1].substr(at, end - at))});
      }
      at = end + 1;
    }
    g_rules.push_back(rule);
  }
  if (!VerifyAll("betweenAnimation", {&sites::kUnitById, &sites::kMoveStartResolveAnim, &sites::kBStringFromWide,
                                      &sites::kBStringFree, &sites::kMoveStartShowAnim, &sites::kBetweenClipLength}) ||
      !AddWorldTick(&Tick) ||
      !WriteJmp(sites::kMoveStartShowAnim.va, reinterpret_cast<const void*>(&UhcBetweenAnimationHook), 7)) {
    return Outcome::kFailed;
  }
  for (const Rule& rule : g_rules) {
    Log(L"betweenAnimation: %hs shows %ls before %ls", rule.proto.c_str(), rule.clip.text.c_str(), rule.to.text.c_str());
  }
  return Outcome::kApplied;
}

}  // namespace uhc
