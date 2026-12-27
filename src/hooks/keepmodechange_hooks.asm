; The hook of keepModeChange alone (modechange_hooks.asm has the one it shares). It is entered through a jmp written over the
; stock code and leaves through an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcNoteModeChange PROTO STDCALL action:DWORD

.data
timeContinue  dd 004F6D26h  ; fldcw [esp+6] / jae 4F7509h: is it over?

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

END
