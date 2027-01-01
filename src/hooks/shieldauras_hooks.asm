; shieldAuras (src/features/shieldauras.cpp). One hook in the aura update FUN_009D033E.
.686
.model flat, c
option casemap :none

include common.inc

UhcShieldScan PROTO STDCALL action:DWORD

.data
auraScan dd 009CFF9Ah       ; thiscall(action, IdList*), ret 4

.code

; Replaces the target of the call at 0x9D0443: the scan 0x9CFF9A, thiscall(action, list), ret 4. ECX = the aura's
; action. The C++ code sets its range, then the stock scan runs with the caller's own argument and return.
UhcShieldScanHook PROC
    TRACE_ONCE "shieldAuras scan (0x9D0443)"
    push ecx
    invoke UhcShieldScan, ecx
    pop ecx
    jmp auraScan
UhcShieldScanHook ENDP

END
