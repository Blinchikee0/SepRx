#include "app.h"

#include <string.h>

namespace {
constexpr float kMmHgPerHPa = 0.750062f;
constexpr uint32_t kSensorTimeoutMs = 100;    // a cuff or motion reading older than this counts as a dead sensor
constexpr uint32_t kFrameTimeoutMs = 1000;    // a light frame takes 110 ms
constexpr uint32_t kIdleLineMs = 1000;        // pressure lines while nothing happens; every 10 ms during a test
constexpr uint32_t kFastAfterMs = 10000;      // keep the fast lines this long after a test, to see the cuff empty
constexpr uint8_t kIdleFrameSkip = 9;         // one frame in nine, about one a second
constexpr float kMotionLimit = 0.6f;          // m/s^2 away from the slow average
constexpr float kVentedMmHg = 20.0f;
constexpr uint32_t kVentTimeoutMs = 10000;

// XGZP6847A: 0.5 V at 0 and 4.5 V at 300 mmHg
float safety_mmHg(float mV) { return (mV * 0.001f - 0.5f) / 4.0f * 300.0f; }
}  // namespace

void ZeroTracker::add(float hPa, float safety_mmHg) {
  if (n_ == 0) {
    sum_ = 0;
    min_ = max_ = hPa;
    worst_safety_ = safety_mmHg;
  }
  sum_ += hPa;
  if (hPa < min_) min_ = hPa;
  if (hPa > max_) max_ = hPa;
  if (safety_mmHg > worst_safety_) worst_safety_ = safety_mmHg;
  if (++n_ < kSamples) return;
  n_ = 0;
  // an air bubble left in the cuff must not become the new zero: the second sensor has to see an empty cuff too
  if (min_ < 800 || max_ > 1100 || worst_safety_ > 15.0f) {
    valid_ = false;
  } else if (max_ - min_ < 1.5f) {
    zero_ = sum_ / kSamples;
    valid_ = true;
  }
}

App::App(LineWriter::Sink sink, void* context, const VotConfig& config)
    : cfg_(config), fsm_(config, 100.0f), out_(sink, context) {}

void App::boot(uint32_t t_ms, uint16_t cycles, const char* reset_reason) {
  now_ = t_open_ = t_line_ = t_ms;
  fsm_.restore(cycles, t_ms);   // a restart must not shorten the rest or clear the daily count
  out_.print("E,%lu,BOOT,fw=%s,cycles=%u,reason=%s", (unsigned long)t_ms, kFirmwareVersion, (unsigned)cycles, reset_reason);
}

const char* App::missing_() {
  struct { bool ok; const char* name; } const needs[] = {
      {have_cuff_ && now_ - t_cuff_ <= kSensorTimeoutMs, "cuff sensor"},
      {have_motion_ && now_ - t_motion_ <= kSensorTimeoutMs, "motion sensor"},
      {have_frame_ && now_ - t_frame_ <= kFrameTimeoutMs, "light sensor"},
      {stop_closed_, "STOP released"},
      {comparator_ok_, "comparator"},
      {!window_open_, "window closed"},
      {zero_.valid(), "empty cuff"},
  };
  missing_text_[0] = 0;
  for (const auto& need : needs) {
    if (need.ok) continue;
    if (missing_text_[0]) strcat(missing_text_, "; ");
    strcat(missing_text_, need.name);
  }
  return missing_text_[0] ? missing_text_ : "none";
}

void App::start_() {
  const unsigned long t = now_;
  const Refusal why = fsm_.refusal(now_);
  if (why != Refusal::NONE) {
    out_.print("E,%lu,START,refused,%s,wait=%lu", t, refusal_name(why), (unsigned long)fsm_.wait_ms(now_) / 1000);
    return;
  }
  const char* missing = missing_();
  if (strcmp(missing, "none") != 0) {
    out_.print("E,%lu,START,refused,not ready: %s,wait=0", t, missing);
    return;
  }
  fsm_.start(now_);
  out_.print("E,%lu,START,ok,,wait=0", t);
}

void App::info_() {
  out_.print("E,%lu,INFO,fw=%s,phase=%s,cycles=%u,wait=%lu,missing=%s,dropped=%lu,zero=%.1f", (unsigned long)now_,
             kFirmwareVersion, phase_name(fsm_.phase()), (unsigned)fsm_.cycles_today(),
             (unsigned long)fsm_.wait_ms(now_) / 1000, missing_(), (unsigned long)out_.dropped(), zero_.hPa());
}

void App::command_(Command c) {
  switch (c) {
    case Command::START: start_(); break;
    case Command::STOP: stop_requested_ = true; break;
    case Command::RESET: fsm_.reset(); break;
    case Command::INFO: info_(); break;
    case Command::UNKNOWN: out_.print("E,%lu,ERROR,unknown command", (unsigned long)now_); break;
    case Command::NONE: break;
  }
}

