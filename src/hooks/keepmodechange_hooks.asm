; Hooks for keepModeChange. Each is entered through a jmp written over the stock code and leaves through an explicit jmp to
; a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcNoteModeChange PROTO STDCALL action:DWORD
UhcResumeModeChange PROTO STDCALL action:DWORD

.data
timeContinue  dd 004F6D26h  ; fldcw [esp+6] / jae 4F7509h: is it over?
stockShow     dd 0048713Ch  ; void thiscall(unit, animation, action), ret 8
showContinue  dd 004F7D18h  ; cmp dword ptr [esi+70h],2: the clip does not repeat
showDone      dd 004F7D3Ah  ; mov ecx,[esi+10h]: the pace of the clip

.code

; Replaces add [esi+68h],eax / mov eax,[esi+68h] / cmp eax,[esi+6Ch] (9 bytes) at 0x4F6D1D, in the update of a change of
; mode (FUN_004F6CA5): ESI = the action, EAX = the ms of this update. The flags of the comparison are read after the fldcw.
; ECX and EDX are dead.
UhcModeTimeHook PROC
    TRACE_ONCE "keepModeChange time (0x4F6D1D)"
    add dword ptr [esi+68h], eax        ; stolen
    push esi
    call UhcNoteModeChange
    mov eax, dword ptr [esi+68h]        ; stolen
    cmp eax, dword ptr [esi+6Ch]        ; stolen
    jmp timeContinue
UhcModeTimeHook ENDP

; Replaces mov ecx,[esi+10h] / push esi / push eax / call 48713Ch (10 bytes) at 0x4F7D0E, in the same update when the action
; starts: ESI = the action, EAX = its animation. EAX, ECX, EDX and the flags are dead at the continuations.
UhcModeShowHook PROC
    TRACE_ONCE "keepModeChange show (0x4F7D0E)"
    push esi
    call UhcResumeModeChange
    cmp eax, 1
    je goes_on
    ja shown
    mov ecx, dword ptr [esi+10h]        ; stolen
    push esi                            ; stolen
    push dword ptr [esi+70h]            ; stolen
    call stockShow                      ; stolen
shown:
    jmp showContinue
goes_on:
    jmp showDone
UhcModeShowHook ENDP

END
