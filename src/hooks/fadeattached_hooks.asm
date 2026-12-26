; The hook of fadeAttached, at the call that draws one model hung on another (the loop at 0x40E34F of 0x40D12F). It is entered
; through a jmp written over that call and leaves through an explicit jmp to the instruction after it.
.686
.model flat, c
option casemap :none

include common.inc

UhcFadeAttachedShare PROTO STDCALL visual:DWORD, index:DWORD
EXTERN g_uhcFades:DWORD

RENDERER    EQU 0C66044h            ; the renderer
MODE        EQU 7514h               ; and in it the mode in which a model is drawn: 2 the shadows, 9 with a share of its colour

.data
drawModel   dd 0040D12Fh            ; bool thiscall(visual, matrix, bool), ret 8
drawColour  dd 0044ED02h            ; thiscall(renderer+68DCh, int share of 255, bool), ret 8
drawnNext   dd 0040E532h            ; mov edx,[esp+3Ch]

.code

; Replaces call 40D12Fh (5 bytes) at 0x40E52D: ECX = EDI = the hung model's visual, EBX = its place in the list of EBP, the
; visual it hangs on; the two arguments are pushed. After it EDX is written before any read, and EAX and ECX at 0x40E35A.
UhcFadeAttachedHook PROC
    TRACE_ONCE "fadeAttached (0x40E52D)"
    cmp g_uhcFades, 0
    je stock
    push ebx
    push ebp
    call UhcFadeAttachedShare
    cmp eax, 255
    jge stock
    test eax, eax
    jle gone
    mov edx, ds:[RENDERER]
    mov ecx, [edx+MODE]
    cmp ecx, 2
    je whole                        ; a shadow is there or not
    cmp ecx, 9
    je whole                        ; the unit itself fades, with a share of its own
    push ecx                        ; the mode of before
    mov dword ptr [edx+MODE], 9
    lea ecx, [edx+68DCh]
    push 0
    push eax
    call drawColour
    mov eax, [esp+4]                ; the matrix
    mov edx, [esp+8]
    push edx
    push eax
    mov ecx, edi
    call drawModel
    pop ecx
    mov edx, ds:[RENDERER]
    mov [edx+MODE], ecx
gone:
    add esp, 8
    jmp drawnNext
whole:
    cmp eax, 128
    jl gone
stock:
    mov ecx, edi
    call drawModel                  ; stolen
    jmp drawnNext
UhcFadeAttachedHook ENDP

END
