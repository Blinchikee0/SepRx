// Vascular-occlusion-test state machine (portable C++, unit-testable on the host).
//
// Safety layering (software is only ONE of three independent layers):
//   L1 software   : this FSM - pressure cap, max valve-closed time, abort on any fault
//   L2 hardware   : 555 monostable window (120 s nominal) gates pump & valve; LM393 overpressure
//                   comparator on an independent analog sensor and the NC STOP chain reset it
//   L3 physics    : NORMALLY-OPEN valve (power loss = deflation) + mechanical relief valve
#pragma once
#include <stdint.h>

#include "config.h"
#include "oscillometry.h"

enum class Phase : uint8_t { IDLE, PRECHECK, BASELINE, INFLATE, HOLD, DEFLATE, RECOVERY, DONE, ABORT };

const char* phase_name(Phase p);

// why a start is not allowed right now
enum class Refusal : uint8_t { NONE, BUSY, RESTING, DAILY_LIMIT };

const char* refusal_name(Refusal r);

struct FsmInputs {
  uint32_t t_ms = 0;
  float p_mmHg = 0;          // cuff pressure (control sensor)
  bool motion = false;       // accelerometer flag
  bool stop = false;         // STOP chain open
  bool safe_ok = false;      // hardware window (555 output)
  bool overpressure = false; // hardware comparator
  bool sensor_ok = true;     // pressure sensor alive + plausible
  bool light_ok = true;      // light sensor delivers frames
  bool motion_ok = true;     // accelerometer answers
  float p_safety_mmHg = 0;   // cuff pressure from the independent analog sensor
};

struct FsmOutputs {
  bool pump = false;
  bool valve_closed = false;
  bool arm_pulse = false;    // one-shot: trigger the 555 window
  Phase phase = Phase::IDLE;
  const char* reason = "";
};

struct CycleMarkers {
  uint32_t t_start = 0, t_occ = 0, t_rel = 0, t_end = 0;
  float target = 0, sbp = 0, map = 0;
  bool sbp_found = false;
};

class VotFsm {
 public:
  explicit VotFsm(const VotConfig& c = VotConfig(), float fs = 100.0f) : cfg_(c), osc_(fs) {}
  // returns false (and stays IDLE) if the rest interval / daily cap forbids a new cycle
  bool start(uint32_t t_ms);
  Refusal refusal(uint32_t t_ms);
  uint32_t wait_ms(uint32_t t_ms) const;   // until the rest interval or the daily limit lets the next cycle start
  FsmOutputs step(const FsmInputs& in);
  void reset();                       // only from ABORT/DONE, by an explicit user action
  // after a restart: how long ago the last cycles were is unknown, so count them as if they ended just now
  void restore(uint16_t cycles, uint32_t t_ms);
  Phase phase() const { return ph_; }
  const CycleMarkers& markers() const { return mk_; }
  const char* abort_reason() const { return abort_reason_; }
  // cycles that pressurised the cuff in the last 24 h, aborted ones included
  uint16_t cycles_today() const { return n_recent_; }
  // the same plus a cycle that is running with a closed valve: the number to keep over a restart
  uint16_t cycles_used() const { return n_recent_ + (pressurised_ ? 1 : 0); }

 private:
  FsmOutputs abort_(const char* why, uint32_t t);
  void cuff_used_(uint32_t t);        // starts the rest interval and counts the cycle, once per cycle
  void forget_old_(uint32_t t);
  void enter_(Phase p, uint32_t t) {
    ph_ = p;
    t_phase_ = t;
  }
  VotConfig cfg_;
  OnlineOscillometry osc_;
  Phase ph_ = Phase::IDLE;
  uint32_t t_phase_ = 0, t_valve_closed_ = 0, t_baseline_first_ = 0, t_agree_ = 0, t_tight_ = 0;
  bool valve_was_closed_ = false, pumping_ = true, have_last_end_ = false, armed_sent_ = false;
  bool pressurised_ = false;
  uint32_t last_end_ = 0;
  static constexpr uint16_t kMaxPerDay = 24;
  uint32_t recent_[kMaxPerDay] = {0};
  uint16_t n_recent_ = 0;
  const char* abort_reason_ = "";
  CycleMarkers mk_;
};
