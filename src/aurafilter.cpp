#include "aurafilter.h"

#include <cstddef>

#include "generated/sites.h"
#include "log.h"
#include "patch.h"

extern "C" void UhcAuraFilterHook();  // hooks/aurafilter_hooks.asm

namespace {

using FilterFn = bool(__thiscall*)(const char* action, const char* target);
const auto kFilter = reinterpret_cast<FilterFn>(0x009D0238);

constexpr std::size_t kMaxFilters = 4;
uhc::AuraFilter g_filters[kMaxFilters] = {};
std::size_t g_filterCount = 0;

}  // namespace

// Instead of the filter 0x9D0238, at its one call 0x9D0633.
extern "C" bool __stdcall UhcAuraFilter(const char* action, const char* target) {
  bool accepted = kFilter(action, target);
  for (std::size_t i = 0; i < g_filterCount; ++i) {
    accepted = g_filters[i](action, target, accepted);
  }
  return accepted;
}

namespace uhc {

bool AddAuraFilter(AuraFilter filter) {
  if (g_filterCount == kMaxFilters) {
    Log(L"aura filter: more than %u filters", static_cast<unsigned>(kMaxFilters));
    return false;
  }
  if (g_filterCount == 0 &&
      (!VerifyAll("aura filter", {&sites::kAuraFilterCall, &sites::kAuraFilter}) ||
       !WriteCall(sites::kAuraFilterCall.va, reinterpret_cast<const void*>(&UhcAuraFilterHook)))) {
    return false;
  }
  g_filters[g_filterCount++] = filter;
  return true;
}

}  // namespace uhc
