; Start override hook of multiLaunchpoint (features/multilaunchpoint.cpp) at 0x4995C7 in FUN_004995C7.
; Entered through a jmp written over the 8 bytes before the stock jg into the nearest-launchpoint loop (0x4AB4F8),
; left through explicit jmps to either 0x4995CF (stock jg) or 0x4995D5 (after the loop, where turretArc hooks).
.686
.model flat, c
option casemap :none

include common.inc

EXTERNDEF g_uhcMultiLpOverride:DWORD    ; 1 while multiLaunchpoint forces the shot's start position
EXTERNDEF g_uhcMultiLpStart:DWORD       ; float[3]: forced world start position (x, y, z)

.data
stockJg         dd 004995CFh            ; jg 4AB4F8h: the stock nearest-launchpoint loop branch
afterLoop       dd 004995D5h            ; fld dword ptr [esp+28h]: where every start choice meets (turretArc's site)

.code

; Replaces xor esi,esi / test eax,eax / mov [esp+40h],eax (8 bytes) at 0x4995C7.
; EAX = attach point count, [esp+1Ch..24h] = shot start (world Vec3).
; When g_uhcMultiLpOverride != 0, writes g_uhcMultiLpStart[0..2] into [esp+1Ch..24h], sets ESI = 0 and [esp+40h] = EAX,
; and jumps to 0x4995D5, skipping the stock nearest-point loop. Otherwise re-executes the 8 bytes and jumps to 0x4995CF.
UhcMultiLpStartHook PROC
    TRACE_ONCE "multiLaunchpoint start override (0x4995C7)"
    cmp g_uhcMultiLpOverride, 0
    je stock
    mov edx, dword ptr [g_uhcMultiLpStart]
    mov dword ptr [esp+1Ch], edx
    mov edx, dword ptr [g_uhcMultiLpStart+4]
    mov dword ptr [esp+20h], edx
    mov edx, dword ptr [g_uhcMultiLpStart+8]
    mov dword ptr [esp+24h], edx
    xor esi, esi
    mov dword ptr [esp+40h], eax
    jmp afterLoop
stock:
    xor esi, esi
    test eax, eax
    mov dword ptr [esp+40h], eax
    jmp stockJg
UhcMultiLpStartHook ENDP

END
