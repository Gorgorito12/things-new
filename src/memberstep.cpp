// The shared hook on the step of a group's member: see memberstep.h. The hooks: hooks/memberstep_hooks.asm.
#include "memberstep.h"

#include "generated/sites.h"
#include "patch.h"

extern "C" {
void UhcMemberStepHook();
void UhcMemberStepAheadHook();
}

namespace {

constexpr int kMost = 4;
uhc::MemberStep g_steps[kMost];
int g_count = 0;

}  // namespace

extern "C" void __stdcall UhcMemberStep(const char* group, char* unit, float* way, float* pace, const char* place) {
  for (int i = 0; i < g_count; ++i) {
    g_steps[i](group, unit, way, pace, place);
  }
}

namespace uhc {

bool AddMemberStep(const char* feature, MemberStep step) {
  if (g_count == kMost) {
    return false;
  }
  if (g_count == 0 &&
      (!VerifyAll(feature, {&sites::kTowTurnPace, &sites::kTowTurnAheadPace}) ||
       !WriteJmp(sites::kTowTurnPace.va, reinterpret_cast<const void*>(&UhcMemberStepHook), 6) ||
       !WriteJmp(sites::kTowTurnAheadPace.va, reinterpret_cast<const void*>(&UhcMemberStepAheadHook), 6))) {
    return false;
  }
  g_steps[g_count++] = step;
  return true;
}

}  // namespace uhc
