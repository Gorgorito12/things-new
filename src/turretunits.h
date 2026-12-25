// What the other features ask turretArc about a unit whose gun turns on its body and that deploys to fire
// (features/turretarc.cpp).
#pragma once

namespace uhc {

enum class TurretStance {
  kNone,      // not a unit of turretArc that turns standing before it deploys (or the key is off)
  kLimbered,  // its current tactic has no attack with the turret: it deploys as soon as it is set to attack
  kDeployed,
};
TurretStance TurretStanceOf(const char* unit);

// The target lies outside the arc of a deployed unit's gun: it would turn its body first.
bool TurretMustTurn(const char* unit, const char* target);

}  // namespace uhc
