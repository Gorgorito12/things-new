// minUILayout [selection <gadget>]... [log]: what a minimized layout with the command grid at the bottom needs from
// the engine. Nothing changes unless the layout has a gadget named uhcMinUILayout (any type, it may be off the
// screen): the normal interface and any other minimized layout stay stock with the key on.
//
// - The map view fills the screen. Stock ends it at the top of the command panel (0x44FC12: screen height - the
//   root gadget's top), so a panel narrower than the screen has a black strip beside it.
// - A gadget named uhcShipsRing shows how near the next shipment is, as the overlay of a train button (progresspie.h):
//   its own picture is the part done, clockwise from 12 o'clock, and a dark cover the rest. The share is the one of the
//   stock bar shipsTimerFG (0x465A33), which a layout with the ring keeps off the screen.
// - With a gadget named uhcAgeBar (it may be off the screen), the age-up bar uimain-AgeAdvFG has the picture
//   ui\uhc\age_1 to age_5 of the shown player's age. Stock cuts the bar to its share at every update: it takes the
//   left and right of uimain-AgeAdvBG's texture coordinates and keeps the bar's own top and bottom, so the pictures
//   have the bar at the same left and right as the stock texture, and fill it from top to bottom.
// - With a gadget named uhcNoticeBottom, the game's notice in the middle (NotifyTextDisplay: "choose a place...") ends
//   at its top. Stock puts it right over the flag's button, out of the screen when the flag is at the top.
// - With a gadget named uhcPowersMiddle, the buttons of the wonders' powers that show (WonderPowerPanel-Button0 to 4)
//   stay centred on its middle: the game fills them from the left.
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

#include <algorithm>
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
#include "../progresspie.h"
#include "../uigadgets.h"
#include "../unitinfo.h"
#include "../unittypes.h"
#include "../worldtick.h"

extern "C" {
void UhcMapViewInset();  // hooks/minuilayout_hooks.asm
void UhcNoticePlace();
bool __stdcall UhcMinLayoutOn();
void __stdcall UhcPlaceNotice(char* notice);
}

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game; +13Ch world, +3C0h the shown player
constexpr const char* kMarker = "uhcMinUILayout";
constexpr const char* kCommandPanel = "commandpanel2";
constexpr std::uint32_t kPlayerAge = 0x50;         // [player+50h], 0 for the first one
constexpr std::int32_t kAges = 5;                  // the pictures age_1 to age_5
constexpr std::uint32_t kGadgetBackground = 0x58;  // a gadget's background drawable
constexpr std::uint32_t kRingCover = 0xFF120A08u;  // the part of the ring not done: the panels' dark wood
constexpr const wchar_t* kRingPicture = L"ui\\uhc\\ring";
constexpr const wchar_t* kNoPicture = L"ui\\uhc\\empty";
constexpr DWORD kRetryMs = 250;
constexpr DWORD kBarsMs = 100;
constexpr std::int32_t kTickMs = 500;
constexpr std::int32_t kMaxUnits = 100000;  // sanity bound on the player's unit list
constexpr int kMaxLogLines = 300;

using SelectionOfGameFn = const char*(__thiscall*)(const char* game);
using UnitByIdFn = const char*(__thiscall*)(const void* world, std::int32_t id);
using PlayerByIdFn = const char*(__thiscall*)(const void* world, std::int32_t id);
using ProtoIsTypeFn = bool(__thiscall*)(const char* proto, std::int32_t type);
using BStringAssignFn = void(__thiscall*)(wchar_t** self, const void* source, std::int32_t, std::int32_t);
using BStringFromWideFn = void*(__thiscall*)(wchar_t** self, const wchar_t* text);
using BStringFreeFn = void(__thiscall*)(wchar_t** self);
using ShipmentShareFn = float(__thiscall*)(const char* player);  // 0 to 1, the stock bar's own share
const auto kSelectionOfGame = reinterpret_cast<SelectionOfGameFn>(0x004051B6);
const auto kUnitById = reinterpret_cast<UnitByIdFn>(0x0044CC6D);
const auto kPlayerById = reinterpret_cast<PlayerByIdFn>(0x0044CB21);
const auto kProtoIsType = reinterpret_cast<ProtoIsTypeFn>(0x0044D7FA);
const auto kBStringAssign = reinterpret_cast<BStringAssignFn>(0x00443BB8);
const auto kBStringFromWide = reinterpret_cast<BStringFromWideFn>(0x00401A12);
const auto kBStringFree = reinterpret_cast<BStringFreeFn>(0x004010CA);
const auto kShipmentShare = reinterpret_cast<ShipmentShareFn>(0x00465A33);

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
Named g_ring{"uhcShipsRing"};
Named g_noticeBottom{"uhcNoticeBottom"};
Named g_flag{"uimain-homeCityToggle"};
Named g_powersMiddle{"uhcPowersMiddle"};
Named g_powers{"uiwonderpowerpanel"};
Named g_power[] = {{"WonderPowerPanel-Button0"}, {"WonderPowerPanel-Button1"}, {"WonderPowerPanel-Button2"},
                   {"WonderPowerPanel-Button3"}, {"WonderPowerPanel-Button4"}};
