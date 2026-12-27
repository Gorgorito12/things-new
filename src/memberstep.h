// The step of a member of a moving group, in FUN_004FA03B: at 0x4FA335, and at 0x6A9DC5 for a member ahead of its place.
// The game has chosen the way it goes and its pace; a key may change both. This is the simulation: decide from the
// state of the world alone, never from what is drawn.
#pragma once

namespace uhc {

// `way` is the unit vector it steps along (toward its place, or along the group's way when it is ahead of it), `pace` its
// speed in metres a second, `place` its entry in the group: the place is at +18h, +1Ch, +20h.
using MemberStep = void (*)(const char* group, char* unit, float* way, float* pace, const char* place);

// Writes both hooks the first time (after checking the stock bytes) and adds the key's step. They run in the order added.
bool AddMemberStep(const char* feature, MemberStep step);

}  // namespace uhc
