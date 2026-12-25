; Hooks for towTurn, in the step of a group's member (FUN_004FA03B). Each is entered through a jmp written over the stock
; code and leaves through an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcTowTurnStep PROTO STDCALL grp:DWORD, unit:DWORD, way:DWORD, pace:DWORD, place:DWORD
UhcTowTurnHold PROTO STDCALL grp:DWORD

.data
paceNext    dd 004FA33Bh    ; fld [esp+14h]
aheadNext   dd 006A9DCBh    ; fmul [edx+104h]
holdNext    dd 004FAABCh    ; mov edx,[esi]
easePace    dd 004FAADFh    ; void thiscall(group): its pace [+84h] eases toward [+80h]

.code

; Replaces mov ebx,[0C66234h] (6 bytes) at 0x4FA335: ESI = the group, EBP = the member, [esp+14h] its pace,
; [esp+34h] its entry in the group (its place at +18h), [esp+38h] the unit vector it steps along. The x87 stack is empty; EAX, ECX, EDX and the flags are dead at 0x4FA33B.
UhcTowTurnPaceHook PROC
    TRACE_ONCE "towTurn (0x4FA335)"
    lea eax, [esp+14h]
    lea ecx, [esp+38h]
    push dword ptr [esp+34h]            ; its place in the group
    push eax
    push ecx
    push ebp
    push esi
    call UhcTowTurnStep
    mov ebx, dword ptr ds:[0C66234h]    ; stolen
    jmp paceNext
UhcTowTurnPaceHook ENDP

; Replaces mov edx,[ebx] / fld [esp+14h] (6 bytes) at 0x6A9DC5, the same for a member ahead of its slot, which
; steps along the group's way and not toward its place. EBX is kept by
; the call; EAX, ECX and the flags are dead at 0x6A9DCB.
UhcTowTurnAheadPaceHook PROC
    lea eax, [esp+14h]
    lea ecx, [esp+38h]
    push dword ptr [esp+34h]            ; its place in the group
    push eax
    push ecx
    push ebp
    push esi
    call UhcTowTurnStep
    mov edx, dword ptr [ebx]            ; stolen
    fld dword ptr [esp+14h]             ; stolen
    jmp aheadNext
UhcTowTurnAheadPaceHook ENDP

; Replaces mov ecx,esi / call 4FAADFh (7 bytes) at 0x4FAAB5 in FUN_004FAA5D, the group's update: ESI = the group, whose
; members have stepped (0x4FAA73) and whose [+80h] holds the pace it is to have. EAX, ECX, EDX and the flags are dead.
UhcTowTurnHoldHook PROC
    push esi
    call UhcTowTurnHold
    mov ecx, esi                        ; stolen
    call easePace                       ; stolen
    jmp holdNext
UhcTowTurnHoldHook ENDP

END
