// movingAttack [log]: units with <MovingAttack> fire their ranged attack while they walk.
//
// <MovingAttack damage="0.7" rate="1" tactic="Stagger" effect="pistolshot_right" sound="PistolShot"
// active="1">ActionName</MovingAttack>, everything optional. While the unit carries out a move order (action Move or
// MoveByGroup) it fires at the nearest enemy in range, without stopping. damage= and rate= are shares of the standing
// attack's: 0.5 is half the damage, or half as often. The text names the actions it may fire (comma separated); without
// it, any ranged attack the unit's tactic has. tactic= ties it to one tactic. The Data subtype MovingAttack, with
// field= active, damage or rate, changes it on one player's units; a proto with no tag gets the defaults.
//
// The stock attack is a unit action of its own, so a unit that moves does not attack. This one never takes the unit's
// place: after the world update it calls the projectile launch FUN_00499422 the way the TruckAttack action does
// (0x9EC6B6: no launch data), with a unit action of its own that only holds what the launch reads: the tactics action
// [+4], the unit [+10h], the target [+14h], the targets' list head [+58h]. The choice of the attack for a target is
// stock's (0x489ECC), as in the attack's own update, and so is the list of what a tactic attacks on its own
// (AutoAttackType [tactic+174h]).
//
// The damage of a shot is worked out when it lands, from the tactics action its projectile carries ([+10h], set by the
// launch), and the launch takes no factor (its float argument is never read). So with damage= other than 1 the shot
// carries a copy of that action, with a damage block of its own ([+24h], 8 bytes, the damage first) that has the scaled
// damage. The copy keeps the action's index and name, so the armor, the bonuses and the other keys work as with the original.
//
// The wait between two attacks is the game's: the unit's manager keeps its start and its length ([mgr+0B8h], [+0BCh]),
// written by 0x48FA69 after each shot (it scales the length by the unit's ROF modifier). The key reads it and writes it
// with the same function, so a shot on the move and a standing one wait for each other and a unit gains nothing by
// stopping.
//
// The smoke and the sound of a shot are tags of the attack animation, which does not play here: effect= and sound= name
// them (0x4828E6, 0x4AA24C). They are drawn only for a player who sees the unit and never touch the simulation.
//
// The gesture: a rider is a model attached to the horse's, which shows the unit's animation because its <attach> has
// syncanims. For a shot it gets the attack's animation ([action+58h]) with the function that shows a clip on one model
// (0x4264C3), and the walk again at its end, at the horse's place in the stride. The horse goes on. The game blends the two
// clips over 0.25 s and begins each at its start (ShowFrom moves it), so the rider starts before the shot: when the wait
// is about to end with a target in range, or when one is about to come into range. That look ahead only draws: it never
// fires, and a shot is chosen as without it. A piece whose file has no such animation keeps its walk, so a unit on foot
// has no gesture: its whole body would stop walking. The smoke and sound tags are in the horse's file, so nothing is doubled.
#include <windows.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <map>
#include <memory>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../prototags.h"
#include "../protoswitch.h"
#include "../rofreads.h"
#include "../techsubtypes.h"
#include "../unittypes.h"
#include "../worldtick.h"

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;  // +13Ch world, +140h database, +3C0h the local player
constexpr std::uint32_t kEffectGlobal = 0x00C66240;  // [+0C1A0h] the effect manager
constexpr std::uint8_t kMove = 0x08;
constexpr std::uint8_t kMoveByGroup = 0x09;
constexpr std::uint32_t kRangedLogic = 0x0A;       // bit of [action+64h]
constexpr std::uint32_t kSliceMs = 50;             // a fourth of the unit table is looked at each time
constexpr std::uint32_t kSlices = 4;
constexpr std::uint32_t kMaxRate = 10;
constexpr unsigned kMaxLogLines = 400;
constexpr std::size_t kActionSize = 0xC4;          // of a tactics action (0x5FA5C5)
constexpr std::int32_t kMaxPieces = 16;
constexpr float kGestureFires = 0.43f;             // of the attack's clip, some 1 s long: where its horse's has the shot
constexpr float kGestureLate = 0.35f;              // where it starts when the shot comes with no warning
constexpr std::int32_t kGestureLead = 430;         // ms before the shot, at most; a unit is looked at every 200
constexpr std::int32_t kGestureComing = 300;       // ms, for a target that comes into range
constexpr float kGestureAhead = 1.5f;              // metres out of range: what a horse rides in that time
constexpr float kGestureTo = 0.95f;
constexpr std::uint32_t kGestureMost = 4000;       // ms
constexpr float kMuzzle = 1.0f;                    // metres from the unit's launch height toward the target

