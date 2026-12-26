; The hook of betweenAnimation, at the head of the function that shows a clip on a unit (FUN_00486E40). It is entered through a
; jmp written over the stock code and leaves through an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcBetweenAnimation PROTO STDCALL unit:DWORD, asked:DWORD

.data
showNext    dd 00486E47h    ; test ecx,ecx

.code

; Replaces push ecx / push ebp / mov ebp,ecx / mov ecx,[ebp+60h] (7 bytes) at 0x486E40: ECX = the unit, [esp+4] the clip,
; [esp+8] its variant, both changed in place. EAX, EDX and the flags are dead at a function's head.
UhcBetweenAnimationHook PROC
    TRACE_ONCE "betweenAnimation (0x486E40)"
    lea eax, [esp+4]
    push ecx
    push eax
    push ecx
    call UhcBetweenAnimation
    pop ecx
    test eax, eax
    jne leaveIt
    push ecx                            ; stolen
    push ebp                            ; stolen
    mov ebp, ecx                        ; stolen
    mov ecx, dword ptr [ebp+60h]        ; stolen
    jmp showNext
leaveIt:                                ; bool thiscall(unit, clip, variant, unit action), ret 0Ch: it is shown already
    mov al, 1
    ret 0Ch
UhcBetweenAnimationHook ENDP

END
