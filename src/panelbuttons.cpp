#include "panelbuttons.h"

#include <cstddef>

#include "generated/sites.h"
#include "log.h"
#include "patch.h"

extern "C" void UhcPanelButtonHook();

namespace {

constexpr std::size_t kMaxFilters = 8;
uhc::PanelButtonFilter g_filters[kMaxFilters] = {};
std::size_t g_count = 0;
uhc::PanelButtonLayout g_layout = nullptr;
bool g_installed = false;

bool Install() {
  if (!g_installed) {
    g_installed = uhc::VerifyAll("command panel buttons", {&uhc::sites::kNpButton}) &&
                  uhc::WriteJmp(uhc::sites::kNpButton.va, reinterpret_cast<const void*>(&UhcPanelButtonHook), 7);
  }
  return g_installed;
}

}  // namespace

// False: the button is left out.
extern "C" bool __stdcall UhcPanelButton(char* frame) {
  const uhc::PanelButton button{frame};
  for (std::size_t i = 0; i < g_count; ++i) {
    g_filters[i](button);
  }
  return g_layout == nullptr || g_layout(button);
}

namespace uhc {

bool AddPanelButtonFilter(PanelButtonFilter filter) {
  if (g_count == kMaxFilters) {
    Log(L"command panel buttons: no room for another filter");
    return false;
  }
  if (!Install()) {
    return false;
  }
  g_filters[g_count++] = filter;
  return true;
}

bool SetPanelButtonLayout(PanelButtonLayout layout) {
  if (g_layout != nullptr) {
    Log(L"command panel buttons: the layout already has an owner");
    return false;
  }
  if (!Install()) {
    return false;
  }
  g_layout = layout;
  return true;
}

}  // namespace uhc