enum Value : std::int32_t { kDamage = 0, kRate = 1, kActive = 2 };

using UnitTestFn = bool(__thiscall*)(const char* unit);
using DistanceFn = float(__thiscall*)(const char* unit, const char* target);
using SeeableFn = bool(__thiscall*)(const char* unit, std::int32_t player);
using IsAFn = bool(__thiscall*)(const char* proto, std::int32_t typeId);
using AttackForFn = std::int32_t(__thiscall*)(const char* tactic, const char* attacker, const char* target,
                                              std::int32_t a3, std::int32_t a4, std::int32_t a5, std::int32_t a6,
                                              float range);
using LaunchFn = bool(__thiscall*)(char* unitAction, char* unit, char* target, float unread, std::int32_t flag,
                                   const void* launchData);
using SetWaitFn = void(__thiscall*)(char* manager, std::int32_t ms);
using LaunchOffsetFn = void(__thiscall*)(const char* unit, float* out);
using StringFromFn = void(__thiscall*)(void** string, const wchar_t* text);
using StringFreeFn = void(__thiscall*)(void** string);
using PlayEffectFn = void*(__thiscall*)(void* manager, void* const* name, const float* matrix, float, float, std::int32_t);
using PlaySoundFn = void(__thiscall*)(char* game, const float* position, const char* name, const void* extra);
using XmlAttributeFn = bool(__thiscall*)(const char* node, const char* name, const void** text);
using ShowPartFn = bool(__thiscall*)(char* visual, std::int32_t animation, std::int32_t variant, std::int32_t repeats);
// Granny's own functions, through the exe's import table: the controls that play on a model, and one's place in its clip.
using GrannyModelFn = void*(__stdcall*)(void* instance);
using GrannyNextFn = void*(__stdcall*)(void* binding);
using GrannyClockFn = float(__stdcall*)(void* control);
using GrannySetClockFn = void(__stdcall*)(void* control, float seconds);
constexpr std::uint32_t kControlsBegin = 0x00B8484C, kControlsEnd = 0x00B84850, kControlOf = 0x00B84854,
                        kControlsNext = 0x00B84870, kSetControlClock = 0x00B8486C, kControlClock = 0x00B848A8;
using XmlTextFn = const char*(__thiscall*)(const void* text);
struct IdList {
  std::int32_t* data;
  std::int32_t count;
  std::int32_t capacity;
};
using UnitsNearFn = std::int32_t(__thiscall*)(const char* world, const float* point, float radius, char precise, IdList* out);

const auto kIsSeeable = reinterpret_cast<SeeableFn>(uhc::sites::kUnitIsSeeable.va);
const auto kIsA = reinterpret_cast<IsAFn>(0x0044D7FA);
const auto kAttackFor = reinterpret_cast<AttackForFn>(0x00489ECC);
const auto kLaunch = reinterpret_cast<LaunchFn>(uhc::sites::kShotsLaunch.va);
const auto kSetWait = reinterpret_cast<SetWaitFn>(uhc::sites::kRofDelay.va);
const auto kLaunchOffset = reinterpret_cast<LaunchOffsetFn>(uhc::sites::kMovingAttackLaunchOffset.va);
const auto kPlayEffect = reinterpret_cast<PlayEffectFn>(uhc::sites::kMovingAttackPlayEffect.va);
const auto kPlaySound = reinterpret_cast<PlaySoundFn>(uhc::sites::kMovingAttackPlaySound.va);
const auto kStringFrom = reinterpret_cast<StringFromFn>(uhc::sites::kBStringFromWide.va);
const auto kStringFree = reinterpret_cast<StringFreeFn>(uhc::sites::kBStringFree.va);
const auto kShowPart = reinterpret_cast<ShowPartFn>(uhc::sites::kTowTurnShowPart.va);
const auto kUnitsNear = reinterpret_cast<UnitsNearFn>(uhc::sites::kUnitsNearPoint.va);
const auto kXmlAttribute = reinterpret_cast<XmlAttributeFn>(uhc::sites::kXmlAttribute.va);
const auto kXmlText = reinterpret_cast<XmlTextFn>(uhc::sites::kXmlText.va);
IdList g_found = {nullptr, 0, 0};  // FUN_004A1C55's output, reused

