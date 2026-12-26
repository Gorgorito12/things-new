// The end of a research in a building: the call 0x9E637B of the tech activation 0x94CF27 in the Research action's last
// state, the one place that still knows the building. One call is written there, shared by every key that acts on that
// building (timedTechs, detonationDeath). A tech that becomes active another way (a shipment, a TechStatus effect, a
// trigger) does not pass here, nor does a command with an <associatedtech> (the levies: action CommandResearch).
#pragma once

#include <cstdint>

namespace uhc {

// Called after the stock activation, in the order the keys added them (their kFeatures order): `tech` is the tech's ID,
// `unit` the building that researched it (never null), `activated` what the activation returned. It runs inside the
// update of the building's own action: ask the kill queue rather than removing the unit here.
using ResearchEndObserver = void (*)(std::int32_t tech, char* unit, bool activated);

// Writes the call the first time (after checking the site's stock bytes) and adds the observer.
bool AddResearchEndObserver(ResearchEndObserver observer);

}  // namespace uhc
