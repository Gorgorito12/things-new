; minUILayout (features/minuilayout.cpp): the map view's bottom inset, for a layout that has the marker gadget
; uhcMinUILayout. It is entered through a jmp written over the stock code and leaves through an explicit jmp to the
; stock continuation; without the marker it does what stock does.
.686
.model flat, c
option casemap :none

include common.inc

UhcMinLayoutOn PROTO STDCALL                              ; bool: the layout has the marker

.data
mapViewGo   dd 004159E8h    ; pop edi / esi / ebp / ebx / ret 8: the inset function's end

.code

; Replaces 0x44FC12..0x44FC19 (mov [ebp],eax / jmp 4159E8h) in the match screen's inset function 0x415920: EAX is the
; height the command panel takes from the map view at the bottom of the screen, EBP the out pointer (0 already
; written there). With the marker it stays 0, so the map fills the screen. All registers but ESP are dead after.
UhcMapViewInset PROC
    TRACE_ONCE "minUILayout map view inset (0x44FC12)"
    push eax
    call UhcMinLayoutOn
    test al, al
    pop eax
    jnz whole
    mov dword ptr [ebp], eax
whole:
    jmp mapViewGo
UhcMapViewInset ENDP

END