struct Ability {
  std::vector<std::wstring> actions;  // empty: any ranged attack
  std::wstring tactic;
  std::wstring effect;
  std::string sound;
  float damage = 1.0f;
  float rate = 1.0f;
  bool active = true;
  bool gesture = true;
};
const Ability kDefault = [] {
  Ability ability;
  ability.active = false;
  return ability;
}();

std::unordered_map<std::int32_t, Ability> g_tags;  // by proto ID
uhc::ProtoSwitch g_techs;
uhc::ProtoValues g_values;
struct Scaled {  // a tactics action with another damage
  alignas(4) char action[kActionSize];
  alignas(4) char damage[8];
};
// By the original and the factor (two players may have different ones), never freed: a projectile in the air may carry it.
std::map<std::pair<const char*, float>, std::unique_ptr<Scaled>> g_scaled;
struct Gesture {  // a rider that shows its attack while its horse walks
  std::int32_t unit;
  std::int32_t piece;      // its place in the unit's list of attached models
  std::int32_t animation;
  std::uint32_t since;     // game time
};
std::vector<Gesture> g_gestures;
const char* g_world = nullptr;
std::uint32_t g_nextSlice = 0;
bool g_log = false;
unsigned g_lines = 0;

template <typename T>
T Field(const char* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(base + offset);
}

char* Game() { return *reinterpret_cast<char* const*>(kGameGlobal); }

const char* ProtoName(const char* proto) {
  const char* name = Field<const char*>(proto, 0x10);
  return name == nullptr ? "?" : name;
}

char* UnitById(const char* world, std::int32_t id) {
  if (id < 0 || (id & 0x3FFFF) >= Field<std::int32_t>(world, 0x10)) {
    return nullptr;
  }
  char* unit = Field<char* const*>(world, 0x0C)[id & 0x3FFFF];
  return unit != nullptr && Field<std::int32_t>(unit, 0x10) == id ? unit : nullptr;
}

const wchar_t* ActionName(std::int32_t id) {
  const char* database = Field<const char*>(Game(), 0x140);
  return id < 0 || id >= Field<std::int32_t>(database, 0x1FDC) ? nullptr
                                                               : Field<const wchar_t* const*>(database, 0x1FD8)[id];
}

// An action of the unit that the ability may fire: a ranged attack, named by the tag if it names any.
bool MayFire(const char* action, const Ability& ability) {
  if ((Field<std::uint8_t>(Field<const char*>(action, 0x64), kRangedLogic / 8) >> (kRangedLogic % 8) & 1) == 0 ||
      Field<const char*>(action, 0x18) == nullptr || Field<std::int32_t>(action, 0x1C) <= 0 ||
      Field<std::int32_t>(action, 0x34) <= 0) {
    return false;
  }
  if (ability.actions.empty()) {
    return true;
  }
  const wchar_t* name = ActionName(Field<std::int32_t>(action, 4));
  return name != nullptr && std::any_of(ability.actions.begin(), ability.actions.end(), [name](const std::wstring& allowed) {
           return _wcsicmp(allowed.c_str(), name) == 0;
         });
}

float RangeOf(const char* action) { return Field<float>(Field<const char*>(action, 0x18), 8); }

const char* CurrentTactic(const char* unit) {
  const char* tactics = Field<const char*>(Field<const char*>(unit, 0x5C), 0x44);
  const std::int32_t index = Field<std::int32_t>(Field<const char*>(unit, 0x58), 0xA8);
  return index < 0 || index >= Field<std::int32_t>(tactics, 0x14) ? nullptr
                                                                  : Field<const char* const*>(tactics, 0x10)[index];
}

const wchar_t* TacticName(const char* tactic) {
  const char* database = Field<const char*>(Game(), 0x140);
  const std::int32_t id = Field<std::int32_t>(tactic, 8);
  return id < 0 || id >= Field<std::int32_t>(database, 0x1FF4) ? nullptr
                                                               : Field<const wchar_t* const*>(database, 0x1FF0)[id];
}

