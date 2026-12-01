// showButtonHotkeys: the hotkey of each train and build button, in its top-left corner.
//
// The key is the one the button's tooltip shows: the game caches one key text per proto (FUN_007EF89E, filled by
// FUN_008F8F5E from the applied keymap, so the mod's DefaultKeyMapY.xml and the player's remaps, and reset when the
// keymap is applied again) and the train and build rollovers read it with 0x7F0224. The tooltip lookup searches a
// fixed list of contexts; the context "game" joins that list here (hotkeys.cpp, AddTooltipKeyContext), so
// a Settler key bound only there is found too, in the tooltip as on the button.
//
// Which buttons: the command panel FUN_0046188E (normal and minimised UI), the native panel FUN_009ACAF4 and the
// trade route panel FUN_009B687E each set a button's click command and then its shift-click; between the two (EDI
// the button, hooks/buttonhotkeys_hooks.asm) the click is read: trainInSelectedByID(<proto>, 1) or
// uiBuildMode(<proto>) gets that proto's key, anything else none.
//
// The drawing: a button gadget (type "button", vtable 0xB90A30) draws through its slot +10h, the gadget draw
// 0x443036 (its picture, then its text drawable [g+140h], then its children). The slot points here: the stock
// draw, then, for a button with a key, a text drawable of our own (one per button, made by the UI manager as the
// button makes its text) at the button's top-left corner [g+30h], [g+34h]. UI only.
#include <windows.h>

#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cwchar>
#include <cwctype>
#include <string>
#include <unordered_map>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"

