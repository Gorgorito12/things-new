// New subtypes of the tech effect type="Data", on ProtoUnit targets: one hook on the name lookup and
// one on each of the two subtype switches, shared by every key that adds a subtype.
#pragma once

#include <cstdint>

namespace uhc {

// `proto` is the player's copy, `base` the proto it was cloned from. `relativity` and `amount` are the
// effect's. `unapply` is set when the effect is removed.
using TechSubtypeHandler = void (*)(char* proto, const char* base, float amount, std::uint8_t relativity,
                                    bool unapply);

// Makes subtype="<name>" (static text; case ignored) reach `handler`. Writes the hooks the first time,
// after checking the stock bytes.
bool AddTechSubtype(const char* name, TechSubtypeHandler handler);

// The same for a subtype on a proto's action: the effect takes action="<Action>" or allactions="1", as
// stock's TrackRating and Damage do. `action` is the player's copy, once for each action the effect
// names, and `baseAction` the action of that name in the base proto, or nullptr if it has none. `proto`
// is the player's copy of the proto ([proto+4] its ID). A proto without the action is left alone.
using TechActionSubtypeHandler = void (*)(char* action, const char* baseAction, const char* proto, float amount,
                                          std::uint8_t relativity, bool unapply);
bool AddTechActionSubtype(const char* name, TechActionSubtypeHandler handler);

// The same for a subtype that names an abstract unit type: the effect takes unittype="<Type>", which must
// exist when the techs are read. `type` is its ID in the unit type table. An unknown name, or a proto's,
// is logged and the effect dropped.
using TechTypeSubtypeHandler = void (*)(char* proto, const char* base, std::int32_t type, bool unapply);
bool AddTechTypeSubtype(const char* name, TechTypeSubtypeHandler handler);

// The same for a subtype on a ProtoUnit target whose key reads the effect's XML itself: `parse` runs while the techs
// are read, with the effect and its XML node, may store what it reads in the effect's field +10h (an index into the
// key's own table, say), and returns false to drop the effect. `handler` runs on each apply and unapply with that
// field. Not flagged for the pass after a load: the load runs every ProtoUnit Data effect again by itself.
using TechProtoSubtypeParse = bool (*)(void* db, char* effect, const char* node);
using TechProtoSubtypeHandler = void (*)(char* proto, const char* base, std::int32_t field, float amount,
                                         std::uint8_t relativity, bool unapply);
bool AddTechProtoSubtype(const char* name, TechProtoSubtypeParse parse, TechProtoSubtypeHandler handler);

// The same for a subtype on a Player target (<Target type="Player"/>), as stock's FreeHomeCityUnit. `parse` runs
// while the techs are read, with the effect and its XML node: it may store what it reads in the effect's field
// +10h (the action's ID for other subtypes), and returns false to drop the effect. `run` runs when the effect
// applies, with the player, that field and the amount: it returns kPlayerSubtypeDone, kPlayerSubtypeFail, or the
// ID of a stock player subtype (0Ah..64h) to run with the field and the amount as it rewrote them.
constexpr std::int32_t kPlayerSubtypeDone = -2;
constexpr std::int32_t kPlayerSubtypeFail = -1;
using TechPlayerSubtypeParse = bool (*)(void* db, char* effect, const char* node);
using TechPlayerSubtypeHandler = std::int32_t (*)(char* player, std::int32_t* field, float* amount);
bool AddTechPlayerSubtype(const char* name, TechPlayerSubtypeParse parse, TechPlayerSubtypeHandler run);

// The same for a subtype on a Tech target (<Target type="Tech">X</Target>, and techAll / techWithFlag, one call per
// tech): the effect is a "tech level" effect (kind 4), which stock applies through the tech node's Data switches
// 0x94BC69 / 0x94BD42 (Cost and ResearchPoints only); their defaults reach `handler`. `node` is the player's node of
// the tech (24h bytes, [node+0] its definition), made by stock before the call. Unlike stock's tech subtypes, which
// the node saves, these run again after a saved game loads (the pass 0x94DF10; the dispatcher skips kind 4 there at
// 0x7F7FE0, and the hook lets these through): the handler must rebuild what it keeps. `stockAlias`, when given, is a
// stock subtype name (case ignored) whose Data effects on a Tech target, which stock ignores, go to `handler` too.
using TechTechSubtypeHandler = void (*)(char* player, char* node, float amount, std::uint8_t relativity, bool unapply);
bool AddTechTechSubtype(const char* name, TechTechSubtypeHandler handler, const char* stockAlias = nullptr);

// The same with an optional XML parse callback (runs while the techs are read and may store a DWORD in effect+10h,
// returning false to drop the effect), the stored field, and a flag telling the handler it is running in the
// post-load replay pass (so a key whose state is saved in the game, such as card ages, records without re-applying).
using TechTechSubtypeParse = bool (*)(void* db, char* effect, const char* node);
using TechTechSubtypeExHandler = void (*)(char* player, char* node, std::int32_t field, float amount,
                                          std::uint8_t relativity, bool unapply, bool loadPass);
bool AddTechTechSubtype(const char* name, TechTechSubtypeParse parse, TechTechSubtypeExHandler handler,
                        const char* stockAlias = nullptr);

// Called for a Data subtype that neither stock nor a key knows, while the data loads, for dataLint. Writes the hooks too.
using UnknownTechSubtype = void (*)(const char* name);
bool OnUnknownTechSubtype(UnknownTechSubtype callback);

}  // namespace uhc
