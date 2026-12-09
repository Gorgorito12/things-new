// Shared launch hook at 0x48F88D (the attack step's call of FUN_00499422, thiscall(unitAction, unit, target, a3, a4,
// override), ret 14h): shared by numberOfShots ("projectiles") and multiLaunchpoint. One jmp at 0x48F88D, whichever of
// those keys are on (hooks/launchhook_hooks.asm).
#pragma once

#include <cstdint>

namespace uhc {

using LaunchObserver = void(__stdcall*)(char* unitAction, char* unit, char* target, std::uint32_t arg3,
                                        std::uint32_t arg4, std::uint32_t arg5);
using LaunchProjectileCountFn = std::int32_t(__stdcall*)(const char* unitAction);

// Installs the jmp at 0x48F88D the first time (after checking stock bytes).
bool InstallLaunchHook(const char* feature);

// Pre-launch observers run before the stock launch(es); post-launch observers run after them.
bool AddPreLaunchObserver(LaunchObserver observer, const char* feature);
bool AddPostLaunchObserver(LaunchObserver observer, const char* feature);

// Registers the provider that decides how many projectiles each shot launches (numberOfShots "projectiles").
void SetLaunchProjectileCountProvider(LaunchProjectileCountFn provider);

// Updates a feature's gate bit (each key passes a unique address, e.g. its observer or provider): while all gates are
// false, the hook skips straight to stock FUN_00499422.
void SetLaunchHookGate(const void* tag, bool on);

// Returns how many projectiles a shot of unitAction should launch (at least 1).
std::int32_t LaunchProjectilesFor(const char* unitAction);

// Calls stock FUN_00499422 directly with the given arguments.
void CallStockLaunch(char* unitAction, char* unit, char* target, std::uint32_t arg3, std::uint32_t arg4,
                     std::uint32_t arg5);

}  // namespace uhc