// The smoke and the sound: at the height the shot leaves from and toward the target, or, of a rider that shows its attack,
// at the end of its weapon, which points where the horse goes. The shot itself leaves lower, from the horse's middle.
constexpr float kRiderWeapon[2] = {3.1f, 1.9f};  // metres up and ahead
void Show(char* unit, const char* target, const Ability& ability, bool gesture) {
  char* game = Game();
  if ((ability.effect.empty() && ability.sound.empty()) || !kIsSeeable(unit, Field<std::int32_t>(game, 0x3C0))) {
    return;
  }
  float offset[3] = {};
  kLaunchOffset(unit, offset);
  float x = gesture ? Field<float>(unit, 0x20) : Field<float>(target, 0x14) - Field<float>(unit, 0x14);
  float z = gesture ? Field<float>(unit, 0x28) : Field<float>(target, 0x1C) - Field<float>(unit, 0x1C);
  const float length = std::sqrt(x * x + z * z);
  x = length > 0.01f ? x / length : 0.0f;
  z = length > 0.01f ? z / length : 1.0f;
  const float ahead = gesture ? kRiderWeapon[1] : kMuzzle;
  const float up = gesture ? (std::max)(offset[1], kRiderWeapon[0]) : offset[1];
  const float point[3] = {Field<float>(unit, 0x14) + offset[0] + x * ahead, Field<float>(unit, 0x18) + up,
                          Field<float>(unit, 0x1C) + offset[2] + z * ahead};
  if (!ability.effect.empty()) {
    const float matrix[12] = {z, 0.0f, x, point[0], 0.0f, 1.0f, 0.0f, point[1], -x, 0.0f, z, point[2]};
    void* name = nullptr;
    kStringFrom(&name, ability.effect.c_str());
    void* manager = *reinterpret_cast<void* const*>(*reinterpret_cast<const char* const*>(kEffectGlobal) + 0xC1A0);
    kPlayEffect(manager, &name, matrix, 0.0f, 1.0f, 0);
    kStringFree(&name);
  }
  if (!ability.sound.empty()) {
    kPlaySound(game, point, ability.sound.c_str(), nullptr);
  }
}

std::int32_t ShownAnimation(const char* visual) {
  const char* shown = visual == nullptr ? nullptr : Field<const char*>(visual, 0);
  return shown == nullptr ? -1 : Field<std::int32_t>(shown, 0x14);
}

char* Piece(const char* visual, std::int32_t index) {
  char* const* pieces = visual == nullptr ? nullptr : Field<char* const*>(visual, 0x24);
  return pieces == nullptr || index >= Field<std::int32_t>(visual, 0x28) ? nullptr : pieces[index];
}

template <typename Fn>
Fn Import(std::uint32_t slot) { return *reinterpret_cast<Fn const*>(slot); }

std::vector<void*> Controls(const char* visual) {
  std::vector<void*> controls;
  const char* part = visual == nullptr ? nullptr : Field<const char*>(visual, 0x1C);
  void* instance = part == nullptr ? nullptr : Field<void*>(part, 0x24);
  if (instance == nullptr) {
    return controls;
  }
  void* const end = Import<GrannyModelFn>(kControlsEnd)(instance);
  for (void* binding = Import<GrannyModelFn>(kControlsBegin)(instance); binding != end && controls.size() < 16;
       binding = Import<GrannyNextFn>(kControlsNext)(binding)) {
    controls.push_back(Import<GrannyNextFn>(kControlOf)(binding));
  }
  return controls;
}

// Shows a clip on one model from that second of it. The game begins every clip at its start: [visual+8] is only what it
// counts for the tags, and the pose follows the control's own clock.
bool ShowFrom(char* piece, std::int32_t animation, std::int32_t repeats, float seconds, float clock) {
  const std::vector<void*> before = Controls(piece);
  if (!kShowPart(piece, animation, 0, repeats)) {
    return false;
  }
  for (void* control : Controls(piece)) {
    if (std::find(before.begin(), before.end(), control) == before.end()) {
      if (g_log && g_lines < kMaxLogLines) {
        ++g_lines;
        uhc::Log(L"movingAttack: animation %d: the clip was at %.2f s, set to %.2f", animation,
                 static_cast<double>(Import<GrannyClockFn>(kControlClock)(control)), static_cast<double>(seconds));
      }
      Import<GrannySetClockFn>(kSetControlClock)(control, seconds);
    }
  }
  *reinterpret_cast<float*>(piece + 8) = clock;
  return true;
}

// Where the newest clip of a model is, in seconds.
float ClipSeconds(const char* visual, float otherwise) {
  const std::vector<void*> controls = Controls(visual);
  return controls.empty() ? otherwise : Import<GrannyClockFn>(kControlClock)(controls.back());
}

