// Host-side scenarios for the VOT state machine: a simple pneumatic + arterial model.
// Used by host_sim/sim_main.cpp (any C++17 compiler) and test/test_native (PlatformIO + Unity).
#pragma once
#include <math.h>
#include <stdio.h>

#include "../src/vot_fsm.h"

struct World {
  float p = 0;               // cuff pressure
  float sbp = 120, dbp = 75, hr = 75;
  float pump_rate = 8.0f;    // mmHg/s when pumping into a closed cuff
  float leak = 0.3f;         // mmHg/s
  float vent_tau = 0.8f;     // s, open-valve exhaust
  bool hw_window = false;
  float hw_left_ms = 0, hw_len_ms = 120000;   // 555 window (nominal 120 s)
  bool arm_works = true;
  float t = 0;
  float max_p = 0, valve_closed_ms = 0, max_valve_closed_ms = 0;

  float osc() const {
    float m = dbp + (sbp - dbp) / 3.0f;
    float w = p >= m ? (sbp - m) / sqrtf(-logf(0.55f)) : (m - dbp) / sqrtf(-logf(0.85f));
    float env = 3.0f * expf(-((p - m) / w) * ((p - m) / w));
    float ph = 2 * 3.14159265f * hr / 60.0f * t;
    return env * (0.6f * sinf(ph) + 0.25f * sinf(2 * ph - 0.6f));
  }
  void apply(const FsmOutputs& o, float dt, bool reset_555 = false) {
    if (o.arm_pulse && arm_works) { hw_window = true; hw_left_ms = hw_len_ms; }
    if (reset_555) hw_window = false;
    if (hw_window) { hw_left_ms -= dt * 1000; if (hw_left_ms <= 0) hw_window = false; }
    bool closed = o.valve_closed && hw_window;          // series MOSFET Q4
    bool pumping = o.pump && hw_window;
    if (closed) {
      p += (pumping ? pump_rate : 0) * dt - leak * dt;
      valve_closed_ms += dt * 1000;
      if (valve_closed_ms > max_valve_closed_ms) max_valve_closed_ms = valve_closed_ms;
    } else {
      p -= p * dt / vent_tau;
      valve_closed_ms = 0;
    }
    if (p < 0) p = 0;
    if (p > max_p) max_p = p;
    t += dt;
  }
};

struct RunResult {
  Phase final_phase;
  const char* reason;
  float target, sbp_est, max_p, max_closed_s;
  uint32_t t_occ, t_rel, t_end;
};

// run until DONE/ABORT or t_max; `inject` lets a scenario modify inputs at a given time
template <typename F>
RunResult run_cycle(World& w, VotFsm& fsm, uint32_t t0_ms, float t_max_s, F inject) {
  const float dt = 0.01f;
  FsmOutputs o;
  fsm.start(t0_ms);
  for (int k = 0; k < (int)(t_max_s / dt); ++k) {
    FsmInputs in;
    in.t_ms = t0_ms + (uint32_t)(k * 10);
    in.p_mmHg = w.p + w.osc();
    in.safe_ok = w.hw_window;
    inject(in, k * dt);
    o = fsm.step(in);
    w.apply(o, dt, in.stop || in.overpressure);
    if (o.phase == Phase::DONE || o.phase == Phase::ABORT) break;
  }
  const CycleMarkers& m = fsm.markers();
  return {o.phase, fsm.abort_reason(), m.target, m.sbp, w.max_p, w.max_valve_closed_ms / 1000.0f, m.t_occ, m.t_rel, m.t_end};
}

inline bool scenario_normal(bool verbose = false) {
  World w; VotFsm f;
  RunResult r = run_cycle(w, f, 1000, 400, [](FsmInputs&, float) {});
  if (verbose) printf("normal: phase=%s sbp_est=%.1f target=%.1f max_p=%.1f closed=%.1fs occl=%.1fs\n",
                      phase_name(r.final_phase), r.sbp_est, r.target, r.max_p, r.max_closed_s, (r.t_rel - r.t_occ) / 1000.0);
  return r.final_phase == Phase::DONE && fabsf(r.sbp_est - 120) < 8 && r.max_p < 225 && r.max_closed_s < 92.0f &&
         fabsf((r.t_rel - r.t_occ) / 1000.0f - 60) < 0.1f;
}

inline bool scenario_stop_during_hold(bool verbose = false) {
  World w; VotFsm f;
  RunResult r = run_cycle(w, f, 1000, 400, [](FsmInputs& in, float t) { if (t > 100) in.stop = true; });
  if (verbose) printf("stop: phase=%s reason=%s\n", phase_name(r.final_phase), r.reason);
  return r.final_phase == Phase::ABORT;
}