namespace {

constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game: +140h database
constexpr std::uint32_t kUiGlobal = 0x00C66244;    // [ui+44h] the gadget manager
constexpr std::uint32_t kFontGlobal = 0x00C66044;  // [x]+8DECh the font manager
constexpr std::uint32_t kStockDraw = 0x00443036;

using DrawFn = void(__fastcall*)(char* gadget, void* unusedEdx);
using KeyTextFn = void**(__fastcall*)(char* database, void* unusedEdx, std::int32_t protoId);
using StringNewFn = void*(__fastcall*)(void* text, void* unusedEdx, const wchar_t* wide);
using StringFreeFn = void(__fastcall*)(void* text);
using SetTextFn = void(__fastcall*)(void* drawable, void* unusedEdx, void* text);
using SetColourFn = void(__fastcall*)(void* drawable, void* unusedEdx, const float* rgb);
using FontFn = void*(__fastcall*)(void* fonts, void* unusedEdx, void* name, std::int32_t size);
// Virtual calls (thiscall through the vtable), as fastcall with an unused EDX.
using MakeFn = void*(__fastcall*)(void* manager, void* unusedEdx, std::int32_t kind);
using ReleaseFn = void(__fastcall*)(void* manager, void* unusedEdx, void* drawable);
using FlagFn = void(__fastcall*)(void* drawable, void* unusedEdx, std::int32_t flag);
using SizeFn = void(__fastcall*)(void* drawable, void* unusedEdx, const std::int32_t* size);
using PlaceFn = void(__fastcall*)(void* drawable, void* unusedEdx, const std::int32_t* point, std::int32_t layer,
                                  std::int32_t zero);

const auto kDraw = reinterpret_cast<DrawFn>(kStockDraw);
const auto kKeyText = reinterpret_cast<KeyTextFn>(0x007F0224);
const auto kStringNew = reinterpret_cast<StringNewFn>(0x00401A12);
const auto kStringFree = reinterpret_cast<StringFreeFn>(0x004010CA);
const auto kSetText = reinterpret_cast<SetTextFn>(0x00593DA0);
const auto kSetColour = reinterpret_cast<SetColourFn>(0x005BF372);
const auto kFont = reinterpret_cast<FontFn>(0x0058EBA5);

template <typename T>
T Field(const void* base, std::uint32_t offset) {
  return *reinterpret_cast<const T*>(static_cast<const char*>(base) + offset);
}

template <typename Fn>
Fn Virtual(const void* object, std::uint32_t slot) {
  return reinterpret_cast<Fn>(Field<void*>(Field<const void*>(object, 0), slot));
}

struct Button {
  std::int32_t handle = 0;    // [gadget+0Ch] when the key was set: a new gadget at the same address differs
  std::wstring key;           // the text to show; empty: none
  void* drawable = nullptr;   // ours, made on the first draw
  std::wstring shown;         // the text the drawable holds
};

std::unordered_map<const char*, Button> g_buttons;  // by gadget; the game's main thread only
bool g_log = false;
bool g_loggedDraw = false;
bool g_loggedKey = false;
std::wstring g_fontName = L"Arial Outlined";
std::int32_t g_fontSize = 12;
void* g_font = nullptr;  // the font the drawables use (null: the drawable's own)
bool g_fontLooked = false;

void* Manager() {
  const char* ui = *reinterpret_cast<const char* const*>(kUiGlobal);
  return ui == nullptr ? nullptr : Field<void*>(ui, 0x44);
}

// "shift-control-a" -> "S-C-A"; "q" -> "Q"; "f1" -> "F1"; "-" -> "-".
std::wstring Format(const wchar_t* event) {
  std::wstring text = event;
  std::wstring prefix;
  for (;;) {
    std::size_t dash = text.find(L'-');
    if (dash == std::wstring::npos || dash == 0 || dash + 1 >= text.size()) {
      break;
    }
    const std::wstring head = text.substr(0, dash);
    if (_wcsicmp(head.c_str(), L"shift") == 0) {
      prefix += L"S-";
    } else if (_wcsicmp(head.c_str(), L"control") == 0 || _wcsicmp(head.c_str(), L"ctrl") == 0) {
      prefix += L"C-";
    } else if (_wcsicmp(head.c_str(), L"alt") == 0) {
      prefix += L"A-";
    } else {
      break;
    }
    text = text.substr(dash + 1);
  }
  if (text.size() > 3) {
    text.resize(3);  // a named key (space, numpad1): its first three letters
  }
  for (wchar_t& c : text) {
    c = static_cast<wchar_t>(std::towupper(c));
  }
  return prefix + text;
}

// The proto of a train or build command, or -1.
std::int32_t ProtoOf(const char* click) {
  static const char* const kCommands[] = {"trainInSelectedByID(", "uiBuildMode("};
  for (const char* command : kCommands) {
    const std::size_t length = std::strlen(command);
    if (std::strncmp(click, command, length) == 0) {
      char* end = nullptr;
      const long value = std::strtol(click + length, &end, 10);
      return end != click + length ? static_cast<std::int32_t>(value) : -1;
    }
  }
  return -1;
}

std::wstring KeyOf(std::int32_t proto) {
  char* game = *reinterpret_cast<char**>(kGameGlobal);
  char* database = game == nullptr ? nullptr : Field<char*>(game, 0x140);
  if (database == nullptr || proto < 0) {
    return {};
  }
  void** text = kKeyText(database, nullptr, proto);
  const wchar_t* event = text == nullptr ? nullptr : static_cast<const wchar_t*>(*text);
  return event == nullptr || *event == L'\0' ? std::wstring() : Format(event);
}

void Release(Button& button) {
  void* manager = Manager();
  if (button.drawable != nullptr && manager != nullptr) {
    Virtual<ReleaseFn>(manager, 0x18)(manager, nullptr, button.drawable);
  }
  button.drawable = nullptr;
  button.shown.clear();
}

void* Font() {
  if (!g_fontLooked) {
    g_fontLooked = true;
    const char* fonts = *reinterpret_cast<const char* const*>(kFontGlobal);
    if (fonts != nullptr) {
      void* name = nullptr;
      kStringNew(&name, nullptr, g_fontName.c_str());
      g_font = kFont(const_cast<char*>(fonts) + 0x8DEC, nullptr, &name, g_fontSize);
      kStringFree(&name);
    }
    uhc::Log(L"showButtonHotkeys: font %ls %d: %ls", g_fontName.c_str(), g_fontSize,
             g_font != nullptr ? L"found" : L"not found, the drawable's own font");
  }
  return g_font;
}

void Show(char* gadget, Button& button) {
  void* manager = Manager();
  if (manager == nullptr) {
    return;
  }
  if (button.drawable == nullptr) {
    button.drawable = Virtual<MakeFn>(manager, 0x14)(manager, nullptr, 1);
    if (button.drawable == nullptr) {
      return;
    }
    void* font = Font();
    if (font != nullptr) {
      *reinterpret_cast<void**>(static_cast<char*>(button.drawable) + 0x6C) = font;
    }
    static const float kWhite[3] = {1.0f, 1.0f, 1.0f};
    kSetColour(button.drawable, nullptr, kWhite);
    for (const std::int32_t flag : {0x06, 0x07, 0x0C, 0x0D, 0x23, 0x24}) {
      Virtual<FlagFn>(button.drawable, 0x2C)(button.drawable, nullptr, flag);  // no centring, no wrap
    }
  }
  const std::int32_t x0 = Field<std::int32_t>(gadget, 0x30);
  const std::int32_t y0 = Field<std::int32_t>(gadget, 0x34);
  const std::int32_t width = Field<std::int32_t>(gadget, 0x40) - x0;
  const std::int32_t height = Field<std::int32_t>(gadget, 0x44) - y0;
  // The drawable centres its text in its size, so the size is the text's own box: on a 58 x 43 px button
  // (1920 x 1080) about 10 px per character and 16 px high, placed 3 px from the left and 1 px from the top so that
  // the letter sits where the approved mock-up has it (5 and 3 px in).
  const std::int32_t boxWidth = (height * 10 * static_cast<std::int32_t>(button.key.size()) + height * 4 + 21) / 43;
  const std::int32_t boxHeight = (height * 16 + 21) / 43;
  if (button.shown != button.key) {
    void* text = nullptr;
    kStringNew(&text, nullptr, button.key.c_str());
    kSetText(button.drawable, nullptr, &text);
    kStringFree(&text);
    button.shown = button.key;
    const std::int32_t size[3] = {boxWidth, boxHeight, 0};
    Virtual<SizeFn>(button.drawable, 0x10)(button.drawable, nullptr, size);
  }
  const std::int32_t point[3] = {x0 + (width * 3 + 29) / 58, y0 + (height + 21) / 43, 0};
  Virtual<PlaceFn>(button.drawable, 0x18)(button.drawable, nullptr, point, Field<std::int32_t>(gadget, 0x110), 0);
}

}  // namespace