bool InGesture(std::int32_t unit) {
  return std::any_of(g_gestures.begin(), g_gestures.end(), [unit](const Gesture& gesture) { return gesture.unit == unit; });
}

// The riders of the unit begin their attack, from that part of the clip.
void StartGesture(const char* unit, const char* action, std::uint32_t now, float from) {
  const char* visual = Field<const char*>(unit, 0x60);
  const std::int32_t walk = ShownAnimation(visual);
  const std::int32_t attack = Field<std::int32_t>(action, 0x58);
  if (walk < 0 || attack < 0 || attack == walk || !kIsSeeable(unit, Field<std::int32_t>(Game(), 0x3C0))) {
    return;
  }
  const std::int32_t id = Field<std::int32_t>(unit, 0x10);
  for (std::int32_t i = 0; i < (std::min)(Field<std::int32_t>(visual, 0x28), kMaxPieces); ++i) {
    char* piece = Piece(visual, i);
    if (ShownAnimation(piece) != walk || !ShowFrom(piece, attack, 0, from, from)) {
      continue;  // a piece that does not follow the unit's animation, or has no attack
    }
    g_gestures.push_back({id, i, attack, now});
    if (g_log && g_lines < kMaxLogLines) {
      ++g_lines;
      uhc::Log(L"movingAttack: %.2f s: the rider of unit %d (piece %d) shows its attack, animation %d", now / 1000.0, id, i, attack);
    }
  }
}

// The riders whose attack is over take their horse's animation again. One whose unit did something else meanwhile has
// it already: the game sets it with the horse's.
void EndGestures(const char* world, std::uint32_t now) {
  for (std::size_t k = 0; k < g_gestures.size();) {
    const Gesture& gesture = g_gestures[k];
    const char* unit = UnitById(world, gesture.unit);
    const char* visual = unit == nullptr ? nullptr : Field<const char*>(unit, 0x60);
    char* piece = Piece(visual, gesture.piece);
    const bool shows = ShownAnimation(piece) == gesture.animation;
    if (shows && now - gesture.since < kGestureMost && Field<float>(piece, 8) < kGestureTo) {
      ++k;
      continue;
    }
    const std::int32_t walk = ShownAnimation(visual);
    if (g_log && g_lines < kMaxLogLines) {
      ++g_lines;
      uhc::Log(L"movingAttack: %.2f s: the rider of unit %d ends after %u ms, clock %.2f%ls", now / 1000.0, gesture.unit,
               now - gesture.since, piece == nullptr ? 0.0 : static_cast<double>(Field<float>(piece, 8)),
               shows ? L"" : L", another animation took over");
    }
    if (shows && walk >= 0 && walk != gesture.animation) {
      const float clock = Field<float>(visual, 8);
      ShowFrom(piece, walk, Field<std::uint8_t>(visual, 0x10), ClipSeconds(visual, clock), clock);
    }
    g_gestures[k] = g_gestures.back();
    g_gestures.pop_back();
  }
}

char* WithDamage(char* action, float factor) {
  const char* info = Field<const char*>(action, 0x24);
  if (factor == 1.0f || info == nullptr) {
    return action;
  }
  std::unique_ptr<Scaled>& scaled = g_scaled[{action, factor}];
  if (scaled == nullptr) {
    scaled = std::make_unique<Scaled>();
  }
  std::memcpy(scaled->action, action, kActionSize);
  std::memcpy(scaled->damage, info, sizeof(scaled->damage));
  *reinterpret_cast<float*>(scaled->damage) *= factor;
  *reinterpret_cast<char**>(scaled->action + 0x24) = scaled->damage;
  *reinterpret_cast<float*>(scaled->action + 0x74) *= factor;  // the most a hit can do, 0 without a limit (FUN_0048649F)
  return scaled->action;
}

