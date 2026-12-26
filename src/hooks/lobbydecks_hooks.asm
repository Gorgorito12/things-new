; lobbyDecks (src/features/lobbydecks.cpp). Nothing is relocated: each hook runs the bytes it replaced itself and
; leaves through an explicit jmp to the verified continuation, or returns as the stock code it replaces does.
.686
.model flat, c
option casemap :none

include common.inc

UhcLobbyDecksMessage PROTO STDCALL lobbyPage:DWORD, msgType:DWORD, gadget:DWORD
UhcLobbyDecksSlotRefresh PROTO STDCALL slot:DWORD
UhcLobbyDecksModeHc PROTO STDCALL mode:DWORD
UhcLobbyDecksLayout PROTO STDCALL ui:DWORD

.data
messageBody     dd 008B984Dh    ; the page's handler after mov eax,[esp+4] / sub esp,38h
slotBody        dd 007753A6h    ; the slot refresh after push ecx / push esi / mov esi,ecx / mov ecx,[esi+0Ch]
layoutBody      dd 0086752Dh    ; the panel layout after mov eax,[0C66244h] / sub esp,1Ch

.code

; BMPGameSetupPage's message handler 0x8B9846, thiscall(ECX = the page, [esp+4] type, [esp+8] gadget, [esp+0Ch]
; arg), ret 0Ch. A click on a Decks button is handled by the helper (it returns 1 and the stock handler never sees
; it); everything else runs the stock handler unchanged.
UhcLobbyDecksMessageHook PROC
    TRACE_ONCE "lobbyDecks lobby page message (0x8B9846)"
    push ecx
    push dword ptr [esp + 0Ch]  ; gadget
    push dword ptr [esp + 0Ch]  ; type
    push ecx
    call UhcLobbyDecksMessage
    pop ecx
    test eax, eax
    jnz handled
    mov eax, [esp + 4]          ; the replaced head
    sub esp, 38h
    jmp messageBody
handled:
    mov eax, 1
    ret 0Ch
UhcLobbyDecksMessageHook ENDP

; The lobby slot's refresh 0x77539F, thiscall(ECX = the slot, [esp+4] bool), ret 4. The helper shows the slot's
; Decks button for the local player only, greyed while Ready; then the stock refresh runs unchanged.
UhcLobbyDecksSlotHook PROC
    TRACE_ONCE "lobbyDecks slot refresh (0x77539F)"
    pushad
    push ecx
    call UhcLobbyDecksSlotRefresh
    popad
    push ecx                    ; the replaced head
    push esi
    mov esi, ecx
    mov ecx, [esi + 0Ch]
    jmp slotBody
UhcLobbyDecksSlotHook ENDP

; The home city of a mode, 0x40750F, at its last case (0x407547: xor eax,eax / ret 4), ECX = the mode or 0. Stock
; returns 0 there; the helper returns the deck builder's home city while it is open over the LAN lobby (mode type
; 5), else 0 too.
UhcLobbyDecksModeHook PROC
    TRACE_ONCE "lobbyDecks mode home city (0x407547)"
    push ecx
    push ecx
    call UhcLobbyDecksModeHc
    pop ecx
    ret 4
UhcLobbyDecksModeHook ENDP

; HomeCityUI's panel layout 0x867525, thiscall(ECX = the HomeCityUI), plain ret. When it is the lobby's and its mode
; is back at 0 (the deck builder's OK or Cancel), the helper hides it; then the stock layout runs unchanged.
UhcLobbyDecksLayoutHook PROC
    TRACE_ONCE "lobbyDecks home city layout (0x867525)"
    pushad
    push ecx
    call UhcLobbyDecksLayout
    popad
    mov eax, dword ptr ds:[0C66244h]    ; the replaced head
    sub esp, 1Ch
    jmp layoutBody
UhcLobbyDecksLayoutHook ENDP

END