extern "C" void __stdcall UhcHotkeyButton(const char* gadget, const char* click) {
  if (gadget == nullptr || click == nullptr) {
    return;
  }
  const std::int32_t proto = ProtoOf(click);
  std::wstring key = proto >= 0 ? KeyOf(proto) : std::wstring();
  auto found = g_buttons.find(gadget);
  if (key.empty()) {
    if (g_log && proto >= 0 && (found == g_buttons.end() || !found->second.key.empty())) {
      uhc::Log(L"showButtonHotkeys: button %d, %hs: no key", Field<std::int32_t>(gadget, 0x0C), click);
    }
    if (found != g_buttons.end()) {
      found->second.key.clear();
    }
    return;
  }
  Button& button = found != g_buttons.end() ? found->second : g_buttons[gadget];
  const std::int32_t handle = Field<std::int32_t>(gadget, 0x0C);
  if (button.handle != handle) {
    button.handle = handle;
    button.drawable = nullptr;  // a gadget of a rebuilt panel: the old drawable went with the old UI
    button.shown.clear();
  }
  if (g_log && button.key != key) {
    uhc::Log(L"showButtonHotkeys: button %d, %hs: %ls", handle, click, key.c_str());
  }
  if (!g_loggedKey) {
    g_loggedKey = true;
    uhc::Log(L"showButtonHotkeys: first key: %hs -> %ls", click, key.c_str());
  }
  button.key = std::move(key);
}

// The button vtable's slot +10h: thiscall(gadget), no arguments.
extern "C" void __fastcall UhcHotkeyDraw(char* gadget, void* unusedEdx) {
  kDraw(gadget, unusedEdx);
  if (g_buttons.empty() || (Field<std::uint8_t>(gadget, 0xA4) & 2) == 0) {
    return;
  }
  const auto found = g_buttons.find(gadget);
  if (found == g_buttons.end() || found->second.key.empty() ||
      found->second.handle != Field<std::int32_t>(gadget, 0x0C)) {
    return;
  }
  if (!g_loggedDraw) {
    g_loggedDraw = true;
    uhc::Log(L"hook reached: showButtonHotkeys draw (vtable 0xB90A30 +10h)");
  }
  Show(gadget, found->second);
}

extern "C" void UhcHotkeyCmdHook();
extern "C" void UhcHotkeyNativeHook();
extern "C" void UhcHotkeyRouteHook();

namespace uhc {

Outcome ApplyShowButtonHotkeys(const Config& config) {
  const Config::Args* args = config.First("showButtonHotkeys");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      g_log = true;
    } else if (arg != "1") {
      Log(L"showButtonHotkeys: unexpected argument %hs (expected: [log]); feature not applied", arg.c_str());
      return Outcome::kFailed;
    }
  }
  if (!VerifyAll("showButtonHotkeys",
                 {&sites::kHotkeyCmdButton, &sites::kHotkeyNativeButton, &sites::kHotkeyRouteButton,
                  &sites::kHotkeyButtonDrawSlot, &sites::kHotkeyGadgetDraw, &sites::kHotkeyKeyText,
                  &sites::kBStringFromWide, &sites::kBStringFree})) {
    return Outcome::kFailed;
  }
  if (!AddTooltipKeyContext("showButtonHotkeys", L"game")) {
    return Outcome::kFailed;
  }
  if (!WriteDword(sites::kHotkeyButtonDrawSlot.va,
                  static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(&UhcHotkeyDraw))) ||
      !WriteJmp(sites::kHotkeyCmdButton.va + 0x0F, reinterpret_cast<const void*>(&UhcHotkeyCmdHook), 7) ||
      !WriteJmp(sites::kHotkeyNativeButton.va + 0x0F, reinterpret_cast<const void*>(&UhcHotkeyNativeHook), 7) ||
      !WriteJmp(sites::kHotkeyRouteButton.va + 0x0F, reinterpret_cast<const void*>(&UhcHotkeyRouteHook), 7)) {
    return Outcome::kFailed;
  }
  Log(L"showButtonHotkeys: train and build buttons show their hotkey in the top-left corner%ls",
      g_log ? L", every key logged" : L"");
  return Outcome::kApplied;
}

}  // namespace uhc
