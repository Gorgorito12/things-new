// One hook on each button the command panel lays out (FUN_0046188E at 0x462317, before the button's
// state and commands are applied), shared by every key that changes a button there (nativePreview,
// transformChecks) and by the one that places it (commandPages): a single jmp, whichever of those keys are
// on. Interface only: nothing here reaches the simulation.
#pragma once

#include <cstdint>

namespace uhc {

// The refresh's frame at 0x462317 (its ESP there). The fields a filter may read and write.
struct PanelButton {
  char* frame;

  // The panel's UI object: +308h the row, +1B4h the handles of the 6 x 6 cells.
  char* Ui() const { return *reinterpret_cast<char**>(frame + 0x14); }
  // The cell is chosen after the filters, from this column and [Ui()+308h]: the layout may write both.
  std::int32_t& Column() const { return *reinterpret_cast<std::int32_t*>(frame + 0x1C); }
  // 0 enabled, 1 disabled (grey), 2 red, 3.
  std::int32_t& State() const { return *reinterpret_cast<std::int32_t*>(frame + 0x24); }
  // The console commands of a click and of a shift-click (256-byte narrow buffers).
  char* Click() const { return frame + 0x1C0; }
  char* ShiftClick() const { return frame + 0x3C0; }
  // The text on the button (256-byte narrow buffer, the Buy buttons' price).
  char* Overlay() const { return frame + 0x2C0; }
  // The rollover, a BString (its first dword the wide text).
  void* Rollover() const { return frame + 0x18; }
  // Its picture, a texture ID; below 0 the button only takes up its cell.
  std::int32_t& Texture() const { return *reinterpret_cast<std::int32_t*>(frame + 0x3C); }
  // Its texture coordinates are its own (a sheet of pictures), not the whole picture.
  bool& PartOfTexture() const { return *reinterpret_cast<bool*>(frame + 0xE); }
  // The button's ID: a tech | 20000000h, a command | 30000000h, a proto.
  std::int32_t& Id() const { return *reinterpret_cast<std::int32_t*>(frame + 0x2C); }
  // The group (the entries' `page`) it belongs to, by its place among the unit's groups.
  std::int32_t Group() const { return *reinterpret_cast<const std::int32_t*>(frame + 0x40); }
  // Whether the button writes the name of its group ("Train") beside its row: the group's first one does.
  bool& NamesRow() const { return *reinterpret_cast<bool*>(frame + 0x45); }
  // Four columns, not six: the big buttons take the last two.
  bool BigButtons() const { return *reinterpret_cast<const bool*>(frame + 0xF); }
};

using PanelButtonFilter = void (*)(const PanelButton& button);

// Writes the jmp the first time (after checking the stock bytes) and adds the filter; filters run in the
// order they were added.
bool AddPanelButtonFilter(PanelButtonFilter filter);

// Says where a button goes: runs after every filter, may write its column and row, and returns false to leave
// the button out (the stock code goes on with the next entry). One owner, commandPages.
using PanelButtonLayout = bool (*)(const PanelButton& button);
bool SetPanelButtonLayout(PanelButtonLayout layout);

// Whether the grid shows its seventh column now (commandPages).
bool SeventhColumnShown();

}  // namespace uhc
