; nextBuildFree (src/features/nextbuildfree.cpp). The hook is entered through a jmp written over the stock code,
; re-executes the instructions it replaced, and leaves through an explicit jmp to the verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcNbfCreated PROTO STDCALL unit:DWORD

.data
createdNext dd 007D80DEh    ; lea ecx,[edi+0C0h], the new foundation's first use
createdFail dd 007D824Eh    ; no unit was made

.code

; Replaces 0x7D80D4 (mov esi,eax / test esi,esi / je 7D824Eh, 10 B) in the build command's executor FUN_007D79D6,
; right after the foundation's creation 0x498ACC at 0x7D80CF: EAX = the new unit or 0, EBP = the player, EDI = the
; command. The helper marks a foundation the player's free build paid for; every register is kept (the flags are not
; read at the continuation).
UhcNbfCreatedHook PROC
    mov esi, eax
    test esi, esi
    jne made
    jmp createdFail
made:
    TRACE_ONCE "nextBuildFree foundation placed (0x7D80D4)"
    pushad
    push esi
    call UhcNbfCreated
    popad
    jmp createdNext
UhcNbfCreatedHook ENDP

END
