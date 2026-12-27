; Hook for hitchToMove. Entered through a jmp written over the stock code; leaves through an explicit jmp to a verified
; continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcHitchesToMove PROTO STDCALL unit:DWORD, grp:DWORD
EXTERN g_hitchDistance:REAL4

.data
stockLimit  dd 006AA3B0h    ; mov eax,[esi+44h]: 30 m for some players
compareWay  dd 006AA3C8h    ; fxch / fcompp: more way left than ST0?

.code

; Replaces fld [0C01BFCh] = 50.0 (6 bytes) at 0x6AA3AA in FUN_004F9E05: ESI = the member, EBP = the group, ST0 = the way its group has
; left. EAX, ECX, EDX and the flags are dead at both continuations.
UhcHitchToMoveHook PROC
    TRACE_ONCE "hitchToMove (0x6AA3AA)"
    push ebp                        ; the group
    push esi
    call UhcHitchesToMove           ; leaves ST0 alone (no x87 code)
    test eax, eax
    jne short_way
    fld dword ptr ds:[0C01BFCh]     ; stolen
    jmp stockLimit
short_way:
    fld g_hitchDistance
    jmp compareWay
UhcHitchToMoveHook ENDP

END
