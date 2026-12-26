#include "techdefcopy.h"

#include <cstring>
#include <map>
#include <utility>

namespace {

constexpr std::size_t kDefinitionSize = 0x34;  // BTechTreeNodeData (ctor 0x6236BE)

struct Entry {
  std::uint32_t words[kDefinitionSize / 4] = {};
  const char* base = nullptr;
  std::uint32_t generation = 0;
};

// std::map keeps its values in place: a node of the running game may point at one. Bounded by 16 players x techs.
std::map<std::pair<std::int32_t, std::int32_t>, Entry> g_copies;
std::uint32_t g_nextGeneration = 1;

}  // namespace

namespace uhc {

TechDefinitionCopy PrivateTechDefinition(std::int32_t playerId, std::int32_t techId, char* node) {
  TechDefinitionCopy result;
  if (node == nullptr) {
    return result;
  }
  const char* current = *reinterpret_cast<char**>(node);
  if (current == nullptr) {
    return result;
  }
  Entry& entry = g_copies[{playerId, techId}];
  char* copy = reinterpret_cast<char*>(entry.words);
  if (current != copy) {
    std::memcpy(copy, current, kDefinitionSize);
    entry.base = current;
    entry.generation = g_nextGeneration++;
  }
  result.copy = copy;
  result.base = entry.base;
  result.generation = entry.generation;
  return result;
}

void CommitTechDefinition(char* node, const TechDefinitionCopy& copy) {
  if (node != nullptr && copy.copy != nullptr) {
    *reinterpret_cast<char**>(node) = copy.copy;
  }
}

}  // namespace uhc
