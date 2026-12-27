; The shared hooks on the step of a group's member (FUN_004FA03B): see memberstep.h. Each is entered through a jmp written
; over the stock code and leaves through an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcMemberStep PROTO STDCALL grp:DWORD, unit:DWORD, way:DWORD, pace:DWORD, place:DWORD

.data
paceNext    dd 004FA33Bh    ; fld [esp+14h]
aheadNext   dd 006A9DCBh    ; fmul [edx+104h]

.code

; Replaces mov ebx,[0C66234h] (6 bytes) at 0x4FA335: ESI = the group, EBP = the member, [esp+14h] its pace,
; [esp+34h] its entry in the group (its place at +18h), [esp+38h] the unit vector it steps along. The x87 stack is empty; EAX, ECX, EDX and the flags are dead at 0x4FA33B.
UhcMemberStepHook PROC
    TRACE_ONCE "member step (0x4FA335)"
    lea eax, [esp+14h]
    lea ecx, [esp+38h]
    push dword ptr [esp+34h]            ; its place in the group
    push eax
    push ecx
    push ebp
    push esi
    call UhcMemberStep
    mov ebx, dword ptr ds:[0C66234h]    ; stolen
    jmp paceNext
UhcMemberStepHook ENDP

; Replaces mov edx,[ebx] / fld [esp+14h] (6 bytes) at 0x6A9DC5, the same for a member ahead of its slot, which
; steps along the group's way and not toward its place. EBX is kept by
; the call; EAX, ECX and the flags are dead at 0x6A9DCB.
UhcMemberStepAheadHook PROC
    lea eax, [esp+14h]
    lea ecx, [esp+38h]
    push dword ptr [esp+34h]            ; its place in the group
    push eax
    push ecx
    push ebp
    push esi
    call UhcMemberStep
    mov edx, dword ptr [ebx]            ; stolen
    fld dword ptr [esp+14h]             ; stolen
    jmp aheadNext
UhcMemberStepAheadHook ENDP

END
