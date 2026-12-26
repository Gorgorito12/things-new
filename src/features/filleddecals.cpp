// filledDecals [log]: the selection circle of every player's unit is always drawn, in its owner's colour, and a
// selected unit shows the same circle filled (live switch of the options menu).
//
// Each frame FUN_0045CF72 walks the units in view. For each one, 0x44F1CB brings its ground decal up to date and puts
// in it the picture of the selection ([[decal+84h]]: the anim file's <SelectedTexture> when the unit is selected, else
// none), then the walk asks again whether it is selected (0x44E641: 0x45D272 on land, 0x4BD225 on water) and, if so
// and the selection is being shown ([selection+38h]), adds the decal to its owner's list, drawn in the player's colour
// (0x45CF21). Both calls are redirected to one hook:
// - selected: the picture becomes its filled version, the file art\<picture>_filled.ddt;
// - not selected: the picture is the stock one and the answer is yes, so the stock code draws it.
// Only for a living unit of a player (never Gaia) whose proto can be selected and is of a type in kTypes: soldiers,
// villagers, ships, heroes and wagons, and livestock. Buildings, resources, crates and scenery stay as they are.
// A unit out of the local player's sight is not in the walk, so nothing hidden is given away.
// Only pictures change, on this PC: nothing of the simulation is read or written by the hook but the unit's owner,
// hit points and proto.
#include <windows.h>

#include <cstdint>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../menuoptions.h"
#include "../patch.h"
#include "../unittypes.h"

extern "C" {
void UhcFilledDecalsHook();
// Read by the hook: the player's switch. Always on when the key does not follow the options menu.
bool g_uhcFilledDecals = true;
}

