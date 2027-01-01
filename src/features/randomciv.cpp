// randomCivLobby: a "Random" civilization in the LAN game setup lobby.
//
// In a LAN lobby a human chooses a home city in the Home Cities dialog (BMPESOHCPickerDlg), and the civ comes from it:
// BMPGameSetupPage::homeCitySelected 0x8B9752 writes the slot's Civ, HCFilename, HCLevel, HomeCityName and
// ExplorerName from the same record, through the lobby's network setters. Stock has a random civ, ID [db+5D74h]
// (1337), with its own "?" portrait and flag, but offers it only to AI slots (the Random Personality).
//
// - The picker: after its loaders (the answer to its home city query, whose epilogue is 0x71314A, and FUN_00712DD4)
//   have read, sorted and selected the profile's home cities, the lobby's
//   picker gets one more record in front, a copy of the first one with the game's own "Random" (string 19269,
//   cStringCPPersonality4, so it reads in the game's language) as its name and civ name, and the level kRandomLevel,
//   the mark the other hooks look for. Its row shows the random civ's flag
//   ([db+5D8Ch]) and "?" as its level (a hook on the picker's row fill, slot 0 of the vtable 0xBF5C30). Only the
//   lobby's picker gets it: its observer is the lobby page (page+5A8h), whose container handle is the picker's.
//   The row is left out when no record has a civ the draw could use.
// - Choosing it: homeCitySelected's head sees the mark and writes the random civ to the slot's Civ (int setter
//   0xA26321, the network path every other pick takes). Every machine, with or without this key, then shows the "?"
//   portrait and flag: the stock slot handlers already do that for the random civ. HCFilename keeps the last real
//   home city, so the lobby's file transfer always has a file.
// - Ready: before a local slot whose Civ is the random civ becomes Ready (its Ready click writes the setting through
//   the lobby's bool setter 0xA26341, hooked at its head), its machine draws a
//   civ among the civs of the player's own home cities that the game lets a human play (flags Visible and bit 2,
//   the test of the stock civ list and of the civ setter 0x8D53EE), one chance per civ, from the lobby's
//   GameRandomSeed (setting 13h, drawn by the host), the slot and the number of draws so far: no clock and no local
//   RNG. It then calls the stock homeCitySelected with the first home city of that civ, so Civ and the home city go
//   out together as a manual pick does. A Random slot never becomes Ready without a real civ.
//
// Nothing reaches the simulation: the game start reads the same settings as after a manual pick.
//
// civlessPlayerGuard: at the game start, the player setup (FUN_0070904B, FUN_0070A488) gives each player its civ
// through FUN_008D53EE, which refuses a civ that does not exist or lacks bit 2 and leaves the player without one; the
// game then falls at 0x7C252C. That happens with a Random Personality AI whose only candidate civs other players
// hold (FUN_008D7F30 returns -1), or a human whose Civ is still the random civ. On those two calls only, the guard
// replaces such a civ with one drawn from the playable civs with the synced RNG (0xC66588, stream 2), the RNG stock
// draws the random AI's civ with. It changes the game start, so every machine of a game needs it.
#include <windows.h>

#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"

