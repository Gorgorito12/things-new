#pragma once

namespace uhc::towbend {

// A towed piece whose model has the bones `bone_hold` (its carriage) and `bone_dome` (its turret): unhitched, the
// carriage stays as it stopped and only the turret turns with the unit. Hitched again, both stay as they are until the
// unit moves on: then the carriage follows it, and the turret keeps looking where it looked, from the carriage.
struct Stand {
  bool has = false;      // its model has the bones
  bool placed = false;   // it stands where it was unhitched
  float off = 0;         // the carriage's heading less the unit's, as drawn
  float aim = 0;         // in tow, where the turret looks: its turn on the carriage
  float way = 0;         // and how far from there to its target as it gets ready to fire, the shorter way round
};

// What the unit does, for Stands.
struct Doing {
  bool hitched, changing;    // in tow; on its way from one mode to the other
  bool moves;                // it goes somewhere
  float turn;                // its turn in this tick
  int ms;                    // the tick; below 0 when there was none before it
};

// Once at startup, for the first piece of `towBend`: false when the pose hook cannot be had.
bool PrepareStands();
// Before the units of a tick.
void ClearStands(bool newWorld);
// Once per world tick for each unit, dead ones too (`doing` null: it lies as it stood). Returns how much the carriage's
// front turned on its own.
float Hold(Stand& stand, char* unit, const Doing* doing);

}  // namespace uhc::towbend
