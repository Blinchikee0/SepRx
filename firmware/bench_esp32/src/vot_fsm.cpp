#include "vot_fsm.h"

#include <math.h>

namespace {
constexpr uint32_t kDayMs = 24UL * 60UL * 60UL * 1000UL;
}

const char* phase_name(Phase p) {
  switch (p) {
    case Phase::IDLE: return "IDLE";
    case Phase::PRECHECK: return "PRECHECK";
    case Phase::BASELINE: return "BASELINE";
    case Phase::INFLATE: return "INFLATE";
    case Phase::HOLD: return "HOLD";
    case Phase::DEFLATE: return "DEFLATE";
    case Phase::RECOVERY: return "RECOVERY";
    case Phase::DONE: return "DONE";
    case Phase::ABORT: return "ABORT";
  }
  return "?";
}

const char* refusal_name(Refusal r) {
  switch (r) {
    case Refusal::NONE: return "none";
    case Refusal::BUSY: return "busy";
    case Refusal::RESTING: return "resting";
    case Refusal::DAILY_LIMIT: return "daily limit";
  }
  return "?";
}

Refusal VotFsm::refusal(uint32_t t) {
  if (ph_ != Phase::IDLE && ph_ != Phase::DONE) return Refusal::BUSY;
  if (have_last_end_ && t - last_end_ < cfg_.min_rest_ms) return Refusal::RESTING;
  forget_old_(t);
  if (n_recent_ >= cfg_.max_cycles_per_day || n_recent_ >= kMaxPerDay) return Refusal::DAILY_LIMIT;
  return Refusal::NONE;
}

uint32_t VotFsm::wait_ms(uint32_t t) const {
  uint32_t wait = 0;
  if (have_last_end_ && t - last_end_ < cfg_.min_rest_ms) wait = cfg_.min_rest_ms - (t - last_end_);
  if (n_recent_ >= cfg_.max_cycles_per_day || n_recent_ >= kMaxPerDay) {
    const uint32_t age = t - recent_[0];
    if (age < kDayMs && kDayMs - age > wait) wait = kDayMs - age;
  }
  return wait;
}

bool VotFsm::start(uint32_t t) {
  if (refusal(t) != Refusal::NONE) return false;
  mk_ = CycleMarkers();
  mk_.t_start = t;
  osc_.reset();
  valve_was_closed_ = false;
  armed_sent_ = false;
  pressurised_ = false;
  t_baseline_first_ = t;
  t_agree_ = t;
  enter_(Phase::PRECHECK, t);
  return true;
}

void VotFsm::reset() {
  if (ph_ == Phase::ABORT || ph_ == Phase::DONE) {
    ph_ = Phase::IDLE;
    abort_reason_ = "";
  }
}

void VotFsm::restore(uint16_t cycles, uint32_t t) {
  if (cycles == 0) return;
  n_recent_ = cycles < kMaxPerDay ? cycles : kMaxPerDay;
  for (uint16_t i = 0; i < n_recent_; ++i) recent_[i] = t;
  last_end_ = t;
  have_last_end_ = true;
}

void VotFsm::cuff_used_(uint32_t t) {
  if (!pressurised_) return;
  pressurised_ = false;
  last_end_ = t;
  have_last_end_ = true;
  if (n_recent_ < kMaxPerDay) recent_[n_recent_++] = t;
}

void VotFsm::forget_old_(uint32_t t) {
  uint16_t k = 0;
  while (k < n_recent_ && t - recent_[k] >= kDayMs) ++k;
  if (k == 0) return;
  for (uint16_t i = k; i < n_recent_; ++i) recent_[i - k] = recent_[i];
  n_recent_ -= k;
}

FsmOutputs VotFsm::abort_(const char* why, uint32_t t) {
  if (ph_ != Phase::ABORT) {
    cuff_used_(t);   // an aborted occlusion still needs the rest interval and counts for the day
    abort_reason_ = why;
    ph_ = Phase::ABORT;
  }
  FsmOutputs o;   // pump off, valve OPEN
  o.phase = Phase::ABORT;
  o.reason = abort_reason_;
  return o;
}