namespace {

constexpr std::uint32_t kGraphicsGlobal = 0x00C66044;  // +6A8h the texture manager
constexpr std::uint32_t kTextureManager = 0x6A8;       // [manager+4]: its entries by handle; [entry+4] the name
constexpr std::int32_t kSelectableFlag = 0x0C;         // proto flag, on unless <Flag>NotSelectable</Flag>
constexpr const char* kTypes[] = {"UnitClass", "AbstractWagon", "Herdable"};
constexpr const wchar_t* kPlainPicture = L"shadows_selections\\selection_circle_64x64";
constexpr const wchar_t* kSuffix = L"_filled";

using IsSelectedFn = bool(__thiscall*)(const char* selection, const void* unit);
using TextureByNameFn = std::int32_t(__thiscall*)(const char* manager, const wchar_t* name, int, int, int);
using ProtoIsTypeFn = bool(__thiscall*)(const char* proto, std::int32_t typeId);
const auto kIsSelected = reinterpret_cast<IsSelectedFn>(0x0044E641);
const auto kTextureByName = reinterpret_cast<TextureByNameFn>(0x0058E3EB);
const auto kProtoIsType = reinterpret_cast<ProtoIsTypeFn>(0x0044D7FA);

std::int32_t g_types[sizeof(kTypes) / sizeof(kTypes[0])];  // unittype IDs, set on each database load
std::int32_t g_building = -1;
std::vector<std::uint8_t> g_protos;  // by proto ID: 0 not asked yet, 1 has a circle, 2 has not; +4 logged

struct Picture {
  const char* entry = nullptr;  // the manager's entry the answer is for
  std::int32_t filled = -1;     // the filled picture's handle, -1 without one
};
std::vector<Picture> g_pictures;  // by the stock picture's handle
std::wstring g_art;               // <game>\art\ .
bool g_log = false;

template <typename T>
T Field(const char* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(base + offset);
}

void NewDatabase(char*) { g_protos.clear(); }

bool HasFlag(const char* proto, std::int32_t flag) {
  return Field<std::int32_t>(proto, 0x54) > flag &&
         (Field<const std::uint8_t*>(proto, 0x50)[flag >> 3] >> (flag & 7) & 1) != 0;
}

bool AskProto(const char* proto) {
  if (!HasFlag(proto, kSelectableFlag) || (g_building >= 0 && kProtoIsType(proto, g_building))) {
    return false;
  }
  for (const std::int32_t type : g_types) {
    if (type >= 0 && kProtoIsType(proto, type)) {
      return true;
    }
  }
  return false;
}

// A living unit of a player whose proto has a circle.
bool HasCircle(const char* unit) {
  const char* proto = Field<const char*>(unit, 0x5C);
  const char* owner = Field<const char*>(unit, 0x44);
  if (proto == nullptr || owner == nullptr || *owner <= 0 || !(Field<float>(unit, 0x64) > 0.0f)) {
    return false;
  }
  const std::int32_t id = Field<std::int32_t>(proto, 0x04);
  if (id < 0) {
    return false;
  }
  if (static_cast<std::size_t>(id) >= g_protos.size()) {
    g_protos.resize(static_cast<std::size_t>(id) + 256, 0);
  }
  std::uint8_t& known = g_protos[id];
  if (known == 0) {
    known = AskProto(proto) ? 1 : 2;
  }
  return (known & 1) != 0;
}

// With "log", one line per proto of kTypes whose anim file gives no selection picture at its normal detail: the game
// draws none for it when it is selected either, and only the anim file can give it one.
void LogNoPicture(const char* unit) {
  const char* proto = Field<const char*>(unit, 0x5C);
  std::uint8_t& known = g_protos[Field<std::int32_t>(proto, 0x04)];
  if ((known & 4) == 0) {
    known |= 4;
    const char* name = Field<const char*>(proto, 0x10);
    uhc::Log(L"filledDecals: %hs has no <SelectedTexture> in the part of its anim file in use: no circle, as when it "
             L"is selected without this key", name == nullptr ? "?" : name);
  }
}

bool HasFile(const std::wstring& picture) {
  const DWORD attributes = GetFileAttributesW((g_art + picture + L".ddt").c_str());
  return attributes != INVALID_FILE_ATTRIBUTES && (attributes & FILE_ATTRIBUTE_DIRECTORY) == 0;
}

// The filled version of a selection picture: its own file, else the plain circle's.
std::int32_t FindFilled(const char* manager, const char* entry) {
  const wchar_t* stock = Field<const wchar_t*>(entry, 0x04);
  std::wstring name = stock == nullptr ? L"" : stock;
  if (name.size() > 4 && _wcsicmp(name.c_str() + name.size() - 4, L".ddt") == 0) {
    name.resize(name.size() - 4);
  }
  std::wstring filled = name + kSuffix;
  const bool own = !name.empty() && HasFile(filled);
  if (!own) {
    filled = std::wstring(kPlainPicture) + kSuffix;
    if (!HasFile(filled)) {
      uhc::Log(L"filledDecals: no art\\%ls%ls.ddt nor the plain circle's; a selected unit keeps the empty picture",
               name.c_str(), kSuffix);
      return -1;
    }
  }
  const std::int32_t handle = kTextureByName(manager, filled.c_str(), 0, 0, -1);
  if (!own) {
    uhc::Log(L"filledDecals: no art\\%ls%ls.ddt; the plain filled circle is used", name.c_str(), kSuffix);
  } else if (g_log) {
    uhc::Log(L"filledDecals: %ls is filled with %ls", name.c_str(), filled.c_str());
  }
  return handle;
}

std::int32_t FilledOf(std::int32_t picture) {
  const char* graphics = *reinterpret_cast<const char* const*>(kGraphicsGlobal);
  if (picture < 0 || graphics == nullptr) {
    return -1;
  }
  const char* manager = graphics + kTextureManager;
  if (picture >= Field<std::int32_t>(manager, 0x08)) {
    return -1;
  }
  const char* entry = Field<const char* const*>(manager, 0x04)[picture];
  if (entry == nullptr) {
    return -1;
  }
  if (static_cast<std::size_t>(picture) >= g_pictures.size()) {
    g_pictures.resize(static_cast<std::size_t>(picture) + 256);
  }
  if (g_pictures[picture].entry != entry) {
    const std::int32_t filled = FindFilled(manager, entry);
    g_pictures[picture] = {entry, filled};
  }
  return g_pictures[picture].filled;
}

// The unit's own selection picture, from its anim file (def+18h): -1 without one.
std::int32_t StockPicture(const char* unit) {
  const char* visual = Field<const char*>(unit, 0x60);
  const char* anim = visual == nullptr ? nullptr : Field<const char*>(visual, 0xA8);
  const char* def = anim == nullptr ? nullptr : Field<const char*>(anim, 0x38);
  return def == nullptr ? -1 : Field<std::int32_t>(def, 0x18);
}

// From the options menu's Apply, on the game's thread.
void OnMenuSwitch(bool on) {
  g_uhcFilledDecals = on;
  uhc::Log(L"filledDecals: %ls from the options menu", on ? L"on" : L"off");
}

}  // namespace

