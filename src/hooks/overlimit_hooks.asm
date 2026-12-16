; ifTechObtainableOverLimit (src/features/overlimitshipment.cpp). Entered through a jmp written over the stock
; return at 0x8D8F51; it leaves through that return, re-executed here, or an explicit jmp to the delivery.
.686
.model flat, c
option casemap :none

include common.inc

UhcOverLimitDeliver PROTO STDCALL card:DWORD, gate:DWORD, unitProto:DWORD

.data
overLimitDeliver dd 008D8F5Bh   ; mov edx,[esp+24h]: the delivery of a batch that fits

.code

; Replaces 0x8D8F51..0x8D8F5A (pop edi / pop esi / pop ebp / pop ebx / add esp,0Ch / ret 1Ch) of the player Data
; apply FUN_008D842B, case 61h, reached when the batch does not fit and the card has tech flag 38h. AL = 1 (the
; return value). The frame is the case's: [esp+24h] the card, [esp+2Ch] the proto, [esp+30h] the gate tech.
; ESI = the player, which the delivery reads; the callee keeps ESI, EDI, EBX and EBP.
UhcOverLimitHook PROC
    TRACE_ONCE "ifTechObtainableOverLimit (0x8D8F51)"
    push eax
    mov eax, dword ptr [esp+4+24h]
    mov ecx, dword ptr [esp+4+30h]
    mov edx, dword ptr [esp+4+2Ch]
    invoke UhcOverLimitDeliver, eax, ecx, edx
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
