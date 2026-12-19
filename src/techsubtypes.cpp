#include "techsubtypes.h"

#include <cstddef>
#include <cstring>

#include "generated/sites.h"
#include "log.h"
#include "patch.h"

extern "C" {
void UhcTechSubtypeAttrHook();     // hooks/techsubtype_hooks.asm
void UhcTechSubtypeLookupHook();
void UhcTechSubtypeLookupStock();
void UhcTechSubtypeApplyHook();
void UhcTechSubtypeUnapplyHook();
void UhcTechPlayerSubtypeHook();
void UhcTechTechApplyHook();
void UhcTechTechUnapplyHook();
void UhcTechTechLoadPassHook();
char* g_uhcSubtypeEffect = nullptr;       // the effect whose subtype is being read, and its XML node
const char* g_uhcSubtypeNode = nullptr;
std::uint32_t g_uhcTechLoadPass = 0;      // 1 while the post-load replay pass is running a kind 4 effect
}

namespace {

// The keys register 33 names today (nurseryFactor's five made it more than 32); the IDs are kFirstId + index and
// the hooks check only the lower bound, so the room is the table's size alone.
constexpr std::size_t kMaxSubtypes = 64;
constexpr std::int32_t kFirstId = 0x100;  // above every stock subtype; the stock switches stop at 63h
constexpr std::uint32_t kNameLookupHead = 0x0061FF5D;  // the lookup
constexpr std::uint32_t kAttributeCall = 0x006206B2;   // setData's read of the attribute subtype
constexpr std::uint32_t kOtherCaller = 0x00621C2E;     // the lookup's other caller, which tests for one stock ID
constexpr std::uint32_t kApplySwitch = 0x008F978D;     // cmp eax,63h / ja (9 B)
constexpr std::uint32_t kUnapplySwitch = 0x008FB051;   // cmp eax,5Eh / ja (9 B)
constexpr std::uint32_t kPlayerSwitch = 0x008D843E;    // ja 8D878Fh (6 B), in the player Data apply
constexpr std::uint32_t kTechApplyDefault = 0x0094BC7A;    // xor al,al / pop esi / ret 14h (6 B), the tech node's
constexpr std::uint32_t kTechUnapplyDefault = 0x0094BD53;  // Data switches' defaults
constexpr std::uint32_t kTechLoadSkip = 0x007F7FE0;        // cmp byte [esp+2Ch],1 / je 7F8114h (11 B), the dispatcher
constexpr std::uint32_t kTechDataApplySlot = 0x007F87AF;   // the Data effect's slot +34h (tech level apply)
constexpr std::size_t kVtableTechApply = 0x34;
constexpr std::size_t kEffectSubtype = 0x0C;
constexpr std::uint32_t kGameGlobal = 0x00C66234;          // game; +140h the database
constexpr std::size_t kEffectAction = 0x10;            // BDataEffect: the action's ID, -1 for allactions
constexpr std::size_t kEffectFlags = 9;                // bit 40h: allactions="1", read before the subtype
constexpr std::uint8_t kEffectAfterLoad = 0x20;         // in those flags
constexpr std::size_t kProtoActions = 0x44;            // the action set
constexpr std::size_t kActionList = 0x1C;              // in the set: the array of actions, and its count at +20h
constexpr std::size_t kActionId = 4;                   // in an action
constexpr std::size_t kTypeNames = 0x190;              // in the database: the unit type name table
constexpr std::size_t kFirstAbstract = 0x19B0;         // in the database: the first abstract type's ID

using NameLookupFn = std::int32_t(__thiscall*)(void* db, const char* name);
const auto kNameLookup = reinterpret_cast<NameLookupFn>(&UhcTechSubtypeLookupStock);
using XmlAttributeFn = bool(__thiscall*)(const void* node, const char* name, const void** out);
const auto kXmlAttribute = reinterpret_cast<XmlAttributeFn>(0x00598F37);
using ActionIdByNameFn = std::int32_t(__thiscall*)(void* db, const void* attribute);
const auto kActionIdByName = reinterpret_cast<ActionIdByNameFn>(0x005E0C64);
using ActionByIdFn = char*(__thiscall*)(const void* set, std::int32_t id);
const auto kActionById = reinterpret_cast<ActionByIdFn>(0x0048D22E);
using XmlTextFn = const char*(__thiscall*)(const void* text);
const auto kXmlText = reinterpret_cast<XmlTextFn>(0x00402733);
using NameBucketFn = std::int32_t(__thiscall*)(const void* table, const char* name);
const auto kNameBucket = reinterpret_cast<NameBucketFn>(0x0058E685);
using NameFindFn = bool(__thiscall*)(const void* table, const char* name, std::int32_t bucket, std::int32_t* id);
const auto kNameFind = reinterpret_cast<NameFindFn>(0x0040295B);

struct Subtype {
  const char* name;
  uhc::TechSubtypeHandler handler;              // on a proto
  uhc::TechActionSubtypeHandler actionHandler;  // or on its actions
  uhc::TechTypeSubtypeHandler typeHandler;      // or with a unit type
  uhc::TechPlayerSubtypeParse playerParse;      // or on a player
  uhc::TechPlayerSubtypeHandler playerHandler;
  uhc::TechProtoSubtypeParse protoParse;        // or on a proto, with the key's own parse
  uhc::TechProtoSubtypeHandler protoHandler;
  uhc::TechTechSubtypeHandler techHandler;      // or on a tech
  uhc::TechTechSubtypeParse techParse;          // optional parse callback for a tech subtype
  uhc::TechTechSubtypeExHandler techExHandler;  // or on a tech, with field and loadPass
  const char* stockAlias;                       // with techHandler: a stock subtype it also takes on a Tech target
  std::int32_t stockAliasId;                    // its ID, -2 until looked up
};

Subtype g_subtypes[kMaxSubtypes] = {};
std::size_t g_count = 0;
bool g_installed = false;
bool g_playerInstalled = false;
bool g_techInstalled = false;
uhc::UnknownTechSubtype g_unknown = nullptr;

// What stock does in setData for TrackRating: only the subtypes it knows read the attribute.
bool ReadAction(void* db, const char* name, char* effect, const char* node) {
  auto* action = reinterpret_cast<std::int32_t*>(effect + kEffectAction);
  if ((static_cast<std::uint8_t>(effect[kEffectFlags]) & 0x40) != 0) {
    *action = -1;
    return true;
  }
  const void* attribute = nullptr;
  if (!kXmlAttribute(node, "action", &attribute) || attribute == nullptr) {
    uhc::Log(L"tech subtypes: a %hs effect names no action and has no allactions='1'; effect dropped", name);
    return false;
  }
  *action = kActionIdByName(db, attribute);
  if (*action == -1) {
    uhc::Log(L"tech subtypes: a %hs effect names an unknown action; effect dropped", name);
    return false;
  }
  return true;
}

// The attribute unittype, into the field the action's ID uses.
bool ReadType(void* db, const char* name, char* effect, const char* node) {
  const void* attribute = nullptr;
  if (!kXmlAttribute(node, "unittype", &attribute) || attribute == nullptr) {
    uhc::Log(L"tech subtypes: a %hs effect names no unittype; effect dropped", name);
    return false;
  }
  const char* text = kXmlText(attribute);
  const char* table = static_cast<const char*>(db) + kTypeNames;
  std::int32_t id = -1;
  if (text == nullptr || !kNameFind(table, text, kNameBucket(table, text), &id) || id < 0) {
    uhc::Log(L"tech subtypes: a %hs effect names the unknown unit type %hs; effect dropped", name,
             text == nullptr ? "" : text);
    return false;
  }
  if (id < *reinterpret_cast<const std::int32_t*>(static_cast<const char*>(db) + kFirstAbstract)) {
    uhc::Log(L"tech subtypes: a %hs effect names %hs, a proto and not an abstract type; effect dropped", name, text);
    return false;
  }
  *reinterpret_cast<std::int32_t*>(effect + kEffectAction) = id;
  // A proto's types are not in a saved game: the pass after a load, 0x94DDEA, runs the effects with this flag again.
  effect[kEffectFlags] = static_cast<char>(effect[kEffectFlags] | kEffectAfterLoad);
  return true;
}

bool RunOnActions(const Subtype& subtype, char* proto, const char* base, float amount, std::uint8_t relativity,
                  bool unapply, std::int32_t actionId, bool allActions) {
  const char* set = *reinterpret_cast<char* const*>(proto + kProtoActions);
  const char* baseSet = *reinterpret_cast<char* const*>(base + kProtoActions);
  if (set == nullptr || baseSet == nullptr) {
    return false;
  }
  if (!allActions) {
    if (char* action = kActionById(set, actionId)) {
      subtype.actionHandler(action, kActionById(baseSet, actionId), proto, amount, relativity, unapply);
    }
    return true;
  }
  char* const* actions = *reinterpret_cast<char* const* const*>(set + kActionList);
  const std::int32_t count = *reinterpret_cast<const std::int32_t*>(set + kActionList + 4);
  for (std::int32_t i = 0; i < count; ++i) {
    const std::int32_t id = *reinterpret_cast<const std::int32_t*>(actions[i] + kActionId);
    subtype.actionHandler(actions[i], kActionById(baseSet, id), proto, amount, relativity, unapply);
  }
  return true;
}

bool Install() {
  if (!g_installed) {
    if (!uhc::VerifyAll("tech subtypes", {&uhc::sites::kDataSubtypeLookupHead, &uhc::sites::kDataSubtypeAttrCall,
                                          &uhc::sites::kDataApplySwitch, &uhc::sites::kDataUnapplySwitch,
                                          &uhc::sites::kDataActionAttribute, &uhc::sites::kDataAllActionsApply,
                                          &uhc::sites::kDataAllActionsUnapply}) ||
        !uhc::WriteJmp(kNameLookupHead, reinterpret_cast<const void*>(&UhcTechSubtypeLookupHook), 5) ||
        !uhc::WriteCall(kAttributeCall, reinterpret_cast<const void*>(&UhcTechSubtypeAttrHook)) ||
        !uhc::WriteJmp(kApplySwitch, reinterpret_cast<const void*>(&UhcTechSubtypeApplyHook), 9) ||
        !uhc::WriteJmp(kUnapplySwitch, reinterpret_cast<const void*>(&UhcTechSubtypeUnapplyHook), 9)) {
      return false;
    }
    g_installed = true;
  }
  return true;
}

bool InstallPlayer() {
  if (!g_playerInstalled) {
    if (!uhc::VerifyAll("tech subtypes", {&uhc::sites::kPlayerDataSwitch, &uhc::sites::kPlayerDataCaller,
                                          &uhc::sites::kPlayerDataFail, &uhc::sites::kPlayerDataDone}) ||
        !uhc::WriteJmp(kPlayerSwitch, reinterpret_cast<const void*>(&UhcTechPlayerSubtypeHook), 6)) {
      return false;
    }
    g_playerInstalled = true;
  }
  return true;
}

bool InstallTech() {
  if (!g_techInstalled) {
    if (!uhc::VerifyAll("tech subtypes",
                        {&uhc::sites::kTechEffectLoadSkip, &uhc::sites::kTechEffectOneTech,
                         &uhc::sites::kTechDataApplySlot, &uhc::sites::kTechDataUnapplySlot,
                         &uhc::sites::kTechDataSlots, &uhc::sites::kTechNodeDataApply,
                         &uhc::sites::kTechNodeDataUnapply}) ||
        !uhc::WriteJmp(kTechApplyDefault, reinterpret_cast<const void*>(&UhcTechTechApplyHook), 6) ||
        !uhc::WriteJmp(kTechUnapplyDefault, reinterpret_cast<const void*>(&UhcTechTechUnapplyHook), 6) ||
        !uhc::WriteJmp(kTechLoadSkip, reinterpret_cast<const void*>(&UhcTechTechLoadPassHook), 11)) {
      return false;
    }
    g_techInstalled = true;
  }
  return true;
}

// The key's subtype for an ID on a Tech target: one of ours, or a stock name a key took as an alias. Null otherwise.
const Subtype* TechSubtype(std::int32_t id) {
  if (id >= kFirstId) {
    const std::size_t index = static_cast<std::size_t>(id - kFirstId);
    return index < g_count && (g_subtypes[index].techHandler != nullptr || g_subtypes[index].techExHandler != nullptr)
               ? &g_subtypes[index]
               : nullptr;
  }
  for (std::size_t i = 0; i < g_count; ++i) {
    Subtype& subtype = g_subtypes[i];
    if ((subtype.techHandler == nullptr && subtype.techExHandler == nullptr) || subtype.stockAlias == nullptr) {
      continue;
    }
    if (subtype.stockAliasId == -2) {
      char* game = *reinterpret_cast<char**>(kGameGlobal);
      void* db = game == nullptr ? nullptr : *reinterpret_cast<void**>(game + 0x140);
      if (db == nullptr) {
        continue;
      }
      subtype.stockAliasId = kNameLookup(db, subtype.stockAlias);
      uhc::Log(L"tech subtypes: the stock subtype %hs (ID %d) on a Tech target goes to %hs", subtype.stockAlias,
               subtype.stockAliasId, subtype.name);
    }
    if (subtype.stockAliasId >= 0 && subtype.stockAliasId == id) {
      return &subtype;
    }
  }
  return nullptr;
}

bool Add(const Subtype& subtype) {
  if (g_count == kMaxSubtypes) {
    uhc::Log(L"tech subtypes: no room for %hs", subtype.name);
    return false;
  }
  if (!Install()) {
    return false;
  }
  g_subtypes[g_count++] = subtype;
  return true;
}


}  // namespace

