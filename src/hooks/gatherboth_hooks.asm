; Hooks for gatherBoth: multi-resource gathering from marked units, extra stat panel resource rows,
; and next-target search acceptance for secondary resources.
; Each hook re-executes or replaces the stock code itself and leaves through an explicit jmp or ret
; to a verified continuation (docs/engine-symbols.md, "Two resources in one inventory").
.686
.model flat, c
option casemap :none

include common.inc

UhcGatherBothTick PROTO STDCALL action:DWORD, target:DWORD, invUnit:DWORD, inv:DWORD, elapsed:DWORD
UhcGatherBothStatRows PROTO STDCALL panel:DWORD, unit:DWORD, rowPtr:DWORD
UhcGatherBothHasWanted PROTO STDCALL candidate:DWORD, wanted:DWORD

.data
tickStockCont   dd 004ECEA6h    ; mov eax,[esi+70h] / push eax / add ecx,4 / call 44EFFFh
tickForcedCont  dd 006A8AABh    ; mov [esi+70h],ebp / jmp 4ECEA6h
tickExit        dd 004ED224h    ; pop ebx / pop ebp / pop edi / pop esi / add esp,1Ch / ret 4
statRowCont     dd 0069AE18h    ; call 4010CAh / jmp 4D771Dh
mainResourceFn  dd 004DBEC1h    ; int thiscall(unit): largest held resource

.code

; Replaces 0x4ECE9A..0x4ECEA5 (mov ebp,[ecx+10h] / cmp ebp,-1 / jne 6A8AABh, 12 B) in the gather
; tick FUN_004ECD87. On entry: ESI = action, EBX = target ([action+14h]), EBP = invUnit
; ([action+64h]), ECX = inv ([[invUnit+B4h]+94h], non-null), [esp+30h] = elapsed (float).
; For a marked target, UhcGatherBothTick handles all active resources and returns 1 -> jump to the
; function epilogue 0x4ED224. For any other target it returns 0 -> re-execute stock and continue.
UhcGatherBothTickHook PROC
    TRACE_ONCE "gatherBoth tick (0x4ECE9A)"
    push eax
    push ecx
    push edx
    push dword ptr [esp+0Ch+30h]        ; elapsed (original [esp+30h])
    push ecx                            ; inv
    push ebp                            ; invUnit
    push ebx                            ; target
    push esi                            ; action
    call UhcGatherBothTick
    test al, al
    pop edx
    pop ecx
    pop eax
    jne handled
    mov ebp, dword ptr [ecx+10h]        ; stolen 0x4ECE9A
    cmp ebp, -1                         ; stolen 0x4ECE9D
    jne forced                          ; stolen 0x4ECEA0
    jmp tickStockCont
forced:
    jmp tickForcedCont
handled:
    jmp tickExit
UhcGatherBothTickHook ENDP

; Replaces 0x69AE0F..0x69AE17 (add dword [esp+2Ch],1 / lea ecx,[esp+30h], 9 B) at the end of the
; stat panel's resource row (FUN_004D70ED cold). On entry: [esp+2Ch] = row index, [esp+38h] = unit,
; [esp+50h] = stat panel. Adds one row per extra resource held by the unit (up to the 9-row cap).
UhcGatherBothStatRowHook PROC
    TRACE_ONCE "gatherBoth stat row (0x69AE0F)"
    add dword ptr [esp+2Ch], 1          ; stolen 0x69AE0F
    push eax
    push ecx
    push edx
    lea eax, [esp+0Ch+2Ch]              ; &row
    push eax
    push dword ptr [esp+10h+38h]        ; unit (original [esp+38h])
    push dword ptr [esp+14h+50h]        ; panel (original [esp+50h])
    call UhcGatherBothStatRows
    pop edx
    pop ecx
    pop eax
    lea ecx, [esp+30h]                  ; stolen 0x69AE14
    jmp statRowCont
UhcGatherBothStatRowHook ENDP

; Replaces the target of call 4DBEC1h at 0x4EDF59 in the next-target search FUN_004DC1B0.
; ECX = candidate unit, EDI = wanted resource ID. Returns EDI when the candidate is marked and
; holds the wanted resource (> 1e-6) so the caller's cmp eax,edi accepts it; else tail-calls stock.
UhcGatherBothNextTargetCall PROC
    TRACE_ONCE "gatherBoth next target (0x4EDF59)"
    push ecx
    push edx
    push edi                            ; wanted resource
    push ecx                            ; candidate unit
    call UhcGatherBothHasWanted
    test al, al
    pop edx
    pop ecx
    jne matched
    jmp mainResourceFn
matched:
    mov eax, edi
    ret
UhcGatherBothNextTargetCall ENDP

END
