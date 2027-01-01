// civSpecificTechText: the string IDs a tech's texts use. The key builds the set from the database's tech tree;
// a key that points a tech at other string IDs during a game (techRenameEffect) adds them here.
#pragma once

#include <cstdint>

namespace uhc {

// Adds a string ID to the set whose culture blocks are resolved (no effect when the key is off or id < 0).
void NoteTechTextId(std::int32_t id);

}  // namespace uhc
