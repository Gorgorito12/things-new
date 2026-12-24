// avifil32.dll: the AoE3 Mod Launcher's LAN helper. It runs the lanAutoStart steps (features/lanautostart.cpp) in a game
// folder whatever else that folder carries, a mod's own UHC.dll or a mod's own dinput8.dll included.
//
// The exe imports AVIFIL32.dll, which is not one of Windows' KnownDLLs, so Windows takes this file from the exe's folder;
// every export goes on to the system's (lanhelper_forward.cpp). It has no cfg, writes no byte of the game and hooks
// nothing of Direct3D, the two things another DLL checks before it patches, so the two cannot collide. The steps need the
// game's main thread: a thread of this file finds the game's window, puts a window procedure in front of its own, and
// posts it a message ten times a second, on which one step runs.
//
// Without +uhcLanHost or uhcLanJoin on the command line it does nothing at all: no thread, no log. When a cfg of the
// folder turns lanAutoStart on, that DLL makes the entry and this one stands aside, so a game never enters twice.
#include <windows.h>

#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>

#include "features/lanautostart.h"
#include "hostfiles.h"
#include "log.h"
#include "version.h"

#define WIDEN2(text) L##text
#define WIDEN(text) WIDEN2(text)

namespace uhc {
const wchar_t kLogFile[] = L"lan-helper.log";
}  // namespace uhc

