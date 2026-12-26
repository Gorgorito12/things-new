#include "towstand.h"

#include <Windows.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <unordered_map>

#include "../generated/sites.h"
#include "../grannyhooks.h"
#include "../log.h"

namespace {

using uhc::towbend::Stand;

constexpr float kPi = 3.141592654f, kTwoPi = 2*kPi, kDegree = kPi/180;
constexpr float kSwing = 60*kDegree/1000;       // a ms: the team goes round at a trot
constexpr float kNear = 2*kDegree;              // the clip moves the axle at its own pace: this far behind is none
constexpr float kFrom = 12*kDegree, kTo = 52*kDegree;  // the team beside the bed, seen from the turret
constexpr float kBeside = 30*kDegree;           // the axle turned as much: the team stands beside the bed
constexpr int kTurretFirst = 900, kOwnSteps = 3300;  // ms of the way back into tow: the horse's steps in its own clip
constexpr int kWalk = 13;                       // the animation Walk
constexpr int kUnseen = 300;                    // ms

struct Transform {
  std::uint32_t flags;
  float position[3], rotation[4], scale[9];
};
struct Bones {
  int hold = -1, dome = -1, fore = -1;
};

using SetAnimFn = bool(__thiscall*)(char* visual, int animation, int variant, bool);
using SourceFn = const char*(__stdcall*)(const void* instance);
using FindFn = int(__stdcall*)(const void* skeleton, const char* name, int* index);
using LocalFn = Transform*(__stdcall*)(void* pose, int bone);

const auto kSetAnim = reinterpret_cast<SetAnimFn>(uhc::sites::kVisualSetAnim.va);
SourceFn g_source = nullptr;
FindFn g_find = nullptr;
LocalFn g_local = nullptr;

std::unordered_map<const void*, Bones> g_bones;    // by skeleton
std::unordered_map<const void*, Stand*> g_active;  // by the model's instance, built again at every tick

template <class T>
T Field(const void* object, std::size_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(object) + offset);
}

int Find(const void* skeleton, const char* name) {
  int index = -1;
  if (!g_find(skeleton, name, &index) || index < 0 || index >= Field<int>(skeleton, 4)) return -1;
  // It also answers for a name the skeleton lacks: look at the bone's own (156 bytes a bone).
  const char* own = Field<const char*>(Field<const char*>(skeleton, 8), index*156u);
  return own && _stricmp(own, name) == 0 ? index : -1;
}

const Bones* BonesOf(const void* instance) {
  const char* model = g_source(instance);
  const auto* skeleton = model ? Field<const void*>(model, 4) : nullptr;
  if (!skeleton) return nullptr;
  const auto [it, added] = g_bones.try_emplace(skeleton);
  if (added) it->second = {Find(skeleton, "bone_hold"), Find(skeleton, "bone_dome"), Find(skeleton, "bone_fore")};
  const Bones& b = it->second;
  return b.hold >= 0 && b.dome >= 0 && b.fore >= 0 ? &b : nullptr;
}

float Yaw(const Transform& t) {
  return t.flags & 2 ? std::remainder(2*std::atan2(t.rotation[1], t.rotation[3]), kTwoPi) : 0.f;
}

void SetYaw(Transform& t, float yaw) {
  t.rotation[0] = t.rotation[2] = 0;
  t.rotation[1] = std::sin(yaw/2);
  t.rotation[3] = std::cos(yaw/2);
  t.flags |= 2;
}

// The clip's pose, before it is drawn or anything asks for a bone. The turret's own turn in the clip, from half round
// (ready to fire) to none (in tow), says how much of the carriage's heading is its own.
void Pose(void* instance, int first, int count, void* pose) {
  if (g_active.empty() || first != 0 || !pose) return;
  const auto it = g_active.find(instance);
  const Bones* b = it == g_active.end() ? nullptr : BonesOf(instance);
  if (!b || std::max({b->hold, b->dome, b->fore}) >= count) return;
  Stand& s = *it->second;
  Transform *hold = g_local(pose, b->hold), *dome = g_local(pose, b->dome), *fore = g_local(pose, b->fore);
  if (!hold || !dome || !fore) return;
  s.baked = Yaw(*fore);
  if (s.sampled < 0 || s.now < s.sampled || s.now-s.sampled > kUnseen) s.aside = s.baked;
  s.sampled = s.now;
  if (std::abs(s.aside-s.baked) > kNear) SetYaw(*fore, s.aside);
  const float turned = Yaw(*dome), own = std::clamp(1-std::abs(turned)/kPi, 0.f, 1.f);
  if (own < .001f) {
    s.laps = s.off < 0 ? kTwoPi : 0.f;  // it goes back to the carriage the shorter way
  } else if (own > .999f) {
    s.laps = 0;
  }
  if (s.off == 0 && s.laps == 0) return;
  SetYaw(*hold, s.off);
  SetYaw(*dome, turned + (s.off+s.laps)*own - s.off);
}

