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

constexpr float kPi = 3.141592654f, kTwoPi = 2*kPi;
constexpr float kSwing = kPi/2/1000;  // a ms, once it moves on: the horse comes round at a trot

struct Transform {
  std::uint32_t flags;
  float position[3], rotation[4], scale[9];
};
struct Bones {
  int hold = -1, dome = -1;
};

using SourceFn = const char*(__stdcall*)(const void* instance);
using FindFn = int(__stdcall*)(const void* skeleton, const char* name, int* index);
using LocalFn = Transform*(__stdcall*)(void* pose, int bone);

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
  if (added) it->second = {Find(skeleton, "bone_hold"), Find(skeleton, "bone_dome")};
  const Bones& b = it->second;
  return b.hold >= 0 && b.dome >= 0 ? &b : nullptr;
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

// The clip's pose, before it is drawn or anything asks for a bone. The turret's own turn in the clip, from none (in tow)
// to half round (ready to fire), says how far it has gone from where it looked to the unit's target.
void Pose(void* instance, int first, int count, void* pose) {
  if (g_active.empty() || first != 0 || !pose) return;
  const auto it = g_active.find(instance);
  const Bones* b = it == g_active.end() ? nullptr : BonesOf(instance);
  if (!b || std::max(b->hold, b->dome) >= count) return;
  Stand& s = *it->second;
  Transform *hold = g_local(pose, b->hold), *dome = g_local(pose, b->dome);
  if (!hold || !dome) return;
  const float ready = std::clamp(std::abs(Yaw(*dome))/kPi, 0.f, 1.f), target = kPi - s.off;
  const float way = std::remainder(target-s.aim, kTwoPi);
  s.way = ready < .001f || ready > .999f ? way : s.way + std::remainder(way-s.way, kTwoPi);  // not across to the other way
  if (s.off != 0) SetYaw(*hold, s.off);
  SetYaw(*dome, s.aim + s.way*ready);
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
  if (d.ms < 0) {
    s.off = 0;
    s.aim = d.hitched ? 0.f : kPi;
    s.placed = !d.hitched;
    return 0;
  }
  const float held = s.off;
  if (!d.hitched || d.changing) {
    s.placed = true;
  } else if (d.moves) {
    s.placed = false;
  }
  if (s.placed) {
    s.off = std::remainder(s.off-d.turn, kTwoPi);
  } else {
    const float swing = kSwing*float(d.ms);
    s.off -= std::clamp(s.off, -swing, swing);
  }
  if (!d.hitched && !d.changing) s.aim = std::remainder(kPi-s.off, kTwoPi);
  static bool told = false;
  if (!told && !d.hitched && std::abs(s.off) > .1f) {
    told = true;
    Log(L"towBend: the carriage of unit %d stays as it stopped", Field<int>(unit, 0x10));
  }
  return d.hitched ? s.off-held : 0.f;
}

}  // namespace uhc::towbend
