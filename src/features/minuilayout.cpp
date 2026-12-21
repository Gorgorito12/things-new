// minUILayout [selection <gadget>]... [log]: what a minimized layout with the command grid at the bottom needs from
// the engine. Nothing changes unless the layout has a gadget named uhcMinUILayout (any type, it may be off the
// screen): the normal interface and any other minimized layout stay stock with the key on.
//
// - The map view fills the screen. Stock ends it at the top of the command panel (0x44FC12: screen height - the
//   root gadget's top), so a panel narrower than the screen has a black strip beside it.
// - The command grid goes below the row of unit commands (0x4628A7). Stock puts its bottom on that row's top. A unit
//   with more than three rows of buttons keeps the extra ones above the row of commands, as stock stacks them.
// - The gadgets named on the cfg line (default unitselectionpanel and commandpanel2) are hidden while nothing is
//   selected ([0x4051B6(game)+8] = 0), and the command panel also while no selected unit is the shown player's (it
//   would be an empty strip: the game gives no buttons for another player's units or nature's), from Direct3D's Present like techGadgets, so also while paused. The key shows
//   again only what it hid itself: a gadget the engine hides (a cinematic, the home city) stays hidden. The match
//   screen shows the command panel again on every update (0x4543A1): that call is redirected.
// - {uhcVillagerPop} and {uhcMilitaryPop}: the population of the shown player's units of type AbstractVillager
//   (a mod's fishing boats may be of it too) and Military, with the decimals of decimalPopulation; counted in the world
//   update every 500 ms of game time.
// Interface only: nothing reaches the simulation or the network.
#include <windows.h>

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

#include "../d3d9hooks.h"
#include "../datarefs.h"
#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "../uigadgets.h"
#include "../unitinfo.h"
#include "../unittypes.h"
#include "../worldtick.h"

extern "C" {
void UhcMapViewInset();  // hooks/minuilayout_hooks.asm
void UhcGridPlace();
bool __stdcall UhcMinLayoutOn();
std::int32_t __stdcall UhcGridOffset(const char* panel, std::int32_t gridHeight);
}

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game; +13Ch world, +3C0h the shown player
constexpr const char* kMarker = "uhcMinUILayout";
constexpr const char* kCommandPanel = "commandpanel2";
constexpr std::uint32_t kCommandsRow = 0x17C;  // [command panel+17Ch]: the handle of commandpanel2commands
constexpr std::uint32_t kGadgetTop = 0x34;     // a gadget's top and bottom in pixels
constexpr std::uint32_t kGadgetBottom = 0x44;
constexpr DWORD kRetryMs = 250;
constexpr std::int32_t kTickMs = 500;
constexpr std::int32_t kMaxUnits = 100000;  // sanity bound on the player's unit list
constexpr int kMaxLogLines = 300;

using SelectionOfGameFn = const char*(__thiscall*)(const char* game);
using UnitByIdFn = const char*(__thiscall*)(const void* world, std::int32_t id);
using PlayerByIdFn = const char*(__thiscall*)(const void* world, std::int32_t id);
using ProtoIsTypeFn = bool(__thiscall*)(const char* proto, std::int32_t type);
using BStringAssignFn = void(__thiscall*)(wchar_t** self, const void* source, std::int32_t, std::int32_t);
const auto kSelectionOfGame = reinterpret_cast<SelectionOfGameFn>(0x004051B6);
const auto kUnitById = reinterpret_cast<UnitByIdFn>(0x0044CC6D);
const auto kPlayerById = reinterpret_cast<PlayerByIdFn>(0x0044CB21);
const auto kProtoIsType = reinterpret_cast<ProtoIsTypeFn>(0x0044D7FA);
const auto kBStringAssign = reinterpret_cast<BStringAssignFn>(0x00443BB8);

