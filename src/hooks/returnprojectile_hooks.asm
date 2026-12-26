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
UhcReturnProjectileLaunchFlight PROTO STDCALL projectile:DWORD, aim:DWORD, speed:DWORD

.data
unitCreate     dd 00498ACCh
createContinue dd 004996A0h   ; mov ebp,eax
flightSetter   dd 004A5725h
flightContinue dd 004999BEh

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

; The launch's call of the flight setter FUN_004A5725 (0x4999B9, 5 B), replaced: ECX = the projectile object, [esp] the
; aim (vec3*) and [esp+4] the speed (-1: the proto's own) of the five arguments the stock code pushed. When
; UhcReturnProjectileLaunchFlight has started the flight itself (a curved way out), the arguments are dropped; else the
; hook makes the stock call (ret 14h). Both leave at 0x4999BE, where the instant path joins.
UhcReturnProjectileFlightHook PROC
    TRACE_ONCE "returningProjectile launch flight (0x4999B9)"
    push ecx
    push dword ptr [esp+8]     ; the speed
    push dword ptr [esp+8]     ; the aim
    push ecx
    call UhcReturnProjectileLaunchFlight
    pop ecx
    test eax, eax
    jnz started
    call flightSetter
    jmp flightContinue
started:
    add esp, 14h
    jmp flightContinue
UhcReturnProjectileFlightHook ENDP

END
