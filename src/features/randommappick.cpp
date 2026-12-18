// randomMapPick [recent]: a map set (Normal Maps, Land Maps, ...) does not give a map again before <recent> others.
//
// At the start of a match FUN_00833AC4(stream, set, out name, mask) takes a map from the set: it counts the maps whose
// flags, [0xDCB4AC][i], have a bit of the mask (the map allows this number of players), draws 0..count-1 from stream 2
// of the generator 0xC66588 (0x833BA6, 0x4228DF) and walks the set to that map. In a single player game the stream
// still has the clock's milliseconds the game started with, moved by one draw per AI with a random personality, so the
// draw is even; but nothing remembers the maps already played, and a set of 72 repeats one within 10 games half of
// the time.
//
// The key replaces that one draw. It leaves out the last <recent> maps taken (by name, at most half of the maps that
// fit), counts a map the set lists twice once, and draws among the rest with the same stock function and stream. The
// names are kept in kRecentMapsFile, so the next start of the game knows them. In a multiplayer game every player makes
// this draw by itself from the shared seed, so there the stock draw stays: another map on one PC would split the game.
#include <windows.h>

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cwchar>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../hostfiles.h"
#include "../log.h"
#include "../patch.h"
#include "../startup.h"

namespace uhc {
namespace {

using DrawFn = int(__thiscall*)(void* rng, int stream, int low, int high);
using SessionFn = void*(__cdecl*)();
using IsMultiplayerFn = bool(__thiscall*)(void* session);
const auto kDraw = reinterpret_cast<DrawFn>(0x004228DF);
const auto kSession = reinterpret_cast<SessionFn>(0x00404E8B);

constexpr int kMaxRecent = 50;

// The set's list of names, as FUN_00833AC4 walks it.
struct MapNames {
  int unknown;
  const wchar_t* const* names;
  int count;
};

int g_recent = 5;
std::vector<std::wstring> g_taken;  // the maps taken, oldest first

std::wstring RecentPath() { return ExeFolder() + kRecentMapsFile; }

void LoadTaken() {
  std::FILE* file = nullptr;
  if (_wfopen_s(&file, RecentPath().c_str(), L"r, ccs=UTF-8") != 0 || file == nullptr) {
    return;
  }
  wchar_t line[260];
  while (std::fgetws(line, 260, file) != nullptr) {
    std::wstring name = line;
    while (!name.empty() && (name.back() == L'\n' || name.back() == L'\r')) {
      name.pop_back();
    }
    if (!name.empty()) {
      g_taken.push_back(name);
    }
  }
  std::fclose(file);
}

void SaveTaken() {
  std::FILE* file = nullptr;
  if (_wfopen_s(&file, RecentPath().c_str(), L"w, ccs=UTF-8") != 0 || file == nullptr) {
    Log(L"randomMapPick: cannot write %ls", RecentPath().c_str());
    return;
  }
  for (const std::wstring& name : g_taken) {
    std::fputws((name + L"\n").c_str(), file);
  }
  std::fclose(file);
}

bool SameName(const std::wstring& a, const std::wstring& b) { return _wcsicmp(a.c_str(), b.c_str()) == 0; }

bool IsMultiplayer() {
  void* const session = kSession();
  return (*reinterpret_cast<IsMultiplayerFn**>(session))[0x6C / 4](session);
}

struct Choice {
  std::wstring name;
  int place;  // its place among the maps that fit, which is what the stock draw answers
};

}  // namespace

extern "C" {

// In place of draw(stream, 0, high): the place, among the maps of `set` whose flags have a bit of `mask`.
int __stdcall UhcRandomMapPick(void* rng, int stream, const MapNames* set, std::uint32_t mask, int high) {
  if (IsMultiplayer()) {
    Log(L"randomMapPick: a multiplayer game, the stock draw stays");
    return kDraw(rng, stream, 0, high);
  }
  const auto* const flags = *reinterpret_cast<const std::uint32_t* const*>(0x00DCB4AC);
  std::vector<Choice> maps;
  int place = 0;
  for (int i = 0; i < set->count; ++i) {
    if ((flags[i] & mask) == 0) {
      continue;
    }
    const std::wstring name = set->names[i] != nullptr ? set->names[i] : L"";
    if (std::none_of(maps.begin(), maps.end(), [&](const Choice& c) { return SameName(c.name, name); })) {
      maps.push_back({name, place});
    }
    ++place;
  }
  if (maps.empty()) {
    return kDraw(rng, stream, 0, high);
  }
  const int total = static_cast<int>(maps.size());
  const int most = (std::min)(g_recent, total / 2);
  int left = 0;
  for (auto it = g_taken.rbegin(); it != g_taken.rend() && left < most; ++it) {
    const auto found = std::find_if(maps.begin(), maps.end(), [&](const Choice& c) { return SameName(c.name, *it); });
    if (found != maps.end()) {
      maps.erase(found);
      ++left;
    }
  }
  const Choice& choice = maps[kDraw(rng, stream, 0, static_cast<int>(maps.size()) - 1)];
  Log(L"randomMapPick: %ls, from %d maps that fit, %d recent ones left out", choice.name.c_str(), total, left);
  g_taken.erase(std::remove_if(g_taken.begin(), g_taken.end(),
                               [&](const std::wstring& name) { return SameName(name, choice.name); }),
                g_taken.end());
  g_taken.push_back(choice.name);
  if (g_taken.size() > kMaxRecent) {
    g_taken.erase(g_taken.begin(), g_taken.end() - kMaxRecent);
  }
  SaveTaken();
  return choice.place;
}

void UhcRandomMapPickHook();

}  // extern "C"

Outcome ApplyRandomMapPick(const Config& config) {
  const auto* args = config.First("randomMapPick");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  if (!args->empty()) {
    char* end = nullptr;
    const long recent = std::strtol((*args)[0].c_str(), &end, 10);
    if (args->size() != 1 || *end != '\0' || recent < 0 || recent > kMaxRecent) {
      Log(L"randomMapPick: the number of recent maps to leave out must be 0 to %d", kMaxRecent);
      return Outcome::kFailed;
    }
    g_recent = static_cast<int>(recent);
  }
  if (!VerifyAll("randomMapPick", {&sites::kRandomMapPick, &sites::kRandomMapWalk, &sites::kRandomMapDraw,
                                   &sites::kRandomMapSession, &sites::kRandomMapIsMultiplayer})) {
    return Outcome::kFailed;
  }
  LoadTaken();
  if (!WriteCall(0x00833BA6, reinterpret_cast<const void*>(&UhcRandomMapPickHook))) {
    return Outcome::kFailed;
  }
  Log(L"randomMapPick: the last %d maps taken are left out, %d known", g_recent, static_cast<int>(g_taken.size()));
  return Outcome::kApplied;
}

}  // namespace uhc