Named g_ageMark{"uhcAgeBar"};
Named g_screen{"GameUI-containergadget"};
Named g_ageBar{"uimain-AgeAdvFG"};
std::vector<Named> g_gadgets;
bool g_log = false;
int g_logLines = 0;
bool g_present = false;
bool g_bars = false;            // the ring and the age bar's pictures can be drawn
DWORD g_lastBars = 0;
std::int32_t g_ageShown = -1;    // the age whose picture the bar g_ageHandle has
std::int32_t g_ageHandle = 0;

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

template <typename Fn>
Fn VirtualAt(void* object, std::uint32_t offset) {
  return *reinterpret_cast<Fn*>(*reinterpret_cast<char**>(object) + offset);
}

// Another picture in a gadget's background drawable (vtable +7Ch, as a picture of the unit panel). The gadget, or null.
void* SetBackground(std::int32_t handle, const wchar_t* path) {
  void* gadget = uhc::ui::Gadget(handle, uhc::ui::kAnyGadget);
  void* drawable = gadget == nullptr ? nullptr : Field<void*>(gadget, kGadgetBackground);
  if (drawable == nullptr) {
    return nullptr;
  }
  wchar_t* text = nullptr;
  kBStringFromWide(&text, path);
  VirtualAt<void(__thiscall*)(void*, wchar_t* const*, std::int32_t)>(drawable, 0x7C)(drawable, &text, -1);
  kBStringFree(&text);
  return gadget;
}

// The picture of the shown player's age in the age-up bar, once per age and per bar: its drawable gets another texture
// and the bar its whole height (+0D8h: left, top, right, bottom; stock
// writes the left and the right again on its next update).
void ApplyAge(const char* player) {
  if (g_ageMark.Resolve() == 0) {
    return;
  }
  const std::int32_t handle = g_ageBar.Resolve();
  const std::int32_t age = (std::min)((std::max)(Field<std::int32_t>(player, kPlayerAge), 0), kAges - 1);
  if (handle == 0 || (handle == g_ageHandle && age == g_ageShown)) {
    return;
  }
  wchar_t path[32];
  swprintf_s(path, L"ui\\uhc\\age_%d", age + 1);
  void* bar = SetBackground(handle, path);
  if (bar == nullptr) {
    return;
  }
  VirtualAt<void(__thiscall*)(void*, float, float, float, float)>(bar, 0xD8)(bar, 0.0f, 0.0f, 0.0f, 1.0f);
  g_ageHandle = handle;
  g_ageShown = age;
  uhc::Log(L"minUILayout: the age bar shows %ls", path);
}

// The powers' row moved so that the buttons that show are centred. In pixels: [gadget+30h] left, [gadget+40h] right.
void CentrePowers() {
  const void* middle = uhc::ui::Gadget(g_powersMiddle.Resolve(), uhc::ui::kAnyGadget);
  void* row = middle == nullptr ? nullptr : uhc::ui::Gadget(g_powers.Resolve(), uhc::ui::kAnyGadget);
  if (row == nullptr) {
    return;
  }
  std::int32_t left = INT32_MAX;
  std::int32_t right = INT32_MIN;
  for (Named& power : g_power) {
    const std::int32_t handle = power.Resolve();
    if (uhc::ui::ShownState(handle) == 1) {
      const void* button = uhc::ui::Gadget(handle, uhc::ui::kAnyGadget);
      left = (std::min)(left, Field<std::int32_t>(button, 0x30));
      right = (std::max)(right, Field<std::int32_t>(button, 0x40));
    }
  }
  if (left >= right) {
    return;
  }
  const std::int32_t off = Field<std::int32_t>(middle, 0x30) + Field<std::int32_t>(middle, 0x40) - left - right;
  if (off >= -1 && off <= 1) {
    return;
  }
  struct { float fx, fy; std::int32_t x, y; } step{0.0f, 0.0f, off / 2, 0};
  VirtualAt<void(__thiscall*)(void*, const void*)>(row, 0x3C)(row, &step);
}

// The game loads the minimap's file twice at a match's start, and a change of the minimized interface's option in the
// match removes one of the copies: the other stays under the normal interface, with this layout's boxes. It is hidden,
// and left so: the change back loads the file again. Only with a minimap of the normal interface there, which has no
// uhcPopulation. A gadget's children: [gadget+1Ch] handles, count [gadget+20h]; its name at [gadget+4], wide.
void HideLeftover() {
  const void* screen = uhc::ui::Gadget(g_screen.Resolve(), uhc::ui::kAnyGadget);
  if (screen == nullptr) {
    return;
  }
  std::vector<std::int32_t> leftover;
  bool normal = false;
  const std::int32_t* children = Field<const std::int32_t*>(screen, 0x1C);
  const std::int32_t count = Field<std::int32_t>(screen, 0x20);
  for (std::int32_t i = 0; children != nullptr && i < count; ++i) {
    void* child = uhc::ui::Gadget(children[i], uhc::ui::kAnyGadget);
    const wchar_t* name = child == nullptr ? nullptr : Field<const wchar_t*>(child, 4);
    if (name == nullptr) {
      continue;
    }
    if (_wcsicmp(name, L"minimapPanel") == 0) {
      if (uhc::ui::FindChild(child, "uhcPopulation") == 0) {
        normal = true;
      } else {
        leftover.push_back(children[i]);
      }
    } else if (_wcsicmp(name, L"uhcShipsRing") == 0) {
      leftover.push_back(children[i]);
    }
  }
  for (const std::int32_t handle : leftover) {
    if (normal && uhc::ui::ShownState(handle) == 1) {
      uhc::ui::Show(handle, false);
      uhc::Log(L"minUILayout: the normal interface is on: a copy of this layout's gadgets that the game left is hidden");
    }
  }
}

