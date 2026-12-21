; The hook of broadsideMuzzleEffect (features/broadsidemuzzle.cpp): the particle set placed at the muzzle of a broadside
; shot, entered through a jmp written over the stock push of its name and left through an explicit jmp to a verified
; continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcBroadsideMuzzleEffectName PROTO STDCALL :DWORD

.data
effectNext      dd 004CEBA6h    ; lea ecx,[esp+10h] / call 401A12h: the BString of the name, then the effect 0x4828E6
effectSkip      dd 004CEBD5h    ; fld dword ptr [esi]: the sound part of the same function, after the BString's free

.code

; Replaces push 0BA1D6Ch (L"NavelCannon", 5 bytes) at 0x4CEBA1, in FUN_004CEB37, the broadside fire step's effect of
; one shot (its only caller 0x4CEA02): EDI = the unit action, EBX = the effect manager [[0C66240h]+0C1A0h], ESI the
; muzzle position. UhcBroadsideMuzzleEffectName gives the wide name to push (the stock one when the action has no
; <BroadsideMuzzleEffect>), or 0 for none: then the code that builds the name's BString, places the effect (0x4828E6)
; and frees the BString (0x4CEBA1..0x4CEBD4, balanced on the stack) is skipped and the sound part runs as stock.
; EAX, ECX and EDX are written before they are read on both paths; no x87 value is live.
UhcBroadsideMuzzleEffectHook PROC
    TRACE_ONCE "broadsideMuzzleEffect (0x4CEBA1)"
    push ecx
    push edx
    push edi
    call UhcBroadsideMuzzleEffectName   ; EAX = the set's name (wide), or 0
    pop edx
    pop ecx
    test eax, eax
    jz none
    push eax
    jmp effectNext
none:
    jmp effectSkip
UhcBroadsideMuzzleEffectHook ENDP

END
