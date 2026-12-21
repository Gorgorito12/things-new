; minUILayout (features/minuilayout.cpp): the map view's bottom inset and the place of the command grid, for a layout
; that has the marker gadget uhcMinUILayout. Both are entered through a jmp written over the stock code and leave
; through an explicit jmp to the stock continuation; without the marker each does what stock does.
.686
.model flat, c
option casemap :none

include common.inc

UhcMinLayoutOn PROTO STDCALL                              ; bool: the layout has the marker
UhcGridOffset PROTO STDCALL panel:DWORD, gridHeight:DWORD  ; int: from the commands row's top to the grid's

.data
mapViewGo   dd 004159E8h    ; pop edi / esi / ebp / ebx / ret 8: the inset function's end
gridGo      dd 004628AEh    ; add dword ptr [esp+18h], ecx: the grid's top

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

; Replaces 0x4628A7..0x4628AD (mov ecx,1 / sub ecx,edi) in the grid placement 0x46280A: EBP = the command panel
; object, EDI = the grid's height in pixels; ECX gets what is added to the top of the commands row to have the grid's
; top. EAX, ECX and EDX are dead at 0x4628AE (ECX is the result).
UhcGridPlace PROC
    TRACE_ONCE "minUILayout grid place (0x4628A7)"
    push edi
    push ebp
    call UhcGridOffset
    mov ecx, eax
    jmp gridGo
UhcGridPlace ENDP

END
