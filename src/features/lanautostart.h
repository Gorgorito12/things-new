// The lanAutoStart steps (lanautostart.cpp) for a caller that has no cfg: the launcher's avifil32.dll (lanhelper.cpp).
#pragma once

namespace uhc {

// Reads +uhcLanHost, uhcLanJoin="<address>" and uhcLanRules=N; true when there is something to do.
bool LanStepsFromCommandLine();

// True when every routine the steps call is the known one.
bool LanStepsVerify();

// Logs what the steps will do.
void LanStepsAnnounce();

// One step, on the game's main thread; false once there is nothing left to do.
bool LanStepsRun();

}  // namespace uhc
