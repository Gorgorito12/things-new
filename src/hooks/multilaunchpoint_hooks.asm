; Start override hook of multiLaunchpoint (features/multilaunchpoint.cpp) at 0x4995C7 in FUN_004995C7.
; Entered through a jmp written over the 8 bytes before the stock jg into the nearest-launchpoint loop (0x4AB4F8),
; left through explicit jmps to either 0x4995CF (stock jg) or 0x4995D5 (after the loop, where turretArc hooks).
.686
.model flat, c
option casemap :none

include common.inc

EXTERNDEF g_uhcMultiLpOverride:DWORD    ; 1 while multiLaunchpoint forces the shot's start position
EXTERNDEF g_uhcMultiLpStart:DWORD       ; float[3]: forced world start position (x, y, z)
EXTERNDEF g_uhcMultiLpRows:DWORD        ; 1 while the panel row is on (the key is applied and some action has it)

UhcMlpRowFill PROTO STDCALL :DWORD, :DWORD, :DWORD
UhcMlpRowMin PROTO STDCALL :DWORD, :DWORD, :DWORD

.data
stockJg         dd 004995CFh            ; jg 4AB4F8h: the stock nearest-launchpoint loop branch
afterLoop       dd 004995D5h            ; fld dword ptr [esp+28h]: where every start choice meets (turretArc's site)
fillRowNext     dd 004D7E17h            ; jle 4D8017h: the stat panel fill's multiplier loop
minRowNext      dd 00699A35h            ; jle 699F57h: the minimized block's multiplier loop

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


; Replaces xor ebx,ebx / cmp [edi+2Ch],ebx (5 bytes) at 0x4D7E12 in the stat panel fill FUN_004D70ED (frame EBP: [ebp+8]
; the selection group), the attack row of the tactics action EDI after its damage and range, before the multipliers
; ([edi+28h], count [edi+2Ch]); on the stack the row's value BString at +14h, its help text at +54h, the unit at +38h.
; UhcMlpRowFill appends "<icon> xN" (and a help line) for an action with the switch on and a unit with N >= 2 launch
; points. Then the two instructions run as they were (the jle at
; 0x4D7E17 reads the cmp's flags).
UhcMlpRowFillHook PROC
    TRACE_ONCE "multiLaunchpoint panel row, stat panel (0x4D7E12)"
    cmp g_uhcMultiLpRows, 0
    je fillStock
    pushad
    lea eax, [esp+20h]                  ; the stack at the site (pushad moved esp by 20h): the row's BStrings
    push eax
    push edi                            ; the tactics action
    push ebp                            ; unused
    call UhcMlpRowFill
    popad
fillStock:
    xor ebx, ebx
    cmp dword ptr [edi+2Ch], ebx
    jmp fillRowNext
UhcMlpRowFillHook ENDP

; Replaces cmp dword ptr [ebx+2Ch],0 / mov dword ptr [esp+18h],0 (12 bytes) at 0x699A29 in the minimized block of the
; selection panel fill FUN_004C7E52 ([esp+54h] the unit), the attack row of the tactics action EBX after its damage and
; range, before the multipliers; the row's value BString at [esp+28h], its help text at [esp+48h]. The mov is redone first, then the cmp, whose
; flags the jle at 0x699A35 reads.
UhcMlpRowMinHook PROC
    TRACE_ONCE "multiLaunchpoint panel row, minimized panel (0x699A29)"
    cmp g_uhcMultiLpRows, 0
    je minStock
    pushad
    lea eax, [esp+20h]                  ; the stack at the site: the row's BStrings
    push eax
    push ebx                            ; the tactics action
    push dword ptr [esp+20h+54h+8]      ; the unit (two pushes above)
    call UhcMlpRowMin
    popad
minStock:
    mov dword ptr [esp+18h], 0
    cmp dword ptr [ebx+2Ch], 0
    jmp minRowNext
UhcMlpRowMinHook ENDP

END
