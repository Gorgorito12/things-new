// One pace for a walking unit: the head of FUN_0048BA26 (0x48BA26), which picks the walk, jog or run animation from the
// speed of the unit's last step. In a group that speed changes at every update, and with it the animation, many times a
// second (with steps of 1 or 2 ms the rounding of the position alone moves it by a fifth); everything hung on the model
// starts again at each change. Here the speed is evened out and a pace is kept a
// moment. Display only.
#pragma once

namespace uhc {

// Whether the key keeps this unit's pace even.
using PaceFilter = bool (*)(const char* unit);

// Writes the hook the first time (after checking the site's stock bytes) and adds the key's units.
bool AddEvenPace(const char* feature, PaceFilter serves);

}  // namespace uhc
