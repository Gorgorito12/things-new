#pragma once

namespace uhc::towturn {

// How many metres ahead of the unit its team stands (towTurn's third value), 0 for a unit the key does not list.
float Reach(const char* unit);

}  // namespace uhc::towturn