void App::received(char c) { command_(reader_.feed(c)); }

PinOutputs App::step(const SensorReadings& in) {
  now_ = in.t_ms;
  p_safety_ = safety_mmHg(in.safety_mV);
  if (!isnan(in.cuff_hPa)) {
    t_cuff_ = now_;
    have_cuff_ = true;
    if (!running_() && now_ - t_open_ > 3000) zero_.add(in.cuff_hPa, p_safety_);
    p_ = (in.cuff_hPa - zero_.hPa()) * kMmHgPerHPa;
  }
  if (!isnan(in.acceleration)) {
    t_motion_ = now_;
    have_motion_ = true;
    a_mean_ += 0.02f * (in.acceleration - a_mean_);
    moving_ = fabsf(in.acceleration - a_mean_) > kMotionLimit;
    moved_since_frame_ |= moving_;
  }
  if (in.stop_closed != stop_closed_)
    out_.print("E,%lu,STOP,%s", (unsigned long)now_, in.stop_closed ? "released" : "pressed");
  stop_closed_ = in.stop_closed;
  comparator_ok_ = in.comparator_ok;
  window_open_ = in.window_open;

  FsmInputs f;
  f.t_ms = now_;
  f.p_mmHg = p_;
  f.p_safety_mmHg = p_safety_;
  f.motion = moving_;
  f.stop = !in.stop_closed || stop_requested_;
  f.safe_ok = in.window_open;
  f.overpressure = !in.comparator_ok;
  f.sensor_ok = have_cuff_ && now_ - t_cuff_ <= kSensorTimeoutMs;
  f.motion_ok = have_motion_ && now_ - t_motion_ <= kSensorTimeoutMs;
  f.light_ok = have_frame_ && now_ - t_frame_ <= kFrameTimeoutMs;
  stop_requested_ = false;
  const FsmOutputs o = fsm_.step(f);

  if (o.valve_closed) {
    t_open_ = now_;
    zero_.restart();
  }
  // the valve has no current but the cuff stays hard: nothing the program can do, so call a person
  const bool hard = fmaxf(p_, p_safety_) > kVentedMmHg;
  if (!hard) vent_fault_ = false;
  if (hard && !vent_fault_ && !o.valve_closed && now_ - t_open_ > kVentTimeoutMs && have_cuff_) {
    vent_fault_ = true;
    out_.print("E,%lu,FAULT,cuff does not empty: open the Velcro", (unsigned long)now_);
  }

  report_(in, o);

  PinOutputs pins;
  pins.pump = o.pump;
  pins.valve_closed = o.valve_closed;
  pins.arm_pulse = o.arm_pulse;
  pins.led_window = in.window_open;
  pins.led_occlusion = o.valve_closed;
  pins.buzzer = vent_fault_ || (o.phase == Phase::ABORT && (now_ / 250) % 2 != 0);
  return pins;
}

void App::report_(const SensorReadings& in, const FsmOutputs& o) {
  const unsigned long t = now_;
  if (o.phase != last_phase_) {
    const CycleMarkers& m = fsm_.markers();
    out_.print("E,%lu,PHASE,%s,%s,target=%.1f,sbp=%.1f,map=%.1f", t, phase_name(o.phase), o.reason, m.target, m.sbp, m.map);
    last_phase_ = o.phase;
    if (finished_()) t_fast_until_ = now_ + kFastAfterMs;
  }
  const bool fast = running_() || (finished_() && (int32_t)(t_fast_until_ - now_) > 0);
  if (fast || now_ - t_line_ >= kIdleLineMs) {
    t_line_ = now_;
    out_.print("P,%lu,%.2f,%d,%u,%.1f", t, p_, (int)o.phase, (unsigned)in.ecg, p_safety_);
  }
}

void App::frame(const NirsFrame& f) {
  t_frame_ = now_;
  have_frame_ = true;
  if (!running_() && ++skipped_frames_ < kIdleFrameSkip) return;
  skipped_frames_ = 0;
  out_.print("N,%lu,%ld,%ld,%ld,%ld,%ld,%ld,%d,%u", (unsigned long)f.t_ms, (long)f.i760[0], (long)f.i760[1], (long)f.i850[0],
             (long)f.i850[1], (long)f.dark[0], (long)f.dark[1], (int)moved_since_frame_, (unsigned)f.flags);
  moved_since_frame_ = false;
}

void App::temperature(uint32_t t_ms, float skin, float outer) {
  out_.print("T,%lu,%.3f,%.3f", (unsigned long)t_ms, skin, outer);
}
