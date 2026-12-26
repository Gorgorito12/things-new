; Hook of the moving animation's pick (evenpace.h), shared by the keys that keep a unit's pace even.
.686
.model flat, c
option casemap :none

include common.inc

UhcEvenPace PROTO STDCALL :DWORD, :DWORD

.data
paceContinue dd 0048BA2Bh   ; mov esi,ecx

.code

; Replaces sub esp,0Ch / push ebx / push esi (5 bytes) at 0x48BA26, the head of FUN_0048BA26, int thiscall(unit, float
; speed, float* paceSpeed), ret 8: the walk, jog or run animation for a speed. UhcEvenPace puts the speed of the pace
; the unit keeps in the argument's slot (the caller's, dead after the call); then the stock function runs.
UhcEvenPaceHook PROC
    TRACE_ONCE "even pace (0x48BA26)"
    push ecx
    lea eax, [esp+8]                    ; the speed (above the return address and the push)
    push eax
    push ecx
    call UhcEvenPace
    pop ecx
    sub esp, 0Ch
    push ebx
    push esi
    jmp paceContinue
UhcEvenPaceHook ENDP

END