template <typename T>
T Field(const void* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

// A gadget found by name in any panel, its handle kept until it goes stale (a rebuilt interface), and looked up
// again at most every kRetryMs while missing.
struct Named {
  std::string name;
  std::int32_t handle = 0;
  DWORD lastLookup = 0;
  bool looked = false;
  bool hiddenByKey = false;
  bool ownOnly = false;  // the command panel: only with a unit of the shown player selected

  std::int32_t Resolve() {
    if (handle != 0 && uhc::ui::Gadget(handle, uhc::ui::kAnyGadget) != nullptr) {
      return handle;
    }
    const DWORD now = GetTickCount();
    if (looked && handle == 0 && now - lastLookup < kRetryMs) {
      return 0;
    }
    looked = true;
    lastLookup = now;
    hiddenByKey = false;
    handle = uhc::ui::FindAnywhere(name.c_str());
    return handle;
  }
};

Named g_marker{kMarker};
std::vector<Named> g_gadgets;
bool g_log = false;
int g_logLines = 0;
bool g_present = false;

const char* g_world = nullptr;  // the world the populations belong to
std::int32_t g_player = -1;
std::int32_t g_elapsed = 0;
std::int32_t g_villagerType = -1;
std::int32_t g_militaryType = -1;
std::int32_t g_villagers = 0;  // stored times PopulationScale()
std::int32_t g_military = 0;

const char* Game() { return *reinterpret_cast<const char* const*>(kGameGlobal); }

const char* World(const char* game) { return game == nullptr ? nullptr : Field<const char*>(game, 0x13C); }

// True if a selected unit is the shown player's ([game+3C0h]): entries [selection+4] of 12 bytes, the unit ID at +8.
bool OwnUnitSelected(const char* game, const char* selection) {
  const char* entries = Field<const char*>(selection, 0x04);
  const std::int32_t count = Field<std::int32_t>(selection, 0x08);
  for (std::int32_t i = 0; entries != nullptr && i < count && i < kMaxUnits; ++i) {
    const std::int32_t id = Field<std::int32_t>(entries + i * 12, 0x08);
    const char* unit = id < 0 ? nullptr : kUnitById(World(game), id);
    const char* owner = unit == nullptr ? nullptr : Field<const char*>(unit, 0x44);
    if (owner != nullptr && Field<std::int32_t>(owner, 0) == Field<std::int32_t>(game, 0x3C0)) {
      return true;
    }
  }
  return false;
}

void ApplySelection() {
  const char* game = Game();
  if (World(game) == nullptr || uhc::ui::Manager() == nullptr || !UhcMinLayoutOn()) {
    return;
  }
  const char* selection = kSelectionOfGame(game);
  const bool any = selection != nullptr && Field<std::int32_t>(selection, 0x08) > 0;
  const bool own = any && OwnUnitSelected(game, selection);
  for (Named& gadget : g_gadgets) {
    const bool selected = gadget.ownOnly ? own : any;
    const std::int32_t handle = gadget.Resolve();
    if (handle == 0) {
      continue;
    }
    const int state = uhc::ui::ShownState(handle);
    if (!selected && state == 1) {
      uhc::ui::Show(handle, false);
      gadget.hiddenByKey = true;
    } else if (selected && gadget.hiddenByKey) {
      gadget.hiddenByKey = false;
      if (state == 0) {
        uhc::ui::Show(handle, true);
      }
    } else {
      continue;
    }
    if (g_log && g_logLines < kMaxLogLines) {
      ++g_logLines;
      uhc::Log(L"minUILayout: %hs %ls", gadget.name.c_str(), selected ? L"shown: units selected"
                                                                      : L"hidden: no selection for it");
    }
  }
}

void BeforePresent() { ApplySelection(); }

using ShowFn = void(__fastcall*)(void* manager, void* edx, std::int32_t handle);
const auto kShow = reinterpret_cast<ShowFn>(0x00447F7B);

// The screen's own call that shows the command panel: left out while the key keeps that gadget hidden.
void __fastcall ShowCommandPanel(void* manager, void* edx, std::int32_t handle) {
  static bool reached = false;
  if (!reached) {
    reached = true;
    uhc::Log(L"hook reached: minUILayout command panel show (0x4543A1)");
  }
  for (const Named& gadget : g_gadgets) {
    if (gadget.hiddenByKey && gadget.handle == handle) {
      return;
    }
  }
  kShow(manager, edx, handle);
}

// The populations of the shown player: the units of its list ([player+0F8h], count +0FCh) that live (state byte
// [unit+88h] from 8), garrisoned ones too, each by its player proto's PopulationCount [proto+0D8h].
void Tick(char* world, std::int32_t deltaMs) {
  const char* game = Game();
  if (game == nullptr || world == nullptr) {
    return;
  }
  const std::int32_t playerId = Field<std::int32_t>(game, 0x3C0);
  const bool fresh = world != g_world || playerId != g_player;
  g_elapsed += deltaMs;
  if (!fresh && g_elapsed < kTickMs) {
    return;
  }
  g_elapsed = 0;
  g_world = world;
  g_player = playerId;
  g_villagers = g_military = 0;
  const char* player = playerId < 0 ? nullptr : kPlayerById(world, playerId);
  const std::int32_t* ids = player == nullptr ? nullptr : Field<const std::int32_t*>(player, 0xF8);
  const std::int32_t count = player == nullptr ? 0 : Field<std::int32_t>(player, 0xFC);
  if (ids != nullptr && count > 0 && count <= kMaxUnits) {
    for (std::int32_t i = 0; i < count; ++i) {
      const char* unit = ids[i] < 0 ? nullptr : kUnitById(world, ids[i]);
      const char* proto = unit == nullptr || Field<std::uint8_t>(unit, 0x88) < 8 ? nullptr
                                                                                : Field<const char*>(unit, 0x5C);
      const std::int32_t population = proto == nullptr ? 0 : Field<std::int32_t>(proto, 0xD8);
      if (population <= 0) {
        continue;
      }
      if (g_villagerType >= 0 && kProtoIsType(proto, g_villagerType)) {
        g_villagers += population;
      } else if (g_militaryType >= 0 && kProtoIsType(proto, g_militaryType)) {
        g_military += population;
      }
    }
  }
  if (fresh) {
    uhc::Log(L"minUILayout: player %d: population %d of villagers, %d military (stored x%d)", playerId, g_villagers,
             g_military, uhc::unitinfo::PopulationScale());
  }
  if (!g_present) {
    ApplySelection();
  }
}

bool PopulationRef(uhc::DataRefValue* value, std::int32_t population) {
  if (value == nullptr || value->type != uhc::kDataRefString) {
    return false;
  }
  const double real = static_cast<double>(population) / uhc::unitinfo::PopulationScale();
  wchar_t text[32];
  swprintf_s(text, L"%.2f", real);
  for (size_t n = wcslen(text); n > 0 && (text[n - 1] == L'0' || text[n - 1] == L'.'); --n) {
    const bool point = text[n - 1] == L'.';
    text[n - 1] = L'\0';
    if (point) {
      break;
    }
  }
  const wchar_t* source = text;
  kBStringAssign(&value->text, &source, -1, -1);
  return true;
}
bool __stdcall VillagerPopRef(uhc::DataRefValue* value) { return PopulationRef(value, g_villagers); }
bool __stdcall MilitaryPopRef(uhc::DataRefValue* value) { return PopulationRef(value, g_military); }

}  // namespace

