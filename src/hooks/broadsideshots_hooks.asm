; The hook of broadsideshots.h (broadsideMuzzleEffect, broadsideAim): the effect of one broadside shot, entered through a
; jmp written over the stock push of its name and left through an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcBroadsideShot PROTO STDCALL :DWORD, :DWORD, :DWORD, :DWORD

.data
effectNext      dd 004CEBA6h    ; lea ecx,[esp+10h] / call 401A12h: the BString of the name, then the effect 0x4828E6
effectSkip      dd 004CEBD5h    ; fld dword ptr [esi]: the sound part of the same function, after the BString's free

.code

; Replaces push 0BA1D6Ch (L"NavelCannon", 5 bytes) at 0x4CEBA1, in FUN_004CEB37, the broadside fire step's effect of
; one shot (called at 0x4CEA02, and by broadsideBothSides for the other side): EDI = the unit action, ESI = the muzzle's
; direction (the third argument), EBX = the effect manager [[0C66240h]+0C1A0h], [esp+1Ch] = the effect's matrix (a
; local; its position was filled at 0x4CEB87..0x4CEB97), [esp+0A8h] = the target and [esp+0ACh] = the muzzle's position
; (the caller's, which the launch reads after this function: not to be written). UhcBroadsideShot gives the wide name to
; push, or 0 for none: then the code that builds the name's BString, places the effect (0x4828E6) and frees the BString
; (0x4CEBA1..0x4CEBD4, balanced on the stack) is skipped and the sound part runs as stock. EAX, ECX and EDX are written
; before they are read on both paths; no x87 value is live.
UhcBroadsideShotHook PROC
    TRACE_ONCE "broadside shot (0x4CEBA1)"
    push ecx
    push edx
    lea eax, [esp+24h]              ; the matrix: [esp+1Ch] at the site
    mov ecx, [esp+0B4h]             ; the muzzle's position: [esp+0ACh] at the site
    mov edx, [esp+0B0h]             ; the target: [esp+0A8h] at the site
    push eax
    push ecx
    push edx
    push edi
    call UhcBroadsideShot           ; EAX = the set's name (wide), or 0
    pop edx
    pop ecx
    test eax, eax
    jz none
    push eax
    jmp effectNext
none:
    jmp effectSkip
UhcBroadsideShotHook ENDP

END
