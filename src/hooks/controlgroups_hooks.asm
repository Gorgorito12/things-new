; overlappingGroups (src/features/controlgroups.cpp): three calls of the control groups, redirected. Each hook passes
; the stock arguments on and returns as the function it stands for, which the C++ side calls.
.686
.model flat, c
option casemap :none

include common.inc

UhcGroupAddTakeOut PROTO STDCALL selectionArg:DWORD, unitArg:DWORD, groupArg:DWORD
UhcGroupReplaceFind PROTO STDCALL selectionArg:DWORD, unitArg:DWORD, groupArg:DWORD, byArmy:DWORD
UhcGroupReplaceAdd PROTO STDCALL selectionArg:DWORD, unitArg:DWORD, groupArg:DWORD

.code

; Call 0x931A50 of 0x4716FC, thiscall(selection, unit handle*), ret 4, in the add of a unit to a group 0x93197B. The
; group is that function's second argument: [esp+1Ch] at 0x931A30, so [esp+24h] here, after its push and this call.
UhcGroupAddTakeOutHook PROC
    TRACE_ONCE "overlappingGroups: a unit's other groups, as it joins one (0x931A50)"
    push dword ptr [esp+24h]
    push dword ptr [esp+8]
    push ecx
    call UhcGroupAddTakeOut
    ret 4
UhcGroupAddTakeOutHook ENDP

; Call 0x8EB846 of 0x92FC1A, bool thiscall(selection, unit handle*, int* group, bool byArmy), ret 0Ch.
UhcGroupReplaceFindHook PROC
    TRACE_ONCE "overlappingGroups: the groups of a unit being replaced (0x8EB846)"
    push dword ptr [esp+0Ch]
    push dword ptr [esp+0Ch]
    push dword ptr [esp+0Ch]
    push ecx
    call UhcGroupReplaceFind
    ret 0Ch
UhcGroupReplaceFindHook ENDP

; Call 0x8EB8E7 of 0x93197B, thiscall(selection, unit handle*, int group), ret 8.
UhcGroupReplaceAddHook PROC
    TRACE_ONCE "overlappingGroups: the unit that replaces it joins them (0x8EB8E7)"
    push dword ptr [esp+8]
    push dword ptr [esp+8]
    push ecx
    call UhcGroupReplaceAdd
    ret 8
UhcGroupReplaceAddHook ENDP

END
