; randomCivLobby and civlessPlayerGuard (src/features/randomciv.cpp). Nothing is relocated: each head hook runs the
; bytes it replaced itself and leaves through an explicit jmp to the verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcRandomCivHcSelected PROTO STDCALL observer:DWORD, hcRecord:DWORD
UhcRandomCivBeforeBool PROTO STDCALL settings:DWORD, id:DWORD, value:DWORD
UhcRandomCivPickerLoaded PROTO STDCALL picker:DWORD
UhcRandomCivOkAction PROTO STDCALL picker:DWORD
UhcRandomCivRowsFilled PROTO STDCALL listIface:DWORD, top:DWORD
UhcRandomCivRowSelected PROTO STDCALL listIface:DWORD
UhcCivlessGuard PROTO STDCALL player:DWORD, civArg:DWORD

.data
hcSelectedBody  dd 008B9759h    ; homeCitySelected after push ebp / push esi / mov esi,ecx / or ebp,-1
boolSetBody     dd 00A26348h    ; the bool setter after mov ecx,[ecx+8] / test ecx,ecx / je
boolSetNone     dd 00A2635Ch    ; its je target: xor al,al / ret 8
pickerNotify    dd 00712F54h    ; the loader's notify block (lea ecx,[esp+10h])
pickerNoNotify  dd 00712FB8h    ; the loader's je target, no notify
okActionBody    dd 0071276Ah    ; the OK action after sub esp,48h / push esi / mov esi,ecx
rowFillStock    dd 007117BFh    ; the picker's row fill, slot 0 of the vtable 0xBF5C30
rowSelectStock  dd 00711C06h    ; its selection change, slot 1
guardBody       dd 008D53F6h    ; the civ setter after sub esp,0Ch / mov eax,[0C66234h]

.code

; BMPGameSetupPage::homeCitySelected 0x8B9752, thiscall(ECX = page+5A8h, [esp+4] = the home city record), ret 4.
; The Random row's record is handled by the helper (it writes the random civ to the slot) and never reaches the
; stock body; any other record runs the stock function unchanged. EDX is not an argument here.
UhcRandomCivHcSelectedHook PROC
    TRACE_ONCE "randomCivLobby home city picked (0x8B9752)"
    push ecx
    push dword ptr [esp + 8]    ; the record
    push ecx
    call UhcRandomCivHcSelected
    pop ecx
    test eax, eax
    jnz handled
    push ebp                    ; the replaced head
    push esi
    mov esi, ecx
    or ebp, -1
    jmp hcSelectedBody
handled:
    ret 4
UhcRandomCivHcSelectedHook ENDP

; The lobby's network bool setter 0xA26341, bool thiscall(ECX = the lobby settings, [esp+4] = id, [esp+8] = value),
; ret 8; the slot's Ready click writes Ready through it (0x776A8F). Before the local Random slot becomes Ready, the
; helper draws its civ and picks the player's home city of it; it returns 0 to refuse (nothing is written).
UhcRandomCivBoolSetHook PROC
    TRACE_ONCE "randomCivLobby bool setting (0xA26341)"
    push ecx
    push dword ptr [esp + 0Ch]  ; value
    push dword ptr [esp + 0Ch]  ; id
    push ecx
    call UhcRandomCivBeforeBool
    pop ecx
    test eax, eax
    jz refuse
    mov ecx, [ecx + 8]          ; the replaced head
    test ecx, ecx
    je noSession
    jmp boolSetBody
noSession:
    jmp boolSetNone
refuse:
    xor al, al
    ret 8
UhcRandomCivBoolSetHook ENDP

; In the home city picker's loader FUN_00712DD4 at 0x712F4D, EBP = the picker, after the records are sorted, counted
; and one is selected. The helper adds the Random row to the lobby's picker; then the replaced
; cmp byte [esp+60h],0 / je runs on the stack the loader left (the helper keeps every register).
UhcRandomCivPickerLoadedHook PROC
    TRACE_ONCE "randomCivLobby picker loaded (0x712F4D)"
    pushfd
    pushad
    push ebp
    call UhcRandomCivPickerLoaded
    popad
    popfd
    cmp byte ptr [esp + 60h], 0
    je noNotify
    jmp pickerNotify
