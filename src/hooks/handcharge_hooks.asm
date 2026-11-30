; handReachCharge and handChargeRetarget (features/handcharge.cpp). Entered through jmps written over the stock code,
; left through explicit jmps to verified continuations.
.686
.model flat, c
option casemap :none

include common.inc

UhcHandApproachRange PROTO STDCALL :DWORD
UhcHandStateZero PROTO STDCALL :DWORD, :DWORD

EXTERNDEF g_uhcHandReachOn:DWORD     ; above 0 while handReachCharge is applied
EXTERNDEF g_uhcHandStateZeroOn:DWORD ; above 0 while either key is applied

.data
approachNext    dd 004B2B90h    ; jle 4B7602h, on the flags of cmp [esi+50h],0 at 0x4B2B85
notInRange      dd 0048D8AFh    ; mov ecx,[esi+4]: the stock path for a target out of range
strikeStart     dd 004A859Bh    ; the stock path for a target in range: the strike starts
updateEnd       dd 0048A728h    ; pop edi / pop esi / pop ebx / add esp,8 / ret: the update's epilogue

.code

; Replaces mov edx,[esi+24h] / mov [esp+0Ch],edx (7 bytes) at 0x4B2B89, in the attack unit action's setState(0)
; (vtable 0xB96278 +34h, case 0x4B2B07). ESI = the unit action; [esp+0Ch] (a local) is the tolerance of the approach
; Move that 0x4B7474 or 0x4B3770 creates next, stock the attack's max range [esi+24h]. UhcHandApproachRange returns
; the tolerance to use (the bits of a float): [esi+24h], or the approach distance of a long hand attack. The flags of
; cmp [esi+50h],0 (0x4B2B85) are kept for the jle at 0x4B2B90; EAX and ECX are kept, EDX is the tolerance, as stock.
UhcHandApproachHook PROC
    TRACE_ONCE "handReachCharge approach (0x4B2B89)"
    pushfd
    cmp g_uhcHandReachOn, 0
    je stock
    push eax
    push ecx
    push esi
    call UhcHandApproachRange
    mov edx, eax
    pop ecx
    pop eax
    popfd
    mov dword ptr [esp+0Ch], edx
    jmp approachNext
stock:
    popfd
    mov edx, dword ptr [esi+24h]
    mov dword ptr [esp+0Ch], edx
    jmp approachNext
UhcHandApproachHook ENDP

; Replaces cmp bl,1 / je 4A859Bh (9 bytes) at 0x48D8A6, in the attack update FUN_0048A330's state 0 (case 0x48D878).
; ESI = the unit action, BL = 1 when the target is in range (vtable +CCh with [esi+24h], 0x48A5C8). UhcHandStateZero
; returns 0 for the stock decision, 1 to strike now (0x4A859B), 2 to end this update (0x48A728: keep walking, or a new
; target was set and the approach restarted). EAX, ECX and EDX are free here: every continuation loads them first.
UhcHandStateZeroHook PROC
    TRACE_ONCE "handReachCharge / handChargeRetarget state 0 (0x48D8A6)"
    cmp g_uhcHandStateZeroOn, 0
    je stock
    movzx eax, bl
    push eax
    push esi
    call UhcHandStateZero
    cmp eax, 1
    je strike
    cmp eax, 2
    je finish
stock:
    cmp bl, 1
    je strike
    jmp notInRange
strike:
    jmp strikeStart
finish:
    jmp updateEnd
UhcHandStateZeroHook ENDP

END
