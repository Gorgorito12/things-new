; Hook for landBroadside. Entered through a jmp written over the stock code; it leaves through an
; explicit jmp to a verified continuation (docs/engine-symbols.md, "Broadside attacks").
.686
.model flat, c
option casemap :none

include common.inc

UhcLandBroadsideSetup PROTO STDCALL action:DWORD

.data
rawBitTest      dd 0044CAC4h    ; bool thiscall(proto, int abstractIndex), ret 4
setupNext       dd 005033CFh    ; mov ecx,[edi+4]: the set-up of the firing slots

.code

; Replaces 0x5033C0..0x5033CE (push 1 / call 44CAC4h / cmp al,1 / jne 50353Ch) in FUN_0050339A, the set-up
; of a BroadsideAttack action. EDI = the action; its owner unit [edi+10h] and the owner's proto (ECX, loaded
; at 0x5033B5) were tested non-null. Stock gives firing slots only to a ship (abstract bit 1); the hook gives
; them to any owner, so a land unit whose model has MuzzleR / MuzzleL points fires broadsides too. A ship
; takes the stock path unchanged. EAX and EDX are written before they are read after the continuation
; (0x5033CF reloads ECX). The C++ side only logs.
UhcLandBroadsideHook PROC
    TRACE_ONCE "landBroadside (0x5033C0)"
    push 1
    call rawBitTest                 ; stolen: is the owner a Ship?
    cmp al, 1
    je ship
    pushad
    push edi
    call UhcLandBroadsideSetup
    popad
ship:
    jmp setupNext
UhcLandBroadsideHook ENDP

END
