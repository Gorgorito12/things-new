#pragma once

#include "towstand.h"

namespace uhc::towbend {

// One unit in tow. Any key that bends a unit at the hitch keeps one of these per unit.
struct State {
  int last = -1;
  float heading = 0, yaw = 0, late = 0;  // the unit's turn so far, and as it was some 40 ms ago
  bool walk = false;                     // it is shown walking until the turn ends
  int still = 0;                         // ms since it last turned
  int anim = -1;                         // the walk last shown so
  float bend = 0;                        // how far the piece is behind the unit's turn, at the hitch
  float bendRate = 0;                    // and how fast it comes back, per ms
  bool rolls = false;                    // towBend: it rolls behind the hitch instead, from where that was
  bool hitched = true;                   // and only in tow: unhitched, it goes straight and stays so
  float x = 0, z = 0;
  Stand stand;                           // of a model whose turret alone turns to aim
};

// Once per world tick for a live unit in tow: bends it and keeps its team walking until the turn ends.
void Follow(State& state, int id, char* unit, const char* mgr, int now, const wchar_t* key);

// For a unit that is not in tow now.
void Rest(State& state);

// The unit was set elsewhere, with another heading: its piece is not bent by that (hitchBehind).
void Placed(int id, float heading);

// Takes back the walk that Follow has shown, for a unit that leaves the tow in the middle of a turn.
void TakeBack(State& state, const char* mgr);

// Whether the unit is in tow: in its tactic Limber, or in any if it has none of that name (a cart).
bool InTow(const char* unit, const char* mgr);

// Whether towBend bends this unit: another key that can leaves it to it.
bool Listed(const char* unit);

}  // namespace uhc::towbend
