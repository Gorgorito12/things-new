; Hooks for roundRobinTrain (#122):
;  - Head of FUN_009EA5F8 (<multipleblocktrain> spawn, called once per finished Train entry at 0x9EB931): free units;
;  - Heads of FUN_0094CF27 (tech activate) and FUN_0094CDB3 (tech unresearch) for per-player research order;
;  - Two UI calls of the queue builder FUN_0045ECFF (0x69D6CE global training panel, 0x4BC7A3 selected building queue).
.686
.model flat, c
option casemap :none

include common.inc

UhcRoundRobinOnSpawn      PROTO STDCALL action:DWORD, entryOffset:DWORD, spawned:DWORD, a5:DWORD
UhcRoundRobinOnTechActive PROTO STDCALL techNode:DWORD, player:DWORD
UhcRoundRobinOnTechLost   PROTO STDCALL techNode:DWORD, player:DWORD
UhcRoundRobinBuildQueue   PROTO STDCALL actionMgr:DWORD, queueArr:DWORD

.data
spawnNext           dd 009EA5FFh    ; mov ecx,[edi+10h]
techActivateNext    dd 0094CF31h    ; jne 94CF3Ah (reads ZF from test ebp,ebp)
techUnresearchNext  dd 0094CDBDh    ; jne 94CDC6h (reads ZF from test ebx,ebx)

.code

; Replaces sub esp,40h / push ebx / push edi / mov edi,ecx (7 bytes) at 0x009EA5F8, the head of the block list
; spawn, bool thiscall(action = ECX, proto, a5, spawned, out), ret 10h, called once per finished Train entry at
; 0x9EB931. The caller keeps the entry's byte offset in its [esp+18h] (0x9EB848), which is [esp+2Ch] here.
; The key spawns the free units of the entry's cycle place, then the stock function runs as before.
UhcRoundRobinSpawnHook PROC
    TRACE_ONCE "roundRobinTrain spawn (0x9EA5F8)"
    pushad
    mov eax, dword ptr [esp+20h+2Ch]    ; the entry's byte offset in the caller's frame
    mov edx, dword ptr [esp+20h+0Ch]    ; spawned
    mov esi, dword ptr [esp+20h+08h]    ; a5
    invoke UhcRoundRobinOnSpawn, ecx, eax, edx, esi
    popad
    sub esp, 40h
    push ebx
    push edi
    mov edi, ecx
    jmp spawnNext
UhcRoundRobinSpawnHook ENDP

; Stock trampoline for FUN_0094CF27 (10 stolen bytes + jmp 0x0094CF31).
UhcRoundRobinTechActivateStock PROC
    push ebp
    mov ebp, dword ptr [esp + 8]
    test ebp, ebp
    push esi
    mov esi, ecx
    jmp techActivateNext
UhcRoundRobinTechActivateStock ENDP

; Replaces 10 bytes at 0x0094CF27 (bool __thiscall(techNode=ecx, player, a2, a3, a4, a5), ret 14h).
UhcRoundRobinTechActivateHook PROC
    TRACE_ONCE "roundRobinTrain techActivate (0x94CF27)"
    push ebp
    mov ebp, esp
    push ecx                        ; [ebp-4] = techNode
    push dword ptr [ebp + 18h]      ; a5
    push dword ptr [ebp + 14h]      ; a4
    push dword ptr [ebp + 10h]      ; a3
    push dword ptr [ebp + 0Ch]      ; a2
    push dword ptr [ebp + 08h]      ; player
    call UhcRoundRobinTechActivateStock
    test al, al
    jz short doneAct
    push eax
    push dword ptr [ebp + 08h]      ; player
    push dword ptr [ebp - 04h]      ; techNode
    call UhcRoundRobinOnTechActive
    pop eax
doneAct:
    add esp, 4
    pop ebp
    ret 14h
UhcRoundRobinTechActivateHook ENDP

; Stock trampoline for FUN_0094CDB3 (10 stolen bytes + jmp 0x0094CDBD).
UhcRoundRobinTechUnresearchStock PROC
    push ebx
    mov ebx, dword ptr [esp + 8]
    test ebx, ebx
    push esi
    mov esi, ecx
    jmp techUnresearchNext
UhcRoundRobinTechUnresearchStock ENDP

; Replaces 10 bytes at 0x0094CDB3 (bool __thiscall(techNode=ecx, player, unit), ret 8).
UhcRoundRobinTechUnresearchHook PROC
    TRACE_ONCE "roundRobinTrain techUnresearch (0x94CDB3)"
    push ebp
    mov ebp, esp
    push ecx                        ; [ebp-4] = techNode
    push dword ptr [ebp + 0Ch]      ; unit
    push dword ptr [ebp + 08h]      ; player
    call UhcRoundRobinTechUnresearchStock
    test al, al
    jz short doneUnr
    push eax
    push dword ptr [ebp + 08h]      ; player
    push dword ptr [ebp - 04h]      ; techNode
    call UhcRoundRobinOnTechLost
    pop eax
doneUnr:
    add esp, 4
    pop ebp
    ret 8
UhcRoundRobinTechUnresearchHook ENDP

; Replaces call 0x45ECFF (5 bytes) at 0x0069D6CE (global training panel unitTrainingPanel).
; Signature: int32_t __thiscall(actionManager=ecx, QueueArray* arr), ret 4.
UhcRoundRobinQueueBarHook PROC
    TRACE_ONCE "roundRobinTrain queueBar (0x69D6CE)"
    mov eax, dword ptr [esp + 4]
    push eax
    push ecx
    call UhcRoundRobinBuildQueue
    ret 4
UhcRoundRobinQueueBarHook ENDP

; Replaces call 0x45ECFF (5 bytes) at 0x004BC7A3 (selected building queue unitselectionpanel-stackQueue).
; Signature: int32_t __thiscall(actionManager=ecx, QueueArray* arr), ret 4.
UhcRoundRobinTrainPanelHook PROC
    TRACE_ONCE "roundRobinTrain trainPanel (0x4BC7A3)"
    mov eax, dword ptr [esp + 4]
    push eax
    push ecx
    call UhcRoundRobinBuildQueue
    ret 4
UhcRoundRobinTrainPanelHook ENDP

END
