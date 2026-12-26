; The Train queue hooks (src/trainqueue.cpp), shared by roundRobinTrain and increasingTrainBlocks. Each re-executes
; the stock instructions it replaces and leaves through a jmp to the verified continuation.
.686
.model flat, c
option casemap :none

include common.inc

UhcTrainEnqueued     PROTO STDCALL action:DWORD, player:DWORD, added:DWORD
UhcTrainEntryCancel  PROTO STDCALL action:DWORD, index:DWORD
UhcTrainCancelRefund PROTO STDCALL action:DWORD

.data
enqueueNext      dd 009EB2FCh    ; mov eax,[edx+3C0h]
entryCancelNext  dd 009EB368h    ; mov ebx,[eax+44h]
refundLoopNext   dd 009EB572h    ; jle 9EB62Fh (reads the flags of cmp [esi+74h],edi)

.code

; Replaces mov edx,[0C66234h] (6 bytes) at 0x9EB2F6, the enqueue FUN_009EAC35's tail after its entry loop:
; EBX = the player, [esp+14h] = the action, [esp+34h] = the entries added.
UhcTrainEnqueueTailHook PROC
    TRACE_ONCE "train enqueue tail (0x9EB2F6)"
    pushad
    mov eax, dword ptr [esp+20h+14h]
    mov edx, dword ptr [esp+20h+34h]
    invoke UhcTrainEnqueued, eax, ebx, edx
    popad
    mov edx, dword ptr ds:[0C66234h]
    jmp enqueueNext
UhcTrainEnqueueTailHook ENDP

; Replaces push ecx / mov eax,[ecx+10h] / push ebx (5 bytes) at 0x9EB363, the head of the one-entry cancel
; FUN_009EB363, bool thiscall(action, index), ret 4.
UhcTrainEntryCancelHook PROC
    TRACE_ONCE "train entry cancel (0x9EB363)"
    pushad
    mov eax, dword ptr [esp+20h+4]
    invoke UhcTrainEntryCancel, ecx, eax
    popad
    push ecx
    mov eax, dword ptr [ecx+10h]
    push ebx
    jmp entryCancelNext
UhcTrainEntryCancelHook ENDP

; Replaces cmp [esi+74h],edi / mov [esp+1Ch],edi (7 bytes) at 0x9EB56B, the Train setState's refund of every entry
; (ESI = the action, EDI = 0).
UhcTrainCancelRefundHook PROC
    TRACE_ONCE "train cancel refund (0x9EB56B)"
    pushad
    invoke UhcTrainCancelRefund, esi
    popad
    cmp dword ptr [esi+74h], edi
    mov dword ptr [esp+1Ch], edi
    jmp refundLoopNext
UhcTrainCancelRefundHook ENDP

END