// The head of the lookup. Its head, not the call in setData: another DLL may replace that call, and what
// it does not know still ends here.
extern "C" std::int32_t __stdcall UhcTechSubtypeLookup(void* db, const char* name, std::uint32_t returnAddress) {
  const std::int32_t stock = kNameLookup(db, name);
  if (stock != -1 || name == nullptr || returnAddress == kOtherCaller) {
    return stock;
  }
  for (std::size_t i = 0; i < g_count; ++i) {
    if (_stricmp(name, g_subtypes[i].name) != 0) {
      continue;
    }
    if (g_subtypes[i].actionHandler != nullptr && !ReadAction(db, name, g_uhcSubtypeEffect, g_uhcSubtypeNode)) {
      return -1;
    }
    if (g_subtypes[i].typeHandler != nullptr && !ReadType(db, name, g_uhcSubtypeEffect, g_uhcSubtypeNode)) {
      return -1;
    }
    if (g_subtypes[i].playerParse != nullptr &&
        !g_subtypes[i].playerParse(db, g_uhcSubtypeEffect, g_uhcSubtypeNode)) {
      return -1;
    }
    if (g_subtypes[i].protoParse != nullptr &&
        !g_subtypes[i].protoParse(db, g_uhcSubtypeEffect, g_uhcSubtypeNode)) {
      return -1;
    }
    if (g_subtypes[i].techParse != nullptr &&
        !g_subtypes[i].techParse(db, g_uhcSubtypeEffect, g_uhcSubtypeNode)) {
      return -1;
    }
    return kFirstId + static_cast<std::int32_t>(i);
  }
  if (g_unknown != nullptr) {
    g_unknown(name);
  }
  return -1;
}

