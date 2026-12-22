// The physical side of the rig for tests on a PC: cuff, pump, valve, the 555 window, the artery and the light that
// comes back from the muscle.
#pragma once
#include <math.h>
#include <stdint.h>

#include "../src/nirs_frame.h"
#include "../src/vot_fsm.h"

struct World {
  float p = 0;               // cuff pressure
  float sbp = 120, dbp = 75, hr = 75;
  float pump_rate = 8.0f;    // mmHg/s when pumping into a closed cuff
  float leak = 0.3f;         // mmHg/s
  float vent_tau = 0.8f;     // s, open-valve exhaust
  bool valve_stuck = false;  // the valve stays closed without current
  bool hw_window = false;
  float hw_left_ms = 0, hw_len_ms = 120000;   // 555 window (nominal 120 s)
  bool arm_works = true;
  double t = 0;
  float max_p = 0, valve_closed_ms = 0, max_valve_closed_ms = 0;

  float osc() const {
    float m = dbp + (sbp - dbp) / 3.0f;
    float w = p >= m ? (sbp - m) / sqrtf(-logf(0.55f)) : (m - dbp) / sqrtf(-logf(0.85f));
    float env = 3.0f * expf(-((p - m) / w) * ((p - m) / w));
    float ph = (float)fmod(2 * 3.14159265 * hr / 60.0 * t, 2 * 3.14159265);
    return env * (0.6f * sinf(ph) + 0.25f * sinf(2 * ph - 0.6f));
  }
  void apply(const FsmOutputs& o, float dt, bool reset_555 = false) { apply(o.pump, o.valve_closed, o.arm_pulse, dt, reset_555); }
  void apply(bool pump, bool valve, bool arm_pulse, float dt, bool reset_555) {
    if (arm_pulse && arm_works) { hw_window = true; hw_left_ms = hw_len_ms; }
    if (reset_555) hw_window = false;
    if (hw_window) { hw_left_ms -= dt * 1000; if (hw_left_ms <= 0) hw_window = false; }
    bool closed = valve && hw_window;          // series MOSFET Q4
    bool pumping = pump && hw_window;
    if (closed || valve_stuck) {
      p += (pumping ? pump_rate : 0) * dt - (p > 0 ? leak : 0) * dt;
    } else {
      p -= p * dt / vent_tau;
    }
    if (closed) {
      valve_closed_ms += dt * 1000;
      if (valve_closed_ms > max_valve_closed_ms) max_valve_closed_ms = valve_closed_ms;
    } else {
      valve_closed_ms = 0;
    }
    if (p < 0) p = 0;
    if (p > max_p) max_p = p;
    t += dt;
  }
};

// Oxygen in the forearm muscle, the same balance as in seprx/physio/microvascular.py: dS/dt = q (Sa - S) - m
struct Muscle {
  double s_art = 0.98, m = 0.0025, q0 = 0.0125, h = 4.0, tau_h = 30.0;
  double s = 0.78;
  double leak_flow = 0;      // share of the resting flow that passes under a closed cuff
  void rest() { s = s_art - m / q0; closed_ = false; since_open_ = 1e9; }
  void step(double cuff, double sbp, double dt) {
    const bool closed = cuff > sbp;
    if (closed_ && !closed) since_open_ = 0;
    closed_ = closed;
    const double q = closed ? leak_flow * q0 : q0 * (1 + h * exp(-since_open_ / tau_h));
    s += (q * (s_art - s) - m) * dt;
    if (s < 0) s = 0;
    since_open_ += dt;
  }

 private:
  bool closed_ = false;
  double since_open_ = 1e9;
};

// Light at the two detectors in counts of the converter: diffusion model of Farrell et al. (1992), the same numbers as
// in seprx/physio/nirs.py, then OPT101 (0.5 A/W), feedback resistor and ADS1256.
struct Optics {
  double thb_uM = 80, water = 0.70, melanin = 0, led_mW = 10;
  double ambient = 20000;                          // counts
  double feedback_ohm[2] = {1e6, 10e6};            // 15 mm and 30 mm detector

  double counts(double sto2, int wavelength, int detector) const {
    const bool red = wavelength == 760;
    const double e_oxy = red ? 586.0 : 1058.0, e_deoxy = red ? 1548.52 : 691.32, water_abs = red ? 0.0257 : 0.0430;
    const double mua = 2.302585093 * thb_uM * 1e-6 * (e_oxy * sto2 + e_deoxy * (1 - sto2)) + water * water_abs +
                       melanin * pow(wavelength / 760.0, -3.5);
    const double musp = 8.0 * pow(wavelength / 800.0, -1.2), mut = mua + musp, rho = detector ? 3.0 : 1.5, n = 1.4;
    const double rd = -1.440 / (n * n) + 0.710 / n + 0.668 + 0.0636 * n, a = (1 + rd) / (1 - rd);
    const double z0 = 1 / mut, zb = 2 * a / (3 * mut), mueff = sqrt(3 * mua * mut);
    const double r1 = sqrt(z0 * z0 + rho * rho), r2 = sqrt((z0 + 2 * zb) * (z0 + 2 * zb) + rho * rho);
    const double reflectance = (z0 * (mueff + 1 / r1) * exp(-mueff * r1) / (r1 * r1) +
                                (z0 + 2 * zb) * (mueff + 1 / r2) * exp(-mueff * r2) / (r2 * r2)) / (4 * 3.14159265358979);
    const double ampere = led_mW * 1e-3 * reflectance * 0.07 * 0.5;
    return ampere * feedback_ohm[detector] / 5.0 * 8388607.0;
  }
};