inline bool scenario_leak_timeout(bool verbose = false) {
  World w; w.leak = 7.5f; VotFsm f;
  RunResult r = run_cycle(w, f, 1000, 400, [](FsmInputs&, float) {});
  if (verbose) printf("leak: phase=%s reason=%s max_p=%.1f\n", phase_name(r.final_phase), r.reason, r.max_p);
  return r.final_phase == Phase::ABORT;
}

inline bool scenario_not_armed(bool verbose = false) {
  World w; w.arm_works = false; VotFsm f;
  RunResult r = run_cycle(w, f, 1000, 400, [](FsmInputs&, float) {});
  if (verbose) printf("not armed: phase=%s reason=%s max_p=%.1f\n", phase_name(r.final_phase), r.reason, r.max_p);
  return r.final_phase == Phase::ABORT && r.max_p < 1.0f;
}

inline bool scenario_rest_interval(bool verbose = false) {
  World w; VotFsm f;
  run_cycle(w, f, 1000, 400, [](FsmInputs&, float) {});
  bool refused = !f.start(1000 + 300000);          // 5 min after the first start
  uint32_t t_end = f.markers().t_end;
  bool allowed = t_end > 0 && f.start(t_end + 600001);   // just over 10 min after the end
  if (verbose) printf("rest: refused_early=%d allowed_later=%d\n", refused, allowed);
  return refused && allowed;
}

// STOP in the middle of an occlusion, then reset: the arm still gets its 10 min rest and the cycle is counted
inline bool scenario_rest_after_abort(bool verbose = false) {
  World w; VotFsm f;
  run_cycle(w, f, 1000, 400, [](FsmInputs& in, float t) { if (t > 100) in.stop = true; });
  f.reset();
  bool refused = !f.start(1000 + 130000);           // 30 s after the abort
  bool counted = f.cycles_today() == 1;
  bool allowed = f.start(1000 + 100000 + 610000);
  if (verbose) printf("rest after abort: refused_early=%d counted=%d allowed_later=%d\n", refused, counted, allowed);
  return refused && counted && allowed;
}

// 24 cycles in one day are allowed, the 25th is refused, and the next day the count is free again
inline bool scenario_daily_cap(bool verbose = false) {
  VotFsm f;
  const uint32_t gap = 45UL * 60UL * 1000UL;
  int done = 0;
  uint32_t t = 1000;
  for (int i = 0; i < 24; ++i, t += gap) {
    World w;
    RunResult r = run_cycle(w, f, t, 400, [](FsmInputs&, float) {});
    done += r.final_phase == Phase::DONE;
  }
  bool refused = !f.start(t);
  bool next_day = f.start(1000 + 25UL * 3600UL * 1000UL);
  if (verbose) printf("daily cap: done=%d 25th_refused=%d next_day_ok=%d\n", done, refused, next_day);
  return done == 24 && refused && next_day;
}

inline bool scenario_hypertensive_above_cap(bool verbose = false) {
  World w; w.sbp = 235; w.dbp = 120; VotFsm f;
  RunResult r = run_cycle(w, f, 1000, 400, [](FsmInputs&, float) {});
  if (verbose) printf("SBP 235: phase=%s reason=%s max_p=%.1f\n", phase_name(r.final_phase), r.reason, r.max_p);
  return r.final_phase == Phase::ABORT && r.max_p < 230;
}

inline bool scenario_hw_window_short(bool verbose = false) {
  World w; w.hw_len_ms = 60000; VotFsm f;   // 555 mis-sized (too short): must abort, never hang
  RunResult r = run_cycle(w, f, 1000, 400, [](FsmInputs&, float) {});
  if (verbose) printf("short 555: phase=%s reason=%s\n", phase_name(r.final_phase), r.reason);
  return r.final_phase == Phase::ABORT;
}

inline bool scenario_bp_sweep(bool verbose = false) {
  const float sbps[] = {95, 110, 130, 150, 170, 185};
  const float hrs[] = {55, 70, 90, 110, 120, 65};
  float worst = 0;
  for (int i = 0; i < 6; ++i) {
    World w; w.sbp = sbps[i]; w.dbp = sbps[i] * 0.62f; w.hr = hrs[i]; VotFsm f;
    RunResult r = run_cycle(w, f, 1000, 400, [](FsmInputs&, float) {});
    float err = r.sbp_est - sbps[i];
    if (verbose) printf("  SBP %.0f HR %.0f -> est %.1f (err %+.1f) target %.1f phase %s\n", sbps[i], hrs[i], r.sbp_est, err,
                        r.target, phase_name(r.final_phase));
    if (r.final_phase != Phase::DONE) return false;
    if (fabsf(err) > worst) worst = fabsf(err);
  }
  return worst < 10;
}
