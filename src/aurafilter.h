// The one call 0x9D0633 of the stock aura filter 0x9D0238, in the aura update FUN_009D033E: which of the units in range
// an AutoRangedModify action takes. Shared by auraStacking (<ForbidUnitType>) and shieldAuras (allies).
#pragma once

namespace uhc {

// Runs for each unit in range that the action does not hold yet, at every update of the aura: cheapest test first.
// `accepted` is the stock filter's answer, or that of the filter added before; returns the new one. The update gives an
// accepted target its modifier and keeps it until it leaves the range or dies.
using AuraFilter = bool (*)(const char* action, const char* target, bool accepted);

// Redirects the call the first time, after checking the site's stock bytes. The filters run in kFeatures order.
bool AddAuraFilter(AuraFilter filter);

}  // namespace uhc