namespace uhc {
namespace {

struct GameString {
  wchar_t* text = nullptr;
};

using StringCtorFn = GameString*(__thiscall*)(GameString*, const wchar_t*);
using StringFromIdFn = GameString*(__thiscall*)(GameString*, int);
using StringAssignFn = GameString*(__thiscall*)(GameString*, const GameString*);
using StringDtorFn = void(__thiscall*)(GameString*);
using ArrayResizeFn = bool(__thiscall*)(void* array, int count, bool exact);
using RecordCopyFn = void(__thiscall*)(void* dst, const void* src);
using PickerCountFn = void(__thiscall*)(void* picker);
using ListSelectedFn = int(__thiscall*)(void* list);
using ListSelectFn = void(__thiscall*)(void* list, int row);
using ListRefreshFn = void(__thiscall*)(void* list);
using CivIdByNameFn = int(__thiscall*)(void* db, const char* name);
using CivByIdFn = std::uint8_t*(__thiscall*)(void* db, int id);
using GadgetTextureFn = void(__thiscall*)(void* gadget, int texture);
using GadgetSetTextFn = void(__thiscall*)(void* gadget, const GameString* text);
using HandleFn = void*(__cdecl*)(int handle);
using ReleaseFn = void(__cdecl*)(int handle);
using SettingGetIntFn = bool(__thiscall*)(void* lobby, int id, int* out);
using SettingSetIntFn = bool(__thiscall*)(void* lobby, int id, int value);
using SettingGetStringFn = bool(__thiscall*)(void* lobby, int id, GameString* out);
using HcSelectedFn = void(__thiscall*)(void* observer, const void* record);
using RandRangeFn = int(__thiscall*)(void* rng, int stream, int lo, int hi);

const auto kStringCtor = reinterpret_cast<StringCtorFn>(0x00401A12);
const auto kStringFromId = reinterpret_cast<StringFromIdFn>(0x0058EA52);
const auto kStringAssign = reinterpret_cast<StringAssignFn>(0x0040196F);
const auto kStringDtor = reinterpret_cast<StringDtorFn>(0x004010CA);
const auto kArrayResize = reinterpret_cast<ArrayResizeFn>(0x00711421);
const auto kRecordCopy = reinterpret_cast<RecordCopyFn>(0x008608F4);
const auto kPickerCount = reinterpret_cast<PickerCountFn>(0x00711571);
const auto kListSelected = reinterpret_cast<ListSelectedFn>(0x008118F1);
const auto kListSelect = reinterpret_cast<ListSelectFn>(0x00811DFC);
const auto kListRefresh = reinterpret_cast<ListRefreshFn>(0x00811BF0);
const auto kCivIdByName = reinterpret_cast<CivIdByNameFn>(0x0058E71F);
const auto kCivById = reinterpret_cast<CivByIdFn>(0x00405C2E);
const auto kGadgetTexture = reinterpret_cast<GadgetTextureFn>(0x00593D42);
const auto kGadgetFromHandle = reinterpret_cast<HandleFn>(0x00404296);
const auto kDialogFromHandle = reinterpret_cast<HandleFn>(0x00449057);
const auto kRelease = reinterpret_cast<ReleaseFn>(0x0040431B);
const auto kSettingGetInt = reinterpret_cast<SettingGetIntFn>(0x00A2639F);
const auto kSettingSetInt = reinterpret_cast<SettingSetIntFn>(0x00A26321);
const auto kSettingGetString = reinterpret_cast<SettingGetStringFn>(0x00A263C7);
const auto kHcSelected = reinterpret_cast<HcSelectedFn>(0x008B9752);  // our hook passes other records through
const auto kRandRange = reinterpret_cast<RandRangeFn>(0x004228DF);

constexpr std::uint32_t kGame = 0x00C66234;         // [game+140h] = the database
constexpr std::uint32_t kSyncedRng = 0x00C66588;
constexpr std::uint32_t kRowFillSlot = 0x00BF5C30;
constexpr int kRandomNameString = 19269;            // "Random" (cStringCPPersonality4), localised by the game
constexpr int kRandomLevel = -1337;                 // the Random record's level: the mark the hooks test

// BHomeCityInfo, 40h bytes: +4 the home city's name, +18h its civ's name, +24h its level, +3Ch its file.
constexpr int kRecordSize = 0x40;
constexpr int kRecordName = 0x04;
constexpr int kRecordCiv = 0x18;
constexpr int kRecordLevel = 0x24;

// The picker (AHomeCityPicker): +140h its list interface, +200h the container handle, +204h its observer,
// +208h the records (data, count, capacity), +248h its list. Rows i = 0..4: flag gadget +188h+4i, level +1B0h+4i.
// The lobby page: +538h its settings, +544h the local slot, +5A8h the picker's observer, +630h the picker's
// handle, +638h the container handle. Setting IDs: Civ of slot s 56h + 18h*s, GameRandomSeed 13h.

std::uint8_t* Database() {
  const auto game = *reinterpret_cast<std::uint8_t**>(kGame);
  return game == nullptr ? nullptr : *reinterpret_cast<std::uint8_t**>(game + 0x140);
}

int RandomCivId(std::uint8_t* db) { return *reinterpret_cast<int*>(db + 0x5D74); }

bool ReadInt(const void* address, int* out) {
  __try {
    *out = *static_cast<const volatile int*>(address);
    return true;
  } __except (EXCEPTION_EXECUTE_HANDLER) {
    return false;
  }
}

int GetInt(void* lobby, int id, int fallback) {
  int value = fallback;
  if (!kSettingGetInt(lobby, id, &value)) {
    return fallback;
  }
  return value;
}

bool IsRandomRecord(const std::uint8_t* record) {
  return record != nullptr && *reinterpret_cast<const int*>(record + kRecordLevel) == kRandomLevel;
}

// A civ the game lets a human play: it exists, and has flag bits 0 (Visible) and 2.
bool Playable(std::uint8_t* db, int id) {
  if (id <= 0) {
    return false;
  }
  std::uint8_t* const civ = kCivById(db, id);
  if (civ == nullptr || *reinterpret_cast<std::uint32_t*>(civ + 0x12C) <= 2) {
    return false;
  }
  const std::uint8_t* const bits = *reinterpret_cast<std::uint8_t**>(civ + 0x128);
  return bits != nullptr && (bits[0] & 5) == 5;
}

std::string Narrow(const GameString* s) {
  std::string out;
  if (s->text != nullptr) {
    for (const wchar_t* p = s->text; *p != 0 && out.size() < 255; ++p) {
      out.push_back(*p < 0x80 ? static_cast<char>(*p) : '?');
    }
  }
  return out;
}

std::wstring Wide(const GameString* s) { return s->text == nullptr ? std::wstring() : std::wstring(s->text); }

int RecordCiv(std::uint8_t* db, const std::uint8_t* record) {
  const std::string name = Narrow(reinterpret_cast<const GameString*>(record + kRecordCiv));
  return name.empty() ? -1 : kCivIdByName(db, name.c_str());
}

struct Candidate {
  int civ;
  int record;
};

// The civs of the picker's records a human may play, each once, with its first record (the list's order).
std::vector<Candidate> Pool(std::uint8_t* db, std::uint8_t* records, int count) {
  std::vector<Candidate> pool;
  for (int i = 0; i < count; ++i) {
    const std::uint8_t* const record = records + i * kRecordSize;
    if (IsRandomRecord(record)) {
      continue;
    }
    const int civ = RecordCiv(db, record);
    if (!Playable(db, civ)) {
      continue;
    }
    bool seen = false;
    for (const auto& c : pool) {
      seen = seen || c.civ == civ;
    }
    if (!seen) {
      pool.push_back({civ, i});
    }
  }
  return pool;
}

// The lobby page that owns this picker, or null for any other picker (single player's).
std::uint8_t* LobbyPage(std::uint8_t* picker) {
  const int container = *reinterpret_cast<int*>(picker + 0x200);
  std::uint8_t* const observer = *reinterpret_cast<std::uint8_t**>(picker + 0x204);
  if (container == 0 || observer == nullptr) {
    return nullptr;
  }
  std::uint8_t* const page = observer - 0x5A8;
  int pageContainer = 0;
  if (!ReadInt(page + 0x638, &pageContainer) || pageContainer != container) {
    return nullptr;
  }
  return page;
}

std::uint32_t Mix(std::uint32_t x) {
  x ^= x >> 16;
  x *= 0x7FEB352Du;
  x ^= x >> 15;
  x *= 0x846CA68Bu;
  x ^= x >> 16;
  return x;
}

int g_draws = 0;                   // draws made in this game session, part of the draw's key
std::uint8_t* g_page = nullptr;    // the lobby page last seen by the picker hooks (checked before each use)
bool g_randomRowSelected = false;  // the lobby picker's Random row is its selected row (kept over a reload)
bool g_logPool = false;            // "log": each draw lists its pool

using CheckFromHandleFn = void*(__cdecl*)(int handle);
using CheckSetFn = void(__thiscall*)(void* checkbox, int state);
const auto kCheckFromHandle = reinterpret_cast<CheckFromHandleFn>(0x00AB8006);
const auto kCheckSet = reinterpret_cast<CheckSetFn>(0x00AB7FB6);

// The slot's Ready checkbox back to unchecked, as the slot handler does when it refuses Ready (0x7769F5).
void Uncheck(std::uint8_t* slot) {
  const int handle = *reinterpret_cast<int*>(slot + 0x5C);
  if (void* const box = kCheckFromHandle(handle)) {
    kRelease(handle);
    kCheckSet(box, 0);
  }
}

void SetString(GameString* field, const wchar_t* text) {
  GameString temp;
  kStringCtor(&temp, text);
  kStringAssign(field, &temp);
  kStringDtor(&temp);
}

}  // namespace

extern "C" {

void __stdcall UhcRandomCivPickerLoaded(std::uint8_t* picker) {
  std::uint8_t* const db = Database();
  std::uint8_t* const page = LobbyPage(picker);
  if (db == nullptr || page == nullptr) {
    return;
  }
  g_page = page;
  auto* const array = picker + 0x208;
  auto records = *reinterpret_cast<std::uint8_t**>(array);
  const int count = *reinterpret_cast<int*>(array + 4);
  if (records == nullptr || count < 1 || IsRandomRecord(records)) {
    return;
  }
  if (Pool(db, records, count).empty()) {
    Log(L"randomCivLobby: no home city of a civ the draw can use; the Random row is left out");
    return;
  }
  void* const list = *reinterpret_cast<void**>(picker + 0x248);
  const int selected = list != nullptr ? kListSelected(list) : -1;
  if (!kArrayResize(array, count + 1, false)) {
    return;
  }
  records = *reinterpret_cast<std::uint8_t**>(array);
  // The new last element is a constructed record; move it to the front (the game's own resize moves records as
  // raw bytes too), then make it a copy of the first real one with the Random name, civ name and level.
  std::uint8_t spare[kRecordSize];
  std::memcpy(spare, records + count * kRecordSize, kRecordSize);
  std::memmove(records + kRecordSize, records, count * kRecordSize);
  std::memcpy(records, spare, kRecordSize);
  kRecordCopy(records, records + kRecordSize);
  // The name and the civ name (the tooltip's civilization line) are the game's own "Random", string 19269, so
  // they read in the game's language; no civ has that name, so no lookup by name finds one.
  GameString name;
  kStringFromId(&name, kRandomNameString);
  kStringAssign(reinterpret_cast<GameString*>(records + kRecordName), &name);
  kStringAssign(reinterpret_cast<GameString*>(records + kRecordCiv), &name);
  kStringDtor(&name);
  *reinterpret_cast<int*>(records + kRecordLevel) = kRandomLevel;
  kPickerCount(picker);
  // Keep the selection on the same home city, or on Random when the slot's civ is the random civ.
  // A reload (the answer to the picker's query can arrive after the player clicked a row) keeps Random selected.
  int row = g_randomRowSelected ? 0 : (selected >= 0 ? selected + 1 : -1);
  void* const settings = *reinterpret_cast<void**>(page + 0x538);
  const int slot = *reinterpret_cast<int*>(page + 0x544);
  if (settings != nullptr && slot >= 0 && slot < 8 && GetInt(settings, 0x56 + 0x18 * slot, -1) == RandomCivId(db)) {
    row = 0;
  }
  if (list != nullptr && row >= 0) {
    kListSelect(list, row);
    kListRefresh(list);
  }
}

void __stdcall UhcRandomCivRowsFilled(std::uint8_t* listIface, int top) {
  std::uint8_t* const picker = listIface - 0x140;
  std::uint8_t* const records = *reinterpret_cast<std::uint8_t**>(picker + 0x208);
  const int count = *reinterpret_cast<int*>(picker + 0x20C);
  std::uint8_t* const db = Database();
  if (db == nullptr || records == nullptr || count < 1 || !IsRandomRecord(records) || top > 0 || top < -4) {
    return;
  }
  const int row = -top;  // the row that shows record 0
  const int flagHandle = *reinterpret_cast<int*>(picker + 0x188 + 4 * row);
  if (void* const flag = kGadgetFromHandle(flagHandle)) {
    kRelease(flagHandle);
    kGadgetTexture(flag, *reinterpret_cast<int*>(db + 0x5D8C));
  }
  // The row's tooltip (the row button's text +68h) shows the level; the mark is not one, so it reads "?".
  const int rowHandle = *reinterpret_cast<int*>(picker + 0x174 + 4 * row);
  if (auto* const button = static_cast<std::uint8_t*>(kGadgetFromHandle(rowHandle))) {
    kRelease(rowHandle);
    auto* const tip = reinterpret_cast<GameString*>(button + 0x68);
    std::wstring text = Wide(tip);
    const std::wstring mark = std::to_wstring(kRandomLevel);
    const std::size_t at = text.find(mark);
    if (at != std::wstring::npos) {
      text.replace(at, mark.size(), L"?");
      SetString(tip, text.c_str());
    }
  }
  const int levelHandle = *reinterpret_cast<int*>(picker + 0x1B0 + 4 * row);
  if (void* const level = kGadgetFromHandle(levelHandle)) {
    kRelease(levelHandle);
    GameString text;
    kStringCtor(&text, L"?");
    const auto setText = (*reinterpret_cast<GadgetSetTextFn**>(level))[0x80 / 4];
    setText(level, &text);
    kStringDtor(&text);
  }
}

void __stdcall UhcRandomCivRowSelected(std::uint8_t* listIface) {
  std::uint8_t* const picker = listIface - 0x140;
  std::uint8_t* const records = *reinterpret_cast<std::uint8_t**>(picker + 0x208);
  void* const list = *reinterpret_cast<void**>(picker + 0x248);
  if (LobbyPage(picker) == nullptr || records == nullptr || *reinterpret_cast<int*>(picker + 0x20C) < 1 ||
      list == nullptr) {
    return;
  }
  g_randomRowSelected = IsRandomRecord(records) && kListSelected(list) == 0;
}

// The picker's OK action 0x712764 (a double click on a row, Enter): in a LAN lobby it loads the chosen home city's
// file before it passes it on. The Random row has no file of its own, so it goes to the observer at once, as the
// Submit button does (0x7126F5: observer slot 0, then the dialog hides through its vtable +58h).
int __stdcall UhcRandomCivOkAction(std::uint8_t* picker) {
  void* const list = *reinterpret_cast<void**>(picker + 0x248);
  std::uint8_t* const records = *reinterpret_cast<std::uint8_t**>(picker + 0x208);
  std::uint8_t* const observer = *reinterpret_cast<std::uint8_t**>(picker + 0x204);
  if (list == nullptr || records == nullptr || observer == nullptr || kListSelected(list) != 0 ||
      !IsRandomRecord(records)) {
    return 0;
  }
  using ObserverPickFn = void(__thiscall*)(void* observer, const void* record);
  using HideFn = void(__thiscall*)(void* gadget, int);
  (*reinterpret_cast<ObserverPickFn**>(observer))[0](observer, records);
  (*reinterpret_cast<HideFn**>(picker))[0x58 / 4](picker, 0);
  return 1;
}

int __stdcall UhcRandomCivHcSelected(std::uint8_t* observer, const std::uint8_t* record) {
  if (!IsRandomRecord(record)) {
    return 0;
  }
  std::uint8_t* const db = Database();
  std::uint8_t* const page = observer - 0x5A8;
  g_page = page;
  void* const settings = *reinterpret_cast<void**>(page + 0x538);
  const int slot = *reinterpret_cast<int*>(page + 0x544);
  if (db != nullptr && settings != nullptr && slot >= 0 && slot < 8) {
    const int id = 0x56 + 0x18 * slot;
    if (GetInt(settings, id, -1) != RandomCivId(db)) {
      kSettingSetInt(settings, id, RandomCivId(db));
      kSettingSetInt(settings, 0x63 + 0x18 * slot, 0);  // HCLevel: 0, as stock shows for a random AI
      Log(L"randomCivLobby: player %d chose Random", slot + 1);
    }
  }
  return 1;
}

}  // extern "C"
namespace {

bool DrawForSlot(std::uint8_t* page, void* settings, int index) {
  std::uint8_t* const db = Database();
  const int handle = *reinterpret_cast<int*>(page + 0x630);
  auto* const picker = static_cast<std::uint8_t*>(kDialogFromHandle(handle));
  if (picker == nullptr) {
    Log(L"randomCivLobby: player %d is Random, but the home city picker is gone; not Ready", index + 1);
    return false;
  }
  kRelease(handle);
  std::uint8_t* const records = *reinterpret_cast<std::uint8_t**>(picker + 0x208);
  const int count = *reinterpret_cast<int*>(picker + 0x20C);
  const std::vector<Candidate> pool = Pool(db, records, count);
  if (pool.empty()) {
    Log(L"randomCivLobby: player %d is Random, but none of its home cities has a civ to draw; not Ready", index + 1);
    return false;
  }
  if (g_logPool) {
    std::wstring names;
    for (const auto& c : pool) {
      const std::uint8_t* const civ = kCivById(db, c.civ);
      const char* const n = civ != nullptr ? *reinterpret_cast<const char* const*>(civ + 4) : nullptr;
      names += names.empty() ? L"" : L", ";
      for (const char* q = n != nullptr ? n : "?"; *q != 0; ++q) {
        names.push_back(static_cast<wchar_t>(static_cast<unsigned char>(*q)));
      }
    }
    Log(L"randomCivLobby: player %d's pool (%d civs of %d home cities): %ls", index + 1, static_cast<int>(pool.size()),
        count - 1, names.c_str());
  }
  const std::uint32_t seed = static_cast<std::uint32_t>(GetInt(settings, 0x13, 0));
  const std::uint32_t key = Mix(seed ^ Mix(0x9E3779B9u * static_cast<std::uint32_t>(index + 1) +
                                           0x85EBCA6Bu * static_cast<std::uint32_t>(g_draws)));
  const int pick = static_cast<int>(key % pool.size());
  ++g_draws;
  const std::uint8_t* const record = records + pool[pick].record * kRecordSize;
  const std::uint8_t* const civ = kCivById(db, pool[pick].civ);
  const char* const civName = civ != nullptr ? *reinterpret_cast<const char* const*>(civ + 4) : "?";
  Log(L"randomCivLobby: player %d drew %hs (%d of %d civs, seed %u, draw %d), home city \"%ls\"", index + 1,
      civName != nullptr ? civName : "?", pick + 1, static_cast<int>(pool.size()), seed, g_draws,
      Wide(reinterpret_cast<const GameString*>(record + kRecordName)).c_str());
  kHcSelected(page + 0x5A8, record);
  const int civNow = GetInt(settings, 0x56 + 0x18 * index, -1);
  if (civNow == RandomCivId(db)) {
    Log(L"randomCivLobby: player %d's civ did not change; not Ready", index + 1);
    return false;
  }
  GameString file;
  std::wstring fileName;
  if (kSettingGetString(settings, 0x64 + 0x18 * index, &file) && file.text != nullptr) {
    fileName = file.text;
  }
  kStringDtor(&file);
  Log(L"randomCivLobby: player %d's slot now has civ %d and home city file \"%ls\"", index + 1, civNow,
      fileName.c_str());
  return true;
}

}  // namespace

extern "C" {

int __stdcall UhcRandomCivBeforeBool(void* settings, int id, int value) {
  const int field = id - 0x61;  // Ready of slot s is 61h + 18h*s
  if ((value & 0xFF) == 0 || field < 0 || field % 0x18 != 0 || field / 0x18 >= 8 || g_page == nullptr) {
    return 1;
  }
  const int index = field / 0x18;
  std::uint8_t* const page = g_page;
  int pageSettings = 0;
  int localSlot = -1;
  if (!ReadInt(page + 0x538, &pageSettings) || !ReadInt(page + 0x544, &localSlot) ||
      pageSettings != static_cast<int>(reinterpret_cast<std::uintptr_t>(settings)) || localSlot != index) {
    return 1;  // not the lobby page we know, or not the local player's slot
  }
  std::uint8_t* const db = Database();
  if (db == nullptr || GetInt(settings, 0x56 + 0x18 * index, -1) != RandomCivId(db)) {
    return 1;
  }
  if (!DrawForSlot(page, settings, index)) {
    Uncheck(page + 0x154 + 0x7C * index);
    return 0;
  }
  return 1;
}

void __stdcall UhcCivlessGuard(std::uint8_t* player, int* civArg) {
  std::uint8_t* const db = Database();
  if (db == nullptr) {
    return;
  }
  if (Playable(db, *civArg)) {
    const char* const name = *reinterpret_cast<const char* const*>(kCivById(db, *civArg) + 4);
    Log(L"civlessPlayerGuard: player %d starts as %hs", *reinterpret_cast<int*>(player), name != nullptr ? name : "?");
    return;
  }
  std::vector<int> pool;
  const int civs = *reinterpret_cast<int*>(db + 0x28);
  for (int id = 1; id < civs; ++id) {
    if (Playable(db, id)) {
      pool.push_back(id);
    }
  }
  if (pool.empty()) {
    return;
  }
  const int pick = kRandRange(reinterpret_cast<void*>(kSyncedRng), 2, 0, static_cast<int>(pool.size()) - 1);
  if (pick < 0 || pick >= static_cast<int>(pool.size())) {
    return;
  }
  const int was = *civArg;
  *civArg = pool[pick];
  const char* const name = *reinterpret_cast<const char* const*>(kCivById(db, pool[pick]) + 4);
  Log(L"civlessPlayerGuard: player %d had civ %d, which no player can have; it gets %hs (%d of %d, synced RNG)",
      *reinterpret_cast<int*>(player), was, name != nullptr ? name : "?", pick + 1, static_cast<int>(pool.size()));
}

void UhcRandomCivHcSelectedHook();
void UhcRandomCivBoolSetHook();
void UhcRandomCivPickerLoadedHook();
void UhcRandomCivPickerQueriedHook();
void UhcRandomCivOkActionHook();
void UhcRandomCivRowFillHook();
void UhcRandomCivRowSelectHook();
void UhcCivlessGuardHook();

}  // extern "C"

Outcome ApplyRandomCivLobby(const Config& config) {
  const auto* args = config.First("randomCivLobby");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  if (args->size() > 1 || (args->size() == 1 && _stricmp((*args)[0].c_str(), "log") != 0)) {
    Log(L"randomCivLobby: takes no argument but \"log\"");
    return Outcome::kFailed;
  }
  g_logPool = args->size() == 1;
  if (!VerifyAll("randomCivLobby",
                 {&sites::kRandomCivHcSelected, &sites::kRandomCivBoolSet, &sites::kRandomCivCheckFromHandle, &sites::kRandomCivCheckSet, &sites::kRandomCivPickerLoaded,
                  &sites::kRandomCivPickerQueried, &sites::kRandomCivOkAction,
                  &sites::kRandomCivRowFillSlot, &sites::kRandomCivRowSelectSlot, &sites::kRandomCivArrayResize, &sites::kRandomCivRecordCopy,
                  &sites::kRandomCivPickerCount, &sites::kRandomCivListSelected, &sites::kRandomCivListSelect,
                  &sites::kRandomCivListRefresh, &sites::kRandomCivStringFromId, &sites::kRandomCivStringAssign,
                  &sites::kRandomCivCivIdByName, &sites::kRandomCivCivById, &sites::kRandomCivGadgetTexture,
                  &sites::kRandomCivGadgetFromHandle, &sites::kRandomCivDialogFromHandle,
                  &sites::kRandomCivGadgetRelease, &sites::kRandomCivSettingGetInt, &sites::kRandomCivRandomId,
                  &sites::kRandomCivRandomFlag, &sites::kPlayerIconSettingSet, &sites::kPlayerIconStringCtor,
                  &sites::kPlayerIconStringDtor})) {
    return Outcome::kFailed;
  }
  if (!WriteJmp(sites::kRandomCivHcSelected.va, reinterpret_cast<const void*>(&UhcRandomCivHcSelectedHook), 7) ||
      !WriteJmp(sites::kRandomCivBoolSet.va, reinterpret_cast<const void*>(&UhcRandomCivBoolSetHook), 7) ||
      !WriteJmp(sites::kRandomCivPickerLoaded.va, reinterpret_cast<const void*>(&UhcRandomCivPickerLoadedHook),
                7) ||
      !WriteJmp(sites::kRandomCivPickerQueried.va + 0x0E, reinterpret_cast<const void*>(&UhcRandomCivPickerQueriedHook), 7) ||
      !WriteJmp(sites::kRandomCivOkAction.va, reinterpret_cast<const void*>(&UhcRandomCivOkActionHook), 6) ||
      !WriteDword(kRowFillSlot, reinterpret_cast<std::uint32_t>(&UhcRandomCivRowFillHook)) ||
      !WriteDword(kRowFillSlot + 4, reinterpret_cast<std::uint32_t>(&UhcRandomCivRowSelectHook))) {
    return Outcome::kFailed;
  }
  Log(L"randomCivLobby: the LAN lobby's Home Cities dialog offers Random; the civ is drawn when the player is Ready "
      L"and goes out as a normal home city pick");
  return Outcome::kApplied;
}

Outcome ApplyCivlessPlayerGuard(const Config& config) {
  const auto* args = config.First("civlessPlayerGuard");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  if (!args->empty()) {
    Log(L"civlessPlayerGuard: takes no arguments");
    return Outcome::kFailed;
  }
  if (!VerifyAll("civlessPlayerGuard", {&sites::kCivlessGuardHead, &sites::kCivlessGuardCallA,
                                        &sites::kCivlessGuardCallB, &sites::kCivlessGuardRandRange,
                                        &sites::kRandomCivCivById})) {
    return Outcome::kFailed;
  }
  if (!WriteJmp(sites::kCivlessGuardHead.va, reinterpret_cast<const void*>(&UhcCivlessGuardHook), 8)) {
    return Outcome::kFailed;
  }
  Log(L"civlessPlayerGuard: at the game start, a player whose civ cannot be set gets one from the synced RNG "
      L"(every machine of the game needs this key)");
  return Outcome::kApplied;
}

}  // namespace uhc