// The team walks while the carriage's front goes round, and then does what the piece does.
void Walk(Stand& s, char* visual, bool on) {
  const auto* model = Field<const char*>(visual, 0);
  const auto* attached = Field<char* const*>(visual, 0x24);
  char* team = Field<int>(visual, 0x28) > 0 && attached ? attached[0] : nullptr;
  const auto* its = team ? Field<const char*>(team, 0) : nullptr;
  if (!model || !its) return;
  if (on && Field<int>(its, 0x14) != kWalk) {
    kSetAnim(team, kWalk, 0, true);
  } else if (!on && s.walks) {
    kSetAnim(team, Field<int>(model, 0x14), 0, true);
  }
  s.walks = on;
}

}  // namespace

namespace uhc::towbend {

bool PrepareStands() {
  constexpr char key[] = "towBend";
  g_source = reinterpret_cast<SourceFn>(GrannyExport("_GrannyGetSourceModel@4", key));
  g_find = reinterpret_cast<FindFn>(GrannyExport("_GrannyFindBoneByName@12", key));
  g_local = reinterpret_cast<LocalFn>(GrannyExport("_GrannyGetLocalPoseTransform@8", key));
  return g_source && g_find && g_local && AddGrannySampleObserver(&Pose, key);
}

void ClearStands(bool newWorld) {
  g_active.clear();
  if (newWorld) g_bones.clear();
}

float Hold(Stand& s, char* unit, const Doing* doing) {
  auto* visual = Field<char*>(unit, 0x60);
  const auto* node = visual ? Field<const char*>(visual, 0x1C) : nullptr;
  auto* instance = node && Field<std::uint32_t>(node, 0) == 0x00B964A0 ? Field<void*>(node, 0x24) : nullptr;
  s.has = instance && BonesOf(instance);
  if (!s.has) return 0;
  g_active[instance] = &s;
  if (!doing) return 0;
  const Doing& d = *doing;
  s.now = d.now;
  if (d.ms < 0) {
    s.off = 0;
    s.since = s.still = 0;
    s.avoids = false;
    return 0;
  }
  const float swing = kSwing*float(d.ms);
  s.still = std::abs(d.turn) > .0003f*float(d.ms) ? 0 : s.still+d.ms;
  s.since = d.changing ? s.since+d.ms : 0;
  if (!d.hitched) s.off = std::remainder(s.off-d.turn, kTwoPi);
  const float held = s.off;
  const bool back = d.changing && !d.hitched;
  if (d.hitched || d.moves || (back && s.since > kTurretFirst)) {
    s.off -= std::clamp(s.off, -swing, swing);
    s.avoids = false;
  } else if (!back) {
    const float side = std::copysign(1.f, s.aside), over = -s.off*side;  // the turret's way, from the carriage's front
    const float margin = s.avoids ? 0.f : 3*kDegree;
    s.avoids = std::abs(s.aside) > kBeside && over > kFrom+margin && over < kTo-margin && (s.avoids || s.still > 200);
    if (s.avoids) s.off += over < (kFrom+kTo)/2 ? side*swing : -side*swing;
  }
  // The axle turns no faster than the team goes. On the way back into tow it does not first go aside again.
  const float gap = s.baked-s.aside;
  if (!back || std::abs(s.aside) > std::abs(s.baked)) s.aside += std::abs(gap) < kNear ? gap : std::clamp(gap, -swing, swing);
  const bool round = s.off != held && (s.walks || s.avoids || std::abs(s.off) > .1f);
  const bool steps = !d.moves && (round || (!d.changing && std::abs(s.baked-s.aside) > kNear));
  Walk(s, visual, steps && !(d.changing && s.since < kOwnSteps));
  static bool told = false;
  if (!told && !d.hitched && std::abs(s.off) > .1f) {
    told = true;
    Log(L"towBend: the carriage of unit %d stays as it stopped", Field<int>(unit, 0x10));
  }
  return d.hitched ? s.off-held : 0.f;
}

}  // namespace uhc::towbend