// From the two switch hooks, for a subtype at or above kFirstId. False: stock's failure exit.
extern "C" bool __stdcall UhcTechSubtypeRun(std::int32_t id, char* proto, const char* base, float amount,
                                            std::uint32_t relativity, std::uint32_t unapply, std::int32_t actionId,
                                            std::uint32_t allActions) {
  const std::size_t index = static_cast<std::size_t>(id - kFirstId);
  if (index >= g_count) {
    return false;
  }
  const Subtype& subtype = g_subtypes[index];
  if (subtype.protoHandler != nullptr) {
    subtype.protoHandler(proto, base, actionId, amount, static_cast<std::uint8_t>(relativity), unapply != 0);
    return true;
  }
  if (subtype.typeHandler != nullptr) {
    subtype.typeHandler(proto, base, actionId, unapply != 0);
    return true;
  }
  if (subtype.actionHandler != nullptr) {
    return RunOnActions(subtype, proto, base, amount, static_cast<std::uint8_t>(relativity), unapply != 0, actionId,
                        allActions != 0);
  }
  if (subtype.handler == nullptr) {
    return false;  // a Player subtype on a ProtoUnit target
  }
  subtype.handler(proto, base, amount, static_cast<std::uint8_t>(relativity), unapply != 0);
  return true;
}

