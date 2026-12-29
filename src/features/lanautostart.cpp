// lanAutoStart: takes the game from the main menu to a LAN game with no clicks, for a launcher that has already
// agreed with the other players on who hosts. Either it hosts a game, or it joins the host's game by Direct IP.
//
//   lanAutoStart                 the action comes from the game's command line (below); nothing without one
//   lanAutoStart host [rules=N]  host a LAN game, with that Game Rules entry (0 = the first)
//   lanAutoStart join <address>  join the game hosted at <address> (Direct IP)
//
// On the command line, `+uhcLanHost` hosts and `uhcLanJoin="<address>"` joins, the syntax of the stock
// `OverrideAddress="<address>"`; `uhcLanRules=N` picks the host's Game Rules entry, and `uhcLanTeam=1` or `2`, for
// the host and for those who join, puts this player in that team once the lobby is open. The command line wins over
// the cfg's arguments. For a VPN such as Radmin, the launcher passes OverrideAddress (the host's VPN address, so the game binds there) and gives the joiners that
// address in uhcLanJoin.
//
// Stock route (docs/how-it-works.md, lanAutoStart): the console command doMPSetup(false) sets the SkirmHomeCity
// screen's next screen to MPLoginScreen and opens it (FUN_006F0BEE); that screen's Play switches to it.
// MPLoginScreen keeps the handle of MPLanBrowserDialog (uimplanip.xml, "LAN / Direct IP") at [screen+54h]. The
// dialog's activation creates the LAN browser [dlg+1ACh]; its click switch calls 0x8BBD88(dlg, 0) for Host and
// 0x8BB710(dlg) for Join IP, which reads the MPLanIP-DirectIPEditBox gadget [dlg+17Ch]. This key does what the
// clicks do: the console command, the screen switch, the edit box's text through the gadget's set-text slot
// (vtable +80h, the call the activation makes for the game name), then the button's routine. It writes nothing
// in the exe; every address it calls is verified first.
//
// It acts only while nobody else does. The screen manager keeps the open screens as a stack (0x407DA9 reads the top
// one), so every step knows which screen the player has in front. It starts when the main menu is that screen, and a
// screen it did not ask for means the player went on by hand: it stops there and touches nothing again. Without that, a
// host who pressed Host before it did was taken for a LAN screen that never opened, and 15 s later the retry threw
// that host out of the game they had just made.
//
// The team (kLobby) is the one step taken inside the hosted game's lobby, and it is this player's own: the setting the
// lobby's Team dropdown writes for the local slot (0x776729), through the same call, 0xA26321, which the host sends to
// everyone and the others ask of the host. It waits for the player to have a slot, writes only over "?", reads the value
// back and ends. A team already picked, or a player already Ready, is left alone, and nobody else's slot is ever
// written. Its addresses are verified on their own: where one differs, the entry goes on without the team.
//
// The steps run from either of two places: this DLL's Present observer (the lanAutoStart key), or the game's window
// procedure in the launcher's avifil32.dll (src/lanhelper.cpp), which has no cfg and hooks nothing.
#include <windows.h>

#include <cstdint>
#include <cstring>
#include <cwchar>
#include <cwctype>
#include <string>

#ifndef UHC_LAN_HELPER
#include "../d3d9hooks.h"
#include "../features.h"
#endif
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"
#include "lanautostart.h"

