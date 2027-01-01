// A player's private copy of a tech's definition (BTechTreeNodeData, 34h bytes), shared by the keys that change a
// tech for one player only (techRenameEffect: its texts; techAgeRequirement: its prerequisites).
//
// Each player's node of a tech ([node+0], made by 0x8D0005 as a copy of the base node) points at the database's
// definition, which every player shares. A key that changes a field for one player gives that player's node a copy
// and writes the copy. Every reader of a tech's texts and prerequisites takes the definition through the player's
// node (docs/engine-symbols.md, "A tech's age requirement, per player"). One copy per (player ID, tech ID), so two
// keys on the same tech write the same copy.
#pragma once

#include <cstdint>

namespace uhc {

struct TechDefinitionCopy {
  char* copy = nullptr;        // the player's copy, 34h bytes; never freed or moved
  const char* base = nullptr;  // the definition the copy was made from (the database's)
  std::uint32_t generation = 0;  // changes each time the copy is made again (a new or loaded game, a data reload)
};

// The copy for the player's node of the tech. When the node does not point at it yet (a new node: the first change,
// another game, a loaded game), the copy is made again from what the node points at, and `generation` changes: a key
// that keeps its own state for the copy drops it then. The node is not changed: write the copy, then call
// CommitTechDefinition.
TechDefinitionCopy PrivateTechDefinition(std::int32_t playerId, std::int32_t techId, char* node);

// Points the node at the copy (last, so a reader of the node never sees a half-written copy).
void CommitTechDefinition(char* node, const TechDefinitionCopy& copy);

}  // namespace uhc