// From the hooks on the defaults of the tech node's Data switches, called by the Data effect's tech apply and unapply
// (the hooks check the return address). False: stock's result for a subtype it does not know.
extern "C" bool __stdcall UhcTechTechSubtypeRun(std::int32_t id, char* player, char* node, std::int32_t field,
                                                float amount, std::uint32_t relativity, std::uint32_t unapply,
                                                std::uint32_t loadPass) {
  g_uhcTechLoadPass = 0;  // read once: the load pass hook sets it again before each effect of the pass
  const Subtype* subtype = TechSubtype(id);
  if (subtype == nullptr || player == nullptr || node == nullptr) {
    return false;
  }
  if (subtype->techExHandler != nullptr) {
    subtype->techExHandler(player, node, field, amount, static_cast<std::uint8_t>(relativity), unapply != 0,
                           loadPass != 0);
  } else {
    subtype->techHandler(player, node, amount, static_cast<std::uint8_t>(relativity), unapply != 0);
  }
  return true;
}

// From the hook at 0x7F7FE0, in the pass after a load (the dispatcher's `a` = 1), for a kind 4 effect: true lets it
// run, for a Data effect of a key's tech subtype only. Stock's tech subtypes stay skipped: the node keeps their result.
extern "C" bool __stdcall UhcTechTechSubtypeReplay(const char* effect) {
  if (effect == nullptr) {
    return false;
  }
  const auto* vtable = *reinterpret_cast<const std::uint32_t* const*>(effect);
  if (vtable == nullptr || vtable[kVtableTechApply / 4] != kTechDataApplySlot) {
    return false;
  }
  return TechSubtype(*reinterpret_cast<const std::int32_t*>(effect + kEffectSubtype)) != nullptr;
}

