; The hook of modechange.cpp, where a change of mode shows its clip. It is entered through a jmp written over the stock code
; and leaves through an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcModeChangeStart PROTO STDCALL action:DWORD

.data
stockShow     dd 0048713Ch  ; void thiscall(unit, animation, action), ret 8
showContinue  dd 004F7D18h  ; cmp dword ptr [esi+70h],2: the clip does not repeat
showDone      dd 004F7D3Ah  ; mov ecx,[esi+10h]: the pace of the clip

.code

; Replaces mov ecx,[esi+10h] / push esi / push eax / call 48713Ch (10 bytes) at 0x4F7D0E, in the update of a change of mode
; when the action starts: ESI = the action, EAX = its animation, [esi+70h]. EAX, ECX, EDX and the flags are dead at the
; continuations.
UhcModeShowHook PROC
    TRACE_ONCE "change of mode, its clip (0x4F7D0E)"
    push esi
    call UhcModeChangeStart
    cmp eax, 1
    je goes_on
    ja shown
    mov ecx, dword ptr [esi+10h]        ; stolen
    push esi                            ; stolen
    push dword ptr [esi+70h]            ; stolen, and a key may have written another there
    call stockShow                      ; stolen
shown:
    jmp showContinue
goes_on:
    jmp showDone
UhcModeShowHook ENDP

END
