; The hook of towTurn in a group's update. Its step of a member goes through memberstep_hooks.asm. It is entered through a jmp written
; over the stock code and leaves through an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcTowTurnHold PROTO STDCALL grp:DWORD

.data
holdNext    dd 004FAABCh    ; mov edx,[esi]
easePace    dd 004FAADFh    ; void thiscall(group): its pace [+84h] eases toward [+80h]

.code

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