namespace {

const auto kImageBase = reinterpret_cast<const BYTE*>(0x00400000);
constexpr DWORD kTimeDateStamp = 0x49EF86AC;  // the stock Steam build; a mod's loader patch keeps it
constexpr std::uint32_t kUiGlobal = 0x00C66244;
constexpr DWORD kStepMs = 100;
constexpr DWORD kLookMs = 250;
constexpr ULONGLONG kWindowTimeoutMs = 600000;  // a first start on a slow disk takes minutes
constexpr ULONGLONG kLostMessageMs = 3000;      // a posted step nobody ran in this long was thrown away: post again

DWORD g_gameThread = 0;
UINT g_stepMessage = 0;
WNDPROC g_gameProc = nullptr;
bool g_unicode = false;
std::atomic<bool> g_running{true};
std::atomic<ULONGLONG> g_posted{0};  // when the step waiting in the game's queue was posted; 0 = none
bool g_verified = false;
bool g_inStep = false;

bool IsAge3y() {
  const BYTE* exe = reinterpret_cast<const BYTE*>(GetModuleHandleW(nullptr));
  if (exe != kImageBase) {
    return false;
  }
  const auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(exe);
  const auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS32*>(exe + dos->e_lfanew);
  return nt->FileHeader.TimeDateStamp == kTimeDateStamp;
}

std::wstring GameFolder() {
  wchar_t path[MAX_PATH];
  const DWORD length = GetModuleFileNameW(nullptr, path, MAX_PATH);
  if (length == 0 || length == MAX_PATH) {
    return {};
  }
  const std::wstring full(path, length);
  return full.substr(0, full.rfind(L'\\') + 1);
}

// True when a line of the cfg starts with lanAutoStart; // starts a comment.
bool TurnsKeyOn(const std::wstring& path) {
  FILE* file = nullptr;
  if (_wfopen_s(&file, path.c_str(), L"r") != 0 || file == nullptr) {
    return false;
  }
  char line[1024];
  bool on = false;
  while (!on && std::fgets(line, sizeof(line), file) != nullptr) {
    if (char* comment = std::strstr(line, "//"); comment != nullptr) {
      *comment = '\0';
    }
    char* rest = nullptr;
    const char* word = strtok_s(line, " \t\r\n", &rest);
    on = word != nullptr && _stricmp(word, "lanAutoStart") == 0;
  }
  std::fclose(file);
  return on;
}

// The cfg of the folder that turns the key on, or empty.
std::wstring CfgWithTheKey(const std::wstring& folder) {
  std::wstring found;
  WIN32_FIND_DATAW entry;
  const HANDLE search = FindFirstFileW((folder + L"Startup\\*.cfg").c_str(), &entry);
  if (search != INVALID_HANDLE_VALUE) {
    do {
      const std::wstring name = std::wstring(L"Startup\\") + entry.cFileName;
      if ((entry.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) == 0 && TurnsKeyOn(folder + name)) {
        found = name;
      }
    } while (found.empty() && FindNextFileW(search, &entry));
    FindClose(search);
  }
  const wchar_t kEngineExt[] = L"engine-ext\\engine-ext.cfg";
  if (found.empty() && TurnsKeyOn(folder + kEngineExt)) {
    found = kEngineExt;
  }
  return found;
}

struct Largest {
  HWND window;
  LONG area;
};

// The game's window: visible, with no owner, of the game's main thread, and the largest of those.
BOOL CALLBACK LookAtWindow(HWND window, LPARAM param) {
  auto* largest = reinterpret_cast<Largest*>(param);
  DWORD process = 0;
  if (GetWindowThreadProcessId(window, &process) != g_gameThread || process != GetCurrentProcessId() ||
      !IsWindowVisible(window) || GetWindow(window, GW_OWNER) != nullptr) {
    return TRUE;
  }
  RECT client{};
  GetClientRect(window, &client);
  const LONG area = (client.right - client.left) * (client.bottom - client.top);
  if (area > largest->area) {
    *largest = {window, area};
  }
  return TRUE;
}

// In front of the game's own window procedure. A step can pump messages (the game shows a dialog), hence g_inStep.
LRESULT CALLBACK StepProc(HWND window, UINT message, WPARAM wparam, LPARAM lparam) {
  if (message != g_stepMessage) {
    return g_unicode ? CallWindowProcW(g_gameProc, window, message, wparam, lparam)
                     : CallWindowProcA(g_gameProc, window, message, wparam, lparam);
  }
  g_posted = 0;
  if (!g_running || g_inStep) {
    return 0;
  }
  g_inStep = true;
  if (!g_verified) {
    g_verified = uhc::LanStepsVerify();
    if (g_verified) {
      uhc::LanStepsAnnounce();
    } else {
      uhc::Log(L"lan helper: this game's code is not the one it knows; nothing done");
      g_running = false;
    }
  }
  if (g_running && !uhc::LanStepsRun()) {
    g_running = false;
  }
  g_inStep = false;
  return 0;
}

bool TakeWindow(HWND window) {
  g_unicode = IsWindowUnicode(window) != FALSE;
  const LONG now = g_unicode ? GetWindowLongW(window, GWL_WNDPROC) : GetWindowLongA(window, GWL_WNDPROC);
  const LONG ours = static_cast<LONG>(reinterpret_cast<LONG_PTR>(&StepProc));
  if (now == 0) {
    return false;
  }
  if (now != ours) {
    g_gameProc = reinterpret_cast<WNDPROC>(static_cast<LONG_PTR>(now));
    const LONG before =
        g_unicode ? SetWindowLongW(window, GWL_WNDPROC, ours) : SetWindowLongA(window, GWL_WNDPROC, ours);
    if (before == 0) {
      uhc::Log(L"lan helper: cannot reach the game's window (error %lu)", GetLastError());
      return false;
    }
    g_gameProc = reinterpret_cast<WNDPROC>(static_cast<LONG_PTR>(before));
  }
  uhc::Log(L"lan helper: running on the game's window");
  return true;
}

DWORD WINAPI HelperThread(LPVOID) {
  uhc::Log(L"avifil32.dll, the AoE3 Mod Launcher's LAN helper, %ls", WIDEN(UHC_VERSION));
  const std::wstring cfg = CfgWithTheKey(GameFolder());
  if (!cfg.empty()) {
    uhc::Log(L"lan helper: %ls turns lanAutoStart on; the entry is left to that DLL", cfg.c_str());
    return 0;
  }
  g_stepMessage = RegisterWindowMessageW(L"AoE3ModLauncher.LanHelper.Step");
  if (g_stepMessage == 0) {
    uhc::Log(L"lan helper: cannot register its window message (error %lu)", GetLastError());
    return 0;
  }
  const ULONGLONG start = GetTickCount64();
  HWND window = nullptr;
  while (g_running) {
    const ULONGLONG now = GetTickCount64();
    // The game makes its window again when it changes resolution.
    if (window == nullptr || !IsWindow(window)) {
      window = nullptr;
      g_posted = 0;
      if (*reinterpret_cast<void* const*>(kUiGlobal) != nullptr) {
        Largest largest{};
        EnumWindows(&LookAtWindow, reinterpret_cast<LPARAM>(&largest));
        window = largest.window;
      }
      if (window == nullptr) {
        if (now - start > kWindowTimeoutMs) {
          uhc::Log(L"lan helper: the game's window did not appear in %llu s; stopped", kWindowTimeoutMs / 1000);
          return 0;
        }
        Sleep(kLookMs);
        continue;
      }
      if (!TakeWindow(window)) {
        return 0;
      }
    }
    // One step in the queue at a time: while the game loads it reads no messages, and they would pile up.
    const ULONGLONG posted = g_posted;
    if (posted == 0 || now - posted > kLostMessageMs) {
      g_posted = now;
      PostMessageW(window, g_stepMessage, 0, 0);
    }
    Sleep(kStepMs);
  }
  uhc::Log(L"lan helper: done");
  return 0;
}

}  // namespace

BOOL APIENTRY DllMain(HMODULE module, DWORD reason, LPVOID) {
  if (reason == DLL_PROCESS_ATTACH) {
    DisableThreadLibraryCalls(module);
    // The exe imports this file, so its main thread is the one that loads it.
    if (IsAge3y() && uhc::LanStepsFromCommandLine()) {
      g_gameThread = GetCurrentThreadId();
      if (HANDLE thread = CreateThread(nullptr, 0, &HelperThread, nullptr, 0, nullptr); thread != nullptr) {
        CloseHandle(thread);
      }
    }
  }
  return TRUE;
}
