// What the rig has to survive. The first group tests the state machine alone, the second the whole application with
// its sensors, commands and lines. Used by sim_main.cpp (any C++17 compiler) and test/test_native (PlatformIO).
#pragma once
#include <math.h>
#include <stdio.h>

#include <string>

#include "../src/vot_fsm.h"
#include "rig.h"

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
    in.p_safety_mmHg = in.p_mmHg;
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

// The hose of the control sensor is blocked at 40 mmHg: the pump must not run on until the comparator trips at 252
inline bool scenario_sensors_disagree(bool verbose = false) {
  World w; VotFsm f;
  RunResult r = run_cycle(w, f, 1000, 400, [](FsmInputs& in, float) { if (in.p_mmHg > 40) in.p_mmHg = 40; });
  World w2; VotFsm f2;   // zero taken at boot with air left in the cuff: the control sensor reads 60 mmHg too low
  RunResult r2 = run_cycle(w2, f2, 1000, 400, [](FsmInputs& in, float) { in.p_mmHg -= 60; });
  if (verbose) printf("sensors disagree: phase=%s reason=%s max_p=%.1f; wrong zero: phase=%s max_p=%.1f\n",
                      phase_name(r.final_phase), r.reason, r.max_p, phase_name(r2.final_phase), r2.max_p);
  return r.final_phase == Phase::ABORT && r.max_p < 80 && r2.final_phase == Phase::ABORT && r2.max_p < 1;
}

