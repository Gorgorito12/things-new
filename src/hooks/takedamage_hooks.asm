; The TakeDamage wrapper's entry and trampoline (takedamage.cpp), shared by every key that acts on a hit
; (damageOverTime, damagePropagation). Entered through a jmp written over the stock code at 0x49B3D9.
.686
.model flat, c
option casemap :none

include common.inc

EXTERNDEF g_uhcTakeDamage:DWORD         ; float fastcall(unit, -, the 13 stock arguments)

.data
takeDamageBody      dd 0049B3DFh    ; cmp byte ptr [esp+0C0h],1, after the stolen sub esp,8Ch

.code

; Replaces sub esp,8Ch (6 bytes) at 0x49B3D9, the entry of TakeDamage FUN_0049B3D9 (float thiscall(unit,
; 13 arguments), ret 34h). The frame is unchanged, so the fastcall wrapper receives it as its own: ECX = the
; unit hit, the stack arguments in place.
UhcTakeDamageHook PROC
    TRACE_ONCE "TakeDamage (0x49B3D9)"
    jmp g_uhcTakeDamage
UhcTakeDamageHook ENDP

; The stock TakeDamage for the wrapper and for keys that deal damage of their own: the stolen instruction, then
; the rest of the function.
UhcTakeDamageStock PROC
    sub esp, 8Ch
    jmp takeDamageBody
UhcTakeDamageStock ENDP

END
