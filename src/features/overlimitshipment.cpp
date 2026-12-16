// ifTechObtainableOverLimit: a card's FreeHomeCityUnitIfTechObtainable units arrive even over their build limit.
//
//   ifTechObtainableOverLimit [GateTech ...] [log]
//
// Stock (Legacy) delivers a FreeHomeCityUnitIfTechObtainable effect (player Data subtype 61h, case 0x8D8DF5) only
// when the whole batch fits: the build limit of the proto (0x4C7B5F) against the KB count of the proto (0x4C846D)
// plus the amount. When it does not fit, a card with the tech flag 38h (YPIgnorePopCostBuildLimitFreeHCUnit-
// IfTechObtainable) returns at 0x8D8F51 with nothing delivered, and a card without it fails (0x8D878F). The card
// check 0x94D54B leaves such effects out of the limit for a flagged card, so the card is sent and the units are lost.
// The other edition delivers them (its DEForceLegacyIgnoreBehavior flag keeps the old way).
//
// The key replaces that return: when the effect's gate tech (the effect's tech='...') is one of the names given, or
// any gate when none is given, it jumps to the delivery 0x8D8F5B, the path of a batch that fits, and every unit
// arrives at the drop point. The gate is [esp+30h] at the case's start, but 0x8D8F12 stores the amount there (fistp)
// before the return, so a second hook at 0x8D8E02, where the case reads it, keeps it in g_overLimitGate. A card
// without the flag keeps failing as stock. Training stays blocked until the count is back under the limit, as after
// any delivery over it. The hooks are in hooks/overlimit_hooks.asm.
#include <cstdint>
#include <cstdlib>
#include <string>
#include <vector>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"

extern "C" {
void UhcOverLimitHook();
void UhcOverLimitGateHook();
std::int32_t g_overLimitGate = -1;  // written by UhcOverLimitGateHook
}

namespace {

using TechByNameFn = std::int32_t(__thiscall*)(const char* database, const char* name);
const auto kTechByName = reinterpret_cast<TechByNameFn>(0x00600BE1);
constexpr std::uint32_t kGameGlobal = 0x00C66234;  // game; +140h database
constexpr int kMaxLogLines = 200;

struct Gate {
  std::string name;
  std::int32_t id = -1;
};

std::vector<Gate> g_gates;  // empty: every gate
const char* g_database = nullptr;
bool g_log = false;
int g_logLines = 0;

const char* Database() {
  const char* game = *reinterpret_cast<const char* const*>(kGameGlobal);
  return game == nullptr ? nullptr : *reinterpret_cast<const char* const*>(game + 0x140);
}

// The names become IDs once per database (a new game may load another one).
void Resolve(const char* database) {
  if (database == g_database) {
    return;
  }
  g_database = database;
  for (Gate& gate : g_gates) {
    gate.id = database == nullptr ? -1 : kTechByName(database, gate.name.c_str());
    if (gate.id < 0) {
      uhc::Log(L"ifTechObtainableOverLimit: no tech named %hs; that gate keeps the stock behaviour", gate.name.c_str());
    } else if (g_log) {
      uhc::Log(L"ifTechObtainableOverLimit: gate %hs is tech %d", gate.name.c_str(), gate.id);
    }
  }
}

}  // namespace

// From the hook, on a flagged card whose batch does not fit. True: deliver it.
extern "C" bool __stdcall UhcOverLimitDeliver(std::int32_t card, std::int32_t proto) {
  const std::int32_t gate = g_overLimitGate;
  bool deliver = g_gates.empty();
  if (!deliver) {
    Resolve(Database());
    for (const Gate& g : g_gates) {
      if (g.id >= 0 && g.id == gate) {
        deliver = true;
        break;
      }
    }
  }
  if (g_log && g_logLines < kMaxLogLines) {
    ++g_logLines;
    uhc::Log(L"ifTechObtainableOverLimit: card %d, gate %d, proto %d over its limit: %hs", card, gate, proto,
             deliver ? "delivered" : "not delivered (stock)");
  }
  return deliver;
}

namespace uhc {

Outcome ApplyIfTechObtainableOverLimit(const Config& config) {
  const Config::Args* args = config.First("ifTechObtainableOverLimit");
  if (args == nullptr) {
    return Outcome::kNotConfigured;
  }
  for (const std::string& arg : *args) {
    if (_stricmp(arg.c_str(), "log") == 0) {
      g_log = true;
    } else {
      g_gates.push_back(Gate{arg});
    }
  }
  if (!VerifyAll("ifTechObtainableOverLimit", {&sites::kOverLimitReturn, &sites::kOverLimitGate, &sites::kTechByName}) ||
      !WriteJmp(sites::kOverLimitGate.va + 0x0D, reinterpret_cast<const void*>(&UhcOverLimitGateHook), 7) ||
      !WriteJmp(sites::kOverLimitReturn.va + 0x11, reinterpret_cast<const void*>(&UhcOverLimitHook), 10)) {
    return Outcome::kFailed;
  }
  if (g_gates.empty()) {
    Log(L"ifTechObtainableOverLimit: flagged cards deliver FreeHomeCityUnitIfTechObtainable units over the limit, any gate");
  } else {
    Log(L"ifTechObtainableOverLimit: flagged cards deliver FreeHomeCityUnitIfTechObtainable units over the limit, %u gate(s)",
        static_cast<unsigned>(g_gates.size()));
  }
  return Outcome::kApplied;
}

}  // namespace uhc
