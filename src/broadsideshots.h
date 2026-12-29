// One hook in the broadside fire step's effect of a shot, FUN_004CEB37, at 0x4CEBA1 (the push of the particle set's
// name): it runs once for each shot of a BroadsideAttack action, on both sides, just before the shot is launched. Shared
// by broadsideMuzzleEffect (which particle set) and broadsideAim (which gun fired, and where its effect goes).
#pragma once

#include <cstdint>

namespace uhc {

struct BroadsideShot {
  const char* unitAction;  // the BroadsideAttack unit action: [+4] its tactics action, [+10h] its unit
  const char* target;      // the unit fired at
  const float* muzzle;     // the muzzle in the world. The launch starts there afterwards: read it, never write it
  float* effect;           // the effect's place, a 3x4 matrix: columns the muzzle bone's x, y and z axes and its position
                           // (rows x, y, z of the world). A copy only the particle set reads: it may be changed
};

// Called for each shot, in the order added, before the effect is placed. In the simulation: an observer may change
// what is drawn (its own state, `effect`) and nothing else.
using BroadsideShotObserver = void (*)(const BroadsideShot& shot);

// The particle set of the shot of this unit action, or nullptr for no effect. One key at most.
using BroadsideEffectNamer = const wchar_t* (*)(const char* unitAction);

inline const wchar_t* const kStockBroadsideEffect = reinterpret_cast<const wchar_t*>(0x00BA1D6C);  // L"NavelCannon"

// Each writes the hook the first time (after checking the stock bytes); false, logged with `who`, if it cannot.
bool AddBroadsideShotObserver(BroadsideShotObserver observer, const char* who);
bool SetBroadsideEffectNamer(BroadsideEffectNamer namer, const char* who);

}  // namespace uhc