namespace uhc {
namespace {

constexpr std::uint32_t kUiGlobal = 0x00C66244;          // [+44h] gadget manager, [+60h] screen manager
constexpr std::uint32_t kConsoleObject = 0x00C672E4;
constexpr std::uint32_t kLoginScreenVtable = 0x00B95788;  // MPLoginScreen (slot 18: its init 0x8BD408)
constexpr std::uint32_t kLanBrowserVtable = 0x00B8CE10;   // MPLanBrowserDialog
constexpr std::uint32_t kLobbyScreenVtable = 0x00B95370;  // AMPSetupScreen (slot 18: its init 0x787A44)
// Screen IDs, seen in game (the stock game and a mod). The hosted game's lobby is 5.
constexpr std::int32_t kMainMenuScreen = 0x01;
constexpr std::int32_t kSkirmHomeCityScreen = 0x36;
constexpr std::int32_t kLobbyScreen = 5;
constexpr std::int32_t kEditBoxType = 0x23;              // the type FUN_004420BA asks 0x40423C for
constexpr std::int32_t kDropdownType = 0x0D;             // the type FUN_0046AC10 asks 0x40423C for
// FUN_008BA62E adds exactly entries 0..7 to the Game Rules dropdown (Standard, Classic, four treaties, treaty with
// no blockade, King of the Hill). [dropdown+19Ch] counts per-entry data, which this list does not have.
constexpr std::int32_t kRulesEntries = 8;

struct BString {
  wchar_t* text;
};

using ExecuteCommandFn = int(__fastcall*)(void* console, void* edx, const char* command, const char* source);
using GadgetLookupFn = void*(__fastcall*)(void* manager, void* edx, std::int32_t handle, std::int32_t type);
using SwitchScreenFn = void(__fastcall*)(void* manager, void* edx, std::int32_t id, std::int32_t flag);
using SetTextFn = void(__fastcall*)(void* gadget, void* edx, const BString* text);
using HostFn = void(__fastcall*)(void* dialog, void* edx, std::int32_t flag);
using JoinIpFn = void(__fastcall*)(void* dialog, void* edx);
using BStringFromWideFn = BString*(__fastcall*)(BString* self, void* edx, const wchar_t* text);
using BStringFreeFn = void(__fastcall*)(BString* self, void* edx);
using ScreenResolveFn = void*(__cdecl*)(std::int32_t handle);
using DropdownSelectFn = void(__fastcall*)(void* dropdown, void* edx, std::int32_t index, std::int32_t flag);
using DropdownCurrentFn = std::int32_t(__fastcall*)(void* dropdown, void* edx);
using ClockFn = std::uint32_t(__cdecl*)();
using SettingGetIntFn = bool(__fastcall*)(void* settings, void* edx, std::int32_t id, std::int32_t* out);
using SettingGetBoolFn = bool(__fastcall*)(void* settings, void* edx, std::int32_t id, bool* out);
using SettingSetIntFn = bool(__fastcall*)(void* settings, void* edx, std::int32_t id, std::int32_t value);

const auto kExecuteCommand = reinterpret_cast<ExecuteCommandFn>(0x00433D0D);
const auto kGadgetLookup = reinterpret_cast<GadgetLookupFn>(0x0040423C);
const auto kHost = reinterpret_cast<HostFn>(0x008BBD88);
const auto kJoinIp = reinterpret_cast<JoinIpFn>(0x008BB710);
const auto kBStringFromWide = reinterpret_cast<BStringFromWideFn>(0x00401A12);
const auto kBStringFree = reinterpret_cast<BStringFreeFn>(0x004010CA);
const auto kScreenResolve = reinterpret_cast<ScreenResolveFn>(0x0040439A);
const auto kDropdownSelect = reinterpret_cast<DropdownSelectFn>(0x005C36AE);
const auto kDropdownCurrent = reinterpret_cast<DropdownCurrentFn>(0x00AC0D1B);
const auto kGameClock = reinterpret_cast<ClockFn>(0x00402DFF);
const auto kSettingGetInt = reinterpret_cast<SettingGetIntFn>(0x00A2639F);
const auto kSettingGetBool = reinterpret_cast<SettingGetBoolFn>(0x00A263B3);
const auto kSettingSetInt = reinterpret_cast<SettingSetIntFn>(0x00A26321);

// The lobby's settings (the table at 0xD840E4): Free for All, and the fields of slot n, at + 18h*n.
constexpr std::int32_t kFreeForAll = 0x05;
constexpr std::int32_t kSlotTeam = 0x53;   // 0 is team 1, 1 is team 2, -1 is "?"
constexpr std::int32_t kSlotType = 0x57;   // 0 a player (or open), 1 an AI, 3 none
constexpr std::int32_t kSlotReady = 0x61;
constexpr std::int32_t kSlotStride = 0x18;
constexpr std::int32_t kSlots = 8;
constexpr std::int32_t kNoTeam = -1;

enum class Action { kNone, kHost, kJoin };
enum class Step { kWaitMenu, kAfterSetup, kWaitDialog, kSettle, kJoinRetry, kLobby, kDone };

Action g_action = Action::kNone;
std::wstring g_address;
Step g_step = Step::kWaitMenu;
ULONGLONG g_menuFirst = 0;   // when the main menu was first the open screen; the time limit counts from it
ULONGLONG g_menuSince = 0;   // the main menu has been the open screen since then; 0 while it is not
bool g_loginSeen = false;    // our LAN screen has been the open one since the last switch to it
ULONGLONG g_stepStart = 0;
int g_attempts = 0;
constexpr int kMaxAttempts = 3;
constexpr ULONGLONG kMenuSettleMs = 50;       // the main menu open, with no screen change pending, for this long
constexpr ULONGLONG kSetupTimeoutMs = 2000;   // doMPSetup -> the home city screen's next screen
constexpr ULONGLONG kDialogTimeoutMs = 15000;
constexpr ULONGLONG kSettleMs = 150;          // the dialog's activation done and drawn once
constexpr ULONGLONG kGiveUpMs = 120000;
// Every copy is launched at about the same time, so a joiner can press Connect before the host's game exists. That is
// fine: while the game waits for the answer (15 s, its countdown) it asks the address again three times a second (seen
// on the wire, 2026-12-21), so it finds a host that opens meanwhile, and pressing at once is the fastest way in. When
// the wait ends with no answer the LAN screen stays with the game's single message dialog ("No game was found"), which
// a later one only rewrites (0x5183C6); Connect is then pressed again, for at most kJoinWindowMs.
constexpr ULONGLONG kJoinRetryMs = 1000;
constexpr ULONGLONG kJoinWindowMs = 180000;
int g_joins = 0;
// The dialog's [+1B4h], the game clock at the last Connect: as it was when the dialog opened, then as our own press left
// it. Another value means the player pressed Connect. Only a change says so: the dialog does not clear [+1B0h] and
// [+1B4h] when it is made, so before the first press they hold whatever the memory had.
std::uint32_t g_lastPress = 0;
ULONGLONG g_firstJoin = 0;
// The host's Game Rules entry; -1 leaves the game's own choice.
std::int32_t g_rules = -1;
// This player's team as the setting holds it (0 or 1); kNoTeam leaves it to the player.
std::int32_t g_team = kNoTeam;
bool g_lobbySeen = false;
ULONGLONG g_lobbySince = 0;      // when the lobby was first the open screen
std::int32_t g_teamSlot = -1;    // the local slot as last seen, and since when
ULONGLONG g_teamSlotSince = 0;
ULONGLONG g_teamWritten = 0;     // the last write; 0 = none yet
int g_teamWrites = 0;
constexpr ULONGLONG kLobbyWaitMs = 300000;    // from the entry to the lobby: a player who goes by hand takes a while
constexpr ULONGLONG kTeamWindowMs = 20000;    // from the lobby opening to the team written
constexpr ULONGLONG kTeamSettleMs = 500;      // the same slot for this long: the page has filled it in
constexpr ULONGLONG kTeamRetryMs = 1500;      // the host's answer over a VPN comes well within this
constexpr int kTeamWrites = 4;

template <typename T>
T Read(const void* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

char* Ui() { return *reinterpret_cast<char* const*>(kUiGlobal); }
void* ScreenManager() { return Ui() == nullptr ? nullptr : Read<void*>(Ui(), 0x60); }
void* GadgetManager() { return Ui() == nullptr ? nullptr : Read<void*>(Ui(), 0x44); }

std::uint32_t Vtable(const void* object) { return object == nullptr ? 0 : Read<std::uint32_t>(object, 0); }

// The screen manager's list, as FUN_0044BEDD walks it (count [+8], array [+4], ID [screen+0Ch]); read here so a
// missing screen is not the lookup's assert path.
void* FindScreen(bool (*match)(void* screen, std::int32_t id), std::int32_t id) {
  void* manager = ScreenManager();
  if (manager == nullptr) {
    return nullptr;
  }
  const std::int32_t count = Read<std::int32_t>(manager, 8);
  void* const* screens = Read<void* const*>(manager, 4);
  if (count <= 0 || count > 512 || screens == nullptr) {
    return nullptr;
  }
  for (std::int32_t i = 0; i < count; ++i) {
    if (screens[i] != nullptr && match(screens[i], id)) {
      return screens[i];
    }
  }
  return nullptr;
}

bool ById(void* screen, std::int32_t id) { return Read<std::int32_t>(screen, 0x0C) == id; }

// The open screens are a stack: descriptors [+2Ch], count [+30h]. The game's own "which screen is open" (0x407DA9, site
// LanCurrentScreen) returns the ID of the last one, or -1. Read here the same way.
std::int32_t CurrentScreen() {
  void* manager = ScreenManager();
  if (manager == nullptr) {
    return -1;
  }
  const std::int32_t count = Read<std::int32_t>(manager, 0x30);
  void* const* open = Read<void* const*>(manager, 0x2C);
  if (count <= 0 || count > 512 || open == nullptr || open[count - 1] == nullptr) {
    return -1;
  }
  return Read<std::int32_t>(open[count - 1], 0x0C);
}

// A change asked for and not made yet: the switches [+18h] (0x62922F appends to them) and the closings [+24h]
// (0x56B5EA). The game makes them on its next frame.
bool ScreenChangePending() {
  void* manager = ScreenManager();
  return manager != nullptr && (Read<std::int32_t>(manager, 0x18) > 0 || Read<std::int32_t>(manager, 0x24) > 0);
}

// The screen doMPSetup(false) makes the home city screen's next one (mov [eax+3Ch],2Eh, site LanDoMpSetupLan).
constexpr std::int32_t kLoginScreen = 0x2E;

// The list holds descriptors; the screen is the handle at [descriptor+4], resolved by 0x40439A.
void* LoginScreen() {
  void* descriptor = FindScreen(&ById, kLoginScreen);
  if (descriptor == nullptr) {
    return nullptr;
  }
  void* screen = kScreenResolve(Read<std::int32_t>(descriptor, 4));
  return Vtable(screen) == kLoginScreenVtable ? screen : nullptr;
}

void LogScreens() {
  void* manager = ScreenManager();
  if (manager == nullptr) {
    return;
  }
  const std::int32_t count = Read<std::int32_t>(manager, 8);
  void* const* screens = Read<void* const*>(manager, 4);
  std::wstring text;
  for (std::int32_t i = 0; i < count && i < 128 && screens != nullptr; ++i) {
    wchar_t item[32];
    swprintf_s(item, L" %d:%08X", screens[i] != nullptr ? Read<std::int32_t>(screens[i], 0x0C) : -1,
               Vtable(screens[i]));
    text += item;
  }
  Log(L"lanAutoStart: %d screens (id:vtable):%ls", count, text.c_str());
}

// MPLanBrowserDialog, recognised. Stock its vtable is 0xB8CE10. A mod's own DLL can replace that pointer with a table of
// its own in which every entry forwards through its code, so a vtable comparison refuses the very dialog the game
// made. The object, its fields and the routines this key calls are still the stock class's, so a dialog with
// another vtable is taken when the gadgets its init bound are where the init put them: the game name and Direct IP
// edit boxes ([+164h], [+17Ch], type 23h) and the Game Type and Game Rules dropdowns ([+168h], [+190h], type 0Dh).
// It is reached from the login screen's own [+54h] (whose vtable is checked), so this is a second check, not the
// only one.
bool IsLanBrowser(void* dialog) {
  if (dialog == nullptr) {
    return false;
  }
  const std::uint32_t vtable = Vtable(dialog);
  if (vtable == kLanBrowserVtable) {
    return true;
  }
  void* gadgets = GadgetManager();
  auto has = [&](std::uint32_t offset, std::int32_t type) {
    return kGadgetLookup(gadgets, nullptr, Read<std::int32_t>(dialog, offset), type) != nullptr;
  };
  const bool shaped = has(0x164, kEditBoxType) && has(0x17C, kEditBoxType) && has(0x168, kDropdownType) &&
                      has(0x190, kDropdownType);
  static std::uint32_t told = 0;
  if (vtable != told) {
    told = vtable;
    Log(shaped ? L"lanAutoStart: the LAN dialog has another DLL's vtable (%08X); recognised by its gadgets"
               : L"lanAutoStart: the LAN dialog's vtable %08X is not the game's and its gadgets do not match; "
                 L"not the dialog",
        vtable);
  }
  return shaped;
}

// The lobby's settings object, [page+538h]. The page is the gadget [screen+44h] of AMPSetupScreen, whose vtable is
// checked; the page's own is not, since a mod's DLL can derive its page from the game's (one does, and keeps the
// fields). Null while the lobby is still being made, and outside a network game ([settings+8] is its session).
void* LobbySettings(std::int32_t* slot) {
  void* descriptor = FindScreen(&ById, kLobbyScreen);
  void* gadgets = GadgetManager();
  if (descriptor == nullptr || gadgets == nullptr) {
    return nullptr;
  }
  void* screen = kScreenResolve(Read<std::int32_t>(descriptor, 4));
  if (Vtable(screen) != kLobbyScreenVtable) {
    return nullptr;
  }
  void* page = kGadgetLookup(gadgets, nullptr, Read<std::int32_t>(screen, 0x44), 0);
  if (page == nullptr) {
    return nullptr;
  }
  void* settings = Read<void*>(page, 0x538);
  *slot = Read<std::int32_t>(page, 0x544);
  return settings != nullptr && Read<void*>(settings, 8) != nullptr ? settings : nullptr;
}

void* LanBrowser() {
  void* screen = LoginScreen();
  void* gadgets = GadgetManager();
  if (screen == nullptr || gadgets == nullptr) {
    return nullptr;
  }
  void* dialog = kGadgetLookup(gadgets, nullptr, Read<std::int32_t>(screen, 0x54), 0);
  return IsLanBrowser(dialog) ? dialog : nullptr;
}

// The dialog is shown (bit 0 of [gadget+0A4h], the bit the base activation 0x447BBC tests) and its LAN browser
// exists: what its buttons need. [dlg+1ACh] alone is not enough: the deactivation releases the browser and leaves the
// pointer.
bool BrowserReady(void* dialog) {
  return dialog != nullptr && (Read<std::uint8_t>(dialog, 0xA4) & 1) != 0 && Read<void*>(dialog, 0x1AC) != nullptr;
}

void Execute(const char* command) {
  void* console = *reinterpret_cast<void* const*>(kConsoleObject);
  if (console == nullptr) {
    return;
  }
  kExecuteCommand(console, nullptr, command, "console");
}

void SwitchScreen(std::int32_t id) {
  void* manager = ScreenManager();
  const auto vtable = reinterpret_cast<void* const*>(Vtable(manager));
  reinterpret_cast<SwitchScreenFn>(vtable[0x14 / 4])(manager, nullptr, id, 0);
}

void* Dropdown(void* dialog, std::uint32_t offset) {
  return kGadgetLookup(GadgetManager(), nullptr, Read<std::int32_t>(dialog, offset), kDropdownType);
}

// Picks the host's Game Rules the way the dialog's own fill picks its first entry (0x5C36AE(index, 0)). The Game
// Type is left as the game opens it (Supremacy); its Deathmatch would force and hide the rules.
void SelectHostOptions(void* dialog) {
  if (g_rules >= 0) {
    void* rules = Dropdown(dialog, 0x190);
    if (rules == nullptr || g_rules >= kRulesEntries) {
      Log(L"lanAutoStart: Game Rules entry %d does not exist (%d entries); left as it is", g_rules, kRulesEntries);
    } else {
      kDropdownSelect(rules, nullptr, g_rules, 0);
      const std::int32_t now = kDropdownCurrent(rules, nullptr);
      if (now == g_rules) {
        Log(L"lanAutoStart: Game Rules entry %d", now);
      } else {
        Log(L"lanAutoStart: Game Rules entry %d asked, the dropdown shows %d", g_rules, now);
      }
    }
  }
}

// The game is still waiting for the answer to the last Connect: its countdown, [1B4h] + [1B0h] on the game clock.
bool JoinPending(void* dialog) {
  const std::uint32_t timeout = Read<std::uint32_t>(dialog, 0x1B0);
  const std::uint32_t started = Read<std::uint32_t>(dialog, 0x1B4);
  return timeout != 0 && kGameClock() - started < timeout;
}

// The entry is over: made, given up or taken over by the player. With a team asked for, the lobby is waited for, since
// a player who pressed Host or Connect first goes to the same room.
void EntryOver() {
  g_step = g_team == kNoTeam ? Step::kDone : Step::kLobby;
  g_stepStart = GetTickCount64();
}

// The player went on by hand: whatever is open now is theirs.
void LeaveItToThePlayer(const wchar_t* why) {
  Log(L"lanAutoStart: %ls (screen %d); the rest is left to the player", why, CurrentScreen());
  EntryOver();
}

// One look at the lobby. True when there is nothing more to do about the team.
bool PlaceTeam(ULONGLONG now) {
  std::int32_t slot = -1;
  void* settings = LobbySettings(&slot);
  std::int32_t type = -1;
  if (settings == nullptr || slot < 0 || slot >= kSlots ||
      !kSettingGetInt(settings, nullptr, kSlotType + kSlotStride * slot, &type) || type != 0) {
    slot = -1;
  }
  if (slot != g_teamSlot) {
    g_teamSlot = slot;
    g_teamSlotSince = now;
  }
  std::int32_t team = kNoTeam;
  bool ready = false;
  bool freeForAll = false;
  const bool known = slot >= 0 && now - g_teamSlotSince >= kTeamSettleMs &&
                     kSettingGetInt(settings, nullptr, kSlotTeam + kSlotStride * slot, &team) &&
                     kSettingGetBool(settings, nullptr, kSlotReady + kSlotStride * slot, &ready) &&
                     kSettingGetBool(settings, nullptr, kFreeForAll, &freeForAll);
  if (known) {
    if (team == g_team) {
      Log(g_teamWrites > 0 ? L"lanAutoStart: team %d set (slot %d, asked %d time(s))"
                           : L"lanAutoStart: already in team %d (slot %d, asked %d time(s))",
          g_team + 1, slot + 1, g_teamWrites);
      return true;
    }
    if (team != kNoTeam) {
      Log(L"lanAutoStart: the player is in team %d already; team %d not set", team + 1, g_team + 1);
      return true;
    }
    if (ready) {
      Log(L"lanAutoStart: the player is Ready; team %d not set", g_team + 1);
      return true;
    }
  }
  if (now - g_lobbySince >= kTeamWindowMs) {
    Log(L"lanAutoStart: team %d not set in %llu s (slot %d, Free for All %d, asked %d time(s)); left to the player",
        g_team + 1, kTeamWindowMs / 1000, slot + 1, freeForAll ? 1 : 0, g_teamWrites);
    return true;
  }
  if (known && !freeForAll && g_teamWrites < kTeamWrites &&
      (g_teamWritten == 0 || now - g_teamWritten >= kTeamRetryMs)) {
    ++g_teamWrites;
    g_teamWritten = now;
    kSettingSetInt(settings, nullptr, kSlotTeam + kSlotStride * slot, g_team);
  }
  return false;
}

// What the Host button's click calls: the call at 0x8BC559 (site LanBrowserClickHost). Stock that is 0x8BBD88;
// a mod's own DLL can point it at a wrapper that runs its code and then the stock routine, and calling 0x8BBD88 directly
// would skip it. Read when hosting, since another DLL may patch it after this one applied. Taken only when it is
// executable code of a loaded module; anything else is refused.
HostFn HostRoutine() {
  const auto next = reinterpret_cast<const BYTE*>(0x008BC55E);
  const auto target = reinterpret_cast<std::uintptr_t>(next) + *reinterpret_cast<const std::int32_t*>(0x008BC55A);
  if (target == reinterpret_cast<std::uintptr_t>(kHost)) {
    return kHost;
  }
  MEMORY_BASIC_INFORMATION info{};
  constexpr DWORD kExecutable = PAGE_EXECUTE | PAGE_EXECUTE_READ | PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY;
  if (VirtualQuery(reinterpret_cast<const void*>(target), &info, sizeof(info)) != sizeof(info) ||
      info.State != MEM_COMMIT || info.Type != MEM_IMAGE || (info.Protect & kExecutable) == 0) {
    Log(L"lanAutoStart: the Host button calls %08X, which is not code of a loaded module; not hosting",
        static_cast<unsigned>(target));
    return nullptr;
  }
  HMODULE module = nullptr;
  wchar_t path[MAX_PATH] = L"?";
  if (GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                         reinterpret_cast<LPCWSTR>(target), &module)) {
    GetModuleFileNameW(module, path, MAX_PATH);
  }
  const wchar_t* name = wcsrchr(path, L'\\');
  Log(L"lanAutoStart: the Host button calls %ls+%X (another DLL's hook); calling it as the click does",
      name != nullptr ? name + 1 : path,
      static_cast<unsigned>(target - reinterpret_cast<std::uintptr_t>(module)));
  return reinterpret_cast<HostFn>(target);
}

bool Act(void* dialog) {
  if (g_action == Action::kHost) {
    const HostFn host = HostRoutine();
    if (host == nullptr) {
      return false;
    }
    SelectHostOptions(dialog);
    Log(L"lanAutoStart: hosting a LAN game");
    host(dialog, nullptr, 0);
    return true;
  }
  void* box = kGadgetLookup(GadgetManager(), nullptr, Read<std::int32_t>(dialog, 0x17C), kEditBoxType);
  if (box == nullptr) {
    Log(L"lanAutoStart: the Direct IP box was not found; not joining");
    return false;
  }
  BString text{nullptr};
  kBStringFromWide(&text, nullptr, g_address.c_str());
  const auto vtable = reinterpret_cast<void* const*>(Vtable(box));
  reinterpret_cast<SetTextFn>(vtable[0x80 / 4])(box, nullptr, &text);
  kBStringFree(&text, nullptr);
  Log(L"lanAutoStart: joining %ls by Direct IP", g_address.c_str());
  kJoinIp(dialog, nullptr);
  g_lastPress = Read<std::uint32_t>(dialog, 0x1B4);
  // 0 is the browser refusing at once, with a message box: pressing again would stack them.
  if (Read<std::uint32_t>(dialog, 0x1B0) == 0) {
    Log(L"lanAutoStart: Connect was refused at once; not pressed again");
    return false;
  }
  return true;
}

void Begin(ULONGLONG now) {
  if (++g_attempts > kMaxAttempts) {
    Log(L"lanAutoStart: the LAN screen did not open after %d attempts; stopped", kMaxAttempts);
    EntryOver();
    return;
  }
  Log(L"lanAutoStart: attempt %d: doMPSetup(false)", g_attempts);
  Execute("doMPSetup(false)");
  g_step = Step::kAfterSetup;
  g_stepStart = now;
}

void RunStep() {
  if (g_step == Step::kDone) {
    return;
  }
  const ULONGLONG now = GetTickCount64();
  if (g_menuFirst != 0 && now - g_menuFirst > kGiveUpMs && g_step != Step::kJoinRetry && g_step != Step::kLobby) {
    Log(L"lanAutoStart: gave up %llu s after the main menu", kGiveUpMs / 1000);
    EntryOver();
    return;
  }
  const std::int32_t screen = CurrentScreen();
  const bool changing = ScreenChangePending();
  // In the lobby the LAN screen is gone; its dialog is not looked for there.
  void* dialog = g_step == Step::kLobby ? nullptr : LanBrowser();
  switch (g_step) {
    case Step::kWaitMenu:
      // Before the main menu the game is still loading; after it, any other screen is one the player opened.
      if (screen != kMainMenuScreen) {
        g_menuSince = 0;
        if (g_menuFirst != 0 && screen != -1) {
          LeaveItToThePlayer(L"the player left the main menu");
        }
        break;
      }
      if (g_menuFirst == 0) {
        g_menuFirst = now;
      }
      if (changing || *reinterpret_cast<void* const*>(kConsoleObject) == nullptr) {
        g_menuSince = 0;
      } else if (g_menuSince == 0) {
        g_menuSince = now;
      } else if (now - g_menuSince >= kMenuSettleMs) {
        Begin(now);
      }
      break;
    case Step::kAfterSetup: {
      // doMPSetup also asks for the home city screen, so that one may be open by now.
      if (screen != kMainMenuScreen && screen != kSkirmHomeCityScreen) {
        LeaveItToThePlayer(L"the player opened another screen");
        break;
      }
      void* homeCity = FindScreen(&ById, kSkirmHomeCityScreen);
      const std::int32_t next = homeCity != nullptr ? Read<std::int32_t>(homeCity, 0x3C) : -1;
      if (next == kLoginScreen && !changing) {
        Log(L"lanAutoStart: home city screen -> screen %d", kLoginScreen);
        SwitchScreen(kLoginScreen);
        g_loginSeen = false;
        g_step = Step::kWaitDialog;
        g_stepStart = now;
      } else if (now - g_stepStart >= kSetupTimeoutMs) {
        Log(L"lanAutoStart: doMPSetup did not take yet (home city next screen %d); retrying", next);
        --g_attempts;  // the menu was not ready: not a failed attempt
        g_step = Step::kWaitMenu;
        g_menuSince = 0;
      }
      break;
    }
    case Step::kWaitDialog:
      g_loginSeen = g_loginSeen || screen == kLoginScreen;
      if (g_loginSeen ? screen != kLoginScreen
                      : screen != kLoginScreen && screen != kMainMenuScreen && screen != kSkirmHomeCityScreen) {
        LeaveItToThePlayer(L"the player left the LAN screen");
      } else if (BrowserReady(dialog)) {
        Log(L"lanAutoStart: the LAN / Direct IP dialog is open");
        g_lastPress = Read<std::uint32_t>(dialog, 0x1B4);
        g_step = Step::kSettle;
        g_stepStart = now;
      } else if (now - g_stepStart >= kDialogTimeoutMs) {
        void* descriptor = FindScreen(&ById, kLoginScreen);
        const std::int32_t handle = descriptor != nullptr ? Read<std::int32_t>(descriptor, 4) : -1;
        void* login = descriptor != nullptr ? kScreenResolve(handle) : nullptr;
        void* gadgets = GadgetManager();
        void* browser = login != nullptr && gadgets != nullptr
                            ? kGadgetLookup(gadgets, nullptr, Read<std::int32_t>(login, 0x54), 0)
                            : nullptr;
        Log(L"lanAutoStart: the LAN / Direct IP dialog did not open (descriptor %d: %p, handle %d, screen %p vtable "
            L"%08X, [+54h] %d -> %p vtable %08X); retrying",
            kLoginScreen, descriptor, handle, login, Vtable(login),
            login != nullptr ? Read<std::int32_t>(login, 0x54) : -1, browser, Vtable(browser));
        LogScreens();
        Begin(now);
      }
      break;
    case Step::kSettle:
      if (screen != kLoginScreen || changing) {
        LeaveItToThePlayer(L"the player left the LAN screen");
      } else if (!BrowserReady(dialog)) {
        g_step = Step::kWaitDialog;
        g_stepStart = now;
      } else if (Read<std::uint32_t>(dialog, 0x1B4) != g_lastPress) {
        LeaveItToThePlayer(L"the player pressed Connect");
      } else if (now - g_stepStart >= kSettleMs) {
        // Before acting: the routines may show a dialog and present frames.
        if (g_action == Action::kJoin) {
          g_step = Step::kJoinRetry;
        } else {
          EntryOver();
        }
        g_stepStart = now;
        g_firstJoin = now;
        ++g_joins;
        if (!Act(dialog)) {
          EntryOver();
        }
      }
      break;
    case Step::kJoinRetry:
      if (screen != kLoginScreen || changing || !BrowserReady(dialog)) {
        Log(L"lanAutoStart: left the LAN screen after %d Connect(s)", g_joins);
        EntryOver();
      } else if (Read<std::uint32_t>(dialog, 0x1B4) != g_lastPress) {
        LeaveItToThePlayer(L"the player pressed Connect");
      } else if (JoinPending(dialog)) {
        g_stepStart = now;  // the next press counts from the end of this wait
      } else if (now - g_stepStart >= kJoinRetryMs) {
        if (now - g_firstJoin >= kJoinWindowMs) {
          Log(L"lanAutoStart: still on the LAN screen after %d Connects in %llu s; stopped", g_joins,
              kJoinWindowMs / 1000);
          EntryOver();
          break;
        }
        Log(L"lanAutoStart: still on the LAN screen; Connect again");
        g_stepStart = now;
        ++g_joins;
        if (!Act(dialog)) {
          EntryOver();
        }
      }
      break;
    case Step::kLobby:
      if (screen != kLobbyScreen) {
        if (g_lobbySeen) {
          Log(L"lanAutoStart: left the lobby before team %d was set", g_team + 1);
          g_step = Step::kDone;
        } else if (now - g_stepStart >= kLobbyWaitMs) {
          Log(L"lanAutoStart: no lobby in %llu s; team %d not set", kLobbyWaitMs / 1000, g_team + 1);
          g_step = Step::kDone;
        }
        break;
      }
      if (!g_lobbySeen) {
        g_lobbySeen = true;
        g_lobbySince = now;
      }
      if (!changing && PlaceTeam(now)) {
        g_step = Step::kDone;
      }
      break;
    case Step::kDone:
      break;
  }
}

bool AddressCharsOk(const std::wstring& address) {
  if (address.empty() || address.size() > 64) {
    return false;
  }
  for (wchar_t c : address) {
    if (!(iswalnum(c) || c == L'.' || c == L'-' || c == L':')) {
      return false;
    }
  }
  return true;
}

// Finds `name` as a whole token of the command line, case-insensitive, optionally after '+'.
std::size_t FindToken(const std::wstring& line, const wchar_t* name) {
  const std::size_t length = wcslen(name);
  for (std::size_t i = 0; i + length <= line.size(); ++i) {
    if (_wcsnicmp(line.c_str() + i, name, length) != 0) {
      continue;
    }
    const bool startOk = i == 0 || line[i - 1] == L' ' || line[i - 1] == L'+' || line[i - 1] == L'\t' ||
                         line[i - 1] == L'"';
    const wchar_t after = i + length < line.size() ? line[i + length] : L'\0';
    const bool endOk = after == L'\0' || after == L' ' || after == L'\t' || after == L'=' || after == L'"';
    if (startOk && endOk) {
      return i + length;
    }
  }
  return std::wstring::npos;
}

// A small entry index, 0..63, or -1 for none or anything else.
std::int32_t ParseIndex(const std::wstring& text) {
  if (text.empty() || text.size() > 2) {
    return -1;
  }
  std::int32_t value = 0;
  for (wchar_t c : text) {
    if (c < L'0' || c > L'9') {
      return -1;
    }
    value = value * 10 + (c - L'0');
  }
  return value <= 63 ? value : -1;
}

// name=N, name="N" or name N on the command line; -1 when absent or not an index (logged).
std::int32_t ReadIndexToken(const std::wstring& line, const wchar_t* name) {
  std::size_t at = FindToken(line, name);
  if (at == std::wstring::npos) {
    return -1;
  }
  while (at < line.size() && (line[at] == L' ' || line[at] == L'=' || line[at] == L'\t' || line[at] == L'"')) {
    ++at;
  }
  std::wstring text;
  while (at < line.size() && line[at] != L'"' && line[at] != L' ' && line[at] != L'\t') {
    text += line[at++];
  }
  const std::int32_t value = ParseIndex(text);
  if (value < 0) {
    Log(L"lanAutoStart: %ls on the command line is not an entry number (0-63); ignored", name);
  }
  return value;
}

// uhcLanJoin="1.2.3.4", uhcLanJoin=1.2.3.4 or uhcLanJoin 1.2.3.4.
bool ReadCommandLine() {
  const std::wstring line = GetCommandLineW();
  g_rules = ReadIndexToken(line, L"uhcLanRules");
  g_team = kNoTeam;
  if (const std::int32_t team = ReadIndexToken(line, L"uhcLanTeam"); team == 1 || team == 2) {
    g_team = team - 1;
  } else if (team >= 0) {
    Log(L"lanAutoStart: uhcLanTeam=%d is not a team (1 or 2); ignored", team);
  }
  std::size_t at = FindToken(line, L"uhcLanJoin");
  if (at != std::wstring::npos) {
    while (at < line.size() && (line[at] == L' ' || line[at] == L'=' || line[at] == L'\t')) {
      ++at;
    }
    if (at < line.size() && line[at] == L'"') {
      ++at;
    }
    std::wstring address;
    while (at < line.size() && line[at] != L'"' && line[at] != L' ' && line[at] != L'\t') {
      address += line[at++];
    }
    if (!AddressCharsOk(address)) {
      Log(L"lanAutoStart: uhcLanJoin on the command line has no valid address; ignored");
      return false;
    }
    g_action = Action::kJoin;
    g_address = address;
    return true;
  }
  if (FindToken(line, L"uhcLanHost") != std::wstring::npos) {
    g_action = Action::kHost;
    return true;
  }
  return false;
}

}  // namespace

bool LanStepsFromCommandLine() { return ReadCommandLine(); }

bool LanStepsVerify() {
  if (g_team != kNoTeam &&
      !VerifyAll("lanAutoStart team",
                 {&sites::kLanLobbyScreenInit, &sites::kLanLobbyScreenPage, &sites::kLanLobbyPageSettings,
                  &sites::kLanLobbyPageSlot, &sites::kLanLobbyTeamClick, &sites::kLanLobbyTeamClickSet,
                  &sites::kLanLobbySettingGetInt, &sites::kLanLobbySettingGetBool, &sites::kLanLobbySettingSetInt})) {
    Log(L"lanAutoStart: this game's lobby is not the one it knows; team %d is left to the player", g_team + 1);
    g_team = kNoTeam;
  }
  return VerifyAll("lanAutoStart",
                 {&sites::kLanConsoleExecute, &sites::kLanDoMpSetupLan, &sites::kLanScreenLookup, &sites::kLanCurrentScreen,
                  &sites::kLanScreenSwitch, &sites::kLanScreenClose,
                  &sites::kLanLoginDescriptorHandle, &sites::kLanScreenResolve,
                  &sites::kLanLoginScreenInit, &sites::kLanLoginScreenBrowser, &sites::kLanGadgetLookup,
                  &sites::kLanGadgetShownFlag,
                  &sites::kLanBrowserHostGadget, &sites::kLanBrowserIpGadget, &sites::kLanBrowserSession,
                  &sites::kLanBrowserSetText, &sites::kLanBrowserClickHost, &sites::kLanBrowserClickHostNext,
                  &sites::kLanBrowserClickJoinIp,
                  &sites::kLanBrowserHost, &sites::kLanBrowserJoinIp, &sites::kBStringFromWide,
                  &sites::kBStringFree, &sites::kLanBrowserRulesGadget, &sites::kLanBrowserNameGadget,
                  &sites::kLanBrowserModeGadget, &sites::kLanDropdownSelect,
                  &sites::kLanBrowserRulesFill, &sites::kLanDropdownCurrent, &sites::kLanGameClock,
                  &sites::kLanBrowserJoinRequest, &sites::kLanBrowserJoinStart, &sites::kLanBrowserCountdown});
}

void LanStepsAnnounce() {
  Log(L"lanAutoStart: will %ls once the main menu is up", g_action == Action::kHost ? L"host a LAN game"
                                                                                    : (L"join " + g_address).c_str());
  if (g_action == Action::kHost && g_rules >= 0) {
    Log(L"lanAutoStart: Game Rules entry %d", g_rules);
  }
  if (g_team != kNoTeam) {
    Log(L"lanAutoStart: then this player in team %d", g_team + 1);
  }
}

bool LanStepsRun() {
  RunStep();
  return g_step != Step::kDone;
}

#ifndef UHC_LAN_HELPER
Outcome ApplyLanAutoStart(const Config& config) {
  const auto* args = config.First("lanAutoStart");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  if (!ReadCommandLine() && !args->empty()) {
    if (_stricmp((*args)[0].c_str(), "host") == 0) {
      g_action = Action::kHost;
      for (std::size_t i = 1; i < args->size(); ++i) {
        const std::string& word = (*args)[i];
        const std::wstring value(word.begin() + (word.find('=') == std::string::npos ? word.size() : word.find('=') + 1),
                                 word.end());
        if (_strnicmp(word.c_str(), "rules=", 6) == 0) {
          // uhcLanRules on the command line wins over the cfg's rules=N.
          if (g_rules < 0) {
            g_rules = ParseIndex(value);
            if (g_rules < 0) {
              Log(L"lanAutoStart: \"%hs\" is not an entry number (0-63); ignored", word.c_str());
            }
          }
        } else {
          Log(L"lanAutoStart: unknown host argument \"%hs\"; expected rules=N", word.c_str());
        }
      }
    } else if (_stricmp((*args)[0].c_str(), "join") == 0 && args->size() >= 2) {
      g_address.assign((*args)[1].begin(), (*args)[1].end());
      if (AddressCharsOk(g_address)) {
        g_action = Action::kJoin;
      } else {
        Log(L"lanAutoStart: \"%hs\" is not an address", (*args)[1].c_str());
      }
    } else {
      Log(L"lanAutoStart: unknown arguments; expected host or join <address>");
    }
  }
  if (g_action == Action::kNone) {
    Log(L"lanAutoStart: no action (no +uhcLanHost or uhcLanJoin=\"<address>\" on the command line)");
    return Outcome::kApplied;
  }
  if (!LanStepsVerify()) {
    return Outcome::kFailed;
  }
  if (!AddD3D9Observer({nullptr, nullptr, nullptr, [](HRESULT) { RunStep(); }}, "lanAutoStart")) {
    return Outcome::kFailed;
  }
  LanStepsAnnounce();
  return Outcome::kApplied;
}
#endif

}  // namespace uhc
