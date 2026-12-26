#include "researchend.h"

#include <cstddef>

#include "generated/sites.h"
#include "log.h"
#include "patch.h"

namespace {

constexpr std::uint32_t kActivateCall = 0x009E637B;
constexpr std::size_t kMaxObservers = 4;

using ActivateFn = bool(__thiscall*)(char* entry, char* player, char* unit, std::int32_t, std::uint8_t* ok,
                                     std::int32_t flags);
const auto kActivate = reinterpret_cast<ActivateFn>(0x0094CF27);

uhc::ResearchEndObserver g_observers[kMaxObservers] = {};
std::size_t g_count = 0;
bool g_installed = false;

bool __fastcall ActivateInBuilding(char* entry, void*, char* player, char* unit, std::int32_t a3, std::uint8_t* ok,
                                   std::int32_t flags) {
  static bool reached = false;
  if (!reached) {
    reached = true;
    uhc::Log(L"hook reached: research end (0x9E637B)");
  }
  const char* definition = entry == nullptr ? nullptr : *reinterpret_cast<const char* const*>(entry);
  const std::int32_t tech = definition == nullptr ? -1 : *reinterpret_cast<const std::int32_t*>(definition);
  const bool result = kActivate(entry, player, unit, a3, ok, flags);
  if (unit != nullptr) {
    for (std::size_t i = 0; i < g_count; ++i) {
      g_observers[i](tech, unit, result);
    }
  }
  return result;
}

}  // namespace

namespace uhc {

bool AddResearchEndObserver(ResearchEndObserver observer) {
  if (g_count == kMaxObservers) {
    Log(L"research end: more than %u observers", static_cast<unsigned>(kMaxObservers));
    return false;
  }
  if (!g_installed) {
    if (!VerifyAll("research end", {&sites::kTimedTechActivateCall}) ||
        !WriteCall(kActivateCall, reinterpret_cast<const void*>(&ActivateInBuilding))) {
      return false;
    }
    g_installed = true;
  }
  g_observers[g_count++] = observer;
  return true;
}

}  // namespace uhc
