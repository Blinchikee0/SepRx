#include "vot_fsm.h"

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

bool VotFsm::start(uint32_t t) {
  if (ph_ != Phase::IDLE && ph_ != Phase::DONE) return false;
  if (have_last_end_ && (t - last_end_) < cfg_.min_rest_ms) return false;
  if (cycles_today_ >= cfg_.max_cycles_per_day) return false;
  mk_ = CycleMarkers();
  mk_.t_start = t;
  osc_.reset();
  valve_was_closed_ = false;
  armed_sent_ = false;
  t_baseline_first_ = t;
  enter_(Phase::PRECHECK, t);
  return true;
}

void VotFsm::reset() {
  if (ph_ == Phase::ABORT || ph_ == Phase::DONE) {
    ph_ = Phase::IDLE;
    abort_reason_ = "";
  }
}

FsmOutputs VotFsm::abort_(const char* why) {
  if (ph_ != Phase::ABORT) {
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
  if (ph_ == Phase::ABORT) return abort_(abort_reason_);
  if (ph_ == Phase::IDLE || ph_ == Phase::DONE) return o;

  // ---------------- global guards (every phase) ----------------
  if (in.stop) return abort_("STOP pressed / STOP chain open");
  if (in.overpressure) return abort_("hardware overpressure comparator");
  if (!in.sensor_ok) return abort_("pressure sensor fault");
  if (in.p_mmHg > cfg_.p_abort_mmHg) return abort_("software overpressure");
  if (valve_was_closed_ && (in.t_ms - t_valve_closed_) > cfg_.max_valve_closed_ms)
    return abort_("max valve-closed time exceeded");
  if (valve_was_closed_ && !in.safe_ok) return abort_("hardware safety window closed");

  uint32_t dt = in.t_ms - t_phase_;
  switch (ph_) {
    case Phase::PRECHECK:
      if (in.p_mmHg > cfg_.p_empty_mmHg) return abort_("cuff not empty at start");
      enter_(Phase::BASELINE, in.t_ms);
      break;

    case Phase::BASELINE:
      if (in.motion) {  // defer: restart the baseline window
        if (in.t_ms - t_baseline_first_ > cfg_.max_baseline_defer_ms) return abort_("persistent motion");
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
      if (armed_sent_ && dt > cfg_.arm_confirm_ms && !in.safe_ok) return abort_("safety chain not armed");
      if (dt > cfg_.inflate_timeout_ms) return abort_("inflation timeout (leak?)");
      if (!valve_was_closed_ && in.safe_ok) {
        valve_was_closed_ = true;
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
        if (!osc_.found() && !cfg_.allow_default_target) return abort_("SBP not found below cap");
        mk_.target = target;
        mk_.t_occ = in.t_ms;
        pumping_ = false;
        enter_(Phase::HOLD, in.t_ms);
      }
      break;
    }

    case Phase::HOLD:
      if (in.p_mmHg < mk_.target - cfg_.hold_band_mmHg) pumping_ = true;
      if (in.p_mmHg >= mk_.target) pumping_ = false;
      if (dt >= cfg_.occlusion_ms) {
        mk_.t_rel = in.t_ms;
        enter_(Phase::DEFLATE, in.t_ms);
      }
      break;

    case Phase::DEFLATE:
      if (in.p_mmHg <= cfg_.p_empty_mmHg) enter_(Phase::RECOVERY, in.t_ms);
      else if (dt > cfg_.deflate_timeout_ms) return abort_("deflation timeout (valve stuck?)");
      break;

    case Phase::RECOVERY:
      if (dt >= cfg_.recovery_ms) {
        mk_.t_end = in.t_ms;
        last_end_ = in.t_ms;
        have_last_end_ = true;
        cycles_today_++;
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
