; Hooks for increasingTrainBlocks (src/features/increasingblocks.cpp): the head of the block count lookup
; FUN_008D175D and the subtype BlockTrainCount's call of its setter 0x8D5A0E (0x8D9033).
.686
.model flat, c
option casemap :none

include common.inc

UhcIbtBlockCount    PROTO STDCALL player:DWORD, building:DWORD, unit:DWORD, retAddr:DWORD, ebxReg:DWORD, ebpReg:DWORD, headEsp:DWORD
UhcIbtSetBlockCount PROTO STDCALL player:DWORD, building:DWORD, unit:DWORD, count:DWORD

.data
countNext   dd 008D1762h    ; push ebp
setter      dd 008D5A0Eh    ; the stock setter, thiscall(player, building, unit, count), ret 0Ch

.code

; Replaces push ebx / mov ebx,[esp+8] (5 bytes) at 0x8D175D, int thiscall(player = ECX, building, unit), ret 8.
; The key answers for its own (building, unit) pairs; 80000000h lets the stock function run.
UhcBlockCountHook PROC
    TRACE_ONCE "increasingTrainBlocks block count (0x8D175D)"
    mov eax, esp
    push ecx
    push eax                        ; the stack at the head
    push ebp
    push ebx
    push dword ptr [eax]            ; the caller's return address
    push dword ptr [eax+8]          ; unit
    push dword ptr [eax+4]          ; building
    push ecx                        ; player
    call UhcIbtBlockCount
    pop ecx
    cmp eax, 80000000h
    je stock
    ret 8
stock:
    push ebx
    mov ebx, dword ptr [esp+8]
    jmp countNext
UhcBlockCountHook ENDP

; Replaces call 8D5A0Eh (5 bytes) at 0x8D9033: ECX = the player, [esp+4] building, [esp+8] unit, [esp+0Ch] count.
UhcBlockCountSetHook PROC
    TRACE_ONCE "increasingTrainBlocks BlockTrainCount (0x8D9033)"
    push ecx
    mov eax, esp
    push dword ptr [eax+10h]        ; count
    push dword ptr [eax+0Ch]        ; unit
    push dword ptr [eax+8]          ; building
    push ecx                        ; player
    call UhcIbtSetBlockCount
    pop ecx
    jmp setter                      ; its ret 0Ch returns to 0x8D9038
UhcBlockCountSetHook ENDP

END
