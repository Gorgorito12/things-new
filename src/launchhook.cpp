#include "launchhook.h"

#include <cstddef>
#include <cstdint>

#include "generated/sites.h"
#include "log.h"
#include "patch.h"

extern "C" {
void UhcLaunchHook();  // hooks/launchhook_hooks.asm
// Above 0 while at least one gate is on; otherwise the hook goes straight to stock FUN_00499422.
std::int32_t g_uhcLaunchHookActive = 0;
}

namespace {

constexpr std::size_t kMaxObservers = 4;
constexpr std::size_t kMaxGates = 4;

using StockLaunchFn = void(__thiscall*)(char* unitAction, char* unit, char* target, std::uint32_t arg3,
                                        std::uint32_t arg4, std::uint32_t arg5);
const auto kStockLaunch = reinterpret_cast<StockLaunchFn>(0x00499422);

struct Gate {
  const void* tag = nullptr;
  bool on = false;
};

uhc::LaunchObserver g_pre[kMaxObservers] = {};
std::size_t g_preCount = 0;
uhc::LaunchObserver g_post[kMaxObservers] = {};
std::size_t g_postCount = 0;
uhc::LaunchProjectileCountFn g_projProvider = nullptr;
Gate g_gates[kMaxGates] = {};
std::size_t g_gateCount = 0;
bool g_installed = false;

}  // namespace

extern "C" void __stdcall UhcDispatchLaunch(char* unitAction, char* unit, char* target, std::uint32_t arg3,
                                            std::uint32_t arg4, std::uint32_t arg5) {
  for (std::size_t i = 0; i < g_preCount; ++i) {
    g_pre[i](unitAction, unit, target, arg3, arg4, arg5);
  }
  const std::int32_t count = uhc::LaunchProjectilesFor(unitAction);
  for (std::int32_t i = 0; i < count; ++i) {
    kStockLaunch(unitAction, unit, target, arg3, arg4, arg5);
  }
  for (std::size_t i = 0; i < g_postCount; ++i) {
    g_post[i](unitAction, unit, target, arg3, arg4, arg5);
  }
}

namespace uhc {

bool InstallLaunchHook(const char* feature) {
  if (g_installed) {
    return true;
  }
  if (!VerifyAll(feature, {&sites::kShotsLaunchCall, &sites::kShotsLaunch, &sites::kShotsLaunchRet})) {
    return false;
  }
  if (!WriteJmp(0x0048F88D, reinterpret_cast<const void*>(&UhcLaunchHook), 5)) {
    return false;
  }
  g_installed = true;
  return true;
}

bool AddPreLaunchObserver(LaunchObserver observer, const char* feature) {
  if (g_preCount >= kMaxObservers) {
    Log(L"%hs: more than %u pre-launch observers", feature, static_cast<unsigned>(kMaxObservers));
    return false;
  }
  if (!InstallLaunchHook(feature)) {
    return false;
  }
  g_pre[g_preCount++] = observer;
  return true;
}

bool AddPostLaunchObserver(LaunchObserver observer, const char* feature) {
  if (g_postCount >= kMaxObservers) {
    Log(L"%hs: more than %u post-launch observers", feature, static_cast<unsigned>(kMaxObservers));
    return false;
  }
  if (!InstallLaunchHook(feature)) {
    return false;
  }
  g_post[g_postCount++] = observer;
  return true;
}

void SetLaunchProjectileCountProvider(LaunchProjectileCountFn provider) { g_projProvider = provider; }

void SetLaunchHookGate(const void* tag, bool on) {
  bool found = false;
  for (std::size_t i = 0; i < g_gateCount; ++i) {
    if (g_gates[i].tag == tag) {
      g_gates[i].on = on;
      found = true;
      break;
    }
  }
  if (!found && g_gateCount < kMaxGates) {
    g_gates[g_gateCount++] = Gate{tag, on};
  }
  std::int32_t open = 0;
  for (std::size_t i = 0; i < g_gateCount; ++i) {
    open += g_gates[i].on ? 1 : 0;
  }
  g_uhcLaunchHookActive = open;
}

std::int32_t LaunchProjectilesFor(const char* unitAction) {
  if (g_projProvider == nullptr || unitAction == nullptr) {
    return 1;
  }
  const std::int32_t count = g_projProvider(unitAction);
  return count > 1 ? count : 1;
}

void CallStockLaunch(char* unitAction, char* unit, char* target, std::uint32_t arg3, std::uint32_t arg4,
                     std::uint32_t arg5) {
  kStockLaunch(unitAction, unit, target, arg3, arg4, arg5);
}

}  // namespace uhc
