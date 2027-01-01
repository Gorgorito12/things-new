; ifTechObtainableOverLimit (src/features/overlimitshipment.cpp). Entered through jmps written over the stock code;
; they leave through the replaced instructions, re-executed here, and an explicit jmp to a verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcOverLimitDeliver PROTO STDCALL card:DWORD, unitProto:DWORD
EXTERN g_overLimitGate:DWORD

.data
overLimitGateNext dd 008D8E09h  ; call 511924h: the gate tech's status
overLimitDeliver  dd 008D8F5Bh  ; mov edx,[esp+24h]: the delivery of a batch that fits

.code

; Replaces 0x8D8E02..0x8D8E08 (mov edx,[esp+30h] / push edx / mov ecx,esi) at the start of case 61h of the player
; Data apply FUN_008D842B: [esp+30h] is the effect's gate tech, kept for the hook below. The call that follows
; consumes the push.
UhcOverLimitGateHook PROC
    TRACE_ONCE "ifTechObtainableOverLimit gate (0x8D8E02)"
    mov edx, dword ptr [esp+30h]
    mov g_overLimitGate, edx
    push edx
    mov ecx, esi
    jmp overLimitGateNext
UhcOverLimitGateHook ENDP

; Replaces 0x8D8F51..0x8D8F5A (pop edi / pop esi / pop ebp / pop ebx / add esp,0Ch / ret 1Ch), reached when the
; batch does not fit and the card has tech flag 38h. AL = 1 (the return value). The frame is the case's:
; [esp+24h] the card, [esp+2Ch] the proto. ESI = the player, which the delivery reads; the callee keeps ESI, EDI,
; EBX and EBP.
UhcOverLimitHook PROC
    TRACE_ONCE "ifTechObtainableOverLimit (0x8D8F51)"
    push eax
    mov eax, dword ptr [esp+4+24h]
    mov edx, dword ptr [esp+4+2Ch]
    invoke UhcOverLimitDeliver, eax, edx
    test al, al
    pop eax
    jne deliver
    pop edi
    pop esi
    pop ebp
    pop ebx
    add esp, 0Ch
    ret 1Ch
deliver:
    jmp overLimitDeliver
UhcOverLimitHook ENDP

END
