; ageUpBarTechs (src/features/ageupbar.cpp): the join before the top bar's age-up fill is drawn. The hook leaves
; through an explicit jmp to the verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcAgeUpBarFraction PROTO STDCALL player:DWORD, fraction:DWORD

.data
drawNext        dd 00465D73h    ; mov dword ptr [esp+34h],0, after the replaced pair

.code

; Replaces mov esi,[esp+30h] / mov dword ptr [esp+18h],0 (12 B) at 0x465D67, the join of every path of the age-up
; fill (0x465D61 with no Town Center, 0x465FF8, 0x6455E1 and 0x6455EE after the queue loop), all at the same stack
; level: the fraction is [esp+14h] (a float, 0..1), the player [esp+1Ch], the foreground gadget [esp+30h]. EBX holds
; the background gadget and is read after; every register is kept around the call. The FPU stack is empty here.
UhcAgeUpBarHook PROC
    TRACE_ONCE "ageUpBarTechs (0x465D67)"
    pushad
    lea eax, [esp+20h+14h]          ; the fraction, past the eight saved registers
    push eax
    push dword ptr [esp+24h+1Ch]    ; the player, past the saved registers and one push
    call UhcAgeUpBarFraction
    popad
    mov esi, dword ptr [esp+30h]
    mov dword ptr [esp+18h], 0
    jmp drawNext
UhcAgeUpBarHook ENDP

END
