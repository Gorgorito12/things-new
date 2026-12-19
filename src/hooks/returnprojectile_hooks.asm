; Hook for returningProjectile (src/features/returnprojectile.cpp). It replaces the launch's call of the unit creation
; FUN_00498ACC (0x49969B, 5 B) in FUN_004995C7, makes that call itself with the arguments the stock code pushed and
; ECX = the world, and names the new projectile unit to UhcReturnProjectileCreated. EAX (the unit, or 0) is kept for
; the stock mov ebp,eax at the continuation 0x4996A0; EBX = the unit action and EDI = the shooting unit there, as at
; 0x499657 (mov ecx,[ebx+4]) and 0x499678 (mov eax,[edi+44h]).
.686
.model flat, c
option casemap :none

include common.inc

UhcReturnProjectileCreated PROTO STDCALL unitAction:DWORD, shooter:DWORD, projectileUnit:DWORD

.data
unitCreate     dd 00498ACCh
createContinue dd 004996A0h   ; mov ebp,eax

.code

UhcReturnProjectileCreateHook PROC
    TRACE_ONCE "returningProjectile launch creation (0x49969B)"
    call unitCreate
    test eax, eax
    jz done
    push eax
    push ecx
    push edx
    push eax
    push edi
    push ebx
    call UhcReturnProjectileCreated
    pop edx
    pop ecx
    pop eax
done:
    jmp createContinue
UhcReturnProjectileCreateHook ENDP

END
