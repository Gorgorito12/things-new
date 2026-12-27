#include "modechange.h"

#include <cstddef>

#include "generated/sites.h"
#include "log.h"
#include "patch.h"

namespace {

constexpr std::size_t kMaxClips = 4;  // one key adds one

uhc::ModeChangeClip g_clips[kMaxClips] = {};
std::size_t g_clipCount = 0;
uhc::ModeChangeResume g_resume = {};
bool g_installed = false;

}  // namespace

extern "C" {
void UhcModeShowHook();  // hooks/modechange_hooks.asm

// 0: the stock code shows the clip at [action+70h]. 1: it is still showing. 2: it has been shown.
int __stdcall UhcModeChangeStart(char* action) {
  const std::int32_t gone = g_resume.gone == nullptr ? -1 : g_resume.gone(action);
  for (std::size_t i = 0; i < g_clipCount; ++i) {
    g_clips[i](action, gone >= 0);
  }
  return gone < 0 ? 0 : g_resume.resume(action, gone);
}
}

namespace uhc {
namespace {

bool Install() {
  if (g_installed) {
    return true;
  }
  if (!VerifyAll("change of mode", {&sites::kModeChangeShow, &sites::kModeChangeClip}) ||
      !WriteJmp(sites::kModeChangeShow.va, reinterpret_cast<const void*>(&UhcModeShowHook), 10)) {
    return false;
  }
  g_installed = true;
  return true;
}

}  // namespace

bool AddModeChangeClip(ModeChangeClip clip) {
  if (g_clipCount == kMaxClips) {
    Log(L"change of mode: more than %u keys pick its clip", static_cast<unsigned>(kMaxClips));
    return false;
  }
  if (!Install()) {
    return false;
  }
  g_clips[g_clipCount++] = clip;
  return true;
}

bool SetModeChangeResume(const ModeChangeResume& resume) {
  if (g_resume.gone != nullptr || !Install()) {
    return false;
  }
  g_resume = resume;
  return true;
}

}  // namespace uhc