// In place of the stock "is this unit selected?" of the walk: whether its decal is drawn, with its picture set.
extern "C" bool __stdcall UhcFilledDecal(const char* selection, const void* handle, const char* unit, char* decal) {
  const bool selected = kIsSelected(selection, handle);
  if (!HasCircle(unit)) {
    return selected;
  }
  const std::int32_t stock = StockPicture(unit);
  if (stock < 0) {
    if (g_log) {
      LogNoPicture(unit);
    }
    return selected;
  }
  const std::int32_t filled = selected ? FilledOf(stock) : -1;
  **reinterpret_cast<std::int32_t**>(decal + 0x84) = filled >= 0 ? filled : stock;
  return true;
}

namespace uhc {

Outcome ApplyFilledDecals(const Config& config) {
  const Config::Args* args = config.First("filledDecals");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      g_log = true;
    } else {
      Log(L"filledDecals: unknown option %hs (expected [log]); not applied", arg.c_str());
      return Outcome::kFailed;
    }
  }
  wchar_t exe[MAX_PATH];
  const DWORD length = GetModuleFileNameW(nullptr, exe, MAX_PATH);
  g_art.assign(exe, length < MAX_PATH ? length : 0);
  g_art.resize(g_art.find_last_of(L'\\') + 1);
  g_art += L"art\\";
  if (!VerifyAll("filledDecals", {&sites::kDecalUpdateHead, &sites::kDecalDefinition, &sites::kDecalPicture,
                                  &sites::kDecalPictureStore, &sites::kDecalLandSelected, &sites::kDecalWaterSelected,
                                  &sites::kIsSelected, &sites::kTextureByName, &sites::kIsA})) {
    return Outcome::kFailed;
  }
  for (std::size_t i = 0; i < sizeof(kTypes) / sizeof(kTypes[0]); ++i) {
    g_types[i] = -1;
    if (!RequestAbstractUnitType(kTypes[i], &g_types[i])) {
      return Outcome::kFailed;
    }
  }
  if (!RequestAbstractUnitType("Building", &g_building) || !OnDatabaseLoad(&NewDatabase) ||
      !WriteCall(sites::kDecalLandSelected.va + 2, reinterpret_cast<const void*>(&UhcFilledDecalsHook)) ||
      !WriteCall(sites::kDecalWaterSelected.va + 2, reinterpret_cast<const void*>(&UhcFilledDecalsHook))) {
    return Outcome::kFailed;
  }
  const bool follows = FollowMenuSwitch("filledDecals", &OnMenuSwitch, &g_uhcFilledDecals);
  Log(L"filledDecals: the circle of every player's unit always shows, filled when it is selected%ls",
      !follows            ? L""
      : g_uhcFilledDecals ? L"; on in the options menu"
                          : L"; off in the options menu (circles of the selected units only, until it is on)");
  if (!HasFile(std::wstring(kPlainPicture) + kSuffix)) {
    Log(L"filledDecals: warning: %ls%ls%ls.ddt is missing: install the filled pictures", g_art.c_str(), kPlainPicture,
        kSuffix);
  }
  return Outcome::kApplied;
}

}  // namespace uhc
