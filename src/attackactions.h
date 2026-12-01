// Recognising an attack unit action without its vtable.
//
// The game's attack unit actions (factory types 4 HandAttack, 0Ah, 0Fh RangedAttack and 28h: one class, stock vtable
// 0xB96278) carry their factory type in the byte [action+60h], as every unit action does. Another UHC.dll may give
// them a vtable of its own: beside WoL's uhc.dll a fort's attack had the vtable 0x52B69F34, in that DLL (2026-11-30,
// docs/engine-symbols.md, "Attack unit actions beside WoL's uhc.dll"), so a test of 0xB96278 misses every attack
// there. Test the type byte instead.
#pragma once

#include <cstdint>

namespace uhc {

inline bool IsAttackAction(const void* action) {
  if (action == nullptr) {
    return false;
  }
  const std::uint8_t type = static_cast<const std::uint8_t*>(action)[0x60];
  return type == 0x04 || type == 0x0A || type == 0x0F || type == 0x28;
}

}  // namespace uhc