void Look(const char* world, char* unit, std::uint32_t now) {
  const char* proto = Field<const char*>(unit, 0x5C);
  char* manager = Field<char*>(unit, 0x58);
  if (proto == nullptr || manager == nullptr) {
    return;
  }
  const char* current = Field<const char*>(manager, 0x24);
  if (current == nullptr || (Field<std::uint8_t>(current, 0x60) != kMove && Field<std::uint8_t>(current, 0x60) != kMoveByGroup)) {
    return;
  }
  const auto tag = g_tags.find(Field<std::int32_t>(proto, 8));
  const Ability& ability = tag == g_tags.end() ? kDefault : tag->second;
  const char* set = Field<const char*>(proto, 0x44);
  const char* player = Field<const char*>(unit, 0x44);
  if (!g_techs.On(proto, ability.active) || set == nullptr || player == nullptr || !(Field<float>(unit, 0x64) > 0.0f)) {
    return;
  }
  const std::uint32_t waited = now - Field<std::uint32_t>(manager, 0xB8);
  const std::uint32_t wait = static_cast<std::uint32_t>((std::max)(Field<std::int32_t>(manager, 0xBC), 0));
  const std::int32_t left = waited < wait ? static_cast<std::int32_t>(wait - waited) : 0;
  const char* visual = Field<const char*>(unit, 0x60);
  const bool gesture = ability.gesture && visual != nullptr && Field<std::int32_t>(visual, 0x28) > 0 &&
                       !InGesture(Field<std::int32_t>(unit, 0x10));
  if (left > 0 && (!gesture || left > kGestureLead)) {
    return;
  }
  const char* tactic = CurrentTactic(unit);
  if (tactic == nullptr) {
    return;
  }
  if (!ability.tactic.empty()) {
    const wchar_t* name = TacticName(tactic);
    if (name == nullptr || _wcsicmp(name, ability.tactic.c_str()) != 0) {
      return;
    }
  }
  char* const* actions = Field<char* const*>(set, 0x1C);
  const std::int32_t actionCount = Field<std::int32_t>(set, 0x20);
  float reach = 0.0f;
  for (std::int32_t i = 0; i < actionCount; ++i) {
    if (MayFire(actions[i], ability)) {
      reach = (std::max)(reach, RangeOf(actions[i]));
    }
  }
  if (!(reach > 0.0f)) {
    return;
  }
  const std::int32_t wanted = Field<std::int32_t>(tactic, 0x174);  // AutoAttackType
  const float ahead = gesture ? kGestureAhead : 0.0f;
  g_found.count = 0;
  kUnitsNear(world, reinterpret_cast<const float*>(unit + 0x14), reach + ahead, 1, &g_found);
  char* best = nullptr;
  char* bestAction = nullptr;
  float nearest = 0.0f;
  const char* soon = nullptr;  // the attack its rider gets ready, only drawn: it depends on what this PC's player sees
  float soonest = 0.0f;
  for (std::int32_t i = 0; i < g_found.count; ++i) {
    char* other = UnitById(world, g_found.data[i]);
    const char* owner = other == nullptr ? nullptr : Field<const char*>(other, 0x44);
    const std::int32_t enemy = owner == nullptr ? 0 : Field<std::int32_t>(owner, 0);
    const char* otherProto = other == nullptr ? nullptr : Field<const char*>(other, 0x5C);
    if (enemy <= 0 || enemy >= 16 || Field<std::int32_t>(player, 0x1D4 + 4 * enemy) != 2 || otherProto == nullptr ||
        wanted < 0 || !kIsA(otherProto, wanted) || !(*reinterpret_cast<UnitTestFn const* const*>(other))[0xA4 / 4](other)) {
      continue;
    }
    const float distance = (*reinterpret_cast<DistanceFn const* const*>(unit))[0xBC / 4](unit, other);
    if (gesture && (left > 0 || distance > reach) && (soon == nullptr || distance < soonest) &&
        kIsSeeable(other, Field<std::int32_t>(player, 0))) {
      for (std::int32_t a = 0; a < actionCount; ++a) {
        if (MayFire(actions[a], ability) && distance <= RangeOf(actions[a]) + (left > 0 ? 0.0f : ahead)) {
          soon = actions[a];
          soonest = distance;
          break;
        }
      }
    }
    if (left > 0 || distance > reach || (best != nullptr && (distance > nearest || (distance == nearest && Field<std::int32_t>(other, 0x10) >
                                                                                                    Field<std::int32_t>(best, 0x10)))) ||
        !kIsSeeable(other, Field<std::int32_t>(player, 0))) {
      continue;
    }
    const std::int32_t attack = kAttackFor(tactic, unit, other, 1, 1, 0, 0, reach);
    for (std::int32_t a = 0; attack >= 0 && a < actionCount; ++a) {
      if (Field<std::int32_t>(actions[a], 0) == attack) {  // its own index, not its name's
        if (MayFire(actions[a], ability) && distance <= RangeOf(actions[a])) {
          best = other;
          bestAction = actions[a];
          nearest = distance;
        }
        break;
      }
    }
  }
  if (best == nullptr) {
    if (soon != nullptr) {
      StartGesture(unit, soon, now, kGestureFires - static_cast<float>(left > 0 ? left : kGestureComing) / 1000.0f);
    }
    return;
  }
  alignas(4) char shooter[0x100] = {};
  *reinterpret_cast<char**>(shooter + 4) = bestAction;
  *reinterpret_cast<std::int32_t*>(shooter + 8) = -1;
  *reinterpret_cast<char**>(shooter + 0x10) = unit;
  *reinterpret_cast<std::int32_t*>(shooter + 0x14) = Field<std::int32_t>(best, 0x10);
  *reinterpret_cast<std::int32_t*>(shooter + 0x58) = -1;
  const float damage = (std::max)(g_values.Get(proto, kDamage, ability.damage), 0.0f);
  const float rate = (std::clamp)(g_values.Get(proto, kRate, ability.rate), 0.01f, static_cast<float>(kMaxRate));
  const std::int32_t rof = static_cast<std::int32_t>(
      static_cast<float>(uhc::FilterRof(shooter, Field<std::int32_t>(bestAction, 0x34), uhc::RofRead::kNoShotA)) / rate + 0.5f);
  *reinterpret_cast<char**>(shooter + 4) = WithDamage(bestAction, damage);
  if (!kLaunch(shooter, unit, best, 1.0f, 0, nullptr)) {
    return;
  }
  kSetWait(manager, (std::max)(rof, 1));
  if (gesture) {
    StartGesture(unit, bestAction, now, kGestureLate);
  }
  Show(unit, best, ability, InGesture(Field<std::int32_t>(unit, 0x10)));  // begun just now, or before the wait ended
  if (g_log && g_lines < kMaxLogLines) {
    ++g_lines;
    const wchar_t* name = ActionName(Field<std::int32_t>(bestAction, 4));
    uhc::Log(L"movingAttack: %.2f s: unit %d (%hs) of player %d fires %ls at unit %d, %.1f m away; next in %d ms", now / 1000.0,
             Field<std::int32_t>(unit, 0x10), ProtoName(proto), Field<std::int32_t>(player, 0), name == nullptr ? L"?" : name,
             Field<std::int32_t>(best, 0x10), static_cast<double>(nearest), rof);
  }
}