noNotify:
    jmp pickerNoNotify
UhcRandomCivPickerLoadedHook ENDP

; The epilogue of the picker's other loader (the answer to its home city query) at 0x71314A, ESI = the picker: the
; helper adds the Random row, then the replaced pop edi / pop esi / pop ebp / pop ecx / ret 0Ch runs here.
UhcRandomCivPickerQueriedHook PROC
    TRACE_ONCE "randomCivLobby picker query answered (0x71314A)"
    pushad
    push esi
    call UhcRandomCivPickerLoaded
    popad
    pop edi
    pop esi
    pop ebp
    pop ecx
    ret 0Ch
UhcRandomCivPickerQueriedHook ENDP

; The picker's OK action 0x712764, thiscall(ECX = picker), plain ret (a double click on a row, Enter). With the Random
; row selected the helper hands it to the lobby and hides the dialog, and the action returns; else the replaced head
; runs and the stock action goes on.
UhcRandomCivOkActionHook PROC
    TRACE_ONCE "randomCivLobby picker OK action (0x712764)"
    push ecx
    push ecx
    call UhcRandomCivOkAction
    pop ecx
    test eax, eax
    jnz handled
    sub esp, 48h                ; the replaced head
    push esi
    mov esi, ecx
    jmp okActionBody
handled:
    ret
UhcRandomCivOkActionHook ENDP

; Slot 0 of the picker's list interface (vtable 0xBF5C30), thiscall(ECX = picker+140h, a, b, top row), ret 0Ch:
; the stock row fill runs, then the helper puts the random flag and "?" on the Random row when it is visible.
UhcRandomCivRowFillHook PROC
    TRACE_ONCE "randomCivLobby picker rows (vtable 0xBF5C30)"
    push ecx
    push dword ptr [esp + 10h]  ; top row
    push dword ptr [esp + 10h]  ; b
    push dword ptr [esp + 10h]  ; a
    call rowFillStock           ; ECX = the interface; its ret 0Ch pops the copies
    pop ecx
    push eax                    ; whatever the stock fill left in EAX goes back to the caller
    push dword ptr [esp + 10h]  ; top row
    push ecx
    call UhcRandomCivRowsFilled
    pop eax
    ret 0Ch
UhcRandomCivRowFillHook ENDP

; Slot 1 of the picker's list interface (vtable 0xBF5C34), thiscall(ECX = picker+140h, a, b), ret 8, run when the
; selection changes: the stock highlight runs, then the helper notes whether the Random row is the one selected.
UhcRandomCivRowSelectHook PROC
    TRACE_ONCE "randomCivLobby picker selection (vtable 0xBF5C34)"
    push ecx
    push dword ptr [esp + 0Ch]  ; b
    push dword ptr [esp + 0Ch]  ; a
    call rowSelectStock         ; ECX = the interface; its ret 8 pops the copies
    pop ecx
    push eax
    push ecx
    call UhcRandomCivRowSelected
    pop eax
    ret 8
UhcRandomCivRowSelectHook ENDP

; The player civ setter FUN_008D53EE, bool thiscall(ECX = player, [esp+4] = civ), ret 4. Only when it is called by the
; game start's player setup (return address 0x7092E1 or 0x70A640) the helper may replace an invalid civ in the
; argument slot; then the replaced head runs and the stock body goes on.
UhcCivlessGuardHook PROC
    TRACE_ONCE "civlessPlayerGuard civ setter (0x8D53EE)"
    mov eax, [esp]
    cmp eax, 007092E1h
    je check
    cmp eax, 0070A640h
    jne resume
check:
    push ecx
    lea eax, [esp + 8]          ; the civ argument
    push eax
    push ecx
    call UhcCivlessGuard
    pop ecx
resume:
    sub esp, 0Ch                ; the replaced head
    mov eax, dword ptr ds:[00C66234h]
    jmp guardBody
UhcCivlessGuardHook ENDP

END
