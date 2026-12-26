; The hooks of hideInactiveMode, in the command panel's row of modes of the selected unit (FUN_00996A04). Each is entered
; through a jmp written over the stock code and leaves through an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcHidesModeInUse PROTO STDCALL unit:DWORD, tactic:DWORD
UhcHidesModeRow PROTO STDCALL unit:DWORD

.data
modeOther   dd 00996C17h    ; push 0: is the mode's tactic active?
modeShown   dd 00996C28h    ; cmp ebx,2
modeNext    dd 00996F9Ch    ; the next mode of the list
rowGoes     dd 00996A37h    ; mov eax,[ebp+5Ch]
rowNone     dd 00996FEDh    ; the function's end, with EDI and EBP on the stack

.code

; Replaces test ebx,ebx / je 996C28h / test eax,eax (6 bytes) at 0x996C0F, and the je 996C28h after them: EBX = 0 for the mode
; in use, EAX = the mode's tactic or 0, EBP = the unit. EAX is read at 0x996C17 only; ECX and EDX are written there and at
; 0x996C28 before any read.
UhcHideInactiveModeHook PROC
    TRACE_ONCE "hideInactiveMode (0x996C0F)"
    test ebx, ebx
    jne notInUse
    push eax
    push ebp
    call UhcHidesModeInUse
    test eax, eax
    jne hidden
    jmp modeShown
notInUse:
    test eax, eax
    jne tested
    jmp modeShown
tested:
    jmp modeOther
hidden:
    jmp modeNext
UhcHideInactiveModeHook ENDP

; Replaces cmp dword ptr [ebp+58h],0 / je 996FEDh (10 bytes) at 0x996A2D, before the row's title is written: EBP = the unit,
; EDI = the panel. EAX, ECX and EDX are written at 0x996A37..0x996A8D before any read, and 0x996FED reads none.
UhcHideModeRowHook PROC
    TRACE_ONCE "hideInactiveMode (0x996A2D)"
    cmp dword ptr [ebp+58h], 0          ; stolen
    je noRow
    push ebp
    call UhcHidesModeRow
    test eax, eax
    jne noRow
    jmp rowGoes
noRow:
    jmp rowNone
UhcHideModeRowHook ENDP

END
