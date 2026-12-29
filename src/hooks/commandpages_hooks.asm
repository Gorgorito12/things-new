; Hooks for commandPages (src/features/commandpages.cpp) in FUN_00996A04, which lays the modes of the selected unit out
; after the command panel's buttons, on the same grid. The buttons themselves go through the shared hook of
; panelbuttons.*. Interface only.
.686
.model flat, c
option casemap :none

include common.inc

UhcPagesModesStart PROTO STDCALL panel:DWORD
UhcPagesModeCell PROTO STDCALL frame:DWORD

.data
modesNext dd 00996A0Ah    ; mov eax,[0C66228h]
cellNext  dd 00996D12h    ; push eax: the cell's gadget is looked up
cellSkip  dd 00996F67h    ; mov eax,[esp+18h]: the next mode

.code

; 0x996A04, the head: sub esp,3A4h (6 B). ECX = the panel. The row it starts in is set here.
UhcPagesModesHook PROC
    TRACE_ONCE "commandPages unit modes (0x996A04)"
    pushad
    push ecx
    call UhcPagesModesStart
    popad
    sub esp, 3A4h
    jmp modesNext
UhcPagesModesHook ENDP

; 0x996D0B: mov eax,[ecx+edx*4+1B4h] (7 B), the handle of a mode's cell. [esp+1Ch] the panel, [esp+18h] the column. The
; C++ side returns the handle, or -1 to leave the mode out: the loop then goes on at 0x996F67 (the same ESP), which reads
; its registers again. EBX (the mode's state) and ESI are used further on.
UhcPagesModeCellHook PROC
    TRACE_ONCE "commandPages cell of a unit mode (0x996D0B)"
    push ebx
    push esi
    lea eax, [esp+8]
    push eax
    call UhcPagesModeCell
    pop esi
    pop ebx
    cmp eax, -1
    je leaveOut
    jmp cellNext
leaveOut:
    jmp cellSkip
UhcPagesModeCellHook ENDP

END
