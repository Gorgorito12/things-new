; showButtonHotkeys: the three command panels' per-button points (each right after the button's click command is
; set on it, EDI the button gadget) and nothing else. Each hook re-executes the instruction it replaces and leaves
; through an explicit jmp to the verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcHotkeyButton PROTO STDCALL gadget:DWORD, click:DWORD

.data
cmdNext    dd 004625DAh    ; push edx / mov ecx,edi / call 4C555Dh (the shift-click command)
nativeNext dd 009AE084h    ; push ecx / mov ecx,edi / call 4C555Dh
routeNext  dd 009B7EC6h    ; push eax / mov ecx,edi / call 4C555Dh

.code

; 0x4625D3 in the command panel refresh FUN_0046188E (normal and minimised UI): lea edx,[esp+3C0h] (7 B). The click
; command is at [esp+1C0h], EDI the button.
UhcHotkeyCmdHook PROC
    TRACE_ONCE "showButtonHotkeys command panel (0x4625D3)"
    pushad
    lea eax, [esp+20h+1C0h]
    push eax
    push edi
    call UhcHotkeyButton
    popad
    lea edx, [esp+3C0h]
    jmp cmdNext
UhcHotkeyCmdHook ENDP

; 0x9AE07D in the native command panel FUN_009ACAF4 (a trading post on a native socket): lea ecx,[esp+348h] (7 B).
; The click command is at [esp+148h], EDI the button.
UhcHotkeyNativeHook PROC
    TRACE_ONCE "showButtonHotkeys native panel (0x9AE07D)"
    pushad
    lea eax, [esp+20h+148h]
    push eax
    push edi
    call UhcHotkeyButton
    popad
    lea ecx, [esp+348h]
    jmp nativeNext
UhcHotkeyNativeHook ENDP

; 0x9B7EBF in the trade route panel FUN_009B687E (a trading post on a trade route): lea eax,[esp+330h] (7 B). The
; click command is at [esp+130h], EDI the button.
UhcHotkeyRouteHook PROC
    TRACE_ONCE "showButtonHotkeys trade route panel (0x9B7EBF)"
    pushad
    lea eax, [esp+20h+130h]
    push eax
    push edi
    call UhcHotkeyButton
    popad
    lea eax, [esp+330h]
    jmp routeNext
UhcHotkeyRouteHook ENDP

END