// The ring around the flag and the age bar's picture, for the shown player ([game+3C0h]).
void ApplyBars() {
  const DWORD now = GetTickCount();
  const char* game = Game();
  if (!g_bars || now - g_lastBars < kBarsMs || World(game) == nullptr) {
    return;
  }
  g_lastBars = now;
  static bool used = false;
  if (!UhcMinLayoutOn()) {
    if (used) {
      HideLeftover();
    }
    return;
  }
  used = true;
  const std::int32_t playerId = Field<std::int32_t>(game, 0x3C0);
  const char* player = playerId < 0 ? nullptr : kPlayerById(World(game), playerId);
  if (player == nullptr) {
    return;
  }
  if (const std::int32_t ring = g_ring.Resolve()) {
    static bool logged = false;
    // In a scenario without a home city the game hides the flag, which covers the middle of the ring: then nothing is
    // drawn there. The layout gives the ring no picture: a second copy of the gadget may be under the one found here.
    static std::int32_t pictured = 0;  // the ring that has its picture
    if (uhc::ui::ShownState(g_flag.Resolve()) != 1) {
      if (pictured == ring && SetBackground(ring, kNoPicture) != nullptr) {
        pictured = 0;
      }
      uhc::HideGadgetPie(ring);
    } else {
      if (pictured != ring && SetBackground(ring, kRingPicture) != nullptr) {
        pictured = ring;
      }
      const float share = kShipmentShare(player);
      if (uhc::ShowGadgetPie(ring, share, kRingCover) && !logged) {
        logged = true;
        uhc::Log(L"minUILayout: the shipment ring runs (player %d, %.0f%% of the next one)", playerId, share * 100.0f);
      }
    }
  }
  ApplyAge(player);
  CentrePowers();
}

void BeforePresent() {
  ApplySelection();
  ApplyBars();
}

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
    ApplyBars();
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

// The bottoms of the notice, with and without a selection (+34h, +38h), in pixels.
void __stdcall UhcPlaceNotice(char* notice) {
  const void* line = uhc::ui::Gadget(g_noticeBottom.Resolve(), uhc::ui::kAnyGadget);
  if (line != nullptr) {
    *reinterpret_cast<std::int32_t*>(notice + 0x34) = *reinterpret_cast<std::int32_t*>(notice + 0x38) =
        Field<std::int32_t>(line, 0x34);
  }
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
      !VerifyAll("minUILayout", {&sites::kMapViewInset, &sites::kCommandPanelShow, &sites::kUiFindAnywhere,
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
      !WriteCall(sites::kCommandPanelShow.va + 0x0D, reinterpret_cast<const void*>(&ShowCommandPanel))) {
    return Outcome::kFailed;
  }
  if (!VerifyAll("minUILayout", {&sites::kNoticePlace}) ||
      !WriteJmp(sites::kNoticePlace.va + 0x38, reinterpret_cast<const void*>(&UhcNoticePlace), 9)) {
    Log(L"minUILayout: the game's notice stays over the flag");
  }
  // Checked apart: without them the layout works, with an empty ring and the stock bar.
  g_bars = VerifyProgressPie("minUILayout") &&
           VerifyAll("minUILayout", {&sites::kShipmentShare, &sites::kBStringFromWide, &sites::kBStringFree,
                                     &sites::kDrawableSetPath, &sites::kAgeBarCut, &sites::kGadgetMove});
  if (!g_bars) {
    Log(L"minUILayout: no shipment ring, no pictures of the age bar, no centred powers");
  }
  g_present = AddD3D9Observer({nullptr, nullptr, &BeforePresent, nullptr}, "minUILayout");
  if (!g_present) {
    Log(L"minUILayout: no Present observer; the gadgets are set from the world update (not while paused)");
  }
  std::string names;
  for (const Named& gadget : g_gadgets) {
    names += (names.empty() ? "" : ", ") + gadget.name;
  }
  Log(L"minUILayout: with a gadget %hs in the layout: the map view fills the screen, and "
      L"%hs show only with a selection; {uhcVillagerPop} and {uhcMilitaryPop} added (interface only)",
      kMarker, names.c_str());
  return Outcome::kApplied;
}

}  // namespace uhc
