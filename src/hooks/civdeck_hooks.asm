; civDeckSize: the head of the max deck size 0x7EEFF7, int thiscall(database, level), ret 4.
; Entered through a jmp over mov edx,[esp+4] / test edx,edx (6 bytes), which the hook runs itself
; before it goes on at 0x7EEFFD (jl, on those flags); nothing is relocated. The stock body returns
; here, then UhcCivDeckSizeCap lowers the result for the home city's civ, found in the caller's
; callee-saved register (EBX, ESI, EDI or EBP by return address), which the body never touches.
.686
.model flat, c
option casemap :none

include common.inc

UhcCivDeckSizeCap PROTO STDCALL database:DWORD, retAddr:DWORD, deckSize:DWORD, rEbx:DWORD, rEsi:DWORD, rEdi:DWORD, rEbp:DWORD

.data
civDeckBody dd 007EEFFDh    ; jl 7EF01Eh, after the replaced head

.code

UhcCivDeckSizeHook PROC
    TRACE_ONCE "civDeckSize (0x7EEFF7)"
    push ecx                    ; the database; [esp+4] = return address, [esp+8] = level
    push dword ptr [esp + 8]    ; the level again, for the stock body
    call stockBody              ; ECX = database; the body's ret 4 pops the copy
    pop ecx
    push ebp
    push edi
    push esi
    push ebx
    push eax                    ; the stock result
    push dword ptr [esp + 14h]  ; the caller's return address
    push ecx
    call UhcCivDeckSizeCap
    ret 4
stockBody:
    mov edx, [esp + 4]          ; the replaced head
    test edx, edx
    jmp civDeckBody
UhcCivDeckSizeHook ENDP

END
