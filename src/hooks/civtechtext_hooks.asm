; civSpecificTechText (src/features/civtechtext.cpp): the calls of the two card rollover builders. Each call is
; pointed at a thunk that tells the key which home city the rollover is for, runs the stock builder with the caller's
; arguments where they are, and gives the key back its state before it returns to the caller.
.686
.model flat, c
option casemap :none

include common.inc

UhcCivTextCardEnter PROTO STDCALL returnAddress:DWORD, homeCity:DWORD
UhcCivTextCardLeave PROTO STDCALL

.data
cardRollover     dd 007103CEh   ; FUN_007103CE, cdecl(list, hc, tech, ...)
cardTreeRollover dd 00710991h   ; FUN_00710991, cdecl(out, hc, tech, a4, a5, list)

.code

; On entry [esp] is the caller's return address, [esp+4] the first argument, [esp+8] the home city. Enter keeps the
; return address on the key's own stack, which lets the thunk drop it: the builder then finds its arguments where the
; caller put them, below the thunk's own return address. Both builders are cdecl (the caller pops the arguments) and
; read neither ECX nor EDX on entry. Leave returns the saved return address in EAX; the builder's result goes back
; to EAX by the xchg, and ret goes to the caller. EBX, ESI, EDI and EBP are kept by the builder and by both calls.
CIVTEXT_CARD_THUNK MACRO name:REQ, target:REQ, text:REQ
name PROC
    TRACE_ONCE text
    push dword ptr [esp+8]          ; the home city
    push dword ptr [esp+4]          ; the return address, [esp] + one push
    call UhcCivTextCardEnter
    add esp, 4                      ; drop the return address: the arguments are now at [esp]
    call target
    push eax                        ; the builder's result
    call UhcCivTextCardLeave        ; EAX = the caller's return address
    xchg eax, dword ptr [esp]       ; the result in EAX, the return address on the stack
    ret
name ENDP
ENDM

CIVTEXT_CARD_THUNK UhcCivTextCardRollover, cardRollover, "civSpecificTechText card rollover (0x7103CE)"
CIVTEXT_CARD_THUNK UhcCivTextCardTreeRollover, cardTreeRollover, "civSpecificTechText card tree (0x710991)"

END