// The processor restarts in the middle of an occlusion: the saved count keeps the rest interval and the daily limit
inline bool scenario_rest_after_restart(bool verbose = false) {
  World w; VotFsm before;
  uint16_t saved = 0;
  run_cycle(w, before, 1000, 100, [&](FsmInputs&, float) { saved = before.cycles_used(); });
  VotFsm after;
  after.restore(saved, 500);
  bool refused = !after.start(60000);
  bool counted = after.cycles_today() == 1;
  bool allowed = after.start(500 + 600001);
  if (verbose) printf("restart: saved=%d refused_early=%d allowed_later=%d\n", saved, refused, allowed);
  return saved == 1 && refused && counted && allowed;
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

inline bool scenario_cuff_slips(bool verbose = false) {
  World w; VotFsm f;   // the Velcro gives way in the middle of the occlusion and the pump cannot keep up
  RunResult r = run_cycle(w, f, 1000, 400, [&](FsmInputs&, float t) { if (t > 95) w.leak = 20; });
  if (verbose) printf("cuff slips: phase=%s reason=%s\n", phase_name(r.final_phase), r.reason);
  return r.final_phase == Phase::ABORT && std::string(r.reason).find("lost") != std::string::npos;
}

// ---- the whole application ----

// remembers the lines and checks number and checksum of each
struct Listener {
  std::string last_event, all_events;
  long lines = 0, bad = 0;
  int number = -1;
  void operator()(const std::string& line) {
    ++lines;
    const size_t bar = line.rfind('|'), star = line.rfind('*');
    if (bar == std::string::npos || star != bar + 5 || line.back() != '\n') { ++bad; return; }
    const int n = (int)std::stol(line.substr(bar + 1, 4), nullptr, 16);
    const long crc = std::stol(line.substr(star + 1, 4), nullptr, 16);
    if (crc != crc16(line.data(), star) || (number >= 0 && n != ((number + 1) & 0xFFFF))) ++bad;
    number = n;
    if (line[0] == 'E') {
      last_event = line.substr(0, bar);
      all_events += last_event + "\n";
    }
  }
  bool saw(const char* text) const { return all_events.find(text) != std::string::npos; }
};

inline bool app_full_test(bool verbose = false) {
  Rig rig; Listener log;
  rig.on_line = std::ref(log);
  rig.run(6);
  rig.send("start\n");
  const bool done = rig.run_until(Phase::DONE, 400);
  if (verbose) printf("app: done=%d lines=%ld bad=%ld closed=%.1fs last=%s\n", done, log.lines, log.bad,
                      rig.world.max_valve_closed_ms / 1000, log.last_event.c_str());
  return done && log.bad == 0 && log.lines > 24000 && log.saw("START,ok") && rig.world.p < 1;
}

// everything that is missing is named, and nothing moves
inline bool app_names_what_is_missing(bool verbose = false) {
  Rig rig; Listener log;
  rig.on_line = std::ref(log);
  rig.light_sensor_dead = rig.motion_sensor_dead = rig.stop_pressed = true;
  rig.run(6);
  rig.send("start\n");
  rig.run(1);
  if (verbose) printf("not ready: %s\n", log.last_event.c_str());
  return log.saw("motion sensor") && log.saw("light sensor") && log.saw("STOP released") && rig.app().phase() == Phase::IDLE;
}

inline bool app_light_sensor_unplugged(bool verbose = false) {
  Rig rig; Listener log;
  rig.on_line = std::ref(log);
  rig.run(6);
  rig.send("start\n");
  rig.run_until(Phase::HOLD, 200);
  rig.light_sensor_dead = true;
  const bool aborted = rig.run_until(Phase::ABORT, 3);
  rig.run(5);
  if (verbose) printf("light sensor unplugged: aborted=%d p=%.1f %s\n", aborted, rig.world.p, log.last_event.c_str());
  return aborted && rig.world.p < 1 && log.saw("light sensor silent");
}

inline bool app_cuff_sensor_unplugged(bool verbose = false) {
  Rig rig;
  rig.run(6);
  rig.send("start\n");
  rig.run_until(Phase::INFLATE, 200);
  rig.run(5);
  const float before = rig.world.p;
  rig.cuff_sensor_dead = true;
  const bool aborted = rig.run_until(Phase::ABORT, 0.5);
  if (verbose) printf("cuff sensor unplugged: aborted=%d, pressure rose by %.1f mmHg meanwhile\n", aborted, rig.world.max_p - before);
  return aborted && rig.world.max_p - before < 3;
}

// a front passes: 9 hPa in a day is 7 mmHg on an absolute sensor, more than the limit for an empty cuff
inline bool app_follows_the_weather(bool verbose = false) {
  Rig rig;
  rig.run(6);
  rig.send("start\n");
  bool ok = rig.run_until(Phase::DONE, 400);
  for (int hour = 0; hour < 12; ++hour) {
    for (int minute = 0; minute < 60; ++minute) { rig.weather_hPa -= 0.0125f; rig.run(60); }
  }
  const float zero_error = rig.app().cuff_mmHg() - rig.world.p;
  rig.send("start\n");
  ok = ok && rig.run_until(Phase::DONE, 400);
  if (verbose) printf("weather: fell by %.1f hPa, zero error %.2f mmHg, second test done=%d\n", 1005 - rig.weather_hPa, zero_error, ok);
  return ok && fabsf(zero_error) < 0.5f;
}

// the processor restarts with a hard cuff: the pressure at that moment must not become the zero
inline bool app_restart_with_air_in_the_cuff(bool verbose = false) {
  Rig rig; Listener log;
  rig.on_line = std::ref(log);
  rig.run(6);
  rig.send("start\n");
  rig.run_until(Phase::HOLD, 200);
  rig.run(5);
  const uint16_t saved = rig.app().cycles_to_save();
  rig.world.vent_tau = 6;      // a kinked hose empties slowly
  log = Listener();
  rig.power_on(saved, "watchdog");
  rig.run(8);
  const float p_true = rig.world.p;
  rig.send("start\n");
  rig.run(1);
  const bool refused = log.saw("refused,resting");
  rig.run(60);
  if (verbose) printf("restart: saved=%d, %.0f mmHg left after 8 s, refused=%d, zero error %.2f mmHg\n", saved, p_true, refused,
                      rig.app().cuff_mmHg() - rig.world.p);
  return saved == 1 && refused && fabsf(rig.app().cuff_mmHg() - rig.world.p) < 0.5f;
}

inline bool app_noise_on_the_cable(bool verbose = false) {
  Rig rig; Listener log;
  rig.on_line = std::ref(log);
  rig.run(6);
  std::mt19937 random(7);
  for (int i = 0; i < 20000; ++i) { rig.app().received((char)(random() & 0xFF)); if (i % 100 == 0) rig.step(); }
  const bool quiet = !log.saw("START,ok");
  rig.send("\nstart\n");
  rig.run_until(Phase::HOLD, 200);
  rig.send("x");               // no line end: stopping must not wait for one
  rig.step();
  const bool stopped = rig.app().phase() == Phase::ABORT;
  if (verbose) printf("noise: no start from 20000 random bytes=%d, x stops in one step=%d\n", quiet, stopped);
  return quiet && stopped;
}

inline bool app_valve_does_not_open(bool verbose = false) {
  Rig rig; Listener log;
  rig.on_line = std::ref(log);
  rig.run(6);
  rig.send("start\n");
  rig.run_until(Phase::HOLD, 200);
  rig.world.valve_stuck = true;
  rig.run_until(Phase::ABORT, 100);
  rig.run(12);
  if (verbose) printf("valve stuck: p=%.0f buzzer=%d %s\n", rig.world.p, rig.pins.buzzer, log.last_event.c_str());
  return log.saw("FAULT,cuff does not empty") && rig.pins.buzzer && !rig.pins.pump && !rig.pins.valve_closed;
}

// a blocked hose, a drifting zero of one sensor, STOP on the button: the application passes them on to the state machine
inline bool app_button_and_hose(bool verbose = false) {
  Rig a;
  a.run(6);
  a.send("start\n");
  a.run_until(Phase::HOLD, 200);
  a.stop_pressed = true;
  a.step();
  a.step();
  const bool stopped = a.app().phase() == Phase::ABORT && !a.pins.valve_closed;
  Rig b;
  b.run(6);
  b.send("start\n");
  b.run_until(Phase::INFLATE, 200);
  b.run(4);
  b.hose_blocked = true;
  const bool aborted = b.run_until(Phase::ABORT, 30);
  if (verbose) printf("STOP button: %d, blocked hose: aborted=%d at %.0f mmHg\n", stopped, aborted, b.world.max_p);
  return stopped && aborted && b.world.max_p < 80;
}

struct Scenario {
  const char* name;
  bool (*run)(bool);
};

inline const Scenario kScenarios[] = {
    {"normal cycle", scenario_normal},
    {"STOP during hold", scenario_stop_during_hold},
    {"leak, the pump cannot keep up", scenario_leak_timeout},
    {"hardware window does not open", scenario_not_armed},
    {"rest interval", scenario_rest_interval},
    {"rest and count after an abort", scenario_rest_after_abort},
    {"24 cycles a day, free again next day", scenario_daily_cap},
    {"pressure sensors disagree", scenario_sensors_disagree},
    {"rest and count after a restart", scenario_rest_after_restart},
    {"systolic pressure above the cap", scenario_hypertensive_above_cap},
    {"hardware window too short", scenario_hw_window_short},
    {"systolic 95-185 mmHg, pulse 55-120", scenario_bp_sweep},
    {"cuff slips during the occlusion", scenario_cuff_slips},
    {"app: full test, every line intact", app_full_test},
    {"app: refuses to start and says why", app_names_what_is_missing},
    {"app: light sensor unplugged", app_light_sensor_unplugged},
    {"app: cuff sensor unplugged", app_cuff_sensor_unplugged},
    {"app: zero follows the weather", app_follows_the_weather},
    {"app: restart with air in the cuff", app_restart_with_air_in_the_cuff},
    {"app: noise on the cable", app_noise_on_the_cable},
    {"app: valve does not open", app_valve_does_not_open},
    {"app: STOP button and blocked hose", app_button_and_hose},
};