FsmOutputs VotFsm::step(const FsmInputs& in) {
  FsmOutputs o;
  o.phase = ph_;
  forget_old_(in.t_ms);
  if (ph_ == Phase::ABORT) return abort_(abort_reason_, in.t_ms);
  if (ph_ == Phase::IDLE || ph_ == Phase::DONE) return o;

  // global guards, checked in every phase
  if (in.stop) return abort_("STOP pressed / STOP chain open", in.t_ms);
  if (in.overpressure) return abort_("hardware overpressure comparator", in.t_ms);
  if (!in.sensor_ok) return abort_("pressure sensor fault", in.t_ms);
  if (!in.light_ok) return abort_("light sensor silent", in.t_ms);
  if (!in.motion_ok) return abort_("motion sensor fault", in.t_ms);
  if (in.p_mmHg > cfg_.p_abort_mmHg || in.p_safety_mmHg > cfg_.p_abort_mmHg)
    return abort_("software overpressure", in.t_ms);
  if (fabsf(in.p_mmHg - in.p_safety_mmHg) <= cfg_.p_disagree_mmHg) t_agree_ = in.t_ms;
  if (in.t_ms - t_agree_ > cfg_.p_disagree_ms) return abort_("pressure sensors disagree", in.t_ms);
  if (valve_was_closed_ && (in.t_ms - t_valve_closed_) > cfg_.max_valve_closed_ms)
    return abort_("max valve-closed time exceeded", in.t_ms);
  if (valve_was_closed_ && !in.safe_ok) return abort_("hardware safety window closed", in.t_ms);

  uint32_t dt = in.t_ms - t_phase_;
  switch (ph_) {
    case Phase::PRECHECK:
      if (in.p_mmHg > cfg_.p_empty_mmHg) return abort_("cuff not empty at start", in.t_ms);
      if (in.safe_ok) return abort_("hardware window open before arming", in.t_ms);
      enter_(Phase::BASELINE, in.t_ms);
      break;

    case Phase::BASELINE:
      if (in.motion) {  // defer: restart the baseline window
        if (in.t_ms - t_baseline_first_ > cfg_.max_baseline_defer_ms) return abort_("persistent motion", in.t_ms);
        t_phase_ = in.t_ms;
        break;
      }
      if (dt >= cfg_.baseline_ms) {
        enter_(Phase::INFLATE, in.t_ms);
        o.arm_pulse = true;     // open the hardware window
        armed_sent_ = true;
      }
      break;

    case Phase::INFLATE: {
      if (armed_sent_ && dt > cfg_.arm_confirm_ms && !in.safe_ok) return abort_("safety chain not armed", in.t_ms);
      if (dt > cfg_.inflate_timeout_ms) return abort_("inflation timeout (leak?)", in.t_ms);
      if (!valve_was_closed_ && in.safe_ok) {
        valve_was_closed_ = true;
        pressurised_ = true;
        t_valve_closed_ = in.t_ms;
      }
      osc_.step(in.p_mmHg);
      float target;
      if (osc_.found()) {
        mk_.sbp_found = true;
        mk_.sbp = osc_.sbp();
        mk_.map = osc_.map();
        target = osc_.sbp() + cfg_.margin_mmHg;
        if (target > cfg_.p_cap_mmHg) target = cfg_.p_cap_mmHg;
      } else {
        target = cfg_.p_cap_mmHg;   // keep searching up to the cap
      }
      if (in.p_mmHg >= target) {
        if (!osc_.found() && !cfg_.allow_default_target) return abort_("SBP not found below cap", in.t_ms);
        mk_.target = target;
        mk_.t_occ = in.t_ms;
        pumping_ = false;
        t_tight_ = in.t_ms;
        enter_(Phase::HOLD, in.t_ms);
      }
      break;
    }

    case Phase::HOLD:
      if (in.p_mmHg < mk_.target - cfg_.hold_band_mmHg) pumping_ = true;
      if (in.p_mmHg >= mk_.target) pumping_ = false;
      // below the systolic pressure blood flows in but not out, which hurts and measures nothing
      if (in.p_mmHg > mk_.sbp + cfg_.p_tight_mmHg) t_tight_ = in.t_ms;
      if (in.t_ms - t_tight_ > cfg_.p_tight_ms) return abort_("cuff pressure lost during the occlusion", in.t_ms);
      if (dt >= cfg_.occlusion_ms) {
        mk_.t_rel = in.t_ms;
        enter_(Phase::DEFLATE, in.t_ms);
      }
      break;

    case Phase::DEFLATE:
      if (in.p_mmHg <= cfg_.p_empty_mmHg) enter_(Phase::RECOVERY, in.t_ms);
      else if (dt > cfg_.deflate_timeout_ms) return abort_("deflation timeout (valve stuck?)", in.t_ms);
      break;

    case Phase::RECOVERY:
      if (dt >= cfg_.recovery_ms) {
        mk_.t_end = in.t_ms;
        cuff_used_(in.t_ms);
        enter_(Phase::DONE, in.t_ms);
      }
      break;

    default:
      break;
  }

  o.phase = ph_;
  o.valve_closed = (ph_ == Phase::INFLATE || ph_ == Phase::HOLD);
  o.pump = (ph_ == Phase::INFLATE) || (ph_ == Phase::HOLD && pumping_);
  if (ph_ == Phase::DEFLATE || ph_ == Phase::RECOVERY || ph_ == Phase::DONE) valve_was_closed_ = false;
  return o;
}