// From the player switch hook, for a subtype at or above kFirstId. `field` and `amount` point at the arguments the
// stock cases read ([esp+2Ch] and [esp+34h] there).
extern "C" std::int32_t __stdcall UhcTechPlayerSubtypeRun(std::int32_t id, char* player, std::int32_t* field,
                                                         float* amount) {
  const std::size_t index = static_cast<std::size_t>(id - kFirstId);
  if (index >= g_count || g_subtypes[index].playerHandler == nullptr || player == nullptr) {
    return uhc::kPlayerSubtypeFail;  // a ProtoUnit subtype on a Player target fails, as stock fails an unknown one
  }
  return g_subtypes[index].playerHandler(player, field, amount);
}

namespace uhc {

bool AddTechSubtype(const char* name, TechSubtypeHandler handler) {
  return Add({name, handler, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr});
}

bool AddTechActionSubtype(const char* name, TechActionSubtypeHandler handler) {
  return Add({name, nullptr, handler, nullptr, nullptr, nullptr, nullptr, nullptr});
}

bool AddTechTypeSubtype(const char* name, TechTypeSubtypeHandler handler) {
  return Add({name, nullptr, nullptr, handler, nullptr, nullptr, nullptr, nullptr});
}

bool AddTechProtoSubtype(const char* name, TechProtoSubtypeParse parse, TechProtoSubtypeHandler handler) {
  return Add({name, nullptr, nullptr, nullptr, nullptr, nullptr, parse, handler});
}

bool AddTechPlayerSubtype(const char* name, TechPlayerSubtypeParse parse, TechPlayerSubtypeHandler run) {
  if (!InstallPlayer()) {
    return false;
  }
  return Add({name, nullptr, nullptr, nullptr, parse, run, nullptr, nullptr});
}

bool AddTechTechSubtype(const char* name, TechTechSubtypeHandler handler, const char* stockAlias) {
  if (!InstallTech()) {
    return false;
  }
  Subtype subtype{name, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr};
  subtype.techHandler = handler;
  subtype.stockAlias = stockAlias;
  subtype.stockAliasId = -2;
  return Add(subtype);
}

bool AddTechTechSubtype(const char* name, TechTechSubtypeParse parse, TechTechSubtypeExHandler handler,
                        const char* stockAlias) {
  if (!InstallTech()) {
    return false;
  }
  Subtype subtype{name, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr};
  subtype.techParse = parse;
  subtype.techExHandler = handler;
  subtype.stockAlias = stockAlias;
  subtype.stockAliasId = -2;
  return Add(subtype);
}

bool OnUnknownTechSubtype(UnknownTechSubtype callback) {
  if (!Install()) {
    return false;
  }
  g_unknown = callback;
  return true;
}

}  // namespace uhc