extern "C" {

bool __stdcall UhcMinLayoutOn() { return g_marker.Resolve() != 0; }

// What goes from the top of the commands row to the grid's top: stock 1 - the grid's height (its bottom on the
// row's first pixel); with the marker, the row's own height less 1.
std::int32_t __stdcall UhcGridOffset(const char* panel, std::int32_t gridHeight) {
  const char* row = UhcMinLayoutOn() ? static_cast<const char*>(uhc::ui::Gadget(
                                           Field<std::int32_t>(panel, kCommandsRow), uhc::ui::kAnyGadget))
                                     : nullptr;
  if (row == nullptr) {
    return 1 - gridHeight;
  }
  return Field<std::int32_t>(row, kGadgetBottom) - Field<std::int32_t>(row, kGadgetTop) - 1;
}

}  // extern "C"

namespace uhc {

Outcome ApplyMinUiLayout(const Config& config) {
  const Config::Args* args = config.First("minUILayout");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (std::size_t i = 0; i < args->size(); ++i) {
    const std::string& arg = (*args)[i];
    if (_stricmp(arg.c_str(), "log") == 0) {
      g_log = true;
    } else if (_stricmp(arg.c_str(), "selection") == 0 && i + 1 < args->size()) {
      g_gadgets.push_back(Named{(*args)[++i]});
    } else {
      Log(L"minUILayout: bad argument %hs (expected [selection <gadget>]... [log]); not applied", arg.c_str());
      return Outcome::kFailed;
    }
  }
  if (g_gadgets.empty()) {
    g_gadgets.push_back(Named{"unitselectionpanel"});
    g_gadgets.push_back(Named{kCommandPanel});
  }
  for (Named& gadget : g_gadgets) {
    gadget.ownOnly = _stricmp(gadget.name.c_str(), kCommandPanel) == 0;
  }
  if (!ui::VerifyUiGadgets("minUILayout") || !ui::VerifyUiShow("minUILayout") ||
      !VerifyAll("minUILayout", {&sites::kMapViewInset, &sites::kGridPlace, &sites::kCommandPanelShow, &sites::kUiFindAnywhere,
                                 &sites::kSelectionOfGame, &sites::kUnitById, &sites::kPlayerById, &sites::kIsA,
                                 &sites::kBStringAssign})) {
    return Outcome::kFailed;
  }
  if (!RequestAbstractUnitType("AbstractVillager", &g_villagerType) ||
      !RequestAbstractUnitType("Military", &g_militaryType)) {
    return Outcome::kFailed;
  }
  if (!AddDataRef(L"uhcVillagerPop", kDataRefString, &VillagerPopRef) ||
      !AddDataRef(L"uhcMilitaryPop", kDataRefString, &MilitaryPopRef) || !AddWorldTick(&Tick) ||
      !WriteJmp(sites::kMapViewInset.va + 0x28, reinterpret_cast<const void*>(&UhcMapViewInset), 8) ||
      !WriteCall(sites::kCommandPanelShow.va + 0x0D, reinterpret_cast<const void*>(&ShowCommandPanel)) ||
      !WriteJmp(sites::kGridPlace.va + 0x0C, reinterpret_cast<const void*>(&UhcGridPlace), 7)) {
    return Outcome::kFailed;
  }
  g_present = AddD3D9Observer({nullptr, nullptr, &BeforePresent, nullptr}, "minUILayout");
  if (!g_present) {
    Log(L"minUILayout: no Present observer; the gadgets are set from the world update (not while paused)");
  }
  std::string names;
  for (const Named& gadget : g_gadgets) {
    names += (names.empty() ? "" : ", ") + gadget.name;
  }
  Log(L"minUILayout: with a gadget %hs in the layout: the map view fills the screen, the command grid goes below the "
      L"commands row, and %hs show only with a selection; {uhcVillagerPop} and {uhcMilitaryPop} added (interface only)",
      kMarker, names.c_str());
  return Outcome::kApplied;
}

}  // namespace uhc
