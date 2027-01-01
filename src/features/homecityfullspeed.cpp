// homeCityFullSpeed: in a match, the home city on the screen moves at its real speed at any frame rate.
//
// The home city's update 0x428204 (its people and vehicles, their waits and clips, the lights and sounds) moves the city
// by the length of the last FRAME: [game+1A0h], seconds, and [game+19Ch], milliseconds. From the menu it runs once a
// frame, and that is right. In a match its only call is in the player's update, 0x66B89A in FUN_004BF814, so it runs
// once a simulation step, and in multiplayer there are fewer steps than frames: the network says when one is due, and
// the time of the frames in between is lost. At 240 frames a second a city went at 0.31 of its speed, at 60 at 0.65.
//
// That call goes through UhcHomeCityFullSpeed: for its duration the two lengths hold the time since this city's own
// previous update, taken from the clock the city's scripts already read, [game+188h] (the frame's timeGetTime). Right
// after, the frame's own lengths are back. The first update after the city is opened ([hc+508h], the time of its
// previous update, is 0 then: FUN_004428C6 clears it) and one after a gap longer than kLongestGap (a pause, a network
// stall) keep the frame's length, as in the stock game, so nothing leaps.
//
// Only the PC whose player is looking at a city runs the call, and only for that city ([game+14Ch] is the player whose
// city is on the screen). Nothing below it belongs to the simulation: no command, no draw from the synced random stream.
// The shipments' progress is another part of the player's update and counts the world's time.
#include <windows.h>

#include <cstdint>

#include "../features.h"
#include "../generated/sites.h"
#include "../log.h"
#include "../patch.h"

namespace uhc {
namespace {

using UpdateFn = bool(__thiscall*)(void* city);
const auto kHomeCityUpdate = reinterpret_cast<UpdateFn>(0x00428204);

constexpr std::uint32_t kGame = 0x00C66234;
constexpr std::uint32_t kUpdateCall = 0x0066B89A;  // call 428204h, in the player's update
constexpr std::uint32_t kLongestGap = 250;         // ms without an update after which the city goes on from where it stood
constexpr std::uint32_t kReportAfter = 30000;      // ms on the screen before the log's one line of numbers

const std::uint8_t* g_city = nullptr;  // the city updated last, and the clock then
std::uint32_t g_then = 0;

bool g_reached = false, g_reported = false;
std::uint32_t g_updates = 0, g_given = 0, g_frames = 0;  // updates; ms given to the city, and ms the frames alone gave

// The city the update works on: the last of the chain at [hc+0A4h], as 0x428204 itself goes down it (0x66B0AE).
const std::uint8_t* Shown(const void* city) {
  auto* shown = static_cast<const std::uint8_t*>(city);
  while (const auto* inner = *reinterpret_cast<const std::uint8_t* const*>(shown + 0xA4)) {
    shown = inner;
  }
  return shown;
}

// For the log, once: how much the key changes at this frame rate.
void Report(std::uint32_t given, std::uint32_t frame) {
  ++g_updates;
  g_given += given;
  g_frames += frame;
  if (g_given >= kReportAfter) {
    g_reported = true;
    Log(L"homeCityFullSpeed: %.1f s with a home city on the screen: %u updates; without the key it would have moved by %.1f s",
        g_given / 1000.0, g_updates, g_frames / 1000.0);
  }
}

}  // namespace

extern "C" {

// Instead of the call's target: the city in ECX and the answer in AL, as there.
bool __fastcall UhcHomeCityFullSpeed(void* city) {
  if (!g_reached) {
    g_reached = true;
    Log(L"hook reached: homeCityFullSpeed (0x66B89A)");
  }
  auto* game = *reinterpret_cast<std::uint8_t**>(kGame);
  const auto now = *reinterpret_cast<const std::uint32_t*>(game + 0x188);
  auto& milliseconds = *reinterpret_cast<std::int32_t*>(game + 0x19C);
  auto& seconds = *reinterpret_cast<float*>(game + 0x1A0);
  const auto* shown = Shown(city);
  const bool just_opened = *reinterpret_cast<const std::uint32_t*>(shown + 0x508) == 0;
  const std::uint32_t gap = now - g_then;
  const bool known = shown == g_city && !just_opened && gap <= kLongestGap;
  g_city = shown;
  g_then = now;
  if (!known) {
    return kHomeCityUpdate(city);
  }

  const std::int32_t frame_milliseconds = milliseconds;
  const float frame_seconds = seconds;
  if (!g_reported) {
    Report(gap, static_cast<std::uint32_t>(frame_milliseconds));
  }
  milliseconds = static_cast<std::int32_t>(gap);
  // The waits of the city's people turn this back into whole milliseconds and drop the rest, and 33 ms come back as 32:
  // a thousandth of a millisecond more keeps them.
  seconds = gap == 0 ? 0.0f : (static_cast<float>(gap) + 0.001f) / 1000.0f;
  const bool answer = kHomeCityUpdate(city);
  milliseconds = frame_milliseconds;
  seconds = frame_seconds;
  return answer;
}

}  // extern "C"

Outcome ApplyHomeCityFullSpeed(const Config& config) {
  if (config.First("homeCityFullSpeed") == nullptr) {
    return Outcome::kNotConfigured;
  }
  if (!VerifyAll("homeCityFullSpeed", {&sites::kHomeCityUpdateCall, &sites::kHomeCityUpdateHead, &sites::kHomeCityUpdateChain,
                                       &sites::kHomeCityUpdateTime, &sites::kHomeCityShownReset, &sites::kGameClockStore})) {
    return Outcome::kFailed;
  }
  return WriteCall(kUpdateCall, reinterpret_cast<const void*>(&UhcHomeCityFullSpeed)) ? Outcome::kApplied : Outcome::kFailed;
}

}  // namespace uhc
