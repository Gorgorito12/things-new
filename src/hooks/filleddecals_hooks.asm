; filledDecals (src/features/filleddecals.cpp): the two calls of the decals' walk that ask whether a unit is selected.
.686
.model flat, c
option casemap :none

include common.inc

EXTERN g_uhcFilledDecals:BYTE
UhcFilledDecal PROTO STDCALL selectionArg:DWORD, handleArg:DWORD, unitArg:DWORD, decalArg:DWORD

.code

; Calls 0x45D272 (land) and 0x4BD225 (water) of 0x44E641, bool thiscall(selection, unit handle*), ret 4. EBP is the
; unit and EDI its decal at both; the stock code reads AL. With the switch off, the stock function runs alone.
UhcFilledDecalsHook PROC
    cmp g_uhcFilledDecals, 0
    je stock
    TRACE_ONCE "filledDecals: the circle of a unit in view (0x45D272, 0x4BD225)"
    push edi
    push ebp
    push dword ptr [esp+0Ch]
    push ecx
    call UhcFilledDecal
    ret 4
stock:
    push 0044E641h
    ret
UhcFilledDecalsHook ENDP

END
