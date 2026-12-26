// An on/off switch per player for a passive ability that a proto tag gives (desperateFight, lowHitpointHeal): the tag
// says whether the proto starts with it, and a Data tech subtype turns it on or off on one player's copy of the proto
// (techsubtypes.h). Filled while the data loads and by the techs, which run again after a saved game loads; cleared on
// every data load. ProtoValues is the same for the numbers of the ability: techs change them on one player's copy.
#pragma once

#include <cstdint>
#include <map>
#include <unordered_map>
#include <utility>

namespace uhc {

class ProtoSwitch {
 public:
  // The effect on the player's copy: `tagOn` is the tag's own state, the base of the effect. Returns the new state.
  bool Change(const char* proto, bool tagOn, float amount, std::uint8_t relativity, bool unapply) {
    using EffectValueFn = void(__cdecl*)(std::uint8_t, float*, float, float, bool);
    const std::int32_t id = Id(proto);
    const float base = tagOn ? 1.0f : 0.0f;
    auto [found, added] = copies_.try_emplace(proto, Copy{id, base});
    if (!added && found->second.id != id) {
      found->second = Copy{id, base};  // the address was another proto's copy before
    }
    reinterpret_cast<EffectValueFn>(0x007F892A)(relativity, &found->second.value, base, amount, unapply);
    return found->second.value > 0.0f;
  }

  bool On(const char* proto, bool tagOn) const {
    if (copies_.empty()) {
      return tagOn;
    }
    const auto found = copies_.find(proto);
    return found == copies_.end() || found->second.id != Id(proto) ? tagOn : found->second.value > 0.0f;
  }

  bool Empty() const { return copies_.empty(); }
  void Clear() { copies_.clear(); }

 private:
  struct Copy {
    std::int32_t id;  // the proto ID the copy had: a reused address with another ID is ignored
    float value;
  };
  static std::int32_t Id(const char* proto) { return *reinterpret_cast<const std::int32_t*>(proto + 8); }

  std::unordered_map<const char*, Copy> copies_;
};

// Numbers of an ability that techs change, each named by a small index of the key's own. The effect works as stock's:
// its relativity (Absolute adds, Percent multiplies, BasePercent adds a share of the base, Assign sets) on the value
// the tag gives, which is the base.
class ProtoValues {
 public:
  float Change(const char* proto, std::int32_t index, float tagValue, float amount, std::uint8_t relativity,
               bool unapply) {
    using EffectValueFn = void(__cdecl*)(std::uint8_t, float*, float, float, bool);
    const std::int32_t id = Id(proto);
    auto [found, added] = values_.try_emplace(std::pair(proto, index), Value{id, tagValue});
    if (!added && found->second.id != id) {
      found->second = Value{id, tagValue};
    }
    reinterpret_cast<EffectValueFn>(0x007F892A)(relativity, &found->second.value, tagValue, amount, unapply);
    return found->second.value;
  }

  float Get(const char* proto, std::int32_t index, float tagValue) const {
    if (values_.empty()) {
      return tagValue;
    }
    const auto found = values_.find(std::pair(proto, index));
    return found == values_.end() || found->second.id != Id(proto) ? tagValue : found->second.value;
  }

  bool Empty() const { return values_.empty(); }
  void Clear() { values_.clear(); }

 private:
  struct Value {
    std::int32_t id;
    float value;
  };
  static std::int32_t Id(const char* proto) { return *reinterpret_cast<const std::int32_t*>(proto + 8); }

  std::map<std::pair<const char*, std::int32_t>, Value> values_;
};

}  // namespace uhc