void Tick(char* world, std::int32_t) {
  if ((g_tags.empty() && g_techs.Empty()) || world != Field<const char*>(Game(), 0x13C)) {
    return;
  }
  const std::uint32_t now = Field<std::uint32_t>(world, 0x108);
  const std::uint32_t last = now / kSliceMs;
  if (world != g_world || last + 1 < g_nextSlice || last > g_nextSlice + kSlices) {
    g_world = world;
    g_nextSlice = last;
    g_gestures.clear();
  }
  if (!g_gestures.empty()) {
    EndGestures(world, now);
  }
  for (; g_nextSlice <= last; ++g_nextSlice) {
    for (std::int32_t i = static_cast<std::int32_t>(g_nextSlice % kSlices); i < Field<std::int32_t>(world, 0x10); i += kSlices) {
      if (char* unit = Field<char* const*>(world, 0x0C)[i]) {
        Look(world, unit, now);
      }
    }
  }
}

void Reset(char*) {
  g_tags.clear();
  g_techs.Clear();
  g_values.Clear();
}

const char* Attribute(const char* node, const char* name) {
  const void* text = nullptr;
  return kXmlAttribute(node, name, &text) && text != nullptr ? kXmlText(text) : nullptr;
}

std::wstring Wide(const char* text) { return std::wstring(text, text + std::char_traits<char>::length(text)); }

bool Number(const char* node, const char* name, float* out) {
  const char* text = Attribute(node, name);
  if (text == nullptr) {
    return true;
  }
  char* end = nullptr;
  const double value = std::strtod(text, &end);
  if (end == text || *end != '\0' || !(value >= 0.0) || value > 100.0) {
    return false;
  }
  *out = static_cast<float>(value);
  return true;
}

