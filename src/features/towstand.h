#pragma once

namespace uhc::towbend {

// A towed piece whose model has the bones `bone_hold` (its carriage), `bone_dome` (its turret) and `bone_fore` (its
// front axle, with the team): unhitched, the carriage stays as it stopped and only the turret turns with the unit.
struct Stand {
  bool has = false;          // its model has the bones
  float off = 0;             // the carriage's heading less the unit's, as drawn
  float laps = 0;            // what the turret goes round besides `off` on its way back to the carriage
  float aside = 0;           // the front axle's turn as drawn
  float baked = 0;           // and as the clip has it
  int sampled = -1, now = 0; // the world's clock when it was last drawn, and now
  int still = 0;             // ms since the unit last turned
  int since = 0;             // ms of the change of mode so far
  bool avoids = false;       // the team is getting out of the turret's way
  bool walks = false;        // and is shown walking
};

// What the unit does, for Stands.
struct Doing {
  bool hitched, changing;    // in tow; on its way from one mode to the other
  bool moves;                // it goes somewhere
  float turn;                // its turn in this tick
  int ms;                    // the tick; below 0 when there was none before it
  int now;                   // the world's clock
};

// Once at startup, for the first piece of `towBend`: false when the pose hook cannot be had.
bool PrepareStands();
// Before the units of a tick.
void ClearStands(bool newWorld);
// Once per world tick for each unit, dead ones too (`doing` null: it lies as it stood). Returns how much the carriage's
// front turned on its own.
float Hold(Stand& stand, char* unit, const Doing* doing);

}  // namespace uhc::towbend
