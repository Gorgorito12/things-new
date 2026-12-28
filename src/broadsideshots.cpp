#include "broadsideshots.h"

#include "generated/sites.h"
#include "log.h"
#include "patch.h"

extern "C" {
void UhcBroadsideShotHook();  // hooks/broadsideshots_hooks.asm
}

namespace {

constexpr int kMaxObservers = 4;

uhc::BroadsideShotObserver g_observers[kMaxObservers] = {};
int g_observerCount = 0;
uhc::BroadsideEffectNamer g_namer = nullptr;
bool g_installed = false;

bool Install(const char* who) {
  if (g_installed) {
    return true;
  }
  // push 0BA1D6Ch (5 B) at 0x4CEBA1, the name of the particle set at a broadside shot's muzzle.
  if (!uhc::VerifyAll(who, {&uhc::sites::kBroadsideMuzzleEffect, &uhc::sites::kBroadsideMuzzleEffectName}) ||
      !uhc::WriteJmp(uhc::sites::kBroadsideMuzzleEffect.va, reinterpret_cast<const void*>(&UhcBroadsideShotHook), 5)) {
    return false;
  }
  g_installed = true;
  return true;
}

}  // namespace

extern "C" {

// From the hook: the name of the particle set to place, or nullptr for none.
const wchar_t* __stdcall UhcBroadsideShot(const char* unitAction, const char* target, const float* muzzle, float* effect) {
  if (unitAction == nullptr) {
    return uhc::kStockBroadsideEffect;
  }
  const uhc::BroadsideShot shot{unitAction, target, muzzle, effect};
  for (int i = 0; i < g_observerCount; ++i) {
    g_observers[i](shot);
  }
  return g_namer != nullptr ? g_namer(unitAction) : uhc::kStockBroadsideEffect;
}

}  // extern "C"

namespace uhc {

bool AddBroadsideShotObserver(BroadsideShotObserver observer, const char* who) {
  if (g_observerCount == kMaxObservers) {
    Log(L"%hs: too many observers of a broadside's shots", who);
    return false;
  }
  if (!Install(who)) {
    return false;
  }
  g_observers[g_observerCount++] = observer;
  return true;
}

bool SetBroadsideEffectNamer(BroadsideEffectNamer namer, const char* who) {
  if (g_namer != nullptr) {
    Log(L"%hs: another key names the effect of a broadside's shots", who);
    return false;
  }
  if (!Install(who)) {
    return false;
  }
  g_namer = namer;
  return true;
}

}  // namespace uhc
