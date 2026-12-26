// One hook where a change of mode (unit action 2Ah) starts and is about to show its clip (0x4F7D0E, in its update
// FUN_004F6CA5), shared by the keys that have something to say there: hitchBehind picks the clip, keepModeChange goes on with
// the change that a new order has cut off.
#pragma once

#include <cstdint>

namespace uhc {

// Before the clip is shown: it may write another animation to [action+70h]. goesOn: the change was under way and goes on.
using ModeChangeClip = void (*)(char* action, bool goesOn);

// How the change goes on: gone(action) is the ms it had gone, -1 for a new one; resume(action, ms) sets it there and returns
// 1 when its clip is still showing, 2 when it has shown it.
struct ModeChangeResume {
  std::int32_t (*gone)(char* action);
  int (*resume)(char* action, std::int32_t gone);
};

// Each writes the hook's jmp the first time (after checking the site's stock bytes). The clips are picked first, whatever
// the order of the keys.
bool AddModeChangeClip(ModeChangeClip clip);
bool SetModeChangeResume(const ModeChangeResume& resume);

}  // namespace uhc
