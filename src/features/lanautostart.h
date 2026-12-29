// The lanAutoStart steps (lanautostart.cpp) for a caller that has no cfg: the launcher's avifil32.dll (lanhelper.cpp).
#pragma once

namespace uhc {

// Reads +uhcLanHost, uhcLanJoin="<address>", uhcLanRules=N and uhcLanTeam=1|2; true when there is an entry to make.
bool LanStepsFromCommandLine();

// True when every routine the entry calls is the known one. The team's are its own: without them it is dropped.
bool LanStepsVerify();

// Logs what the steps will do.
void LanStepsAnnounce();

// One step, on the game's main thread; false once there is nothing left to do.
bool LanStepsRun();

}  // namespace uhc
