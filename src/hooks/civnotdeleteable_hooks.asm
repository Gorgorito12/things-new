; Hooks for civNotDeleteable (src/features/civnotdeleteable.cpp): the delete order's flag test and the interface's
; "can delete" test.
.686
.model flat, c
option casemap :none

include common.inc

UhcNotDeleteableSim PROTO STDCALL unit:DWORD, cmd:DWORD
UhcNotDeleteableUi  PROTO STDCALL unit:DWORD

.data
simNext dd 007CD020h    ; test al,al
uiNext  dd 0082D507h    ; mov [esp+0Ch],edx / ja 82D518h (reads the flags of and edx,80h)

.code

; Replaces push 2Fh / mov ecx,esi / call 44D063h (9 bytes) at 0x7CD017, in the delete order's per-unit step
; FUN_007CCF7F: ESI = the unit, EDI = the order. Returns AL as the flag test did.
UhcNotDeleteableSimHook PROC
    TRACE_ONCE "civNotDeleteable delete order (0x7CD017)"
    push ecx
    push edx
    invoke UhcNotDeleteableSim, esi, edi
    pop edx
    pop ecx
    jmp simNext
UhcNotDeleteableSimHook ENDP

; Replaces mov ecx,[eax+50h] / mov dl,[ecx+5] / and edx,80h (12 bytes) at 0x82D4FB, in the interface's delete test
; FUN_0082D4BC: ESI = the unit. EDX gets the flag bit the key decides, and the flags of and edx,80h.
UhcNotDeleteableUiHook PROC
    TRACE_ONCE "civNotDeleteable interface test (0x82D4FB)"
    pushad
    invoke UhcNotDeleteableUi, esi
    mov dword ptr [esp+14h], eax    ; EDX of pushad
    popad
    and edx, 80h
    jmp uiNext
UhcNotDeleteableUiHook ENDP

END
