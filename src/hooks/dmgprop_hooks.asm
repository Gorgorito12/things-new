; damagePropagation (features/damagepropagation.cpp): the stock wall levelling is skipped for the piece hit of a
; shared hit. Entered through a jmp written over the stock code; leaves through an explicit jmp.
.686
.model flat, c
option casemap :none

include common.inc

EXTERNDEF g_uhcDmgPropSkipUnit:DWORD    ; the piece hit of the hit being shared, or 0

.data
levelTestNext       dd 0049BC0Ah    ; test edx,edx, after the four replaced instructions
levelTestSkip       dd 0049BC4Bh    ; mov eax,[esp+0CCh]: where TakeDamage goes on when the flag is off

.code

; Replaces push 3Ah / mov ecx,esi / sub esp,4 / mov edx,[ecx+5Ch] (10 bytes) at 0x49BC00, in TakeDamage's
; notification block: the test of proto flag 3Ah (wallBuild) that sends the unit hit (ESI) to the levelling
; 0x6A3290. For the piece hit of a shared hit it goes on as when the flag is off (the stack is as at 0x49BC00 on
; both paths); otherwise it re-executes the four instructions.
UhcDmgPropLevelHook PROC
    TRACE_ONCE "damagePropagation wall levelling test (0x49BC00)"
    cmp esi, g_uhcDmgPropSkipUnit
    je skip
    push 3Ah
    mov ecx, esi
    sub esp, 4
    mov edx, [ecx+5Ch]
    jmp levelTestNext
skip:
    jmp levelTestSkip
UhcDmgPropLevelHook ENDP

END