bool __cdecl ReadTag(void*, const char* node, char* proto) {
  Ability ability;
  float active = 1.0f;
  float gesture = 1.0f;
  if (!Number(node, "damage", &ability.damage) || !Number(node, "rate", &ability.rate) || !(ability.rate > 0.0f) ||
      !Number(node, "active", &active) || !Number(node, "gesture", &gesture)) {
    uhc::Log(L"movingAttack: proto %hs: damage=, rate=, active= and gesture= are numbers from 0 to 100, and rate= is above 0; the tag is "
             L"ignored", ProtoName(proto));
    return true;
  }
  ability.active = active > 0.0f;
  ability.gesture = gesture > 0.0f;
  if (const char* text = Attribute(node, "tactic")) {
    ability.tactic = Wide(text);
  }
  if (const char* text = Attribute(node, "effect")) {
    ability.effect = Wide(text);
  }
  if (const char* text = Attribute(node, "sound")) {
    ability.sound = text;
  }
  const wchar_t* text = Field<const wchar_t*>(node, 0x14);
  std::wstring name;
  for (const wchar_t* c = text == nullptr ? L"" : text;; ++c) {
    if (*c == L',' || *c == L'\0') {
      if (!name.empty()) {
        ability.actions.push_back(name);
      }
      name.clear();
      if (*c == L'\0') {
        break;
      }
    } else if (!iswspace(*c)) {
      name.push_back(*c);
    }
  }
  if (g_log) {
    uhc::Log(L"movingAttack: proto %hs fires while it moves: damage x%g, rate x%g%ls", ProtoName(proto),
             static_cast<double>(ability.damage), static_cast<double>(ability.rate),
             ability.active ? L"" : L", off until a tech turns it on");
  }
  g_tags[Field<std::int32_t>(proto, 8)] = std::move(ability);
  return true;
}

bool ParseEffect(void*, char* effect, const char* node) {
  const char* field = Attribute(node, "field");
  std::int32_t value = kActive;
  if (field != nullptr && _stricmp(field, "active") != 0) {
    if (_stricmp(field, "damage") == 0) {
      value = kDamage;
    } else if (_stricmp(field, "rate") == 0) {
      value = kRate;
    } else {
      uhc::Log(L"movingAttack: a tech effect has field=\"%hs\", not active, damage or rate; effect dropped", field);
      return false;
    }
  }
  *reinterpret_cast<std::int32_t*>(effect + 0x10) = value;
  return true;
}

void ChangeByTech(char* proto, const char* base, std::int32_t field, float amount, std::uint8_t relativity, bool unapply) {
  const auto tag = g_tags.find(Field<std::int32_t>(base, 8));
  const Ability& ability = tag == g_tags.end() ? kDefault : tag->second;
  float now = 0.0f;
  if (field == kActive) {
    now = g_techs.Change(proto, ability.active, amount, relativity, unapply) ? 1.0f : 0.0f;
  } else {
    now = g_values.Change(proto, field, field == kDamage ? ability.damage : ability.rate, amount, relativity, unapply);
  }
  if (g_log && g_lines < kMaxLogLines) {
    ++g_lines;
    uhc::Log(L"movingAttack: a tech sets %ls of a player's %hs to %g",
             field == kActive ? L"active" : field == kDamage ? L"damage" : L"rate", ProtoName(proto), static_cast<double>(now));
  }
}

}  // namespace

namespace uhc {

Outcome ApplyMovingAttack(const Config& config) {
  const Config::Args* args = config.First("movingAttack");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") != 0) {
      Log(L"movingAttack: unexpected argument %hs (only \"log\"); feature not applied", arg.c_str());
      return Outcome::kFailed;
    }
    g_log = true;
  }
  if (!VerifyAll("movingAttack", {&sites::kUnitsNearPoint, &sites::kXmlAttribute, &sites::kXmlText, &sites::kEffectValueApply,
                                  &sites::kBStringFromWide, &sites::kBStringFree, &sites::kShotsLaunch,
                                  &sites::kRofDelay, &sites::kUnitIsSeeable, &sites::kMovingAttackLaunchOffset,
                                  &sites::kMovingAttackPlayEffect, &sites::kMovingAttackPlaySound, &sites::kTowTurnShowPart}) ||
      !OnDatabaseLoad(&Reset) || !AddProtoTagHandler("MovingAttack", &ReadTag) ||
      !AddTechProtoSubtype("MovingAttack", &ParseEffect, &ChangeByTech) || !AddWorldTick(&Tick)) {
    return Outcome::kFailed;
  }
  Log(L"movingAttack: units with <MovingAttack> fire while they move (Data subtype MovingAttack; multiplayer unverified)");
  return Outcome::kApplied;
}

}  // namespace uhc
