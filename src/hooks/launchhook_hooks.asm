; Shared launch hook at 0x48F88D (launchhook.cpp): replaces call 499422h (5 bytes) in the attack step.
; Entered through a jmp written over the stock call and left through an explicit jmp to 0x48F892.
.686
.model flat, c
option casemap :none

include common.inc

UhcDispatchLaunch PROTO STDCALL :DWORD, :DWORD, :DWORD, :DWORD, :DWORD, :DWORD

EXTERNDEF g_uhcLaunchHookActive:DWORD

.data
stockLaunch     dd 00499422h    ; thiscall(unitAction, unit, target, [[frame+2CCh]+28h], byte, [ua+6Ch]), ret 14h
launchNext      dd 0048F892h    ; mov eax,[ebp+6Ch]: after the launch, ranged and melee join

.code

; Replaces call 499422h (5 bytes) at 0x48F88D: ECX = EBP = unitAction, [esp..esp+10h] = the 5 stock arguments.
; When g_uhcLaunchHookActive == 0, runs the stock call directly. Otherwise pushes EBP as the 1st arg of
; UhcDispatchLaunch (ret 18h cleans EBP plus the 5 stock arguments, leaving ESP identical to stock call 499422h).
UhcLaunchHook PROC
    TRACE_ONCE "shared attack launch (0x48F88D)"
    cmp g_uhcLaunchHookActive, 0
    je stock
    push ebp
    call UhcDispatchLaunch              ; stdcall(ua, unit, target, arg3, arg4, arg5), ret 18h
    jmp launchNext
stock:
    mov ecx, ebp
    call stockLaunch                    ; ret 14h
    jmp launchNext
UhcLaunchHook ENDP

END
